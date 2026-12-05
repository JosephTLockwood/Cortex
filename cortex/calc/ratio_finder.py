"""Ratio Finder: gearboxes of real WCP parts that hit a target reduction.

Port of ReCalc `app/lib/math/ratioFinder.worker.ts` (findGearboxes, L170-848) at the commit in
`cortex.calc.source`. `find_gearboxes` is the line-for-line port and takes any parts tables (the
tests feed it every vendor's tables to reproduce ReCalc's snapshot); `find_ratios` is the API and
searches WCP's parts only (`data/wcp.json`). Custom (non-COTS) parts are not ported.

How it searches (as ReCalc): every tooth pair in the ranges is a candidate stage if some enabled
part family (20/32 DP gears, GT2/HTD/RT25 pulleys, #25/#35 sprockets, planetaries) has a part
with each tooth count. The first stage's driving part must have the motor's bore; every other part
must not have a motor bore. One- and two-stage gearboxes within the tolerance are all returned;
three-stage ones only when there is no one- or two-stage option (best 500 kept). Results are
sorted by error, then fewer stages, then more SKU choices; the first 50 are returned with the
total count.
"""

from __future__ import annotations

import bisect
import re
from dataclasses import dataclass, field

from cortex.calc import parts
from cortex.calc.source import CalcError, cite, ratio, teeth

# ratioFinder.worker.ts L22-30
MOTOR_BORES = ("8mm", "BAG", "Falcon", "RS550", "RS775", "SplineXS", "Vortex")

FAMILIES = ("Gear", "Belt", "Chain", "Planetary")  # StageFamily (app/lib/types/common.ts)
SKU_FAMILY = {"Gear": "Gear", "Belt": "Pulley", "Chain": "Sprocket", "Planetary": "Planetary"}

# ReCalc's filters with the Ratio Finder page's defaults (app/routes/ratio-finder.tsx L62-100).
DEFAULT_FILTERS = {
    "min_gear_teeth": 6,
    "max_gear_teeth": 84,
    "min_pulley_teeth": 8,
    "max_pulley_teeth": 84,
    "min_sprocket_teeth": 8,
    "max_sprocket_teeth": 84,
    "planetaries": True,
    "dp20": True,
    "dp32": False,
    "gt2": False,
    "htd": True,
    "rt25": True,
    "chain25": True,
    "chain35": True,
    "bores": {
        '1/2" Hex': True,
        '3/8" Hex': False,
        '1.125" Round': False,
        "MAXSpline": True,
        "SplineXL": True,
        "5mm Hex": False,
        '1/4" Round': False,
        "HXL": True,
    },
}
_PITCH = {"gt2": 3.0, "htd": 5.0, "rt25": 0.25 * 25.4}


def _js_num(x) -> str:
    """Number.prototype.toString for the pitches ReCalc prints (20, 5, 6.35)."""
    return str(int(x)) if float(x).is_integer() else repr(float(x))


def _with_variant(url: str, variant_id) -> str:
    """app/lib/productUrl.ts L5-13."""
    if variant_id is None or re.search(r"(?:^|[?&])variant=", url):
        return url
    return f"{url}{'&' if '?' in url else '?'}variant={variant_id}"


def _part_key(p: dict) -> str:
    return p["url"] if p.get("sku") in (None, "") else p["sku"]


def find_gearboxes(
    target: float,
    threshold: float,
    starting_bore: str,
    filters: dict,
    tables: dict,
    vendors: dict | None = None,
    max_stages: int = 3,
    stage_constraints: list | None = None,
) -> dict:
    """ratioFinder.worker.ts L170-848.

    `target` is a reduction (20 for 20:1). `tables` holds `gears`, `pulleys`, `sprockets` and
    `planetaries` rows in ReCalc's vendor order; `vendors` maps vendor -> enabled (absent: enabled).
    Returns {"count", "solutions" (first 50), "auto_expanded_to_three_stage"}.
    """
    f = {**DEFAULT_FILTERS, **filters}
    vendors = vendors or {}
    bores = f["bores"]
    sku_info: dict[str, dict] = {}

    def vendor_on(v):
        return vendors.get(v, True)

    def bore_on(b):
        return bores.get(b, True)

    planetaries = [
        p
        for p in tables["planetaries"]
        if f["planetaries"]
        and vendor_on(p["vendor"])
        and bore_on(p["inputBore"])
        and bore_on(p["outputBore"])
    ]

    lo = min(f["min_gear_teeth"], f["min_pulley_teeth"], f["min_sprocket_teeth"])
    hi = max(f["max_gear_teeth"], f["max_pulley_teeth"], f["max_sprocket_teeth"])

    def range_with(extra):  # [...new Set([...range, ...extras])]
        out = list(range(lo, hi + 1))
        seen = set(out)
        for x in extra:
            if x not in seen:
                seen.add(x)
                out.append(x)
        return out

    firsts, seconds = range_with([1]), range_with([p["ratio"] for p in planetaries])
    valid_stages = [(a, b, b / a) for a in firsts for b in seconds if a != b]  # fastCartesian order

    constraints = stage_constraints or []

    def stage_allows(i, family):
        allowed = constraints[i] if i < len(constraints) else None
        return not allowed or family in allowed

    for p in planetaries:
        slices = ":".join(_js_num(s) for s in p["slices"])
        for bore in (p["inputBore"], p["outputBore"]):
            sku_info[f"{p['sku']}-{bore}-{slices}"] = {
                "sku": p["sku"],
                "family": "Planetary",
                "pitch": slices,
                "bore": bore,
                "vendor": p["vendor"],
                "url": p["url"],
            }

    def register(rows, family, pitch_of):
        for r in rows:
            sku_info[_part_key(r)] = {
                "sku": r["sku"] if r.get("sku") is not None else "Unknown",
                "family": family,
                "pitch": pitch_of(r),
                "bore": r["bore"],
                "vendor": r["vendor"],
                "url": _with_variant(r["url"], r.get("variantId")),
            }

    register(tables["gears"], "Gear", lambda g: _js_num(g["dp"]))
    gears = [
        g
        for g in tables["gears"]
        if f["min_gear_teeth"] <= g["teeth"] <= f["max_gear_teeth"]
        and vendor_on(g["vendor"])
        and bore_on(g["bore"])
        and not (not f["dp20"] and g["dp"] == 20)
        and not (not f["dp32"] and g["dp"] == 32)
    ]

    def pitch_is(p, name):
        return abs(p["pitch"] - _PITCH[name]) < 1e-9

    register(tables["pulleys"], "Pulley", lambda p: _js_num(p["pitch"]))
    pulleys = [
        p
        for p in tables["pulleys"]
        if f["min_pulley_teeth"] <= p["teeth"] <= f["max_pulley_teeth"]
        and vendor_on(p["vendor"])
        and bore_on(p["bore"])
        and not any(not f[n] and pitch_is(p, n) for n in ("gt2", "htd", "rt25"))
    ]

    register(tables["sprockets"], "Sprocket", lambda s: s["chainType"])
    sprockets = [
        s
        for s in tables["sprockets"]
        if f["min_sprocket_teeth"] <= s["teeth"] <= f["max_sprocket_teeth"]
        and vendor_on(s["vendor"])
        and bore_on(s["bore"])
        and not (not f["chain25"] and s["chainType"] == "#25")
        and not (not f["chain35"] and s["chainType"] == "#35")
    ]

    def bucket():
        return {"first": {}, "non_motor": {}}

    def add(b, n, bore, sku):
        if bore == starting_bore:
            b["first"].setdefault(n, []).append(sku)
        if bore not in MOTOR_BORES:
            b["non_motor"].setdefault(n, []).append(sku)

    gear20, gear32, gt2, htd, rt25, c25, c35 = (bucket() for _ in range(7))
    for g in gears:
        sku = sku_info.get(_part_key(g))
        if sku and g["dp"] in (20, 32):
            add(gear20 if g["dp"] == 20 else gear32, g["teeth"], g["bore"], sku)
    for p in pulleys:
        sku = sku_info.get(_part_key(p))
        for name, b in (("gt2", gt2), ("htd", htd), ("rt25", rt25)):
            if sku and pitch_is(p, name):
                add(b, p["teeth"], p["bore"], sku)
                break
    for s in sprockets:
        sku = sku_info.get(_part_key(s))
        if sku and s["chainType"] in ("#25", "#35"):
            add(c25 if s["chainType"] == "#25" else c35, s["teeth"], s["bore"], sku)

    planet_first: dict = {}
    planet_inner: dict = {}
    for p in planetaries:
        slices = ":".join(_js_num(s) for s in p["slices"])
        frm = sku_info.get(f"{p['sku']}-{p['inputBore']}-{slices}")
        to = sku_info.get(f"{p['sku']}-{p['outputBore']}-{slices}")
        if not frm or not to:
            continue
        if p["inputBore"] == starting_bore:
            planet_first.setdefault(p["ratio"], []).append((frm, to))
        if p["inputBore"] not in MOTOR_BORES and p["outputBore"] not in MOTOR_BORES:
            planet_inner.setdefault(p["ratio"], []).append((frm, to))

    variants = [
        (gear20, "Gear"),
        (gear32, "Gear"),
        (gt2, "Belt"),
        (htd, "Belt"),
        (rt25, "Belt"),
        (c25, "Chain"),
        (c35, "Chain"),
    ]

    def sku_sort(s):  # ReCalc sorts with localeCompare; display order only, not compared
        return (
            s["family"].casefold(),
            s["vendor"].casefold(),
            s["pitch"].casefold(),
            s["bore"].casefold(),
            s["sku"].casefold(),
        )

    def match(t_from, t_to, pos):
        first = pos == 0
        frm, to = [], []
        for b, family in variants:
            if not stage_allows(pos, family):
                continue
            driving = (b["first"] if first else b["non_motor"]).get(t_from)
            driven = b["non_motor"].get(t_to)
            if driving and driven:
                frm += driving
                to += driven
        if stage_allows(pos, "Planetary") and t_from == 1:
            for a, z in (planet_first if first else planet_inner).get(t_to, []):
                frm.append(a)
                to.append(z)
        if not frm or not to:
            return None
        return {
            "from": {"teeth": t_from, "skus": sorted(frm, key=sku_sort)},
            "to": {"teeth": t_to, "skus": sorted(to, key=sku_sort)},
        }

    def candidates_at(pos):
        out = []
        for a, b, r in valid_stages:
            st = match(a, b, pos)
            if st:
                out.append((r, st))
        return out

    def within(r):
        return abs(r - target) <= threshold

    solutions = []
    stage0 = candidates_at(0)
    stage1 = candidates_at(1) if max_stages >= 2 else []
    for r, st in stage0:
        if within(r):
            solutions.append({"ratio": r, "stages": [st]})

    def sorted_index(cands):
        s = sorted(cands, key=lambda c: c[0])
        return s, [c[0] for c in s]

    if stage0 and stage1:
        s1, r1 = sorted_index(stage1)
        for ra, sa in stage0:
            need_lo = (target - threshold) / ra
            need_hi = (target + threshold) / ra
            if need_hi < r1[0] or need_lo > r1[-1]:
                continue
            k = bisect.bisect_left(r1, need_lo - 1e-9)
            while k < len(s1) and r1[k] <= need_hi + 1e-9:
                rb, sb = s1[k]
                if within(ra * rb):
                    solutions.append({"ratio": ra * rb, "stages": [sa, sb]})
                k += 1

    auto = False
    stage2 = candidates_at(2) if max_stages >= 3 and not solutions else []
    if stage0 and stage1 and stage2:
        s2, r2 = sorted_index(stage2)
        kept_err: list[float] = []
        kept: list[dict] = []
        for ra, sa in stage0:
            for rb, sb in stage1:
                r12 = ra * rb
                need_lo = (target - threshold) / r12
                need_hi = (target + threshold) / r12
                if need_hi < r2[0] or need_lo > r2[-1]:
                    continue
                k = bisect.bisect_left(r2, need_lo - 1e-9)
                while k < len(s2) and r2[k] <= need_hi + 1e-9:
                    rc, sc = s2[k]
                    r = r12 * rc
                    if within(r):
                        err = abs(r - target)
                        if not (len(kept) >= 500 and err >= kept_err[-1]):
                            i = bisect.bisect_right(kept_err, err)
                            kept_err.insert(i, err)
                            kept.insert(i, {"ratio": r, "stages": [sa, sb, sc]})
                            if len(kept) > 500:
                                kept_err.pop()
                                kept.pop()
                    k += 1
        solutions += kept
        auto = bool(solutions)

    def n_skus(s):
        return sum(len(st["from"]["skus"]) + len(st["to"]["skus"]) for st in s["stages"])

    solutions.sort(key=lambda s: (abs(s["ratio"] - target), len(s["stages"]), -n_skus(s)))
    return {
        "count": len(solutions),
        "solutions": solutions[:50],
        "auto_expanded_to_three_stage": auto,
    }


# --- API -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Stage:
    driving_teeth: int  # 1 for a planetary
    driven_teeth: int  # the planetary's ratio for a planetary
    driving: list[dict]
    driven: list[dict]

    @property
    def families(self) -> list[str]:
        return sorted({s["family"] for s in self.driving})

    def line(self) -> str:
        if self.driving_teeth == 1 and self.families == ["Planetary"]:
            head = f"planetary {self.driven_teeth}:1"
        else:
            head = f"{self.driving_teeth}T -> {self.driven_teeth}T"
        d = ", ".join(
            dict.fromkeys(
                f"{s['sku']} ({s['family']} {s['pitch']}, {s['bore']})" for s in self.driving
            )
        )
        n = ", ".join(
            dict.fromkeys(
                f"{s['sku']} ({s['family']} {s['pitch']}, {s['bore']})" for s in self.driven
            )
        )
        return f"{head}: driving {d}; driven {n}"


@dataclass(frozen=True)
class Gearbox:
    reduction: float
    stages: list[Stage]

    def report(self) -> str:
        return f"{self.reduction:.4f}:1\n" + "\n".join(f"    {s.line()}" for s in self.stages)


@dataclass(frozen=True)
class RatioFinderResult:
    target: float
    tolerance: float
    count: int
    gearboxes: list[Gearbox] = field(default_factory=list)
    three_stage: bool = False
    source: str = cite("app/lib/math/ratioFinder.worker.ts", "170-848")

    def report(self, n: int = 5) -> str:
        head = (
            f"Ratio Finder (WCP parts): {self.count} gearboxes within {self.tolerance} of "
            f"{self.target}:1{' (three-stage fallback)' if self.three_stage else ''}"
        )
        return "\n".join([head] + [f"  {g.report()}" for g in self.gearboxes[:n]])


def find_ratios(
    reduction: str,
    motor_bore: str,
    *,
    tolerance: float = 0.25,
    max_stages: int = 3,
    stage_families: list[list[str]] | None = None,
    **filters,
) -> RatioFinderResult:
    """WCP gearboxes for a reduction such as "20:1", from a motor with bore `motor_bore`.

    `motor_bore` is a ReCalc bore name (`parts.BORES`). Filters are ReCalc's Ratio Finder options
    with its page defaults (`DEFAULT_FILTERS`): e.g. `gt2=True`, `dp32=True`, `chain35=False`,
    `max_gear_teeth=60`, `bores={'3/8" Hex': True}` (merged with the defaults).
    `stage_families`, e.g. [["Gear"], ["Belt", "Chain"]], restricts stage 1, stage 2, ...
    """
    target = ratio(reduction, "reduction")
    if motor_bore not in parts.BORES:
        raise CalcError(f"unknown motor bore {motor_bore!r}: use one of {', '.join(parts.BORES)}")
    if isinstance(tolerance, bool) or not isinstance(tolerance, int | float) or tolerance < 0:
        raise CalcError(
            f"tolerance must be a number of at least 0 (ratio units), got {tolerance!r}"
        )
    if max_stages not in (1, 2, 3):
        raise CalcError(f"max_stages must be 1, 2 or 3, got {max_stages!r}")
    unknown = set(filters) - set(DEFAULT_FILTERS)
    if unknown:
        raise CalcError(
            f"unknown filter(s) {', '.join(sorted(unknown))}: use {', '.join(DEFAULT_FILTERS)}"
        )
    f = dict(filters)
    if "bores" in f:
        bad = set(f["bores"]) - set(parts.BORES)
        if bad:
            raise CalcError(
                f"unknown bore(s) {', '.join(sorted(bad))}: use {', '.join(parts.BORES)}"
            )
        f["bores"] = {**DEFAULT_FILTERS["bores"], **f["bores"]}
    for k, v in f.items():
        if k.startswith(("min_", "max_")):
            teeth(v, k)
    for kind in ("gear", "pulley", "sprocket"):
        lo = f.get(f"min_{kind}_teeth", DEFAULT_FILTERS[f"min_{kind}_teeth"])
        hi = f.get(f"max_{kind}_teeth", DEFAULT_FILTERS[f"max_{kind}_teeth"])
        if lo > hi:
            raise CalcError(f"min_{kind}_teeth {lo} is more than max_{kind}_teeth {hi}")
    for i, fams in enumerate(stage_families or []):
        bad = set(fams) - set(FAMILIES)
        if bad:
            raise CalcError(
                f"stage {i + 1}: unknown family {', '.join(sorted(bad))}: use {', '.join(FAMILIES)}"
            )

    tables = {t: parts.table(t) for t in ("gears", "pulleys", "sprockets", "planetaries")}
    raw = find_gearboxes(
        target,
        float(tolerance),
        motor_bore,
        f,
        tables,
        max_stages=max_stages,
        stage_constraints=stage_families,
    )
    boxes = [
        Gearbox(
            s["ratio"],
            [
                Stage(st["from"]["teeth"], st["to"]["teeth"], st["from"]["skus"], st["to"]["skus"])
                for st in s["stages"]
            ],
        )
        for s in raw["solutions"]
    ]
    return RatioFinderResult(
        target, float(tolerance), raw["count"], boxes, raw["auto_expanded_to_three_stage"]
    )
