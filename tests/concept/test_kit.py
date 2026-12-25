"""The building kit without SolidCraft: what each joint picks, and what it refuses to pass over in silence."""
import csv
import math

import pytest
from cortex.concept import kit, real_check
from cortex.concept import shaper_trial as stock
from cortex.concept.kit import Kit

SQUARE = [("-2 in", "-2 in"), ("2 in", "-2 in"), ("2 in", "2 in"), ("-2 in", "2 in")]
DIMS = {"t": ("0.25 in", "a plate"), "gap": ("0 in", "between them"), "at": ("0.5 in", "a bolt")}


def two_plates(**now):
    k = Kit({**DIMS, **{n: (e, "") for n, e in now.items()}})
    k.sheet("A", SQUARE, ("0 in", "t"))
    k.sheet("B", SQUARE, ("t + gap", "2 * t + gap"))
    return k


def rows(k):
    return sorted(p.row for p in k.items)


@pytest.mark.parametrize(("text", "is_"), [
    ("0.25 in + t / 2", 0.375), ("2 * sin(30 deg)", 1), ("asin(0.5)", 30), ("sqrt(t * t)", 0.25),
    ("-(t + 1 in)", -1.25)])
def test_expressions_are_worked_out_like_solidcraft_does(text, is_):
    assert kit.number(text, {"t": 0.25}) == pytest.approx(is_)


def test_a_bolt_drills_both_plates_and_gets_its_length_and_nut():
    """Grip 0.5, Nylock 15/64, two threads 1/16: 0.797, so 7/8."""
    k = two_plates()
    k.bolt("Frame", ("at", "0 in"), (0, 1, 0), ["B", "A"], "test")
    assert rows(k) == sorted([stock.SCREWS[0.875], stock.NUT]) and k.problems == []
    assert [len(k.made[b]) for b in "AB"] == [1, 1]
    screw, nut = k.items
    assert [k.num(e) for e in screw.at] == [0.5, 0.5, 0] and [k.num(e) for e in nut.at] == [0.5, 0, 0]


def test_air_between_two_bolted_plates_is_a_problem():
    k = two_plates(gap="0.1 in")
    k.bolt("Frame", ("at", "0 in"), (0, 1, 0), ["B", "A"], "test")
    assert any("0.100 in of air between B and A" in p for p in k.problems)


def test_a_length_nobody_sells_is_a_problem_and_places_no_screw():
    k = two_plates(t="0.3 in")
    k.standoff("Frame", ("at", "0 in"), (0, 1, 0), "B", "0.33 in", "stop")
    assert any("no stock spacers make 0.3300 in" in p for p in k.problems)
    k = two_plates(t="3 in")
    k.bolt("Frame", ("at", "0 in"), (0, 1, 0), ["B", "A"], "test")
    assert k.items == [] and any("no stock screw" in p for p in k.problems)


def test_a_tube_that_misses_its_plate_is_a_problem():
    k = two_plates()
    for name, start in (("Touching", "2 * t"), ("Short", "2 * t + 0.1 in")):
        k.tube(name, 1, [("-1 in", "1 in"), (start, "5 in"), ("-0.5 in", "0.5 in")])
        k.tube_end("Frame", name, -1, "B", name)
    assert k.problems == ["Short: Short doesn't touch B"]
    assert rows(k).count("WCP-2067") == 2 and rows(k).count("WCP-0252") == 8


def test_two_plates_that_are_one_part_get_the_same_holes():
    k = two_plates()
    k.hole("A", ("at", "0 in"))
    k.slot("B", ("0 in", "1 in"), ("0 in", "1.4 in"), "0 deg")
    k.alike("A", "B")
    assert sorted(k.made["A"]) == sorted(k.made["B"]) and len(k.made["A"]) == 4 and len(k.notes) == 2


def seen(body, x, z, d=0.201):
    return {"body": body, "center": [x * 25.4, 0, z * 25.4], "axis": [0, 1, 0], "diameter": d * 25.4}


def test_a_hole_added_moved_or_closed_by_hand_is_named():
    k = two_plates()
    k.bolt("Frame", ("at", "0 in"), (0, 1, 0), ["B", "A"], "test")
    assert k.audit([seen("A", 0.5, 0), seen("B", 0.5, 0), seen("Rail", 1, 1)]) == []
    assert k.audit([seen("A", 0.5, 0), seen("B", 0.5, 0), seen("B", 1, 1)]) == [
        "B: the 0.201 in hole at (1.00, 1.00) belongs to no joint"]
    assert k.audit([seen("A", 0.5, 0), seen("B", 0.6, 0)]) == [
        "B: the 0.201 in hole at (0.60, 0.00) belongs to no joint", "B: the 0.201 in hole at (0.50, 0.00) is gone"]
    assert k.audit([seen("A", 0.5, 0)]) == ["B: the 0.201 in hole at (0.50, 0.00) is gone"]


def test_the_laser_picks_a_spot_that_is_not_in_a_hole():
    k = two_plates()
    k.hole("A", ("0 in", "0 in"), "2.5 in")
    x, z = k.clear_spot("A")
    assert max(abs(x), abs(z)) < 2 and (x * x + z * z) ** 0.5 > 1.25


def test_a_bolt_along_x_or_z_works_like_one_along_y():
    for axis, way in ((0, (1, 0, 0)), (2, (0, 0, 1))):
        k = Kit(DIMS)
        k.sheet("A", SQUARE, ("0 in", "t"), axis)
        k.sheet("B", SQUARE, ("t", "2 * t"), axis)
        k.bolt("Frame", ("at", "1 in"), way, ["B", "A"], "test")
        across = [k.num(e) for j, e in enumerate(k.items[0].at) if j != axis]
        assert rows(k) == sorted([stock.SCREWS[0.875], stock.NUT]) and across == [0.5, 1]


# ----------------------------------------------------------------------------- outlines, turning shafts, belts, gears
def test_an_outline_round_places_leaves_each_its_room():
    k = Kit(DIMS)
    spots = [(("0 in", "0 in"), 1.0), (("5 in", "0 in"), 0.5), (("2 in", "3 in"), 0.4)]
    rim = [(k.num(a), k.num(b)) for a, b in k.wrap(spots)]
    for c, room in spots:
        at = [k.num(e) for e in c]
        near = min(kit.to_line(at, *ab) for ab in zip(rim, rim[1:] + rim[:1], strict=True))
        assert near >= room - 1e-6
    assert max(x for x, _ in rim) == pytest.approx(5 + 0.5 / math.cos(math.pi / 8), abs=1e-6)


def test_an_outline_can_go_inwards_along_its_low_side():
    k = Kit(DIMS)
    low = [("-2 in", "0 in"), ("0 in", "1.5 in"), ("2 in", "0 in")]          # a notch, which a band would jump over
    rim = k.wrap([(("0 in", "4 in"), 1.0)], low)
    assert set(low) <= set(rim)
    assert ("0 in", "1.5 in") not in k.wrap([(("0 in", "4 in"), 1.0), *((p, 0.01) for p in low)])


def test_a_plate_on_its_own_short_shaft():
    """Plate 0 to 0.25, half an inch of air, holder 0.75 to 1. The shaft: over both collars, 1 + 2 x 0.25."""
    k = Kit(DIMS)
    k.sheet("Turns", SQUARE, ("0 in", "t"))
    k.sheet("Holds", SQUARE, ("t + 0.5 in", "2 * t + 0.5 in"))
    k.stub("Frame", ("0 in", "0 in"), (0, 1, 0), "Turns", ["Holds"], "pivot")
    assert k.problems == []
    families = [p.family for p in k.items]
    assert families.count("shaft collar") == 2 and families.count("1/2 hex bearing") == 1
    shaft, = (p for p in k.items if p.family == "1/2 hex shaft")
    assert shaft.length == pytest.approx(1.5, abs=0.01)


def test_things_on_a_shaft_end_where_their_widths_say():
    k = Kit(DIMS)
    end = k.line("Frame", ("0 in", "0 in"), (0, -1, 0), "3 in", ["flex wheel", 1.0, "flex wheel", ("to", "-1 in")], "r")
    assert k.num(end) == pytest.approx(-1) and k.problems == []
    assert [k.num(p.at[1]) for p in k.items if p.family == "flex wheel"] == pytest.approx([3, 1])


def test_a_hole_after_a_part_has_its_number_is_stopped():
    """It would stay behind when the part moves; that cost half an hour once."""
    k = two_plates()
    k.own("Frame", "Plates", ["A"], "T-01", "a plate")
    with pytest.raises(RuntimeError, match="before calling `own`"):
        k.hole("A", ("0 in", "0 in"))


def test_belts_and_gears_that_are_not_where_their_teeth_put_them():
    """Two 24T HTD pulleys and 70T: (70 - 24) / 2 x 5 mm = 4.528 in. Two 36T gears of 20 DP: 1.8 in."""
    def look(centre, gears):
        k = Kit(DIMS)
        k.belts.append(("Belt", f"{centre} in", 24, 24, 70))
        k.mesh("Gears", ("0 in", "0 in"), (f"{gears} in", "0 in"), (36, 36))
        return real_check.belts(k)

    assert look(4.5276, 1.803) == []
    assert len(look(4.56, 1.803)) == 1 and "too far apart for a 70T belt" in look(4.56, 1.803)[0]
    assert len(look(4.5276, 1.79)) == 1 and "gears want 1.800" in look(4.5276, 1.79)[0]


def test_too_little_left_between_holes_or_to_the_edge():
    k = two_plates()
    k.hole("A", ("0 in", "0 in"))
    k.hole("A", ("0.25 in", "0 in"))                                         # 0.25 - 0.201 = 0.049 in left
    k.hole("B", ("1.85 in", "0 in"))                                         # 0.15 - 0.1005 = 0.049 in left
    bad = real_check.thin(k)
    assert len(bad) == 2 and "0.049 in between the holes" in bad[0] and "and the edge" in bad[1]


def test_the_parts_list_says_how_long_to_cut_and_what_is_not_drawn(tmp_path):
    k = two_plates()
    k.shaft("Frame", ("0 in", "0 in"), (0, 1, 0), "0 in", "6.5 in", "roller")
    k.own("Frame", "Plates", ["A", "B"], "T-01", "a plate")
    k.extras.append(("WCP-1740", 1, "a screw"))
    k.bom = {"rows": [{"part_number": p, "count": n} for p, n in
                      ((k.items[0].row, 1), ("T-01", 2), ("", 1))]}
    kit.parts_list(k, tmp_path / "parts.csv")
    with (tmp_path / "parts.csv").open(encoding="utf-8", newline="") as f:
        got = [(r["part number"], r["how many"], r["cut to, in"]) for r in csv.DictReader(f)]
    assert got == [("T-01", "2", ""), ("WCP-1740", "1", ""), (k.items[0].row, "1", "1 x 6.500")]


def test_a_plate_on_a_frames_corner_block():
    """The frame's corner at (0, 3, 0), a 1/4 in plate on its side face. A screw 0.5 in and 1 in up from the corner."""
    for side, span in ((1, ("3 in", "3 in + t")), (-1, ("-(3 in + t)", "-3 in"))):
        k = Kit(DIMS)
        k.sheet("Tower", SQUARE, span)
        k.corner_block("Frame", ("0 in", "3 in", "0 in"), side, "Tower", [(0.5, 1.0)], "corner")
        screws = [p for p in k.items if "screw" in p.family]
        assert k.problems == [] and len(k.made["Tower"]) == 1 and len(screws) == 1
        assert [k.num(e) for e in screws[0].at] == pytest.approx([-0.5, side * 3.25, 1])
        assert rows(k).count(kit.BLOCK["pn"]) == 1 and stock.NUT not in rows(k)              # the block is tapped
    k.corner_block("Frame", ("0 in", "3 in", "0 in"), -1, "Tower", [(0.7, 1.0)], "corner")
    assert any("no hole 0.7 in from the corner" in p for p in k.problems)


def test_a_short_shaft_that_ends_flush_with_its_plate():
    """As above, but a screw instead of the outer collar: the shaft ends 0.01 in inside the plate's far face."""
    k = Kit(DIMS)
    k.sheet("Turns", SQUARE, ("0 in", "t"))
    k.sheet("Holds", SQUARE, ("t + 0.5 in", "2 * t + 0.5 in"))
    k.stub("Frame", ("0 in", "0 in"), (0, 1, 0), "Turns", ["Holds"], "pivot", flush=True)
    families = [p.family for p in k.items]
    assert k.problems == [] and families.count("shaft collar") == 1 and families.count("1/4-20 end screw") == 1
    shaft, = (p for p in k.items if p.family == "1/2 hex shaft")
    assert k.num(shaft.at[1]) + shaft.length == pytest.approx(0.99, abs=0.001)


def test_a_tube_roller_fills_its_length_and_has_a_plug_in_each_end():
    k = Kit(DIMS)
    end = k.line("Frame", ("0 in", "0 in"), (0, 1, 0), "-3 in", [("roller", "3 in")], "r")
    tube, = (p for p in k.items if p.family == "roller tube")
    assert k.num(end) == 3 and tube.length == 6
    assert [k.num(p.at[1]) for p in k.items if p.family == "roller plug"] == [-3, 3 - kit.PLUG_W]


def test_a_shaft_without_collars_needs_a_whole_plate_at_each_end():
    k = two_plates(gap="4 in")
    assert real_check.capped(k, 1, (0, 0, 0), 0.25) and not real_check.capped(k, 1, (0, 0, 0), 1)
    assert not real_check.capped(k, 1, (5, 0, 0), 0.25)                                      # beside the plate
    k.hole("A", ("0 in", "0 in"))
    assert not real_check.capped(k, 1, (0, 0, 0), 0.25)


def test_the_least_box_round_a_part_doesnt_change_when_it_is_turned():
    part = [(0, 0), (0.9, 0), (0.9, 0.95), (0.4, 1.2), (0, 0.95)]
    for turn in (0, 18.3, 132.8, 290):
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        assert kit.least_box([(x * c - y * s, x * s + y * c) for x, y in part]) == pytest.approx([0.9, 1.2], abs=1e-3)
    assert kit.least_box([(0, 0), (2, 0), (2, 1), (0, 1)]) == pytest.approx([1, 2])
