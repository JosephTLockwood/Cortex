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


def test_the_intakes_belt_is_on_its_centres_with_the_wcp_part():
    lines = (DATA / "trench_detail_belt_cx.txt").read_text(encoding="utf-8").splitlines()
    (belt,) = [ln for ln in lines if ln.startswith("CX belt intake_roller ")]
    f = fields(belt)
    assert " OK " in belt + " " and "WARNING" not in belt
    assert f["teeth"] == "50" and f["pulleys"] == "30T/16T"
    assert float(f["centre_in"]) == pytest.approx(centre_in(30, 16, 50), abs=0.005)
    assert f["pn"] == wcp_table(9)[50] == "WCP-0615"
    assert float(f["standoff_clear_in"]) > 0.03


def test_the_belt_changed_only_the_belt_lines():
    """Phase B's detailed concept against the same concept with cxBelt: the belt line is new,
    the 'belt (FRCShaper)' gap is gone, one more part; the CG moves a few thousandths;
    everything else is identical."""
    old = set((DATA / "trench_detail_intake_cx.txt").read_text(encoding="utf-8").splitlines())
    new = set((DATA / "trench_detail_belt_cx.txt").read_text(encoding="utf-8").splitlines())
    added, removed = sorted(new - old), sorted(old - new)
    allowed = (
        "CX belt ",
        "CX check intake_detail hardware ",
        "CX intake_detail gap small",
        "CX mass total_lb",
    )
    assert all(ln.startswith(allowed) for ln in added + removed), (added, removed)
    assert any(ln.startswith("CX belt ") for ln in added)
    hw_old, hw_new = (
        fields(next(ln for ln in s if "intake_detail hardware" in ln)) for s in (removed, added)
    )
    assert int(hw_new["parts"]) == int(hw_old["parts"]) + 1
    assert "belt" not in next(ln for ln in added if "gap small" in ln)
    m_old, m_new = (
        fields(next(ln for ln in s if ln.startswith("CX mass total_lb"))) for s in (removed, added)
    )
    assert m_new["total_lb"] == m_old["total_lb"]
    cg = [
        abs(float(a) - float(b))
        for a, b in zip(m_old["cg_in"].split(","), m_new["cg_in"].split(","), strict=True)
    ]
    assert max(cg) < 0.01


def test_the_library_concept_is_phase_bs():
    """The trench concept imported from "Cortex Library" C0.1 rebuilt with Phase B's lines
    (identical); this checks the concept file still points at the library."""
    assert '"8fa6f01de0a747cbdbdb4ad9/' in src


PAGE = (ROOT / "tools" / "onshape_page.js").read_text(encoding="utf-8")


def test_the_page_helper_has_the_one_call_steps():
    for name in ("tab", "create", "rename", "openNotices", "dirty", "push", "pushed", "run"):
        assert re.search(r"\n  (async )?" + name + r"\(", PAGE), name


def test_the_page_helper_has_no_control_characters():
    """A Python string's \\b became a backspace in a regex (2026-12-06): the counts read 0
    with no error."""
    bad = [i for i, c in enumerate(PAGE) if ord(c) < 32 and c not in "\n\r\t"]
    assert not bad, bad[:5]
