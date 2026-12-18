"""The field step: STEP to tagged mesh, staged pieces dropped, markers measured and checked. Fast tests use tiny
synthetic meshes; tests that convert a real field are marked `slow` (uv run pytest -m slow)."""
import numpy as np
import pytest
import yaml
from cortex.concept import pack
from cortex.concept.field import markers, mesh, pieces

REG = pack.registry()
TWO = [REG["reference"], "reefscape_2025"]
MARKED = [g for g in pack.game_ids() if (pack.GAMES / g / markers.FILE).exists()]
BOX_TRIS = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6),
            (0, 6, 4), (1, 5, 7), (1, 7, 3)]


def boxes(*spans) -> mesh.Field:
    """A field made of axis-aligned boxes, each ((x0, y0, z0), (x1, y1, z1)): one solid per box."""
    V, T, solid = [], [], []
    for i, (lo, hi) in enumerate(spans):
        V += [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        T += [tuple(8 * i + k for k in tri) for tri in BOX_TRIS]
        solid += [i] * 12
    return mesh.Field(np.array(V, np.float32), np.array(T, np.int32), np.array(solid, np.int32),
                      np.array([f"wall/box {i}" for i in range(len(spans))]))


def plate_with_hole(half=0.3):
    """A 2 m square plate, 2 cm thick, top at z = 1, with a square hole of this half-width in the middle."""
    return boxes(((-1, -1, 0.98), (-half, 1, 1)), ((half, -1, 0.98), (1, 1, 1)),
                 ((-half, -1, 0.98), (half, -half, 1)), ((-half, half, 0.98), (half, 1, 1)))


def as_marker(entry: dict, kind="opening", **more) -> dict:
    """A measured pack entry as `markers.load` would return it."""
    seed = entry.get("measured_from", {}).get("seed", entry["value"]["position"])
    return ({"use": "target", "kind": kind, "piece": None, "align": None, "expect": {}, "seed": np.array(seed, float)}
            | {k: np.array(v, float) for k, v in entry["value"].items()} | more)


def post():
    """A 4 cm square post, 1 m tall, on a floor plate, with a 12 cm collar round it from z = 0.60 to 0.65."""
    return boxes(((-1, -1, -0.02), (1, 1, 0)), ((-0.02, -0.02, 0), (0.02, 0.02, 1)),
                 ((-0.06, -0.06, 0.6), (0.06, 0.06, 0.65)))


def test_weld_merges_equal_points():
    pts = np.array([[0, 0, 0], [1, 0, 0], [0, 0, 0], [1, 0, 1e-6], [0, 2, 0]], np.float32)
    V, index = mesh.weld(pts)
    assert len(V) == 3 and index[0] == index[2] and index[1] == index[3]
    assert np.allclose(V[index], pts, atol=1e-5)
    with pytest.raises(ValueError, match="larger than 40 m"):
        mesh.weld(pts * 1000)                       # a mesh still in millimetres


def test_touching_and_cast():
    field = plate_with_hole()
    points = [[0, 0, 1.2], [0.6, 0, 1.05], [0, 0, 0.99]]
    assert field.touching(points, 0.1).tolist() == [False, True, False]
    assert field.touching(points, 0.31).tolist() == [False, True, True]
    t, solid = field.cast([[0.6, 0, 2], [0, 0, 2]], [[0, 0, -1], [0, 0, -1]])
    assert t[0] == pytest.approx(1.0) and solid.tolist() == [1, -1]
    assert len(field.without([1]).T) == 36 and not field.without([1]).touching([[0.6, 0, 1.05]], 0.1)[0]


def test_step_converts_with_a_solid_tag_on_every_triangle(tmp_path):
    """The converter reads triangles back from an STL file: each solid must get its own triangles, in metres."""
    from OCP.BRep import BRep_Builder
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeSphere
    from OCP.gp import gp_Pnt
    from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
    from OCP.TopoDS import TopoDS_Compound

    compound, builder = TopoDS_Compound(), BRep_Builder()
    builder.MakeCompound(compound)
    builder.Add(compound, BRepPrimAPI_MakeBox(gp_Pnt(0, 0, 0), gp_Pnt(1000, 200, 300)).Shape())
    builder.Add(compound, BRepPrimAPI_MakeSphere(gp_Pnt(5000, 0, 0), 250).Shape())
    builder.Add(compound, BRepPrimAPI_MakeBox(gp_Pnt(-3000, 0, 0), gp_Pnt(-2900, 100, 100)).Shape())
    official = tmp_path / "games" / "tiny" / "field" / "official"
    official.mkdir(parents=True)
    writer = STEPControl_Writer()
    writer.Transfer(compound, STEPControl_AsIs)
    assert writer.Write(str(official / "FE-tiny.step")) == 1

    info = mesh.build("tiny", tmp_path / "games", tmp_path / "build")
    assert info["solids"] == 3 and not info["cached"]
    assert mesh.build("tiny", tmp_path / "games", tmp_path / "build")["cached"]      # same STEP: not converted again
    field = mesh.Field.read("tiny", tmp_path / "build")
    spans = [((0, 0, 0), (1, 0.2, 0.3)), ((4.75, -0.25, -0.25), (5.25, 0.25, 0.25)), ((-3, 0, 0), (-2.9, 0.1, 0.1))]
    for i, (lo, hi) in enumerate(spans):
        pts = field.V[field.T[field.solid == i]].reshape(-1, 3)
        assert np.allclose(pts.min(0), lo, atol=0.003) and np.allclose(pts.max(0), hi, atol=0.003), i
    (official / "FE-tiny.step").write_bytes((official / "FE-tiny.step").read_bytes() + b"\n")
    assert not mesh.build("tiny", tmp_path / "games", tmp_path / "build")["cached"]  # STEP changed: converted again


def _cloud(shape, ext, rng):
    """Surface points of a piece with these sorted extents, turned to a random orientation."""
    a, b = rng.uniform(0, 2 * np.pi, 399), rng.uniform(-1, 1, 399)
    if shape == "sphere":
        s = np.sqrt(1 - b * b)
        p = ext[0] / 2 * np.column_stack([s * np.cos(a), s * np.sin(a), b])
    elif shape == "torus":
        tube, ring = ext[0] / 2, ext[1] / 2 - ext[0] / 2
        w = (ring + tube * np.cos(b * np.pi))
        p = np.column_stack([w * np.cos(a), w * np.sin(a), tube * np.sin(b * np.pi)])
    elif shape == "cylinder":
        p = np.column_stack([ext[0] / 2 * np.cos(a), ext[0] / 2 * np.sin(a), b * ext[2] / 2])
    else:
        p = (rng.integers(0, 2, (399, 3)) - 0.5) * ext
    q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
    return p @ q.T


@pytest.mark.parametrize("game", TWO)
def test_staged_pieces_are_found_and_lookalikes_are_not(game):
    """A solid the size of a pack piece is staged, however it lies; one 15 % bigger, or a box that only fits a
    sphere's bounding box, is field."""
    rng = np.random.default_rng(1)
    ext = pieces.extents(game)
    assert ext, "the pack's pieces have shapes this module knows"
    clouds = []
    for shape, e in ext.values():
        clouds += [_cloud(shape, e, rng) + rng.uniform(-5, 5, 3), 1.15 * _cloud(shape, e, rng),
                   _cloud("box", e, rng) if shape == "sphere" else 0.85 * _cloud(shape, e, rng)]
    V = np.vstack(clouds).astype(np.float32)
    T = np.arange(len(V), dtype=np.int32).reshape(-1, 3)
    field = mesh.Field(V, T, np.repeat(np.arange(len(clouds)), 399)[T[:, 0]], np.array(["x"] * len(clouds)))
    found = pieces.staged(field, ext)
    same_size = {}
    for i, (name, (_, e)) in enumerate(ext.items()):
        same_size.setdefault(e, []).append(3 * i)
        assert 3 * i in found[name] and 3 * i + 1 not in found[name] and 3 * i + 2 not in found[name]
    assert sorted(i for ids in found.values() for i in set(ids)) == sorted(
        i for ids in same_size.values() for i in ids for _ in ids)


def test_measure_finds_the_hole_and_the_marker_passes():
    field = plate_with_hole(0.3)
    entry, notes = markers.measure(field, "opening", [0.1, -0.05, 0.99], [0, 0, -1])
    m = as_marker(entry)
    got = markers.measured(m)
    assert notes == [] and np.allclose(m["position"], [0, 0, 0.99], atol=0.005) and len(m["outline"]) == 4
    assert (got["across"], got["along"], got["top"]) == pytest.approx((0.6, 0.6, 0.99), abs=0.01)
    assert entry["measured_from"]["instance"].startswith("box ")
    (ok, line), = markers.check(field, {"hole": m})
    assert ok and line.startswith("hole (target opening): ok")
    _, notes = markers.measure(boxes(((0.3, -1, 0.9), (0.4, 1, 1.1))), "opening", [0, 0, 1], [0, 0, -1])
    assert "rim not found" in notes[0]              # one wall is not an opening
    with pytest.raises(ValueError, match="no opening"):
        markers.measure(field, "opening", [0, 0, 3], [0, 0, -1])


@pytest.mark.parametrize("wrong, says", [
    (lambda m: m | {"position": m["position"] + [0.5, 0, 0]}, "blocked"),
    (lambda m: m | {"outline": m["outline"] + [0.1, 0.1, 0]}, "outline points are off the field"),
    (lambda m: m | {"entry": np.array([0.0, 0.0, 1.0])}, "blocked"),                  # coming up through the lid
    (lambda m: m | {"entry": np.array([1.0, 0.0, 0.0])}, "not square to the entry direction"),
    (lambda m: m | {"outline": m["outline"][:2]}, "fewer than 3 points"),
    (lambda m: m | {"kind": "hoop"}, "unknown kind"),
])
def test_a_wrong_opening_is_reported(wrong, says):
    field = boxes(*[(lo, hi) for lo, hi in ((s.min(0), s.max(0)) for s in (
        plate_with_hole().V.reshape(4, 8, 3)))], ((-1, -1, 0.5), (1, 1, 0.52)))      # a lid 0.5 m under the hole
    m = as_marker(markers.measure(field, "opening", [0, 0, 0.99], [0, 0, -1])[0])
    assert markers.check(field, {"hole": m})[0][0]
    (ok, line), = markers.check(field, {"hole": wrong(m)})
    assert not ok and "WARNING" in line and says in line


def test_peg_is_measured_and_a_wrong_peg_is_reported():
    field = post()
    entry, _ = markers.measure(field, "peg", [0.03, -0.02, 1.1], [0.05, 0, -1])       # rough point, rough direction
    m = as_marker(entry, "peg")
    assert np.allclose(m["position"], [0, 0, 1], atol=0.004) and np.allclose(m["entry"], [0, 0, -1], atol=0.02)
    assert m["radius"] == pytest.approx(0.02, abs=0.006) and m["length"] == pytest.approx(0.345, abs=0.02)
    assert markers.measured(m)["angle"] == pytest.approx(np.pi / 2, abs=0.03)
    (ok, line), = markers.check(field, {"post": m})
    assert ok and "peg 13." in line
    for wrong, says in ((m | {"position": m["position"] + [0.2, 0, 0]}, "no peg along the marked axis"),
                        (m | {"length": 0.6}, "blocks a sleeve"),
                        (m | {"length": 0.0}, "usable length"),
                        (m | {"entry": np.array([0.0, 0.0, 1.0]), "position": np.array([0.0, 0.0, 0.0])}, "blocked")):
        (ok, line), = markers.check(field, {"post": wrong})
        assert not ok and says in line, says
    with pytest.raises(ValueError, match="no peg|nothing peg-like"):
        markers.measure(field, "peg", [0.5, 0.5, 3.0], [0, 0, 1])


def test_point_is_measured_and_a_wrong_point_is_reported():
    field = plate_with_hole()
    entry, _ = markers.measure(field, "point", [0.6, 0.1, 1.3], [0, 0, -1])
    m = as_marker(entry, "point")
    assert np.allclose(m["position"], [0.6, 0.1, 1.0], atol=1e-3)
    (ok, line), = markers.check(field, {"spot": m})
    assert ok and "on the field" in line
    for wrong, says in ((m | {"position": m["position"] + [0, 0, 0.1]}, "off the field"),
                        (m | {"entry": np.array([0.0, 0.0, 1.0])}, "blocked")):       # arriving through the plate
        (ok, line), = markers.check(field, {"spot": wrong})
        assert not ok and says in line, says
    with pytest.raises(ValueError, match="no surface"):
        markers.measure(field, "point", [0, 0, 1.3], [0, 0, -1])                      # straight through the hole


def test_a_marker_that_disagrees_with_the_manual_is_reported(tmp_path):
    """`expect` names cited pack entries; the check compares the measurement with each."""
    def cite(value, unit):
        return {"value": value, "unit": unit, "source": {"page": 1}, "quote": "q"}
    (tmp_path / "g" / "field").mkdir(parents=True)
    dims = {"hole": cite({"width": 0.6, "depth": 23.6}, "m"), "narrow": cite(20, "in"), "level": cite(0, "deg")}
    (tmp_path / "g" / "field" / "field.yaml").write_text(yaml.safe_dump({"dimensions": dims}), encoding="utf-8")
    field = plate_with_hole()
    entry, _ = markers.measure(field, "opening", [0, 0, 0.99], [0, 0, -1])
    where = "field/field.yaml:dimensions."
    markers.save("g", {"good": {"use": "target", "kind": "opening", "expect": {"across": where + "hole.width"}} | entry,
                       "bad": {"use": "target", "kind": "opening", "expect": {
                           "across": where + "narrow", "angle": where + "level", "top": where + "missing",
                           "length": where + "narrow"}} | entry}, tmp_path)
    marks = markers.load("g", tmp_path)
    (ok, good), (not_ok, bad) = markers.check(field, marks, expected=markers.cited("g", marks, tmp_path))
    assert ok and "across 23.62 in. (manual 23.62 in.)" in good
    assert not not_ok and "across 23.62 in. but the manual says 20.00 in." in bad
    assert "angle 90.0 deg but the manual says 0.0 deg" in bad
    assert "expect top: nothing to compare with" in bad and "expect length: nothing to compare with" in bad


def test_a_second_hole_is_measured_where_it_is():
    """Two plates 3 m apart: the second one's hole is 5 cm narrower, and there is nothing 3 m the other way."""
    a, b = plate_with_hole(0.3), plate_with_hole(0.25)
    field = boxes(*[(s.min(0), s.max(0)) for s in a.V.reshape(4, 8, 3)],
                  *[(s.min(0) + [3, 0, 0], s.max(0) + [3, 0, 0]) for s in b.V.reshape(4, 8, 3)])
    first = markers.measured(as_marker(markers.measure(field, "opening", [0, 0, 0.99], [0, 0, -1])[0]))
    second = markers.measured(as_marker(markers.measure(field, "opening", [3, 0, 0.99], [0, 0, -1])[0]))
    assert second["across"] < first["across"] - 0.04
    with pytest.raises(ValueError, match="no opening"):
        markers.measure(field, "opening", [-3, 0, 0.99], [0, 0, -1])


def test_markers_file_round_trip_and_units(tmp_path):
    field = plate_with_hole()
    entry, _ = markers.measure(field, "opening", [0, 0, 0.99], [0, 0, -1])
    (tmp_path / "g" / "field").mkdir(parents=True)
    markers.save("g", {"hole": {"use": "target", "kind": "opening", "piece": "ball", "align": "length"} | entry},
                 tmp_path)
    markers.save("g", {"second": {"use": "pickup", "kind": "opening", "piece": None} | entry}, tmp_path)
    doc = yaml.safe_load((tmp_path / "g" / markers.FILE).read_text(encoding="utf-8"))
    doc["markers"]["hole"] |= {"unit": "in"}
    doc["markers"]["hole"]["value"] |= {"position": [0, 0, 39], "entry": [0, 0, -5]}
    (tmp_path / "g" / markers.FILE).write_text(yaml.safe_dump(doc), encoding="utf-8")
    back = markers.load("g", tmp_path)
    assert list(back) == ["hole", "second"] and back["second"]["use"] == "pickup" and back["hole"]["piece"] == "ball"
    assert back["hole"]["position"][2] == pytest.approx(0.9906) and back["hole"]["outline"].shape == (4, 3)
    assert back["hole"]["entry"].tolist() == [0, 0, -1] and back["second"]["expect"] == {}
    assert back["hole"]["align"] == "length" and back["second"]["align"] is None
    assert markers.load("none", tmp_path) == {}


@pytest.mark.parametrize("game", MARKED)
def test_every_marker_has_a_provenance(game):
    found, problems = pack.entries(game)
    mine = [e for e in found if e.file == markers.FILE]
    marks = markers.load(game)
    assert problems == [] and len(mine) == len(marks) > 0 and all(e.kind == "measured" for e in mine)
    assert all(m["kind"] in markers.KINDS and m["use"] in markers.USES for m in marks.values())
    sizes = pack.load(game, "pieces/pieces.yaml")["pieces"]
    assert all(m["align"] in sizes[m["piece"]]["dimensions"] for m in marks.values() if m["align"])
    assert all(m["align"] for m in marks.values() if m["kind"] == "peg"), "a peg says which piece axis slides onto it"
    assert all(v is not None for c in markers.cited(game, marks).values() for v, _ in c.values())


def test_marker_without_provenance_is_caught(tmp_path):
    (tmp_path / "g" / "field").mkdir(parents=True)
    entry, _ = markers.measure(plate_with_hole(), "opening", [0, 0, 0.99], [0, 0, -1])
    markers.save("g", {"a": {"use": "target"} | entry | {"measured_from": {"note": "by eye"}},
                       "b": {"use": "target"} | {k: v for k, v in entry.items() if k != "measured_from"}}, tmp_path)
    problems = pack.entries("g", tmp_path)[1]
    assert len(problems) == 2 and "instance" in problems[0] and "no quote, estimate or measurement" in problems[1]


@pytest.mark.slow
@pytest.mark.parametrize("game", MARKED)
def test_real_field_markers_pass_and_a_moved_one_is_reported(game):
    from cortex.concept import field
    assert {REG["reference"], "reefscape_2025"} <= set(MARKED) and len(MARKED) >= 3
    full = mesh.Field.read(game) if mesh.build(game) else None
    real, dropped = field.load(game)
    assert sum(len(v) for v in dropped.values()) > 0 and len(real.T) < len(full.T)
    for ids in dropped.values():                    # where a piece was staged there is now nothing
        centres = np.array([full.V[full.T[full.solid == i]].reshape(-1, 3).mean(0) for i in ids[:20]])
        assert len(ids) == 0 or (full.touching(centres, 0.3).all() and not real.touching(centres, 0.01).any())
    assert any("solids" in line for line in full.parts())
    marks, radius = markers.load(game), field.radii(game)
    lines = markers.check(real, marks, radius, markers.cited(game, marks))
    assert marks and len(lines) == len(marks)
    # every target passes against the mesh and the manual; a pickup may warn (docs/r2_results.md lists which and why)
    assert [line for (ok, line), m in zip(lines, marks.values()) if not ok and m["use"] == "target"] == []
    for kind in {m["kind"] for m in marks.values()}:
        name, m = next((n, m) for n, m in marks.items() if m["kind"] == kind)
        (ok, line), = markers.check(real, {name: m | {"position": m["position"] + [0.3, 0.3, 0.3]}}, radius)
        assert not ok and "WARNING" in line, name


@pytest.mark.parametrize("game", MARKED)
def test_brief_puts_a_pack_on_one_screen(game):
    from cortex.concept import brief
    lines = brief.lines(game)
    text = "\n".join(lines)
    assert len(lines) < 40 and "size rules" in lines[0] and "starting_perimeter_length_max" in lines[0]
    assert all(f"piece {name} (" in text for name in pack.load(game, "pieces/pieces.yaml")["pieces"])
    assert " scores " in text and "estimates.yaml has: " in text and "field/field.yaml:dimensions.<key>" in text
    marked = [line for line in lines if " marker" in line and " in. up" in line]
    assert marked and sum(int(line.split(": ")[2].split(" marker")[0]) for line in marked) == len(markers.load(game))
    assert brief._common(["red_a_l4", "blue_b_l4"]) == "_l4" and brief._common(["note_a", "note_b"]) == "note_"
    assert brief._common(["x_trap_1", "y_trap_22"]) == "_trap_" and brief._common(["ab", "cd"]) == ""


def test_brief_gives_a_point_markers_piece_centre_not_where_it_touches():
    # C1F: REEFSCAPE's high algae was printed at its touch point (47 in); a concept aims at its centre (51.7 in)
    from cortex.concept import brief
    lines = brief.lines("reefscape_2025")
    high = next(line for line in lines if "reef_algae_high_pos_x," in line)
    assert "centre 51.7 in. up (touches at 46.5 in.)" in high, high
    floor = next(line for line in lines if '"floor_coral_"' in line)
    assert "centre 2.3 in. up" in floor, floor                  # a 4.5 in coral lying on the carpet
    peg = next(line for line in lines if " peg for coral" in line)
    assert "centre" not in peg                                  # a peg is shown at its tip


def test_a_round_rim_keeps_its_shape():
    """A circle's outline is simplified to a polygon close to the circle, not shrunk to a square."""
    a = np.arange(360) * 2 * np.pi / 360
    xy = 0.6 * np.column_stack([np.cos(a), np.sin(a)])
    kept = xy[markers._simplify(xy)]
    area = 0.5 * abs((kept[:, 0] * np.roll(kept[:, 1], -1) - np.roll(kept[:, 0], -1) * kept[:, 1]).sum())
    assert len(kept) > 8 and area == pytest.approx(np.pi * 0.36, rel=0.02)


def test_a_y_up_cad_is_turned_to_z_up(tmp_path):
    (tmp_path / "g" / "field").mkdir(parents=True)
    (tmp_path / "g" / "field" / "field.yaml").write_text("frame:\n  cad_axes: [x, -z, y]\n", encoding="utf-8")
    axes = mesh.cad_axes("g", tmp_path)
    assert mesh.to_pack(np.array([[1.0, 2.0, 3.0]]), axes).tolist() == [[1.0, -3.0, 2.0]]
    assert mesh.cad_axes("none", tmp_path) == ["x", "y", "z"]
    (tmp_path / "g" / "field" / "field.yaml").write_text("frame:\n  cad_axes: [x, x, y]\n", encoding="utf-8")
    with pytest.raises(ValueError, match="once each"):
        mesh.cad_axes("g", tmp_path)


def test_a_seed_on_a_surface_is_refused_not_saved_as_nan():
    """A Y-up field read as Z-up put the seed in the carpet: every ray hit at 0 and the opening came out NaN."""
    class OnASurface:
        names = np.array(["carpet"])

        def cast(self, origins, directions):
            return np.zeros(len(origins)), np.zeros(len(origins), int)

    with pytest.raises(ValueError, match="NaN"):
        markers.measure(OnASurface(), "opening", [0, 0, 2.642], [0, 0, -1])
