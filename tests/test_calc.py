"""cortex.calc stage 1 (geometry) against ReCalc's own outputs.

Expected values come from two places, cited on each test:
- ReCalc's unit tests at commit 08bfa53 (`app/lib/math/*.test.ts`, line numbers given), run on
  the same inputs through the line-for-line ports (mm inside);
- the live site https://reca.lc, read on 2026-12-01 (page, settings and the numbers shown).
The Ratio Finder snapshot test needs ReCalc's source in `.cache/recalc/` and skips without it.
"""

import json
import math
import re

import pytest

from cortex.calc import belts, chains, gears, parts, ratio, ratio_finder
from cortex.calc.belts import Pulley
from cortex.calc.source import RECALC_COMMIT, CalcError, recalc_root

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
    # WCP-2106, WCP-1992 (36T).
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
        "217-2643",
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


# --- Ratio Finder -------------------------------------------------------------------------------


def _summary(box):
    return [
        (
            s.driving_teeth,
            s.driven_teeth,
            sorted({x["sku"] for x in s.driving}),
            sorted({x["sku"] for x in s.driven}),
        )
        for s in box.stages
    ]


def test_finder_matches_site_defaults():
    # reca.lc/ratio-finder, page defaults with every vendor but WCP off (2026-12-01):
    # 20:1, SplineXS, error 0.25 -> "1605 Solutions Found". First: WCP-PLANETARYX 1:20;
    # second 12:60 + 18:72; third 12:72 + 18:60; fourth 12:60 + 15:60; fifth 8:80 + 36:72.
    r = ratio_finder.find_ratios("20:1", "SplineXS")
    assert r.count == 1605
    pairs = [[(s.driving_teeth, s.driven_teeth) for s in g.stages] for g in r.gearboxes[:5]]
    assert pairs == [
        [(1, 20)],
        [(12, 60), (18, 72)],
        [(12, 72), (18, 60)],
        [(12, 60), (15, 60)],
        [(8, 80), (36, 72)],
    ]
    assert _summary(r.gearboxes[0]) == [(1, 20, ["WCP-PLANETARYX"], ["WCP-PLANETARYX"])]
    # the site's second solution, stage 1, 12T and 60T SKUs
    assert _summary(r.gearboxes[1])[0][2:] == (
        [
            "WCP-1010",
            "WCP-1011",
            "WCP-1017",
            "WCP-1018",
            "WCP-1020",
            "WCP-1349",
            "WCP-1350",
            "WCP-2576",
            "WCP-2577",
        ],
        [
            "WCP-0121",
            "WCP-0720",
            "WCP-1095",
            "WCP-1147",
            "WCP-1204",
            "WCP-1950",
            "WCP-1977",
            "WCP-1996",
            "WCP-2044",
        ],
    )
    assert "1605 gearboxes" in r.report()


def test_finder_matches_site_falcon():
    # reca.lc/ratio-finder, WCP only, 7.5:1, Falcon bore, error 0.1, planetaries off (2026-12-01):
    # GT2 off -> 3479 solutions; GT2 on -> 3522. GT2 on: first 8:60 (WCP-0489 Falcon), then
    # 12:36 + 24:60 with stage 1 12T WCP-0493 gear and WCP-0319 HTD pulley.
    assert (
        ratio_finder.find_ratios("7.5:1", "Falcon", tolerance=0.1, planetaries=False).count == 3479
    )
    r = ratio_finder.find_ratios("7.5:1", "Falcon", tolerance=0.1, planetaries=False, gt2=True)
    assert r.count == 3522
    assert _summary(r.gearboxes[0])[0][:3] == (8, 60, ["WCP-0489"])
    assert [(s.driving_teeth, s.driven_teeth) for s in r.gearboxes[1].stages] == [
        (12, 36),
        (24, 60),
    ]
    assert _summary(r.gearboxes[1])[0][2] == ["WCP-0319", "WCP-0493"]
    assert "WCP-0662" in {x["sku"] for x in r.gearboxes[1].stages[1].driving}  # GT2 24T


def test_finder_stage_families_and_fallback():
    r = ratio_finder.find_ratios("20:1", "SplineXS", stage_families=[["Gear"], ["Chain"]])
    assert r.count > 0
    for g in r.gearboxes:
        assert {x["family"] for x in g.stages[0].driving} == {"Gear"}
        if len(g.stages) > 1:
            assert {x["family"] for x in g.stages[1].driving} == {"Sprocket"}
    r = ratio_finder.find_ratios("200:1", "SplineXS", planetaries=False, tolerance=0.5)
    assert r.three_stage and all(len(g.stages) == 3 for g in r.gearboxes)
    assert (
        ratio_finder.find_ratios(
            "200:1", "SplineXS", planetaries=False, tolerance=0.5, max_stages=2
        ).count
        == 0
    )


@pytest.mark.parametrize(
    "kwargs, message",
    [
        (dict(reduction=20, motor_bore="SplineXS"), "has no direction"),
        (dict(reduction="20 to 1", motor_bore="SplineXS"), "cannot read reduction"),
        (dict(reduction="0:1", motor_bore="SplineXS"), "must have both sides more than zero"),
        (dict(reduction="20:1", motor_bore="Kraken"), "unknown motor bore 'Kraken'"),
        (
            dict(reduction="20:1", motor_bore="SplineXS", tolerance=-1),
            "tolerance must be a number of at least 0",
        ),
        (
            dict(reduction="20:1", motor_bore="SplineXS", max_stages=4),
            "max_stages must be 1, 2 or 3",
        ),
        (
            dict(reduction="20:1", motor_bore="SplineXS", enableREV=True),
            "unknown filter(s) enableREV",
        ),
        (
            dict(reduction="20:1", motor_bore="SplineXS", bores={"1/2in Hex": True}),
            "unknown bore(s) 1/2in Hex",
        ),
        (
            dict(reduction="20:1", motor_bore="SplineXS", min_gear_teeth=90),
            "min_gear_teeth 90 is more than max_gear_teeth 84",
        ),
        (
            dict(reduction="20:1", motor_bore="SplineXS", max_pulley_teeth=0),
            "max_pulley_teeth must be at least 1",
        ),
        (
            dict(reduction="20:1", motor_bore="SplineXS", stage_families=[["Gear", "Rack"]]),
            "stage 1: unknown family Rack",
        ),
    ],
)
def test_finder_bad_input(kwargs, message):
    with pytest.raises(CalcError, match=re.escape(message)):
        ratio_finder.find_ratios(**kwargs)


def _snapshot_solutions(text):
    """Parse ReCalc's vitest snapshot of findGearboxes into comparable solutions."""
    body = text[text.index("= `") + 3 : text.index("`;")]
    sols, side, sku = [], None, None
    for line in body.splitlines():
        s = line.strip()
        m = re.match(r'"(\w+)": (.*?),?$', s)
        if s.startswith('"ratio"'):
            sols.append({"ratio": float(m[2]), "stages": []})
        elif s.startswith('"from"'):
            sols[-1]["stages"].append({"from": {"skus": []}, "to": {"skus": []}})
            side = "from"
        elif s.startswith('"to"'):
            side = "to"
        elif m and m[1] in ("bore", "family", "pitch", "sku", "url", "vendor"):
            if m[1] == "bore":
                sku = {}
                sols[-1]["stages"][-1][side]["skus"].append(sku)
            sku[m[1]] = m[2][1:-1].replace('\\"', '"')
        elif m and m[1] == "teeth":
            sols[-1]["stages"][-1][side]["teeth"] = int(m[2])
    count = int(re.search(r'"count": (\d+)', body)[1])
    return count, sols


def _canon(sols):
    return [
        (
            round(s["ratio"], 12),
            [
                tuple(
                    (st[k]["teeth"], tuple(sorted(tuple(sorted(x.items())) for x in st[k]["skus"])))
                    for k in ("from", "to")
                )
                for st in s["stages"]
            ],
        )
        for s in sols
    ]


def test_finder_reproduces_recalc_snapshot():
    # app/lib/math/ratioFinder.worker.test.ts L55-64 and its snapshot
    # (__snapshots__/ratioFinder.worker.test.ts.snap): 20:1, 0.25, SplineXS, every vendor and
    # bore on, 32DP and GT2 on, custom parts off -> 3449 solutions; the first 50 compared
    # stage by stage, SKU for SKU (SKU order within a stage is display-only and not compared).
    root = recalc_root()
    if root is None:
        pytest.skip(f"ReCalc {RECALC_COMMIT[:7]} is not in .cache/recalc/src/")
    g = root / "app" / "genData"

    def load(vendors, table):
        return [
            r
            for v in vendors
            for r in json.loads((g / v / f"{table}.json").read_text(encoding="utf-8"))
        ]

    tables = {  # ReCalc's vendor order, ratioFinder.worker.ts L216-476
        "planetaries": load(["REV", "Thrifty", "WCP"], "planetaries"),
        "gears": load(["WCP", "REV", "SDS", "AndyMark", "Swyft"], "gears"),
        "pulleys": load(["WCP", "REV", "AndyMark", "Thrifty", "LastAnvil", "Swyft"], "pulleys"),
        "sprockets": load(["WCP", "REV", "Thrifty", "AndyMark", "LastAnvil"], "sprockets"),
    }
    bores = dict.fromkeys(ratio_finder.DEFAULT_FILTERS["bores"], True)
    got = ratio_finder.find_gearboxes(
        20, 0.25, "SplineXS", {"dp32": True, "gt2": True, "bores": bores}, tables
    )
    snap = (root / "app/lib/math/__snapshots__/ratioFinder.worker.test.ts.snap").read_text(
        encoding="utf-8"
    )
    count, expected = _snapshot_solutions(snap)
    assert got["count"] == count == 3449
    assert got["auto_expanded_to_three_stage"] is False
    assert _canon(got["solutions"]) == _canon(expected)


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


def test_wcp_data_matches_recalc_files():
    root = recalc_root()
    if root is None:
        pytest.skip(f"ReCalc {RECALC_COMMIT[:7]} is not in .cache/recalc/src/")
    from cortex.calc.ingest import build

    built = build(root)
    for table in ("gears", "pulleys", "sprockets", "belts", "planetaries"):
        assert built[table] == parts.table(table)
    assert built["source"] == parts.source()


def test_license_kept():
    from pathlib import Path

    licence = Path(__file__).resolve().parents[1] / "licenses" / "LICENSE-RECALC.txt"
    text = licence.read_text(encoding="utf-8")
    assert "MIT License" in text and "Justin Tervay" in text
    assert not math.isnan(chains.center_distance(P25, 16, 36, 66))
