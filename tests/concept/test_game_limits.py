"""B6: a rig concept carries its game's limits. FeatureScript cannot read the rules, so the geometry search's keys
print them (`d.startMax`, `d.extMax`, `d.heightMax`) and the concept sets them over cxRigDefaults(), whose 42 / 18 in
are REEFSCAPE's. `b6_limits_cx.txt` is the search's best on Charged Up's cube nodes (P, an arm; 54 in start, 48 in
out, 78 in tall), built in Onshape from the keys as printed (2026-12-17)."""
import re
from pathlib import Path

import pytest
from cortex.concept import search
from cortex.concept.__main__ import mismatch

TEXT = (Path(__file__).parent / "data" / "b6_limits_cx.txt").read_text(encoding="utf-8")
GAME = "chargedup_2023"


def test_the_build_prints_the_games_limits_not_the_librarys():
    assert "b6_limits" in TEXT.splitlines()[0]
    r = search.rules(GAME)
    line = re.search(r"^CX limits .*$", TEXT, re.M).group(0)
    got = dict(re.findall(r"(\w+):(\S+)", line))
    assert float(got["start_height_max_in"]) == pytest.approx(r.start) == pytest.approx(54)
    assert float(got["extension_max_in"]) == pytest.approx(r.ext) == pytest.approx(48)
    assert float(got["height_max_in"]) == pytest.approx(r.height) == pytest.approx(78)


def test_it_builds_clean_and_verdict_takes_it_as_the_games():
    assert "WARNING" not in TEXT and " FAIL" not in TEXT
    assert mismatch(TEXT, GAME) is None
    assert "start_height_max_in is 54" in mismatch(TEXT, "reefscape_2025")     # the library's game would refuse it
