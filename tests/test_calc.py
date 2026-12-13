"""cortex.calc stage 1 (geometry) against ReCalc's own outputs.

Expected values come from two places, cited on each test:
- ReCalc's unit tests at commit 08bfa53 (`app/lib/math/*.test.ts`, line numbers given), run on
  the same inputs through the line-for-line ports (mm inside);
- the live site https://reca.lc, read on 2026-12-01 (page, settings and the numbers shown).
"""

import math
import re
from pathlib import Path

import pytest

from cortex.calc import belts, chains, gears, parts, ratio
from cortex.calc.belts import Pulley
from cortex.calc.source import RECALC_COMMIT, CalcError, recalc_root

ROOT = Path(__file__).resolve().parents[1]

IN = 25.4


def approx3(x):
    """Vitest toBeCloseTo(x, 3): |a - x| < 0.0005."""
    return pytest.approx(x, abs=5e-4)


# --- belts: app/lib/math/belts.test.ts ---------------------------------------------------------

P20, P30 = Pulley(20, 5.0), Pulley(30, 5.0)


def test_belt_distance_between_pulleys():  # belts.test.ts L18-56
    assert belts.distance_between_pulleys(P20, P30, 100) == approx3(60.211)
    assert belts.distance_between_pulleys(P20, P30, 0) == approx3(-39.789)
    assert belts.distance_between_pulleys(Pulley(0, 5.0), P30, 100) == approx3(76.127)
    assert belts.distance_between_pulleys(P20, Pulley(0, 5.0), 100) == approx3(84.085)


def test_belt_calculate_distance():  # belts.test.ts L70-128
    assert belts.calculate_distance(P20, P30, 100, 5.0) == approx3(187.331)
    assert belts.calculate_distance(P20, P30, 0, 5.0) == approx3(-0.511)
    assert belts.calculate_distance(Pulley(0, 5.0), P30, 100, 5.0) == approx3(211.15)
    assert belts.calculate_distance(P20, Pulley(0, 5.0), 100, 5.0) == approx3(224.436)
    assert belts.calculate_distance(P20, P30, 10, 5.0) == approx3(-0.864)


def test_belt_pitch_length_equal_pulleys():  # belts.test.ts L181-189
    assert belts.approximate_belt_pitch_length(P20, P20, 100) == pytest.approx(300, abs=1e-9)


def test_belt_closest_centers():  # belts.test.ts L193-210, L263-294
    r = belts.closest_centers(P20, P30, 100, 0, 5)
    assert r["larger"]["distance"] == approx3(112.218)
    assert r["smaller"]["distance"] == approx3(99.682)
    r = belts.closest_centers(P20, P20, 32, 0, 5)
    assert (r["larger"]["belt_teeth"], r["larger"]["distance"]) == (35, 37.5)
    assert (r["smaller"]["belt_teeth"], r["smaller"]["distance"]) == (0, 0)


def test_belt_larger_never_short():  # belts.test.ts L212-227
    p = 0.25 * IN
    r = belts.closest_centers(Pulley(72, p), Pulley(73, p), 306.5, 0, 1)
    assert r["larger"]["distance"] >= 306.5


def test_belt_custom():  # belts.test.ts L521-578
    a, b = Pulley(16, 5.0), Pulley(24, 5.0)
    assert belts.custom_belt_center(a, b, 125, 0)["distance"] == approx3(262.423)
    assert belts.custom_belt_center(a, b, 125, 3)["distance"] == approx3(262.423 + 3)


def test_belt_teeth_in_mesh():  # belts.test.ts L710-793
    a, b = Pulley(30, 5.0), Pulley(20, 5.0)
    assert belts.teeth_in_mesh(a, b, 100, a) == 15
    assert belts.teeth_in_mesh(a, b, 100, b) == 9
    assert belts.teeth_in_mesh(a, b, 0, a) == 0
    assert belts.teeth_in_mesh(a, b, 100, Pulley(20, 0.0)) == 0
    assert belts.teeth_in_mesh(a, b, 1, a) == 0  # asin > 1 (NaN)
    assert belts.teeth_in_mesh(P20, P20, 100, P20) == 10
    big, small = Pulley(60, 5.0), Pulley(10, 5.0)
    assert belts.teeth_in_mesh(big, small, 50, big) == 47
    assert belts.teeth_in_mesh(big, small, 50, small) == 2


def test_belt_tim_factor():  # belts.test.ts L797-830
    assert [belts.tim_factor(n) for n in (6, 100, 5, 5.5, 4, 3, 2)] == [
        1.0,
        1.0,
        0.8,
        0.8,
        0.6,
        0.4,
        0.2,
    ]


def test_belt_api_matches_site():
    # reca.lc/belts defaults (2026-12-01): HTD 5 mm, 16T : 24T, 5 in, increment 5.
    # Smaller 70T 4.915 in, error -0.085, mesh 7/12, clearance 3.662 (suggested);
    # larger 75T 5.408 in, error 0.408, mesh 7/12, clearance 4.154.
    r = belts.belt_centers("HTD", 16, 24, "5 in")
    s, g = r.smaller, r.larger
    assert (s.belt_teeth, round(s.center_in, 3), round(s.difference_mm / IN, 3)) == (
        70,
        4.915,
        -0.085,
    )
    assert (s.p1_teeth_in_mesh, s.p2_teeth_in_mesh, round(s.gap_mm / IN, 3)) == (7, 12, 3.662)
    assert (g.belt_teeth, round(g.center_in, 3), round(g.difference_mm / IN, 3)) == (
        75,
        5.408,
        0.408,
    )
    assert round(g.gap_mm / IN, 3) == 4.154
    assert r.suggested is s
    # site's matching WCP pulleys for 16T HTD include WCP-1802 and WCP-1804 (SplineXS)
    assert {"WCP-1802", "WCP-1804"} <= {p["sku"] for p in r.wcp_pulleys}
    assert all(b["teeth"] == 70 and b["pitch"] == 5 for b in s.wcp_belts)
    assert "70T HTD" in r.report()


def test_belt_for_agrees_with_core():
    o = belts.belt_for("HTD", 16, 24, 125, extra_center="3 mm")
    assert o.center_mm == approx3(262.423 + 3)
    assert belts.belt_for("RT25", 18, 36, 80).center_mm > 0
    assert belts.belt_for("GT2", 18, 36, 80).length_mm == 240


@pytest.mark.parametrize(
    "call, message",
    [
        (lambda: belts.belt_centers("HTD", 16, 24, 5), "has no unit"),
        (lambda: belts.belt_centers("T5", 16, 24, "5 in"), "unknown belt profile 'T5'"),
        (lambda: belts.belt_centers("HTD", 0, 24, "5 in"), "p1_teeth must be at least 1"),
        (lambda: belts.belt_centers("HTD", 16.5, 24, "5 in"), "p1_teeth must be a whole number"),
        (lambda: belts.belt_centers("HTD", 16, 24, "0.5 in"), "the pulleys would overlap"),
        (
            lambda: belts.belt_centers("HTD", 16, 24, "5 in", extra_center="-1 mm"),
            "extra_center must be zero or more",
        ),
        (
            lambda: belts.belt_centers("HTD", 16, 24, "5 in", tooth_increment=0),
            "tooth_increment must be at least 1",
        ),
        (lambda: belts.belt_for("HTD", 16, 24, 10), "too short to wrap"),
        (lambda: belts.belt_for("HTD", 16, 24, 30), "they would overlap"),
    ],
)
def test_belt_bad_input(call, message):
    with pytest.raises(CalcError, match=re.escape(message)):
        call()


# --- chains: app/lib/math/chains.test.ts -------------------------------------------------------

P25, P35, P40 = 0.25 * IN, 0.375 * IN, 0.5 * IN


def test_chain_center_distance():  # chains.test.ts L11-112
    assert chains.center_distance(P25, 20, 30, 50) / IN == approx3(3.099)
    assert chains.center_distance(P25, 0, 30, 50) / IN == approx3(4.206)
    assert chains.center_distance(P25, 20, 0, 50) / IN == approx3(4.936)
    assert chains.center_distance(P25, 20, 30, 0) / IN == approx3(-0.026)
    assert chains.center_distance(P35, 20, 30, 50) / IN == approx3(4.649)
    assert chains.center_distance(P40, 20, 30, 50) / IN == approx3(6.199)
    assert chains.center_distance(P25, 20, 30, 200) / IN == approx3(21.871)


def test_chain_centers():  # chains.test.ts L116-130, L212-226
    r = chains.centers(P25, 20, 30, 10 * IN, 0, False)
    assert (r["larger"]["links"], r["smaller"]["links"]) == (106, 104)
    assert r["larger"]["distance"] / IN == approx3(10.117)
    assert r["smaller"]["distance"] / IN == approx3(9.867)
    r = chains.centers(P25, 20, 30, 10 * IN, 0, True)
    assert (r["larger"]["links"], r["smaller"]["links"]) == (106, 105)
    assert r["smaller"]["distance"] / IN == approx3(9.992)
    assert chains.centers(0, 20, 30, 10 * IN, 0, False)["larger"]["links"] == 0  # L148-162


def test_chain_api_matches_site():
    # reca.lc/chains defaults (2026-12-01): #25, 16T : 36T, 5 in, whole links.
    # Smaller 66 links 4.936 in, error -0.064 (suggested); larger 68 links 5.189 in, error 0.189.
    # The site's WCP rows: 217-2643, WCP-0087, WCP-0558, WCP-0578, 217-5833 (16T);
    # WCP-2106, WCP-1992 (36T). 217-2643 is discontinued, so we leave it out.
    r = chains.chain_centers("#25", 16, 36, "5 in")
    assert (
        r.smaller.links,
        round(r.smaller.center_in, 3),
        round(r.smaller.difference_mm / IN, 3),
    ) == (66, 4.936, -0.064)
    assert (
        r.larger.links,
        round(r.larger.center_in, 3),
        round(r.larger.difference_mm / IN, 3),
    ) == (68, 5.189, 0.189)
    assert r.suggested is r.smaller
    assert {s["sku"] for s in r.wcp_sprockets} == {
        "WCP-0087",
        "WCP-0558",
        "WCP-0578",
        "217-5833",
        "WCP-2106",
        "WCP-1992",
    }
    assert chains.chain_for("#35", 16, 36, 66).center_mm > 0


@pytest.mark.parametrize(
    "call, message",
    [
        (lambda: chains.chain_centers("#40", 16, 36, "5 in"), "unknown chain '#40'"),
        (lambda: chains.chain_centers("#25", 16, 36, 5.0), "has no unit"),
        (lambda: chains.chain_centers("#25", 16, 0, "5 in"), "p2_teeth must be at least 1"),
        (lambda: chains.chain_centers("#25", 16, 36, "1 in"), "the sprockets would overlap"),
        (
            lambda: chains.chain_centers("#25", 16, 36, "5 in", allow_half_links=1),
            "allow_half_links must be True or False",
        ),
        (lambda: chains.chain_for("#25", 16, 36, 20), "too short"),
    ],
)
def test_chain_bad_input(call, message):
    with pytest.raises(CalcError, match=re.escape(message)):
        call()


# --- gears: app/lib/math/gears.test.ts ---------------------------------------------------------


def test_gear_spacing():  # gears.test.ts L6-53
    assert gears.spacing_in(20, 40, 20) == pytest.approx(1.5, abs=1e-10)
    assert gears.spacing_in(18, 18, 32) == pytest.approx(0.5625, abs=1e-10)
    assert gears.spacing_in(12, 60, 12) == pytest.approx(3.0, abs=1e-10)
    assert gears.spacing_in(24, 48, 16) == pytest.approx(2.25, abs=1e-10)
    assert (
        gears.spacing_in(0, 40, 20)
        == gears.spacing_in(20, 0, 20)
        == gears.spacing_in(20, 40, 0)
        == 0
    )
    assert gears.spacing_in(40, 20, 20) == gears.spacing_in(20, 40, 20)


def test_gear_mesh_api():
    m = gears.gear_mesh(20, 40, 20)
    assert m.center_in == pytest.approx(1.5) and m.center_mm == pytest.approx(38.1)
    assert m.ratio == 2 and m.pitch_diameter_mm(20) == pytest.approx(25.4)
    assert {g["teeth"] for g in m.wcp_gears} == {20, 40} and all(g["dp"] == 20 for g in m.wcp_gears)


@pytest.mark.parametrize(
    "call, message",
    [
        (lambda: gears.gear_mesh(0, 40, 20), "teeth1 must be at least 1"),
        (lambda: gears.gear_mesh(20, "40", 20), "teeth2 must be a whole number"),
        (
            lambda: gears.gear_mesh(20, 40, 0),
            "dp (diametral pitch, teeth per inch) must be a number more than zero",
        ),
        (lambda: gears.gear_mesh(20, 40, "20 DP"), "must be a number more than zero"),
    ],
)
def test_gear_bad_input(call, message):
    with pytest.raises(CalcError, match=re.escape(message)):
        call()


# --- ratio: app/lib/math/ratio.test.ts ---------------------------------------------------------


def test_ratio_net_inverse_label():  # ratio.test.ts L10-125
    assert ratio.net_ratio([(18, 72)]) == pytest.approx(0.25)
    assert ratio.net_ratio([(18, 72), (24, 48)]) == pytest.approx(0.125)
    assert ratio.net_ratio([(72, 18)]) == pytest.approx(4.0)
    assert ratio.net_ratio([(1, 1)] * 3) == 1
    assert ratio.net_ratio([]) == 1
    assert ratio.net_ratio([(18, 0)]) == 0 and ratio.net_ratio([(0, 72)]) == 0
    assert ratio.net_ratio([(10, 50), (20, 40), (30, 60)]) == pytest.approx(0.05)
    assert ratio.inverse_ratio(0.125) == pytest.approx(8) and ratio.inverse_ratio(0) == 0
    assert ratio.inverse_ratio(0.001) == pytest.approx(1000)
    assert ratio.stage_label(18, 72) == "4.00:1" and ratio.stage_label(72, 18) == "1:4.00"
    assert ratio.stage_label(18, 0) == ratio.stage_label(18, -72) == "—"


def test_ratio_api():
    r = ratio.gear_ratio([(18, 72), (24, 48)])
    assert r.reduction == pytest.approx(8) and r.label == "8.00:1"
    assert ratio.gear_ratio([(72, 18)]).label == "1:4.00"


@pytest.mark.parametrize(
    "stages, message",
    [
        ([], "stages is empty"),
        (5, "stages must be (driving, driven) tooth pairs"),
        ([(18, 72, 3)], "stage 1 (18, 72, 3) must be a (driving, driven) pair"),
        ([(18, 72), (0, 48)], "stage 2 driving must be at least 1"),
        ([(18, 72.5)], "stage 1 driven must be a whole number"),
    ],
)
def test_ratio_bad_input(stages, message):
    with pytest.raises(CalcError, match=re.escape(message)):
        ratio.gear_ratio(stages)


# --- WCP data -----------------------------------------------------------------------------------


def test_wcp_data_source_and_contents():
    src = parts.source()
    assert src["commit"] == RECALC_COMMIT and "MIT" in src["license"]
    for table in ("gears", "pulleys", "sprockets", "belts", "planetaries"):
        assert src["files"][table]["path"] == f"app/genData/WCP/{table}.json"
        assert parts.table(table) and all(r["vendor"] == "WCP" for r in parts.table(table))
    assert {p["profile"] for p in parts.table("pulleys")} <= {"GT2", "HTD"}
    assert {s["chainType"] for s in parts.table("sprockets")} == {"#25", "#35"}
    assert {r["bore"] for t in ("gears", "pulleys", "sprockets") for r in parts.table(t)} <= set(
        parts.BORES
    )
    assert all(p["width"] > 0 for p in parts.table("pulleys"))


def test_no_discontinued_wcp_part_is_offered_or_used():
    gone = parts.discontinued()
    assert "WCP-0756" in gone and "WCP-0783" not in gone
    for table in ("gears", "pulleys", "sprockets", "belts", "planetaries"):
        assert not {r["sku"] for r in parts.table(table)} & gone
    assert not {s["sku"] for s in parts.sprockets(chain="#35")} & gone
    used = {
        f"{p.relative_to(ROOT)}: {sku}"
        for p in [*(ROOT / "featurescript").rglob("*.fs"), *(ROOT / "docs").glob("*.md")]
        for sku in re.findall(r"\b(?:WCP|217|DIS)-\d{4}\b", p.read_text(encoding="utf-8"))
        if sku in gone
    }
    assert not used, "WCP discontinued these; pick a current part:\n" + "\n".join(sorted(used))


def test_wcp_data_matches_recalc_files():
    root = recalc_root()
    if root is None:
        pytest.skip(f"ReCalc {RECALC_COMMIT[:7]} is not in .cache/recalc/src/")
    from cortex.calc.ingest import build

    built = build(root)
    for table in ("gears", "pulleys", "sprockets", "belts", "planetaries"):
        assert built[table] == parts.table(table, current=False)
    assert built["source"] == parts.source()


def test_license_kept():
    from pathlib import Path

    licence = Path(__file__).resolve().parents[1] / "licenses" / "LICENSE-RECALC.txt"
    text = licence.read_text(encoding="utf-8")
    assert "MIT License" in text and "Justin Tervay" in text
    assert not math.isnan(chains.center_distance(P25, 16, 36, 66))
