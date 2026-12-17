"""`fly` and `capability` read the `CX joint` / `CX link` / `CX sweep` lines (cortex.concept.rig), on a generic
elevator and arm, the joint bench's rig and a synthetic shooter. Geometry only: where the chain is, not its times."""
import re
from pathlib import Path

import numpy as np
import pytest
from cortex.concept import cx, places, rig
from cortex.concept.field import markers
from cortex.concept.flight import reach
from cortex.concept.flight.fly import piece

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
    assert cx.parse(text("shooter_cx.txt")).rig is None


def test_the_reef_rig_reads_its_chain_and_sweeps():
    r = cx.parse(text("elevator_arm_cx.txt")).rig
    assert r.poses == ["stow", "intake", "l2", "l3", "l4"] and r.shown == "l4"
    assert [j.name for j in r.driven()] == ["elevator.lift", "arm.pivot"]
    assert r.limits["extension_max"] == 18 and r.limits["height_max"] is None
    # the tip of the claw at L4, rebuilt from the lines: CX check place printed 17.3752, 0, 72
    v = r.pose_values("l4")
    tip = r.place(v, "arm.pivot") @ np.r_[r.joints["arm.pivot"].origin + [14, 0, 0], 1]
    assert np.allclose(tip[:3], [17.3752, 0, 72], atol=1e-3)
    assert len(r.sweeps) == 5 and all(sw["ok"] for sw in r.sweeps)
    least = min(r.sweeps, key=lambda sw: float(sw["link_clear_in"]))
    assert float(least["link_clear_in"]) == pytest.approx(4.375) and least["pair"] == "elevator.stage2_r/arm.effector"
    assert r.pose_of("arm_l4") == "l4" and r.pose_of("hood_55") is None


def test_a_held_piece_is_placed_on_the_branch_end_first():
    """An exit with an axis is the piece's leading end in the claw: its centre starts half a piece back, and the robot
    stands so that end is at the target. With the coral 26 deg off the beam every branch scores from at most an inch
    short."""
    c = cx.parse(with_axis(text("elevator_arm_cx.txt"), 26))
    marks = markers.load(GAME)
    pc = piece(GAME, "coral")
    for setting, target in (("arm_l2", "red_reef_f1_a_l2"), ("arm_l4", "red_reef_f1_a_l4")):
        ex = c.settings[setting]
        held = reach.held(ex, pc)
        assert np.linalg.norm(held.p[0] - ex.p[0]) == pytest.approx(pc.length / 2)
        assert np.linalg.norm(held.end[0]) == pytest.approx(pc.length / 2)
        found = reach.search(c, None, marks[target], GAME, at=[(180.0, 0.0), (180.0, 0.0254)])
        assert any(h[3] == setting for h in found["clean"]), reach.describe(found, target)[1]


def test_without_the_axis_the_beam_direction_never_lines_the_coral_up():
    """The surprise of phase 4 (2026-12-08): the generic record's exits carry the claw's direction, and fly
    rightly finds that no coral arrives along a branch."""
    c = cx.parse(text("elevator_arm_cx.txt"))
    mark = markers.load(GAME)["red_reef_f1_a_l4"]
    found = reach.search(c, None, mark, GAME)
    assert not found["clean"]
    assert "not lined up with the peg" in reach.describe(found, "red_reef_f1_a_l4")[1]


def test_the_tests_say_which_setting_they_place_from():
    c = cx.parse(with_axis(text("elevator_arm_cx.txt"), 26))
    marks = markers.load(GAME)
    done, problems = places.results(c, None, marks, GAME)
    assert not problems
    got = {t["name"]: t for t in done}
    assert got["l4"]["setting"] == "arm_l4" and got["l4"]["firm"]
    assert not got["l1"]["firm"] and "cannot" in got["l1"]["text"]          # the claw has no L1 pose

def test_the_p4_joint_bench_adds_the_piece_axis_and_changes_nothing_else():
    new = text("joint_bench_p4_cx.txt").splitlines()
    assert new[0] == "CX bench joints cases_pass:27/27"
    case = next(x for x in new if x.startswith("CX bench place_piece_axis "))
    assert "below_deg:27.01" in case and "below_deg:82.02" in case and case.endswith(" PASS")
    old = [x for x in text("joint_bench_cx.txt").splitlines() if not x.startswith("CX bench joints cases_pass")]
    assert [x for x in new if not x.startswith(("CX bench joints cases_pass", "CX bench place_piece_axis"))] == old


def test_a_telescope_rides_its_arm():
    """A telescope (2026-12-08): a slide whose joint rides on an arm's. Generic numbers: an arm at (-10,0,12) with a
    2-stage 30 in slide along it, its carriage 24 in out. Up and out, the carriage is 24 + 30 in above the pivot."""
    r = rig.parse(text("telescope_cx.txt").splitlines())
    assert [j.name for j in r.driven()] == ["arm.pivot", "tele.lift"]
    v = r.pose_values("up")
    car = r.place(v, "tele.lift") @ np.r_[r.joints["tele.lift"].origin + [24, 0, 0], 1]
    assert np.allclose(car[:3], [-10, 0, 66], atol=1e-9)
    assert v["tele.stage2"] == pytest.approx(15)


def test_the_benchs_telescope_robot_reads_back():
    """The joint bench's whole rig robot with a telescope in its arm chain (case tele_rig, Onshape 2026-12-08, generic
    numbers): its lines parse and the slide rides arm.pivot."""
    r = rig.parse(text("telescope_rig_cx.txt").splitlines())
    assert [j.name for j in r.driven()] == ["arm.pivot", "tele.lift"]
    assert r.joints["tele.lift"].parent == "arm.pivot"
