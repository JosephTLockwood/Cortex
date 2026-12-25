"""What holds each size of a rough robot back, and better sets of sizes to choose from (docs/plan.md, step 8).

    python -m cortex.concept.tune --game <id> --idea <name> [--size NAME ...] [--design FILE.sc] [--search]

    case = tune.read(path, game)
    found = tune.table(case)            `found.rows`: a `Row` for each size with a range
    print("\\n".join(tune.lines(found)))
    picks = tune.search(case)           from a script under `if __name__ == "__main__":`, it starts processes
    tune.prove(case, design, picks)     SolidCraft looks at each; one that isn't clear doesn't count (`pick.counts`)
    print("\\n".join(tune.pick_lines(case, picks)))

One size at a time goes from where it is towards both ends of its range, every other size as drawn, until something
stops it: a limit of the idea (goals.py), a rule of the drawing, or two bodies that meet or come too close (flat.py).
The table says what that is, how much room is left, and which goals get better on the way. A CHOOSE or TEST size may go
there; a MEASURE size is a fact, and the robot has to stand its whole range.

If something is wrong as drawn already, a size stops where that gets worse or something new goes wrong, and `mends` is
the nearest value that puts everything right, if one size can.

What can't be known is named, never called fine: measures flat.py doesn't take, and robots it can't read completely.
Those are judged by their formulas and rules only. With their design (--design, made by side_view.py) SolidCraft looks
at the positions where a size would stop. Nobody looks at their moves here.

The search changes all the CHOOSE and TEST sizes together. It gives a few sets to choose from, never one score: each
puts another goal first and keeps the others about as good as drawn, or good enough. A set that breaks a limit or hits
something never beats one that doesn't. Facts stay as drawn; a set says if it stops working at an end of a fact's range.
"""
import argparse
import math
import os
import shutil
import sys
import tempfile
import time
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from itertools import combinations
from pathlib import Path

import numpy as np

from cortex.concept import flat, goals, moves, pack, side_view
from cortex.concept.sizes import ANGLE, PLAIN

LOOKS = 40              # steps along a range: something thinner than one of them can be missed
FINER = 8               # times the step in which something stops is halved
MANY = 8                # pairs that are too close as drawn: no more than this are named
RARELY = 0.1            # a gap that changes in no more than this share of the sizes tried is drawn like that
SAME = 1e-6
WORTH = 0.01            # a goal that gets better by less than this share of what is good enough isn't told
# the search
ALL = "all goals"
TRIES = 4000            # at most, for one start
STALLED, GAIN = 12, 0.01        # it stops when this many turns gave less than this share of what is good enough
SLACK = 0.01            # "no worse than as drawn" may be this share worse
NOT_ALLOWED, WORST = 1e6, 50
LOOKING = 0.7           # of the time there is, for the search itself; the rest is for putting sizes back (`_fewer`)
CUT_OFF = "better sets of sizes: the search ran out of time, so there may be better ones. --minutes gives it more"
BLIND = "any collision"
Sets = dict[str, np.ndarray]
Two = tuple[str, str]                   # bodies, in alphabetical order


@dataclass
class Case:
    """An idea ready to be judged at many sets of sizes."""
    plan: goals.Plan
    idea: side_view.Idea
    robot: flat.Robot
    now: dict[str, float]           # every size as drawn
    near: float                     # in: gaps are measured up to this
    path: Path
    game: str
    # pairs that come closer in a move than we want as drawn: the move, and how close
    tight: dict[Two, tuple[str, float]] = field(default_factory=dict)
    fixed: dict[Two, tuple[str, float]] = field(default_factory=dict)       # the ones the sizes don't change
    stuck: dict[str, float] = field(default_factory=dict)       # limits that aren't kept, and no size gets any closer
    # two that are meant to touch, by move, and how deep they are in each other as drawn
    touches: dict[tuple[str, str, str], float] = field(default_factory=dict)

    def text(self, name: str, value: float) -> str:
        """A size as the drawing takes it."""
        return f"{value:.4f} {'deg' if self.robot.sizes.kinds[name] == ANGLE else 'in'}"


def _load(path: Path, game: str) -> Case:
    plan, idea = goals.read(path, game)
    robot = flat.read(side_view.load(path, game))
    now = {n: float(v) for n, v in robot.sizes.work().items()}
    need = max((float(goals.formula(i.least or "0", now) + goals.formula(i.room, now)) for i in plan.limits
                if i.measure == "gap"), default=0.0)
    case, close = Case(plan, idea, robot, now, need + 0.001, path, game), robot.close
    robot.close = lambda a, b: close(a, b) or tuple(sorted((a, b))) in case.fixed
    return case


def read(path: Path, game: str, tell: Callable[[str], None] = lambda text: None) -> Case:
    """`tell`: gets a line before something that can take minutes."""
    case = _load(path, game)
    _as_drawn(case, tell)
    return case


def one_by_one(case: Case, names: list[str], values: np.ndarray) -> Sets:
    """Set k has size `names[k]` at `values[k]`, and the rest as drawn."""
    return {n: np.where(np.array(names) == n, values, case.now[n]) for n in dict.fromkeys(names)}


@dataclass
class Judged:
    """Many sets of sizes: each goal's value, what is left of each limit beyond its room, and flat.py's answer. A goal
    or limit nobody could measure isn't in them."""
    values: Sets
    left: Sets
    found: flat.Found
    refused: Sets                   # by the drawing's rules: in which sets
    hits: dict[tuple[str, str, str], np.ndarray]    # how deep; meant touches too, if they are deeper than as drawn


def judge(case: Case, sets: Sets, every: bool = False) -> Judged:
    found = flat.check(case.robot, sets, case.near, every)
    n, whole = len(found.stage), found.stage > flat.REFUSED if every else found.stage == flat.CLEAR
    items = goals.judge(case.plan, found.sizes, _measures(case, found, whole))
    values, left = ({j.item.name: np.broadcast_to(getattr(j, k), n) for j in items
                     if j.value is not None and isinstance(j.item, kind)}
                    for k, kind in (("value", goals.Goal), ("left", goals.Limit)))
    hits = {w: h.depth for w, h in found.hits.items()}
    for w, h in found.touches.items():                              # a little is fine for flat.py, not for moves.py
        deeper = np.where(h.depth > case.touches.get(w, 0) + SAME, h.depth, 0)
        hits[w] = np.maximum(hits.get(w, 0), deeper)
    return Judged(values, left, found, {w: v for w, v in found.refused.items() if w not in found.unread}, hits)


def _measures(case: Case, found: flat.Found, whole: np.ndarray) -> dict:
    """What flat.py measured of what the goals and limits ask for; nan for a set that it stopped at before the end
    (`whole`: the others). Of a robot it can't read, nothing."""
    out = {}
    for name, at in case.plan.asks if not found.unread else ():
        if name == "gap" and not at:
            out[name, at] = found.gap
        elif name in ("top", "out", "floor"):
            seen = [found.by_spot.get(s, {}).get(name, np.nan) for s in at] if at else [getattr(found, name)]
            out[name, at] = (np.fmin if name == "floor" else np.fmax).reduce(seen)
    return {k: np.where(whole, v, np.nan) for k, v in out.items()}


# --- which two come closest ------------------------------------------------------------------------------------------
def _pairs(robot: flat.Robot) -> list[Two]:
    drawn = sum([robot.commands, *robot.left.values(), *robot.cores.values()], [])
    bodies = {p.get("body_name") or p.get("name") for c, p in drawn if c in flat.KEYS} - {None}
    return list(combinations(sorted(bodies), 2))


def _nearest(case: Case, sets: Sets, pairs: list[Two], only: str = "") -> list[tuple[str, Two, float]]:
    """Of these pairs, for each set: the move and the pair that come closest, and how close. flat.py only gives the
    distance. So of one set half of the pairs is left out, as accepted ones are, again and again; then every set with
    the same answer is done too. `only`: just this move."""
    def gap(move: str, some: list[Two], which: list[int]) -> np.ndarray:
        others = {(move, *p): "" for p in set(_pairs(case.robot)) - set(some)}
        robot = replace(case.robot, moves=[m for m in case.robot.moves if m.name == move], unread=[], notes=[],
                        accepted=case.robot.accepted | others)
        return flat.check(robot, {n: v[which] for n, v in sets.items()}, far).gap

    far = case.near + 2 * flat.FINE         # cut off sooner, a pair that isn't close could pass for the closest
    names, found = [m.name for m in case.robot.moves if only in ("", m.name)], {}
    todo = list(range(len(next(iter(sets.values())))))
    by_move = np.array([gap(m, pairs, todo) for m in names])
    least = by_move.min(0)
    while todo:
        k, some = todo[0], pairs
        move = names[int(by_move[:, k].argmin())]
        while len(some) > 1:
            half = some[:len(some) // 2]
            some = half if gap(move, half, [k])[0] <= least[k] + flat.FINE + SAME else some[len(half):]
        for i, g in zip(todo, gap(move, some, todo), strict=True):
            if i == k or g <= least[i] + flat.FINE + SAME:
                found[i] = move, some[0], float(least[i])
        todo = [i for i in todo if i not in found]
    return [found[i] for i in range(len(found))]


def _as_drawn(case: Case, tell: Callable[[str], None] = lambda text: None):
    """Fills in `case.tight`, `case.fixed` and `case.stuck`: what is wrong as drawn, and which of it (almost) no size
    changes. That is how it is drawn, as a plate along its post is; it can't stop a size, but it is told."""
    drawn = judge(case, {}, every=True)
    case.touches = {w: float(h.depth[0]) for w, h in drawn.found.touches.items()}
    ours = [r for r in case.plan.ranges.values() if not r.held and case.robot.sizes.kinds[r.name] != PLAIN]
    if not ours or all(left[0] >= -SAME for left in drawn.left.values()):
        return
    tell("a limit isn't kept as drawn, so first: which sizes change that? With many bodies this takes minutes. "
         f"Not kept: {'; '.join(_asked(i) for i in case.plan.limits if drawn.left.get(i.name, [0])[0] < -SAME)}")
    others = one_by_one(case, [r.name for r in ours for _ in range(5)],
                        np.concatenate([np.linspace(r.low, r.high, 5) for r in ours]))
    near = {i.name: float(goals.formula(i.least or "0", case.now) + goals.formula(i.room, case.now))
            for i in case.plan.limits if i.measure == "gap"}
    tried = judge(case, others, every=not drawn.found.clear[0]).left
    case.stuck = {n: float(left[0]) for n, left in drawn.left.items()
                  if n not in near and left[0] < -SAME and np.nanmax(tried[n], initial=-np.inf) <= left[0] + SAME}
    if any(drawn.left[n][0] < -SAME for n in near if n in drawn.left) and drawn.found.clear[0]:
        _tight(case, max(near.values()), ours, others)


def _tight(case: Case, need: float, ours: list[goals.Range], others: Sets):
    """The pairs that come closer than `need` in a move."""
    fine = flat.check(case.robot, others, 0).stage > flat.POSITION              # else flat.py stops before the moves
    others, drawn = {n: v[fine] for n, v in others.items()}, {ours[0].name: np.array([case.now[ours[0].name]])}
    pairs = _pairs(case.robot)
    while len(case.tight) + len(case.fixed) < MANY:
        move, pair, gap = _nearest(case, drawn, [p for p in pairs if p not in case.tight])[0]
        if gap >= need - SAME:
            return
        changed = [abs(g - gap) > flat.FINE + SAME for *_, g in _nearest(case, others, [pair], move)]
        if np.mean(changed) > RARELY:
            case.tight[pair] = move, gap
            continue
        case.fixed[pair] = move, gap


# --- the table ------------------------------------------------------------------------------------------------------
@dataclass
class Stop:
    at: float                       # the last value that is still fine
    why: str = ""                   # what stops it there; "": nothing before the end of its range


@dataclass
class Help:
    goal: goals.Goal
    at: float                       # the size's value, between its stops, where the goal is best
    value: float                    # the goal there

    def __str__(self) -> str:
        return f"{self.goal.what}: {self.value:.2f} {self.goal.unit}"


@dataclass
class Row:
    range: goals.Range
    unit: str
    now: float
    low: Stop
    high: Stop
    helps: list[Help] = field(default_factory=list)
    mends: float | None = None

    @property
    def room(self) -> tuple[float, float]:
        """How far it can go down and up."""
        return self.now - self.low.at, self.high.at - self.now


@dataclass
class Table:
    rows: list[Row]
    held: dict[str, str]            # sizes that aren't moved: why
    goals: list[goals.Judged]       # as drawn
    wrong: list[str]                # what isn't kept as drawn
    unknown: list[str]              # what nobody looked at, for any of the rows


class _Lines:
    """Every size moved by itself. `ok`: nothing is worse than as drawn, and nothing new is wrong."""

    def __init__(self, case: Case):
        self.case = case
        self.drawn = judge(case, {}, every=True)
        self.hits = {w for w, deep in self.drawn.hits.items() if deep[0]}
        self.right = not self.hits and not self.drawn.refused and all(
            left[0] >= case.stuck.get(n, 0) - SAME for n, left in self.drawn.left.items())
        self.every = bool(self.hits or self.drawn.refused)          # else a set may stop at its first fault

    def look(self, names: list[str], values: np.ndarray) -> tuple[Judged, np.ndarray, np.ndarray]:
        """`one_by_one`, judged; also which are ok, and which are right in every way."""
        j = judge(self.case, one_by_one(self.case, names, values), self.every)
        ok, right = np.ones((2, len(values)), bool)
        for name, left in j.left.items():
            ok &= left >= min(0, self.drawn.left[name][0]) - SAME
            right &= left >= self.case.stuck.get(name, 0) - SAME
        for name, bad in j.refused.items():
            ok &= ~bad | (name in self.drawn.refused)
            right &= ~bad
        for name, deep in j.hits.items():
            ok &= (deep == 0) | (name in self.hits)
            right &= deep == 0
        return j, ok, right

    def why(self, j: Judged, sets: Sets) -> list[str]:
        """For each set, what is wrong with it that wasn't as drawn."""
        out, close = [], {}
        for k in range(len(j.found.stage)):
            rules = [w for w, bad in j.refused.items() if bad[k] and w not in self.drawn.refused]
            hits = [(deep[k], w) for w, deep in j.hits.items() if deep[k] and w not in self.hits]
            worst = min(j.left, key=lambda n: j.left[n][k] - min(0, self.drawn.left[n][0]), default="")
            limit = next((i for i in self.case.plan.limits if i.name == worst), None)
            if not rules and not hits and limit and limit.measure == "gap":
                close[k] = limit
            out.append(rules[0] if rules else _met(max(hits)[1]) if hits else _asked(limit))
        if close:
            at, tight = list(close), self.case.tight
            sets = {n: v[at] for n, v in sets.items()}
            near = _nearest(self.case, sets, [p for p in _pairs(self.case.robot) if p not in tight])
            for pair, (_, was) in tight.items():                    # one of those too close as drawn, and closer now?
                again = _nearest(self.case, sets, [pair])
                near = [a if a[2] < min(was - SAME, n[2]) else n for a, n in zip(again, near, strict=True)]
            for k, (move, pair, _) in zip(at, near, strict=True):
                out[k] = _near(move, pair, close[k])
        return out


def _met(hit: tuple[str, str, str]) -> str:
    return "{1} meets {2} ({0})".format(*hit)


def _near(move: str, pair: Two, limit: goals.Limit) -> str:
    return f"{' and '.join(pair)} come closer than we want ({move}; {limit.room} to spare)"


def _asked(limit: goals.Limit) -> str:
    ends = [f"{word} {text}" for word, text in (("at least", limit.least), ("at most", limit.most)) if text]
    return f"{limit.what} ({', '.join(ends)}, and {limit.room} to spare)"


def table(case: Case, design: Path | None = None, only: tuple[str, ...] = ()) -> Table:
    """The size table. `design`: this idea drawn by side_view.py, for a robot that flat.py can't read completely.
    `only`: just these sizes."""
    line, kinds = _Lines(case), case.robot.sizes.kinds
    held = {r.name: r.why for r in case.plan.ranges.values() if r.held}
    held |= {r.name: "a plain number: what is drawn changes with it" for r in case.plan.ranges.values()
             if not r.held and kinds[r.name] == PLAIN}
    moving = [r for r in case.plan.ranges.values() if r.name not in held and (not only or r.name in only)]
    found = Table([], held, [], [], _unknown(case, line.drawn, design))
    for g in case.plan.goals:
        v = float(line.drawn.values.get(g.name, [np.nan])[0])
        v = v if np.isfinite(v) else None
        found.goals.append(goals.Judged(g, v, None if v is None else g.left(v, case.now)))
    found.wrong = _wrong(case, line)
    if not moving:
        return found
    names = [r.name for r in moving for _ in range(LOOKS + 1)]
    grid = np.array([np.linspace(r.low, r.high, LOOKS + 1) for r in moving])
    j, ok, right = line.look(names, grid.ravel())
    ok, right = ok.reshape(grid.shape), right.reshape(grid.shape)
    edges, why = _edges(line, moving, grid, ok)
    if case.robot.unread and design:
        _solid(case, design, edges, why)
    at_end = line.look([e[0] for e in edges], np.array([e[1] for e in edges]))[0]
    for i, r in enumerate(moving):
        low, high = (Stop(float(edges[k][1]), why.get(k, "")) for k in (2 * i, 2 * i + 1))
        row = Row(r, case.text(r.name, 0).split()[1], case.now[r.name], low, high)
        inside = (grid[i] > low.at) & (grid[i] < high.at)
        at = np.concatenate([grid[i][inside], [low.at, high.at]])
        for g in (g for g in found.goals if g.value is not None):
            sign = 1 if g.item.want == "more" else -1
            better = sign * (np.concatenate([j.values[g.item.name].reshape(grid.shape)[i][inside],
                                             at_end.values[g.item.name][2 * i:2 * i + 2]]) - g.value)
            best = int(np.argmax(np.nan_to_num(better, nan=-np.inf)))
            if better[best] > WORTH * abs(goals.formula(g.item.good, case.now)):
                row.helps.append(Help(g.item, float(at[best]), float(g.value + sign * better[best])))
        if not line.right and right[i].any() and not found.unknown:
            row.mends = float(min(grid[i][right[i]], key=lambda v: abs(v - row.now)))
        found.rows.append(row)
    return found


def _edges(line: _Lines, moving: list[goals.Range], grid: np.ndarray, ok: np.ndarray) -> tuple[list[list], dict]:
    """For each size its way down and its way up: [name, the last value that is fine, ...]. And by its place in that
    list, what stops it there."""
    edges = []                                  # name, the last value that is fine, the first that isn't or nan
    for r, values, fine in zip(moving, grid, ok, strict=True):
        now = line.case.now[r.name]
        for sign, end in ((-1, r.low), (1, r.high)):
            good, bad = now, np.nan
            for v, o in sorted(zip(values, fine, strict=True), key=lambda vo: sign * vo[0]):
                if sign * (v - now) > SAME:
                    if not o:
                        bad = v
                        break
                    good = v
            edges.append([r.name, good if bad == bad else end, bad])
    stopped = [k for k, e in enumerate(edges) if e[2] == e[2]]
    if not stopped:
        return edges, {}
    names = [edges[k][0] for k in stopped]
    for _ in range(FINER):
        middle = np.array([(edges[k][1] + edges[k][2]) / 2 for k in stopped])
        for k, v, fine in zip(stopped, middle, line.look(names, middle)[1], strict=True):
            edges[k][1 if fine else 2] = v
    bad = np.array([edges[k][2] for k in stopped])
    said = line.why(line.look(names, bad)[0], one_by_one(line.case, names, bad))
    return edges, dict(zip(stopped, said, strict=True))


def _solid(case: Case, design: Path, edges: list[list], why: dict[int, str]):
    """SolidCraft looks at the positions where a size would stop, and if they aren't clear a quarter of the way at a
    time closer to as drawn."""
    def tried(at: list[tuple[str, float]]) -> list[tuple[str, dict]]:
        """For each size at a value: why it can't be drawn, and the bodies that meet."""
        return [(t.why, {(s, frozenset(h[:2])): (s, *h[:2]) for s, hits in t.hits.items() for h in hits})
                for t in side_view.tried(design, [{n: case.text(n, v)} for n, v in at])]

    before = tried([(edges[0][0], case.now[edges[0][0]])])[0][1]
    todo = {k: e[1] for k, e in enumerate(edges) if abs(e[1] - case.now[e[0]]) > SAME}
    for share in (1, 0.75, 0.5, 0.25):
        at = {k: case.now[edges[k][0]] * (1 - share) + end * share for k, end in todo.items()}
        for (k, v), (no, hits) in zip(at.items(), tried([(edges[k][0], v) for k, v in at.items()]), strict=True):
            new = [h for key, h in hits.items() if key not in before]
            if no or new:
                edges[k][1], why[k] = case.now[edges[k][0]], f"{no or _met(new[0])}: SolidCraft, at {v:.2f}"
            else:
                edges[k][1] = v
                todo.pop(k)


def _wrong(case: Case, line: _Lines) -> list[str]:
    drawn = line.drawn
    out = [w for w, bad in drawn.refused.items() if bad[0]] + [_met(w) for w in sorted(line.hits)]
    for i in case.plan.limits:
        short = -drawn.left[i.name][0] if i.name in drawn.left else 0
        if i.measure == "gap" and short > SAME:
            out += [f"{_near(move, pair, i)}: {gap:.2f} in" for pair, (move, gap) in case.tight.items()]
            out += [f"{_near(move, pair, i)}: {gap:.2f} in whatever the sizes. Is that meant?"
                    for pair, (move, gap) in case.fixed.items()]
        elif short > SAME:
            out.append(f"{_asked(i)}: {short:.2f} {i.unit} short"
                       + (". No size here brings it closer: is the limit right?" if i.name in case.stuck else ""))
    return out


def _unknown(case: Case, drawn: Judged, design: Path | None) -> list[str]:
    items = (*case.plan.goals, *case.plan.limits)
    out = [i.what for i in items if i.name not in drawn.values.keys() | drawn.left.keys()]
    if case.robot.unread:
        out.append(("collisions on the way from one position to the next" if design else BLIND)
                   + ": the 2D check can't read all of this robot (" + "; ".join(case.robot.unread) + ")")
    return out


def lines(found: Table) -> list[str]:
    out = [f"{'ok' if g.met else '?' if g.met is None else 'NO':3}{g.item.what}: "
           + ("not known" if g.value is None else f"{float(g.value):.2f} {g.item.unit}")
           + f" (good: {g.item.good} or {g.item.want})" for g in found.goals]
    out += [f"NOT RIGHT AS DRAWN: {w}" for w in found.wrong] + [f"NOT LOOKED AT: {u}" for u in found.unknown]
    for r in sorted(found.rows, key=lambda r: r.range.mark == "MEASURE"):
        fact = "" if r.range.mark != "MEASURE" else ", a fact to measure"
        out.append(f"\n{r.range.name}, now {r.now:.2f} {r.unit}{fact}")
        end = ("the end of its range" + (", but not everything was looked at" if found.unknown else "")
               + (f" ({r.range.why})" if r.range.why else ""))
        for word, s, room in (("down", r.low, r.room[0]), ("up", r.high, r.room[1])):
            out.append(f"    {word:4} to {s.at:.2f} (room {room:.2f}): {s.why or end}")
        out += [f"    better at {h.at:.2f}: {h}" for h in r.helps]
        if r.mends is not None:
            out.append(f"    everything is right at {r.mends:.2f}")
    return out + [f"\nheld as drawn: {n}: {why}" for n, why in found.held.items()]


# --- the search -----------------------------------------------------------------------------------------------------
@dataclass
class Pick:
    """One set of sizes the search found, for the team to weigh against the others."""
    name: str                               # the goal that came first in it, or ALL
    sizes: dict[str, float]                 # the ones that change
    values: dict[str, float]                # each goal's value, by its name
    left: dict[str, float]                  # what is left of each limit beyond its room
    ends: list[str]                         # sizes at an end of their range
    facts: list[str]                        # facts that may turn out so that it no longer works, and why
    unknown: list[str]                      # what nobody looked at yet
    solid: str | None = None                # SolidCraft's answer, positions and moves: "" is clear; None: not asked yet

    @property
    def counts(self) -> bool:
        return self.solid == ""


class _Question:
    """One goal as good as can be, the others no worse than as drawn or, if that is worse, than good enough. Or for ALL:
    the goal that is furthest from good enough as near to it as can be."""

    def __init__(self, case: Case, name: str, drawn: dict[str, float]):
        self.case, self.name = case, name
        self.sizes = [r for r in case.plan.ranges.values() if r.ours and case.robot.sizes.kinds[r.name] != PLAIN]
        self.low, self.high = (np.array([getattr(r, k) for r in self.sizes]) for k in ("low", "high"))
        self.now = np.array([case.now[r.name] for r in self.sizes])
        self.goals = {g.name: (g, 1 if g.want == "less" else -1, float(goals.formula(g.good, case.now)))
                      for g in case.plan.goals if g.name in drawn}
        self.worst = {n: max(sign * drawn[n], sign * good) for n, (_, sign, good) in self.goals.items()}
        self.rules = [replace(r, room="0 deg" if case.robot.sizes.kinds[r.value] == ANGLE else "0 in")
                      for r in goals.drawing_limits(case.robot.commands)]

    def judged(self, x: np.ndarray) -> Judged:
        return judge(self.case, {r.name: x[:, i] for i, r in enumerate(self.sizes)})

    def key(self, x: np.ndarray) -> np.ndarray:
        """Lower is better, a row of sizes each. Allowed is always under `NOT_ALLOWED`; over it by how much is wrong:
        what limits and rules are short, in inches (10 degrees count as one), how deep things are in each other, and
        more the sooner it had to stop: at the formulas, at a position or in a move."""
        case, bad = self.case, np.zeros(len(x))
        sizes = case.robot.sizes.work({r.name: x[:, i] for i, r in enumerate(self.sizes)})
        values = {n: np.broadcast_to(goals.formula(g.value, sizes), len(x)) for n, (g, *_) in self.goals.items()
                  if g.value}
        short = [(case.stuck.get(i.name, 0) - i.left(goals.formula(i.value, sizes), sizes), i.unit)
                 for i in (*case.plan.limits, *self.rules) if i.value]
        for by, unit in (*short, *self.caps(values)):               # what can't be worked out is the worst
            bad = bad + np.nan_to_num(_inches(by, unit), nan=WORST, posinf=WORST)
        bad += 2 * (bad > 0)
        if len(todo := np.flatnonzero(bad == 0)):                   # the 2D check only of what the formulas allow
            j = self.judged(x[todo])
            for n in self.goals.keys() - values:
                values[n] = np.full(len(x), np.nan)
                values[n][todo] = j.values[n]
            wrong = np.sum([np.zeros(len(todo)), *j.hits.values()], axis=0)
            wrong += 2.0 * np.any([np.zeros(len(todo), bool), *j.refused.values()], axis=0)
            if not case.robot.unread:
                wrong += np.array([2, 1, 0.5, 0])[j.found.stage]
            for i in case.plan.limits:
                if i.measure and i.name in j.left:                  # nan: it had to stop before that was measured
                    wrong += np.nan_to_num(_inches(case.stuck.get(i.name, 0) - j.left[i.name], i.unit))
            for by, unit in self.caps({n: v for n, v in j.values.items() if self.goals[n][0].measure}):
                wrong += np.nan_to_num(_inches(by, unit))
            bad[todo] = wrong
        far = [(sign * values[n] - sign * good) / abs(good or 1) for n, (_, sign, good) in self.goals.items()
               if self.name in (n, ALL) and n in values]
        far = np.max(far, axis=0) if far else np.full(len(x), np.nan)
        return np.where((bad == 0) & np.isfinite(far), far, NOT_ALLOWED + bad)

    def caps(self, values: Sets) -> list[tuple[np.ndarray, str]]:
        """How much worse the other goals are than they may be."""
        return [(self.goals[n][1] * v - self.worst[n] - SLACK * abs(self.worst[n]), self.goals[n][0].unit)
                for n, v in values.items() if n != self.name]


def _inches(by: np.ndarray, unit: str) -> np.ndarray:
    return np.maximum(0, by - 1e-5) * (0.1 if unit == "deg" else 1)


def _cma(q: _Question, mean: np.ndarray, step: float, rng: np.random.Generator, until: float = np.inf) -> np.ndarray:
    """CMA-ES (Hansen's tutorial, arxiv.org/abs/1604.00772, with its numbers): tries a cloud of points, moves it to the
    best half and learns from them which sizes go together. Every size runs from 0 to 1. Returns the best sizes; the
    best so far when it is `until` (time.time())."""
    n = len(mean)
    many = 4 * (4 + int(3 * np.log(n)))
    half = many // 2
    weight = np.log((many + 1) / 2) - np.log(np.arange(1, half + 1))
    weight /= weight.sum()
    eff = 1 / (weight ** 2).sum()
    c_step, c_path = (eff + 2) / (n + eff + 5), (4 + eff / n) / (n + 4 + 2 * eff / n)
    c_one = 2 / ((n + 1.3) ** 2 + eff)
    c_half = min(1 - c_one, 2 * (eff - 2 + 1 / eff) / ((n + 2) ** 2 + eff))
    damp = 1 + 2 * max(0, math.sqrt((eff - 1) / (n + 1)) - 1) + c_step
    usual = math.sqrt(n) * (1 - 1 / (4 * n) + 1 / (21 * n * n))
    cloud, path, path_step = np.eye(n), np.zeros(n), np.zeros(n)
    best, at, seen = np.inf, mean, []
    for turn in range(1, TRIES // many + 1):
        long, way = np.linalg.eigh(cloud)
        long = np.sqrt(np.maximum(long, 1e-20))
        x = np.clip(mean + step * (rng.normal(size=(many, n)) * long @ way.T), 0, 1)
        key = q.key(q.low + x * (q.high - q.low))
        order = np.argsort(key)
        if key[order[0]] < best:
            best, at = key[order[0]], x[order[0]]
        seen.append(best)
        # it learns from the points as tried: from those outside the box its step would grow without end
        y = (x[order[:half]] - mean) / step
        moved = weight @ y
        mean = mean + step * moved
        path_step = (1 - c_step) * path_step + math.sqrt(c_step * (2 - c_step) * eff) * way @ (way.T @ moved / long)
        size = np.linalg.norm(path_step)
        calm = size / math.sqrt(1 - (1 - c_step) ** (2 * turn)) < (1.4 + 2 / (n + 1)) * usual
        path = (1 - c_path) * path + calm * math.sqrt(c_path * (2 - c_path) * eff) * moved
        cloud = ((1 - c_one - c_half) * cloud + c_half * (y.T * weight) @ y
                 + c_one * (np.outer(path, path) + (1 - calm) * c_path * (2 - c_path) * cloud))
        step *= math.exp(c_step / damp * (size / usual - 1))
        if step * long.max() < 1e-4 or len(seen) > STALLED and seen[-STALLED - 1] - best < GAIN:
            break
        if time.time() > until:
            break
    return q.low + at * (q.high - q.low)


def _start(job: tuple) -> tuple[float, np.ndarray, bool]:
    """One start of one question, in a process of its own: from as drawn, or from anywhere.
    Last in what it returns: was there no more time?"""
    *asked, k, until = job
    q, rng = _again(*asked), np.random.default_rng(k)
    first = (q.now - q.low) / (q.high - q.low) if k == 0 else rng.random(len(q.now))
    x = _cma(q, np.clip(first, 0, 1), 0.2 if k == 0 else 0.3, rng, until)
    return float(q.key(x[None])[0]), x, time.time() > until


def _again(path: Path, game: str, known: tuple, name: str, drawn: dict[str, float]) -> _Question:
    """The question, in another process."""
    case = _load(path, game)
    case.fixed, case.stuck = known
    return _Question(case, name, drawn)


def _finish(job: tuple) -> tuple[Pick, bool]:
    """The best start of a question made into a set to choose from, in a process of its own too."""
    *asked, x, until = job
    q = _again(*asked)
    return _pick(q, _fewer(q, x, until)), time.time() > until


def search(case: Case, starts: int = 3, workers: int | None = None, until: float = np.inf,
           tell: Callable[[str], None] = lambda text: None) -> list[Pick]:
    """Up to one set of sizes for each goal, with that goal first, and one for ALL. Only sizes that are ours to choose
    move, and every limit and the 2D check hold. A goal left out has no allowed set, or none that gains anything over
    the others. None of them counts before `prove`. `until` (time.time()): then it stops with the best so far, and
    `tell` gets a line that says so."""
    drawn = {n: float(v[0]) for n, v in judge(case, {}, every=True).values.items() if np.isfinite(v[0])}
    if not drawn or not _Question(case, ALL, drawn).sizes:
        return []
    names = [ALL, *drawn] if len(drawn) > 1 else list(drawn)
    asked = {n: (case.path, case.game, (case.fixed, case.stuck), n, drawn) for n in names}
    looking = until if until == np.inf else time.time() + LOOKING * (until - time.time())
    with ProcessPoolExecutor(workers or max(1, (os.cpu_count() or 2) * 3 // 4)) as pool:
        ran = list(pool.map(_start, [(*asked[n], k, looking) for n in names for k in range(starts)]))
        best = [min(ran[i:i + starts], key=lambda r: r[0]) for i in range(0, len(ran), starts)]
        allowed = {n: x for n, (key, x, _) in zip(names, best, strict=True) if key < NOT_ALLOWED}
        done = list(pool.map(_finish, [(*asked[n], x, until) for n, x in allowed.items()]))
    if any(late for *_, late in ran) or any(late for _, late in done):
        tell(CUT_OFF)
    picks = []
    for name, (pick, _) in zip(allowed, done, strict=True):
        if name != ALL:
            goal, sign, good = _Question(case, name, drawn).goals[name]
            if any(sign * (p.values[name] - pick.values[name]) < WORTH * abs(good) for p in picks):
                continue
        picks.append(pick)
    return picks


def _fewer(q: _Question, x: np.ndarray, until: float = np.inf) -> np.ndarray:
    """Sizes that don't matter go back to as drawn, one by one, as long as it all costs less than `WORTH`. Then
    hundredths are enough, if that is still allowed."""
    most = q.key(x[None])[0] + WORTH
    while time.time() < until and (off := np.flatnonzero(np.abs(x - q.now) > SAME)).size:
        back = np.array([np.where(np.arange(len(x)) == i, q.now, x) for i in off])
        key = q.key(back)
        if key.min() > most:
            break
        x = back[key.argmin()]
    short = np.where(x == q.now, x, np.clip(np.round(x, 2), q.low, q.high))
    return short if q.key(short[None])[0] <= most + WORTH else x


def _pick(q: _Question, x: np.ndarray) -> Pick:
    case, j = q.case, q.judged(x[None])
    sizes = {r.name: float(v) for r, v in zip(q.sizes, x, strict=True) if abs(v - case.now[r.name]) > SAME}
    ends = [f"{r.name} is at the {'low' if v - r.low < r.high - v else 'high'} end of its range"
            + (f" ({r.why})" if r.why else "") for r, v in zip(q.sizes, x, strict=True)
            if r.name in sizes and min(v - r.low, r.high - v) < (r.high - r.low) / 100]
    facts = [(r, v) for r in case.plan.ranges.values() if not r.ours and not r.held for v in (r.low, r.high)
             if case.robot.sizes.kinds[r.name] != PLAIN]
    said = []
    if facts:
        sets = {n: np.full(len(facts), v) for n, v in sizes.items()}
        for r, _ in facts:
            sets[r.name] = np.array([v if f is r else case.now[r.name] for f, v in facts])
        there = judge(case, sets)
        for k, (r, v) in enumerate(facts):
            if no := _broken(case, there, k):
                said.append(f"{r.name} at {case.text(r.name, v)}: {no}")
    return Pick(q.name, sizes, _first(j.values), _first(j.left), ends, said, _unknown(case, j, None))


def _first(values: Sets) -> dict[str, float]:
    return {n: float(v[0]) for n, v in values.items()}


def _broken(case: Case, j: Judged, k: int) -> str:
    """The first thing that is wrong with set k, or nothing."""
    if said := [w for w, bad in j.refused.items() if bad[k]]:
        return said[0]
    if said := [(deep[k], w) for w, deep in j.hits.items() if deep[k]]:
        return _met(max(said)[1])
    return next((_asked(i) for i in case.plan.limits if i.name in j.left
                 and j.left[i.name][k] < case.stuck.get(i.name, 0) - 1e-5), "")


def prove(case: Case, design: Path, picks: list[Pick]):
    """SolidCraft looks at every position and every move of each pick, and writes its answer in `solid`. `design`: this
    idea as drawn, made by side_view.py; it isn't changed. For a robot that flat.py can't read completely a pick that
    isn't clear goes back towards as drawn, a quarter of the way at a time, and only what is clear is kept."""
    accepted, todo = case.robot.accepted, dict(enumerate(picks))
    ways = {k: dict(p.sizes) for k, p in todo.items()}
    for share in (1, 0.75, 0.5, 0.25) if case.robot.unread else (1,):
        if not todo:
            break
        for k, p in todo.items():
            p.sizes = {n: round(case.now[n] + share * (v - case.now[n]), 4) for n, v in ways[k].items()}
        for k, t in zip(list(todo), side_view.tried(design, [_dims(case, p) for p in todo.values()]), strict=True):
            hits = [_met((s, a, b)) for s, some in t.hits.items() for a, b, _ in some
                    if not {(s, a, b), (s, b, a)} & accepted.keys()]
            j = judge(case, {n: np.array([v]) for n, v in picks[k].sizes.items()})
            picks[k].values, picks[k].left = _first(j.values), _first(j.left)
            picks[k].solid = t.why or "; ".join(hits[:3]) or (_broken(case, j, 0) if case.robot.unread else "")
            if not picks[k].solid:
                todo.pop(k)

    def moved(p: Pick) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            file = shutil.copy(design, tmp)
            side_view.change(file, _dims(case, p))
            return "; ".join([f"{f.name}: {moves.say(h)}" for f in moves.check(Path(file)) for h in f.hits
                              if not h.accepted][:3])

    clear = [p for p in picks if p.counts]
    for p in clear:
        p.solid = None                                  # it only counts once its moves are looked at too
    with ThreadPoolExecutor(2) as pool:
        for p, said in zip(clear, pool.map(moved, clear), strict=True):
            p.solid = said
            p.unknown = [u for u in p.unknown if not u.startswith(BLIND)]


def _dims(case: Case, p: Pick) -> dict[str, str]:
    return {n: case.text(n, v) for n, v in p.sizes.items()}


def pick_lines(case: Case, picks: list[Pick]) -> list[str]:
    goal, out = {g.name: g for g in case.plan.goals}, []
    if not picks:
        return ["The search found no set of sizes that keeps every limit and hits nothing. The table says why"]
    if len(picks) < 3:
        out.append(f"{len(picks)} set{'s' * (len(picks) > 1)}: the search found no more that are allowed and differ")
    for p in picks:
        said = {None: "not yet checked in SolidCraft", "": "clear in SolidCraft, positions and moves"}.get(
            p.solid, f"DOESN'T COUNT, SolidCraft: {p.solid}")
        first = goal[p.name].what if p.name in goal else "every goal as near to good enough as can be"
        out.append(f"\nFIRST {first}: {said}")
        out += [f"    {goal[n].what}: {v:.2f} {goal[n].unit} (good: {goal[n].good} or {goal[n].want})"
                for n, v in p.values.items()]
        out.append("    sizes: " + ", ".join(f"{n} {case.now[n]:.2f} to {v:.2f}" for n, v in p.sizes.items()))
        out += [f"    {e}" for e in p.ends] + [f"    only if a fact turns out right. {f}" for f in p.facts]
        out += [f"    NOT LOOKED AT: {u}" for u in p.unknown]
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="tune", description="How far each size of a rough robot can go, and what stops it")
    p.add_argument("--game")
    p.add_argument("--idea", required=True, help="its file's name, without .yaml")
    p.add_argument("--design", type=Path, help="this idea as drawn, made by side_view.py: for SolidCraft's checks")
    p.add_argument("--size", nargs="+", default=(), help="only these sizes")
    p.add_argument("--search", action="store_true", help="then look for better sets of sizes")
    a = p.parse_args(argv)
    game = pack.choose(a.game)
    case = read(pack.GAMES / game / f"{a.idea}.yaml", game)
    print("Working out the table. A robot with many bodies or game pieces takes ten minutes "
          "(--size: only these sizes)",
          flush=True)
    print("\n".join(lines(table(case, a.design, a.size))), flush=True)
    if a.search:
        picks = search(case)
        if a.design:
            prove(case, a.design, picks)
        print("\n" + "\n".join(pick_lines(case, picks)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
