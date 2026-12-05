"""cortex.calc stage 2 (physics): motors, arm, flywheel, linear, intake against ReCalc's outputs.

Expected values, cited on each test:
- ReCalc's unit tests and snapshots at commit 08bfa53 (`app/lib/math/*.test.ts`, `__snapshots__`),
  run with ReCalc's own motor constants (`motors.RECALC`);
- the live site https://reca.lc read on 2026-12-01 at each page's default settings;
- CTRE's dyno table (https://motors.ctr-electronics.com/dyno/dynometer-testing/) for the motors.
Tests that replay a whole snapshot or re-read CTRE's CSVs need `.cache/` and skip without it.
"""

import math
import re
from pathlib import Path

import pytest

from cortex.calc import arm, flywheel, intake, linear, motors, quantities, wpilib
from cortex.calc.motors import RECALC
from cortex.calc.source import CalcError, recalc_root

LB, IN, LBIN2 = 0.45359237, 0.0254, 0.45359237 * 0.0254**2
FOC = RECALC["Kraken X60 FOC"]


# --- motors -------------------------------------------------------------------------------------

# CTRE's dyno table (as the user pasted it, and as the page shows it on 2026-12-01)
CTRE_TABLE = {  # stall torque N*m, stall current A, free speed RPM
    "Kraken X60": (7.157, 374.4, 6065),
    "Kraken X60 FOC": (9.362, 476.1, 5785),
    "Kraken X44": (4.113, 279.1, 7758),
    "Kraken X44 FOC": (5.011, 329.2, 7368),
}


def test_motors_match_ctre_table():
    for name, (torque, current, rpm) in CTRE_TABLE.items():
        m = motors.MOTORS[name]
        assert round(m.stall_torque, 3) == torque
        assert round(m.stall_current, 1) == current
        assert round(m.free_speed_rpm) == rpm
        assert "motors.ctr-electronics.com" in m.source


def test_motor_kt_matches_ctre_table():
    # CTRE's kT column (milli-N*m/A): 19.26, 19.81, 14.91, 15.37 = stall torque / (stall current
    # - free current), so it also checks the free currents read from the CSVs' last rows.
    for name, kt in {
        "Kraken X60": 19.26,
        "Kraken X60 FOC": 19.81,
        "Kraken X44": 14.91,
        "Kraken X44 FOC": 15.37,
    }.items():
        assert round(motors.MOTORS[name].kt * 1000, 2) == kt


def test_recalc_constants_are_ctre_rounded():
    # ReCalc Motor.ts L326-423: CTRE's CSV rows cut to 3 decimals, free speed truncated to whole RPM
    for name, r in RECALC.items():
        c = motors.MOTORS[name]
        assert r.free_speed_rpm == math.floor(c.free_speed_rpm)
        assert abs(r.stall_torque - c.stall_torque) < 5e-4
        assert abs(r.stall_current - c.stall_current) < 5e-4
        assert abs(r.free_current - c.free_current) < 5e-3


def test_motor_constants_from_cached_csv():
    base = Path(__file__).resolve().parents[1] / ".cache" / "ctre"
    if not base.is_dir():
        pytest.skip("CTRE's dyno CSVs are not in .cache/ctre/")
    import hashlib

    for name, m in motors.MOTORS.items():
        path = base / f"data_{name}.csv"
        assert hashlib.sha256(path.read_bytes()).hexdigest() in m.source
        rows = [line.split(",") for line in path.read_text().split()[1:]]
        assert float(rows[0][3]) == m.stall_torque and float(rows[0][4]) == m.stall_current
        assert float(rows[-1][0]) == m.free_speed_rpm and float(rows[-1][4]) == m.free_current


@pytest.mark.parametrize(
    "call, message",
    [
        (lambda: motors.motor("NEO"), "unknown motor 'NEO': the team uses Kraken X60"),
        (
            lambda: motors.motor("Kraken X60", 0),
            "motor quantity must be a whole number of at least 1",
        ),
        (lambda: motors.motor("Kraken X60", 1.5), "motor quantity must be a whole number"),
    ],
)
def test_motor_bad_input(call, message):
    with pytest.raises(CalcError, match=re.escape(message)):
        call()


# --- WPILib pieces --------------------------------------------------------------------------------


def test_dcmotor_numbers_of_motors():
    one = wpilib.DCMotor.from_motor(FOC)
    two = wpilib.DCMotor.from_motor(FOC.times(2))
    assert pytest.approx(one.R / 2) == two.R and two.Kt == pytest.approx(one.Kt)
    assert one.Kt == pytest.approx(9.362 / 476.098)  # DCMotor.hpp L76: no free current


def test_clamp_voltage_and_decimate():
    # stator limit: |V - Vb| / R <= I; supply limit: quadratic (sim_util.h L25-47)
    assert wpilib.clamp_voltage(12, 0, 0.025, 40, 1000, 12) == pytest.approx(1.0)
    assert wpilib.clamp_voltage(12, 11, 0.025, 1000, 1000, 12) == 12
    assert wpilib.clamp_voltage(-12, 0, 0.025, 40, 1000, 12) == pytest.approx(-1.0)
    assert wpilib.decimate(list(range(25)), 10) == [0, 10, 20, 24]
    assert wpilib.decimate(list(range(21)), 10) == [0, 10, 20]


# --- arm: app/lib/math/arm.worker.test.ts and its snapshot ----------------------------------------

ARM_ARGS = (wpilib.DCMotor.from_motor(FOC), 100.0, 10 * LBIN2, 24 * IN, 0.0, math.pi / 2)


def _close(got, exp, *, current_abs=1e-4, rel=1e-6, energy_rel=1e-3):
    """The adaptive integrator's accept/reject steps can flip on last-bit differences in cos()
    (a different libm from ReCalc's WebAssembly build); this bounds what that moves."""
    for k, v in exp.items():
        if isinstance(v, bool):
            assert got[k] is v, k
        elif "Current" in k:
            assert got[k] == pytest.approx(v, abs=current_abs), k
        elif k == "energyJoules":
            assert got[k] == pytest.approx(v, rel=energy_rel, abs=1e-6), k
        else:
            assert got[k] == pytest.approx(v, rel=rel, abs=1e-9), k


def test_arm_up_matches_recalc_snapshot_rows():
    # arm.worker.test.ts L40-61: X60 FOC x1, 100:1, J 10 in^2*lb, 24 in, 0..90 deg, 12 V,
    # stator 60 A, supply 90 A, 0.015 Ohm, efficiency 1, filter 0.1 s, going up.
    # Snapshot arm.worker.test.ts.snap L334-345 (first row) and L645-657 (last row); 27 rows.
    rows = arm.simulate_arm(*ARM_ARGS, 0.0, 60, 90, 12, 0.015, 12, 1.0, True)
    assert len(rows) == 27
    _close(
        rows[0],
        {
            "angleRadians": 0.0007540079129210119,
            "angularVelocityRadPerSec": 0.768668530038071,
            "batteryVoltageVolts": 11.999999549238098,
            "energyJoules": 0.000036241557349086934,
            "motorAppliedVoltageVolts": 1.5122936874340998,
            "motorRpm": 734.0243769284401,
            "statorCurrentDrawAmps": 0.023964629126091097,
            "success": True,
            "supplyCurrentDrawAmps": 0.003020129779090578,
            "timeSeconds": 0.001,
        },
        current_abs=1e-12,
    )
    assert rows[-1]["timeSeconds"] == pytest.approx(0.2600000000000002, abs=1e-12)
    assert rows[-1]["success"] is True


def test_arm_down_matches_recalc_snapshot_rows():
    # arm.worker.test.ts L63-85 (going down from 90 deg); snapshot L316-328 (last row)
    rows = arm.simulate_arm(*ARM_ARGS, math.pi / 2, 60, 90, 12, 0.015, 12, 1.0, False)
    assert len(rows) == 27
    _close(
        rows[-1],
        {
            "angleRadians": 0.005576903801758813,
            "angularVelocityRadPerSec": -6.102102664419452,
            "batteryVoltageVolts": 12.000272919014613,
            "energyJoules": -0.04683348037594479,
            "motorAppliedVoltageVolts": -12,
            "motorRpm": 5827.078813779485,
            "statorCurrentDrawAmps": -0.02390552382655642,
            "success": True,
            "supplyCurrentDrawAmps": -0.023904981864440587,
            "timeSeconds": 0.2600000000000002,
        },
    )


def _snapshot(name):
    root = recalc_root()
    if root is None:
        pytest.skip("ReCalc's source is not in .cache/recalc/src/")
    text = (root / "app/lib/math/__snapshots__" / name).read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r"exports\[`(.*?)`\] = `\n(.*?)\n`;", text, re.S):
        rows, cur = [], None
        for line in m[2].splitlines():
            s = line.strip()
            if s == "{":
                cur = {}
            elif s.startswith("}"):
                rows.append(cur)
            elif s.startswith('"'):
                k, v = re.match(r'"(\w+)": (.*?),?$', s).groups()
                cur[k] = v == "true" if v in ("true", "false") else float(v)
        out[m[1]] = rows
    return out


def test_arm_reproduces_whole_recalc_snapshot():
    snap = _snapshot("arm.worker.test.ts.snap")
    for key, start, up in (
        ("arm > should calculate the time to goal going up 1", 0.0, True),
        ("arm > should calculate the time to goal going down 1", math.pi / 2, False),
    ):
        rows = arm.simulate_arm(*ARM_ARGS, start, 60, 90, 12, 0.015, 12, 1.0, up)
        assert len(rows) == len(snap[key])
        for got, exp in zip(rows, snap[key], strict=True):
            _close(got, exp)


def test_arm_matches_site_defaults():
    # reca.lc/arm defaults (2026-12-01): X60 FOC, 100:1, 24 in, 5 lb, 0-90 deg, stator 80 A,
    # supply 60 A, 12 V, 100 %, 0.015 Ohm -> up 0.282 s, down 0.274 s, kV 1.967, kA 0.011, kG 0.174
    r = arm.arm(FOC, "100:1", "24 in", "5 lb")
    assert (round(r.up.seconds, 3), round(r.down.seconds, 3)) == (0.282, 0.274)
    assert (round(r.kV, 3), round(r.kA, 3), round(r.kG, 3)) == (1.967, 0.011, 0.174)
    assert r.up.reached and r.down.reached
    assert "up: 0.282 s" in r.report()


@pytest.mark.parametrize(
    "kwargs, message",
    [
        (
            dict(motor="Kraken X60", reduction=100, arm_length="24 in", load="5 lb"),
            "has no direction",
        ),
        (
            dict(motor="Kraken X60", reduction="100:1", arm_length=24, load="5 lb"),
            "arm_length: length 24 has no unit",
        ),
        (
            dict(motor="Kraken X60", reduction="100:1", arm_length="24 in", load="5"),
            "cannot read load '5'",
        ),
        (
            dict(
                motor="Kraken X60",
                reduction="100:1",
                arm_length="24 in",
                load="5 lb",
                max_angle="0 deg",
            ),
            "max_angle '0 deg' must be more than min_angle '0 deg'",
        ),
        (
            dict(
                motor="Kraken X60",
                reduction="100:1",
                arm_length="24 in",
                load="5 lb",
                efficiency="0.9",
            ),
            "cannot read efficiency '0.9'",
        ),
        (
            dict(
                motor="Kraken X60",
                reduction="100:1",
                arm_length="24 in",
                load="5 lb",
                efficiency="120 %",
            ),
            "efficiency must be at most 100 %",
        ),
        (
            dict(
                motor="Kraken X60",
                reduction="100:1",
                arm_length="24 in",
                load="5 lb",
                stator_limit="0 A",
            ),
            "stator_limit must be more than zero",
        ),
        (
            dict(motor="Falcon 500", reduction="100:1", arm_length="24 in", load="5 lb"),
            "unknown motor 'Falcon 500'",
        ),
        (
            dict(motor="Kraken X60", reduction="100:1", arm_length="24 in", load="5 furlong"),
            "unknown unit 'furlong'",
        ),
    ],
)
def test_arm_bad_input(kwargs, message):
    with pytest.raises(CalcError, match=re.escape(message)):
        arm.arm(**kwargs)


# --- flywheel: app/lib/math/flywheel.worker.test.ts, ballShot, and the site ----------------

FLY_ARGS = (
    wpilib.DCMotor.from_motor(FOC.times(2)),
    1.0,
    10 * LBIN2,
    3000 * math.pi / 30,
    120,
    180,
    12,
    0.015,
    12,
    1.0,
)


def test_flywheel_matches_recalc_snapshot_rows():
    # flywheel.worker.test.ts L65-94: X60 FOC x2, 1:1, stator 60 A, supply 90 A (per motor),
    # 12 V, 0.015 Ohm, J 10 in^2*lb, 3000 rpm, efficiency 1, filter 0.1 s.
    # Snapshot flywheel.worker.test.ts.snap L5-15 (first row) and L873-884 (last of 80 rows).
    rows = flywheel.simulate_flywheel(*FLY_ARGS)
    assert len(rows) == 80
    _close(
        rows[0],
        {
            "angularVelocityRadPerSec": 0.40211692814597955,
            "batteryVoltageVolts": 11.998874526888093,
            "energyJoules": 0.09026313115371432,
            "motorAppliedVoltageVolts": 1.5122936874340998,
            "motorRpm": 3.839933808921669,
            "statorCurrentDrawAmps": 119.37248948894744,
            "success": True,
            "supplyCurrentDrawAmps": 15.043855192285719,
            "timeSeconds": 0.0005,
        },
        current_abs=1e-9,
        rel=1e-12,
        energy_rel=1e-12,
    )
    _close(
        rows[-1],
        {
            "angularVelocityRadPerSec": 314.4554378101535,
            "batteryVoltageVolts": 11.024575071082685,
            "energyJoules": 214.72358706403196,
            "motorAppliedVoltageVolts": 7.688573055951221,
            "motorRpm": 3002.8282385767207,
            "statorCurrentDrawAmps": 119.37248948894734,
            "success": True,
            "supplyCurrentDrawAmps": 83.24040764406126,
            "timeSeconds": 0.3910000000000003,
        },
        current_abs=1e-9,
        rel=1e-12,
        energy_rel=1e-12,
    )


def test_flywheel_reproduces_whole_recalc_snapshot():
    snap = _snapshot("flywheel.worker.test.ts.snap")[
        "simulateFlywheelWpilib > simulates a flywheel correctly 1"
    ]
    rows = flywheel.simulate_flywheel(*FLY_ARGS)
    for got, exp in zip(rows, snap, strict=True):
        _close(got, exp, current_abs=1e-9, rel=1e-12, energy_rel=1e-12)


def test_flywheel_timeout_and_degenerate():
    # flywheel.worker.test.ts L27-63: a huge wheel on 5 A limits times out near 3 s (ReCalc uses a
    # NEO; any motor shows it). L100-130: zero limits time out, a zero-resistance battery reaches.
    dc = wpilib.DCMotor.from_motor(RECALC["Kraken X60"])
    rows = flywheel.simulate_flywheel(
        dc, 1.0, 10000 * LBIN2, 5000 * math.pi / 30, 5, 5, 12, 0.015, 12, 1.0
    )
    assert rows[-1]["success"] is False and round(rows[-1]["timeSeconds"]) == 3
    two = wpilib.DCMotor.from_motor(FOC.times(2))
    base = (two, 1.0, 10 * LBIN2, 3000 * math.pi / 30)
    assert flywheel.simulate_flywheel(*base, 160, 120, 12, 0.0, 12, 1.0)[-1]["success"] is True
    assert flywheel.simulate_flywheel(*base, 0, 120, 12, 0.015, 12, 1.0)[-1]["success"] is False
    assert flywheel.simulate_flywheel(*base, 160, 0, 12, 0.015, 12, 1.0)[-1]["success"] is False


def test_flywheel_matches_site_defaults():
    # reca.lc/flywheel defaults (2026-12-01): X60 FOC x2, 1:1, 4 in 1 lb wheel, 3000 rpm,
    # 5 in 0.5 lb ball: spin-up 0.060 s, recovery 0.016 s, kV 0.020, exit 19.393 ft/s, spin 889 rpm,
    # energy to ball 5.547 J, speed drop 778 rpm, post-shot 2222 rpm, shooter MOI 2.000 in^2*lb.
    r = flywheel.flywheel(
        FOC, "1:1", "4 in", "1 lb", "3000 rpm", quantity=2, ball=("5 in", "0.5 lb")
    )
    s = r.shot
    assert (round(r.spin_up.seconds, 3), round(r.recovery.seconds, 3), round(r.kV, 3)) == (
        0.060,
        0.016,
        0.020,
    )
    assert (
        round(s["exit_velocity"] / 0.3048, 3),
        round(s["exit_spin_rpm"]),
        round(s["ball_energy"], 3),
    ) == (19.393, 889, 5.547)
    assert round(s["post_shot_omega"] * 30 / math.pi) == 2222
    assert round(r.moment_of_inertia / LBIN2, 3) == 2.0


def test_flywheel_extra_wheel_and_cap():
    plain = flywheel.flywheel("Kraken X60", "1:1", "4 in", "1 lb", "3000 rpm")
    geared = flywheel.flywheel(
        "Kraken X60", "1:1", "4 in", "1 lb", "3000 rpm", extra_flywheel=("4 in", "1 lb", "2:1")
    )
    assert geared.moment_of_inertia == pytest.approx(plain.moment_of_inertia * 1.25)  # J / 2^2
    capped = flywheel.flywheel("Kraken X44", "2:1", "4 in", "1 lb", "9000 rpm")
    assert capped.target_rpm == pytest.approx(motors.MOTORS["Kraken X44"].free_speed_rpm / 2)


def test_shot_modes():
    # ballShot.ts: dual-shooter with no second wheel radius gives zeros (L228-229);
    # an unknown mode is refused
    assert flywheel.shot("dual-shooter", 300, 0.05, 1e-3, 0.2, 0.06, 3e-4)["exit_velocity"] == 0
    assert (
        flywheel.shot("compound", 300, 0.05, 1e-3, 0.2, 0.06, 3e-4, r_w2=0.05, g=1)["exit_velocity"]
        > 0
    )
    with pytest.raises(CalcError, match="unknown shooter mode 'triple'"):
        flywheel.shot("triple", 300, 0.05, 1e-3, 0.2, 0.06, 3e-4)


@pytest.mark.parametrize(
    "kwargs, message",
    [
        (dict(target_speed=3000), "target_speed 3000 has no unit"),
        (dict(target_speed="3000 rmp"), "unknown unit 'rmp'"),
        (dict(wheel_weight="0 lb"), "wheel_weight must be more than zero"),
        (
            dict(extra_flywheel=("4 in", "1 lb")),
            "extra_flywheel must be (diameter, weight, flywheel:shooter ratio)",
        ),
        (dict(ball=("5 in",)), "ball must be (diameter, weight)"),
        (dict(supply_limit="60"), "cannot read supply_limit '60'"),
    ],
)
def test_flywheel_bad_input(kwargs, message):
    args = (
        dict(
            motor="Kraken X60",
            reduction="1:1",
            wheel_diameter="4 in",
            wheel_weight="1 lb",
            target_speed="3000 rpm",
        )
        | kwargs
    )
    with pytest.raises(CalcError, match=re.escape(message)):
        flywheel.flywheel(**args)


# --- linear: app/lib/math/linear.test.ts and the site ------------------------------------


def test_linear_recalc_unit_tests():
    # linear.test.ts L14-26 (cascade), L28-49 (incline), L51-70, L172-205, L206-238, L240-258,
    # L260-279 (stall load, X60 FOC, 60 A, 2 in spool, 12 V)
    assert (
        linear.carriage_spool_diameter(1.5, True) == 3
        and linear.carriage_spool_diameter(1.5, False) == 1.5
    )
    deg = math.pi / 180
    assert linear.inclined_stall_load(40, 90 * deg) == pytest.approx(40, abs=1e-9)
    assert linear.inclined_stall_load(40, 30 * deg) == pytest.approx(80, abs=1e-9)
    assert linear.inclined_stall_load(40, -30 * deg) == pytest.approx(80, abs=1e-9)
    assert linear.inclined_stall_load(40, 0.0) is None

    def lb(m, reduction, eff, spool_in=2):
        return linear.stall_load(m, 60, spool_in * IN, reduction, eff, 12) / LB

    assert lb(FOC, 2, 0.9) == pytest.approx(17.832, abs=5e-4)
    assert (lb(FOC, 1, 0.9), lb(FOC, 4, 0.9)) == (
        pytest.approx(8.916, abs=5e-4),
        pytest.approx(35.664, abs=5e-4),
    )
    assert (lb(FOC, 2, 0.5), lb(FOC, 2, 1.0)) == (
        pytest.approx(9.907, abs=5e-4),
        pytest.approx(19.8135, abs=5e-4),
    )
    assert lb(FOC.times(2), 2, 0.9) == pytest.approx(35.664, abs=5e-4)
    assert lb(FOC, 2, 0.9, 0.001) == pytest.approx(35664.377, abs=5e-3)
    assert linear.stall_load(FOC, 60, 0.0, 2, 0.9, 12) == 0


def test_linear_matches_site_defaults():
    # reca.lc/linear defaults (2026-12-01): X60 FOC, 2:1, 1 in spool, 5 lb, 90 deg, stator 80 A,
    # 12 V, 100 % -> stall load 53.653 lb, kA 0.018 V*s^2/m, kV 3.097 V*s/m, kG 0.181 V
    r = linear.linear(FOC, "2:1", "1 in", "5 lb")
    assert round(r.stall_load_lb, 3) == 53.653
    assert (round(r.kA, 3), round(r.kV, 3), round(r.kG, 3)) == (0.018, 3.097, 0.181)
    assert linear.linear(FOC, "2:1", "1 in", "5 lb", angle="0 deg").stall_load_lb is None
    assert linear.linear(
        FOC, "2:1", "1 in", "5 lb", cascade=True
    ).carriage_spool_mm == pytest.approx(50.8)


@pytest.mark.parametrize(
    "kwargs, message",
    [
        (dict(spool_diameter="0 in"), "spool_diameter must be more than zero"),
        (dict(load=5), "load 5 has no unit"),
        (dict(angle="90"), "cannot read angle '90'"),
        (dict(cascade="yes"), "cascade must be True or False"),
        (dict(reduction="2"), "cannot read reduction '2'"),
    ],
)
def test_linear_bad_input(kwargs, message):
    args = dict(motor="Kraken X60", reduction="2:1", spool_diameter="1 in", load="5 lb") | kwargs
    with pytest.raises(CalcError, match=re.escape(message)):
        linear.linear(**args)


# --- intake: app/lib/math/intake.test.ts and the site ------------------------------------


def test_intake_recalc_unit_tests():
    # intake.test.ts L13-21 (25.237 ft/s), L45-57 (1.803), L60-72 (zero speed -> 1), L174-200
    assert intake.surface_speed(FOC, 2, 2 * IN) / 0.3048 == pytest.approx(25.237, abs=5e-4)
    assert intake.surface_speed(FOC, 0, 2 * IN) == 0
    assert intake.recommended_reduction(FOC, 14 * 0.3048, 2 * IN) == pytest.approx(1.803, abs=5e-4)
    assert intake.recommended_reduction(FOC, 0, 2 * IN) == 1
    r = intake.recommended_reduction(FOC, 14 * 0.3048, 2 * IN)
    assert intake.stall_torque(FOC, r, 1000) == pytest.approx(
        linear.motor_torque_at_current(FOC, FOC.stall_current) * r, abs=1e-6
    )
    assert intake.stall_torque(FOC, r, FOC.free_current) == pytest.approx(0, abs=1e-9)
    assert intake.stall_torque(FOC.times(2), r, 30) == pytest.approx(
        2 * intake.stall_torque(FOC, r, 30)
    )


def test_intake_matches_site_defaults():
    # reca.lc/intake defaults (2026-12-01): 2 in roller, 17.6 ft/s drivetrain, 30 A. Table rows:
    # Kraken X60 1.50 / 0.79 N*m, X44 1.92 / 0.77, X60 FOC 1.43 / 0.75, X44 FOC 1.83 / 0.75
    site = {
        "Kraken X60": (1.50, 0.79),
        "Kraken X44": (1.92, 0.77),
        "Kraken X60 FOC": (1.43, 0.75),
        "Kraken X44 FOC": (1.83, 0.75),
    }
    for name, (red, torque) in site.items():
        m = RECALC[name]
        rr = intake.recommended_reduction(m, 17.6 * 0.3048, 2 * IN)
        assert (round(rr, 2), round(intake.stall_torque(m, rr, 30), 2)) == (red, torque)
    res = intake.intake("Kraken X60 FOC", "1.5:1", "2 in", "17.6 ft/s")
    assert [o.motor for o in res.recommended] == list(motors.MOTORS)
    assert "recommended" in res.report()


@pytest.mark.parametrize(
    "kwargs, message",
    [
        (dict(drivetrain_speed="17.6"), "cannot read drivetrain_speed '17.6'"),
        (dict(drivetrain_speed="17.6 mph"), "unknown unit 'mph'"),
        (dict(roller_diameter="-2 in"), "roller_diameter must be more than zero"),
        (dict(stator_limit="2 A"), "is at or below the free current"),
    ],
)
def test_intake_bad_input(kwargs, message):
    args = (
        dict(
            motor="Kraken X60",
            reduction="1.5:1",
            roller_diameter="2 in",
            drivetrain_speed="17.6 ft/s",
        )
        | kwargs
    )
    with pytest.raises(CalcError, match=re.escape(message)):
        intake.intake(**args)


def test_quantities():
    assert quantities.inertia("10 in2*lbs") == pytest.approx(10 * LBIN2)
    assert quantities.speed_rpm("30 rpm") == pytest.approx(math.pi)
    with pytest.raises(CalcError, match=re.escape("time 1 has no unit")):
        quantities.read(1, "time", "time")


# --- feedforward in CTRE's units (Phoenix 6 works in rotations) ---------------------------


def test_phoenix_rotor_kv_is_the_motors_back_emf_constant():
    # Per rotor rotation, kV depends only on the motor: 2 pi / WPILib Kv (V per rot/s), a little
    # below 12 V / free speed because R x free current is lost at free speed. X60 FOC: 0.1236.
    m = motors.MOTORS["Kraken X60 FOC"]
    expected = 2 * math.pi / wpilib.DCMotor.from_motor(m).Kv
    assert expected == pytest.approx(0.1236, abs=1e-4)
    assert expected == pytest.approx(12 / (m.free_speed_rpm / 60), rel=0.01)
    results = [
        arm.arm(m, "100:1", "24 in", "5 lb"),
        flywheel.flywheel(m, "1:1", "4 in", "1 lb", "3000 rpm", quantity=2),
        linear.linear(m, "2:1", "1 in", "5 lb"),
        linear.linear(m, "9:1", "1.5 in", "12 lb", cascade=True, efficiency="80 %"),
    ]
    for r in results:
        assert r.phoenix["rotor"]["kV"] == pytest.approx(expected, rel=1e-12)


def test_phoenix_mechanism_units():
    a = arm.arm("Kraken X60", "100:1", "24 in", "5 lb")
    assert a.phoenix["mechanism"]["kV"] == pytest.approx(a.kV * 2 * math.pi)
    assert a.phoenix["mechanism"]["kA"] == pytest.approx(a.kA * 2 * math.pi)
    assert a.phoenix["rotor"]["kA"] == pytest.approx(a.kA * 2 * math.pi / 100)
    assert a.phoenix["rotor"]["kG"] == a.kG
    lin = linear.linear("Kraken X60", "2:1", "1 in", "5 lb", cascade=True)
    # one drum rotation moves a cascade carriage pi x 2 in
    assert lin.phoenix["mechanism"]["kV"] == pytest.approx(lin.kV * math.pi * 2 * IN)
    x60_kv = 2 * math.pi / wpilib.DCMotor.from_motor(motors.MOTORS["Kraken X60"]).Kv  # 0.1178
    assert f"Phoenix 6, per rotor rotation: kV {x60_kv:.4f} V/(rot/s)" in lin.report()


# --- LQR feedback gains and the elevator simulation ---------------------------------------


def test_expm_and_dare_basics():
    from cortex.calc import control as ctl

    # rotation generator: exp([[0, 1], [-1, 0]]) = [[cos 1, sin 1], [-sin 1, cos 1]]
    e = ctl.expm([[0.0, 1.0], [-1.0, 0.0]])
    assert e[0][0] == pytest.approx(math.cos(1), abs=1e-15)
    assert e[0][1] == pytest.approx(math.sin(1), abs=1e-15)
    assert ctl.expm([[30.0]])[0][0] == pytest.approx(math.exp(30), rel=1e-13)  # squaring branch
    # scalar DARE: a^2 x - x - (a b x)^2 / (b^2 x + r) + q = 0
    x = ctl.dare([[1.2]], [[0.5]], [[2.0]], [[3.0]])[0][0]
    assert 1.44 * x - x - (0.6 * x) ** 2 / (0.25 * x + 3) + 2 == pytest.approx(0, abs=1e-9)


def test_feedback_gains_match_site_defaults():
    # reca.lc defaults (2026-12-01), LQR tolerances per page, 1 ms period, 1 ms sensor delay:
    # arm kP 67.482 V/rad, kD 1.695 V*s/rad; flywheel kP 0.0090 V*s/rad;
    # linear kP 110.085 V/m, kD 2.883 V*s/m
    a = arm.arm(FOC, "100:1", "24 in", "5 lb")
    assert (round(a.kP, 3), round(a.kD, 3)) == (67.482, 1.695)
    f = flywheel.flywheel(FOC, "1:1", "4 in", "1 lb", "3000 rpm", quantity=2)
    assert round(f.kP, 4) == 0.0090
    lin = linear.linear(FOC, "2:1", "1 in", "5 lb", travel=None)
    assert (round(lin.kP, 3), round(lin.kD, 3)) == (110.085, 2.883)


def test_elevator_simulation_matches_site_defaults():
    # reca.lc/linear defaults (2026-12-01): X60 FOC, 2:1, 1 in spool, 5 lb, 90 deg, 60 in,
    # stator 80 A, supply 60 A, 12 V, 0.015 Ohm. Guessed max velocity 134.226 in/s, max
    # acceleration 3005.522 in/s^2, Time to Goal 0.471 s, End Error -0.019 in.
    r = linear.linear(FOC, "2:1", "1 in", "5 lb")
    tr = r.travel
    assert round(tr.max_velocity / IN, 3) == 134.226
    assert round(tr.max_acceleration / IN, 3) == 3005.522
    assert round(tr.seconds, 3) == 0.471 and tr.reached
    assert round(tr.end_error_m / IN, 3) == -0.019


def test_elevator_simulation_behaviour():
    # linear.worker.test.ts L59-114 (reaches the goal) and L169-240 (velocity rises then falls)
    r = linear.linear(FOC, "2:1", "2 in", "10 lb", travel="40 in", stator_limit="120 A")
    rows = r.travel.rows
    assert r.travel.reached and rows[-1]["positionMeters"] == pytest.approx(40 * IN, abs=0.05)
    vel = [row["velocityMetersPerSecond"] for row in rows]
    peak = vel.index(max(vel))
    assert 0 < peak < len(vel) - 1 and vel[peak] > vel[0] and vel[peak] > vel[-1]
    # custom profile limits are used as given
    slow = linear.linear(
        FOC, "2:1", "1 in", "5 lb", max_velocity="1 m/s", max_acceleration="5 m/s^2"
    )
    assert slow.travel.max_velocity == 1 and slow.travel.seconds > r.travel.seconds / 2


def test_phoenix_feedback_units():
    a = arm.arm("Kraken X60", "100:1", "24 in", "5 lb")
    assert a.phoenix["mechanism"]["kP"] == pytest.approx(a.kP * 2 * math.pi)
    assert a.phoenix["rotor"]["kD"] == pytest.approx(a.kD * 2 * math.pi / 100)
    f = flywheel.flywheel("Kraken X60", "2:1", "4 in", "1 lb", "3000 rpm")
    assert f.phoenix["rotor"]["kP"] == pytest.approx(f.kP * 2 * math.pi / 2)
    assert "kP" in f.report() and "V/(rot/s)" in f.report()


@pytest.mark.parametrize(
    "call, message",
    [
        (
            lambda: arm.arm("Kraken X60", "100:1", "24 in", "5 lb", sensor_delay="1.5 ms"),
            "sensor delay 1.5 ms must be a whole number of control periods (1 ms)",
        ),
        (
            lambda: arm.arm("Kraken X60", "100:1", "24 in", "5 lb", q_position="2"),
            "cannot read q_position '2'",
        ),
        (
            lambda: flywheel.flywheel(
                "Kraken X60", "1:1", "4 in", "1 lb", "3000 rpm", control_period="0 ms"
            ),
            "control_period must be more than zero",
        ),
        (
            lambda: linear.linear("Kraken X60", "2:1", "1 in", "5 lb", max_acceleration="5 m/s"),
            "unknown unit 'm/s'",
        ),
        (
            lambda: linear.linear("Kraken X60", "2:1", "1 in", "5 lb", travel="0 in"),
            "travel must be more than zero",
        ),
    ],
)
def test_feedback_bad_input(call, message):
    with pytest.raises(CalcError, match=re.escape(message)):
        call()
