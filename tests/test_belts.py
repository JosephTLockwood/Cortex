"""Phase C part 0: belts by code (featurescript/belts.fs, cxBelt) and the page helper's
one-call steps.

The FeatureScript's numbers are checked against cortex/calc's: the WCP belt table against
wcp.json, and every printed ideal centre against belts.belt_for (the same ReCalc formula,
ported).
"""

import json
import re
from pathlib import Path

import pytest

from cortex.calc import belts

ROOT = Path(__file__).resolve().parent.parent
FS = (ROOT / "featurescript" / "belts.fs").read_text(encoding="utf-8")
DATA = ROOT / "tests" / "concept" / "data"


def fs_table(name: str) -> dict[int, str]:
    body = re.search(name + r" = \{(.*?)\};", FS, re.S).group(1)
    return {int(t): sku for t, sku in re.findall(r'(\d+) : "(WCP-\d+)"', body)}


def wcp_table(width: int) -> dict[int, str]:
    rows = json.loads((ROOT / "cortex" / "calc" / "data" / "wcp.json").read_text(encoding="utf-8"))[
        "belts"
    ]
    out: dict[int, str] = {}
    for r in sorted(rows, key=lambda r: (r["teeth"], r["sku"])):
        if r["profile"] == "HTD" and r["width"] == width:
            out.setdefault(r["teeth"], r["sku"])
    return out


@pytest.mark.parametrize(("name", "width"), [("WCP_HTD_9MM", 9), ("WCP_HTD_15MM", 15)])
def test_the_featurescript_belt_table_is_wcp_json(name, width):
    assert fs_table(name) == wcp_table(width)


def fields(line: str) -> dict[str, str]:
    return dict(re.findall(r"(\w+):(\S+)", line))


def centre_in(a: int, b: int, n: int) -> float:
    return belts.belt_for("HTD", a, b, n).center_mm / 25.4


def test_the_belt_bench_passes_and_its_ideal_centres_are_belt_for():
    lines = (DATA / "belt_bench_cx.txt").read_text(encoding="utf-8").splitlines()
    assert "CX bench belt cases_pass:5/5" in lines
    cases = [ln for ln in lines if ln.startswith("CX bench belt ") and "teeth:" in ln]
    assert len(cases) == 5
    for ln in cases:
        assert ln.endswith(" PASS"), ln
        f = fields(ln)
        a, b = (int(t.rstrip("T")) for t in f["pulleys"].split("/"))
        assert float(f["ideal_in"]) == pytest.approx(centre_in(a, b, int(f["teeth"])), abs=5e-5), ln


PAGE = (ROOT / "tools" / "onshape_page.js").read_text(encoding="utf-8")


def test_the_page_helper_has_the_one_call_steps():
    for name in ("tab", "create", "rename", "openNotices", "dirty", "push", "pushed", "run"):
        assert re.search(r"\n  (async )?" + name + r"\(", PAGE), name


def test_the_page_helper_has_no_control_characters():
    """A Python string's \\b became a backspace in a regex (2026-12-06): the counts read 0
    with no error."""
    bad = [i for i, c in enumerate(PAGE) if ord(c) < 32 and c not in "\n\r\t"]
    assert not bad, bad[:5]



def test_the_page_helper_never_adds_a_second_copy():
    """C1F: a re-run added a duplicate (C1); a dialog opened on a bench that hadn't loaded (A3).
    cx.run waits for the whole feature list, reads a feature that is there, refuses when unsure;
    the Onshape re-run is recorded in tests/concept/data/c1f_page_helper_cx.txt."""
    run = PAGE[PAGE.index("\n  async run("):PAGE.index("\n  featureErrors(")]
    before = run[:run.index("Custom features in this workspace")]   # before the menu opens
    for refusal in ("hasn't loaded after 25 s", "copies of ${feature}",
                    "and no ${feature} row: nothing added", "await this.featureRows()"):
        assert refusal in before, refusal
    assert "WARNING ${mine().length} copies" in run
    data = ROOT / "tests" / "concept" / "data" / "c1f_page_helper_cx.txt"
    lines = [ln for ln in data.read_text(encoding="utf-8").splitlines() if ln.startswith("run ")]
    assert len(lines) >= 3 and "created " in lines[0] and "reused " in lines[1], lines
    assert all("copies" not in ln for ln in lines[:2])
    assert lines[0].split(" | ")[1] == lines[1].split(" | ")[1]      # same parts: no second copy
    assert any("nothing added" in ln for ln in lines[2:]), lines


def test_the_page_helper_waits_for_the_features_in_a_heavy_studio():
    """C3: a heavy studio draws "Parts (n)" (even "Parts (0)") before "Features (n)" and
    its rows, so the Parts row alone let cx.run insert a third copy into the library's
    benches. featureRows is loaded only once the header reads Features (n), n > 0, and n
    feature rows are drawn; cx.run also wants the same rows on two reads. The Onshape runs
    on a 600-part studio are in tests/concept/data/c3_page_helper_cx.txt."""
    rows = PAGE[PAGE.index("\n  async featureRows("):PAGE.index("\n  async run(")]
    for want in (".features-title", "features > 0", "featureRows >= features"):
        assert want in rows, want
    run = PAGE[PAGE.index("\n  async run("):PAGE.index("\n  featureErrors(")]
    before = run[:run.index("Custom features in this workspace")]
    assert "t.loaded && same >= 1" in before
    data = ROOT / "tests" / "concept" / "data" / "c3_page_helper_cx.txt"
    text = data.read_text(encoding="utf-8")
    runs = [ln for ln in text.splitlines() if ln.startswith("run ")]
    assert len(runs) >= 3 and "created " in runs[0], runs
    assert all("reused " in ln for ln in runs[1:]), runs
    # several hundred parts, and never more: no second copy
    assert {ln.split(" | ")[1] for ln in runs} == {"Parts (600)"}
    assert all("copies" not in ln and "nothing added" not in ln for ln in runs)
    after = next(ln for ln in text.splitlines() if ln.startswith("after "))
    assert after.count("Cortex heavy studio") == 1
    # the race was there, and waited out
    assert "Features (0)/Parts (600)" in text
