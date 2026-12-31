"""The materials table and the plate sum, against hand sums."""
import pytest

from cortex.calc import materials, strength


def test_a_plate_by_hand():
    # 200 lb-in, 2 in wide, twice: t = sqrt(6 * 200 * 2 / (2 * 35000)) = 0.1852 in; 0.1852 * 2 * 0.0975 = 0.0361 lb
    rows = {m.name: (t, lb) for m, t, lb in materials.plate(200, 2)}
    assert rows["6061-T6"] == (pytest.approx(0.1852, abs=1e-4), pytest.approx(0.0361, abs=1e-4))


def test_a_print_counts_between_its_layers():
    pla = materials.material("PLA")
    assert pla.weakest == pla.across < pla.strong


def test_every_material_says_where_from():
    for m in materials.MATERIALS.values():
        assert m.source and (m.source != "none yet" or m.guess), m.name


def test_the_strength_sums_use_the_same_table():
    assert strength.YIELD["7075-T6"] == 63e3
    assert strength.YIELD["6061-T6"] == 35e3


def test_an_unknown_one_is_refused():
    with pytest.raises(ValueError, match="maker's sheet"):
        materials.material("unobtainium")
