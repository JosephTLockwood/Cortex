"""Invariants of the geometry flow: properties any correct search must have, on made-up targets and robots (no game's
real field, no reference robot). If one of these breaks, a result can depend on something it shouldn't: which side
of the field, which lane is numbered first, or where the robot's centre is."""
import numpy as np
import pytest
from cortex.concept import cx, shot
from cortex.concept.flight import fly as fl
from cortex.concept.flight import reach

GAME = "rebuilt_2026"          # only its piece (a 5.91 in ball) is used; the targets below are made up


def opening(x=0.0, y=0.0, z=2.0, half=0.3, piece="fuel") -> dict:
    """A square opening `half` m from its centre to each side, entered from above."""
    c = np.array([x, y, z])
    ring = np.array([[-half, -half, 0], [half, -half, 0], [half, half, 0], [-half, half, 0]]) + c
    return {"use": "target", "kind": "opening", "piece": piece, "position": c, "entry": np.array([0.0, 0, -1]),
            "outline": ring}


def shooter(hood=60.0, z=0.5, lanes=1, ahead=0.2, gap=0.15, order=None) -> cx.Concept:
    """A robot at the origin facing +x, its lanes `ahead` m in front of centre, `gap` m apart, `z` up."""
    t = np.radians(hood)
    rows = []
    for k in order or range(lanes):
        ly = (k - (lanes - 1) / 2) * gap
        rows.append(f"CX exit lane:{k + 1} p:{ahead},{ly:.4f},{z} d:{np.cos(t):.6f},0,{np.sin(t):.6f} speed:9")
    return cx.parse("CX concept stand:0,0 heading_deg:0\n" + "\n".join(rows))


def hits(found):
    return {(round(h[0], 4), round(h[1], 4), h[4]) for h in found["clean"]}


def test_a_mirrored_target_gives_the_mirrored_result():
    c = shooter(lanes=3)
    left = reach.search(c, None, opening(y=0.5), GAME)
    right = reach.search(c, None, opening(y=-0.5), GAME)
    assert left["clean"]
    flip = {0: 0, 90: 270, 180: 180, 270: 90}
    assert {(d, s, flip[b]) for d, s, b in hits(left)} == hits(right)
    stands = {(round(h[0], 4), round(h[1], 4), flip[h[4]]): h[2] for h in left["clean"]}
    for h in right["clean"]:
        x, y, hd = stands[(round(h[0], 4), round(h[1], 4), h[4])]
        assert (h[2][0], h[2][1]) == pytest.approx((x, -y), abs=1e-9)


def test_numbering_the_lanes_the_other_way_changes_nothing():
    mark = opening()
    one = reach.search(shooter(lanes=3), None, mark, GAME)
    other = reach.search(shooter(lanes=3, order=[2, 1, 0]), None, mark, GAME)
    assert one["clean"] and hits(one) == hits(other)


def test_the_speeds_that_go_in_bracket_the_parabolas():
    """A 60 deg shot from 0.5 m up into an opening 2 m up and 3 m away: the gravity parabola through the opening's
    centre needs v^2 = g D^2 / (2 cos^2 a (D tan a - H)), 6.91 m/s. Every speed that goes in from 3 m sits round it."""
    D, H, a = 3.0, 1.5, np.radians(60)
    v = np.sqrt(fl.G * D * D / (2 * np.cos(a) ** 2 * (D * np.tan(a) - H)))
    found = reach.search(shooter(hood=60), None, opening(), GAME, at=[(0.0, D)])
    speeds = [h[1] for h in found["clean"]]
    assert speeds and min(speeds) <= v <= max(speeds)
    assert max(speeds) - min(speeds) < 2.0            # an opening 0.6 m across: a band, not every speed


def test_moving_the_exits_back_moves_the_robot_not_the_shot():
    mark = opening()
    front = reach.search(shooter(ahead=0.2), None, mark, GAME, at=[(0.0, 2.0), (0.0, 3.0)])
    back = reach.search(shooter(ahead=0.0), None, mark, GAME, at=[(0.0, 2.0), (0.0, 3.0)])
    assert front["clean"] and hits(front) == hits(back)
    where = {(round(h[0], 4), round(h[1], 4)): h[2] for h in back["clean"]}
    for h in front["clean"]:
        assert h[2][0] == pytest.approx(where[(round(h[0], 4), round(h[1], 4))][0] - 0.2, abs=1e-9)


def test_what_the_shooter_search_proposes_the_judge_agrees_with():
    """shot.sweep ranks hood angles by what reach.search finds; the concept it proposes, built from shot.lines, must
    then go in from the distances it was ranked on."""
    mark = opening(x=0.0, z=1.83, half=0.5)
    cells = shot.sweep(GAME, None, mark, axle_x=-8, wheel_in=2, height_in=30, axle_zs=[16], hoods=[55, 65, 75])
    best = shot.fixed(cells)[0]
    piece_in = shot.diameter_in(fl.piece(GAME, "fuel"))
    built = cx.parse(shot.lines(-8, best.axle_z, piece_in, 2, [best.deg], 30, 9.0, 1))
    found = reach.search(built, None, mark, GAME)
    goes = {round(h[0] / 0.0254, 1) for h in found["clean"]}
    assert set(best.goes_in) <= goes
