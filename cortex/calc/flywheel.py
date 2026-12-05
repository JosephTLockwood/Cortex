"""Flywheel calculator: spin-up time, shot and recovery for a shooter wheel driven by Krakens.

Port of ReCalc's flywheel (app/lib/math/flywheel.worker.ts, app/lib/math/ballShot.ts,
app/routes/flywheel.tsx) and the WPILib simulation under it (ReCalc
wpilib/patches/wpilibc/wasm/flywheel_sim.h, WPILib FlywheelSim) at the commits in
`cortex.calc.source` and `cortex.calc.wpilib`.

Inertia (flywheel.tsx L266-345): a wheel is a solid disc, J = m r^2 / 2; an extra flywheel geared
to the shooter adds J / ratio^2; the ball is a solid sphere, J = 2/5 m r^2. The simulation spins
the wheel up at 12 V stator voltage under current limits and battery sag until it reaches the
target (capped at free speed / reduction, flywheel.tsx L417-426). The shot (ballShot.ts) conserves
angular momentum between wheel and ball; recovery is a second spin-up from the speed after the
shot.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from cortex.calc import quantities as q
from cortex.calc.control import feedback_gains
from cortex.calc.motors import Motor, phoenix_gains, phoenix_lines
from cortex.calc.motors import motor as get_motor
from cortex.calc.source import CalcError, cite, positive_mm
from cortex.calc.source import ratio as read_ratio
from cortex.calc.wpilib import (
    DCMotor,
    SinglePoleIIR,
    battery_voltage,
    clamp_voltage,
    decimate,
    rkdp,
    sgn,
    supply_current,
)

TIMEOUT_S = 3.0  # flywheel.worker.ts L16


def angular_velocity_plant(m: DCMotor, j: float, gearing: float) -> tuple[float, float]:
    """(A, B) of Models::AngularVelocityFromPhysicalConstants (Models.hpp L59-76)."""
    return (-(gearing**2) * m.Kt / (m.Kv * m.R * j), gearing * m.Kt / (m.R * j))


def simulate_flywheel(
    m: DCMotor,
    gearing: float,
    j: float,
    target: float,
    stator_limit: float,
    supply_limit: float,
    stator_voltage: float,
    battery_resistance: float,
    battery_voltage_v: float,
    efficiency: float,
    initial: float = 0.0,
    sim_timestep: float = 0.0005,
    decimation: int = 10,
    max_sim_seconds: float = TIMEOUT_S,
    filter_time_constant: float = 0.1,
) -> list[dict]:
    """ReCalc SimulateFlywheelImpl (flywheel_sim.h L97-236) with EfficiencyFlywheelSim (L30-57).

    `target` and `initial` in rad/s at the wheel; limits are totals. Returns ReCalc's rows.
    """
    if (
        decimation <= 0
        or sim_timestep <= 0
        or max_sim_seconds <= 0
        or gearing <= 0
        or j <= 0
        or efficiency <= 0
        or battery_voltage_v <= 0
    ):
        return []
    a, b = angular_velocity_plant(m, j, gearing)
    sim_gearing = -m.Kv * a / b  # FlywheelSim.cpp L35: the gearing GetCurrentDraw uses

    def f(x, u):  # flywheel_sim.h L44-53
        return ((a * x[0] + b * u) * efficiency,)

    x = (initial,)
    v_in = battery_voltage_v
    filt = SinglePoleIIR(filter_time_constant, sim_timestep, battery_voltage_v)
    states: list[dict] = []
    t = energy = 0.0
    while x[0] < target:
        v_back = x[0] * gearing / m.Kv if m.Kv > 0 else 0.0
        vs = v_in
        v = clamp_voltage(stator_voltage, v_back, m.R, stator_limit, supply_limit, vs)
        x = rkdp(f, x, v, sim_timestep)
        t += sim_timestep
        stator = m.current(x[0] * sim_gearing, v) * sgn(v)  # FlywheelSim.cpp L58-65
        supply = supply_current(stator, v, vs)
        energy += supply * vs * sim_timestep
        filtered = filt(battery_voltage(battery_voltage_v, battery_resistance, supply))
        states.append(
            {
                "angularVelocityRadPerSec": x[0],
                "statorCurrentDrawAmps": stator,
                "supplyCurrentDrawAmps": supply,
                "timeSeconds": t,
                "batteryVoltageVolts": filtered,
                "motorAppliedVoltageVolts": v,
                "motorRpm": x[0] * gearing * 60.0 / (2.0 * math.pi),
                "energyJoules": energy,
                "success": True,
            }
        )
        v_in = filtered
        if t > max_sim_seconds:
            states[-1]["success"] = False
            break
    return decimate(states, decimation)


def flywheel_feedforward(m: DCMotor, gearing: float, j: float, efficiency: float) -> dict:
    """ReCalc ComputeFlywheelFeedforwardGainsCore (feedforward_gains.h L139-155)."""
    if gearing <= 0 or j <= 0 or efficiency <= 0:
        return {"kV": 0.0, "kA": 0.0, "kG": 0.0}
    a, b = angular_velocity_plant(m, j, gearing)
    return {"kV": -a / b, "kA": (1.0 / b) / efficiency, "kG": 0.0}


def flywheel_feedback(m: DCMotor, gearing, j, efficiency, q_velocity, r_volts, dt, delay) -> float:
    """ReCalc ComputeFlywheelFeedbackGainsCore (feedback_gains.h L158-183): kP V*s/rad."""
    if dt <= 0 or q_velocity <= 0 or r_volts <= 0:
        return 0.0
    a, b = angular_velocity_plant(m, j, gearing)
    k = feedback_gains([[a * efficiency]], [[b * efficiency]], [q_velocity], r_volts, dt, delay)
    return k[0][0]


# --- the shot: app/lib/math/ballShot.ts ------------------------------------------------------


def _result(w_f, v_bf, w_bf, i_w, w_i, m_b, i_b) -> dict:
    """ballShot.ts L23-44."""
    return {
        "exit_velocity": v_bf,
        "exit_spin_rpm": w_bf * 60 / (2 * math.pi),
        "post_shot_omega": w_f,
        "ball_energy": 0.5 * m_b * v_bf * v_bf + 0.5 * i_b * w_bf * w_bf,
        "wheel_energy_lost": 0.5 * i_w * (w_i * w_i - w_f * w_f),
    }


_ZERO = {
    "exit_velocity": 0.0,
    "exit_spin_rpm": 0.0,
    "post_shot_omega": 0.0,
    "ball_energy": 0.0,
    "wheel_energy_lost": 0.0,
}


def _raw_single(w_i, r_w, i_w, m_b, r_b, i_b, v_bi, w_bi):
    """ballShot.ts L53-79."""
    if i_w == 0 or r_w == 0 or w_i == 0:
        return None
    d = 4 * i_w * r_b * r_b + i_b * r_w * r_w + m_b * r_w * r_w * r_b * r_b
    if d == 0:
        return None
    w_f = (
        4 * i_w * r_b * r_b * w_i + 2 * i_b * r_w * r_b * w_bi + 2 * m_b * r_w * r_b * r_b * v_bi
    ) / d
    v_bf = (r_w / 2) * w_f
    return w_f, v_bf, (v_bf / r_b if r_b != 0 else 0)


def _raw_dual(w_1i, r_w1, i_w, m_b, r_b, i_b, r_w2, g, v_bi, w_bi):
    """ballShot.ts L81-112."""
    if i_w == 0 or r_w1 == 0 or w_1i == 0:
        return None
    a, b = r_w1 + g * r_w2, r_w1 - g * r_w2
    d = 4 * i_w + (b * b * i_b / (r_b * r_b) if r_b != 0 else 0) + a * a * m_b
    if d == 0:
        return None
    ib_rb = i_b / r_b if r_b != 0 else 0
    w_f = (4 * i_w * w_1i + 2 * b * ib_rb * w_bi + 2 * a * m_b * v_bi) / d
    return w_f, (a / 2) * w_f, ((b / (2 * r_b)) * w_f if r_b != 0 else 0)


def shot(
    mode: str,
    omega: float,
    r_w: float,
    i_w: float,
    m_b: float,
    r_b: float,
    i_b: float,
    v_bi: float = 0.0,
    w_bi: float = 0.0,
    r_w2: float | None = None,
    g: float = 0.0,
) -> dict:
    """ballShot.ts computeShotResult (L206-243): SI in, SI out (exit_velocity m/s, energy J)."""
    if mode == "single-hooded":
        raw = _raw_single(omega, r_w, i_w, m_b, r_b, i_b, v_bi, w_bi)
    elif mode in ("dual-shooter", "compound"):
        if r_w2 is None:
            return dict(_ZERO)
        if mode == "compound":  # L114-161: a single-hooded contact, then a dual one
            mid = _raw_single(omega, r_w, i_w, m_b, r_b, i_b, v_bi, w_bi)
            if mid is None:
                return dict(_ZERO)
            raw = _raw_dual(mid[0], r_w, i_w, m_b, r_b, i_b, r_w2, g, mid[1], mid[2])
        else:
            raw = _raw_dual(omega, r_w, i_w, m_b, r_b, i_b, r_w2, g, v_bi, w_bi)
    else:
        raise CalcError(
            f"unknown shooter mode {mode!r}: use single-hooded, dual-shooter or compound"
        )
    return dict(_ZERO) if raw is None else _result(*raw, i_w, omega, m_b, i_b)


# --- API -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class SpinUp:
    seconds: float
    reached: bool
    peak_stator_a: float
    peak_supply_a: float
    rows: list[dict]


@dataclass(frozen=True)
class FlywheelResult:
    motor: Motor
    reduction: float
    moment_of_inertia: float  # kg*m^2 at the shooter
    target_rpm: float  # after the free-speed cap
    spin_up: SpinUp
    kV: float  # V per rad/s at the shooter
    kA: float
    kP: float  # V per rad/s of speed error (velocity-loop LQR with latency compensation)
    shot: dict | None = None  # exit_velocity (m/s), exit_spin_rpm, post_shot_omega (rad/s), ...
    recovery: SpinUp | None = None
    source: str = cite("app/lib/math/flywheel.worker.ts", "64-154")

    @property
    def phoenix(self) -> dict:
        """Gains in CTRE's units: {"rotor": ..., "mechanism": ...} (motors.phoenix_gains).

        A velocity loop: its kP (V per rad/s) converts like kV, and is Phoenix's velocity-loop
        kP in V per rot/s.
        """
        return phoenix_gains(
            self.kV, self.kA, 0.0, 2 * math.pi, self.reduction, kd=self.kP, kd_name="kP"
        )

    def report(self) -> str:
        su = self.spin_up
        lines = [
            f"Flywheel, {self.motor.quantity} x {self.motor.name}, {self.reduction:g}:1, "
            f"J {self.moment_of_inertia * 1e4:.2f} kg*cm^2, target {self.target_rpm:.0f} rpm",
            f"  spin-up {su.seconds:.3f} s{'' if su.reached else ' (timed out)'}, peak stator "
            f"{su.peak_stator_a:.1f} A, peak supply {su.peak_supply_a:.1f} A",
            *phoenix_lines(self.phoenix, self.reduction),
            f"  (SI at the shooter: kV {self.kV:.5f} V*s/rad, kA {self.kA:.6f} V*s^2/rad, "
            f"kP {self.kP:.5f} V*s/rad)",
        ]
        if self.shot:
            s = self.shot
            lines.append(
                f"  shot: exit {s['exit_velocity'] / 0.3048:.2f} ft/s, wheel drops to "
                f"{s['post_shot_omega'] * 30 / math.pi:.0f} rpm, recovery "
                f"{self.recovery.seconds:.3f} s"
            )
        return "\n".join(lines)


def _spin(rows) -> SpinUp:
    if not rows:
        return SpinUp(0.0, True, 0.0, 0.0, [])
    return SpinUp(
        rows[-1]["timeSeconds"],
        rows[-1]["success"],
        max(abs(r["statorCurrentDrawAmps"]) for r in rows),
        max(abs(r["supplyCurrentDrawAmps"]) for r in rows),
        rows,
    )


def flywheel(
    motor: str | Motor,
    reduction: str,
    wheel_diameter: str,
    wheel_weight: str,
    target_speed: str,
    *,
    quantity: int = 1,
    extra_flywheel: tuple | None = None,
    ball: tuple | None = None,
    stator_limit: str = "80 A",
    supply_limit: str = "60 A",
    efficiency: str = "100 %",
    supply_voltage: str = "12.6 V",
    battery_resistance: str = "0.015 Ohm",
    q_velocity: str = "50 rpm",
    r_volts: str = "12 V",
    control_period: str = "1 ms",
    sensor_delay: str = "1 ms",
) -> FlywheelResult:
    """A shooter wheel spun by `quantity` Krakens through `reduction` (motor:wheel, "1:1").

    `extra_flywheel` = (diameter, weight, ratio of flywheel turns to shooter turns, e.g. "2:1")
    adds a geared flywheel; `ball` = (diameter, weight) adds a single-hooded shot and recovery.
    Defaults are ReCalc's Flywheel page defaults (app/routes/flywheel.tsx L91-123), except the
    quantity (1 here). Current limits are per motor. kP is a velocity-loop LQR gain
    (tolerances `q_velocity`, `r_volts`, at `control_period`, compensated for `sensor_delay`;
    flywheel.tsx L139-142).
    """
    mot = get_motor(motor, quantity) if isinstance(motor, str) else motor.times(quantity)
    g = read_ratio(reduction, "reduction")
    r_w = positive_mm(wheel_diameter, "wheel_diameter") / 2000
    j = q.mass(wheel_weight, "wheel_weight") * r_w * r_w / 2
    if extra_flywheel is not None:
        if len(extra_flywheel) != 3:
            raise CalcError("extra_flywheel must be (diameter, weight, flywheel:shooter ratio)")
        r_f = positive_mm(extra_flywheel[0], "extra_flywheel diameter") / 2000
        fr = read_ratio(extra_flywheel[2], "extra_flywheel ratio")
        j += q.mass(extra_flywheel[1], "extra_flywheel weight") * r_f * r_f / 2 / (fr * fr)
    target = q.speed_rpm(target_speed, "target_speed")
    cap = mot.free_speed / g
    target = min(target, cap)
    stator = q.current(stator_limit, "stator_limit") * mot.quantity
    supply = q.current(supply_limit, "supply_limit") * mot.quantity
    eff = q.percent(efficiency)
    vs = q.voltage(supply_voltage, "supply_voltage")
    rb = q.resistance(battery_resistance, "battery_resistance")
    dc = DCMotor.from_motor(mot)
    sim = (dc, g, j, target, stator, supply, 12.0, rb, vs, eff)
    spin = _spin(simulate_flywheel(*sim))
    ff = flywheel_feedforward(dc, g, j, eff)
    kp = flywheel_feedback(
        dc,
        g,
        j,
        eff,
        q.positive(q_velocity, "angular_speed", "q_velocity"),
        q.voltage(r_volts, "r_volts"),
        q.positive(control_period, "time", "control_period"),
        q.positive(sensor_delay, "time", "sensor_delay", allow_zero=True),
    )
    shot_r = recovery = None
    if ball is not None:
        if len(ball) != 2:
            raise CalcError("ball must be (diameter, weight)")
        r_b = positive_mm(ball[0], "ball diameter") / 2000
        m_b = q.mass(ball[1], "ball weight")
        shot_r = shot("single-hooded", target, r_w, j, m_b, r_b, 0.4 * m_b * r_b * r_b)
        recovery = _spin(simulate_flywheel(*sim, initial=shot_r["post_shot_omega"]))
    return FlywheelResult(
        mot, g, j, target * 30 / math.pi, spin, ff["kV"], ff["kA"], kp, shot_r, recovery
    )
