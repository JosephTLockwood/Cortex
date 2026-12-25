"""A real mechanism started from a rough robot (docs/plan.md, step 8b): nobody types a size twice."""
import math

import pytest
from cortex import concept, paths
from cortex.concept import launch, pack, real_check, side_view, start
from cortex.concept.sc_design import run

needs_app = pytest.mark.skipif(launch.solidcraft() is None, reason="SolidCraft is not installed")
ARM = '''    c = ("pivot_x", "pivot_low")
    for side, y, out in (("left", ("3 in", "3 in + plate_t"), ("3.75 in", "3.75 in + plate_t")),
                         ("right", ("-3 in - plate_t", "-3 in"), ("-3.75 in - plate_t", "-3.75 in"))):
        k.sheet(f"Arm plate {side}", [(f"pivot_x + {a} in", f"pivot_low + {b} in") for a, b in
                                      ((-1, -1.2), (9, -1.2), (9, 1.2), (-1, 1.2))], y)
        k.sheet(f"Lift plate {side}", [(f"pivot_x + {a} in", f"pivot_low + {b} in") for a, b in
                                       ((-1, -1), (1, -1), (1, 1), (-1, 1))], out)
    k.tube("Arm tube", 1, [("pivot_x + 6 in", "pivot_x + 8 in"), ("-3 in", "3 in"),
                           ("pivot_low - 0.5 in", "pivot_low + 0.5 in")])
    for side, s in (("left", 1), ("right", -1)):
        k.tube_end("Arm part", "Arm tube", s, f"Arm plate {side}", f"arm tube {side}")
    k.dead_axle("Lift", c, [(f"Lift plate {s}", f"Arm plate {s}") for s in ("left", "right")], "pivot")
    k.own("Arm part", "Arm plates", ["Arm plate left", "Arm plate right"], "T-01", "Arm plate, 1/4 in")
    k.own("Lift", "Lift plates", ["Lift plate left", "Lift plate right"], "T-02", "Lift plate, 1/4 in")
    k.own("Arm part", "Arm tubes", ["Arm tube"], "T-03", "Arm tube, WCP-0922 cut to length")

'''
MARK = "    # the outermost first"


@pytest.fixture
def work(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "WORK", tmp_path)
    monkeypatch.setattr(concept, "__path__", list(concept.__path__))
    return tmp_path


def test_a_name_that_can_not_be_a_file_and_one_that_is_taken(work):
    for name in ("2nd_arm", "my arm", "class"):
        with pytest.raises(side_view.Refused, match="can't be a file's name"):
            start.new("any", "any", name)
    with pytest.raises(side_view.Refused, match="already a file arm_drive"):
        start.new("any", "any", "arm_drive")


@needs_app
@pytest.mark.parametrize(("game", "idea", "joints"), [
    ("crescendo_2024", "low_arm", 1), ("crescendo_2024", "straight_through", 0), ("crescendo_2024", "turntable", 2),
    ("rebuilt_2026", "over_bumper", 3), ("reefscape_2025", "lift_arm", 3)])
def test_every_joint_is_where_the_rough_robot_has_it(work, game, idea, joints):
    name = f"started_{game}_{idea}"
    file = start.new(game, idea, name)
    assert all(len(line) < 125 for line in file.read_text(encoding="utf-8").splitlines())
    m = side_view.robot_file(name)
    # the folding intake's three hinges turn together, so none of them is turned alone; every other robot's may be
    alone = {"low_arm": 1, "straight_through": 0, "turntable": 1, "over_bumper": 0, "lift_arm": 1}
    assert len(m.MOVES) == alone[idea]
    one = side_view.load(pack.GAMES / game / f"{idea}.yaml", game)

    def places(first, poses):
        todo = [c for p in poses for c in (("parameters.change", {"changes": p}), ("joint.list", {}))]
        return [{j["name"]: j for j in got["joints"]} for got in run([*first, *todo])[len(first) + 1::2]]

    rough = places(side_view.commands(one), [{"show": i} for i in range(1, len(one.spots) + 1)])
    real = places(m.build().todo, m.POSES.values())
    for a, b in zip(rough, real, strict=bool(joints)):
        assert len(b) == joints
        for n, j in b.items():
            here, there = j["frame_b"]["origin"], a[n]["frame_b"]["origin"]
            assert math.dist(here[::2], there[::2]) < 0.01                       # mm, seen from the side
            assert j["values"][-1]["value"] == pytest.approx(a[n]["values"][-1]["value"], abs=0.01)


@needs_app
def test_a_started_arm_becomes_a_real_one_that_passes_the_check(work):
    file = start.new("reefscape_2025", "lift_arm", "started_arm", ["Lift", "Arm part"])
    text = file.read_text(encoding="utf-8")
    assert text.count(MARK) == 1
    file.write_text(text.replace(MARK, ARM + MARK), encoding="utf-8")
    m = side_view.robot_file("started_arm")
    k = start.make(m, "started_arm", work / "out", work / "lib")
    assert k.problems == [] and len(k.items) == 27
    assert real_check.check(m, work / "out" / "started_arm.sc").bad == []
    assert (work / "out" / "parts.csv").exists() and len(list((work / "out" / "laser").iterdir())) == 2


@needs_app
def test_a_start_file_with_no_parts_yet_is_made_and_is_not_called_good(work):
    start.new("crescendo_2024", "low_arm", "still_empty")
    m = side_view.robot_file("still_empty")
    assert start.make(m, "still_empty", work / "out", work / "lib").problems == []
    bad = real_check.check(m, work / "out" / "still_empty.sc").bad
    assert len(bad) == 1 and "nothing to check yet" in bad[0]


@needs_app
def test_a_size_the_rough_robot_lost_and_a_part_it_never_had(work):
    with pytest.raises(side_view.Refused, match="no longer has: no_such_size"):
        start.begin(("crescendo_2024", "low_arm"), ["hinge_x", "no_such_size"], {}, None, [])
    with pytest.raises(side_view.Refused, match="no moving part Wing"):
        start.new("crescendo_2024", "low_arm", "wing", ["Wing"])
