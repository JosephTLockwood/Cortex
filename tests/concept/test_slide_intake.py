"""The two intakes over the bumper, on sloped rails and on a folding 4-bar: sums by hand, the rough robots drawn, and
thin plates planted in the middle of their moves, which the check has to find where the hand sum says."""
import math

import pytest
from cortex.concept import launch, moves, pack, side_view
from cortex.concept.sc_design import run

IDEAS = sorted(pack.GAMES.glob("*/slide.yaml"))
needs_solidcraft = pytest.mark.skipif(launch.solidcraft() is None, reason="SolidCraft is not installed")


@pytest.fixture(scope="module")
def idea():
    return side_view.load(IDEAS[0], IDEAS[0].parent.name)


def test_the_roller_clears_the_bumper_all_the_way(idea):
    v = side_view.sizes(idea)
    way = math.radians(v["slope"])
    nearest = min(math.dist((v["r1_x"] - t * math.cos(way), v["r1_z"] + t * math.sin(way)),
                            (v["bumper_out"], v["bumper_top"])) for t in (i / 100 for i in range(1400)))
    assert nearest - v["roller_od"] / 2 == pytest.approx(v["over"], abs=0.001) and v["over"] > 0.125


@needs_solidcraft
def test_it_is_drawn_and_nothing_overlaps(idea, tmp_path):
    design = tmp_path / "slide.sc"
    assert max(spot.miss for spot in side_view.build(design, idea)) < 0.01
    assert not any(side_view.overlaps(design).values())


def fold(name):
    return side_view.load(IDEAS[0].parent / f"{name}.yaml", IDEAS[0].parent.name)


def met(p, r, a, b):
    """Two circles' crossing on the left of the way from the first middle to the second."""
    far = math.dist(p, r)
    along = (a * a - b * b + far * far) / (2 * far)
    up = math.sqrt(a * a - along * along)
    ux, uz = (r[0] - p[0]) / far, (r[1] - p[1]) / far
    return p[0] + along * ux - up * uz, p[1] + along * uz + up * ux


def roller_at(v, turn):
    """The first roller of the folding intake once its crank has turned up by `turn` degrees: the 4-bar worked out here
    with circles, not with the robot file's angles."""
    crank, rocker, a, b, r = ((v[f"{n}_x"], v[f"{n}_z"]) for n in ("crank", "rocker", "a", "b", "r1"))
    way = math.atan2(a[1] - crank[1], a[0] - crank[0]) + math.radians(turn)
    a1 = tuple(c + math.dist(crank, a) * f(way) for c, f in zip(crank, (math.cos, math.sin), strict=True))
    b1 = met(a1, rocker, math.dist(a, b), math.dist(rocker, b))
    # the roller sits on the head: the same place next to a and b as with the intake down
    s, c = ((b[0] - a[0]) * (r[0] - a[0]) + (b[1] - a[1]) * (r[1] - a[1]),
            (b[0] - a[0]) * (r[1] - a[1]) - (b[1] - a[1]) * (r[0] - a[0]))
    n, dx, dz = math.dist(a, b) ** 2, b1[0] - a1[0], b1[1] - a1[1]
    return a1[0] + (s * dx - c * dz) / n, a1[1] + (s * dz + c * dx) / n


def planted(name, path):
    """The design with a small thin plate in the way of the intake and one over the piece's way up the bumper; and
    {pair: the share of its move at which each is met}."""
    one = fold(name)
    v = side_view.sizes(one)
    if name == "slide":
        # the front bar's back face gets to the plate; the rollers have passed under it
        x, z = 18.0, 10.5
        share = (v["bar_x"] - 0.5 - x - 0.03) / math.cos(math.radians(v["slope"])) / v["up_back"]
        what = "Front bar"
    else:
        x, z = (c - 0.015 for c in roller_at(v, 39))                         # half way between two positions
        near = next(t / 100 for t in range(2600, 3900)
                    if math.dist(roller_at(v, t / 100), (x + 0.015, z + 0.015)) < v["roller_od"] / 2)
        what, share = "Roller 1", near / v["up_turn"]
    od = v["piece_od"]
    over = v["bumper_out"] + od / 2
    leg = v["bumper_top"] + (od / 2 + 0.01) * math.tan(math.radians(9)) - od / 2 - 0.01     # straight up, 1 of 6
    plates = {"In the intake's way": (x, z, 0.03, 0.4 if name == "slide" else 0.03),
              "Over the piece": (over - 0.1, 9.0, 0.2, 0.03)}
    todo = side_view.commands(one)
    for n, (x0, z0, long, high) in plates.items():
        todo.append(("solid.box", {"corner": [f"{q} in" for q in (x0, -0.1, z0)], "length": f"{long} in",
                                   "width": "0.2 in", "height": f"{high} in", "operation": "new", "body_name": n,
                                   "name": n}))
    todo += [("component.create", {"name": "Planted", "parent": "root", "activate": False}),
             ("component.move_bodies", {"bodies": list(plates), "component": "Planted"})]
    run(todo, save=path)
    return {(what, "In the intake's way"): share, ("Piece", "Over the piece"): (9.0 - od - 0.01) / leg / 6}


@needs_solidcraft
@pytest.mark.parametrize("name", ["slide", "over_bumper"])
def test_a_plate_in_the_middle_of_a_move_is_found_where_it_is_met(name, tmp_path):
    path = tmp_path / f"{name}.sc"
    want = planted(name, path)
    assert not any(side_view.overlaps(path).values())                       # no position sees either of them
    found = {f.name: f for f in moves.check(moves.read(path))}
    for (pair, share), f in zip(want.items(), (found["down to up"], found["piece in"]), strict=True):
        hit = next(h for h in f.hits if {h.a, h.b} == set(pair))
        assert hit.start == pytest.approx(share, abs=0.01) and hit.start < hit.end < 1 and hit.volume > 0
    assert [{h.a, h.b} for h in found["down to up"].hits] == [set(next(iter(want)))]        # and nothing else
    assert found["piece to the intake"].clear
    # the sliding one's known fault (its docstring): the drive shaft is where the ball comes over the bumper
    rest = [h for h in found["piece in"].hits if {h.a, h.b} != {"Piece", "Over the piece"}]
    assert [{h.a, h.b} for h in rest] == ([{"Drive shaft", "Piece"}] if name == "slide" else [])
    assert all(h.start == pytest.approx(0.96, abs=0.01) and h.volume == pytest.approx(1.02, abs=0.05) for h in rest)


@needs_solidcraft
def test_a_piece_squeezed_too_far_and_links_that_do_not_reach(tmp_path):
    path = tmp_path / "over_bumper.sc"
    side_view.build(path, fold("over_bumper"))
    far, near = side_view.tried(path, [{"a_x": "40 in"}, {"r1_x": "20.9 in"}])
    assert "The links don't reach each other at" in far.why and "acos" not in far.why
    assert not near.why
    side_view.change(path, near.dims)
    found = moves.check(path, "piece in")[0]                                # 2.5 in of the ball instead of 1
    assert {"Piece core", "Roller 1"} in [{h.a, h.b} for h in found.hits]
