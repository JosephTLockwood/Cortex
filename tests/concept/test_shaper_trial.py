"""The hardware trial (docs/research/solidcraft_shaper_plan.md) on a gearbox whose every answer was worked out by
hand first. Two 8 x 4.5 in plates, four #10-32 through bolts, a Kraken X60 with four bolts, two 1/2 in hex shafts on
bearings, a 12T to 60T gear pair at 1.800 in. The box has dimensions (`t`, `gap`, `bx`), so a change is made as a
student makes it: in a design that already holds hardware."""
import math
from pathlib import Path

import pytest
from cortex.concept import draft
from cortex.concept import shaper_trial as s
from cortex.concept.sc_design import MM, run

needs_app = pytest.mark.skipif(draft.solidcraft() is None, reason="SolidCraft is not installed")
BOLTS = [("bx", "0.5 in"), ("7.5 in", "0.5 in"), ("0.5 in", "4 in"), ("7.5 in", "4 in")]
MOTOR, SHAFTS = (2.25, 2.25), [(4.05, 2.25), (6.25, 2.25)]
GEARS = (s.GearPair(MOTOR, SHAFTS[0], 12, 60),)
# 0.25 in plates 2 in apart: grip 2.5, so 2.797 in of screw -> 3 in; motor 0.25 + 0.25 -> 1/2 in; shaft 2.5 + 2 flanges
BASE = {"WCP-0263": 4, "90631A411": 4, "WCP-0207": 4, "WCP-0940": 1, "WCP-0253": 4, "WCP-0783": 4, "CUT 2.6250": 2,
        "WCP-0789": 2, "WCP-0791": 1, "20 DP 12T SplineXS (WCP number to pick)": 1,
        "20 DP 60T 1/2 hex (WCP number to pick)": 1, "Plate A": 1, "Plate B": 1}


PX = (s.Planetary(MOTOR, (5, 4)),)
# the planetary box: 1/2 in screws (0.25 in the plate, 0.25 in it); shaft 0.5 + 0.25 + 2 + 0.25 + 0.0625 = 3.0625 in
BOUGHT = {"WCP-0263": 4, "90631A411": 4, "WCP-0207": 4, "WCP-1476 WCP-1475 WCP-1474": 1, "WCP-0940": 1, "WCP-0253": 4,
          "WCP-0783": 2, "CUT 3.0625": 1, "Plate A": 1, "Plate B": 1}


def box(out, skip=(), odd=None, motor="Plate A", extra=(), shafts=SHAFTS, pilot=0.77, ring=(45, 135, 225, 315)):
    c = [("parameters.add", {"name": n, "expression": f"{v} in"}) for n, v in (("t", .25), ("gap", 2), ("bx", .5))]
    for name, z in (("Plate A", "0 in"), ("Plate B", "t + gap")):
        c.append(("solid.box", {"corner": ["0 in", "0 in", z], "length": "8 in", "width": "4.5 in", "height": "t",
                                "operation": "new", "body_name": name, "name": name}))
        holes = [(p, (odd or {}).get(k, 0.196)) for k, p in enumerate(BOLTS) if (name, k) not in skip]
        holes += [(s.i(*p), 1.125) for p in shafts]
        if name == motor:
            places = [(MOTOR[0] + math.cos(math.radians(a)), MOTOR[1] + math.sin(math.radians(a))) for a in ring]
            holes += [(s.i(*MOTOR), pilot)] * bool(pilot) + [(s.i(*p), 0.196) for p in places]
        c += [("solid.hole", {"position": [*p, f"{z} + t"], "direction": [0, 0, -1], "diameter": f"{d} in",
                              "depth": "t", "targets": [name]}) for p, d in holes]
    c += extra
    for name in ("Plate A", "Plate B"):
        c += [("component.create", {"name": name, "parent": "root", "activate": False}),
              ("component.move_bodies", {"bodies": [name], "component": name})]
    run(c, None, out)
    return out


def bar(x, y, z, *size):
    return ("solid.box", {"corner": s.i(x, y, z), **dict(zip(("length", "width", "height"), s.i(*size), strict=True)),
                          "operation": "new", "body_name": "Bar", "name": "Bar"})


def change(design, out, **values):
    run([("parameters.change", {"name": n, "expression": f"{v} in"}) for n, v in values.items()], design, out)
    return out


def less(*gone):
    """The base parts list without one through bolt's parts (or what `gone` names)."""
    out = dict(BASE)
    for pn in gone or ("WCP-0263", "90631A411", "WCP-0207"):
        out[pn] -= 1
    return out


# ------------------------------------------------------------------------------------- the rules, without SolidCraft
def test_a_through_bolt_leaves_two_threads_past_the_nut():
    # grip + 15/64 Nylock + 2/32: 2.797, 2.297, 2.547, 3.797 in
    assert [s.through_bolt(g) for g in (2.5, 2.0, 2.25, 3.5)] == [3.0, 2.5, 2.75, 4.75]
    assert s.through_bolt(4.6) is None


def test_a_motor_bolt_reaches_and_does_not_bottom_out():
    # 0.25 in of thread in a Kraken; WCP's own table says 1/2 in for a 1/4 in plate
    assert [s.motor_bolt(g, 0.25) for g in (0.25, 0.125, 0.19, 0.2)] == [0.5, 0.375, 0.375, 0.375]
    assert s.motor_bolt(3.2, 0.25) is None                           # nothing between 3 and 4-3/4 in
    assert s.X60["drilled"] - s.X60["reach"] > 0.03                  # and that stops short of the bottom


def test_spacers_add_up_or_say_so():
    assert s.stack(2.0, s.SPACERS) == [2.0]
    assert s.stack(1.25, s.HEX_SPACERS) == [1.0, 0.25]
    assert s.stack(2.04, s.SPACERS) is None


def hole(body, p, d, z):
    return {"body": body, "center": [p[0] * MM, p[1] * MM, z * MM], "axis": [0, 0, 1], "depth": 0.25 * MM,
            "diameter": d * MM, "through": True}


def circle(*angles):
    return [(2.25 + math.cos(math.radians(a)), 2.25 + math.sin(math.radians(a))) for a in angles]


def test_a_hole_moved_in_one_plate_only_names_both():
    found = s.choose([hole("A", (0.5, 0.5), 0.196, 0), hole("B", (0.6, 0.5), 0.196, 2.25)])
    assert found.items == [] and len(found.problems) == 2
    assert "only A has this hole (the nearest in B is 0.100 in off)" in found.problems[0]


def test_a_planetary_that_does_not_fit_its_holes_is_reported():
    def said(ring, stages=(5,)):
        holes = [hole("A", MOTOR, 1.125, 0), hole("B", MOTOR, 1.125, 2.25), *(hole("A", p, 0.196, 0) for p in ring)]
        return s.choose(holes, planetaries=(s.Planetary(MOTOR, stages),)).problems
    assert said(circle(45, 135, 225, 315)) == [] and said(circle(0, 180)) == [] and said(circle(90, 270)) == []
    assert "no turn of it" in said(circle(0, 30))[0]
    assert "no #10 holes on a 2 in circle" in said(circle(0))[0]
    assert "one to three of 3, 4 and 5:1" in said(circle(0, 180), (9,))[0]


def test_a_pinion_past_the_end_of_the_motor_shaft_is_reported():
    ring = circle(45, 135, 225, 315)
    holes = [hole("A", MOTOR, 0.77, 0), *(hole("A", p, 0.196, 0) for p in ring),
             hole("A", SHAFTS[0], 1.125, 0), hole("B", SHAFTS[0], 1.125, 2.25)]
    assert s.choose(holes, GEARS).problems == []                     # its far side is 0.25 + 0.25 + 0.5 = 1.0 in out
    found = s.choose(holes, (s.GearPair(MOTOR, SHAFTS[0], 12, 60, offset=0.75),)).problems
    assert len(found) == 1 and "1.500 in from the motor's face" in found[0]
    off = s.choose(holes, (s.GearPair(MOTOR, SHAFTS[0], 14, 60),)).problems
    assert len(off) == 1 and "the centres are -0.0500 in off" in off[0]


# ------------------------------------------------------------------------------------------------- on a real gearbox
@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    return tmp_path_factory.mktemp("lib")


@pytest.fixture(scope="module")
def filled(lib, tmp_path_factory):
    d = tmp_path_factory.mktemp("box")
    face = {"body": "Plate A", "point": [MM, MM, 0.25 * MM], "path": str(d / "a.dxf")}
    got = s.fill(box(d / "box.sc"), d / "filled.sc", lib, GEARS, (("file.export_face_dxf", face),))
    return got, d


@pytest.fixture(scope="module")
def bought(lib, tmp_path_factory):
    d = tmp_path_factory.mktemp("px")
    return s.fill(box(d / "a.sc", shafts=[MOTOR], pilot=None), d / "b.sc", lib, planetaries=PX), d


@needs_app
class TestFill:
    def test_every_part_is_the_one_worked_out_by_hand(self, filled):
        got, _ = filled
        assert got["problems"] == [] and got["bom"] == BASE
        assert got["check"]["overlaps"] == [] and got["check"]["unchecked_count"] == 0

    def test_the_laser_file_is_the_plate(self, filled):
        lines = (filled[1] / "a.dxf").read_text().split("\n")
        pairs = [(a.strip(), b.strip()) for a, b in zip(lines[::2], lines[1::2], strict=False)]
        shapes, one = [], {}
        for code, value in pairs[pairs.index(("2", "ENTITIES")) + 1:]:
            if code == "0":
                shapes.append(one)
                one = {"what": value}
            else:
                one.setdefault(code, value)
        shapes = [x for x in shapes if x.get("what") in ("LINE", "CIRCLE", "ARC", "LWPOLYLINE", "SPLINE")]
        assert sorted(x["what"] for x in shapes) == ["CIRCLE"] * 11 + ["LINE"] * 4
        r = math.sqrt(0.5)
        want = [(0.5, 0.5, .196), (7.5, .5, .196), (.5, 4, .196), (7.5, 4, .196), (4.05, 2.25, 1.125),
                (6.25, 2.25, 1.125), (2.25, 2.25, .77), *((2.25 + a, 2.25 + b, .196) for a in (r, -r) for b in (r, -r))]
        circles = [tuple(round(float(x[c]) * k / MM, 3) for c, k in (("10", 1), ("20", 1), ("40", 2)))
                   for x in shapes if x["what"] == "CIRCLE"]
        assert sorted(circles) == sorted(tuple(round(v, 3) for v in w) for w in want)
        corners = {(round(float(x["10"]) / MM, 3), round(float(x["20"]) / MM, 3)) for x in shapes
                   if x["what"] == "LINE"}
        assert corners == {(0, 0), (8, 0), (8, 4.5), (0, 4.5)}


@needs_app
class TestChange:
    """A plate is changed in the filled design, and it is run again."""

    def test_running_again_changes_nothing(self, filled, lib):
        got, d = filled
        again = s.fill(d / "filled.sc", d / "again.sc", lib, GEARS)
        assert again["items"] == got["items"] and again["bom"] == BASE and again["problems"] == []

    def test_a_smaller_gap(self, filled, lib):
        # grip 2.0 -> 2.297 -> 2-1/2 in; 1-1/2 spacers; shaft 2.125; beside the gear 1/4 and 1/4 + 1/2
        d = filled[1]
        got = s.fill(change(d / "filled.sc", d / "gap.sc", gap=1.5), d / "gap2.sc", lib, GEARS)
        want = {k: v for k, v in BASE.items() if k not in ("WCP-0263", "WCP-0207", "CUT 2.6250", "WCP-0791")}
        assert got["problems"] == []
        assert got["bom"] == want | {"WCP-0261": 4, "WCP-0205": 4, "CUT 2.1250": 2, "WCP-0790": 1}

    def test_thinner_plates(self, filled, lib):
        # grip 2.25 -> 2.547 -> 2-3/4 in; motor 3/8 in; shaft 2.375; the bearings stick out, so 1/8 and 1 + 1/8
        d = filled[1]
        got = s.fill(change(d / "filled.sc", d / "thin.sc", t=0.125), d / "thin2.sc", lib, GEARS)
        want = {k: v for k, v in BASE.items() if k not in ("WCP-0263", "WCP-0253", "CUT 2.6250", "WCP-0789")}
        assert got["problems"] == []
        assert got["bom"] == want | {"WCP-0262": 4, "WCP-0252": 4, "CUT 2.3750": 2, "WCP-0788": 2}
        assert sum("sticks 0.125 in" in n for n in got["notes"]) == 4

    def test_a_hole_moved_in_both_plates_takes_its_parts_along(self, filled, lib):
        d = filled[1]
        got = s.fill(change(d / "filled.sc", d / "moved.sc", bx=0.7), d / "moved2.sc", lib, GEARS)
        assert got["bom"] == BASE and got["problems"] == []
        places = [x.at[:2] for x in got["items"]]
        assert places.count((0.7, 0.5)) == 3 and (0.5, 0.5) not in places

    def test_old_hardware_in_a_changed_box_is_reported(self, filled):
        # plates 1/2 in thick: grip 3.0, and the 3 in screw ends (3 - 3 - 0.2344) / (1/32) = -7.5 threads past the nut
        d = filled[1]
        assert s.check_placed(d / "filled.sc") == []
        found = s.check_placed(change(d / "filled.sc", d / "thick.sc", t=0.5))
        assert sum("too short, -7.5 threads" in f for f in found) == 4
        moved = s.check_placed(change(d / "filled.sc", d / "moved3.sc", bx=0.7))
        assert moved == ["WCP-0263 at (0.5, 0.5): no hole there any more"]


@needs_app
class TestMistakes:
    """Each is left empty and named. Nothing is filled in quietly, and every other joint still gets its parts."""

    def test_a_missing_hole(self, lib, tmp_path):
        got = s.fill(box(tmp_path / "a.sc", skip=[("Plate B", 1)]), tmp_path / "b.sc", lib, GEARS)
        assert got["problems"] == ["bolt at (7.5, 0.5): only Plate A has this hole; left empty"]
        assert got["bom"] == less()

    def test_a_hole_of_unknown_size(self, lib, tmp_path):
        got = s.fill(box(tmp_path / "a.sc", odd={0: 0.257}), tmp_path / "b.sc", lib, GEARS)
        assert got["problems"] == ["hole at (0.5, 0.5) in Plate A: 0.257 in is not a size it knows; left empty"]
        assert got["bom"] == less()

    def test_something_in_the_way(self, lib, tmp_path):
        # the bar cuts a slice 0.1 in off the axis from a 3/8 spacer, 0.3 in high: 0.019587 sq in x 0.3
        f = box(tmp_path / "a.sc", extra=[bar(0.6, 0.2, 1.0, 0.3, 0.6, 0.3)])
        got = s.fill(f, tmp_path / "b.sc", lib, GEARS)
        assert got["problems"] == ["bolt at (0.5, 0.5): #10 spacer runs into Bar (0.00588 cubic in); left empty"]
        assert got["bom"] == less()

    def test_no_stock_screw_is_long_enough(self, lib, tmp_path):
        # 3 in gap: 3.797 in, and after 3 in the button heads jump to 4-3/4
        f = change(box(tmp_path / "a.sc"), tmp_path / "wide.sc", gap=3)
        got = s.fill(f, tmp_path / "b.sc", lib)
        assert len(got["problems"]) == 4 and all("needs a 3.797 in screw" in p for p in got["problems"])
        assert not {"WCP-1656", "90631A411"} & set(got["bom"])

    def test_a_motor_shaft_that_reaches_the_other_plate(self, lib, tmp_path):
        # 1/8 in plates 1 in apart: the 1.471 in shaft goes through Plate B, 0.3128 in wide: 0.00961 cubic in
        f = change(box(tmp_path / "a.sc"), tmp_path / "near.sc", t=0.125, gap=1)
        got = s.fill(f, tmp_path / "b.sc", lib)
        assert got["problems"] == ["motor at (2.25, 2.25): Kraken X60 runs into Plate B (0.00961 cubic in); left empty"]

    def test_a_motor_on_the_other_plate(self, lib, tmp_path):
        got = s.fill(box(tmp_path / "a.sc", motor="Plate B"), tmp_path / "b.sc", lib)
        motor = next(x for x in got["items"] if x.family == "Kraken X60")
        assert got["problems"] == [] and motor.at == pytest.approx((2.25, 2.25, 2.5)) and not motor.up
        assert got["bom"]["WCP-0253"] == 4


@needs_app
class TestPlanetary:
    """What the team would really use: a bought WCP PlanetaryX with its Kraken, bolted to a plate by its output face."""

    def test_every_part_is_the_one_worked_out_by_hand(self, bought):
        got, _ = bought
        assert got["problems"] == [] and got["bom"] == BOUGHT and got["check"]["overlaps"] == []
        assert any("20:1, 0.5 in screws go 0.2500 in into it" in n for n in got["notes"])
        assert next(x for x in got["items"] if x.family == "Kraken X60").at == pytest.approx((2.25, 2.25, -3.0))

    def test_a_third_stage_only_moves_the_motor(self, bought, lib):
        d = bought[1]
        got = s.fill(d / "b.sc", d / "c.sc", lib, planetaries=(s.Planetary(MOTOR, (5, 4, 3)),))
        want = {k: v for k, v in BOUGHT.items() if "WCP-1476" not in k} | {"WCP-1476 WCP-1475 WCP-1474 WCP-1473": 1}
        assert got["bom"] == want and got["problems"] == []
        assert next(x for x in got["items"] if x.family == "Kraken X60").at == pytest.approx((2.25, 2.25, -3.75))

    def test_a_plate_too_thin_for_the_bearing(self, bought, lib):
        d = bought[1]
        got = s.fill(change(d / "b.sc", d / "thin.sc", t=0.125), d / "d.sc", lib, planetaries=PX)
        assert got["problems"] == ["bearing at (2.25, 2.25): the bearing would go 0.125 in into the PlanetaryX, "
                                   "Plate A is too thin; bearings and shaft left out"]
        assert got["bom"]["WCP-0252"] == 4 and "WCP-0783" not in got["bom"]      # 3/8 in: 0.125 + 0.25

    def test_on_the_other_plate_with_something_behind_it(self, lib, tmp_path):
        # above Plate B (top 2.5 in): the motor is at 5.5 in, so a bar at 6 in is in its way and nothing else's
        f = box(tmp_path / "a.sc", motor="Plate B", shafts=[MOTOR], pilot=None, extra=[bar(2, 2, 6, 0.5, 0.5, 0.5)])
        got = s.fill(f, tmp_path / "b.sc", lib, planetaries=PX)
        assert len(got["problems"]) == 1
        assert "PlanetaryX at (2.25, 2.25): Kraken X60 runs into Bar (0.125" in got["problems"][0]
        assert "WCP-0940" not in got["bom"] and got["bom"]["WCP-0263"] == 4


@needs_app
def test_the_quick_check_finds_what_the_full_one_finds(filled, lib):
    """A bar in a spacer and a screw placed twice, in the finished box. Volumes by hand, not from either check."""
    got, d = filled
    twice = next(x for x in got["items"] if x.row == "WCP-0253")
    out = d / "planted.sc"
    run([bar(0.6, 0.2, 1.0, 0.3, 0.6, 0.3), *s.inserts([twice], lib)], d / "filled.sc", out)
    quick = run([("inspect.clearance", {})], out)[0]
    found = s.overlaps(out, quick)
    r, x = 0.1875, 0.1
    slice_ = (r * r * math.acos(x / r) - x * math.sqrt(r * r - x * x)) * 0.3
    screw = math.pi * (0.1805 ** 2 * 0.101 + 0.095 ** 2 * 0.5)
    assert sorted(h["volume_mm3"] / MM ** 3 for h in found) == pytest.approx(sorted([slice_, screw]), rel=1e-4)


@needs_app
@pytest.mark.parametrize("name, file, size", [
    ("#10-32 button screw", "WCP-0252.step", (0.361, 0.361, 0.476)), ("#10 spacer", "WCP-0204.step", (0.374, 0.374, 1)),
    ("1/2 hex bearing", "WCP-0783.step", (1.225, 1.225, 0.3125))])
def test_the_drawn_parts_are_as_big_as_the_makers(name, file, size, lib, tmp_path):
    """WCP's own models are only on the computer that downloaded them: no licence to share them was found."""
    real = Path(__file__).parents[2] / ".cache" / "shaper_parts" / file
    if not real.exists():
        pytest.skip("WCP's models are not on this computer")
    row = file.split(".")[0]
    both = [run([("file.insert_step", {"path": str(real)}), ("inspect.measure", {})])[-1],
            run([("component.insert_design", {"path": str(s.library(lib, name)), "configuration": row}),
                 ("inspect.measure", {})])[-1]]
    for m in both:
        (b,) = m["bodies"]
        got = sorted((hi - lo) / MM for lo, hi in zip(b["bbox"]["min"], b["bbox"]["max"], strict=True))
        assert got == pytest.approx(sorted(size), abs=0.0015)
