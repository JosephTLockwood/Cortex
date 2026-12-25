"""The fast 2D check: the same answers as SolidCraft on the saved results in `graded/` (its README says where they come
from), planted hits are found, and a robot that isn't completely read is never clear. Nothing here starts SolidCraft."""
import gzip
import json
import math
from pathlib import Path

import numpy as np
import pytest
from cortex.concept import flat, goals, pack, side_view
from cortex.concept.sc_design import SIDE, Design, Move

GRADED = Path(__file__).parent / "graded"
DRAWN = json.loads(gzip.decompress((GRADED / "drawings.json.gz").read_bytes()))
ANSWERS = json.loads((GRADED / "answers.json").read_text())
THREE = ["crescendo_2024/low_arm", "reefscape_2025/lift_arm", "rebuilt_2026/over_bumper"]


def graded(name, more=()):
    """A saved drawing as `flat.read` would give it; `more` commands go in after its bodies."""
    d, close = DRAWN[name], {frozenset(p) for p in DRAWN[name]["close"]}

    def todo(commands):
        return [tuple(c) for c in [*commands, *more]]

    def pairs(key):
        return {frozenset(p) for p in d[key]}

    return flat.Robot(todo(d["commands"]), d["spots"],
                      [Move(m["name"], m["points"], {tuple(p): "" for p in m["skip"]}, m["left"], m["place"])
                       for m in d["moves"]],
                      {s: [tuple(c) for c in v] for s, v in d["left"].items()}, set(d["parts"]), d["pieces"],
                      squeezed={frozenset(p) for p in d.get("squeezed", ())},
                      cores={b: [tuple(c) for c in v] for b, v in d.get("cores", {}).items()},
                      contacts=pairs("contacts"), welded=pairs("welded"), close=lambda a, b: frozenset((a, b)) in close,
                      own=set(d["own"]), again=[todo(c) for c in d["again"]])


ROBOTS = {name: graded(name) for name in DRAWN}
# not read, by name: an outline with a corner that points inwards, and a table that turns out of the side view
UNREAD = {"crescendo_2024/straight_through", "crescendo_2024/turntable"}
READ = [c for c in ANSWERS if c["robot"] not in UNREAD]


def named(hits, where):
    return {frozenset((a, b)) for w, a, b in hits if w == where}


# --- against SolidCraft ---------------------------------------------------------------------------------------------
@pytest.mark.parametrize("case", READ, ids=lambda c: f"{c['robot']}, {c['what']}")
def test_solidcraft_found_nothing_that_is_missed_here(case):
    robot = ROBOTS[case["robot"]]
    found = flat.check(robot, case["sizes"] or None, every=True)
    assert not [u for u in found.unread if "none to check" not in u]
    if refused := case.get("refused"):
        assert found.refused, refused
        return
    assert not found.refused
    for spot, hits in case["positions"].items():
        assert named(found.hits, spot) == {frozenset(h[:2]) for h in hits}, spot
    for move, real in case.get("moves", {}).items():
        real, ours = {frozenset(h[:2]) for h in real["hits"]}, named(found.hits, move)
        assert real <= ours or real and ours, move                  # one of them is enough: the move isn't clear
    wrong = any(case["positions"].values()) or any(m["hits"] for m in case.get("moves", {}).values())
    assert not (wrong and found.stage[0] == flat.CLEAR)


TODAY = sorted((p for g in pack.GAMES.iterdir() if g.is_dir() for p in goals.ideas(g.name)), key=str)


@pytest.mark.parametrize("path", TODAY, ids=lambda p: f"{p.parent.name}/{p.stem}")
def test_every_rough_robot_as_it_is_drawn_today_is_read(path):
    """The answers above are of drawings kept from an earlier day: they don't notice a robot file or a shared shape
    that is drawn in a new way."""
    robot = flat.read(side_view.load(path, path.parent.name))
    # side_view.yaml is the first sketch of a lift and arm, without a coral's size for the one that is left behind
    known = f"{path.parent.name}/{path.stem}" in {*UNREAD, "reefscape_2025/side_view"}
    assert bool(flat.check(robot).unread) == known, flat.check(robot).unread[:3]


@pytest.mark.parametrize("name", sorted(UNREAD))
def test_a_robot_not_read_is_never_clear_whatever_its_sizes(name):
    assert ROBOTS[name].unread
    for case in (c for c in ANSWERS if c["robot"] == name):
        assert not flat.check(ROBOTS[name], case["sizes"] or None).clear.any()


def test_few_false_alarms():
    """Sets SolidCraft finds clear and this doesn't would be lost to a search. There are none in the saved answers; a
    change that costs one or two is worth a look, more is a fault."""
    alarms = 0
    for case in READ:
        if not case.get("refused"):
            wrong = any(case["positions"].values()) or any(m["hits"] for m in case.get("moves", {}).values())
            alarms += not wrong and flat.check(ROBOTS[case["robot"]], case["sizes"] or None).stage[0] != flat.CLEAR
    assert alarms <= 2


@pytest.mark.parametrize("name", THREE)
def test_many_sets_at_once_are_the_same_as_one_by_one(name):
    robot = ROBOTS[name]
    sets = spread(robot, 12, 0.3)
    many = flat.check(robot, sets, near=0.25)
    for k in range(12):
        one = flat.check(robot, {n: v[k] for n, v in sets.items()}, near=0.25)
        assert (one.stage[0], one.gap[0]) == (many.stage[k], pytest.approx(many.gap[k], abs=1e-9))
        assert one.top[0] == pytest.approx(many.top[k], abs=0.02)   # a turn is looked at every 4 degrees at most


SPREAD = {THREE[0]: ["hinge_x", "ring_off", "held_r"], THREE[1]: ["arm", "pivot_x", "pivot_low"],
          THREE[2]: ["roller_od", "r1_x", "r1_z"]}


def spread(robot, n, far):
    """`n` sets of three of the robot's sizes, each changed by up to `far` of itself, that no rule refuses."""
    now, way = robot.sizes.work(), np.random.default_rng(4)
    names = SPREAD[next(k for k, r in ROBOTS.items() if r is robot)]
    sets = {k: now[k] * (1 + far * way.uniform(-1, 1, 500)) for k in names}
    good = np.flatnonzero(flat.check(robot, sets, near=0).stage != flat.REFUSED)
    assert len(good) >= n
    return {k: v[good[:n]] for k, v in sets.items()}


# --- planted in the three robots ------------------------------------------------------------------------------------
def plate(name, x, z, y, size=0.03):
    """A plate of `size` in the side view, 0.4 in from right to left, that follows no size: it stands in the room."""
    return ("solid.box", {"corner": [f"{x - size / 2} in", f"{y - 0.2} in", f"{z - size / 2} in"],
                          "length": f"{size} in", "width": "0.4 in", "height": f"{size} in", "operation": "new",
                          "body_name": name, "name": name})


def middle(robot, sizes, body, move=None, t=0.0, spot=0):
    """Where the middle of a body is, part of the way along a move or at a position."""
    found = flat.check(robot, sizes)
    c = flat._Check(robot, {n: np.atleast_1d(v) for n, v in sizes.items()}, found, np.arange(1), 1.0, True)
    c.run()
    if move is None:
        state = c.rest[spot][0]
    else:
        legs = c.legs[move]
        k, part = divmod(t * (len(legs) - 1), 1)
        state = legs[int(k)] * (1 - part) + legs[min(int(k) + 1, len(legs) - 1)] * part
    p = next(i for i, b in enumerate(c.body) if c.shapes.bodies[b] == body)
    x, z = c.placed(c.cx[..., None], c.cz[..., None], state)
    return x[p, 0, 0], z[p, 0, 0], (c.y0[p, 0] + c.y1[p, 0]) / 2


@pytest.mark.parametrize("name, body", [(THREE[0], "Ring"), (THREE[1], "Coral"), (THREE[2], "Roller 1")])
def test_a_thin_plate_in_a_position_is_found_at_changed_sizes(name, body):
    robot = ROBOTS[name]
    sets = spread(robot, 4, 0.3)
    for k in range(4):
        one = {n: v[k] for n, v in sets.items()}
        x, z, y = middle(robot, one, body, spot=1)
        found = flat.check(graded(name, [plate("Planted", x, z, y)]), one, every=True)
        assert frozenset((body, "Planted")) in named(found.hits, robot.spots[1])
        assert found.stage[0] <= flat.POSITION and not found.clear[0]


@pytest.mark.parametrize("name, body", [(THREE[0], "Ring"), (THREE[1], "Coral")])
def test_a_thin_plate_in_the_middle_of_a_move_is_found_at_changed_sizes(name, body):
    robot = ROBOTS[name]
    sets, seen = spread(robot, 2, 0.3), 0
    for k in range(2):
        one = {n: v[k] for n, v in sets.items()}
        for m, move in enumerate(robot.moves):
            if move.left or not np.any(np.ptp([middle(robot, one, body, m, t) for t in (0, 1)], axis=0) > 6):
                continue
            x, z, y = middle(robot, one, body, m, 0.37)
            found = flat.check(graded(name, [plate("Planted", x, z, y)]), one, every=True)
            hit = found.hits[(move.name, *sorted((body, "Planted")))]
            assert hit.depth[0] > 0 and hit.start[0] <= 0.37 + 0.02 and hit.end[0] >= 0.37 - 0.02
            assert not found.clear[0]
            seen += 1
            if seen == 3 * (k + 1):
                break
    assert seen >= 4


# --- a robot small enough to work out by hand -----------------------------------------------------------------------
def small(more=None, arm="20 in", turn=("0 deg", "60 deg"), points=None, again=True, leaves="", **kw):
    """An arm on a hinge at (0, 20), up from level to 60 degrees; `more` draws into it. Its front end is `arm` away."""
    def draw(length):
        d = Design({})
        d.parameter("arm", length)
        d.positions(["low", "high"])
        d.box("Arm", ("0 in", "arm"), ("-1 in", "1 in"), ("19.5 in", "20.5 in"), "#888888")
        d.box("Base", ("-5 in", "5 in"), ("-5 in", "5 in"), ("0 in", "1 in"), "#888888")
        parts = {"Arm part": ["Arm"], "Robot": ["Base"]}
        for part, bodies in (more(d) if more else {}).items():
            parts.setdefault(part, []).extend(bodies)
        for part, bodies in parts.items():
            d.part(part, bodies)
        for part in ("Robot", "Arm part"):
            d.add("sketch.create", plane=SIDE, name=f"Arm on {part}")
            d.add("sketch.circle.center", center=["0 in", "20 in"], radius="0.25 in", id="axle")
        d.add("joint.create", type="revolute", name="Arm angle", flip=True, quiet=True,
              value=f"if(eq(show, 1), {turn[0]}, {turn[1]})",
              a={"occurrence": "Robot", "sketch": "Arm on Robot", "curve": "axle"},
              b={"occurrence": "Arm part", "sketch": "Arm on Arm part", "curve": "axle"})
        d.rules()
        return d.todo

    points = points or [{"Arm angle": turn[0]}, {"Arm angle": turn[1]}]
    return flat.Robot(draw(arm), ["low", "high"], [Move("up", points, left=leaves)], own={"arm"},
                      again=[draw("20.4 in"), draw("19.7 in")] if again else [], **kw)


def in_the_way(r, angle, size=0.02):
    """A small box at `r` from the hinge, where the arm's middle passes at `angle`."""
    x, z = r * math.cos(math.radians(angle)), 20 + r * math.sin(math.radians(angle))

    def more(d):
        d.todo.append(plate("Planted", x, z, 0, size))
        return {"Robot": ["Planted"]}
    return more


def test_nothing_in_the_way_is_clear():
    found = flat.check(small())
    assert found.clear[0] and not found.unread and not found.hits
    assert found.top[0] == pytest.approx(20 + 20 * math.sin(math.radians(60)) + 0.25)     # its upper corner


@pytest.mark.parametrize("angle", [3, 11, 29.7, 30, 41, 57])
def test_a_plate_passed_in_the_middle_of_a_turn(angle):
    found = flat.check(small(in_the_way(17, angle)), every=True)
    hit = found.hits["up", "Arm", "Planted"]
    half = math.degrees(math.asin(0.51 / 17))                       # the arm is 1 in thick, the plate 0.02
    assert hit.start[0] * 60 == pytest.approx(angle - half, abs=0.3)
    assert hit.end[0] * 60 == pytest.approx(angle + half, abs=0.3)
    assert found.stage[0] == flat.MOVE and not found.clear[0]
    assert "up: Arm is" in " ".join(flat.lines(found))


def test_the_smallest_gap_and_the_size_it_comes_from():
    """A plate just past the arm's end: the gap is what is left between them."""
    robot = small(in_the_way(21, 30, 0.002))
    found = flat.check(robot, {"arm": [20.0, 20.5, 21.0, 26.0]})
    assert found.gap[:2] == pytest.approx([1, 0.5], abs=0.03)
    assert found.clear.tolist() == [True, True, False, False]
    assert flat.check(robot, {"arm": [20.8]}, near=0.25).gap[0] == pytest.approx(0.2, abs=0.03)


def test_the_highest_point_can_be_in_the_middle_of_a_move():
    robot = small(turn=("50 deg", "130 deg"))
    found = flat.check(robot, {"arm": [18.0, 20.0]})
    assert found.top == pytest.approx([38, 40], abs=0.03)
    assert found.by_spot["low"]["top"][1] == pytest.approx(20 + 20 * math.sin(math.radians(50)) + 0.32, abs=0.01)
    assert found.by_spot["up"]["top"] == pytest.approx(found.top)


def test_a_hit_in_a_position():
    found = flat.check(small(in_the_way(17, 60)))
    assert found.stage[0] == flat.POSITION and ("high", "Arm", "Planted") in found.hits


def test_meant_touches_and_accepted_hits_are_listed_apart():
    more = in_the_way(17, 30)
    ok = flat.check(small(more, accepted={("up", "Planted", "Arm"): "a flap that gives way"}))
    assert ok.clear[0] and not ok.hits and ok.accepted["up", "Arm", "Planted"].depth[0] > 0
    assert any(line.startswith("accepted: up") for line in flat.lines(ok))
    deep = flat.check(small(more, contacts={frozenset(("Arm", "Planted"))}))
    assert not deep.clear[0]                                        # meant to touch, but not half an inch deep

    def rubs(d):
        d.todo.append(plate("Planted", 20.01, 20, 0, 0.06))         # 0.02 in into the arm's end
        return {"Robot": ["Planted"]}
    light = flat.check(small(rubs, contacts={frozenset(("Arm", "Planted"))}), every=True)
    assert ("up", "Arm", "Planted") in light.touches and ("up", "Arm", "Planted") not in light.hits


def test_several_pieces_at_once():
    """Two held at once and one of them left behind: each is looked at by itself."""
    def pieces(d):
        for k, x in ((1, 8), (2, 16)):
            d.rod(f"Ball {k}", (f"{x} in", "-1 in", "23 in"), "Y", "2 in", "4 in", "#888888")
        return {"Arm part": ["Ball 1", "Ball 2"]}
    balls = ["Ball 1", "Ball 2"]
    assert flat.check(small(pieces, pieces=balls)).clear[0]
    x, z = 16, 3                                                    # Ball 2's middle, from the hinge
    at = math.atan2(z, x) + math.radians(30)

    def planted(d):
        parts = pieces(d)
        d.todo.append(plate("Planted", math.hypot(x, z) * math.cos(at), 20 + math.hypot(x, z) * math.sin(at), 0))
        return {**parts, "Robot": ["Planted"]}
    found = flat.check(small(planted, pieces=balls), every=True)
    assert named(found.hits, "up") == {frozenset((b, "Planted")) for b in ("Ball 2", "Arm")}
    assert found.top[0] < 20 + 20                                   # what is held doesn't count as the robot's height

    def left(kw):
        """The arm goes on with a ball left where Ball 1 was."""
        robot = small(pieces, pieces=balls, left={"high": [("solid.sphere", {
            "center": ["8 in", "0 in", "23 in"], "diameter": "1 in", "operation": "new", "body_name": "Ball 1 left",
            "name": "Ball 1 left"})]}, leaves="high", **kw)
        return named(flat.check(robot, every=True).hits, "up")
    assert left({}) == {frozenset(("Arm", "Ball 1 left"))}          # both are gone, unless the robot file says
    assert frozenset(("Ball 1", "Ball 1 left")) in left({"gone": {"high": {"Ball 2"}}})


def test_a_squeezed_piece_may_go_in_no_deeper_than_its_core():
    def draw(depth):
        def more(d):
            d.rod("Ball", ("30 in", "-1 in", "20 in"), "Y", "2 in", "4 in", "#888888")
            d.rod("Roller", (f"{33 - depth} in", "-1 in", "20 in"), "Y", "2 in", "2 in", "#888888")
            return {"Arm part": ["Ball"], "Robot": ["Roller"]}
        d = Design({})
        d.rod("Ball core", ("30 in", "-1 in", "20 in"), "Y", "2 in", "3 in", "#888888")
        # drawn 60 degrees up, so that only the move passes the roller
        return flat.check(small(more, turn=("-30 deg", "-60 deg"), pieces=["Ball"], cores={"Ball": d.todo},
                                points=[{"Arm angle": "30 deg"}, {"Arm angle": "-30 deg"}],
                                squeezed={frozenset(("Ball", "Roller"))}), every=True)
    assert draw(0.4).clear[0]                                       # 0.5 in is what the core leaves
    assert named(draw(0.6).hits, "up") == {frozenset(("Ball core", "Roller"))}


# --- never clear when not all of it was read ------------------------------------------------------------------------
def says(robot, text):
    found = flat.check(robot, {"arm": [18.0, 20.0]} if "arm" in robot.sizes.kinds else None)
    assert not found.clear.any()
    assert any(text in u for u in found.unread), found.unread


def drawing(command, **p):
    def more(d):
        d.add(command, **{"operation": "new", "body_name": "Odd", "name": "Odd", **p})
        return {"Robot": ["Odd"]}
    return more


@pytest.mark.parametrize("more, text", [
    (drawing("solid.loft", profiles=["a", "b"]), "Odd: solid.loft isn't known here"),
    (drawing("solid.box", corner=["90 in"] * 3, length="1 in", width="1 in", height="1 in", taper="3 deg"),
     "Odd: drawn in a way not known here"),
    (drawing("solid.cylinder", base=["90 in"] * 3, axis=["1", "1", "0"], height="1 in", diameter="1 in"),
     "Odd: a round bar that leans out of the side view"),
    (drawing("solid.box", corner=["other", "0 in", "0 in"], length="1 in", width="1 in", height="1 in"),
     "there is no size other"),
    (drawing("solid.box", corner=["show * 1 in", "0 in", "0 in"], length="1 in", width="1 in", height="1 in"),
     "Odd: drawn in a way not known here"),
    (drawing("solid.box", corner=["90 in"] * 3, length="1 in", width="1 in", height="1 in", body_name="Base"),
     "Base: two bodies have this name"),
    (drawing("pattern.linear", bodies=["Arm"]), "pattern.linear isn't known here")])
def test_what_isnt_known_is_named(more, text):
    says(small(more), text)


def test_a_number_instead_of_a_size_is_named():
    def more(d):
        length = float(d.todo[0][1]["expression"].split()[0])       # worked out while drawing
        d.box("Tray", (f"{length} in", f"{length + 1} in"), ("3 in", "4 in"), ("3 in", "4 in"), "#888888")
        d.parameter("late", f"{length} in")
        return {"Robot": ["Tray"]}
    says(small(more), "Tray: drawn from a number that doesn't follow the sizes")
    says(small(more), "late: drawn from a number that doesn't follow the sizes")
    says(small(again=False), "couldn't be drawn again")


def test_a_hinge_at_a_number_is_named():
    robot = small()
    commands = [(c, {**p, "a": {"occurrence": "Robot", "point": [0, 0, 508], "z": [0, -1, 0]},
                     "b": {"occurrence": "Arm part", "point": [0, 0, 508], "z": [0, -1, 0]}})
                if c == "joint.create" else (c, p) for c, p in robot.commands]
    says(flat.Robot(commands, robot.spots, robot.moves, own={"arm"}, again=[commands]), "follow a circle on both parts")


def test_no_moves_or_a_joint_that_isnt_there():
    robot = small()
    says(flat.Robot(robot.commands, robot.spots, [], own={"arm"}, again=[robot.commands]), "there are none to check")
    says(small(points=[{"Wrist": "0 deg"}, {"Wrist": "9 deg"}]), "no joint is called Wrist")
    says(small(points=[{"Arm angle": "other"}, {"Arm angle": "9 deg"}]), "there is no size other")


def test_a_count_asks_for_a_new_drawing():
    def more(d):
        d.parameter("rollers", "2")
        return {}
    with pytest.raises(ValueError, match="rollers"):
        flat.check(small(more), {"rollers": [1.0]})


def test_a_broken_rule_or_a_joint_past_its_end_is_refused():
    def more(d):
        d.keep("arm", "10 in", "22 in", "the arm fits in the frame")
        d.add("joint.limits", joint="Arm angle", min=0, max=45)
        return {}
    found = flat.check(small(more, turn=("0 deg", "arm / (1 in) * 2 deg")), {"arm": [9.0, 20.0, 22.4, 24.0]})
    assert found.refused["the arm fits in the frame"].tolist() == [True, False, True, True]
    assert (found.stage == flat.REFUSED).tolist() == [True, False, True, True]


# --- the robots there are today -------------------------------------------------------------------------------------
IDEAS = [p for p in sorted(side_view.pack.GAMES.glob("*/*.yaml")) if "\nrobot:" in "\n" + p.read_text(encoding="utf-8")]


@pytest.mark.parametrize("path", IDEAS, ids=lambda p: f"{p.parent.name}/{p.stem}")
def test_todays_robots_are_read(path):
    """All of each body; a hinge that is still a number or a robot without moves is all that may be missing."""
    robot = flat.read(side_view.load(path, path.parent.name))
    assert robot.spots and [b for b in flat._Shapes(robot, {}, 1, [], []).pieces]
    known = ("the moves", "coral", "Coral left"), ("a joint not known here", "no joint", "points inwards")
    assert not [u for u in robot.unread if not u.startswith(known[0]) and not any(k in u for k in known[1])]
