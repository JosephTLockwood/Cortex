"""Moves checked for collisions (roadmap S3): what is planted is found, where a hand calculation and SolidCraft's own
motion check say; clean moves raise nothing. One lift move per design keeps it quick."""
import math
import subprocess
import sys
import time
from dataclasses import replace
from types import SimpleNamespace

import pytest
from cortex.concept import launch, moves, side_view
from cortex.concept.kit import Kit
from cortex.concept.sc_design import Design, run

GAME = "reefscape_2025"
FOLDER = side_view.pack.GAMES / GAME
pytestmark = pytest.mark.skipif(launch.solidcraft() is None, reason="SolidCraft is not installed")
T = math.radians(35)
FRONT = 13 + 0.086 / 0.0254                                             # the front of the bumpers
TIP = FRONT + 1.625 - 0.83 * math.sin(T), 31.875 - 0.83 * math.cos(T)    # the middle of the L2 BRANCH's end
RISE = 47.625 - 31.875                                                  # L2 to L3
L2_LIFT = TIP[1] + (TIP[0] - 6.5) * math.tan(T) - 22                    # of lift_shooter

# plates 0.03 in thick, in the way only partway from L2 to L3: (x ends, y ends, bottom, the part it goes in)
PLANTED = {"In the coral's way": ((10.5, 11.5), (-0.5, 0.5), 44.485, "Planted"),
           "In the shooter's way": ((7, 8), (2.9, 3.1), 45.985, "Planted"),
           "On the stage": ((2, 3), (3.5, 4), 34.485, "Stage")}


def idea(name):
    return side_view.load(FOLDER / f"{name}.yaml", GAME)


def l2_to_l3(robot):
    return next(m for m in robot.moves if m.name == "l2 to l3")


@pytest.fixture(scope="module")
def planted(tmp_path_factory):
    path = tmp_path_factory.mktemp("moves") / "planted.sc"
    todo = side_view.commands(idea("lift_shooter"))
    for name, (x, y, z, _) in PLANTED.items():
        todo.append(("solid.box", {"corner": [f"{v} in" for v in (x[0], y[0], z)], "length": f"{x[1] - x[0]} in",
                                   "width": f"{y[1] - y[0]} in", "height": "0.03 in", "operation": "new",
                                   "body_name": name, "name": name}))
    todo.append(("component.create", {"name": "Planted", "parent": "root", "activate": False}))
    for name, (*_, part) in PLANTED.items():
        todo.append(("component.move_bodies", {"bodies": [name], "component": part}))
    run(todo, save=path)
    return moves.read(path)


@pytest.fixture(scope="module")
def found(planted):
    return moves.check(planted, moves=[l2_to_l3(planted)])[0]


def by_hand():
    """The share of the way at which each plate is met, from the drawing. The coral's middle is 22 in up plus the lift;
    a surface square above its line by d is d / cos(tilt) above it."""
    def up(x, d):
        return -(x - 6.5) * math.tan(T) + d / math.cos(T)

    lift = {("Coral", "In the coral's way"): 44.485 - up(10.5, 2.25) - 22,
            ("Shooter plate left", "In the shooter's way"): 45.985 - up(7, 4.25) - 22,
            ("Shooter bracket left", "On the stage"): (34.485 - 23) * 2}   # the stage goes half as far
    return {frozenset(p): (v - L2_LIFT) / RISE for p, v in lift.items()}


def test_thin_plates_met_only_in_the_middle_of_a_move_are_all_found(planted, found):
    ends = side_view.overlaps(planted.path)
    assert ends["l2"] == ends["l3"] == []                                   # S2's check, of the ends, sees none of them
    hits = {frozenset((h.a, h.b)): h for h in found.hits}
    assert set(hits) == set(by_hand())                                      # the coral, the robot, two moving parts
    for pair, share in by_hand().items():
        assert hits[pair].start == pytest.approx(share, abs=0.15 / RISE), pair
        assert 0 < hits[pair].start < hits[pair].end < 1 and hits[pair].volume > 0
    assert not found.clear_empty                                            # two of them need no coral


def test_several_pieces_or_none(planted):
    """The two plates in the way taken for pieces of another kind: then only the bracket's hit needs none of them."""
    def with_pieces(**pieces):
        return replace(planted, module=SimpleNamespace(**{**vars(planted.module), "PIECES": pieces}))

    many = with_pieces(**{"Coral": "Coral part", "In the coral's way": "Planted", "In the shooter's way": "Planted"})
    got = moves.check(many, moves=[l2_to_l3(many)])[0]
    assert [{h.a, h.b} for h in got.hits if not got.pieces & {h.a, h.b}] == [{"Shooter bracket left", "On the stage"}]
    assert set(with_pieces().pieces) == set() and side_view.pieces(planted.module) == {"Coral": "Coral part"}


def test_solidcrafts_own_motion_check_says_the_same(planted, found):
    steps, move = 30, l2_to_l3(planted)
    # only what goes past what: it takes minutes over the coral against the rollers that carry it
    ask = {"study": move.name, "samples": steps + 1, "occurrences": ["Shooter:1", "Coral part:1"],
           "against": ["Planted:1", "Stage:1"]}
    _, r = run([moves.study(move), ("motion.interference", ask)], planted.path)
    assert not r["truncated"] and r["samples"] == steps + 1
    theirs = {frozenset((c["a"], c["b"])): c["first_step"] * steps for c in r["collisions"]}
    part = {b: f"{p}:1" for p, bodies in planted.parts.items() for b in bodies}     # it names parts, not bodies
    ours = {frozenset((part[h.a], part[h.b])): h.start * steps for h in found.hits}
    assert set(theirs) == set(ours) and len(ours) == 3
    for p, step in theirs.items():
        assert ours[p] - 0.1 / RISE * steps <= step <= ours[p] + 1, p        # the first of its samples after ours


def test_a_clean_move_raises_nothing_and_its_gap_is_the_one_in_the_drawing(tmp_path):
    path = tmp_path / "arm.sc"
    side_view.build(path, idea("lift_arm"))
    robot = moves.read(path)
    clean = moves.check(robot, moves=[l2_to_l3(robot)])[0]
    # by hand: the coral's top front edge passes the end of the L3 BRANCH, both on the side view's plane
    half = 11.875 / 2
    front = TIP[0] - (half + 3) * math.cos(T) + half * math.cos(T) + 2.25 * math.sin(T)
    assert clean.clear and clean.gap.pair and set(clean.gap.pair) == {"Coral", "L3 branch"}
    assert clean.gap.size == pytest.approx(TIP[0] - 0.83 * math.sin(T) - front, abs=moves.FINE)

    # the field: let go 1 in from the branch instead of 3, the coral hits the L3 BRANCH on its way up past it
    side_view.change(path, {"stand_off": "1 in"})
    robot = moves.read(path)
    assert side_view.overlaps(path)["l3"] == []
    hit = moves.check(robot, moves=[l2_to_l3(robot)])[0]
    assert {frozenset((h.a, h.b)) for h in hit.hits} == {frozenset(("Coral", "L3 branch"))}
    assert 0 < hit.hits[0].start < hit.hits[0].end < 1 and hit.clear_empty


def test_both_robots_stand_on_the_same_frame_at_the_same_field():
    a, b = idea("lift_shooter"), idea("lift_arm")
    differ = {n for n in a.dims.keys() & b.dims.keys() if a.dims[n] != b.dims[n]}
    drawn = [{p["name"] for c, p in side_view.commands(i) if c in ("solid.box", "solid.combine")} for i in (a, b)]
    assert all({f"Module {e} {s}" for e in ("front", "back") for s in ("left", "right")} <= names for names in drawn)
    # where each aims, and how far it goes
    assert differ <= {"travel", "l2_x", "l2_z", "l3_x", "l3_z", "l4_x", "l4_z", "l4_over"}
    assert set(b.dims) - set(b.notes) <= {f"{s}_{k}" for s in b.spots for k in "xz"}


def test_shared_travel_is_split_once():
    a, b, c = {"j": 0.0}, {"j": 4.0}, {"j": 10.0}
    stretches, made = moves._split([[a, c], [a, b], [c, b]])
    assert len(stretches) == 2
    assert [[(k, *w)[1:] for k, *w in m] for m in made] == [[(0, 0.4), (0.4, 1)], [(0, 1)], [(1, 0)]]


def test_a_run_that_takes_too_long_leaves_nothing_running(tmp_path):
    """SolidCraft's command line starts the real program: stopping only the first left the second going, unseen."""
    flag = tmp_path / "alive.txt"
    child = f"import time, pathlib; time.sleep(4); pathlib.Path(r'{flag}').write_text('still here')"
    parent = f"import subprocess, sys; subprocess.run([sys.executable, '-c', {child!r}])"
    with pytest.raises(subprocess.TimeoutExpired):
        launch.launch([sys.executable, "-c", parent], timeout=1.5)
    time.sleep(4)
    assert not flag.exists()


def test_a_squeezed_piece_keeps_its_core_wherever_it_stands():
    """The first position may be any: here the piece is a quarter turn away from where it was drawn."""
    d = Design({})
    for name, x, wide in (("Post", "0 in", 1), ("Ball", "3 in", 2)):
        d.box(name, (x, f"{x} + {wide} in"), ("0 in", "2 in"), ("0 in", "2 in"), "#888888")
        d.part(f"{name} part", [name], ground=name == "Post")
    Kit.hinge(d, "Fold", "Post part", "Ball part", ("3 in", "0 in"), "90 deg")

    def core(d, name):
        d.box(name, ("3.5 in", "4.5 in"), ("0.5 in", "1.5 in"), ("0.5 in", "1.5 in"), "#888888")

    listed = run([*d.todo, ("component.list", {})])[-1]["components"][0]["children"]
    there = next(p["transform"] for p in listed if p["name"] == "Ball part:1")
    robot = SimpleNamespace(dims={}, squeezed=["Ball"], pieces={"Ball": "Ball part"}, module=SimpleNamespace(core=core),
                            stands={"Ball part": [list(row) for row in zip(*there, strict=True)]})
    ball, core = run([*d.todo, *moves._cores(robot), ("model.faces", {"body": "Ball"}),
                      ("model.faces", {"body": "Ball core"})])[-2:]

    def middle(got):
        at = [f["centroid"] for f in got["faces"]]
        return [(min(a) + max(a)) / 2 for a in zip(*at, strict=True)]

    assert middle(core) == pytest.approx(middle(ball)) and middle(ball)[0] == pytest.approx(2 * 25.4)
