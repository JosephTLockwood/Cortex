"""Slack for a wire that crosses a joint: how long the free piece between its two ties has to be,
how far it then swings out, and how tight it bends. Seen from the side, in inches and degrees.

The wire leaves one tie `one` inches from the pivot and reaches the other `other` inches from it.
`apart`: the angle between the two, measured on the side of the pivot the wire goes round; more than
180 is allowed, then it lies round the hub. A loose wire is taken as one arc: rough, but it is what
the free piece needs room for.
"""
from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass

SPARE = 1.05  # a little more than pulled straight
TIGHT = 0.5  # in: GUESS for the least bend radius of a motor's two power wires that keep moving


def straight(one: float, other: float, hub: float, apart: float) -> float:
    """The shortest way from tie to tie that stays outside the hub."""
    a, b = (math.degrees(math.acos(min(1, hub / r))) for r in (one, other))
    if apart <= a + b:
        return math.sqrt(one**2 + other**2 - 2 * one * other * math.cos(math.radians(apart)))
    out = sum(math.sqrt(max(0, r * r - hub * hub)) for r in (one, other))
    return out + hub * math.radians(apart - a - b)


def arc(one: float, other: float, apart: float, long: float) -> tuple[list, float]:
    """Places along a wire this long that hangs between the ties as one arc, from the pivot, and its
    bend radius. The first tie is straight forward of the pivot, the other `apart` below that."""
    a = (one, 0.0)
    b = tuple(other * f(math.radians(-apart)) for f in (math.cos, math.sin))
    chord = math.dist(a, b)
    if long <= chord * 1.0001:
        return [a, b], math.inf
    lo, hi = 1e-6, math.pi - 1e-6  # half the arc's angle
    for _ in range(60):
        half = (lo + hi) / 2
        lo, hi = (half, hi) if half / math.sin(half) < long / chord else (lo, half)
    r = long / 2 / half
    side = [f(math.radians(-apart / 2)) for f in (math.cos, math.sin)]
    normal = ((a[1] - b[1]) / chord, (b[0] - a[0]) / chord)
    if normal[0] * side[0] + normal[1] * side[1] < 0:
        normal = (-normal[0], -normal[1])
    mid = [(p + q) / 2 - r * math.cos(half) * n for p, q, n in zip(a, b, normal, strict=True)]
    way = math.atan2(normal[1], normal[0])
    spots = (way + half * i / 20 for i in range(-20, 21))
    return [(mid[0] + r * math.cos(t), mid[1] + r * math.sin(t)) for t in spots], r


@dataclass(frozen=True)
class Loop:
    """One crossing. `room`: how far from the pivot is kept free for it. `wedge`: and only this far
    round, in degrees from the second tie towards the first: (before it, past it); None is all
    round."""
    name: str
    one: float
    other: float
    hub: float
    apart: tuple[float, ...]
    room: float
    wedge: tuple[float, float] | None = None

    @property
    def long(self) -> float:
        return SPARE * max(straight(self.one, self.other, self.hub, a) for a in self.apart)

    def _arcs(self) -> list[tuple[list, float]]:
        return [arc(self.one, self.other, a, self.long) for a in self.apart]

    @property
    def swings(self) -> float:
        return max(math.hypot(*p) for spots, _ in self._arcs() for p in spots)

    @property
    def sweeps(self) -> tuple[float, float]:
        """How far round it gets, in degrees from the second tie towards the first."""
        ends = []
        for apart, (spots, _) in zip(self.apart, self._arcs(), strict=True):
            for x, z in spots:
                # as near as can be to half way between the ties, so a full turn isn't mistaken
                way = math.degrees(math.atan2(z, x)) + apart
                ends.append(way + 360 * round((apart / 2 - way) / 360))
        return min(ends), max(ends)

    @property
    def bend(self) -> float:
        return min(r for _, r in self._arcs())

    def bad(self) -> list[str]:
        out = []
        if self.swings > self.room:
            out.append(f"{self.name}: its slack swings {self.swings:.1f} in out from the pivot, "
                       f"and {self.room:.1f} is kept free for it")
        if self.wedge:
            low, high = self.sweeps
            if low < -self.wedge[0] or high > self.wedge[1]:
                out.append(f"{self.name}: its slack gets from {low:.0f} to {high:.0f} deg round "
                           f"from its tie, and {-self.wedge[0]:.0f} to {self.wedge[1]:.0f} is kept "
                           "free")
        if self.bend < TIGHT:
            out.append(f"{self.name}: it bends to {self.bend:.2f} in radius, under {TIGHT}")
        return out

    def __str__(self) -> str:
        return (f"{self.name}: leave {self.long:.1f} in of wire between the ties; it swings up to "
                f"{self.swings:.1f} in out from the pivot and bends to {self.bend:.1f} in radius")


def turns(first: float, last: float, count: int = 27) -> Iterable[float]:
    return (first + (last - first) * i / (count - 1) for i in range(count))
