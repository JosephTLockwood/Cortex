"""Pockets: windows cut out of a flat plate to make it lighter, with ribs left between its holes. Plain geometry.

Everything that has to stay is a line or a point with a width: the outer wall along the plate's outline, a ring round
each hole, a rib between two places. The middle of a round cutter of the corner radius may go wherever it stays clear of
all of them. Its path round such a room is straight lines and arcs, and so is the pocket it leaves: no wall can come out
thinner than asked, and no corner sharper. `measure` looks at that again, on the finished shapes. No hole hangs on one
side only (`one_sided`).

It knows nothing of loads: a person has to look a plate over before it is cut. Inches.

    python -m cortex.calc.pockets plate.json

plate.json: {"rim": [[x, y], ...], "holes": [[x, y, radius], ...], "solid": [[x, y, radius] or [[x, y], ...], ...]}, and
any of the settings by name. It prints each pocket as lines and arcs to cut, the thinnest walls, and what share goes.
"""
from __future__ import annotations

import itertools
import json
import math
import sys
from collections.abc import Iterator
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

Point = tuple[float, float]
Shape = tuple                                            # (centre, radius), or a list of corners
EPS = 1e-6
SPECK = 0.003                                            # an edge shorter than this is left out: CAD would bend it
OPEN = 0.6                                               # a hole with more of its way round open hangs on one side
STEP = 0.25                                              # how far apart the places are that are tried for a rib's end


@dataclass(frozen=True)
class Settings:
    rib: float                                           # a rib's width
    edge: float                                          # the wall along the plate's outline
    hole: float                                          # the wall round every hole
    corner: float                                        # the radius in a pocket's corners
    least: float                                         # the smallest pocket worth cutting, square inches
    apart: float                                         # about how far apart ribs meet
    seat: float = 0.03                                   # past whatever sits on the plate


@dataclass(frozen=True)
class Line:
    a: Point
    b: Point

    def dots(self, step: float) -> np.ndarray:
        n = max(2, math.ceil(math.dist(self.a, self.b) / step) + 1)
        return np.linspace(self.a, self.b, n)

    def back(self) -> Line:
        return Line(self.b, self.a)

    def far(self, p: np.ndarray) -> np.ndarray:
        """How far each of these points is from it."""
        a, d = np.array(self.a), np.subtract(self.b, self.a)
        t = np.clip((p - a) @ d / (d @ d), 0, 1)
        return np.linalg.norm(p - a - t[:, None] * d, axis=1)


@dataclass(frozen=True)
class Arc:
    c: Point
    r: float
    start: float                                         # radians
    turn: float                                          # radians, against the clock when positive

    def at(self, share: float) -> Point:
        w = self.start + share * self.turn
        return self.c[0] + self.r * math.cos(w), self.c[1] + self.r * math.sin(w)

    @property
    def a(self) -> Point:
        return self.at(0)

    @property
    def b(self) -> Point:
        return self.at(1)

    def back(self) -> Arc:
        return Arc(self.c, self.r, self.start + self.turn, -self.turn)

    def dots(self, step: float) -> np.ndarray:
        n = max(3, math.ceil(self.r * abs(self.turn) / step) + 1)
        w = self.start + np.linspace(0, 1, n) * self.turn
        return np.column_stack([self.c[0] + self.r * np.cos(w), self.c[1] + self.r * np.sin(w)])

    def far(self, p: np.ndarray) -> np.ndarray:
        d = p - np.array(self.c)
        w = np.arctan2(d[:, 1], d[:, 0])
        gone = np.mod((w - self.start) * math.copysign(1, self.turn), math.tau)
        ends = np.minimum(*(np.linalg.norm(p - np.array(e), axis=1) for e in (self.a, self.b)))
        return np.where(gone <= abs(self.turn) + 1e-9, np.abs(np.linalg.norm(d, axis=1) - self.r), ends)


Loop = list                                              # lines and arcs, each starting where the last one ends


def dots(loop: Loop, step: float = 0.02) -> np.ndarray:
    return np.concatenate([p.dots(step) for p in loop])


def area(loop: Loop) -> float:
    """Positive for a loop that runs against the clock."""
    total = sum(p.a[0] * p.b[1] - p.b[0] * p.a[1] for p in loop) / 2
    return total + sum(p.r**2 / 2 * (p.turn - math.sin(p.turn)) for p in loop if isinstance(p, Arc))


def gap(one: Loop, other: Loop) -> tuple[float, Point, Point]:
    """The least distance between two loops, and where: a point on the first, one near it on the second."""
    best = (math.inf, (0.0, 0.0), (0.0, 0.0))
    for x, y, back in ((one, other, False), (other, one, True)):
        p = dots(x)
        far = np.min([q.far(p) for q in y], axis=0)
        i = int(far.argmin())
        if far[i] < best[0]:
            near = dots(y)
            j = int(np.linalg.norm(near - p[i], axis=1).argmin())
            ends = tuple(p[i].tolist()), tuple(near[j].tolist())
            best = (float(far[i]), *(ends[::-1] if back else ends))
    return best


def box(loop: Loop) -> tuple[float, float, float, float]:
    p = dots(loop, 0.05)
    return (*p.min(axis=0).tolist(), *p.max(axis=0).tolist())


def near(a: tuple, b: tuple, by: float) -> bool:
    """Whether two boxes come closer than this."""
    return a[0] - by < b[2] and b[0] - by < a[2] and a[1] - by < b[3] and b[1] - by < a[3]


def inside(p: Point, rim: list[Point]) -> bool:
    lines = zip(rim, rim[1:] + rim[:1], strict=True)
    return sum((a[1] > p[1]) != (b[1] > p[1])
               and p[0] < a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]) for a, b in lines) % 2 == 1


# ------------------------------------------------------------------------------------------ what is left between things
class Room:
    """What a cutter's middle keeps clear of: bands (a line and how far from it) and discs, inside the outline."""

    def __init__(self, rim: list[Point], solid: list[list[Point]]):
        self.rim, self.solid = rim, solid
        self.discs: dict[Point, float] = {}
        self.bands: dict[tuple[Point, Point], float] = {}

    def disc(self, c: Point, far: float):
        c = _tidy(c)
        self.discs[c] = max(far, self.discs.get(c, 0))

    def band(self, a: Point, b: Point, far: float):
        a, b = _tidy(a), _tidy(b)
        if math.dist(a, b) > 1e-5:
            self.bands[(a, b)] = max(far, self.bands.get((a, b), 0))
            for p in (a, b):
                self.disc(p, far)

    def loop(self, corners: list[Point], far: float):
        for a, b in zip(corners, corners[1:] + corners[:1], strict=True):
            self.band(a, b, far)

    def ready(self):
        self.c = np.array(list(self.discs))
        self.cr = np.array(list(self.discs.values()))
        self.a, self.b = (np.array([k[i] for k in self.bands]) for i in (0, 1))
        self.br, self.d = np.array(list(self.bands.values())), self.b - self.a
        self.dd = (self.d**2).sum(axis=1)

    def spare(self, p: Point) -> float:
        """How much further than it has to be this place is from the worst of them; below 0: not allowed."""
        if not inside(p, self.rim) or any(inside(p, s) for s in self.solid):
            return -1.0
        q = np.array(p)
        t = np.clip(((q - self.a) * self.d).sum(axis=1) / self.dd, 0, 1)
        return float(min((np.linalg.norm(self.c - q, axis=1) - self.cr).min(),
                         (np.linalg.norm(self.a + t[:, None] * self.d - q, axis=1) - self.br).min()))

    def paths(self) -> list[Loop]:
        """The edges of all the room there is, with the room on their left."""
        self.ready()
        lines, rings = [], [(c, r) for c, r in self.discs.items() if r > EPS]
        for (a, b), r in self.bands.items():
            long = math.dist(a, b)
            u = (b[0] - a[0]) / long, (b[1] - a[1]) / long
            n = -u[1] * r, u[0] * r
            lines += [((a[0] + n[0], a[1] + n[1]), u, long), ((b[0] - n[0], b[1] - n[1]), (-u[0], -u[1]), long)]
        on_line = [{0.0, long} for *_, long in lines]
        on_ring: list[set[float]] = [set() for _ in rings]
        for i, j in itertools.combinations(range(len(lines)), 2):
            for s, t in _cross(lines[i], lines[j]):
                on_line[i].add(s)
                on_line[j].add(t)
        for i, (p, u, long) in enumerate(lines):
            for j, (c, r) in enumerate(rings):
                m = (c[0] - p[0]) * u[0] + (c[1] - p[1]) * u[1]
                out = (c[0] - p[0]) * u[1] - (c[1] - p[1]) * u[0]
                if abs(out) > r + EPS:
                    continue
                half = math.sqrt(max(0.0, r * r - out * out))
                for t in {m - half, m + half}:
                    if -EPS < t < long + EPS:
                        on_line[i].add(min(max(t, 0.0), long))
                        on_ring[j].add(math.atan2(p[1] + t * u[1] - c[1], p[0] + t * u[0] - c[0]))
        for i, j in itertools.combinations(range(len(rings)), 2):
            (c, r), (e, q) = rings[i], rings[j]
            d = math.dist(c, e)
            if abs(r - q) - EPS < d < r + q + EPS and d > EPS:
                m = (d * d + r * r - q * q) / (2 * d)
                h, w = math.sqrt(max(0.0, r * r - m * m)), math.atan2(e[1] - c[1], e[0] - c[0])
                for s in (1, -1):
                    v = w + s * math.atan2(h, m)
                    on_ring[i].add(math.remainder(v, math.tau))
                    x, y = c[0] + r * math.cos(v), c[1] + r * math.sin(v)
                    on_ring[j].add(math.atan2(y - e[1], x - e[0]))
        found: dict[tuple, Line | Arc] = {}

        def keep(piece, mid: Point):
            if self.spare(mid) > -1e-9:
                found.setdefault(tuple(round(v, 4) for q in (piece.a, piece.b, mid) for v in q), piece)

        for (p, u, _), cuts in zip(lines, on_line, strict=True):
            for s, t in itertools.pairwise(sorted(cuts)):
                if t - s > 10 * EPS:
                    a, b, m = ((p[0] + v * u[0], p[1] + v * u[1]) for v in (s, t, (s + t) / 2))
                    keep(Line(a, b), m)
        for (c, r), cuts in zip(rings, on_ring, strict=True):
            order = sorted(cuts, reverse=True) or [math.pi]
            for s, t in zip(order, [*order[1:], order[0] - math.tau], strict=True):
                if (s - t) * r > 10 * EPS:
                    keep(one := Arc(c, r, s, t - s), one.at(0.5))
        return _chain(list(found.values()))


def _tidy(p: Point) -> Point:
    return round(p[0], 7), round(p[1], 7)


def _cross(one: tuple, other: tuple) -> Iterator[tuple[float, float]]:
    (p, u, long), (q, v, far) = one, other
    turn = u[0] * v[1] - u[1] * v[0]
    d = q[0] - p[0], q[1] - p[1]
    if abs(turn) > 1e-9:
        s, t = (d[0] * v[1] - d[1] * v[0]) / turn, (d[0] * u[1] - d[1] * u[0]) / turn
        if -EPS < s < long + EPS and -EPS < t < far + EPS:
            yield min(max(s, 0.0), long), min(max(t, 0.0), far)
    elif abs(d[0] * u[1] - d[1] * u[0]) < EPS:           # on one line: each is cut where the other ends
        same = u[0] * v[0] + u[1] * v[1]
        for t in (0.0, far):
            s = d[0] * u[0] + d[1] * u[1] + t * same
            if 0 < s < long:
                yield s, t
        for s in (0.0, long):
            t = ((p[0] + s * u[0] - q[0]) * v[0] + (p[1] + s * u[1] - q[1]) * v[1])
            if 0 < t < far:
                yield s, t


def _chain(pieces: list) -> list[Loop]:
    # where two edges almost touch, a speck of one can be left over that leads nowhere
    def dead(p: Line | Arc, left: list) -> bool:
        return math.dist(p.a, p.b) < 0.002 and not (any(math.dist(p.b, q.a) < 1e-5 for q in left)
                                                    and any(math.dist(p.a, q.b) < 1e-5 for q in left))
    loops, left = [], list(pieces)
    while specks := [p for p in left if dead(p, left)]:
        left = [p for p in left if not any(p is q for q in specks)]
    while left:
        loop = [left.pop()]
        while math.dist(loop[-1].b, loop[0].a) > 1e-4 or (len(loop) == 1 and isinstance(loop[0], Line)):
            i = min(range(len(left)), key=lambda i: math.dist(left[i].a, loop[-1].b), default=None)
            if i is None or math.dist(left[i].a, loop[-1].b) > 1e-4:
                raise ValueError("a pocket's edge does not close")      # never cut what isn't understood
            loop.append(left.pop(i))
        loops.append(loop)
    return loops


def _grown(path: Loop, r: float) -> Loop:
    """What a cutter of radius `r` clears when its middle goes round this path: every edge that much further out, and
    an arc in every corner."""
    out: Loop = []
    for p, q in zip(path, path[1:] + path[:1], strict=True):
        if isinstance(p, Line):
            long = math.dist(p.a, p.b)
            n = (p.b[1] - p.a[1]) / long * r, (p.a[0] - p.b[0]) / long * r
            out.append(Line((p.a[0] + n[0], p.a[1] + n[1]), (p.b[0] + n[0], p.b[1] + n[1])))
        elif p.r - r > 1e-4:
            out.append(Arc(p.c, p.r - r, p.start, p.turn))
        first, then = _way(p, 1), _way(q, 0)
        turn = math.remainder(then - first, math.tau)
        if turn * r > 1e-4:
            out.append(Arc(p.b, r, first - math.pi / 2, turn))
    return out


def _clean(loop: Loop) -> Loop:
    """The same without specks, and closed: each piece starts exactly where the last one ends, at most a speck from
    where it did."""
    out = list(loop)
    while len(out) > 3 and (i := next((i for i, p in enumerate(out) if math.dist(p.a, p.b) < SPECK
                                       and not (isinstance(p, Arc) and abs(p.turn) > 1)), None)) is not None:
        out.pop(i)
    for i, p in enumerate(out):
        if math.dist(p.a, out[i - 1].b) > 1e-9:          # CAD leaves out a pocket with the smallest gap in its edge
            out[i] = _from(out[i - 1].b, p)
    return out


def _from(a: Point, p: Line | Arc) -> Line | Arc:
    """The same piece from another start, near its own: to the same end, an arc with the same radius."""
    if isinstance(p, Line):
        return Line(a, p.b)
    half, side = math.dist(a, p.b) / 2, math.copysign(1, p.turn) * (1 if abs(p.turn) <= math.pi else -1)
    up = side * math.sqrt(max(0.0, p.r**2 - half**2)) / (2 * half)
    c = (a[0] + p.b[0]) / 2 - up * (p.b[1] - a[1]), (a[1] + p.b[1]) / 2 + up * (p.b[0] - a[0])
    start = math.atan2(a[1] - c[1], a[0] - c[0])
    turn = math.atan2(p.b[1] - c[1], p.b[0] - c[0]) - start
    return Arc(c, p.r, start, p.turn + math.remainder(turn - p.turn, math.tau))


def _way(p: Line | Arc, share: int) -> float:
    if isinstance(p, Line):
        return math.atan2(p.b[1] - p.a[1], p.b[0] - p.a[0])
    return p.start + share * p.turn + math.copysign(math.pi / 2, p.turn)


# --------------------------------------------------------------------------------------------------- where the ribs go
def triangles(points: list[Point]) -> set[tuple[int, int]]:
    """Which places to join so that they make triangles, none of them needlessly sharp (Delaunay): pairs of numbers."""
    far = 1e4
    p = [*points, (-3 * far, -far), (3 * far, -far), (0.0, 3 * far)]
    n = len(points)
    made = {(n, n + 1, n + 2)}

    def round_it(t: tuple) -> tuple[Point, float]:
        (ax, ay), (bx, by), (cx, cy) = (p[i] for i in t)
        d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by)) or 1e-12
        a, b, c = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy
        o = (a * (by - cy) + b * (cy - ay) + c * (ay - by)) / d, (a * (cx - bx) + b * (ax - cx) + c * (bx - ax)) / d
        return o, math.dist(o, (ax, ay))

    rounds = {t: round_it(t) for t in made}
    for i in range(n):
        bad = [t for t, (o, r) in rounds.items() if math.dist(p[i], o) < r - 1e-9]
        sides = [tuple(sorted(e)) for t in bad for e in itertools.combinations(t, 2)]
        for t in bad:
            del rounds[t]
        for a, b in (e for e in sides if sides.count(e) == 1):
            rounds[(a, b, i)] = round_it((a, b, i))
    return {tuple(sorted(e)) for t in rounds for e in itertools.combinations(t, 2) if max(e) < n}


def _along(rim: list[Point]) -> list[Point]:
    """Places along an outline, its corners among them."""
    out = []
    for a, b in zip(rim, rim[1:] + rim[:1], strict=True):
        n = max(1, math.ceil(math.dist(a, b) / STEP))
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    return out


def ribs(rim: list[Point], anchors: list[Point], room: Room, apart: float) -> list[tuple[Point, Point]]:
    """The middle lines of the ribs: between the holes and other solid places, and from them to the outline. Where the
    plate has nothing for `apart`, ribs meet in between."""
    room.ready()
    spots, border = list(anchors), _along(rim)
    middle = sum(x for x, _ in rim) / len(rim), sum(y for _, y in rim) / len(rim)
    free = [i for i, p in enumerate(border) if min((math.dist(p, c) - r for c, r in room.discs.items()
                                                    if c in room.held), default=1) > 0]
    on_rim: dict[int, int] = {}                          # place: how far along the outline
    xs, ys = ([p[i] for p in rim] for i in (0, 1))
    grid = [(min(xs) + STEP * i, min(ys) + STEP * j) for i in range(1, int((max(xs) - min(xs)) / STEP) + 1)
            for j in range(1, int((max(ys) - min(ys)) / STEP) + 1)]
    grid = [p for p in grid if room.spare(p) > 0]
    for places, reach in (([(border[i], i) for i in free], 0.7 * apart), ([(p, -1) for p in grid], 0.85 * apart)):
        while places:
            far = [min((math.dist(p, q) for q in spots), default=math.dist(p, middle) + apart) for p, _ in places]
            i = max(range(len(places)), key=lambda i: (round(far[i], 6), -i))
            if far[i] <= reach:
                break
            if places[i][1] >= 0:
                on_rim[len(spots)] = places[i][1]
            spots.append(places[i][0])
    order = sorted(on_rim, key=on_rim.get)
    beside = {tuple(sorted(e)) for e in zip(order, order[1:] + order[:1], strict=True)}      # the outer wall does these
    out = []
    for i, j in sorted(triangles(spots)):
        a, b = spots[i], spots[j]
        between = [(a[0] + (b[0] - a[0]) * t / 20, a[1] + (b[1] - a[1]) * t / 20) for t in range(1, 20)]
        if (i, j) not in beside and all(inside(p, rim) for p in between):
            out.append((a, b))
    return out


# ------------------------------------------------------------------------------------------------------ the whole plate
def _groups(shapes: list[tuple[Point, float]], close: float) -> list[Point]:
    """One place for each lot of solid spots with no room for a pocket between them: that of the one in their middle."""
    left, out = list(shapes), []
    while left:
        lot, new = [], [left.pop(0)]
        while new:
            lot += new
            new = [s for s in left if any(math.dist(s[0], q[0]) - s[1] - q[1] < close for q in new)]
            left = [s for s in left if s not in new]
        mid = [sum(c[i] for c, _ in lot) / len(lot) for i in (0, 1)]
        out.append(min((c for c, _ in lot), key=lambda c, mid=mid: math.dist(c, mid)))
    return out


def pockets(rim: list[Point], holes: list[tuple[Point, float]], cuts: list[list[Point]], solid: list[Shape],
            s: Settings) -> list[Loop]:
    """The pockets for a plate with this outline. `holes`: (middle, radius). `cuts`: other openings, by their corners.
    `solid`: what has to stay whole, a (middle, radius) or corners. None come back when there is no room for any."""
    s = replace(s, **{n: getattr(s, n) + SPECK for n in ("rib", "edge", "hole", "seat")})     # for `_clean`
    flat = [x for x in solid if isinstance(x, list)]
    room, spots = Room(rim, [*flat, *cuts]), []
    for c, r in holes:
        room.disc(c, r + s.hole + s.corner)
        spots.append((c, r + s.hole))
    for c, r in (x for x in solid if not isinstance(x, list)):
        room.disc(c, r + s.seat + s.corner)
        spots.append((c, r + s.seat))
    for corners, wall in (*((c, s.hole) for c in cuts), *((c, s.seat) for c in flat)):
        room.loop(corners, wall + s.corner)
        mid = tuple(sum(p[i] for p in corners) / len(corners) for i in (0, 1))
        spots.append((mid, min(math.dist(mid, p) for p in corners) + wall))
    room.held = {_tidy(c) for c, _ in spots}
    openings = [(c, r + s.hole) for c, r in holes]
    openings += [(c, max(math.dist(c, p) for p in corners) + s.hole)
                 for (c, _), corners in zip(spots[len(spots) - len(flat) - len(cuts):], cuts, strict=False)]
    room.loop(rim, s.edge + s.corner)
    middles = [c for c in _groups(spots, 2 * s.corner) if inside(c, rim)]
    for a, b in ribs(rim, middles, room, s.apart):
        room.band(a, b, s.rib / 2 + s.corner)
    tried: list = []
    for _ in range(30):
        found = [_grown(p, s.corner) for p in _sure(room)]
        big, loose = [x for x in found if area(x) > 0], [x for x in found if area(x) < 0]
        # a piece that would fall out, and two pockets that meet in a narrow place: a rib goes there
        out = [(gap(y, x), 0) for x, y in _around(big, loose) if area(x) >= s.least]
        found = [x for x in big if area(x) >= s.least]
        out += [(gap(a, b), 1) for a, b in _thin(found, s)]
        if not out:
            more = [r for r in one_sided(found, openings) if r not in tried]
            if not more:
                return [_clean(x) for x in found]
            tried += more
            for a, b in more:                            # a hole held from one side only: a rib across its open side
                room.band(a, b, s.rib / 2 + s.corner)
        for (d, p, q), across in out:
            m, by = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), s.rib + s.corner + (0 if across else d / 2)
            u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d) if d > 1e-3 else (0.0, 0.0)
            u = (u[1], -u[0]) if across else u
            room.disc(m, s.rib / 2 + s.corner)
            room.band((m[0] - by * u[0], m[1] - by * u[1]), (m[0] + by * u[0], m[1] + by * u[1]),
                      s.rib / 2 + s.corner)
    bad = [x for x, _ in _around(big, loose)]            # still not: leave those out, and the smaller of a thin pair
    found = [x for x in found if not any(x is y for y in bad)]
    while thin := _thin(found, s):
        less = min(thin[0], key=area)
        found = [x for x in found if x is not less]
    return [_clean(x) for x in found]


def _sure(room: Room) -> list[Loop]:
    """Its paths. Two edges can touch so nearly that it can't be told whether they do; everything a hair thicker then
    tells them apart."""
    for _ in range(8):
        try:
            return room.paths()
        except ValueError:
            for of in (room.discs, room.bands):
                for key in of:
                    of[key] += 0.0004
    return room.paths()


def _around(big: list[Loop], loose: list[Loop]) -> list[tuple[Loop, Loop]]:
    """Each piece that nothing holds, with the pocket it is in."""
    return [(x, y) for y in loose for x in big if inside(y[0].a, [tuple(p) for p in dots(x, 0.05).tolist()])]


def _thin(found: list[Loop], s: Settings) -> list[tuple[Loop, Loop]]:
    """Pockets with less than a rib between them."""
    boxes = [box(x) for x in found]
    return [(found[i], found[j]) for i, j in itertools.combinations(range(len(found)), 2)
            if near(boxes[i], boxes[j], s.rib) and gap(found[i], found[j])[0] < s.rib - 1e-4]


# -------------------------------------------------------------------------------------------------- looking at it again
def one_sided(found: list[Loop], openings: list[tuple[Point, float]]) -> list[tuple[Point, Point]]:
    """The holes with nothing on more than OPEN of the way round them, so they hang on one side: each as (its middle,
    the first solid place across the middle of its open side). `openings`: (middle, radius with its wall)."""
    shapes = [(box(x), dots(x, 0.05).tolist()) for x in found]

    def cut(p: Point) -> bool:
        return any(b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3] and inside(p, x) for b, x in shapes)
    out, n = [], 72
    for c, r in openings:
        at = [(c[0] + (r + 0.06) * math.cos(math.tau * i / n), c[1] + (r + 0.06) * math.sin(math.tau * i / n))
              for i in range(n)]
        held = [i for i, p in enumerate(at) if not cut(p)]
        if not held:                                     # `_around` sees to a piece that falls out
            continue
        wide, first = max((((b - a - 1) % n + 1, a) for a, b in zip(held, held[1:] + held[:1], strict=True)))
        if wide <= OPEN * n:
            continue
        way = math.tau * (first + wide / 2) / n
        far = r + 0.06
        while cut((c[0] + far * math.cos(way), c[1] + far * math.sin(way))):
            far += 0.05
        out.append((c, (c[0] + far * math.cos(way), c[1] + far * math.sin(way))))
    return out


def ring(c: Point, r: float) -> Loop:
    return [Arc(c, r, 0.0, math.tau)]


def outline(corners: list[Point]) -> Loop:
    return [Line(a, b) for a, b in zip(corners, corners[1:] + corners[:1], strict=True)]


def measure(found: list[Loop], rim: Loop, holes: list[Loop], solid: list[Loop] = ()) -> dict[str, float]:
    """The thinnest rib, outer wall and wall round a hole, the least distance to what sits on the plate, the sharpest
    corner and the smallest pocket, from the shapes alone. Nothing of a kind: infinite."""
    boxes = [box(x) for x in found]

    def least(others: list[Loop]) -> float:
        return min((gap(x, y)[0] for x in found for y in others), default=math.inf)
    return {"rib": min((gap(found[i], found[j])[0] for i, j in itertools.combinations(range(len(found)), 2)
                        if near(boxes[i], boxes[j], 1.0)), default=math.inf),
            "edge": least([rim]), "hole": least(holes), "seat": least(list(solid)),
            "corner": min((p.r for x in found for p in x if isinstance(p, Arc) and p.turn * area(x) > 0),
                          default=math.inf),
            "least": min((abs(area(x)) for x in found), default=math.inf)}


SETTINGS = Settings(rib=0.1875, edge=0.25, hole=0.1875, corner=0.125, least=0.5, apart=3)   # the lead's, 2026-12-29


def main(argv: list[str]) -> int:
    plate = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    rim = [tuple(p) for p in plate["rim"]]
    holes = [((x, y), r) for x, y, r in plate.get("holes", [])]
    solid = [((s[0], s[1]), s[2]) if isinstance(s[0], (int, float)) else [tuple(p) for p in s]
             for s in plate.get("solid", [])]
    chosen = {n: plate[n] for n in Settings.__dataclass_fields__ if n in plate}
    found = pockets(rim, holes, [], solid, replace(SETTINGS, **chosen))

    def shown(p: Line | Arc) -> dict:
        ends = {"from": [round(v, 4) for v in p.dots(1)[0]], "to": [round(v, 4) for v in p.dots(1)[-1]]}
        return ends if isinstance(p, Line) else ends | {"centre": [round(v, 4) for v in p.c], "radius": round(p.r, 4)}
    walls = measure(found, outline(rim), [ring(*h) for h in holes],
                    [outline(s) if isinstance(s, list) else ring(*s) for s in solid])
    whole = abs(area(outline(rim))) - sum(math.pi * r * r for _, r in holes)
    print(json.dumps({"pockets": [[shown(p) for p in x] for x in found],
                      "thinnest": {n: round(v, 4) for n, v in walls.items() if math.isfinite(v)},
                      "lighter_by_percent": round(100 * sum(abs(area(x)) for x in found) / whole, 1)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
