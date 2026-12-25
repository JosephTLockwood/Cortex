"""The 2D side view drives the 3D model (roadmap S1 and S2), for both robots: changes in a row to one saved design,
each measured here and not by the code that made the change; what is refused; and that a stale joint is noticed."""
import math
import shutil
from concurrent.futures import ThreadPoolExecutor

import pytest
from cortex.concept import launch, side_view
from cortex.concept.kit import Kit
from cortex.concept.sc_design import MM, Design, Failed, run

GAME = "reefscape_2025"
FOLDER = side_view.pack.GAMES / GAME
IDEAS = ("side_view", "lift_shooter")
pytestmark = pytest.mark.skipif(launch.solidcraft() is None, reason="SolidCraft is not installed")
BUMPER = 0.086 / 0.0254

# (dimensions, spot to show, the spot on show, where the arm's tip has to be: worked out by hand)
ARM_CHANGES = [
    ({"l2_z": "35 in"}, None, "l2", (13 + BUMPER + 1.625, 35)),
    ({"arm": "28 in"}, None, "l2", (13 + BUMPER + 1.625, 35)),
    ({"pivot_x": "-6 in"}, None, "l2", (13 + BUMPER + 1.625, 35)),
    ({}, "l4", "l4", (13 + BUMPER + 1.125, 72)),
    ({"l4_z": "74 in"}, None, "l4", (13 + BUMPER + 1.125, 74)),
    ({"pivot_low": "14 in", "travel": "54 in"}, None, "l4", (13 + BUMPER + 1.125, 74)),
    ({"arm": "24.5 in"}, "l3", "l3", (13 + BUMPER + 1.625, 47.625)),
    ({"l3_z": "44 in"}, None, "l3", (13 + BUMPER + 1.625, 44)),
    ({"bumper": "3 in"}, None, "l3", (17.625, 44)),
    ({"frame_front": "12 in"}, None, "l3", (16.625, 44)),
    ({"pivot_x": "-2 in", "arm": "23 in", "l2_z": "30 in"}, "l2", "l2", (16.625, 30)),
]
# typed one after another, as in the window: plain parameter changes, `show` among them
TYPED = {
    "side_view": [{"l2_z": "35 in"}, {"arm": "28 in"}, {"pivot_x": "-6 in"}, {"show": "3"}, {"l4_z": "70 in"},
                  {"pivot_low": "14 in"}, {"show": "2"}, {"bumper": "3 in"}],
    "lift_shooter": [{"shooter_x": "5 in"}, {"show": "4"}, {"tilt": "25 deg"}, {"lift_low": "24 in"},
                     {"l4_over": "4 in"}, {"show": "3"}, {"l3_top": "50 in"}, {"bumper": "3 in"}, {"show": "2"},
                     {"tilt": "38 deg"}, {"coral_len": "11 in"}, {"show": "1"}, {"lift_low": "23.5 in"}],
}


def idea(name):
    return side_view.load(FOLDER / f"{name}.yaml", GAME)


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """Both designs as built, and how SolidCraft measured them."""
    folder = tmp_path_factory.mktemp("side_view")
    with ThreadPoolExecutor(2) as pool:
        return dict(zip(IDEAS, pool.map(lambda n: (folder / f"{n}.sc", side_view.build(folder / f"{n}.sc", idea(n))),
                                        IDEAS), strict=True))


@pytest.fixture
def copy(built, tmp_path):
    return lambda name: shutil.copy(built[name][0], tmp_path / f"{name}.sc")


# --- measured off the solids' centres of mass, not off the faces side_view reads
def look(name):
    bodies = ["Hub", "Arm"] if name == "side_view" else ["Coral"]
    return [("sketch.inspect", {"sketch": "Side"}), ("parameters.list", {"filter": "user"}),
            *(("inspect.center_of_mass", {"bodies": [b]}) for b in bodies)]


def seen(name, got):
    """(sketch point, 3D point) of the spot on show: the arm's tip, or the middle of the coral."""
    lines = [c for c in got[0]["curves"] if not c["construction"]]
    show = next(p["value"] for p in got[1]["parameters"] if p["name"] == "show")
    line, mass = lines[round(show) - 1], [[r["center"][i] / MM for i in (0, 2)] for r in got[2:]]
    a, b = ([v / MM for v in line[e]] for e in ("start_at", "end_at"))
    if name == "side_view":
        return b, [2 * arm - hub for hub, arm in zip(*mass, strict=True)]
    return [(p + q) / 2 for p, q in zip(a, b, strict=True)], mass[0]


def test_every_number_says_where_it_came_from():
    i = idea("lift_shooter")
    assert [i.dims[f"{s}_top"] for s in ("l2", "l3", "l4")] == ["31.875 in", "47.625 in", "72 in"]
    assert all("manual p. 24" in i.notes[f"{s}_top"] for s in ("l2", "l3", "l4"))
    assert "GUESS" in i.notes["bumper"] and "manual p. 33" in i.notes["coral_len"]
    worked_out = {"l2_x", "l2_z", "l3_x", "l3_z", "l4_x", "l4_z"}
    assert set(i.dims) - set(i.notes) == worked_out


@pytest.mark.parametrize("name", IDEAS)
def test_dimensions_typed_in_one_after_another_never_leave_the_3d_behind(copy, name):
    """What the window does: plain parameter changes, no joint solved again, the 3D measured straight after each."""
    todo = [step for c in TYPED[name] for step in [("parameters.change", {"changes": c}), *look(name)]]
    got, n = run(todo, copy(name)), 1 + len(look(name))
    for i, c in enumerate(TYPED[name]):
        sketch, model = seen(name, got[i * n + 1:(i + 1) * n])
        assert math.dist(sketch, model) < 0.001, c


def test_ten_changes_in_a_row_put_the_arms_tip_where_it_should_be(copy):
    design = copy("side_view")
    assert sum(bool(dims) for dims, *_ in ARM_CHANGES) == 10       # and one that only turns to another spot
    for dims, show, _, want in ARM_CHANGES:
        found = side_view.change(design, dims, show)
        sketch, model = seen("side_view", run(look("side_view"), design))
        assert math.dist(sketch, want) < 0.001 and math.dist(sketch, model) < 0.001, dims
        assert len(found) == 3


def test_the_coral_points_down_the_branch_and_nothing_overlaps(built):
    path, found = built["lift_shooter"]
    assert [s.name for s in found] == ["load", "l2", "l3", "l4"]
    assert all(s.angle == pytest.approx(-35) and s.miss < 0.001 for s in found)
    # by hand: the middle of the L2 BRANCH's end, then back up its own line to the shooter
    t = math.radians(35)
    tip = 13 + BUMPER + 1.625 - 0.83 * math.sin(t), 31.875 - 0.83 * math.cos(t)
    middle = [sum(v) / 2 for v in zip(*found[1].model, strict=True)]
    assert middle == pytest.approx([6.5, tip[1] + (tip[0] - 6.5) * math.tan(t)], abs=0.001)
    assert side_view.overlaps(path) == {"load": [], "l2": [], "l3": [], "l4": []}


def test_an_overlap_made_on_purpose_is_found(copy):
    design = copy("lift_shooter")
    side_view.change(design, {"lift_x": "6 in"})                   # the elevator too far forward, in the shooter's way
    assert any({"Coral", "Outer top bar"} == set(pair) for *pair, _ in side_view.overlaps(design)["l2"])


def test_many_sets_in_one_run_and_the_impossible_ones_spoil_none(copy):
    design = copy("lift_shooter")
    was = design.read_bytes()
    sets = [{"tilt": "30 deg"}, {"travel": "50 in"}, {"lift_x": "6 in"}, {"no_such": "1 in"}, {"tilt": "25"},
            {"shooter_x": "5 in", "lift_low": "24 in"}, {}]
    got = side_view.tried(design, sets)
    assert design.read_bytes() == was and [t.dims for t in got] == sets
    assert [bool(t.why) for t in got] == [False, True, False, True, True, False, False]
    assert "The elevator can't reach l4" in got[1].why and "no_such" in got[3].why and "no unit" in got[4].why
    assert got[0].clear and got[6].clear and not got[2].clear
    for i in (0, 2, 5):                                            # the same as each one by itself, in its own file
        alone = shutil.copy(design, design.with_name(f"{i}.sc"))
        assert [s.model for s in side_view.change(alone, sets[i])] == [
            (pytest.approx(s.model[0]), pytest.approx(s.model[1])) for s in got[i].spots]
        one = side_view.overlaps(alone)
        assert {s: sorted(h[:2] for h in hits) for s, hits in one.items()} == {
            s: sorted(h[:2] for h in hits) for s, hits in got[i].hits.items()}


def test_solids_in_each_other_inside_one_part_are_told_at_every_spot(tmp_path):
    todo = side_view.commands(idea("side_view"))
    path = tmp_path / "inside.sc"
    todo += [("solid.box", {"corner": ["-1 in", "-1 in", "4 in"], "length": "2 in", "width": "2 in", "height": "2 in",
                            "operation": "new", "body_name": "Block", "name": "Block"}),
             ("component.move_bodies", {"bodies": ["Block"], "component": "Robot"})]
    run(todo, save=path)
    for hits in side_view.overlaps(path).values():
        assert [(set(h[:2]), h[2]) for h in hits] == [({"Base", "Block"}, pytest.approx(4))]


def test_a_joint_that_reads_the_sketch_is_left_behind_and_noticed(tmp_path):
    """The S1 trap. If nothing is raised, SolidCraft has fixed it, and the joints could read the sketch."""
    todo = side_view.commands(idea("side_view"))
    for c, p in todo:
        if c == "joint.create" and p["name"] == "Lift height":
            p["value"] = p["value"].replace("_lift", "_drawn_pivot") + " - pivot_low"
    path = tmp_path / "stale.sc"
    run(todo, save=path)
    was = path.read_bytes()
    with pytest.raises(side_view.Refused, match="misses the sketch by 3.125 in at l2"):
        side_view.change(path, {"l2_z": "35 in"})
    assert path.read_bytes() == was


REFUSED = [("side_view", {"arm": "20 in"}, "The arm can't reach l2: lengthen arm"),
           ("side_view", {"l4_z": "90 in"}, "The lift can't reach l4: it needs more travel"),
           ("side_view", {"arm": "26"}, "has no unit"), ("side_view", {"wrist": "3 in"}, "unknown parameter `wrist`"),
           ("lift_shooter", {"travel": "50 in"}, "The elevator can't reach l4: it needs more travel"),
           ("lift_shooter", {"lift_low": "45 in"}, "The elevator can't reach l2"),
           ("lift_shooter", {"shooter_x": "14 in"}, "The coral would already be on the l2 branch")]


@pytest.mark.parametrize("name", IDEAS)
def test_what_is_out_of_reach_is_refused_with_the_reason_in_the_window_too(copy, name):
    design = copy(name)
    was = design.read_bytes()

    def tried(case):
        _, dims, why = case
        with pytest.raises(side_view.Refused) as e:
            side_view.change(design, dims)
        assert why in str(e.value) and str(e.value).endswith("Nothing was changed.")
        if "no unit" not in why and "unknown" not in why:
            with pytest.raises(Failed) as e:                       # the plain change, as typed in the window
                run([("parameters.change", {"changes": dims})], design)
            assert why in str(e.value)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(tried, [c for c in REFUSED if c[0] == name]))
    assert design.read_bytes() == was


def test_an_arm_can_point_down_to_its_target(tmp_path):
    i = idea("side_view")
    i.spots = {**i.spots, "l2": {**i.spots["l2"], "arm": "down"}}
    path = tmp_path / "down.sc"
    found = side_view.build(path, i)
    assert found[0].angle < 0 < found[1].angle
    side_view.change(path, {"arm": "29 in", "l2_z": "33 in"})
    sketch, model = seen("side_view", run(look("side_view"), path))
    assert sketch[1] == pytest.approx(33) and math.dist(sketch, model) < 0.001


def test_a_part_that_starts_folded_is_not_drawn_half_a_turn_off():
    """Left to itself SolidCraft adds half a turn to a joint made at more than 90 degrees, and still says 125."""
    d = Design({})
    for name, x in (("Post", "0 in"), ("Arm", "3 in")):
        d.box(name, (x, f"{x} + 1 in"), ("0 in", "1 in"), ("0 in", "1 in"), "#888888")
        d.part(f"{name} part", [name], ground=name == "Post")
    Kit.hinge(d, "Fold", "Post part", "Arm part", ("3 in", "0 in"), "125 deg")
    parts = run([*d.todo, ("component.list", {})])[-1]["components"][0]["children"]
    turned = next(p["transform"][0] for p in parts if p["name"] == "Arm part:1")
    assert turned[0] == pytest.approx(math.cos(math.radians(125))) and turned[2] > 0        # up, not down
