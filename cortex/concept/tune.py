"""What holds each size of a rough robot back: the size table (docs/plan.md, step 8).

    python -m cortex.concept.tune --game <id> --idea <name> [--size NAME ...] [--design FILE.sc]

    case = tune.read(path, game)
    found = tune.table(case)            `found.rows`: a `Row` for each size with a range
    print("\\n".join(tune.lines(found)))

One size at a time goes from where it is towards both ends of its range, every other size as drawn, until something
stops it: a limit of the idea (goals.py), a rule of the drawing, or two bodies that meet or come too close (flat.py).
The table says what that is, how much room is left, and which goals get better on the way. A CHOOSE or TEST size may go
there; a MEASURE size is a fact, and the robot has to stand its whole range.

If something is wrong as drawn already, a size stops where that gets worse or something new goes wrong, and `mends` is
the nearest value that puts everything right, if one size can.

What can't be known is named, never called fine: measures flat.py doesn't take, and robots it can't read completely.
Those are judged by their formulas and rules only. With their design (--design, made by side_view.py) SolidCraft looks
at the positions where a size would stop. Nobody looks at their moves here.
"""
import argparse
import sys
from dataclasses import dataclass, field, replace
from itertools import combinations
from pathlib import Path

import numpy as np

from cortex.concept import flat, goals, pack, side_view
from cortex.concept.sizes import ANGLE, PLAIN

LOOKS = 40              # steps along a range: something thinner than one of them can be missed
FINER = 8               # times the step in which something stops is halved
MANY = 8                # pairs that are too close as drawn: no more than this are named
RARELY = 0.1            # a gap that changes in no more than this share of the sizes tried is drawn like that
SAME = 1e-6
WORTH = 0.01            # a goal that gets better by less than this share of what is good enough isn't told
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
    # pairs that come closer in a move than we want as drawn: the move, and how close
    tight: dict[Two, tuple[str, float]] = field(default_factory=dict)
    fixed: dict[Two, tuple[str, float]] = field(default_factory=dict)       # the ones the sizes don't change
    stuck: dict[str, float] = field(default_factory=dict)       # limits that aren't kept, and no size gets any closer

    def text(self, name: str, value: float) -> str:
        """A size as the drawing takes it."""
        return f"{value:.4f} {'deg' if self.robot.sizes.kinds[name] == ANGLE else 'in'}"


def read(path: Path, game: str) -> Case:
    plan, idea = goals.read(path, game)
    robot = flat.read(side_view.load(path, game))
    now = {n: float(v) for n, v in robot.sizes.work().items()}
    need = max((float(goals.formula(i.least or "0", now) + goals.formula(i.room, now)) for i in plan.limits
                if i.measure == "gap"), default=0.0)
    case = Case(plan, idea, robot, now, need + 0.05)
    _as_drawn(case)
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


def judge(case: Case, sets: Sets, every: bool = False) -> Judged:
    found = flat.check(case.robot, sets, case.near, every)
    n, whole = len(found.stage), found.stage > flat.REFUSED if every else found.stage == flat.CLEAR
    items = goals.judge(case.plan, found.sizes, _measures(case, found, whole))
    values, left = ({j.item.name: np.broadcast_to(getattr(j, k), n) for j in items
                     if j.value is not None and isinstance(j.item, kind)}
                    for k, kind in (("value", goals.Goal), ("left", goals.Limit)))
    return Judged(values, left, found, {w: v for w, v in found.refused.items() if w not in found.unread})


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
        return flat.check(robot, {n: v[which] for n, v in sets.items()}, case.near).gap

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


def _as_drawn(case: Case):
    """Fills in `case.tight`, `case.fixed` and `case.stuck`: what is wrong as drawn, and which of it (almost) no size
    changes. That is how it is drawn, as a plate along its post is; it can't stop a size, but it is told."""
    drawn = judge(case, {}, every=True)
    ours = [r for r in case.plan.ranges.values() if not r.held and case.robot.sizes.kinds[r.name] != PLAIN]
    if not ours or all(left[0] >= -SAME for left in drawn.left.values()):
        return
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
    pairs, close = _pairs(case.robot), case.robot.close
    case.robot.close = lambda a, b: close(a, b) or tuple(sorted((a, b))) in case.fixed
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
        hits = self.drawn.found.hits
        self.hits = {k for k, h in hits.items() if h.depth[0]}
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
        for name, hit in j.found.hits.items():
            ok &= (hit.depth == 0) | (name in self.hits)
            right &= hit.depth == 0
        return j, ok, right

    def why(self, j: Judged, sets: Sets) -> list[str]:
        """For each set, what is wrong with it that wasn't as drawn."""
        out, close = [], {}
        for k in range(len(j.found.stage)):
            rules = [w for w, bad in j.refused.items() if bad[k] and w not in self.drawn.refused]
            hits = [(h.depth[k], w) for w, h in j.found.hits.items() if h.depth[k] and w not in self.hits]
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
        out.append(("collisions on the way from one position to the next" if design else "any collision")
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


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="tune", description="How far each size of a rough robot can go, and what stops it")
    p.add_argument("--game")
    p.add_argument("--idea", required=True, help="its file's name, without .yaml")
    p.add_argument("--design", type=Path, help="its design, for a robot the 2D check can't read completely")
    p.add_argument("--size", nargs="+", default=(), help="only these sizes")
    a = p.parse_args(argv)
    game = pack.choose(a.game)
    print("\n".join(lines(table(read(pack.GAMES / game / f"{a.idea}.yaml", game), a.design, a.size))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
