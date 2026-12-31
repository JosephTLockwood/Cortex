"""Pockets in a plate: every wall as thick as asked, measured on the finished shapes; what sits on the plate stays
whole; a plate with too little room is left alone. OpenCascade works the same pockets out its own way."""
import dataclasses
import math
import random

import pytest

from cortex.calc import pockets
from cortex.calc.pockets import Settings

S = Settings(rib=0.1875, edge=0.25, hole=0.1875, corner=0.125, least=0.5, apart=3)
WALLS = ("rib", "edge", "hole", "corner", "least")


def square(half):
    return [(-half, -half), (half, -half), (half, half), (-half, half)]


def walls(found, rim, holes=(), solid=()):
    return pockets.measure(found, pockets.outline(rim), [pockets.ring(*h) for h in holes],
                           [pockets.outline(s) if isinstance(s, list) else pockets.ring(*s) for s in solid])


def good(found, rim, holes=(), solid=(), s=S):
    got = walls(found, rim, holes, solid)
    assert all(got[n] >= getattr(s, n) - 0.0001 for n in WALLS), got
    assert got["seat"] >= s.seat - 0.0001


# ------------------------------------------------------------------------------------------------------ the geometry
def test_one_window_by_hand():
    """A 3 in square, no ribs: 3 - 2 x 0.25 across, less the four corners a radius of 1/8 in leaves."""
    room = pockets.Room(square(1.5), [])
    room.loop(square(1.5), S.edge + S.corner)
    one, = (pockets._grown(p, S.corner) for p in room.paths())
    assert pockets.area(one) == pytest.approx(2.5**2 - (4 - math.pi) * 0.125**2, abs=1e-9)


def test_too_little_room_leaves_the_plate_solid():
    assert pockets.pockets(square(0.6), [((0, 0), 0.1)], [], [], S) == []
    holes = [((x, z), 0.1) for x in (-1, 0, 1) for z in (-1, 0, 1)]
    assert pockets.pockets(square(1.5), holes, [], [], S) == []


def test_what_has_to_stay_is_whole():
    solid = [((0, 0), 1.2), [(2, 2), (3.5, 2), (3.5, 3.5), (2, 3.5)]]
    found = pockets.pockets(square(5), [((-3, -3), 0.5)], [], solid, S)
    assert len(found) > 5
    good(found, square(5), [((-3, -3), 0.5)], solid)


def test_a_hole_that_nothing_would_hold_gets_a_rib():
    """The hole's ring almost meets the solid strip, so one place counts for both, and only the narrow gap is there."""
    strip, hole = [(-5, -5), (5, -5), (5, -3), (-5, -3)], ((0.0, -2.35), 0.1)
    found = pockets.pockets(square(5), [hole], [], [strip], S)
    good(found, square(5), [hole], [strip])
    assert not any(pockets.inside(hole[0], [tuple(p) for p in pockets.dots(x).tolist()]) for x in found)


def test_no_hole_hangs_on_one_side(monkeypatch):
    """A hole just off a solid strip got one short stem down to it; now a rib holds it from the other side too."""
    strip, hole = [(-5, -5), (5, -5), (5, -3), (-5, -3)], ((0.0, -2.4), 0.1)
    alone = [pockets.ring((0.0, 0.0), 2.0)]
    assert pockets.one_sided(alone, [((0.0, 0.0), 1.0)]) == []          # it falls out: another rule sees to that
    (c, end), = pockets.one_sided(alone, [((1.6, 0.0), 0.5)])           # held on its right only
    assert c == (1.6, 0.0) and end == pytest.approx((-2.0, 0.0), abs=0.08)
    assert hung(pockets.pockets(square(5), [hole], [], [strip], S), [hole], S) == []
    monkeypatch.setattr(pockets, "one_sided", lambda *_: [])
    found = pockets.pockets(square(5), [hole], [], [strip], S)
    monkeypatch.undo()
    assert len(hung(found, [hole], S)) == 1                             # what it was like without the rule


def hung(found, holes, s):
    return pockets.one_sided(found, [(c, r + s.hole) for c, r in holes])


def open_by(found):
    """The widest gap in any pocket's edge. One of 0.0001 in, and a CAD program left the whole pocket out."""
    return max(math.dist(p.b, q.a) for x in found for p, q in zip(x, x[1:] + x[:1], strict=True))


def test_an_edge_with_specks_and_a_gap_is_closed():
    """A 2 in square of which one side starts 0.0001 in late, with a speck in a corner."""
    loop = [pockets.Line((0, 0), (2, 0)), pockets.Line((2, 0), (2, 1.999)), pockets.Line((2, 1.999), (1.999, 2)),
            pockets.Line((1.999, 2), (0, 2)), pockets.Line((0, 1.9999), (0, 0))]
    got = pockets._clean(loop)
    assert len(got) == 4 and open_by([got]) == 0 and pockets.area(got) == pytest.approx(4, abs=0.002)


def to_line(p: tuple, a: tuple, b: tuple) -> float:
    d = (b[0] - a[0], b[1] - a[1])
    t = max(0, min(1, ((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / (d[0] ** 2 + d[1] ** 2)))
    return math.dist(p, (a[0] + t * d[0], a[1] + t * d[1]))


def plate(seed):
    """Something like a real one: an uneven outline with a notch, and holes of three sizes."""
    r = random.Random(seed)
    rim = [(-6, -3 - r.random()), (r.uniform(-2, 0), -3), (r.uniform(0.5, 2), -1.5), (6, -3), (6 + r.random(), 3),
           (r.uniform(-3, 3), 4 + r.random()), (-6, 3)]
    holes: list = []
    while len(holes) < 9:
        c, big = (r.uniform(-6, 6), r.uniform(-3, 4)), r.choice([0.1, 0.1, 0.25, 0.5625])
        far = min(to_line(c, *ab) for ab in zip(rim, rim[1:] + rim[:1], strict=True))
        if pockets.inside(c, rim) and far > big + 0.1 and all(math.dist(c, d) > big + q + 0.1 for d, q in holes):
            holes.append((c, big))
    return rim, holes


@pytest.mark.parametrize("seed", range(12))
def test_no_wall_is_thinner_than_asked_on_any_plate(seed):
    rim, holes = plate(seed)
    for s in (S, dataclasses.replace(S, rib=0.3, edge=0.15, corner=0.0625, apart=1.5, least=0.1)):
        found = pockets.pockets(rim, holes, [], [], s)
        assert found and min(math.dist(p.a, p.b) for x in found for p in x) >= pockets.SPECK
        assert open_by(found) < 1e-8 and hung(found, holes, s) == []
        good(found, rim, holes, s=s)
        rings = [[tuple(p) for p in pockets.dots(x).tolist()] for x in found]
        assert not any(pockets.inside(c, x) for c, _ in holes for x in rings)


def opencascade(room, r):
    """The same room by OpenCascade's own cutting and offsetting: the areas of all its pockets."""
    pytest.importorskip("OCP")
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.BRepBuilderAPI import (
        BRepBuilderAPI_MakeEdge,
        BRepBuilderAPI_MakeFace,
        BRepBuilderAPI_MakePolygon,
        BRepBuilderAPI_MakeWire,
    )
    from OCP.BRepGProp import BRepGProp
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakeOffset
    from OCP.BRepTools import BRepTools
    from OCP.collections import List_TopoDS_Shape
    from OCP.GeomAbs import GeomAbs_Arc
    from OCP.gp import gp_Ax2, gp_Circ, gp_Dir, gp_Pnt
    from OCP.GProp import GProp_GProps
    from OCP.TopAbs import TopAbs_FACE, TopAbs_WIRE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    def poly(corners):
        m = BRepBuilderAPI_MakePolygon()
        for x, y in corners:
            m.Add(gp_Pnt(x, y, 0))
        m.Close()
        return BRepBuilderAPI_MakeFace(m.Wire()).Face()

    def every(shape, kind, cast):
        e = TopExp_Explorer(shape, kind)
        while e.More():
            yield cast(e.Current())
            e.Next()

    plates, tools = List_TopoDS_Shape(), List_TopoDS_Shape()
    plates.Append(poly(room.rim))
    for c, far in room.discs.items():
        edge = BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(*c, 0), gp_Dir(0, 0, 1)), far)).Edge()
        tools.Append(BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakeWire(edge).Wire()).Face())
    for (a, b), far in room.bands.items():
        n = (a[1] - b[1]) / math.dist(a, b) * far, (b[0] - a[0]) / math.dist(a, b) * far
        tools.Append(poly([(p[0] + s * n[0], p[1] + s * n[1]) for p, s in ((a, 1), (b, 1), (b, -1), (a, -1))]))
    cut = BRepAlgoAPI_Cut()
    cut.SetArguments(plates)
    cut.SetTools(tools)
    cut.Build()
    out = []
    for face in every(cut.Shape(), TopAbs_FACE, TopoDS.Face):
        o = BRepOffsetAPI_MakeOffset(BRepTools.OuterWire_s(face), GeomAbs_Arc)
        o.Perform(r)
        got = GProp_GProps()
        wire = next(every(o.Shape(), TopAbs_WIRE, TopoDS.Wire))
        BRepGProp.SurfaceProperties_s(BRepBuilderAPI_MakeFace(wire).Face(), got)
        out.append(abs(got.Mass()))
    return out


@pytest.mark.parametrize("seed", range(2))
def test_opencascade_finds_the_same_pockets(seed, monkeypatch):
    rim, holes = plate(seed)
    rooms, real = [], pockets.Room.paths
    monkeypatch.setattr(pockets.Room, "paths", lambda room: rooms.append(room) or real(room))
    found = pockets.pockets(rim, holes, [], [], S)
    ours = [pockets.area(pockets._grown(x, S.corner)) for x in real(rooms[-1])]
    theirs = sorted(a for a in opencascade(rooms[-1], S.corner) if a >= S.least)
    assert sorted(a for a in ours if a >= S.least) == pytest.approx(theirs, abs=1e-5)
    assert sorted(pockets.area(x) for x in found) == pytest.approx(theirs, abs=0.01)     # without its specks
