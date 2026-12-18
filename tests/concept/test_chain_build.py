"""The geometry search's best on the reef (B7: S-P-P, an elevator with an arm and a wrist, margin 5.1 in), built in
Onshape as the search printed its concept keys (2026-12-17): the first chain shape the old families never had. The
search checks no link against another; the FeatureScript's sweeps do, so this recording is that check."""
import re
from pathlib import Path

import pytest
from cortex.concept import cx

TEXT = (Path(__file__).parent / "data" / "b7_spp_check_cx.txt").read_text(encoding="utf-8")


def test_the_searchs_spp_best_builds_with_no_warning():
    assert "spp_check" in TEXT.splitlines()[0]
    assert "WARNING" not in TEXT and " FAIL" not in TEXT
    r = cx.parse(TEXT).rig
    assert [j.name for j in r.driven()] == ["elevator.lift", "arm.pivot", "wrist.pivot"]
    assert r.joints["wrist.pivot"].parent == "arm.pivot"


def test_its_moves_clear_link_to_link_and_its_places_hit_the_targets():
    sweeps = re.findall(r"^CX sweep .*link_clear_in:(\S+) ", TEXT, re.M)
    assert len(sweeps) == 4 and min(float(v) for v in sweeps) > 1.5     # the wrist folded at L3 clears its arm
    offs = re.findall(r"^CX check place pose:(\S+) .*off_in:(\S+) ", TEXT, re.M)
    assert {p for p, _ in offs} == {"reef_l4", "reef_l3", "reef_l2"} and all(float(o) < 0.02 for _, o in offs)


TILT = (Path(__file__).parent / "data" / "b8_sp_tilt_cx.txt").read_text(encoding="utf-8")


def test_the_searchs_tilted_sp_best_builds_clean_leaning_forward():
    """B8's best on the reef (S-P, its elevator 5 deg forward), built from the keys as printed (2026-12-18). Its first
    build placed 0.66 in off (the arm's offset on the carriage printed unturned) and its mast's corner dipped 0.09 in
    into the deck; keys now turn the offset and raise a leaning mast's base."""
    assert "sp_tilt_check" in TILT.splitlines()[0]
    assert "WARNING" not in TILT and " FAIL" not in TILT
    assert re.search(r"^CX arch elevator .*base_in:3,0,4\.091 tilt_deg:5\b", TILT, re.M)
    offs = re.findall(r"^CX check place pose:(\S+) .*off_in:(\S+) ", TILT, re.M)
    assert len(offs) == 3 and all(float(o) < 0.02 for _, o in offs)


def test_keys_turn_the_carriage_offset_and_raise_a_leaning_mast():
    from cortex.concept import search
    ch = search.Chain("S-P", search.Frame(), search.Rules(), tilts=(0.0, 5.0))
    assert float(ch.base_z({"elevator.tilt": 0.0}, ch.parts[0])) == search.BASE_Z
    assert float(ch.base_z({"elevator.tilt": 5.0}, ch.parts[0])) == pytest.approx(4.091, abs=1e-3)
    assert float(ch.base_z({"elevator.tilt": -5.0}, ch.parts[0])) == pytest.approx(4.091, abs=1e-3)
