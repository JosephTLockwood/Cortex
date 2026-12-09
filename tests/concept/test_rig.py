"""Phase 4, step 1: `fly`, `rate` and `report` read the `CX joint` / `CX link` / `CX sweep` / `CX move` lines
(cortex.concept.rig), on the recorded reef concept, the joint bench's rig and the trench records."""
import re
from html import escape as html_escape
from pathlib import Path

import numpy as np
import pytest
from cortex.concept import cx, report, rig
from cortex.concept.field import markers
from cortex.concept.flight import reach
from cortex.concept.flight.fly import piece
from cortex.concept.rate import tests
from cortex.concept.rate.budget import Budget

GAME = "reefscape_2025"
DATA = Path(__file__).parent / "data"


def text(name: str) -> str:
    return (DATA / name).read_text(encoding="utf-8").replace("\r", "")


def bench_rig() -> rig.Rig:
    return rig.parse([x.replace("CX bench rig ", "CX ") for x in text("joint_bench_cx.txt").splitlines()
                      if x.startswith("CX bench rig ")])


def with_axis(src: str, piece_deg: float) -> str:
    """The reef record as the arm prints it now: the held coral's axis, `piece_deg` from the beam, let go downward."""
    out = []
    for ln in src.splitlines():
        m = re.match(r"CX exit .* setting:arm_(\w+)", ln)
        if m:
            a = np.radians({"l2": -53.26, "l3": -53.26, "l4": 55.77}[m[1]] + piece_deg)
            d = np.array([np.cos(a), 0, np.sin(a)])
            d = -d if d[2] > 0 else d
            v = ",".join(f"{x:.4f}" for x in (-d[0], 0.0, d[2]))   # the robot faces -x
            ln = re.sub(r"\bd:\S+", f"d:{v}", ln) + f" axis:{v}"
        out.append(ln)
    return "\n".join(out)


def test_a_shooter_has_no_rig():
        assert cx.parse(text(name)).rig is None


def test_the_reef_rig_reads_its_chain_sweeps_and_moves():
    r = cx.parse(text("reef_elevator_arm_cx.txt")).rig
    assert r.poses == ["stow", "intake", "l2", "l3", "l4"] and r.shown == "l4"
    assert [j.name for j in r.driven()] == ["elevator.lift", "arm.pivot"]
    assert r.limits["extension_max"] == 18 and r.limits["height_max"] is None
    # the tip of the claw at L4, rebuilt from the lines: CX check place printed 17.3752, 0, 72
    v = r.pose_values("l4")
    tip = r.place(v, "arm.pivot") @ np.r_[r.joints["arm.pivot"].origin + [14, 0, 0], 1]
    assert np.allclose(tip[:3], [17.3752, 0, 72], atol=1e-3)
    s = rig.summary(r)
    assert s["sweeps_ok"] == (5, 5)
    gap, move = s["least_gap"]
    assert gap == pytest.approx(4.375) and move["sweep"]["pair"] == "elevator.stage2_r/arm.effector"
    assert r.pose_of("arm_l4") == "l4" and r.pose_of("hood_55") is None


@pytest.mark.parametrize("rec", ["reef", "bench"])
def test_each_joints_time_from_its_motor_line_agrees_with_the_blocks(rec):
    """cortex.calc (ReCalc, current and supply limits) against the block's bang-bang move at 80 A: within 25 % on each
    move's slowest joint, and the same joint is slowest wherever the two differ by more than 10 %."""
    r = cx.parse(text("reef_elevator_arm_cx.txt")).rig if rec == "reef" else bench_rig()
    for m in rig.summary(r)["moves"]:
        blk, calc = m["block"], m["calc"]
        assert blk is not None
        if blk["t_s"] == 0:
            assert calc["t_s"] == 0
            continue
        assert calc["t_s"] == pytest.approx(blk["t_s"], rel=0.25), (m["from"], m["to"])
        times = sorted(blk["joints"].values())
        if times[-1] > 1.1 * times[-2]:
            assert calc["slowest"] == blk["slowest"]


def test_a_cascade_lift_is_timed_on_its_hold_load_and_an_arm_on_what_it_carries():
    r = bench_rig()
    assert r.load_lb(r.joints["elevator.lift"]) == pytest.approx(13.7)   # CX check elevator hold load_lb
    # the arm carries its beam, the wrist's motor (on the arm), the wrist and its effector
    assert r.load_lb(r.joints["arm.pivot"]) == pytest.approx(3.5 + 0.75 + 1 + 3.5)
    assert r.load_lb(r.joints["wrist.pivot"]) == pytest.approx(4.5)
    t, how = r.joint_seconds("elevator.lift", 0, 46)
    assert "cascade" in how and 0.2 < t < 0.6


def test_a_held_piece_is_placed_on_the_branch_end_first():
    """An exit with an axis is the piece's leading end in the claw: its centre starts half a piece back, and the robot
    stands so that end is at the target. With the coral 26 deg off the beam every branch scores robustly from at most
    an inch short."""
    c = cx.parse(with_axis(text("reef_elevator_arm_cx.txt"), 26))
    marks = markers.load(GAME)
    pc = piece(GAME, "coral")
    for setting, target in (("arm_l2", "red_reef_f1_a_l2"), ("arm_l4", "red_reef_f1_a_l4")):
        ex = c.settings[setting]
        held = reach.held(ex, pc)
        assert np.linalg.norm(held.p[0] - ex.p[0]) == pytest.approx(pc.length / 2)
        assert np.linalg.norm(held.end[0]) == pytest.approx(pc.length / 2)
        found = reach.search(c, None, marks[target], GAME, at=[(180.0, 0.0), (180.0, 0.0254)])
        assert any(h[3] == setting for h in found["robust"]), reach.describe(found, target)[1]


def test_without_the_axis_the_beam_direction_never_lines_the_coral_up():
    """The surprise of phase 4 (2026-12-08): the recorded reef concept's exits carry the claw's direction, and fly
    rightly finds that no coral arrives along a branch."""
    c = cx.parse(text("reef_elevator_arm_cx.txt"))
    mark = markers.load(GAME)["red_reef_f1_a_l4"]
    found = reach.search(c, None, mark, GAME)
    assert not found["clean"]
    assert "not lined up with the peg" in reach.describe(found, "red_reef_f1_a_l4")[1]


def test_a_placing_robots_release_is_its_joints_out_and_back_and_the_packs_place_time():
    c = cx.parse(with_axis(text("reef_elevator_arm_cx.txt"), 26))
    pc = piece(GAME, "coral")
    n = Budget(c, GAME, pc, "red_reef_f1_a_l4").numbers(1.0, "arm_l4")
    put = n["placing"]
    assert put["key"] == "reef_l4_place_time" and put["place"] == pytest.approx(1.0)
    assert put["pick"] == "intake" and put["pose"] == "l4"
    assert put["there"]["slowest"] == "elevator.lift"
    assert n["binding"] == "place" and n["firing"] == pytest.approx(1 / put["total"])
    # a shooter keeps its feed
    assert "placing" not in Budget(s, "rebuilt_2026", piece("rebuilt_2026", "fuel"), "red_hub").numbers(7.6)


def test_the_tests_say_which_setting_they_place_from():
    c = cx.parse(with_axis(text("reef_elevator_arm_cx.txt"), 26))
    marks = markers.load(GAME)
    done, problems = tests.results(c, None, marks, GAME)
    assert not problems
    got = {t["name"]: t for t in done}
    assert got["l4"]["setting"] == "arm_l4" and got["l4"]["firm"]
    assert got["l1"]["cycle"] is None          # the claw has no L1 pose
    assert "pickup_time_station" in got["l4"]["text"]


@pytest.mark.slow
def test_the_report_sets_a_joint_robot_beside_a_shooter(tmp_path):
    """No field, but the shooter's reach search takes about a minute: the reef concept's joints section, its joint
    columns, the shooter's dashes."""
    src = tmp_path / "reef_cx.txt"
    src.write_text(with_axis(text("reef_elevator_arm_cx.txt"), 26), encoding="utf-8")
                              "red_reef_f1_a_l4", None, out=tmp_path)
    page = dest.read_text(encoding="utf-8")
    reef, trench = rows
    assert reef["rig"]["sweeps_ok"] == (5, 5) and trench["rig"] is None
    assert reef["height"] == pytest.approx(73.4063) and reef["stowed"] == pytest.approx(42)
    assert "Reef: joints" in page and "Trench: joints" not in page
    for m in reef["rig"]["moves"]:
        assert f"{m['from']} &rarr; {m['to']}" in page
    assert "elevator.stage2_r/arm.effector" in page
    assert f">{reef['rig']['slowest']['calc']['t_s']:.2f}<" in page
    assert "l4: robust from 0 in" in page          # the L4 tip's reach to its branch
    assert "CORAL a second over a cycle" in page and "FUEL" not in page


def test_the_report_shows_a_joint_robots_sweeps_and_motion_times(tmp_path):
    """The fast half of the page test: one joint robot, no field."""
    src = tmp_path / "reef_cx.txt"
    src.write_text(with_axis(text("reef_elevator_arm_cx.txt"), 26), encoding="utf-8")
    dest, (reef,) = report.write([f"{src}=Reef"], GAME, "red_reef_f1_a_l4", None, out=tmp_path)
    page = dest.read_text(encoding="utf-8")
    assert "Least gap" in page and "Slowest move" in page and "Block's time" in page
    for m in reef["rig"]["moves"]:
        assert f"{m['from']} &rarr; {m['to']}" in page
        if m["block"]["t_s"]:
            assert f">{m['block']['t_s']:.2f}<" in page
    for name, j in reef["rig"]["joints"].items():
        assert f">{html_escape(name)}</th>" in page and f">{j['longest_s']:.2f}" in page


# ---- phase 4, step 2: the dry run's three REEFSCAPE concepts, recorded in Onshape (Cortex Library workspace,
# "Archetypes P4", 2026-12-08) --------------------------------------------------------------------------------------


def test_the_p4_joint_bench_adds_the_piece_axis_and_changes_nothing_else():
    new = text("joint_bench_p4_cx.txt").splitlines()
    assert new[0] == "CX bench joints cases_pass:27/27"
    case = next(x for x in new if x.startswith("CX bench place_piece_axis "))
    assert "below_deg:27.01" in case and "below_deg:82.02" in case and case.endswith(" PASS")
    old = [x for x in text("joint_bench_cx.txt").splitlines() if not x.startswith("CX bench joints cases_pass")]
    assert [x for x in new if not x.startswith(("CX bench joints cases_pass", "CX bench place_piece_axis"))] == old


def test_concept_a_is_the_phase_2_reef_concept_with_the_corals_axis():
    a, old = text(DRY["a"]).splitlines(), text("reef_elevator_arm_cx.txt").splitlines()
    def rest(lines):
        return [x for x in lines if not x.startswith(("CX check place", "CX exit", "CX concept", "CX hold", "CX look"))]
    assert rest(a) == rest(old)
    assert all("axis:" in x for x in a if x.startswith("CX exit"))


@pytest.mark.parametrize("key", ["a", "b", "c"])
def test_the_dry_runs_concepts_sweep_clean(key):
    r = cx.parse(text(DRY[key])).rig
    s = rig.summary(r)
    assert s["sweeps_ok"] == (5, 5)
    assert s["least_gap"][0] > 1.5
    warnings = [x for x in text(DRY[key]).splitlines() if "WARNING" in x]
    if key == "c":   # the coral is 11 to 12 deg off every branch; the shoulder's motor sticks out the back stowed
        assert len(warnings) == 4
        assert sum(x.startswith("CX check place") for x in warnings) == 3
    else:
        assert not warnings


def test_the_dry_runs_verdicts_on_the_branches():
    """No field (fast): A, B and C place robustly on L2 to L4. C's coral is 11 to 12 deg off each BRANCH: the old
    peg rule held the arrival to 11.2 deg, the slack of a CORAL seated on the BRANCH, and let C score only L3; the
    rule became "the tip enters the bore, within PEG_TILT_MAX_DEG" (2026-12-08)."""
    marks = markers.load(GAME)
    got = {}
    for key, name in DRY.items():
        done, _ = tests.results(cx.parse(text(name)), None, marks, GAME)
        got[key] = {t["name"] for t in done if t["cycle"] and t["firm"]}
    assert got == {"a": {"l2", "l3", "l4"}, "b": {"l2", "l3", "l4"}, "c": {"l2", "l3", "l4"}}


def test_a_telescope_rides_its_arm_and_slows_it_out():
    """A telescope (2026-12-08): a slide whose joint rides on an arm's. Generic numbers: an arm at (-10,0,12) with a
    2-stage 30 in slide along it, 10 lb at its carriage 24 in out. Up and out, the carriage is 24 + 30 in above the
    pivot; the arm's load radius is taken where the carriage is (10 lb at 54 in, 4 lb beam at 11.5: 49.9 in), so
    the arm swings slower extended than retracted, and the slide is timed on its own motor line, lifting."""
    r = rig.parse(text("telescope_cx.txt").splitlines())
    assert [j.name for j in r.driven()] == ["arm.pivot", "tele.lift"]
    v = r.pose_values("up")
    car = r.place(v, "tele.lift") @ np.r_[r.joints["tele.lift"].origin + [24, 0, 0], 1]
    assert np.allclose(car[:3], [-10, 0, 66], atol=1e-9)
    assert v["tele.stage2"] == pytest.approx(15)
    arm = r.joints["arm.pivot"]
    assert r.arm_reach_in(arm) == pytest.approx(np.sqrt((10 * 24**2 + 4 * 11.5**2) / 14), rel=1e-6)
    assert r.arm_reach_in(arm, v) == pytest.approx(np.sqrt((10 * 54**2 + 4 * 11.5**2) / 14), rel=1e-6)
    swing_in = r.joint_seconds("arm.pivot", 0, 90)[0]
    swing_out, how = r.joint_seconds("arm.pivot", 0, 90, r.arm_reach_in(arm, v))
    assert swing_out > 1.3 * swing_in and "slide out" in how
    m = r.move_seconds("out", "up")
    assert m["joints"]["tele.lift"] == (0.0, "still") and "slide out" in m["joints"]["arm.pivot"][1]
    t, how = r.joint_seconds("tele.lift", 0, 30)
    assert t > 0 and "cascade" in how and "12.0 lb" in how


def test_the_benchs_telescope_robot_reads_back():
    """The joint bench's whole rig robot with a telescope in its arm chain (case tele_rig, Onshape 2026-12-08, generic
    numbers): its lines parse, the slide rides arm.pivot, and the arm swinging up with the slide out is timed with it
    out. Onshape's own move lines time that swing 0.448 s against 0.377 s here (the reef concept's arm differs ~10%)."""
    r = rig.parse(text("telescope_rig_cx.txt").splitlines())
    assert [j.name for j in r.driven()] == ["arm.pivot", "tele.lift"]
    assert r.joints["tele.lift"].parent == "arm.pivot"
    m = r.move_seconds("out", "up")
    assert m["slowest"] == "arm.pivot" and "slide out" in m["joints"]["arm.pivot"][1]
    assert 0.3 < m["t_s"] < 0.5


    4 to 5 in short of the branch, so each place check warns, and fly scores L2 and L4 robustly and L3 only cleanly
    telescope's base rails in the arm's torque (tele_base_on_arm, 33/33). Phase 4b re-recorded D on Archetypes P6
    with its release gap (6.7 in): every place check is OK, the coral's path passing 0.9 to 2.7 in from the target
    after 2.6 to 4.6 in; its other poses (ground coral, algae, NET, PROCESSOR) give 15 moves."""
    places = [x for x in lines if x.startswith("CX check place")]
    assert len(places) == 3 and all(x.endswith(" OK") and "release_gap_in:6.7" in x for x in places)
    marks = markers.load(GAME)
    got = {}
        done, _ = tests.results(cx.parse(text(name)), None, marks, GAME)
        got[key] = {t["name"] for t in done if t["cycle"] and t["firm"]}
    assert got == {"d": {"l2", "l4"}, "e": {"l2", "l3", "l4"}}
    bench = text("joint_bench_p5_cx.txt").splitlines()
    assert bench[0] == "CX bench joints cases_pass:33/33"
    assert any(x.startswith("CX bench tele_base_on_arm ") and x.endswith(" PASS") for x in bench)
