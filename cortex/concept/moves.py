"""Every move of a rough robot checked for collisions along the whole way, in SolidCraft (roadmap S3).

    uv run python -m cortex.concept.moves check FILE.sc [--move "l3 to l4"]
    uv run python -m cortex.concept.moves compare FILE.sc FILE.sc    (pictures, animations and a page)

FILE.sc is a design made by side_view.py. Its robot file says which moves there are (`moves`), which joints carry each
part (`DRIVES`), which bodies touch on purpose (`CONTACTS`) and which only run close (`close`); its field file names the
game pieces, if there are any (`side_view.pieces`). The file is only read. A soft piece that rollers squeeze: `SQUEEZED`
names the pairs, and `core` draws what is left of the piece at the most it may be squeezed; the rollers have to stay out
of that. `ACCEPTED` names hits the team has decided to live with, {(move, body, body): why}: still a hit, told apart.

How a gap between two checked positions is known to be safe: SolidCraft measures the distance between two solids at
both. If the two can't have moved further than those two distances together, they can't have met in between. Where that
isn't so, the middle is measured too, and so on. So no part is thin enough to be skipped, and the smallest gap printed
is within `FINE` of the true one. A move back is the same path the other way round, so it is checked once.

Pairs that touch on purpose can't be shown to be apart. They are looked at every `RUB` for one going into the other: a
dip shorter than that can slip through.
"""
import argparse
import math
import sys
from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path

from cortex import paths
from cortex.concept import compare, side_view
from cortex.concept.sc_design import MM, Design, Move, inches, joint_key, run

STEP = 4.0            # in: how far anything moves between the first positions looked at; then closer where needed
RUB = 0.25            # in: the same for the pairs meant to touch
RANGE = 1.0           # in: gaps are measured up to this; further apart is "over 1 in"
FAR = RANGE + STEP / 2 + 0.1    # in: measured this far, so nothing within RANGE is missed between two positions
FINE = 0.1            # in: how close the smallest gap is pinned down, and where a collision starts
LEAST = 0.01          # in: two solids that can't be shown to stay further apart than this count as touching
CHUNK, TOUCHES = 24, 150    # positions one SolidCraft process looks at: for all gaps, for the pairs meant to touch
ERROR = 0.002         # in: SolidCraft gave 0.0009 in for two cylinders that just touch
SPECK = 1.0           # mm3: less shared volume than this is touching, not overlapping
Pair = tuple[str, str]


@dataclass(frozen=True)
class Hit:
    """Two solids in each other, or touching without that being meant."""
    a: str
    b: str
    start: float                # where in the move, 0 to 1: the first and last position it was seen at
    end: float
    where: dict[str, float]     # the joints at `start`: inches, or degrees for a turn
    volume: float               # the most seen, cubic inches; 0: only touching
    accepted: str = ""          # why the team lives with it, if it does


@dataclass
class Gap:
    size: float = RANGE         # in; RANGE: nothing came that close
    pair: Pair | None = None
    at: float = 0.0             # where in the move, 0 to 1

    def __str__(self) -> str:
        return f"{self.size:.2f} in, {self.pair[0]} to {self.pair[1]}" if self.pair else f"over {RANGE:g} in"


@dataclass
class Found:
    """One move, checked."""
    name: str
    hits: list[Hit]
    gap: Gap                    # the smallest between parts that move apart, the game pieces carried
    empty: Gap                  # the same without them
    inner: Gap                  # between pieces made to run close
    looks: int                  # positions looked at
    pieces: frozenset[str]      # the game pieces' bodies
    left_out: dict[str, str] = field(default_factory=dict)       # "a and b": why

    @property
    def clear(self) -> bool:
        return not self.hits

    @property
    def clear_empty(self) -> bool:
        return all(self.pieces & {h.a, h.b} for h in self.hits)


DRAWN = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]        # a part that hasn't moved


# --- what is in the design ------------------------------------------------------------------------------------------
@dataclass
class Robot:
    path: Path
    name: str
    module: object
    spots: list[str]
    dims: dict[str, float]
    parts: dict[str, list[str]]         # part: its bodies
    turns: set[str]                     # the joints that turn
    reach: dict[str, float]             # DRIVES' lengths, inches
    fields: dict[str, dict[str, list[str]]]     # spot: the field's parts and their bodies that stand there
    stands: dict[str, list[list[float]]]        # part: where it is in the design as saved, from where it was drawn

    @property
    def field(self):
        return self.module.FIELD

    @property
    def pieces(self) -> dict[str, str]:
        """The game pieces: body, and the part it is in."""
        return side_view.pieces(self.module)

    @property
    def piece(self) -> str:
        """The first of them, for compare.py: it shows one."""
        return next(iter(self.pieces))

    @property
    def squeezed(self) -> list[str]:
        """The pieces that rollers go into on purpose."""
        named = {b for p in getattr(self.module, "SQUEEZED", {}) for b in p}
        return [b for b in self.pieces if b in named]

    @property
    def over(self) -> set[str]:
        return {s for s in self.spots if f"{s}_over" in self.dims}

    @property
    def moves(self) -> list[Move]:
        return self.module.moves(self.spots, self.over)


def read(path: Path) -> Robot:
    path = Path(path)
    spots, _, name = side_view._state(path)
    module = side_view.robot_file(name)
    if not hasattr(module, "moves"):
        raise side_view.Refused(f"{name}.py doesn't say how it moves.")
    long = sorted({r for js in module.DRIVES.values() for r in js.values() if r != 1})
    first = run([("component.list", {})], path)[0]
    if missing := set(side_view.pieces(module).values()) - {c["name"] for c in first["components"]}:
        raise side_view.Refused(f"{path.name} has no {', '.join(sorted(missing))}, so its moves can't be checked.")
    got = run([
        *(("parameters.add", {"name": f"reach_{i}", "expression": f"({r}) / (1 in)", "unit": ""})
          for i, r in enumerate(long)),
        ("parameters.list", {"filter": "user"}), ("joint.list", {"quiet": True}),
        *(c for s in spots for c in (side_view._turn(s), ("component.list", {})))], path)
    listed, jointed, *turned = got[len(long):]
    dims = inches(listed)
    trees = dict(zip(spots, turned[1::2], strict=True))
    parts = {c["name"].removesuffix(":1"): c for c in first["components"][0]["children"]}

    def bodies(tree: dict, field: bool) -> dict[str, list[str]]:
        has = {c["id"]: c["bodies"] for c in tree["components"]}
        return {n: has[c["component"]] for n, c in parts.items() if (n in module.FIELD.PARTS) == field}

    carried = {j["b"] for j in jointed["joints"]}
    if odd := [n for n, c in parts.items() if (c["id"] in carried) != bool(module.DRIVES.get(n))]:
        raise side_view.Refused(f"{path.name}: DRIVES in {name}.py doesn't say what carries {', '.join(odd)}.")
    return Robot(path, name, module, spots, dims, bodies(first, False),
                 {j for js in module.DRIVES.values() for j, r in js.items() if r != 1},
                 {r: dims[f"reach_{i}"] for i, r in enumerate(long)}, {s: bodies(t, True) for s, t in trees.items()},
                 {n: [list(row) for row in zip(*c["transform"], strict=True)] for n, c in parts.items()})


def study(move: Move, name: str = "") -> tuple[str, dict]:
    """The move as a SolidCraft motion study, its points one step apart, following the dimensions."""
    keys = [{**joint_key(j), "points": [[i, p[j]] for i, p in enumerate(move.points)]} for j in move.points[0]]
    return "motion.study", {"name": name or move.name, "steps": len(move.points) - 1, "keys": keys}


def _left(robot: Robot, spot: str) -> list[tuple[str, dict]]:
    """The game piece left at a spot."""
    d = Design(robot.dims)
    robot.field.leave(d, f"{robot.piece} left", *robot.module.left(spot))
    d.part("Left", [f"{robot.piece} left"])
    return d.todo


def _cores(robot: Robot) -> list[tuple[str, dict]]:
    """What is left of each squeezed piece, put into the piece's own part so that it goes along. It is drawn where the
    piece was drawn, and the part may stand somewhere else by now: then the core goes there first."""
    d = Design(robot.dims)
    for body in robot.squeezed:
        part = robot.pieces[body]
        robot.module.core(d, f"{body} core")
        if (there := robot.stands[part]) != DRAWN:
            d.add("solid.move", bodies=[f"{body} core"], matrix=there, tolerance=1e-6, name=f"{body} core placed")
        d.add("component.move_bodies", bodies=[f"{body} core"], component=part)
    return d.todo


# --- the paths ------------------------------------------------------------------------------------------------------
Point = dict[str, float]            # every joint, inches or degrees


def numbers(robot: Robot, moves: list[Move]) -> list[list[Point]]:
    """Every move's points, worked out by SolidCraft."""
    texts = sorted({(j in robot.turns, v) for m in moves for p in m.points for j, v in p.items()})
    ask = [("parameters.add", {"name": f"point_{i}", "expression": f"({v}) / ({'1 deg' if turn else '1 in'})",
                               "unit": ""}) for i, (turn, v) in enumerate(texts)]
    dims = inches(run([*ask, ("parameters.list", {"filter": "user"})], robot.path)[-1])
    value = {v: dims[f"point_{i}"] for i, v in enumerate(texts)}
    return [[{j: value[(j in robot.turns, v)] for j, v in p.items()} for p in m.points] for m in moves]


def _along(p: Point, a: Point, b: Point) -> float | None:
    """How far p is from a to b, 0 to 1, if it is on the way."""
    j = max(a, key=lambda j: abs(b[j] - a[j]))
    if a[j] == b[j]:
        return None
    t = (p[j] - a[j]) / (b[j] - a[j])
    on = all(abs(a[k] + (b[k] - a[k]) * t - p[k]) < 1e-6 for k in a)
    return t if on and -1e-9 <= t <= 1 + 1e-9 else None


def _split(paths: list[list[Point]]) -> tuple[list[tuple[Point, Point]], list[list[tuple[int, float, float]]]]:
    """The stretches the paths are made of, each once however many paths run over it; and per path its stretches in
    order, each with where in the path (0 to 1) its own start and end are."""
    stops = [p for path in paths for p in path]
    stretches, index, made = [], {}, []
    for path in paths:
        legs, out = len(path) - 1, []
        for i, (a, b) in enumerate(zip(path, path[1:])):
            cuts = sorted({round(t, 9) for p in stops if (t := _along(p, a, b)) is not None} | {0.0, 1.0})
            for t0, t1 in zip(cuts, cuts[1:]):
                ends = [{j: a[j] + (b[j] - a[j]) * t for j in a} for t in (t0, t1)]
                key = [tuple(round(v, 6) for v in e.values()) for e in ends]
                where = ((i + t0) / legs, (i + t1) / legs)
                if (key[1], key[0]) in index:
                    out.append((index[key[1], key[0]], where[1], where[0]))
                else:
                    if (key[0], key[1]) not in index:
                        index[key[0], key[1]] = len(stretches)
                        stretches.append((ends[0], ends[1]))
                    out.append((index[key[0], key[1]], *where))
        made.append(out)
    return stretches, made


# --- looking along them ---------------------------------------------------------------------------------------------
class _Check:
    """Moves that leave the same things out, and how far apart every pair was at each position looked at. All their
    stretches are in one motion study: stretch k runs from step 2k to 2k + 1, and a position is a step."""

    def __init__(self, robot: Robot, moves: list[Move], paths: list[list[Point]]):
        self.robot, self.moves = robot, moves
        self.stretches, self.made = _split(paths)
        left, skipped = moves[0].left, moves[0].skip
        place = moves[0].place
        self.cores = {body: f"{body} core" for body in robot.squeezed}
        self.pieces = frozenset({*robot.pieces, *self.cores.values()})
        self.extra = ((_cores(robot) if self.cores else []) + ([side_view._turn(place)] if place else [])
                      + (_left(robot, left) if left else []))
        parts = {**robot.parts, **robot.fields[place or robot.spots[0]],
                 **({"Left": [f"{robot.piece} left"]} if left else {})}
        self.drives = {p: robot.module.DRIVES.get(p, {}) for p in parts}
        skip = {frozenset(p) for p in skipped}
        contacts = {frozenset(p): why for p, why in robot.module.CONTACTS.items()}
        squeezed = {frozenset(p): why for p, why in getattr(robot.module, "SQUEEZED", {}).items()}
        gone = set(getattr(robot.module, "gone", lambda spot: robot.pieces)(left)) if left else set()
        self.accepted = {(m, frozenset((a, b))): why
                         for (m, a, b), why in getattr(robot.module, "ACCEPTED", {}).items()}
        self.left_out = {f"{a} and {b}": why for (a, b), why in skipped.items()}
        self.part, self.pairs, self.contacts = {}, [], []
        for a, b in combinations(parts, 2):
            if a in robot.field.PARTS and b in robot.field.PARTS:
                continue
            for x in parts[a]:
                for y in parts[b]:
                    if frozenset((a, b)) in skip or gone & {x, y}:
                        continue
                    self.part[x], self.part[y] = a, b
                    if why := squeezed.get(frozenset((x, y))):
                        self.left_out[f"{x} and {y}"] = f"{why}, but never as deep as its core"
                        pair = self.cores.get(x, x), self.cores.get(y, y)
                        self.part[pair[0]], self.part[pair[1]] = a, b
                        self.pairs.append(pair)
                    elif why := contacts.get(frozenset((x, y))):
                        self.contacts.append((x, y))
                        self.left_out[f"{x} and {y}"] = why
                    else:
                        self.pairs.append((x, y))
        self.gaps: dict[Pair, dict[float, float]] = defaultdict(dict)      # below 0: they share that many mm3
        self.shared: dict[Pair, dict[float, float]] = defaultdict(dict)    # the pairs meant to touch: mm3
        self.unsure: dict[float, list[Pair]] = {}                          # of those, to be asked another way

    # --- how far things go
    def joints(self, t: float) -> Point:
        a, b = self.stretches[int(t) // 2]
        return {j: a[j] + (b[j] - a[j]) * (t - int(t) // 2 * 2) for j in a}

    def travel(self, pair: Pair, t0: float, t1: float) -> float:
        """The furthest any point of one body can have gone, seen from the other, between two positions of a stretch."""
        a, b = self.joints(t0), self.joints(t1)
        ja, jb = (self.drives[self.part[x]] for x in pair)
        total = 0.0
        for mine, other in ((ja, jb), (jb, ja)):
            names = list(mine)
            for i, j in enumerate(names):
                if j in other:                              # a joint under both carries them together
                    continue
                if mine[j] == 1:
                    total += abs(b[j] - a[j])
                else:                                       # and whatever has slid out past the turn swings wider
                    out = sum(max(abs(a[k]), abs(b[k])) for k in names[i + 1:] if mine[k] == 1)
                    total += math.radians(abs(b[j] - a[j])) * (self.robot.reach[mine[j]] + out)
        return total

    # --- measuring
    def look(self, at: dict[float, list[Pair]], touching: bool = False):
        """Measure these pairs at these positions; `touching`: they are contacts, look for one going into the other."""
        self._look(at, "touch" if touching else "gap", TOUCHES if touching else CHUNK)
        if again := dict(self.unsure):
            self.unsure.clear()
            self._look(again, "overlap", TOUCHES)

    def _look(self, at: dict[float, list[Pair]], how: str, size: int):
        ts = sorted(at)
        jobs = [{t: at[t] for t in ts[i:i + size]} for i in range(0, len(ts), size)]
        with ThreadPoolExecutor(2) as pool:
            for replies in pool.map(lambda job: self._run(job, how), jobs):
                self._keep(at, replies)

    def _run(self, at: dict[float, list[Pair]], how: str) -> list[tuple[str, float, dict]]:
        points = [p for s in self.stretches for p in s]
        size = {j: 1 if j in self.robot.turns else MM for j in points[0]}
        keys = [{**joint_key(j), "points": [[i, p[j] * size[j]] for i, p in enumerate(points)]} for j in points[0]]
        todo = [*self.extra, ("motion.study", {"name": "check", "steps": len(points) - 1, "keys": keys})]
        reads = []
        for t in sorted(at):
            todo.append(("motion.play", {"study": "check", "step": t, "quiet": True}))
            reads.append(("play", t))
            if at[t] and how != "overlap":
                todo.append(("inspect.clearance", {"pairs": [list(p) for p in at[t]], "min_volume": SPECK,
                                                   "clearance": (FAR if how == "gap" else 0) * MM}))
                reads.append((how, t))
            for a, b in at[t] if how == "overlap" else ():
                todo.append(("inspect.interference", {"bodies": [a], "against": [b]}))
                reads.append((how, t))
        got = run(todo, self.robot.path)[len(self.extra):]
        if got[0].get("warnings"):
            raise RuntimeError(f"{self.moves[0].name}: a joint can't go that far: {got[0]['warnings']}")
        return [(kind, t, r) for (kind, t), r in zip(reads, got[1:], strict=True)]

    def _keep(self, at: dict[float, list[Pair]], replies: list[tuple[str, float, dict]]):
        for kind, t, r in replies:
            if kind == "play":
                self._reached(t, r)
            elif kind == "touch" and not r["truncated"]:
                # not `inspect.interference` for all: it can take minutes over a tube 0.01 in off a plate
                if r["unchecked"]:
                    self.unsure[t] = [(n["a"], n["b"]) for n in r["unchecked"]]
                self._share(t, r["overlaps"])
            elif r.get("truncated") or [n for n in r["unchecked"] if kind != "gap" or n.get("distance_mm") is None]:
                raise RuntimeError(f"{self.moves[0].name}: SolidCraft could not measure {r['unchecked'][:3]}")
            elif kind == "gap":
                for p in at[t]:
                    self.gaps[p][t] = FAR
                for n in r["near"] + r["unchecked"]:        # unchecked: it has the distance, not the overlap
                    self.gaps[self._pair(n)][t] = max(0.0, n["distance_mm"] / MM)
                for n in r["overlaps"]:
                    self.gaps[self._pair(n)][t] = -n["volume_mm3"]
            else:
                self._share(t, r["interferences"])

    def _share(self, t: float, found: list[dict]):
        for n in found:
            if n["volume_mm3"] > SPECK:
                self.shared[tuple(sorted((n["a"], n["b"])))][t] = n["volume_mm3"]

    def _pair(self, n: dict) -> Pair:
        return (n["a"], n["b"]) if (n["a"], n["b"]) in self.gaps else (n["b"], n["a"])

    def _reached(self, t: float, played: dict):
        """The joints are where the move wants them: a joint at its limit only stops, without a word."""
        want = self.joints(t)
        if played["stopped_by_loop"] or played["stopped_by_contact"] or played["conflicts"]:
            raise RuntimeError(f"{self.moves[0].name}: the joints stopped at step {t}")
        got = sorted(v["value"] / (MM if v["unit"] == "mm" else 1) for j in played["values"] for v in j["values"])
        if any(abs(g - w) > 1e-4 for g, w in zip(got, sorted(want.values()), strict=True)):
            raise RuntimeError(f"{self.moves[0].name}: the joints are at {got}, not {want}, at step {t}")

    # --- working it out
    def inner(self, p: Pair) -> bool:
        """Two pieces made to run close: the gap is drawn in, the same all the way, and says nothing of the move."""
        return self.robot.module.close(*p)

    def seen(self, k: int) -> dict[Pair, list[tuple[float, float]]]:
        """Every pair's gaps along stretch k, in order."""
        return {p: sorted((t, g) for t, g in s.items() if 2 * k <= t <= 2 * k + 1) for p, s in self.gaps.items()}

    def least(self, ks: list[int], piece: bool = True, inner: bool = False) -> Gap:
        """The smallest gap along these stretches between bodies that move apart: those made to run close, or everything
        else."""
        out = Gap()
        for k in ks:
            for p, seen in self.seen(k).items():
                if (self.inner(p) != inner or (not piece and self.pieces & set(p)) or set(p) & {*self.cores.values()}
                        or not self.travel(p, 2 * k, 2 * k + 1)):
                    continue
                t, g = min(seen, key=lambda s: s[1])
                if g < out.size:
                    out = Gap(max(0.0, g), p, t)
        return out

    def open(self) -> dict[float, list[Pair]]:
        """Where to look next: the middle of every stretch in which a pair could have met, or come closer than the
        smallest gap known."""
        out = defaultdict(list)
        for k in range(len(self.stretches)):
            best, bare = self.least([k]).size, self.least([k], piece=False).size
            for p, seen in self.seen(k).items():
                own = self.inner(p) or set(p) & {*self.cores.values()}      # its gap says nothing of the move
                small = 0.0 if own else (best if self.pieces & set(p) else bare) - FINE
                for (t0, g0), (t1, g1) in zip(seen, seen[1:]):
                    far = self.travel(p, t0, t1)
                    if not far:                                     # they stay as they are to each other
                        continue
                    nearest = (g0 + g1 - far) / 2 - ERROR
                    if min(g0, g1) <= 0:
                        more = max(g0, g1) > 0 and far > FINE       # where the collision starts or ends
                    else:
                        more = far > LEAST if nearest <= 0 else nearest <= small
                    if more:
                        out[(t0 + t1) / 2].append(p)
        return out

    def result(self) -> list[Found]:
        first, touching = defaultdict(list), defaultdict(list)
        for k in range(len(self.stretches)):
            far = {p: self.travel(p, 2 * k, 2 * k + 1) for p in self.pairs + self.contacts}
            for where, pairs, step in ((first, self.pairs, STEP), (touching, self.contacts, RUB)):
                n = max(1, math.ceil(max((far[p] for p in pairs), default=0) / step))
                for i in range(n + 1):
                    # two that stay as they are to each other along a stretch are looked at once
                    where[2 * k + i / n] = [p for p in pairs if far[p] or i == 0]
        self.look(first)
        self.look({t: pairs for t, pairs in touching.items() if pairs}, touching=True)
        while todo := self.open():
            self.look(todo)
        return [self._found(m, made) for m, made in zip(self.moves, self.made, strict=True)]

    def _found(self, move: Move, made: list[tuple[int, float, float]]) -> Found:
        span = {k: (a, b) for k, a, b in made}

        def where(t: float) -> float:
            a, b = span[int(t) // 2]
            return a + (b - a) * (t - int(t) // 2 * 2)

        met = defaultdict(dict)                             # pair: {position: mm3 shared}
        for p, seen in self.gaps.items():
            met[p] |= {t: max(0.0, -g) for t, g in seen.items() if g <= LEAST and int(t) // 2 in span}
        for p, seen in self.shared.items():
            met[p] |= {t: v for t, v in seen.items() if int(t) // 2 in span}
        hits, quiet = [], getattr(self.robot.module, "QUIET", ())
        for p, seen in met.items():
            if seen:
                first = min(seen, key=where)
                hits.append(Hit(*p, where(first), max(map(where, seen)),
                                {j: v for j, v in self.joints(first).items() if j not in quiet},
                                max(seen.values()) / MM ** 3, self.accepted.get((move.name, frozenset(p)), "")))
        gaps = [self.least(list(span)), self.least(list(span), piece=False), self.least(list(span), inner=True)]
        for g in gaps:
            g.at = where(g.at) if g.pair else 0.0
        looks = len({t for seen in self.gaps.values() for t in seen if int(t) // 2 in span})
        return Found(move.name, sorted(hits, key=lambda h: h.start), *gaps, looks, self.pieces,
                     self.left_out)


def check(path: Path | Robot, only: str = "", moves: list[Move] | None = None,
          tell: Callable[[str], None] = lambda text: None) -> list[Found]:
    """Every move of a design, or the one called `only`, or these `moves`. `tell` hears how far it is."""
    robot = path if isinstance(path, Robot) else read(path)
    todo = [m for m in (robot.moves if moves is None else moves) if only in ("", m.name)]
    if not todo:
        raise side_view.Refused(f"There is no move {only!r} (have: {', '.join(m.name for m in robot.moves)}).")
    groups = defaultdict(list)
    for m, path in zip(todo, numbers(robot, todo), strict=True):
        groups[m.left, m.place, frozenset(m.skip)].append((m, path))
    found = {}
    tell(f"{len(todo)} moves to look at, all the way: minutes, not seconds.")
    for group in groups.values():
        for f in _Check(robot, *map(list, zip(*group, strict=True))).result():
            found[f.name] = f
        tell(f"{len(found)} of {len(todo)} done: " + ", ".join(f"{m.name} {'clear' if found[m.name].clear else 'HITS'}"
                                                               for m, _ in group))
    return [found[m.name] for m in todo]


# --- telling --------------------------------------------------------------------------------------------------------
def say(h: Hit) -> str:
    at = ", ".join(f"{j.lower()} {v:.1f}" for j, v in h.where.items())
    how = f"goes into (up to {h.volume:.{2 if h.volume >= 0.01 else 4}f} cu in)" if h.volume else "touches"
    return (f"{h.a} {how} {h.b}, from {h.start:.0%} to {h.end:.0%} of the way (first at {at})"
            + (f". ACCEPTED by the team: {h.accepted}" if h.accepted else ""))


def lines(found: list[Found]) -> list[str]:
    out = []
    for f in found:
        named = sorted(p.lower() for p in f.pieces if not p.endswith(" core"))
        piece = " and ".join(named) if len(named) < 3 else "game pieces"
        verdict = "clear" if f.clear else "HITS" + (f" (clear without the {piece})" if f.clear_empty else "")
        out.append(f"{f.name}: {verdict}. Smallest gap {f.gap}" + (f"; without the {piece} {f.empty}"
                   if f.gap.pair and f.pieces & {*f.gap.pair} else ""))
        out += [f"    {say(h)}" for h in f.hits]
    inner = min((f.inner for f in found), key=lambda g: g.size)
    out.append(f"Between pieces made to run close to each other: {inner}")
    why = {}
    for f in found:
        why |= f.left_out
    return out + ["Left out, because they are meant to touch (still checked for one going into the other) or are for a "
                  "prototype:"] + [f"    {pair}: {w}" for pair, w in why.items()]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="moves", description="A rough robot's moves, checked for collisions all the way")
    sub = p.add_subparsers(dest="do", required=True)
    c = sub.add_parser("check", help="every move, or one")
    c.add_argument("file", type=Path)
    c.add_argument("--move", default="")
    k = sub.add_parser("compare", help="pictures, animations and a table of robots side by side")
    k.add_argument("file", type=Path, nargs="+")
    k.add_argument("--out", type=Path, default=paths.WORK / ".cache" / "moves")
    a = p.parse_args(argv)
    try:
        if a.do == "compare":
            robots = [read(f) for f in a.file]
            print(compare.page(robots, [check(r) for r in robots], a.out))
            return 0
        found = check(a.file, a.move, tell=lambda text: print(text, flush=True))
        print()
        print("\n".join(lines(found)))
        return 0 if all(f.clear for f in found) else 1
    except side_view.Refused as e:
        print(e)
        return 2


if __name__ == "__main__":
    sys.exit(main())
