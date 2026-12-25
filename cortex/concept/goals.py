"""What makes an idea good, what it must not break, and how far each size may go: three parts of its file.

    python -m cortex.concept.goals --game <id> [--idea <name>]      (as drawn, against its goals and limits)

    goals:                          # the most important first
      coast:
        what: how far the ring has to coast into the amp by itself
        value: amp_in - shooter_r - chord       # a formula of the idea's sizes, the worked out ones too
        want: less                              # or more
        good: 4 in                              # good enough, with its unit
        why: a short coast needs less luck      # optional, on goals, limits and ranges
    limits:
      height:
        what: the highest point
        measure: top                # instead of `value`, for what depends on the shapes (MEASURES)
        at: hold                    # a position, or several; left out: every position and every move
        most: rules.yaml:rules.height_max       # or `least`, or both: a number, a formula or a pack number
        room: 0.5 in                # what we want left between the two
    ranges:
      hinge_x: {low: -10.5 in, high: -5 in, why: behind the ring}       # likely: as drawn, unless it says so
      ride: {why: a drawing allowance}                                  # no low and high: held as drawn

A `value` needs only the sizes, so thousands of size sets can be judged at once, without SolidCraft. A `measure` has to
be read off the outlines or the solids: whoever judges hands its values in, and a missing one counts as not known,
never as met. How many pieces a robot holds is a `value` (rows * pieces_in_row), one goal or limit for each kind; how
high it hangs is a `measure` (bottom, at its hanging position).

A file's `shared` file may hold the same three parts; the idea's own win, and `name: null` drops a shared one. Sizes a
rule or a bought part fixes have no range. A size read from the pack has the pack's range. The mark in front of a size's
note says who settles it (MARKS); guesses.py lists them. The rules a robot file saves in the design (`Design.keep`) are
limits too: `drawing_limits`.
"""
import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from cortex.concept import pack, side_view
from cortex.concept.sc_design import MM, Design

MARKS = {"CHOOSE": "ours to choose; the drawing shows what fits",
         "TEST": "ours to choose, but only a prototype shows what works",
         "MEASURE": "a fact: look it up or measure it"}
MEASURES = {"top": ("in", "the highest point of the robot, without game pieces"),
            "out": ("in", "the furthest it gets past the frame, front or back, without the bumpers; under 0: inside"),
            "floor": ("in", "the least room under it; what stands on the carpet, like the wheels, doesn't count"),
            "gap": ("in", "the least room between two parts, the field's too, that aren't meant to be close; 1 in at "
                          "most: further apart isn't measured"),
            "bottom": ("in", "the lowest point of the whole robot, wheels too: how high a hanging robot hangs")}
KEYS = {"goals": {"what", "value", "measure", "at", "want", "good", "why"},
        "limits": {"what", "value", "measure", "at", "least", "most", "room", "why"},
        "ranges": {"low", "likely", "high", "why"}}
UNITS = ("in", "deg", "lb", "s", "")
NUMBER = re.compile(r"\s*([-+]?[\d.]+)\s*([a-z]*)\s*")
NAME = re.compile(r"(?<![\d.\w])[A-Za-z_]\w*(?!\w*\s*\()")
Sizes = dict[str, float | np.ndarray]


@dataclass(frozen=True)
class Goal:
    name: str
    what: str
    want: str                       # "less" or "more"
    good: str
    value: str = ""                 # a formula, or
    measure: str = ""               # one of MEASURES
    at: tuple[str, ...] = ()        # its positions; none: every position and every move
    why: str = ""

    @property
    def unit(self) -> str:
        return unit(self.good)

    def left(self, value, sizes: Sizes):
        """How much better than good enough; under 0: how far still to go."""
        return (value - formula(self.good, sizes)) * (1 if self.want == "more" else -1)


@dataclass(frozen=True)
class Limit:
    name: str
    what: str
    least: str = ""
    most: str = ""
    room: str = "0"
    value: str = ""
    measure: str = ""
    at: tuple[str, ...] = ()
    why: str = ""

    @property
    def unit(self) -> str:
        return unit(self.room)

    def left(self, value, sizes: Sizes):
        """What is left beyond the room we want; under 0: it isn't kept."""
        sides = [value - formula(self.least, sizes)] if self.least else []
        sides += [formula(self.most, sizes) - value] if self.most else []
        return np.minimum(sides[0], sides[-1]) - formula(self.room, sizes)


@dataclass(frozen=True)
class Range:
    """How far a size may go, in inches or degrees."""
    name: str
    low: float
    likely: float
    high: float
    mark: str                       # one of MARKS
    why: str = ""
    source: str = ""                # the pack's number it is read from

    @property
    def held(self) -> bool:
        return self.low == self.high

    @property
    def ours(self) -> bool:
        """A search may move it. A fact it can only try at both ends."""
        return self.mark != "MEASURE" and not self.held and not self.source


@dataclass(frozen=True)
class Plan:
    goals: tuple[Goal, ...]
    limits: tuple[Limit, ...]
    ranges: dict[str, Range]

    @property
    def asks(self) -> set[tuple[str, tuple[str, ...]]]:
        """The measures somebody has to hand in, each with its positions."""
        return {(i.measure, i.at) for i in (*self.goals, *self.limits) if i.measure}


@dataclass(frozen=True)
class Judged:
    item: Goal | Limit
    value: float | np.ndarray | None        # None: a measure nobody handed in
    left: float | np.ndarray | None         # beyond good enough, or beyond the room we want

    @property
    def met(self):
        """None: not known. A value that can't be worked out isn't met."""
        return None if self.left is None else self.left >= 0


# --- formulas, in SolidCraft's words; inches and degrees
def _of(f):
    def over(*values):
        out = values[0]
        for v in values[1:]:
            out = f(out, v)
        return out
    return over


_FUNCTIONS = {"sqrt": np.sqrt, "abs": np.abs, "max": _of(np.maximum), "min": _of(np.minimum),
              "sin": lambda v: np.sin(np.radians(v)), "cos": lambda v: np.cos(np.radians(v)),
              "tan": lambda v: np.tan(np.radians(v)), "asin": lambda v: np.degrees(np.arcsin(v)),
              "acos": lambda v: np.degrees(np.arccos(v)), "atan": lambda v: np.degrees(np.arctan(v)),
              "atan2": lambda a, b: np.degrees(np.arctan2(a, b))}
_IN = {"in": "", "deg": "", "lb": "", "s": "", "mm": f"/{MM}", "m": f"*1000/{MM}"}
_code: dict[str, object] = {}


def formula(text: str, sizes: Sizes):
    """One formula's value: a number, or an array when a size is one. What can't be, such as the angle of a side longer
    than its triangle, is nan."""
    if text not in _code:
        plain = re.sub(r"(?<![\w.])([\d.]+)\s*(in|deg|lb|s|mm|m)\b", lambda m: f"({m[1]}{_IN[m[2]]})", text)
        _code[text] = compile(plain.strip(), text, "eval")
    with np.errstate(all="ignore"):
        return eval(_code[text], {"__builtins__": {}, **_FUNCTIONS}, sizes)


def unit(text: str) -> str:
    m = NUMBER.fullmatch(text)
    return m[2] if m else ""


def worked_out(idea: side_view.Idea, changed: Sizes | None = None) -> Sizes:
    """Every size of an idea, the robot file's worked out ones too, without SolidCraft; `changed`: sizes set to other
    values, arrays for many sets at once."""
    changed, sizes = changed or {}, {}
    for n, text in idea.dims.items():
        sizes[n] = changed[n] if n in changed else formula(text, sizes)
    d = Design({n: float(np.ravel(v)[0]) for n, v in sizes.items()})    # its numbers only say how many rollers to draw
    side_view.robot_file(idea.robot).formulas(d, idea.spots)
    for command, p in d.todo:
        if command == "parameters.add":
            sizes[p["name"]] = formula(p["expression"], sizes)
    return sizes


# --- reading
def raw(path: Path) -> dict:
    """An idea's file with its `shared` file under it, as written; `unused`: the sizes whose range it drops."""
    data = side_view.yaml_file(path)
    common = side_view.yaml_file(path.parent / data["shared"]) if "shared" in data else {}
    for part in ("dims", "notes", *KEYS):
        both = {**common.get(part, {}), **(data.get(part) or {})}
        data[part] = {k: v for k, v in both.items() if v is not None}
        if part == "ranges":
            data["unused"] = set(both) - set(data[part])
    return data


def ideas(game: str, root: Path = pack.GAMES) -> list[Path]:
    """The files of a game's rough robots."""
    return [p for p in sorted((root / game).glob("*.yaml")) if "robot" in (side_view.yaml_file(p) or {})]


def mark(note: str) -> str:
    """The mark a size's note starts with, or nothing."""
    word = note.partition(":")[0]
    return word if word in MARKS else ""


def as_written(data: dict) -> dict[str, str]:
    """An idea's sizes, its positions' too, under their names in the design."""
    spots = {f"{s}_{k}": v for s, d in data["spots"].items() for k, v in d.items() if k != "arm"}
    return {n: str(v) for n, v in {**data["dims"], **spots}.items()}


def read(path: Path, game: str, root: Path = pack.GAMES) -> tuple[Plan, side_view.Idea]:
    """An idea's goals, limits and ranges, and its sizes for `worked_out`, each pack number replaced by its value."""
    data, found = raw(path), {e.where: e for e in pack.entries(game, root)[0]}
    return _plan(data, found), _idea(data, found)


def _text(v, found: dict[str, pack.Entry]) -> str:
    """A number or formula as written, or the pack's number it names."""
    if ".yaml:" not in str(v):
        return str(v)
    e, part = side_view._entry(found, str(v))
    n = e.spread[1]
    return f"{n[part] if part else n} {e.data['unit']}".removesuffix("count").strip()


def _idea(data: dict, found: dict[str, pack.Entry]) -> side_view.Idea:
    dims = {n: _text(v, found) for n, v in as_written(data).items()}
    return side_view.Idea(data["robot"], data.get("field"), dims, data["spots"], data["notes"], [])


def _plan(data: dict, found: dict[str, pack.Entry]) -> Plan:
    def items(kind, part: str) -> tuple:
        out = []
        for name, d in data[part].items():
            at = d.get("at", ())
            out.append(kind(name, **{k: _text(v, found) for k, v in d.items() if k != "at"},
                            at=(at,) if isinstance(at, str) else tuple(at)))
        return tuple(out)

    ranges = {}
    for name, value in as_written(data).items():
        if (r := data["ranges"].get(name)) is not None:
            low, likely, high = (formula(str(r.get(k, value)), {}) for k in ("low", "likely", "high"))
            ranges[name] = Range(name, low, likely, high, mark(data["notes"].get(name, "")) or "CHOOSE",
                                 r.get("why", ""))
        elif value in found and found[value].kind in ("estimated", "tested"):
            e = found[value]
            low, likely, high = (formula(f"{v} {e.data['unit']}", {}) for v in e.spread)
            ranges[name] = Range(name, low, likely, high, mark(data["notes"].get(name, "")) or "MEASURE",
                                 f"{e.kind}, {value}", value)
    return Plan(items(Goal, "goals"), items(Limit, "limits"), ranges)


def drawing_limits(commands: list[tuple[str, dict]]) -> list[Limit]:
    """The rules a robot file saved in the design (`Design.keep`), from its drawing commands."""
    rules = [r for c, p in commands if c == "config.rule" for r in p["rules"]]
    return [Limit(r["id"], r["name"], e["minimum"], e["maximum"], value=e["parameter"])
            for r in rules if (e := r["effect"])["type"] == "parameter_range"]


# --- judging
def judge(plan: Plan, sizes: Sizes, measures: dict[tuple[str, tuple[str, ...]], float] | None = None) -> list[Judged]:
    """Every goal and limit at these sizes (`worked_out`). `measures`: the values of `plan.asks`."""
    out = []
    for i in (*plan.goals, *plan.limits):
        v = (measures or {}).get((i.measure, i.at)) if i.measure else formula(i.value, sizes)
        out.append(Judged(i, v, None if v is None else i.left(v, sizes)))
    return out


# --- checking a pack
def check(game: str, root: Path = pack.GAMES) -> list[str]:
    """What is wrong with the goals, limits, ranges and marks of a game's rough robots."""
    found = {e.where: e for e in pack.entries(game, root)[0]}
    return [f"{p.name}: {line}" for p in ideas(game, root) for line in _faults(p, found)]


def _faults(path: Path, found: dict[str, pack.Entry]) -> list[str]:
    data = raw(path)
    bad = [f"no {part}" for part in KEYS if not data[part]]
    for part in KEYS:
        for name, d in data[part].items():
            bad += [f"{part}.{name}: {line}" for line in _shape(part, d, data["spots"])]
    written = as_written(data)
    for name in data["ranges"]:
        if name not in written:
            bad.append(f"ranges.{name}: the idea has no such size")
        elif not NUMBER.fullmatch(written[name]):
            bad.append(f"ranges.{name}: it is worked out or read from the pack; give a range to what it is made of")
    for name, note in data["notes"].items():
        if "GUESS" in note:
            bad.append(f"notes.{name}: say {', '.join(MARKS)} instead of GUESS")
        if mark(note) and NUMBER.fullmatch(written.get(name, "")) and name not in data["ranges"] \
                and name not in data["unused"]:
            bad.append(f"ranges: none for {name}, marked {mark(note)}")
    if bad:                                             # the rest can't be read until these are right
        return bad
    try:
        plan = _plan(data, found)
        sizes = worked_out(_idea(data, found))
    except (KeyError, NameError, SyntaxError, ValueError, side_view.Refused) as e:
        return [f"can't be worked out: {e}"]
    bad += [f"ranges.{r.name}: not low <= likely <= high" for r in plan.ranges.values()
            if not r.low <= r.likely <= r.high]
    for i in (*plan.goals, *plan.limits):
        for text in (i.value, *((i.good,) if isinstance(i, Goal) else (i.least, i.most))):
            bad += [f"{i.name}: there is no size {n!r}" for n in NAME.findall(text) if n not in _IN and n not in sizes]
    return bad


def _shape(part: str, d, spots: dict) -> list[str]:
    """What is wrong with how one goal, limit or range is written."""
    if not isinstance(d, dict):
        return ["not a list of `name: value`"]
    bad = [f"unknown word {k!r}" for k in d if k not in KEYS[part]]
    if part == "ranges":
        if ("low" in d) != ("high" in d):
            bad.append("give both low and high, or neither")
        if "low" not in d and not d.get("why"):
            bad.append("say why it is held")
        return bad
    if not d.get("what"):
        bad.append("no `what`")
    if ("value" in d) == ("measure" in d):
        bad.append("give a `value` or a `measure`")
    if "measure" in d and d["measure"] not in MEASURES:
        bad.append(f"no measure {d['measure']!r} (have: {', '.join(MEASURES)})")
    at = d.get("at", ())
    bad += [f"no position {s!r}" for s in ((at,) if isinstance(at, str) else at) if s not in spots]
    if part == "goals" and d.get("want") not in ("less", "more"):
        bad.append("`want` is less or more")
    if part == "limits" and "least" not in d and "most" not in d:
        bad.append("no `least` or `most`")
    word = "good" if part == "goals" else "room"
    m = NUMBER.fullmatch(str(d.get(word, "no")))
    if not m or m[2] not in UNITS:
        bad.append(f"`{word}` is a number with its unit ({', '.join(UNITS[:-1])}; none for a count)")
    elif "measure" in d and m[2] != MEASURES.get(d["measure"], (m[2],))[0]:
        bad.append(f"`{word}` is in {MEASURES[d['measure']][0]}")
    return bad


# --- looking
def table(plan: Plan, judged: list[Judged]) -> str:
    def said(j: Judged) -> str:
        return "not known" if j.value is None else f"{float(j.value):.2f} {j.item.unit}".strip()

    rows = []
    for j in judged:
        i, ok = j.item, "?" if j.met is None else "ok" if j.met else "NO"
        if isinstance(i, Goal):
            rows.append(f"{ok:3} goal   {i.what}: {said(j)} (good: {i.good} or {i.want})")
        else:
            rows.append(f"{ok:3} limit  {i.what}: {said(j)}" + (f", at least {i.least}" if i.least else "")
                        + (f", at most {i.most}" if i.most else "") + f", and {i.room} to spare")
    for r in plan.ranges.values():
        far = f"held at {r.likely:.4g}" if r.held else f"{r.low:.4g} to {r.high:.4g}, now {r.likely:.4g}"
        rows.append(f"    size   {r.name}: {far}, {r.mark}" + (f": {r.why}" if r.why else ""))
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="goals", description="Rough robots as drawn, against their goals and limits")
    p.add_argument("--game")
    p.add_argument("--idea", help="its file's name, without .yaml; else all of them")
    a = p.parse_args(argv)
    game = pack.choose(a.game)
    if bad := check(game):
        print("\n".join(bad))
        return 1
    for path in ideas(game):
        if a.idea in (None, path.stem):
            plan, idea = read(path, game)
            print(f"\n{path.stem}\n{table(plan, judge(plan, worked_out(idea)))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
