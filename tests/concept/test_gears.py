"""Our own gearbox without SolidCraft: what goes where, what is refused, and the picture of its shafts."""
import re
from dataclasses import replace

import pytest
from cortex.calc.parts import table
from cortex.concept import bumper_intake, gears, kit, launch, real_check, stack_view, start, two_stage
from cortex.concept.gears import Stage

SPOTS = {"motor": (0, 0), "middle": (1.803, 0), "last": (1.803, 2.003)}
STAGES = [Stage(("motor", 12), ("middle", 60)), Stage(("middle", 20), ("last", 60))]


def made(**now):
    """The example, some of its sizes changed."""
    values = kit.Kit({**two_stage.DIMS, **{n: (e, "") for n, e in now.items()}}).v
    return two_stage.build(values)


def spots(k, where):
    return {p.family: round(-real_check.place(k, p)[1], 4) for p in k.items if p.where == f"gearbox, {where}"
            and gears.teeth_of(p.family)}


def test_every_gears_number_and_bore_are_the_ones_wcp_sells():
    sold = {r["sku"]: r for r in table("gears")}
    for ours, bore in ((gears.HEX, '1/2" Hex'), (gears.MOTOR, "SplineXS")):
        for teeth, (number, _) in ours.items():
            assert (sold[number]["teeth"], sold[number]["bore"], sold[number]["dp"]) == (teeth, bore, 20)


def test_from_28_teeth_up_a_gear_weighs_what_the_measured_shape_would():
    """0.375 in of teeth on a 0.498 in hub, 7075 at 0.1015 lb a cubic inch: within 8 %."""
    for teeth, (_, grams) in gears.HEX.items():
        if teeth >= gears.FACE_FROM:
            disc = 0.7854 * (teeth / 20) ** 2 - 0.2165
            lb = 0.1015 * (disc * 0.375 + (0.4418 - 0.2165) * 0.123)
            assert grams / 453.6 == pytest.approx(lb, rel=0.08), teeth


def test_a_shaft_is_full_from_bearing_to_bearing():
    at = gears.places(STAGES, None)
    assert at == [0.1875, 0.8125]                                            # flange, 1/8; then 1/2 of gear and 1/8
    rows, bad = gears.plan(SPOTS, STAGES, at, 1.625)
    assert bad == [] and set(rows) == {"middle", "last"}
    for row in rows.values():
        assert sum(long for _, long in row) == pytest.approx(1.625 - 2 * 0.0625)
        assert [w for w, _ in row].count("collar") == 1


def test_the_least_room_between_the_plates():
    at = gears.places(STAGES, None)
    assert gears.wide(SPOTS, STAGES, at) == 1.625                            # 1.3125, collar 1/4, flange 1/16
    assert gears.plan(SPOTS, STAGES, at, 1.5625)[1] == [
        f"no room for a collar on the {n} shaft" for n in ("middle", "last")]


def test_a_collar_keeps_away_from_another_shafts_gear():
    """The first 60T turns 0.078 in from the last shaft's spacers: a collar, 1/8 in bigger, would be in its teeth."""
    rows, _ = gears.plan(SPOTS, STAGES, [0.1875, 0.8125], 1.625)
    assert rows["last"] == [("spacers", pytest.approx(0.75)), ("60T gear", 0.5), ("collar", 0.25)]


def test_the_example_has_nothing_to_fix_and_says_how_big_a_planetary_is():
    k = two_stage.build()
    assert real_check.by_hand(k) == []
    assert gears.ratio(two_stage.STAGES) == 15 and "PlanetaryX of 15:1 (3 x 5)" in k.boxes[0]
    assert sorted(p.family for p in k.items if gears.teeth_of(p.family)) == [
        "12T motor gear", "20T gear", "60T gear", "60T gear"]


def test_a_gear_moved_a_quarter_inch_takes_its_partner_and_the_spacers_along():
    before, after = made(), made(lane_2="1.0625 in", gap="1.875 in")
    assert real_check.by_hand(after) == []
    for where in ("middle", "last"):
        a, b = spots(before, where), spots(after, where)
        moved = "20T gear" if where == "middle" else "60T gear"
        assert b[moved] - a[moved] == pytest.approx(0.25)
    assert spots(before, "middle")["60T gear"] == spots(after, "middle")["60T gear"]


def test_plates_too_close_say_what_would_work():
    k = made(gap="1.5 in")
    assert any("no room for a collar" in p and "1.6250 in apart works" in p for p in k.problems)


def alone(k, by):
    """The last shaft's gear moved by itself, as a hand edit would."""
    i = next(i for i, p in enumerate(k.items) if p.family == "60T gear" and p.where == "gearbox, last")
    p = k.items[i]
    k.items[i] = replace(p, at=(p.at[0], f"{p.at[1]} - {by} in", p.at[2]))
    return k


def test_a_gear_out_of_line_is_caught():
    assert real_check.lined_up(two_stage.build()) == []
    (text, parts), = real_check.lined_up(alone(two_stage.build(), 0.25))
    assert "20T and 60T gears are out of line" in text and {p.family for p in parts} == {"20T gear", "60T gear"}
    assert real_check.lined_up(alone(two_stage.build(), 0.02)) == []


def test_teeth_that_reach_something_on_the_next_shaft_are_caught():
    """16T and 60T are 1.903 in apart: the other 60T's teeth, 1.55 in out, and a spacer, 0.375 in, need 1.925 in."""
    k = made()
    assert real_check.knocks(k) == []
    k = made(centre_2="1.903 in")
    assert any("go 0.022 in into the 1/2 hex spacer (gearbox, last)" in text for text, _ in real_check.knocks(k))


def test_a_motor_gear_past_the_end_of_the_motors_shaft():
    k = made(lane_1="0.875 in", lane_2="0.1875 in")
    assert any("the motor's shaft ends 0.152 in before its gear does" in p for p in k.problems)


def test_our_own_gearbox_needs_a_reason():
    k = kit.Kit({"t": ("0.25 in", "")})
    square = [("-3 in", "-3 in"), ("6 in", "-3 in"), ("6 in", "6 in"), ("-3 in", "6 in")]
    k.sheet("A", square, ("0 in", "t"))
    k.sheet("B", square, ("-1.0625 in - t", "-1.0625 in"))
    k.gearbox("Frame", (0, -1, 0), "A", "B", {"motor": ("0 in", "0 in"), "out": ("1.803 in", "0 in")}, [
        Stage(("motor", 12), ("out", 60))], why=" ")
    assert k.problems == ["gearbox: say why a bought planetary won't do (`why`)"]


@pytest.mark.parametrize(("want", "stages"), [(5, (5,)), (15, (3, 5)), (18.75, (4, 5)), (100, (4, 5, 5))])
def test_the_planetary_nearest_in_ratio(want, stages):
    assert gears.planetary(want)[0] == stages


def test_the_picture_shows_every_shaft_and_only_the_wrong_gears_red():
    page = stack_view.page(two_stage.build(), "x")
    names = re.findall(r'class="name">([^<]+)<', page)
    assert names == ["gearbox, motor", "gearbox, middle", "gearbox, last"] and "Nothing loose" in page
    assert 'stroke-width="3"' not in page and ">0.75<" not in page and ">0.5<" in page
    page = stack_view.page(alone(two_stage.build(), 0.25), "x")
    assert "out of line" in page and "0.250 in free" in page and "0.250 in too tight" in page
    red = re.findall(r'stroke-width="3"><title>([^,]+),', page)
    assert sorted(red) == ["20T gear", "60T gear", "shaft collar"]           # and what the moved gear runs into


def test_the_intakes_shafts_are_all_in_its_picture():
    k = bumper_intake.build(sizes=bumper_intake.rough("crescendo_2024"))
    groups = stack_view.together(k, stack_view.rows(k))
    assert sum(map(len, groups)) == sum(p.family in real_check.SHAFTS for p in k.items)
    assert ["gearbox", "cross shaft"] in [[r.name for r in g] for g in groups]     # the pair of 36T gears joins them
    assert "Nothing loose" in stack_view.page(k, "x")


@pytest.mark.skipif(launch.solidcraft() is None, reason="SolidCraft is not installed")
def test_in_solidcraft_a_stage_moves_and_the_check_sees_it(tmp_path):
    k, design = start.make(two_stage, "two_stage", tmp_path, tmp_path / "lib"), tmp_path / "two_stage.sc"
    assert k.problems == [] and (tmp_path / "shafts.html").exists()
    r = real_check.check(two_stage, design, full=True)
    assert r.bad == [] and any("PlanetaryX of 15:1" in n for n in r.notes)
    moved = {"lane_2": "1.0625 in", "gap": "1.875 in"}
    typed = tmp_path / "typed.sc"                                            # only the sizes, as in SolidCraft's window
    kit.run([("parameters.change", {"changes": moved})], design, typed)
    assert any("need a refit" in b for b in real_check.check(two_stage, typed).bad)
    again = kit.fit(two_stage.build, design, tmp_path / "again.sc", tmp_path / "lib", moved)
    assert again.problems == [] and real_check.check(two_stage, tmp_path / "again.sc", full=True).bad == []
    assert spots(again, "last")["60T gear"] - spots(k, "last")["60T gear"] == pytest.approx(0.25)
    assert spots(again, "middle")["20T gear"] - spots(k, "middle")["20T gear"] == pytest.approx(0.25)
