"""Spur gears we can buy, and where they go in a gearbox of our own between two plates (docs/plan.md, step 13c).

A gearbox is its shafts and its stages. Both gears of a stage have one place along the shafts, so moving one always
moves the other. From that, `plan` works out where each shaft's collar goes and says what doesn't fit; `wide` gives the
least room between the plates. `Kit.gearbox` draws it. Inches, counted from the inside of the plate the motor is on.

A bought planetary is the first choice: `planetary` finds the one nearest in ratio, to hold ours against.
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass

from cortex.concept import stock

# WCP's 20 DP gears: teeth: (number, grams). Weights from wcproducts.com's product pages, read 2026-12-29.
# On 1/2 in hex; 16T is steel, the rest aluminium
HEX = {16: ("WCP-0290", 17), 18: ("WCP-0700", 10), 20: ("WCP-0701", 12), 22: ("WCP-0702", 18), 24: ("WCP-0703", 21),
       26: ("WCP-0704", 26), 28: ("WCP-0705", 24), 30: ("WCP-0706", 29), 32: ("WCP-0707", 34), 34: ("WCP-0708", 36),
       36: ("WCP-0709", 41), 38: ("WCP-0710", 48), 40: ("WCP-0711", 54), 42: ("WCP-0712", 59), 44: ("WCP-0713", 63),
       46: ("WCP-0714", 71), 48: ("WCP-0188", 77), 50: ("WCP-0715", 87), 52: ("WCP-0716", 90), 54: ("WCP-0717", 93),
       56: ("WCP-0718", 104), 58: ("WCP-0719", 112), 60: ("WCP-0720", 120), 62: ("WCP-0721", 127),
       64: ("WCP-0722", 133), 66: ("WCP-0171", 146), 68: ("WCP-0723", 156), 70: ("WCP-0172", 164),
       72: ("WCP-0724", 174), 74: ("WCP-0725", 188), 76: ("WCP-0726", 197), 78: ("WCP-0727", 209),
       80: ("WCP-0728", 220), 82: ("WCP-0729", 230), 84: ("WCP-0730", 242)}
# On a Kraken's own shaft (SplineXS), steel, "1/2 in wide". Those made for another centre distance are left out
MOTOR = {12: ("WCP-1350", 18), 14: ("WCP-1353", 17), 16: ("WCP-1383", 24), 18: ("WCP-1384", 29), 20: ("WCP-1385", 37),
         22: ("WCP-1386", 46), 24: ("WCP-1387", 53)}
POUNDS = {n: g / 453.6 for t in (HEX, MOTOR) for n, g in t.values()}
WIDE, SEAT = 0.498, 0.5                                  # measured on WCP-0711; how much of a shaft it takes
# The teeth are narrower than the hub: 0.375 in, measured on WCP-0711. From 28T up the others weigh what that shape
# would. GUESS: those under 28T have teeth all the way across, as their weights say
FACE, FACE_FROM, HUB = (0.0615, 0.4365), 28, 0.75
COLLAR, FLANGE = 0.25, stock.FLANGE_T
STEP = 1 / 16                                            # plates are tried this far apart
FREE = 0.02                                              # in: a gear's teeth stay this far from what they don't mesh
SPACER_R, COLLAR_R = 0.375, 0.5
CLOSE = 0.003                                            # in: added to a pair's distance, so they turn freely


def name(teeth: int, motor: bool = False) -> str:
    return f"{teeth}T motor gear" if motor else f"{teeth}T gear"


def teeth_of(family: str) -> int | None:
    """How many teeth a bought part has, if it is a gear."""
    count, _, what = family.partition("T ")
    return int(count) if what in ("gear", "motor gear") and count.isdigit() else None


def tip(teeth: int) -> float:
    """How far a gear's teeth reach from its middle."""
    return (teeth + 2) / 40


def face(family: str) -> tuple[float, float]:
    """From where to where its teeth are, along the shaft from its seat."""
    return FACE if "motor" not in family and teeth_of(family) >= FACE_FROM else (0.0, WIDE)


def centre(a: int, b: int) -> str:
    """How far apart two gears that mesh have to be."""
    return f"{(a + b) / 40 + CLOSE:.4f} in"


@dataclass(frozen=True)
class Stage:
    """A small gear that turns a big one. `at`: where both start, from the plate's inside, as a number of inches or an
    expression of the sizes; without it, just past the stage before."""
    small: tuple[str, int]                               # which shaft, teeth
    big: tuple[str, int]
    at: str | float | None = None


def places(stages: list[Stage], num) -> list[float]:
    out, last = [], FLANGE
    for s in stages:
        out.append(last + 0.125 if s.at is None else num(s.at) if isinstance(s.at, str) else float(s.at))
        last = out[-1] + SEAT
    return out


def ratio(stages: list[Stage]) -> float:
    return math.prod(s.big[1] / s.small[1] for s in stages)


def _near(spots: dict, shaft: str, a: float, b: float, on: dict, r: float) -> bool:
    """Whether something this wide on a shaft, from a to b, gets in the way of a gear on another one."""
    for other, gears in on.items():
        for at, teeth in gears if other != shaft else ():
            lo, hi = (at + v for v in face(name(teeth, other == "motor")))
            if a < hi and b > lo and math.dist(spots[shaft], spots[other]) < tip(teeth) + r + FREE:
                return True
    return False


def plan(spots: dict[str, tuple[float, float]], stages: list[Stage], at: list[float], gap: float
         ) -> tuple[dict[str, list[tuple[str, float]]], list[str]]:
    """What is on each hex shaft, as (what, how long) from the one bearing's flange to the other's, and what is wrong.
    `spots`: each shaft's middle. The one called "motor" is a Kraken's own shaft and gets nothing but its gear."""
    on: dict[str, list[tuple[float, int]]] = {n: [] for n in spots}
    for s, u in zip(stages, at, strict=True):
        on[s.small[0]].append((u, s.small[1]))
        on[s.big[0]].append((u, s.big[1]))
    out, bad = {}, []
    for shaft, gears in on.items():
        if shaft == "motor":
            continue
        gears.sort()
        edges = [FLANGE, *(v for u, _ in gears for v in (u, u + SEAT)), gap - FLANGE]
        rooms = list(zip(edges[::2], edges[1::2], strict=True))
        if any(b - a < -0.001 for a, b in rooms):
            bad.append(f"the gears on the {shaft} shaft don't fit beside each other between the plates")
            continue
        # the collar goes against a gear or a bearing, in the longest room where no other shaft's gear is in its way
        ends = [(a, b, c) for a, b in sorted(rooms, key=lambda r: r[0] - r[1]) for c in (b - COLLAR, a)
                if b - a > COLLAR - 0.001 and not _near(spots, shaft, c, c + COLLAR, on, COLLAR_R)
                and all(stock.stack(v, stock.HEX_SPACERS) is not None for v in (c - a, b - c - COLLAR) if v > 0.001)]
        if not ends:
            bad.append(f"no room for a collar on the {shaft} shaft")
            continue
        row: list[tuple[str, float]] = []
        for i, (a, b) in enumerate(rooms):
            parts = [("spacers", ends[0][2] - a), ("collar", COLLAR), ("spacers", b - ends[0][2] - COLLAR)] \
                if (a, b) == ends[0][:2] else [("spacers", b - a)]
            for what, long in parts:
                if long < 0.001:
                    continue
                row.append((what, long))
                if what == "spacers" and stock.stack(long, stock.HEX_SPACERS) is None:
                    bad.append(f"no stock spacers make {long:.4f} in on the {shaft} shaft")
            if i < len(gears):
                row.append((name(gears[i][1]), SEAT))
        out[shaft] = row
    return out, bad


def wide(spots: dict[str, tuple[float, float]], stages: list[Stage], at: list[float]) -> float | None:
    """The least room between the plates that everything fits in."""
    least = math.ceil((max(at) + SEAT + FLANGE) / STEP - 1e-6) * STEP
    return next((g for i in range(33) if not plan(spots, stages, at, g := least + i * STEP)[1]), None)


def planetary(want: float) -> tuple[tuple[int, ...], float]:
    """The bought planetary nearest in ratio: its stages, and how long it is."""
    every = [c for n in range(1, 5) for c in itertools.combinations_with_replacement(stock.PX["stages"], n)]
    best = min(every, key=lambda c: (round(abs(math.log(math.prod(c) / want)), 6), len(c)))
    return best, stock.PX["base"] + len(best) * stock.PX["stage"]
