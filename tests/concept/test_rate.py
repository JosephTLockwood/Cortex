"""The rate budget (cortex/concept/rate): Cerebellum's formulas kept, its motors now cortex.calc's Kraken curves and
the concept's CX motor lines. Numbers checked against Cerebellum's big_shooter report (build/robots/big_shooter/
report.json, 2026-12-05) where the inputs match."""
from pathlib import Path

import pytest
from cortex.calc.motors import Motor, motor
from cortex.calc.source import CalcError
from cortex.concept import cx
from cortex.concept.flight.fly import piece
from cortex.concept.rate import cycles
from cortex.concept.rate.budget import FT, IN, Budget, drive_seconds, power, slots, wheel_for

GAME = "rebuilt_2026"
DATA = Path(__file__).parent / "data"


@pytest.fixture(scope="module")
def hopper_concept():
    return cx.parse((DATA / "archetypes_hopper_cx.txt").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def fuel():
    return piece(GAME, "fuel")


def test_power_matches_cerebellum_with_its_own_kraken_figures(fuel):
    # Cerebellum's motors.yaml kraken_x60 (WCP's table): "4 x kraken_x60 give 2259 W at the wheel (60 A limit, 80% of
    # free speed); a fuel at 20.5 ft/s takes 11 J (40% efficient, ESTIMATED) = 203.8 a second"
    wcp = Motor("Kraken X60 (WCP table)", 6000, 7.09, 366, 2, quantity=4)
    watts = power(wcp, 60, 0.8)
    assert watts == pytest.approx(2259, abs=0.5)
    joules = 0.5 * fuel.mass * (20.5 * FT) ** 2 / 0.4
    assert watts / joules == pytest.approx(203.8, rel=0.005)       # 20.5 ft/s is the report's rounded speed


def test_ctre_dyno_curves_give_a_little_less_than_wcps_table():
    # CTRE's dyno CSV: 6065 rpm free, 7.157 N*m / 374.4 A at stall, 2.83 A free: less torque per amp under the limit
    assert power(motor("Kraken X60", 4), 60, 0.8) == pytest.approx(2221.3, abs=0.1)
    assert power(motor("Kraken X60", 2), 60, 0.8) == pytest.approx(1110.6, abs=0.1)


def test_drive_time_is_cerebellums():
    # big_shooter's report: "drive 2 x 1.7 s (130 in. x 1.4 path factor)" at 4 m/s, 8 m/s^2
    assert drive_seconds(130 * IN * 1.4, 4.0, 8.0) == pytest.approx(1.66, abs=0.01)


def test_motor_slots_come_from_the_concept_not_the_bench(hopper_concept):
    s = slots(hopper_concept)
    assert set(s) == {("intake", "roller"), ("intake", "pivot"), ("hopper", "floor"), ("hopper", "feeder"),
                      ("shooter", "flywheel")}
    assert s[("shooter", "flywheel")].count == 2                  # the concept's 4 lanes (the bench robot's are 3)
    assert s[("hopper", "floor")].kind == "X44" and s[("hopper", "floor")].reduction == 8


def test_only_krakens():
    c = cx.parse("CX concept stand:0,0 heading_deg:0\nCX exit lane:1 p:0,0,1 d:1,0,0 speed:5\n"
                 "CX motor arch:shooter role:flywheel kind:NEO count:2 reduction:1 out_d_in:4")
    with pytest.raises(CalcError, match="unknown motor"):
        _ = slots(c)[("shooter", "flywheel")].motor


def test_the_hopper_concepts_budget(hopper_concept, fuel):
    n = Budget(hopper_concept, GAME, fuel, "red_hub").numbers(22.1 * FT)
    text = "\n".join(t for _, t in n["lines"])
    assert n["intake"] == pytest.approx(6.0)                      # the pack's fuel_intake_rate binds, not the roller
    assert n["roller"] == pytest.approx(117, abs=1)
    assert n["hopper floor"] == pytest.approx(20.6, abs=0.1)      # X44 8:1 on 2 in, 3 FUEL across a 20.4 in bin
    assert n["feeder"] == pytest.approx(57.3, abs=0.1)
    assert n["power"] == pytest.approx(86, abs=0.5)                # 85.9 in the CLI, which flies at 22.13 ft/s
    assert (n["binding"], n["firing"], n["holds"]) == ("hopper floor", pytest.approx(20.6, abs=0.1), 24)
    assert 0.2 < n["spin_up"] < 0.4 and n["recovery"] < 0.05
    assert n["wheel_rpm"] == pytest.approx(2760, abs=10)            # 2754 at 22.10, 2760 at the CLI's 22.13
    assert n["exit"] == pytest.approx(22.1 * FT, abs=0.01)        # the wheel speed was chosen to give it
    assert "WARNING" not in text and "NEO" not in text


def test_a_cycle_from_a_pickup(hopper_concept, fuel):
    b = Budget(hopper_concept, GAME, fuel, "red_hub")
    n = b.numbers(22.1 * FT)
    c, text = b.cycle(n, (0.0, 0.0, 0.0), "here", {"position": (100 * IN / 1.4, 0, 0)})
    assert c["leg"] == pytest.approx(drive_seconds(100 * IN, 4.0, 8.0))
    assert c["total"] == pytest.approx(2 * c["leg"] + 24 / 6.0 + 24 / n["firing"])
    assert "hopper floor limits it" in text


def test_an_unreachable_exit_speed_is_flagged():
    w, ok = wheel_for(200.0, 0.0508, 1.0, 0.227, 0.075, 600.0)
    assert not ok and w == 600.0


def test_tests_yaml_loads_and_a_bad_test_is_reported(tmp_path):
    marks = {"t": {}, "p": {}}
    (tmp_path / "g").mkdir()
    (tmp_path / "g" / "tests.yaml").write_text("tests:\n  ok: {target: t, pickup: p}\n  bad: {target: t, pickup: q}\n")
    got, problems = cycles.load("g", marks, tmp_path)
    assert list(got) == ["ok"] and "missing marker" in problems[0]



def test_a_placed_motors_own_line_is_not_a_slot():
    # Phase B part 3: the detailed intake's cxMotor prints `CX motor <name> X44 face_holes=...` among the concept's
    # lines; only the archetype's `CX motor arch:... role:...` lines are slots
    c = cx.parse("CX concept stand:0,0 heading_deg:0\nCX exit lane:1 p:0,0,1 d:1,0,0 speed:5\n"
                 "CX motor intake_roller X44 face_holes=11 turn_deg:30 bolts_on_holes=4/4 OK\n"
                 "CX motor arch:intake role:roller kind:X44 count:1 reduction:1.875 out_free_rpm:4137.07 out_d_in:2\n")
    assert list(slots(c)) == [("intake", "roller")]
