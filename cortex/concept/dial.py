"""One page about a rough robot: how good it is, what holds it back, better sizes to choose from, and what to test
first (docs/dial_in.md says how to use it).

    python -m cortex.concept.dial --game <id> --idea <name> [--no-search] [--minutes 10]

Writes `.cache/dial/<game>_<idea>/page.html`, again after every part, so a run that is stopped still leaves a page. It
only joins other tools: goals.py, tune.py (the size table and the search), side_view.py and moves.py (SolidCraft),
weights.py (the quick sums) and guesses.py. What none of them looked at is at the end of the page, by name. A set of
sizes is only shown as one that counts after SolidCraft has passed all of its positions and moves.
"""
import argparse
import base64
import html
import re
import shutil
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from pathlib import Path

from cortex import paths
from cortex.concept import goals, guesses, moves, pack, side_view, tune, weights

GAIN = 0.2                      # the stop rule: a next step smaller than this share of good enough is a tie
SLOWER = 1.2                    # looking at a set may take this much longer than the robot as drawn did
SEARCH = 0.6                    # of --minutes, for reading and searching; SolidCraft needs the rest for the sets
MEANT = "Is that meant?"        # how tune.py ends what no size changes
NEVER = ["How a game piece behaves: grip, squeeze, bounce and flight. Only a prototype shows that.",
         "Strength: whether a part bends or breaks, in a hit too.",
         "Real parts: bolts, bearings, gears, belts, wires and electronics aren't drawn.",
         "Driving, other robots, and anything the robot does that isn't one of its positions or moves.",
         "In the weights and motors: tipping sideways, two joints moving at once, springs and hard stops."]


@dataclass
class Solid:
    """What SolidCraft says of the robot as drawn."""
    hits: list[str] = field(default_factory=list)
    accepted: list[str] = field(default_factory=list)       # hits the team decided to live with
    touching: dict[str, str] = field(default_factory=dict)  # meant to touch, or left for a prototype: why
    unknown: list[str] = field(default_factory=list)
    done: bool = False


@dataclass
class Dial:
    path: Path
    game: str
    title: str = "Rough robot"
    faults: list[str] = field(default_factory=list)         # in how the idea's file is written
    case: tune.Case | None = None
    table: tune.Table | None = None
    limits: list[goals.Judged] = field(default_factory=list)
    solid: Solid = field(default_factory=Solid)
    picks: list[tune.Pick] | None = None                    # None: not searched yet
    sums: dict[str, list] = field(default_factory=dict)     # "": as drawn, or a set's letter
    no_sums: str = ""
    tests: list[guesses.Guess] = field(default_factory=list)            # what to test or measure
    prototype: list[tuple[str, str]] = field(default_factory=list)      # the robot file's own list
    pictures: dict[str, list[Path]] = field(default_factory=dict)
    unchecked: list[str] = field(default_factory=list)      # what the field's file says nobody checks
    unknown: list[str] = field(default_factory=list)
    finished: bool = False

    @property
    def sets(self) -> dict[str, tune.Pick]:
        """Every set the search found, by its letter."""
        return {chr(65 + i): p for i, p in enumerate(self.picks or [])}

    @property
    def counting(self) -> dict[str, tune.Pick]:
        return {k: p for k, p in self.sets.items() if p.counts}

    def about(self, size: str) -> str:
        """What a size is, in the words of its note."""
        note = self.case.idea.notes.get(size, "")
        if not note and size in self.case.plan.ranges:
            return self.case.plan.ranges[size].why
        return note.partition(":")[2].strip() if goals.mark(note) else note

    def called(self, p: tune.Pick) -> str:
        return next((g.what for g in self.case.plan.goals if g.name == p.name), "every goal as near to good as can be")


# --- the work -------------------------------------------------------------------------------------------------------
class Run:
    """Fills in a `Dial` and writes its page after every part. A part that fails is named on the page, and the others
    go on."""

    def __init__(self, dial: Dial, out: Path, minutes: float):
        self.dial, self.out, self.start = dial, out, time.monotonic()
        self.end, self.each, self.lock = self.start + 60 * minutes, 0.0, threading.Lock()
        self.design = out / "as_drawn.sc"

    def say(self, text: str):
        print(f"[{time.monotonic() - self.start:4.0f} s] {text}", flush=True)

    def save(self):
        with self.lock:
            (self.out / "page.html").write_text(page(self.dial), encoding="utf-8")

    def part(self, what: str, job):
        self.say(f"{what} ...")
        try:
            return job()
        except Exception as e:                                      # the page has to say so, whatever it was
            self.dial.unknown.append(f"{what}: it stopped. {type(e).__name__}: {e}")
            self.say(f"{what}: STOPPED, {e}")
        finally:
            self.save()

    def all(self, search: bool) -> Dial:
        d = self.dial
        with ThreadPoolExecutor(1) as pool:
            solid = pool.submit(self.solid)                         # at once: reading can take minutes
            self.part("Reading the idea", self.read)
            if d.case:
                self.part("Weight, tipping and motors", lambda: self.weigh("", {}))
                self.part("What to test first", self.ask)
                if d.case.robot.unread:                             # then the size table needs SolidCraft
                    while not (self.design.is_file() or solid.done()):
                        time.sleep(0.2)
                self.part("The size table", self.sizes)
                if search:
                    self.part("Looking for better sets of sizes (up to 0.6 of --minutes)", self.search)
                else:
                    d.unknown.append("Better sets of sizes: the search was turned off")
            solid.result()
        if d.picks and self.design.is_file():
            with ThreadPoolExecutor(2) as pool:
                list(pool.map(lambda k: self.part(f"SolidCraft looks at set {k}", lambda: self.prove(k)), d.sets))
        d.finished = True
        self.save()
        return d

    def read(self):
        d = self.dial
        d.faults = [f.partition(": ")[2] for f in goals.check(d.game) if f.startswith(f"{d.path.name}: ")]
        module = side_view.robot_file(side_view.yaml_file(d.path)["robot"])
        d.title, d.prototype = getattr(module, "TITLE", d.path.stem), list(getattr(module, "PROTOTYPE", []))
        d.unchecked = list(getattr(module.FIELD, "UNCHECKED", []))
        d.case = tune.read(d.path, d.game, self.say)
        d.unknown += d.case.robot.notes

    def solid(self):
        s, d = self.dial.solid, self.dial
        self.part("Drawing it in SolidCraft", self.build)
        if not self.design.is_file():
            s.unknown.append("The robot in SolidCraft: it couldn't be drawn, so no position and no move")
            return
        ok = self.part("SolidCraft looks at every position", lambda: self.positions(s))
        start = time.monotonic()
        self.part("Pictures", lambda: d.pictures.update({"": side_view.pictures(self.design, ("front",))}))
        went = self.part("SolidCraft looks at every move, all the way", lambda: self.moves(s))
        self.each, s.done = time.monotonic() - start, bool(ok and went)
        s.unknown += [f"{w} of the robot as drawn" for w, k in (("Positions", ok), ("Moves", went)) if not k]
        self.save()

    def build(self):
        new = self.out / "new.sc"                                   # whoever waits must not see half a design
        side_view.build(new, side_view.load(self.dial.path, self.dial.game))
        new.replace(self.design)

    def positions(self, s: Solid) -> bool:
        module = side_view.robot_file(side_view.yaml_file(self.dial.path)["robot"])
        fine = {(w, frozenset(p)): why for (w, *p), why in getattr(module, "ACCEPTED", {}).items()}
        for spot, hits in side_view.overlaps(self.design).items():
            for a, b, volume in hits:
                why, text = fine.get((spot, frozenset((a, b)))), f"{a} is inside {b} at {spot} ({volume:.3f} cu in)"
                (s.accepted if why else s.hits).append(text + (f". Accepted by the team: {why}" if why else ""))
        return True

    def moves(self, s: Solid) -> bool:
        for f in moves.check(self.design):
            for h in f.hits:
                (s.accepted if h.accepted else s.hits).append(f"{f.name}: {moves.say(h)}")
            s.touching |= f.left_out
        return True

    def weigh(self, letter: str, sizes: dict[str, float]):
        d = self.dial
        found = weights.sums(d.path, d.game, d.case.robot.sizes.work(sizes))
        if found is None:
            d.no_sums = "no weights given yet"
        else:
            d.sums[letter] = found

    def ask(self):
        d = self.dial
        felt = guesses.effect(d.case.plan, d.case.idea)             # on this robot only: `find` has it for all of them
        found = [replace(g, breaks=felt[g.size][0], moves=felt[g.size][1]) if g.size in felt else g
                 for g in guesses.find(d.game)
                 if d.path.stem in g.robots and g.mark in ("TEST", "MEASURE") and not g.tested]
        d.tests = sorted(found, key=lambda g: (not g.breaks, -g.moves[0]))

    def sizes(self):
        d = self.dial
        j = tune.judge(d.case, {}, every=True)
        for i in d.case.plan.limits:
            left = float(j.left[i.name][0]) if i.name in j.left else None
            d.limits.append(goals.Judged(i, None, left if left == left else None))
        d.table = tune.table(d.case, self.design if d.case.robot.unread and self.design.is_file() else None)

    def search(self):
        until = max(self.start + SEARCH * (self.end - self.start), time.monotonic() + 60)   # a minute at the least
        self.dial.picks = tune.search(self.dial.case, until=time.time() + until - time.monotonic(),
                                      tell=self.dial.unknown.append)
        self.say(f"found {len(self.dial.picks)} to look at in SolidCraft")

    def prove(self, letter: str):
        d, pick = self.dial, self.dial.sets[letter]
        if time.monotonic() + SLOWER * self.each > self.end:
            d.unknown.append(f"Set {letter} ({d.called(pick)}): found, but there was not enough time left for "
                             "SolidCraft to look at it. Run again with more --minutes")
            return
        began = time.monotonic()
        # on a copy: until its moves are looked at too, a set would already look like one that counts
        seen = replace(pick, sizes=dict(pick.sizes), solid=None)
        tune.prove(d.case, self.design, [seen])
        self.each = min(self.each, time.monotonic() - began)        # the robot as drawn had the search beside it
        if any(abs(v - pick.sizes[n]) > 0.001 for n, v in seen.sizes.items()):      # it went back towards as drawn
            seen.ends, seen.facts = [], ["worked out for bigger changes than these, so look at the facts in part 5"]
        if seen.counts:
            file = self.out / f"set_{letter}.sc"
            shutil.copy(self.design, file)
            side_view.change(file, {n: d.case.text(n, v) for n, v in seen.sizes.items()})
            d.pictures[letter] = side_view.pictures(file, ("front",))
            if "" in d.sums:
                self.weigh(letter, seen.sizes)
        d.picks[ord(letter) - 65] = seen
        self.say(f"set {letter}: " + ("clear" if seen.counts else f"doesn't count, {seen.solid}"))


# --- what it comes to -----------------------------------------------------------------------------------------------
def wrong(d: Dial) -> list[str]:
    """What has to be put right: SolidCraft's hits, and what the 2D check and the limits say."""
    return d.solid.hits + [w for w in (d.table.wrong if d.table else []) if MEANT not in w]


def verdict(d: Dial) -> list[str]:
    """What is wrong, and the next step by the stop rule (docs/dial_in.md)."""
    bad, judged = wrong(d), d.table.goals if d.table else []
    missed = [g for g in judged if not g.met]
    short = re.sub(r" \(first at [^()]*\)", "", bad[0]) if bad else ""      # the joints' numbers are in part 1
    looked = d.solid.done and d.table and not d.table.unknown
    first = (f"{len(bad)} thing{'s' * (len(bad) > 1)} to put right as drawn, the first: {short}." if bad else
             "Nothing is wrong as drawn." if looked else "Nothing wrong was found, but not everything was looked at: "
             "see the end of the page.")
    first += (f" {len(judged) - len(missed)} of {len(judged)} goals are met." if judged else
              " Its goals aren't worked out yet." if not d.table and d.case and d.case.plan.goals else
              " It has no goals yet, so nobody can say how good it is.")
    if not d.finished:
        return ["This page isn't finished: the run is still going, or it was stopped. What is missing is marked.",
                first]
    best = max(((_gain(g, p), k, g, p) for g in judged if g.value is not None for k, p in d.counting.items()
                if g.item.name in p.values), key=lambda b: b[0], default=None)
    test = next((g for g in d.tests if g.mark == "TEST"), None)
    then = f"test {test.size} ({d.about(test.size)}) with a prototype" if test else "try the riskiest part for real"
    if not judged:
        return [first, "Next: write its goals, limits and ranges (docs/dial_in.md says where), and run this again."]
    if not bad and not missed and looked:
        return [first, f"Stop here: every goal is met with room and SolidCraft finds nothing. Next: {then}, and "
                "compare it with the other robots."]
    if best and (bad or best[0] >= GAIN):
        _, k, g, p = best
        met = ", ".join(f"{k} meets {_met(judged, one)}" for k, one in d.counting.items())
        return [first, "Next: talk over the sets of sizes in part 3. "
                f"Of the {len(judged)} goals, set {met}. The biggest step in one goal: {g.item.what}, from "
                f"{_n(g.value)} to {_n(p.values[g.item.name])} {g.item.unit}, set {k}. Put the one you want in the "
                "robot's file and run this again."]
    none = ("Sets of sizes were found, but SolidCraft hasn't checked them all the way: the end of the page says why."
            if any(not p.counts and not p.solid for p in d.sets.values()) else "No better set of sizes was found that "
            "counts.")
    if bad:
        return [first, f"Next: put that right in the drawing. {none} The size table says what stops each size."]
    now = sum(bool(g.met) for g in judged)
    if more := [f"set {k} meets {n}" for k, p in d.counting.items() if (n := _met(judged, p)) > now]:
        return [first, f"Next: small steps, but they meet more goals. Of the {len(judged)} goals {now} "
                f"{'is' if now == 1 else 'are'} met as drawn; {', '.join(more)}. Talk it over in part 3. If you take "
                f"none, stop changing sizes and {then}."]
    if best:
        return [first, f"Stop changing sizes: the best next step is under {GAIN:.0%} of what is good enough, smaller "
                f"than our guesses. Next: {then}."]
    return [first, f"Next: {then}. {none}"]


def _met(judged: list[goals.Judged], p: tune.Pick) -> int:
    return sum(bool(g.item.left(p.values.get(g.item.name, float("nan")), {}) >= 0) for g in judged)


def _gain(g: goals.Judged, p: tune.Pick) -> float:
    """How much better a goal gets, as a share of what is good enough."""
    by = (p.values[g.item.name] - g.value) * (1 if g.item.want == "more" else -1)
    return by / (abs(goals.formula(g.item.good, {})) or 1)


def _n(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def _size(d: Dial, name: str, value: float) -> str:
    number, unit = d.case.text(name, value).split()
    return f"{float(number):g} {unit}"


def _goal(g: goals.Judged, value: float | None) -> str:
    if value is None or value != value:
        return "not known"
    left = g.item.left(value, {})
    by = f"{_n(abs(left))} {g.item.unit} " + ("better than" if left >= 0 else "short of") + " good"
    return f"{_n(value)} {g.item.unit} ({'met' if left >= 0 else 'NOT met'}, {by})"


def _room(j: goals.Judged) -> tuple[str, str]:
    """The room there is, and whether that is enough."""
    if j.left is None:
        return "not known", "not looked at"
    room = j.left + goals.formula(j.item.room, {})
    more = " or more" if j.item.measure == "gap" and j.left >= 0 else ""
    return f"{_n(room)} {j.item.unit}{more}", "ok" if j.left >= -tune.SAME else "NOT kept"


NAMES = {"weight": "Weight, without battery and bumpers", "balance inside the wheels": "Balance point: this far inside "
         "the wheels", "tips at": "Tips over when it brakes or speeds up at"}
FLAGS = {"even if light": "LOOK: past the limit even if everything is light", "likely": "LOOK: probably past the limit",
         "if heavy": "look: past the limit if things turn out heavy"}


def _sums(d: Dial) -> list[list[str]]:
    """A row for each quick sum: what, the limit, then the robot as drawn and each set that counts."""
    names, rows = weights.called(d.path), []
    for i, s in enumerate(d.sums.get("", [])):
        head, _, last = s.what.rpartition(" ")
        what = NAMES.get(s.what) or {
            "hold": f"Current that holds {names.get(head, head)} still, for each motor",
            "move": f"Time to move {names.get(head, head)}, flat out"
        }.get(last, f"Speed of {s.what.removesuffix(' runs at')} at its surface")
        limit = f"{'at most' if s.most else 'at least'} {_n(s.limit)} {s.unit}" if s.limit < 1e9 else "none given"
        each = [found[i] for k, found in sorted(d.sums.items()) if k == "" or k in d.counting]
        rows.append([what, limit, *(_three(e) for e in each)])
    return rows


def _three(s) -> str:
    digits = 0 if s.unit == "lb" else 2 if s.unit in ("g", "s") else 1
    values = " / ".join("never" if v == float("inf") else f"{v:.{digits}f}" for v in (s.light, s.likely, s.heavy))
    return f"{values} {s.unit}" + (f". {FLAGS[s.flag]}" if s.flag else "") + (f" ({s.note})" if s.note else "")


def not_looked_at(d: Dial) -> list[str]:
    out = [f"In the size table: {u}" for u in (d.table.unknown if d.table else [])]
    out += [] if d.table else ["The size table"]
    out += [f"Set {k}: {u}" for k, p in d.counting.items() for u in p.unknown]
    out += d.solid.unknown + ([] if d.solid.done or d.solid.unknown else ["SolidCraft's look at the robot as drawn"])
    if not d.sums:
        out.append(f"Weight, tipping and motors: {d.no_sums or 'not worked out'}")
    out += [f"{n} (held as drawn: {why})" for n, why in (d.table.held if d.table else {}).items()]
    out += [u for u in d.unchecked if not (d.sums and "tipping" in u)]          # written before there were any sums
    return list(dict.fromkeys([*out, *d.unknown, *NEVER]))


def _decides(d: Dial, g: guesses.Guess) -> str:
    """What hangs on a size nobody is sure of, on this robot."""
    if g.breaks:
        return "could break: " + "; ".join(sorted(g.breaks))
    share, goal = g.moves
    if share >= 0.005:
        return f"changes {goal}" + (f" by up to {share:.0%} of what is good" if share < 1e6 else
                                    ", until it can't be built")
    row = next((r for r in (d.table.rows if d.table else []) if r.range.name == g.size), None)
    if stops := [f"past {_n(s.at)}: {s.why}" for s in (row.low, row.high) if s.why] if row else []:
        return "; ".join(stops)
    return "nothing we can work out depends on it, so we can't say how much it matters"


# --- telling --------------------------------------------------------------------------------------------------------
def text(d: Dial) -> str:
    """The short version, for the screen."""
    out = ["", f"{d.title}: {d.path.stem}, {d.game}", *verdict(d), ""]
    out += [f"GOAL  {g.item.what}: {_goal(g, g.value)}" for g in (d.table.goals if d.table else [])]
    out += [f"WRONG {w}" for w in wrong(d)] + [f"FILE  {f}" for f in d.faults]
    for k, p in d.sets.items():
        said = "clear in SolidCraft" if p.counts else f"DOESN'T COUNT: {p.solid or 'SolidCraft has not passed it'}"
        out.append(f"SET {k} {d.called(p)} first: {said}")
        out += [f"      {g.item.what}: {_goal(g, p.values.get(g.item.name))}" for g in d.table.goals if p.counts]
    out += [f"LOOK  {what}: {_three(s)}" for (what, *_), s in zip(_sums(d), d.sums.get("", [])) if s.flag]
    out += [f"TEST  {g.size}: {_decides(d, g)}" for g in d.tests[:3]]
    return "\n".join([*out, "", *(f"NOT LOOKED AT: {n}" for n in not_looked_at(d))])


def _table(head: list[str], rows: list[list[str]]) -> str:
    """Cells are HTML already."""
    def line(cells, tag="td"):
        return "<tr>" + "".join(f"<{tag}>{c}</{tag}>" for c in cells) + "</tr>"
    return f"<div class=wide><table>{line(head, 'th')}{''.join(line(r) for r in rows)}</table></div>"


def _list(items) -> str:
    return "<ul>" + "".join(f"<li>{html.escape(i)}</li>" for i in items) + "</ul>"


def _shots(d: Dial, k: str, name: str) -> str:
    files = d.pictures.get(k, [])
    each = (f"<figure><img src='data:image/png;base64,{base64.b64encode(f.read_bytes()).decode()}' "
            f"alt='{html.escape(name)}'><figcaption>"
            f"{html.escape(f.stem.removesuffix('_side').rpartition('_')[2])}</figcaption></figure>" for f in files)
    return f"<div class=shots>{''.join(each)}</div>" if files else ""


def page(d: Dial) -> str:
    esc, later = html.escape, "" if d.finished else "<p class=no>Not finished yet.</p>"
    title = f"{d.title}: {d.path.stem}, {d.game}"
    out = [f"<h1>{esc(title)}</h1><div class=lead>", *(f"<p>{esc(v)}</p>" for v in verdict(d)),
           "</div>", _shots(d, "", "as drawn")]
    if d.faults:
        out += ["<h2>Its file isn't complete</h2>", _list(d.faults),
                f"<p>The file: <code>{esc(str(d.path))}</code>. How to write it: docs/dial_in.md.</p>"]
    out += ["<h2>1. How good it is as drawn</h2>", *_as_drawn(d, later)]
    out += ["<h2>2. How far each size can go</h2>", *_sizes(d, later)]
    out += ["<h2>3. Better sets of sizes</h2>", *_sets(d, later)]
    out += ["<h2>4. Weight, tipping and motors</h2>"]
    if d.sums:
        head = ["", "Limit", "As drawn", *(f"Set {k}" for k in sorted(d.sums) if k in d.counting)]
        out += ["<p>Three numbers each: if everything turns out light / most likely / heavy. The weights are guesses, "
                "so a LOOK is a reason to work it out better, never to drop the idea.</p>",
                _table(head, [[esc(c) for c in r] for r in _sums(d)])]
    else:
        out += [f"<p>{esc(d.no_sums or 'Not worked out')}. docs/dial_in.md says how to add them.</p>"]
    out += ["<h2>5. What to test or measure first</h2>", *_first(d)]
    out += ["<h2>Not looked at</h2><p>Nobody can say from this page that these are fine.</p>", _list(not_looked_at(d))]
    if d.solid.touching:
        out += ["<details><summary>Meant to touch, or left for a prototype</summary>",
                _list(f"{k}: {why}" for k, why in dict(d.solid.touching).items()), "</details>"]
    return ("<!DOCTYPE html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'>"
            f"<title>{esc(title)}</title><style>{STYLE}</style><main>{''.join(out)}</main></html>")


def _as_drawn(d: Dial, later: str) -> list[str]:
    esc, s, out = html.escape, d.solid, []
    if d.table and d.table.goals:
        out.append(_table(["Goal", "Now", "Good enough", "Why"], [
            [esc(g.item.what), f"<span class={'ok' if g.met else 'no'}>{esc(_goal(g, g.value))}</span>",
             esc(f"{g.item.good} or {g.item.want}"), esc(g.item.why)] for g in d.table.goals]))
    elif d.table:
        out.append("<p>No goals written yet.</p>")
    out.append("<h3>What is wrong</h3>")
    if bad := wrong(d):
        out.append(_list(bad))
    elif s.done and d.table:
        out.append("<p>SolidCraft found nothing in any position or on any move, and every limit that was looked at is "
                   "kept.</p>")
    else:
        out.append("<p>Nothing found, but not everything was looked at: see the end.</p>")
    if s.accepted:
        out += ["<h3>Hits the team decided to live with</h3>", _list(s.accepted)]
    if meant := [w for w in (d.table.wrong if d.table else []) if MEANT in w]:
        out += ["<h3>Drawn this close whatever the sizes. Is that meant?</h3>",
                _list(w.replace(f" {MEANT}", "") for w in meant)]
    if d.limits:
        out += ["<details><summary>Every limit, and the room there is</summary>", _table(
            ["Limit", "Room now", "Room we want", ""],
            [[esc(j.item.what), esc(_room(j)[0]), esc(j.item.room), esc(_room(j)[1])] for j in d.limits]), "</details>"]
    return out + ([later] if not d.table or not s.done else [])


def _sizes(d: Dial, later: str) -> list[str]:
    if not d.table:
        return [later or "<p>Not worked out: see the end.</p>"]
    if not d.table.rows:
        return ["<p>No size has a range yet, so nothing can move.</p>"]
    esc, rows = html.escape, []
    for r in sorted(d.table.rows, key=lambda r: r.range.mark == "MEASURE"):
        def end(stop, room, r=r):
            return f"<b>{_n(stop.at)}</b>, room {_n(room)}<br><small>{esc(stop.why or 'the end of its range')}</small>"
        helps = "<br>".join(esc(f"at {_n(h.at)}: {h}") for h in r.helps)
        helps += f"<br>everything is right at {_n(r.mends)}" if r.mends is not None else ""
        fact = "<br><small>a fact: measure it</small>" if r.range.mark == "MEASURE" else ""
        rows.append([f"<code>{esc(r.range.name)}</code><br><small>{esc(d.about(r.range.name))}</small>{fact}",
                     f"{_n(r.now)} {r.unit}", end(r.low, r.room[0]), end(r.high, r.room[1]), helps])
    return ["<p>One size at a time, all the others as drawn. No room either way: it only moves together with others, "
            "which part 3 tries.</p>",
            _table(["Size", "Now", "Down to", "Up to", "What gets better"], rows)]


def _sets(d: Dial, later: str) -> list[str]:
    if d.picks is None:
        return [later or "<p>Not searched: see the end.</p>"]
    esc, good, out = html.escape, d.counting, []
    if good:
        names = list(dict.fromkeys(n for p in good.values() for n in p.sizes))
        rows = [["Comes first in it", "", *(esc(d.called(p)) for p in good.values())]]
        rows += [[esc(g.item.what), esc(_goal(g, g.value)), *(esc(_goal(g, p.values.get(g.item.name)))
                                                            for p in good.values())] for g in d.table.goals]
        rows += [[f"<code>{esc(n)}</code> <small>{esc(d.about(n))}</small>", _size(d, n, d.case.now[n]),
                  *(f"<b>{_size(d, n, p.sizes[n])}</b>" if n in p.sizes else "as drawn" for p in good.values())]
                 for n in names]
        rows.append(["What it leans on", "", *("<br>".join(map(esc, [*p.ends, *(f"Only if a fact turns out right. {f}"
                                                                               for f in p.facts)])) or "nothing special"
                                               for p in good.values())])
        looks = {k: [w[0] for w, s in zip(_sums(d), d.sums.get(k, [])) if s.flag] for k in good}
        rows.append(["LOOK in part 4", "", *(esc("; ".join(looks[k])) or "none" for k in good)])
        out += [f"<p>{len(good)} to choose from, in no order. SolidCraft passed every position and every move of each. "
                "The team picks, or takes none. Each is drawn: <code>set_"
                + ".sc</code>, <code>set_".join(good) + ".sc</code>, next to this page.</p>",
                _table(["", "As drawn", *(f"Set {k}" for k in good)], rows)]
        out += [f"<h3>Set {k}</h3>{_shots(d, k, f'set {k}')}" for k in good]
        out.append("<p>To take one: write its sizes over the old ones in the robot's file, under <code>dims</code>, or "
                   "under <code>spots</code> for a size named after a position (<code>amp_z</code> is <code>z</code> "
                   "at <code>amp</code>). Then run this again.</p>")
    else:
        out.append("<p>None that counts" + (" so far" if not d.finished else "") + ".</p>")
    if left := [f"Set {k} ({d.called(p)} first): " + (f"SolidCraft says {p.solid}" if p.solid else
                                                      "SolidCraft hasn't passed it") for k, p in d.sets.items()
                if not p.counts]:
        out += ["<h3>Found, but they don't count</h3>", _list(left)]
    return out + [later]


def _first(d: Dial) -> list[str]:
    esc, cards, facts = html.escape, {}, []
    for g in d.tests:
        far = f"{_n(g.range.low)} to {_n(g.range.high)}, now {_n(g.range.likely)}" if g.range else "worked out"
        if g.mark == "TEST":
            cards.setdefault(g.card, []).append((g, far))
        else:
            facts.append([f"<code>{esc(g.size)}</code> <small>{esc(d.about(g.size))}</small>", esc(far),
                          esc(_decides(d, g))])
    rows = []
    for card, some in cards.items():
        file = pack.GAMES / d.game / card
        asks = file.read_text(encoding="utf-8").partition("\n")[0].lstrip("# ") if card else "No card yet"
        rows.append([f"{esc(asks)}<br><small>{esc(f'games/{d.game}/{card}') if card else ''}</small>",
                     "<br>".join(f"<code>{esc(g.size)}</code> {esc(far)}" for g, far in some),
                     "<br>".join(dict.fromkeys(esc(_decides(d, g)) for g, _ in some))])
    out = ["<p>The one that decides the most comes first.</p>",
           _table(["Test with a prototype", "Settles", "Why it matters"], rows)] if rows else []
    out += [_table(["Look up or measure", "Could be", "Why it matters"], facts)] if facts else []
    if d.prototype:
        out += ["<h3>This robot's own list</h3>", _table(["Build", "What it should answer"],
                                                         [[esc(a), esc(b)] for a, b in d.prototype])]
    return out or ["<p>No size of it is marked TEST or MEASURE. Is that right?</p>"]


STYLE = """body{font:16px/1.5 system-ui,sans-serif;margin:0;color:#1f2937;background:#fff}
main{max-width:1100px;margin:auto;padding:24px 16px}h1{font-size:26px;line-height:1.2}h2{margin-top:40px}
.lead{border-left:4px solid #2563eb;padding:2px 16px;background:#eff6ff;font-size:18px}.ok{color:#166534}
.no{color:#b91c1c}small{color:#4b5563}code{font-size:14px}.wide{overflow-x:auto}table{border-collapse:collapse}
th,td{text-align:left;vertical-align:top;padding:8px 10px;border-bottom:1px solid #d1d5db}
.shots{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:12px}figure{margin:0}
img{width:100%;height:auto;display:block}figcaption{text-align:center}summary{cursor:pointer;padding:8px 0}"""


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="dial", description="One page: how good a rough robot is and what to do next")
    p.add_argument("--game")
    p.add_argument("--idea", required=True, help="its file's name, without .yaml")
    p.add_argument("--no-search", action="store_true", help="don't look for better sets of sizes")
    p.add_argument("--minutes", type=float, default=10, help="no new look at a set is started that ends after this")
    p.add_argument("--out", type=Path, help="a folder for the page")
    a = p.parse_args(argv)
    game = pack.choose(a.game)
    path = pack.GAMES / game / f"{a.idea}.yaml"
    if not path.is_file():
        print(f"There is no {path}. Rough robots there: {', '.join(f.stem for f in goals.ideas(game)) or 'none yet'}.")
        return 1
    out = a.out or paths.WORK / ".cache" / "dial" / f"{game}_{a.idea}"
    shutil.rmtree(out, ignore_errors=True)                          # an older run's sets would look like this one's
    out.mkdir(parents=True)
    d = Run(Dial(path, game), out, a.minutes).all(not a.no_search)
    print(text(d))
    print(f"\nThe page: {out / 'page.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
