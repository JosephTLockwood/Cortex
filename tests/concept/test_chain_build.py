"""The geometry search's best on the reef (B7: S-P-P, an elevator with an arm and a wrist, margin 5.1 in), built in
Onshape as the search printed its concept keys (2026-12-17): the first chain shape the old families never had. The
search checks no link against another; the FeatureScript's sweeps do, so this recording is that check."""
import re
from pathlib import Path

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
