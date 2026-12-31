"""Our own gearbox: what goes where on its shafts, and what a bought one would be."""
import pytest

from cortex.calc import gears
from cortex.calc.gears import Stage
from cortex.calc.parts import table

SPOTS = {"motor": (0, 0), "middle": (1.803, 0), "last": (1.803, 2.003)}
STAGES = [Stage(("motor", 12), ("middle", 60)), Stage(("middle", 20), ("last", 60))]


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


@pytest.mark.parametrize(("want", "stages"), [(5, (5,)), (15, (3, 5)), (18.75, (4, 5)), (100, (4, 5, 5))])
def test_the_planetary_nearest_in_ratio(want, stages):
    assert gears.planetary(want)[0] == stages
