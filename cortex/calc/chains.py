"""Chain calculator: centre distance for #25 and #35 roller chain.

Port of ReCalc `app/lib/math/chains.ts` and `sprocketPitchDiameter` (app/lib/models/Sprocket.ts
L6-11) at the commit in `cortex.calc.source`. The functions in mm are line-for-line ports (ReCalc's
zeros included); `chain_centers` / `chain_for` are the API (length strings, `CalcError`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from cortex.calc import parts
from cortex.calc.belts import snap_to_integer
from cortex.calc.source import CalcError, cite, positive_mm, teeth
from cortex.units import inches

# Sprocket.ts L22-27 ('#40' left out: the team uses #25 and #35).
CHAINS = {"#25": 0.25 * 25.4, "#35": 0.375 * 25.4}


def sprocket_pitch_diameter(pitch: float, n: int) -> float:
    """Sprocket.ts L6-11: pitch / sin(pi / teeth)."""
    return 0.0 if n == 0 else pitch / math.sin(math.pi / n)


def center_distance(pitch: float, z1: int, z2: int, links: float) -> float:
    """Centre distance for a chain of `links` pitches. chains.ts L5-18."""
    big, small = max(z1, z2), min(z1, z2)
    t1 = 2 * links - big - small
    t2 = t1 * t1 - (8 / math.pi**2) * (big - small) * (big - small)
    return pitch / 8 * (t1 + math.sqrt(t2)) if t2 >= 0 else math.nan  # Math.sqrt(<0) is NaN


def _no_chain() -> dict:
    return {"links": 0, "distance": 0.0, "difference": 0.0}


def centers(
    pitch: float, z1: int, z2: int, desired: float, extra: float, allow_half_links: bool
) -> dict:
    """The chains either side of a target centre: {"smaller", "larger"}. chains.ts L29-83."""
    minimum = (sprocket_pitch_diameter(pitch, z1) + sprocket_pitch_diameter(pitch, z2)) / 2
    if 0 in (desired, z1, z2, pitch) or minimum > desired:
        return {"smaller": _no_chain(), "larger": _no_chain()}
    x0 = 2 * desired / pitch + (z1 + z2) / 2 + pitch * (abs(z2 - z1) / (2 * math.pi)) ** 2 / desired
    step = 1 if allow_half_links else 2
    smaller = math.floor(snap_to_integer(x0 / step)) * step

    def solve(links: int) -> dict:
        solved = center_distance(pitch, z1, z2, links)
        if solved < minimum:
            return _no_chain()
        return {"links": links, "distance": solved + extra, "difference": solved - desired}

    return {"smaller": solve(smaller), "larger": solve(smaller + step)}


def is_smaller_suggested(result: dict) -> bool:
    """chains.ts L85-93."""
    s, g = result["smaller"], result["larger"]
    return s["links"] > 0 and abs(s["difference"]) <= abs(g["difference"])


# --- API -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ChainOption:
    chain: str
    links: int
    center_mm: float
    difference_mm: float  # centre minus target (extra centre excluded, as ReCalc)

    @property
    def center_in(self) -> float:
        return inches(self.center_mm)

    def line(self) -> str:
        return (
            f"{self.links} links {self.chain}: centre {self.center_in:.3f} in "
            f"({inches(self.difference_mm):+.3f} in)"
        )


@dataclass(frozen=True)
class ChainResult:
    chain: str
    p1_teeth: int
    p2_teeth: int
    target_mm: float
    smaller: ChainOption | None
    larger: ChainOption | None
    suggested: ChainOption
    wcp_sprockets: list[dict] = field(default_factory=list)
    source: str = cite("app/lib/math/chains.ts", "29-93")

    def report(self) -> str:
        lines = [
            f"Chain {self.chain} {self.p1_teeth}T : {self.p2_teeth}T, target centre "
            f"{inches(self.target_mm):.3f} in"
        ]
        for name, opt in (("smaller", self.smaller), ("larger", self.larger)):
            mark = " (suggested)" if opt is self.suggested else ""
            lines.append(
                f"  {name}: {opt.line() if opt else 'none (sprockets would overlap)'}{mark}"
            )
        skus = ", ".join(f"{s['sku']} {s['teeth']}T {s['bore']}" for s in self.wcp_sprockets)
        lines.append(f"  WCP sprockets: {skus or 'none'}")
        return "\n".join(lines)


def _chain(chain) -> float:
    if chain not in CHAINS:
        raise CalcError(f"unknown chain {chain!r}: use one of {', '.join(CHAINS)}")
    return CHAINS[chain]


def chain_centers(
    chain: str,
    p1_teeth: int,
    p2_teeth: int,
    center: str,
    *,
    extra_center: str = "0 in",
    allow_half_links: bool = False,
) -> ChainResult:
    """The chains (whole links, or half links if allowed) just shorter and longer than `center`."""
    pitch = _chain(chain)
    z1, z2 = teeth(p1_teeth, "p1_teeth"), teeth(p2_teeth, "p2_teeth")
    target = positive_mm(center, "center")
    extra = positive_mm(extra_center, "extra_center", allow_zero=True)
    if not isinstance(allow_half_links, bool):
        raise CalcError(f"allow_half_links must be True or False, got {allow_half_links!r}")
    minimum = (sprocket_pitch_diameter(pitch, z1) + sprocket_pitch_diameter(pitch, z2)) / 2
    if target < minimum:
        raise CalcError(
            f"center {center!r} is less than the sprockets' pitch radii add up to "
            f"({inches(minimum):.3f} in): the sprockets would overlap"
        )
    raw = centers(pitch, z1, z2, target, extra, allow_half_links)

    def wrap(r):
        return (
            ChainOption(chain, r["links"], r["distance"], r["difference"]) if r["links"] else None
        )

    smaller, larger = wrap(raw["smaller"]), wrap(raw["larger"])
    suggested = smaller if is_smaller_suggested(raw) else larger
    wcp = parts.sprockets(z1, chain) + (parts.sprockets(z2, chain) if z2 != z1 else [])
    return ChainResult(chain, z1, z2, target, smaller, larger, suggested, wcp)


def chain_for(chain: str, p1_teeth: int, p2_teeth: int, links: int) -> ChainOption:
    """The centre distance a chain of `links` pitches sets."""
    pitch = _chain(chain)
    z1, z2 = teeth(p1_teeth, "p1_teeth"), teeth(p2_teeth, "p2_teeth")
    n = teeth(links, "links")
    minimum = (sprocket_pitch_diameter(pitch, z1) + sprocket_pitch_diameter(pitch, z2)) / 2
    c = center_distance(pitch, z1, z2, n)
    if not c >= minimum:  # also catches NaN
        raise CalcError(f"{n} links of {chain} is too short for {z1}T and {z2}T sprockets")
    return ChainOption(chain, n, c, 0.0)
