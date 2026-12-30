"""Pockets in a plate: every wall as thick as asked, measured on the finished shapes; what sits on the plate stays
whole; a plate with too little room is left alone. OpenCascade works the same pockets out its own way."""
import dataclasses
import math
import random

import pytest
from cortex.concept import arm_drive, bumper_intake, kit, launch, pockets, real_check, start
from cortex.concept.kit import Kit
from cortex.concept.pockets import Settings
from cortex.concept.sc_design import run

needs_app = pytest.mark.skipif(launch.solidcraft() is None, reason="SolidCraft is not installed")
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
    """The widest gap in any pocket's edge. One of 0.0001 in, and SolidCraft left the whole pocket out."""
    return max(math.dist(p.b, q.a) for x in found for p, q in zip(x, x[1:] + x[:1], strict=True))


def test_an_edge_with_specks_and_a_gap_is_closed():
    """A 2 in square of which one side starts 0.0001 in late, with a speck in a corner."""
    loop = [pockets.Line((0, 0), (2, 0)), pockets.Line((2, 0), (2, 1.999)), pockets.Line((2, 1.999), (1.999, 2)),
            pockets.Line((1.999, 2), (0, 2)), pockets.Line((0, 1.9999), (0, 0))]
    got = pockets._clean(loop)
    assert len(got) == 4 and open_by([got]) == 0 and pockets.area(got) == pytest.approx(4, abs=0.002)


def plate(seed):
    """Something like a real one: an uneven outline with a notch, and holes of three sizes."""
    r = random.Random(seed)
    rim = [(-6, -3 - r.random()), (r.uniform(-2, 0), -3), (r.uniform(0.5, 2), -1.5), (6, -3), (6 + r.random(), 3),
           (r.uniform(-3, 3), 4 + r.random()), (-6, 3)]
    holes: list = []
    while len(holes) < 9:
        c, big = (r.uniform(-6, 6), r.uniform(-3, 4)), r.choice([0.1, 0.1, 0.25, 0.5625])
        far = min(kit.to_line(c, *ab) for ab in zip(rim, rim[1:] + rim[:1], strict=True))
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


# ---------------------------------------------------------------------------------------------------------- in the kit
@pytest.fixture(scope="module")
def sizes():
    return arm_drive.build().v


@pytest.fixture(scope="module")
def light(sizes):
    with kit.lighter():
        return arm_drive.build(sizes=sizes)


@needs_app
def test_a_design_made_the_usual_way_has_no_pockets(sizes):
    k = arm_drive.build(sizes=sizes)
    assert k.pocketed == {} and not any("pocket" in str(p) for _, p in k.todo)


@needs_app
@pytest.mark.parametrize("body", ["Arm plate left", "Hinge plate left"])
def test_real_plates_of_the_arm_drive(light, body):
    q = light.pocketed[body]
    assert light.problems == []
    good(q.found, q.rim, q.holes, q.solid)
    assert hung(q.found, q.holes, q.settings) == []


@needs_app
def test_a_real_tower_of_the_intake():
    with kit.lighter():
        k = bumper_intake.build(sizes=bumper_intake.rough("crescendo_2024"))
    q = k.pocketed["Tower left"]
    good(q.found, q.rim, q.holes, q.solid)
    assert hung(q.found, q.holes, q.settings) == []
    assert k.problems == [] and len(q.found) > 10 and open_by(q.found) < 1e-8


def nearest(q, p):
    """From a place on the plate, by its own middle, to the nearest pocket's edge; it must not be in one."""
    assert not any(pockets.inside(p, [tuple(d) for d in pockets.dots(x).tolist()]) for x in q.found)
    return min(pockets.gap([pockets.Line(p, (p[0] + 1e-6, p[1]))], x)[0] for x in q.found)


@needs_app
def test_the_two_places_the_lead_wants_whole(light):
    """The arm from its hinge to its tube, and the tower round the gearbox plate's low post, down to the rail."""
    arm = light.pocketed["Arm plate left"]
    for p in ((1.5, 0), (3, 0), (3, -1.7), (4.5, 0.8), (5.4, -2)):
        assert nearest(arm, p) > 0.15, p
    assert min(pockets.box(x)[0] for x in arm.found) > 5.6
    with kit.lighter():
        tower = bumper_intake.build(sizes=bumper_intake.rough("crescendo_2024")).pocketed["Tower left"]
    x, z = min(bumper_intake.POSTS, key=lambda p: p[1])
    for up in (0, -0.4, -0.8):
        assert nearest(tower, (x - tower.at[0], z + up - tower.at[1])) > 0.5


@needs_app
@pytest.mark.parametrize("game", ["crescendo_2024", "rebuilt_2026", "reefscape_2025"])
def test_a_tower_is_whole_behind_the_module_and_the_wires(game):
    with kit.lighter():
        k = bumper_intake.build(sizes=bumper_intake.rough(game))
    q = k.pocketed["Tower left"]
    x0, x1, z1 = (k.num(e) for e in ("frame_front - module_in", "frame_front", "module_top"))
    for loop in q.found:
        x, z = (pockets.dots(loop) + q.at).T
        assert not ((x > x0) & (x < x1) & (z < z1)).any()
    assert k.problems == [] and nearest(q, tuple(k.num(e) - v for e, v in zip(bumper_intake.tower_tie(), q.at,
                                                                              strict=True))) >= kit.WIRE_WIDE / 2


@needs_app
def test_every_bolt_head_nut_and_bearing_counts(light):
    """On the hinge plate: gearbox shim, two frame tubes, the bearing, the hinge's spacers, eight more in the plate."""
    seats = light.seats("Hinge plate left")
    assert sum(isinstance(s, list) for s in seats) == 3
    round_ = sorted({round(s[1], 3) for s in seats if not isinstance(s, list)})
    assert round_[0] == pytest.approx(0.18, abs=0.001) and 0.375 in round_ and 0.613 in [round(r, 3) for r in round_]


def test_a_settings_name_nobody_knows_is_refused():
    with pytest.raises(KeyError), kit.lighter(ribs="1 in"):
        pass


@needs_app
def test_after_a_changed_size_it_says_to_cut_them_again(light):
    now = {n: v for n, v in light.v.items()}
    assert arm_drive.build(now).problems == []
    longer = arm_drive.build({**now, "arm_length": now["arm_length"] + 1}).problems
    assert len(longer) == 1 and longer[0].startswith("Arm plate left: a size has changed") and "again" in longer[0]
    assert arm_drive.build({**now, "hinge_x": now["hinge_x"] + 0.5}).problems == []       # they move along
    ribs = arm_drive.build({**now, "pocket_rib": 0.3}).problems
    assert len(ribs) == 2


def drawn(path, found, rim, holes):
    """A laser file, as SolidCraft writes one: mm."""
    out = ["0", "SECTION", "2", "ENTITIES"]
    for x in [*found, pockets.outline(rim), *(pockets.ring(*h) for h in holes)]:
        for p in x:
            if isinstance(p, pockets.Line):
                rows = [(10, p.a[0]), (20, p.a[1]), (11, p.b[0]), (21, p.b[1])]
            else:
                a, b = sorted((math.degrees(p.start), math.degrees(p.start + p.turn)))
                rows = [(10, p.c[0]), (20, p.c[1]), (40, p.r), *([] if len(x) == 1 else [(50, a), (51, b)])]
            out += ["0", "LINE" if isinstance(p, pockets.Line) else "CIRCLE" if len(x) == 1 else "ARC"]
            for code, v in rows:
                out += [str(code), repr(v if code > 41 else v * 25.4)]
    path.write_text("\n".join([*out, "0", "ENDSEC", "0", "EOF"]))
    return path


def test_the_laser_file_is_measured_by_itself(tmp_path):
    rim, holes = plate(3)
    found = pockets.pockets(rim, holes, [], [], S)
    q = kit.Pocketed(["P"], (0, 0), found, rim, holes, [], [], S)
    bad, cut = kit.as_cut(q, drawn(tmp_path / "good.dxf", found, rim, holes))
    assert bad == [] and cut.pockets == len(found)
    assert cut.before - cut.after == pytest.approx(sum(map(pockets.area, found)), abs=1e-6)
    moved = [dataclasses.replace(p, **{n: (getattr(p, n)[0] + 0.05, getattr(p, n)[1])
                                       for n in ("a", "b", "c") if n in p.__dataclass_fields__}) for p in found[0]]
    bad, _ = kit.as_cut(q, drawn(tmp_path / "moved.dxf", [moved, *found[1:]], rim, holes))
    assert any("thinner than" in b for b in bad)
    bad, _ = kit.as_cut(q, drawn(tmp_path / "gone.dxf", found[1:], rim, holes))
    assert any("1 of its" in b for b in bad)


def test_a_plate_with_too_little_room_is_said_to_be_solid(tmp_path):
    with kit.lighter():
        k = Kit({"t": ("0.25 in", "a plate")})
        k.sheet("Small", [("-0.6 in", "-0.6 in"), ("0.6 in", "-0.6 in"), ("0.6 in", "0.6 in"), ("-0.6 in", "0.6 in")],
                ("0 in", "t"))
        k.hole("Small", ("0 in", "0 in"))
        first = len(k.todo)
        k.pocket(["Small"], ("0 in", "0 in"))
    assert k.pocketed["Small"].found == [] and any("left solid" in n for n in k.notes)
    assert [c for c, _ in k.todo[first:]] == ["parameters.add"]                           # nothing is cut
    q = k.pocketed["Small"]
    lines = real_check.lighter(k, {"Small": drawn(tmp_path / "s.dxf", [], q.rim, q.holes)})
    assert "left solid" in lines[0] and lines[-1] == real_check.LOADS


# ----------------------------------------------------------------------------------------------------- in SolidCraft
@pytest.fixture(scope="module")
def made(tmp_path_factory):
    folder = tmp_path_factory.mktemp("light")
    with kit.lighter():
        k = start.make(arm_drive, "arm_drive", folder, folder / "lib")
    return k, folder


@needs_app
def test_a_pocketed_drive_passes_and_its_laser_files_have_the_pockets(made):
    k, folder = made
    assert k.problems == []
    for body, number in (("Arm plate left", 1), ("Hinge plate left", 2)):
        q = k.pocketed[body]
        shapes = kit.loops(folder / "laser" / f"{arm_drive.SEASON}-{number:02d}.dxf")
        sizes = sorted(abs(pockets.area(x)) for x in shapes)
        assert all(min(abs(pockets.area(x) - s) for s in sizes) < 1e-3 for x in q.found) and len(q.found) >= 5
    r = real_check.check(arm_drive, folder / "arm_drive.sc")
    assert r.bad == [] and real_check.LOADS in r.notes
    assert sum("lb before" in n for n in r.notes) == 2


@needs_app
def test_a_part_over_a_pocket_is_named(made, tmp_path):
    k, folder = made
    q = k.pocketed["Arm plate left"]
    p = pockets.dots(max(q.found, key=pockets.area)).mean(axis=0) + q.at
    y = k.num(k.face("Arm plate left", 1, 1))
    lump = ("solid.box", {"center": [p[0] * 25.4, (y + 0.05) * 25.4, p[1] * 25.4], "length": 5, "width": 2.54,
                          "height": 5, "operation": "new", "body_name": "Lump"})
    run([lump], folder / "arm_drive.sc", tmp_path / "bad.sc")
    bad = real_check.check(arm_drive, tmp_path / "bad.sc").bad
    assert any(b.startswith("Arm plate left: Lump lies over one of its pockets") for b in bad)


@needs_app
def test_a_changed_size_is_said_and_the_pockets_cut_again(made, tmp_path):
    """The size is typed in SolidCraft; its pockets don't follow. Then the design is made again from that file."""
    _, folder = made
    run([("parameters.change", {"changes": {"arm_length": "19 in"}})], folder / "arm_drive.sc", tmp_path / "typed.sc")
    bad = real_check.check(arm_drive, tmp_path / "typed.sc").bad
    assert any("a size has changed since its pockets were cut" in b for b in bad)
    k = start.make(arm_drive, "arm_drive", tmp_path / "again", folder / "lib", like=tmp_path / "typed.sc")
    assert k.problems == [] and k.v["arm_length"] == pytest.approx(19)
    r = real_check.check(arm_drive, tmp_path / "again" / "arm_drive.sc")
    assert r.bad == []
