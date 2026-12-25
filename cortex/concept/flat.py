"""A rough robot's positions and moves checked for collisions in our own Python, for thousands of sets of sizes at once
(docs/plan.md, step 4). A quick filter before SolidCraft, which still has the last word on the few sets that are kept.

    robot = flat.read(side_view.load(path, game))                    once per idea; `robot.unread`: what it can't read
    found = flat.check(robot, {"arm": arms, "pivot_x": pivots})      arrays of one length, inches and degrees
    found.clear, found.gap, found.sizes["travel"], found.top ...     an array each, one value per set

For a search (step 8): `check(robot, sets, near=0.25)` stops at a set's first fault and measures gaps up to 0.25 in, so
`found.gap >= 0.125` asks for 1/8 in to spare. `found.stage` says how far a set got (REFUSED, POSITION, MOVE, CLEAR) and
`found.depth` how deep the first things found are in each other. For one robot's full story: `every=True` and `lines`.

It reads the drawing commands SolidCraft gets, so no formula is copied. Everything in a rough robot moves in the side
view's plane, so a body is a few PIECES: a convex outline in that view, a rounding radius, and how far it runs from
right to left. Exact for boxes, plates and rods across the robot. A round thing lying or standing another way is cut
into slabs that are each a bit too big: gaps to it read too small, never too large.

What it can't read is named in `unread`, and then no set is ever `clear`. Meant touches (`CONTACTS`) and hits the team
accepted (`ACCEPTED`) are listed apart. Between two looked-at moments of a move nothing can have gone further than its
joints carried it: a gap larger than that is safe, otherwise the middle is looked at too, as `moves.py` does.
"""
import inspect
import math
import re
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from itertools import combinations
from unittest import mock

import numpy as np

from cortex.concept import side_view
from cortex.concept import sizes as sizing
from cortex.concept.sc_design import SIDE, Design, Move
from cortex.concept.sizes import ANGLE, LENGTH, PLAIN, Sizes, Unreadable

TOUCH = 0.001           # in: bodies deeper in each other than this overlap, in a position
LEAST = 0.01            # in: bodies that move past each other closer than this touch (moves.py's number)
MEANT = 0.03            # in: two that are meant to touch may go this far into each other; it is still listed
FINE = 0.02             # in: how closely the smallest gap is pinned down
RUB = 0.25              # in: how far apart the looks at two that are meant to touch are
CHUNK = 250             # sets worked on together
LOOKS = 20_000         # pairs measured together
REFUSED, POSITION, MOVE, CLEAR = range(4)
SLABS = {True: (0, .25, .5, .7, .85, .95, 1.), False: (0, .45, .8, 1.)}         # thick, thin: shares of the radius
Commands = list[tuple[str, dict]]
Pair = tuple[str, str]
Array = np.ndarray


# --- the robot ------------------------------------------------------------------------------------------------------
@dataclass
class Robot:
    """What there is to check, from the idea's robot and field files; `read` makes one."""
    commands: Commands
    spots: list[str]
    moves: list[Move]
    left: dict[str, Commands] = field(default_factory=dict)       # spot: draws the piece left there, in part "Left"
    parts: set[str] = field(default_factory=set)                  # the field's
    pieces: list[str] = field(default_factory=list)               # the game pieces' bodies, any number of them
    gone: dict[str, set[str]] = field(default_factory=dict)       # spot: the pieces that are no longer held; else all
    squeezed: set[frozenset] = field(default_factory=set)         # a piece and a roller that goes into it on purpose
    cores: dict[str, Commands] = field(default_factory=dict)      # such a piece: draws what is left, "<piece> core"
    contacts: set[frozenset] = field(default_factory=set)
    welded: set[frozenset] = field(default_factory=set)
    accepted: dict[tuple[str, str, str], str] = field(default_factory=dict)   # (move or position, body, body): why
    close: Callable[[str, str], bool] = lambda a, b: False
    own: set[str] = field(default_factory=set)                    # the plain dimensions, which are numbers
    again: list[Commands] = field(default_factory=list)           # the same robot drawn at other sizes
    unread: list[str] = field(default_factory=list)               # added to here
    notes: list[str] = field(default_factory=list)                # what is read as larger than it is, or not compared

    def __post_init__(self):
        self.sizes = Sizes(self.commands)
        self.changing = _changing(self.commands)
        self.joints, self.chain = {}, {}
        _follows(self)
        _joints(self)
        _Shapes(self, {}, 1, self.unread, self.notes)               # says what it can't read
        known = {f"{n}:{i}" for n, j in self.joints.items() if j.kind == "loose" for i in range(3)}
        known |= {n for n, j in self.joints.items() if j.kind != "loose"}
        for m in self.moves:
            odd = {n for p in m.points for n in p} - known
            self.unread += [f"{m.name}: no joint is called {n}" for n in sorted(odd)]
            if m.left and m.left not in self.left:
                self.unread.append(f"{m.name}: what it leaves at {m.left} isn't drawn")
            self.notes += [f"{m.name}: {a} and {b} aren't compared, {why}" for (a, b), why in m.skip.items()]
        now = self.sizes.work()
        try:
            for v in (v for m in self.moves for p in m.points for v in p.values()):
                self.sizes.also(v, now, None)
        except Unreadable as e:
            self.unread.append(f"the moves: {e}")
            self.moves = []
        if not self.moves:
            self.unread.append("the moves: there are none to check")


def read(idea: side_view.Idea) -> Robot:
    """An idea ready to check: its robot file's drawing, moves and lists of what may touch."""
    at = sizing.values(idea.dims)
    module = side_view.robot_file(idea.robot)
    commands, todo, unread = _commands(idea, at), [], []
    if hasattr(module, "moves"):
        todo = list(module.moves(list(idea.spots), {s for s in idea.spots if f"{s}_over" in at}))
    pieces, spots = _pieces(module), {m.left for m in todo if m.left}
    squeezed = {frozenset(p) for p in getattr(module, "SQUEEZED", ())}

    def drawn(at: dict[str, float]) -> list[dict[str, Commands]]:
        """What moves.py adds to the design: the piece left at a spot, and what is left of a squeezed one."""
        out = {}, {}
        for s in spots:
            d = Design(at)
            module.FIELD.leave(d, f"{pieces[0]} left", *module.left(s))
            out[0][s] = d.todo
        for body in (p for p in pieces if any(p in two for two in squeezed)):
            d = Design(at)
            module.core(d, f"{body} core")
            out[1][body] = d.todo
        return out

    left, cores = drawn(at)
    if drawn({n: v * 1.01 for n, v in at.items()}) != (left, cores):
        unread.append("the piece left behind or squeezed: drawn from a number that doesn't follow the sizes")
    gone = getattr(module, "gone", lambda spot: pieces)
    return Robot(commands, list(idea.spots), todo, left, set(module.FIELD.PARTS), pieces,
                 {s: set(gone(s)) for s in spots}, squeezed, cores,
                 {frozenset(p) for p in getattr(module, "CONTACTS", ())},
                 {frozenset(p) for p in getattr(module, "WELDED", ())}, dict(getattr(module, "ACCEPTED", {})),
                 getattr(module, "close", lambda a, b: False), set(idea.dims), _again(idea, at), unread)


def _pieces(module) -> list[str]:
    """The bodies of the game pieces a robot holds: none, one or several."""
    if hasattr(side_view, "pieces"):
        return list(side_view.pieces(module))
    one = getattr(module.FIELD, "PIECE", None)
    return list(getattr(module.FIELD, "PIECES", [one] if one else []))


def _commands(idea: side_view.Idea, at: dict[str, float]) -> Commands:
    """`side_view.commands` with the starting sizes worked out here, so SolidCraft isn't started."""
    if "at" in inspect.signature(side_view.commands).parameters:
        return side_view.commands(idea, at)
    with mock.patch.object(side_view, "values", lambda dims: at):   # goes once step 7's `at` is merged
        return side_view.commands(idea)


def _again(idea: side_view.Idea, at: dict[str, float]) -> list[Commands]:
    """The robot drawn twice more with every plain length and angle changed a little: a number that then differs was
    worked out while drawing, and wouldn't follow a size."""
    out = []
    for seed, far in ((1, 0.03), (2, 0.02), (3, 0.01), (4, 0.003), (5, 0.001)):
        way = np.random.default_rng(seed)
        dims = dict(idea.dims)
        for n, text in idea.dims.items():
            if m := re.fullmatch(r"\s*(-?[\d.]+)\s*([a-z]+)\s*", str(text)):
                dims[n] = f"{float(m[1]) * (1 + far * way.uniform(-1, 1)):.12g} {m[2]}"
        other = replace(idea, dims=dims)
        try:
            out.append(_commands(other, sizing.values(dims)))
        except (ValueError, ZeroDivisionError):                     # it can't be drawn like that
            continue
        if len(out) == 2:
            break
    return out


# --- does the drawing follow its sizes ------------------------------------------------------------------------------
def _changing(commands: Commands) -> set[str]:
    """`show` and every size worked out from it."""
    out = {"show"}
    for c, p in commands:
        if c == "parameters.add" and out & set(re.findall(r"[A-Za-z_]\w*", str(p["expression"]))):
            out.add(p["name"])
    return out


def _follows(robot: Robot):
    """Names what was drawn from a number instead of a size, by drawing the robot again. Joints look for themselves, and
    the lines of a sketch that nothing is made from don't matter."""
    if not robot.again:
        robot.unread.append("the drawing: it couldn't be drawn again at other sizes, so whether it follows them isn't "
                            "known")
    for other in robot.again:
        if [c for c, _ in other] != [c for c, _ in robot.commands]:
            robot.unread.append("the drawing: what is in it depends on its sizes")
            continue
        sketch = ""
        for (c, a), (_, b) in zip(robot.commands, other, strict=True):
            sketch = a["name"] if c == "sketch.create" else sketch
            if a == b or c == "joint.create" or c == "parameters.add" and a["name"] == b["name"] in robot.own:
                continue
            if c.startswith("sketch.") and not (c == "sketch.line" and a.get("closed")) and c != "sketch.circle.center":
                continue
            name = a.get("body_name") or a.get("name") or sketch or c
            robot.unread.append(f"{name}: drawn from a number that doesn't follow the sizes")
    robot.unread[:] = dict.fromkeys(robot.unread)


# --- joints ---------------------------------------------------------------------------------------------------------
@dataclass
class Joint:
    kind: str                       # "loose" (forward, up, turn), "slide", "turn", "table" (upright axis), "unread"
    values: list[str]
    at: tuple = ()                  # turn: its middle; slide: the angle below level, or the direction
    limits: tuple | None = None
    first: int = 0                  # its place in a row of joint values

    @property
    def width(self) -> int:
        return len(self.values)


LOOSE = {"point": [0, 0, 0], "z": [0, -1, 0], "x": [1, 0, 0]}
UPRIGHT = {"point": [0, 0, 0], "z": [0, 0, 1], "x": [1, 0, 0]}


def _joints(robot: Robot):
    planes, circles, parent, sketch = {}, {}, {}, {}
    spoiled = set()
    for c, p in robot.commands:
        if c == "sketch.create":
            sketch = p
        elif c == "sketch.circle.center":
            if sketch["name"] in circles or sketch.get("plane") != SIDE:
                spoiled.add(sketch["name"])
            circles[sketch["name"]] = tuple(map(str, p["center"]))
        elif c.startswith("sketch.") and c not in ("sketch.line", "sketch.finish"):
            spoiled.add(sketch["name"])
        elif c == "construct.plane.at_angle" and (p["axis"], p["base"]) == ("Y", "YZ"):
            planes[p["name"]] = p["angle"]
        elif c == "joint.create":
            circle = {n: v for n, v in circles.items() if n not in spoiled}
            made = _joint(p, planes, circle)
            a, b = (p[k]["occurrence"].removesuffix(":1") for k in "ab")
            if made is None or b in parent:
                robot.unread.append(f"{p['name']}: " + (
                    "a second joint on the same part" if made else "a joint not known here; a hinge has to follow a "
                    "circle on both parts (Kit.hinge), not a number"))
                made = Joint("unread", ["0"])
            made.first = sum(j.width for j in robot.joints.values())
            robot.joints[p["name"]], parent[b] = made, (p["name"], a)
        elif c == "joint.limits" and p["joint"] in robot.joints:
            robot.joints[p["joint"]].limits = p.get("min"), p.get("max")
    for part in parent:
        way, at = [], part
        while at in parent and len(way) < len(parent):
            name, at = parent[at]
            way.insert(0, name)
        if at in parent:
            robot.unread.append(f"{part}: its joints go round in a circle")
            way = []
        robot.chain[part] = way


def _joint(p: dict, planes: dict, circles: dict) -> Joint | None:
    a, b = ({k: v for k, v in p[x].items() if k != "occurrence"} for x in "ab")
    if p.keys() - {"type", "name", "flip", "value", "values", "quiet", "a", "b"}:
        return None
    value, flip = [str(p.get("value", 0))], p.get("flip", False)
    if p["type"] == "planar" and flip and a == b == LOOSE and len(p["values"]) == 3:
        return Joint("loose", list(map(str, p["values"])))
    if p["type"] == "slider" and {"plane"} == a.keys() == b.keys() and not flip:
        angles = {planes.get(x["plane"]) for x in (a, b)}
        return Joint("slide", value, tuple(angles)) if len(angles) == 1 and None not in angles else None
    if p["type"] == "slider" and flip and a.get("z") and a.get("z") == b.get("z") and "point" in a and not a["z"][1]:
        return Joint("slide", value, (a["z"][0], a["z"][2]))
    if p["type"] != "revolute" or not flip and "sketch" in a:
        return None
    if a == b == UPRIGHT and flip:
        return Joint("table", value)
    middles = {circles.get(x.get("sketch")) for x in (a, b)}
    return Joint("turn", value, middles.pop()) if len(middles) == 1 and None not in middles else None


# --- shapes ---------------------------------------------------------------------------------------------------------
NEW = {"operation", "body_name", "name"}
KEYS = {"solid.box": NEW | {"corner", "length", "width", "height"},
        "solid.cylinder": NEW | {"base", "axis", "height", "diameter"},
        "solid.sphere": NEW | {"center", "diameter"}, "solid.torus": NEW | {"center", "major", "minor"},
        "solid.extrude": NEW | {"distance", "direction"}}
HARMLESS = {"parameters.add", "config.activate", "config.column", "config.rule", "appearance.assign", "document.units",
            "component.create", "component.activate", "component.move_bodies", "occurrence.ground", "joint.create",
            "joint.limits", "construct.plane.at_angle", "config.row", "sketch.finish"}


@dataclass
class _Piece:
    body: int
    corners: list[tuple]            # (x, z), a number or an array each
    r: "float | Array"
    y0: "float | Array"
    y1: "float | Array"
    there: "bool | Array" = True
    slab: bool = False              # one of a round thing's: the first of them, its middle, is the widest


class _Shapes:
    """The bodies of a robot as pieces, for `n` sets of sizes at once. Lists what it can't read in `unread`."""

    def __init__(self, robot: Robot, changed: dict[str, Array], n: int, unread: list[str] | None = None,
                 notes: list[str] | None = None):
        self.robot, self.n = robot, n
        self.unread, self.notes = [] if unread is None else unread, [] if notes is None else notes
        self.now = robot.sizes.work(changed)
        self.bodies: list[str] = []
        self.part: list[str] = []
        self.pieces: list[_Piece] = []
        self.no_size: dict[str, Array] = {}
        self.cut: set[frozenset] = set()
        self.drums: dict[int, tuple] = {}
        self.away: dict[int, set[str]] = defaultdict(set)           # body: the spots it doesn't stand at
        self.read(robot.commands, "root")
        for s, commands in robot.left.items():
            self.read(commands, f"Left {s}")
        for body, commands in robot.cores.items():
            if body in self.bodies:
                self.read(commands, self.part[self.bodies.index(body)])
        self.cores = {f"{b} core" for b in robot.cores}

    def len(self, text):
        return self.robot.sizes.also(text, self.now)

    def add(self, body: int, corners: list[tuple], r, y0, y1, there=True, slab=False):
        self.pieces.append(_Piece(body, corners, r, y0, y1, there, slab))

    # --- the commands
    def read(self, commands: Commands, home: str):
        sketch, lines, odd, active = {}, [], False, home
        boxes, rods, index = {}, {}, {}
        for c, p in commands:
            if c == "sketch.create":
                sketch, lines, odd = p, [], bool(p.keys() - {"plane", "name", "offset"})
            elif c == "sketch.line":
                lines.append(p)
            elif c == "component.create" and home == "root":
                active = p["name"] if p.get("activate") else active
                if p.get("parent", "root") != "root":
                    self.no(p["name"], "a part inside another part")
            elif c == "component.activate" and home == "root":
                active = p["component"]
            elif c == "component.move_bodies" and home == "root":
                for b in p["bodies"]:
                    if b in index:
                        self.part[index[b]] = p["component"]
            elif c == "config.row":
                self._stands(p, index)
            elif c == "solid.combine":
                self._room(p)
            elif c in KEYS and p["operation"] == "cut" and c in ("solid.box", "solid.cylinder"):
                self._cut(c, p, boxes, rods)
            elif c in KEYS:
                name = p.get("body_name", p.get("name", c))
                if name in self.bodies and not home.startswith("Left "):
                    self.no(name, "two bodies have this name")
                index[name] = b = len(self.bodies)
                self.bodies.append(name)
                self.part.append(active)
                texts = " ".join(str(v) for v in [*p.values(), sketch.get("offset"), *(q["points"] for q in lines)])
                if p.keys() - KEYS[c] or p["operation"] != "new" or (
                        self.robot.changing & set(re.findall(r"[A-Za-z_]\w*", texts))):
                    self.no(name, "drawn in a way not known here")
                    continue
                try:
                    if c == "solid.box":
                        boxes[name] = [self._box(b, p)]
                    elif c == "solid.cylinder":
                        rods[name] = [b, p, None]
                    elif c == "solid.extrude":
                        self._plate(b, p, sketch, lines, odd)
                    else:
                        (self._ball if c == "solid.sphere" else self._ring)(b, p)
                except Unreadable as e:
                    self.no(name, str(e))
            elif c.startswith("sketch."):
                odd = odd or c != "sketch.finish"
            elif c not in HARMLESS:
                self.no(p.get("body_name") or p.get("name") or "the drawing", f"{c} isn't known here")
        for name, made in boxes.items():
            for (x0, y0, z0), (x1, y1, z1) in made:
                self.add(index[name], [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], 0.0, y0, y1)
        for name, (b, p, bore) in rods.items():
            try:
                self._rod(b, p, bore)
            except Unreadable as e:
                self.no(name, str(e))

    def no(self, name: str, why: str):
        if f"{name}: {why}" not in self.unread:
            self.unread.append(f"{name}: {why}")

    def larger(self, name: str, why: str):
        if f"{name}: {why}" not in self.notes:
            self.notes.append(f"{name}: {why}")

    def size(self, body: int, *lengths):
        """These have to be more than nothing, or SolidCraft won't draw the body."""
        for v in lengths:
            if np.any(bad := ~(np.asarray(v) > 0)):
                name = f"{self.bodies[body]} has no size left"
                self.no_size[name] = self.no_size.get(name, False) | np.broadcast_to(bad, self.n)

    def _stands(self, p: dict, index: dict[str, int]):
        for k, gone in p["values"].items():
            if k.startswith("suppress:"):
                name = k[len("suppress:"):]
                if name not in index:
                    self.no(name, "something other than a body comes and goes with the position")
                elif gone:
                    self.away[index[name]].add(p["name"])

    def _room(self, p: dict):
        """Cut away around other bodies: those can't be in it. It stays as large as it was for everything else."""
        if p["operation"] == "cut" and p.get("keep_tools"):
            self.cut |= {frozenset((p["target"], t)) for t in p["tools"]}
        else:
            self.no(p.get("target", "the drawing"), "combined in a way not known here")

    def _cut(self, c: str, p: dict, boxes: dict, rods: dict):
        """What is cut away is only left out where that is easy; else the body is read larger than it is."""
        for t in p["targets"]:
            same = t in rods and c == "solid.cylinder" and all(
                p[k] == rods[t][1][k] for k in ("base", "axis", "height")) and rods[t][2] is None
            if same:
                rods[t][2] = p["diameter"]
            elif t in boxes and c == "solid.box":
                lo, hi = self._box(None, p)
                made = []
                for a, b in boxes[t]:
                    if np.all(lo[2] <= a[2] + TOUCH) and np.all(hi[2] >= b[2] - TOUCH):
                        made += self._minus(a, b, lo, hi)
                    else:
                        made.append((a, b))
                        self.larger(t, "a cut that doesn't go through isn't counted")
                boxes[t] = made
            else:
                self.larger(t, "a cut isn't counted")

    @staticmethod
    def _minus(a, b, lo, hi) -> list[tuple]:
        """A box less an upright hole through it, seen from above."""
        (x0, x1), (y0, y1) = ([np.clip(v[i], a[i], b[i]) for v in (lo, hi)] for i in (0, 1))
        made = [((a[0], a[1], a[2]), (x0, b[1], b[2])), ((x1, a[1], a[2]), (b[0], b[1], b[2])),
                ((x0, a[1], a[2]), (x1, y0, b[2])), ((x0, y1, a[2]), (x1, b[1], b[2]))]
        return [(p, q) for p, q in made if np.any((q[0] - p[0] > TOUCH) & (q[1] - p[1] > TOUCH))]

    # --- one body
    def _box(self, body: int | None, p: dict) -> tuple[list, list]:
        a = [self.len(v) for v in p["corner"]]
        long = [self.len(p[k]) for k in ("length", "width", "height")]
        if body is not None:
            self.size(body, *long)
        return a, [v + w for v, w in zip(a, long, strict=True)]

    def _plate(self, body: int, p: dict, sketch: dict, lines: list[dict], odd: bool):
        if (odd or len(lines) != 1 or not lines[0].get("closed") or lines[0].keys() - {"points", "closed", "ids"}
                or sketch.get("plane") != SIDE or p["direction"] != "symmetric"):
            raise Unreadable("its outline isn't one closed line of straight pieces in the side view")
        points = [(self.len(x), self.len(z)) for x, z in lines[0]["points"]]
        y, half = -self.len(sketch.get("offset", 0)), self.len(p["distance"]) / 2
        self.size(body, half)
        x, z = (np.stack([np.broadcast_to(np.asarray(q[i], float), self.n) for q in points]) for i in (0, 1))
        todo = np.ones(self.n, bool)
        while todo.any():               # cut into convex parts as the first set wants it, for all sets that suits
            k = int(np.argmax(todo))
            made = _convex(list(zip(x[:, k], z[:, k], strict=True)))
            if made is None:
                name = f"{self.bodies[body]}'s outline crosses itself"
                self.no_size[name] = self.no_size.get(name, np.zeros(self.n, bool)) | (np.arange(self.n) == k)
                todo[k] = False
                continue
            suits = todo & np.all([_turns(x[m], z[m]) for m in made], axis=0)
            suits[k] = True
            for m in made:
                self.add(body, [points[i] for i in m], 0.0, y - half, y + half, suits)
            todo &= ~suits

    def _rod(self, body: int, p: dict, bore: str | None):
        r, long, name = self.len(p["diameter"]) / 2, self.len(p["height"]), self.bodies[body]
        self.size(body, r, long)
        x, y, z = (self.len(v) for v in p["base"])
        inner = self.len(bore) / 2 if bore else None
        if p["axis"] == "Y":
            if bore:
                self.larger(name, "its hole counts as filled")
            return self.add(body, [(x, z)], r, y, y + long)
        if p["axis"] in ("X", "Z"):
            ux, uz = (1.0, 0.0) if p["axis"] == "X" else (0.0, 1.0)
            if p["axis"] == "Z":
                self.drums[body] = x, y, inner if bore else 0.0, r
        else:
            ux, uy, uz = (self.robot.sizes.also(v, self.now, None) for v in p["axis"])
            whole = np.hypot(ux, uz)
            if np.any(np.abs(uy) > 1e-9) or not np.all(whole > 0):
                raise Unreadable("a round bar that leans out of the side view")
            ux, uz = ux / whole, uz / whole

        def slab(low, high, y0, y1):
            self.add(body, [(x + ux * a - uz * o, z + uz * a + ux * o)
                            for a, o in ((0.0, low), (long, low), (long, high), (0.0, high))], 0.0, y + y0, y + y1,
                     slab=not bore)

        if bore:
            shares = SLABS[True]
            cuts = [(inner * a, inner * b, True) for a, b in zip(shares, shares[1:])]
            cuts += [(inner, (inner + r) / 2, False), ((inner + r) / 2, r, False)]
        else:
            shares = SLABS[bool(np.max(r) > 1.2)]
            cuts = [(r * a, r * b, False) for a, b in zip(shares, shares[1:])]
        for k, (y0, y1, hollow) in enumerate(cuts):
            out = np.sqrt(np.maximum(r * r - y0 * y0, 0))
            hole = np.sqrt(np.maximum(inner * inner - y1 * y1, 0)) if hollow else None
            for low, high in ((-out, -hole), (hole, out)) if hollow else ((-out, out),):
                if k == 0:
                    slab(low, high, -y1, y1)
                else:
                    slab(low, high, y0, y1)
                    slab(low, high, -y1, -y0)

    def _ball(self, body: int, p: dict):
        (x, y, z), r = (self.len(v) for v in p["center"]), self.len(p["diameter"]) / 2
        self.size(body, r)
        for y0, y1 in _both_sides(SLABS[True]):
            self.add(body, [(x, z)], r * math.sqrt(1 - min(abs(y0), abs(y1)) ** 2 * (y0 * y1 > 0)), y + r * y0,
                     y + r * y1, slab=True)

    def _ring(self, body: int, p: dict):
        (x, y, z), big, r = (self.len(v) for v in p["center"]), self.len(p["major"]), self.len(p["minor"])
        self.size(body, r, big - r)
        self.larger(self.bodies[body], "the hole in the ring counts as filled")
        out = big + r
        for y0, y1 in _both_sides(SLABS[True]):
            half = out * math.sqrt(1 - min(abs(y0), abs(y1)) ** 2 * (y0 * y1 > 0))
            flat = np.maximum(half - r, 0)
            self.add(body, [(x - flat, z), (x + flat, z)], np.minimum(r, half), y + out * y0, y + out * y1,
                     slab=True)


def _both_sides(shares: tuple) -> list[tuple[float, float]]:
    """The slabs of something round, from right to left; the middle one is whole."""
    outer = list(zip(shares[1:], shares[2:]))
    return [(-shares[1], shares[1]), *outer, *((-b, -a) for a, b in outer)]


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _turns(x: Array, z: Array) -> Array:
    """Per set, whether these corners (first axis) go round to the left all the way."""
    p = list(zip(x, z, strict=True))
    n = len(p)
    ways = [_cross(p[i], p[(i + 1) % n], p[(i + 2) % n]) for i in range(n)]
    return np.all([w >= -1e-9 for w in ways], axis=0) & (sum(ways) > 0)


def _convex(p: list[tuple]) -> list[list[int]] | None:
    """An outline cut into convex parts, as corner numbers going round to the left. None: it crosses itself."""
    n = len(p)
    left = [i for i in range(n) if math.dist(p[i], p[i - 1]) > 1e-9]
    if sum(p[i][0] * p[j][1] - p[j][0] * p[i][1] for i, j in zip(left, left[1:] + left[:1])) < 0:
        left.reverse()
    sides = list(zip(left, left[1:] + left[:1]))
    for (a, b), (c, d) in combinations(sides, 2):
        if len({a, b, c, d}) == 4 and (_cross(p[a], p[b], p[c]) * _cross(p[a], p[b], p[d]) < 0
                                       and _cross(p[c], p[d], p[a]) * _cross(p[c], p[d], p[b]) < 0):
            return None
    if _turns(*np.array([p[i] for i in left]).T):
        return [left]
    made = []
    while len(left) > 2:
        for k in range(len(left)):
            a, b, c = left[k - 1], left[k], left[(k + 1) % len(left)]
            turn = _cross(p[a], p[b], p[c])
            inside = [q for q in left if q not in (a, b, c) and min(
                _cross(p[a], p[b], p[q]), _cross(p[b], p[c], p[q]), _cross(p[c], p[a], p[q])) > 1e-12]
            if turn > 1e-9 and not inside:
                made.append([a, b, c])
            if turn > 1e-9 and not inside or abs(turn) <= 1e-9:     # an ear, or a corner on a straight line
                left.pop(k)
                break
        else:
            return None
    return made or None


# --- checking -------------------------------------------------------------------------------------------------------
@dataclass
class Hit:
    """Two bodies that meet, per set: how deep (0: not at all) and, in a move, from where to where (0 to 1)."""
    depth: Array
    start: Array
    end: Array


@dataclass
class Found:
    """What `check` found, an entry per set of sizes. `hits`, `accepted` and `touches` go by (move or position, body,
    body); `touches` are meant ones that go into each other by less than `MEANT`."""
    unread: list[str]
    notes: list[str]
    sizes: dict[str, Array]
    refused: dict[str, Array]                       # a rule of the drawing, or what can't be worked out: broken?
    stage: Array                                    # REFUSED, POSITION, MOVE or CLEAR
    depth: Array                                    # in: the deepest hit; stops at the first ones without `every`
    gap: Array                                      # in: the least room in any move, `near` or more counts as `near`
    hits: dict[tuple[str, str, str], Hit]
    accepted: dict[tuple[str, str, str], Hit]
    touches: dict[tuple[str, str, str], Hit]
    gaps: dict[str, tuple[Array, list]]             # per move: the least room, and between which two (with `every`)
    by_spot: dict[str, dict[str, Array]]            # the next three for each position
    by_move: dict[str, dict[str, Array]]            # and for each move; nan: the set didn't get through the moves
    top: Array                                      # in, over all positions and moves: the robot's highest point
    out: Array                                      # the furthest past the frame's front or back, bumpers not counted
    floor: Array                                    # the least room over the carpet, but for wheels and bumpers

    @property
    def clear(self) -> Array:
        """Sets with nothing wrong. Never one of a robot that couldn't all be read."""
        return (self.stage == CLEAR) & (not self.unread)


def check(robot: Robot, sets: dict[str, Array] | None = None, near: float = 1.0, every: bool = False) -> Found:
    """Positions and moves for these sets of sizes (one set, as drawn, if there are none). A set stops at its first
    fault, unless `every`. `near`: gaps are measured up to this, in; 0 is quickest and only says clear or not."""
    sets = {n: np.atleast_1d(np.asarray(v, float)) for n, v in (sets or {}).items()}
    if counts := [n for n in sets if robot.sizes.kinds.get(n, LENGTH) == PLAIN]:
        raise ValueError(f"{', '.join(counts)}: a plain number can change what is drawn; draw the robot again with it")
    n = {len(v) for v in sets.values()} or {1}
    if len(n) > 1:
        raise ValueError("every size needs as many values as the others")
    n = n.pop()
    out = Found(list(robot.unread), list(robot.notes), {}, {}, np.full(n, CLEAR), np.zeros(n), np.full(n, float(near)),
                {}, {}, {}, {m.name: (np.full(n, float(near)), [None] * n) for m in robot.moves}, {}, {},
                np.full(n, -np.inf), np.full(n, -np.inf), np.full(n, np.inf))
    for k in range(0, n, CHUNK):
        at = np.arange(k, min(k + CHUNK, n))
        _Check(robot, {s: v[at] for s, v in sets.items()}, out, at, n, near, every).run()
    out.unread = list(dict.fromkeys(out.unread))
    return out


class _Check:
    """One chunk of sets. A pose of a part is (cos, sin, x, z); joint values are rows, one per joint value."""

    def __init__(self, robot: Robot, changed: dict[str, Array], out: Found, at: Array, total: int, near: float,
                 every: bool):
        self.robot, self.changed, self.out, self.at, self.total = robot, changed, out, at, total
        self.near, self.every, self.n = near, every, len(at)
        self.shapes = s = _Shapes(robot, changed, self.n, out.unread)
        self.live = np.ones(self.n, bool)
        self.corners = np.array([len(p.corners) for p in s.pieces])
        k = max(self.corners, default=1)
        full = [[*p.corners, *[p.corners[-1]] * (k - len(p.corners))] for p in s.pieces]

        def grid(values) -> Array:
            return np.stack([np.broadcast_to(np.asarray(v, float), self.n) for v in values])

        self.x, self.z = (np.stack([grid(c[i][a] for c in full) for i in range(k)], axis=-1) for a in (0, 1))
        self.r, self.y0, self.y1 = (grid(getattr(p, a) for p in s.pieces) for a in ("r", "y0", "y1"))
        self.there = grid(p.there for p in s.pieces) > 0
        self.cx, self.cz = self.x.mean(-1), self.z.mean(-1)
        self.reach = np.hypot(self.x - self.cx[..., None], self.z - self.cz[..., None]).max(-1) + self.r
        self.body = np.array([p.body for p in s.pieces])
        self.wider = np.array([next(i for i, q in enumerate(s.pieces) if q.body == p.body) if p.slab else k
                               for k, p in enumerate(s.pieces)])
        self.parts = list(dict.fromkeys(s.part))
        self.of = np.array([self.parts.index(s.part[b]) for b in self.body])                    # piece: its part
        self.chains = [[robot.joints[j] for j in robot.chain.get(p, ())] for p in self.parts]
        self.middle = {j.first: [self.wide(self.len(v)) for v in j.at]
                       for j in robot.joints.values() if j.kind == "turn"}

    def len(self, text, now=None, kind=LENGTH) -> Array:
        return self.robot.sizes.also(text, now or self.shapes.now, kind)

    def wide(self, v) -> Array:
        return np.broadcast_to(np.asarray(v, float), self.n)

    # --- joints
    def state(self, values: dict[str, str], now: dict | None = None) -> Array:
        """A row per joint value, for joints named as a move names them; the rest is as the drawing shows it."""
        rows = []
        for name, j in self.robot.joints.items():
            for i, text in enumerate(j.values):
                turn = j.kind in ("turn", "table") or i == 2
                text = values.get(f"{name}:{i}" if j.kind == "loose" else name, text)
                v = 0 if j.kind == "unread" else self.len(text, now, ANGLE if turn else LENGTH)
                rows.append(self.wide(v))
        return np.array(rows).reshape(-1, self.n)

    def pose(self, part: int, state: Array, at: Array | slice = slice(None)) -> tuple:
        turn, x, z = (np.zeros(state.shape[1:]) for _ in range(3))
        for j in self.chains[part]:
            v, dt = state[j.first], 0.0
            if j.kind == "loose":
                dx, dz, dt = v, state[j.first + 1], state[j.first + 2]
            elif j.kind == "turn":
                px, pz = (m[at] for m in self.middle[j.first])
                c, s, dt = np.cos(np.radians(v)), np.sin(np.radians(v)), v
                dx, dz = px - c * px + s * pz, pz - s * px - c * pz
            elif j.kind == "slide":
                ux, uz = self.way(j)
                dx, dz = v * (ux[at] if np.ndim(ux) else ux), v * (uz[at] if np.ndim(uz) else uz)
            else:
                continue                                            # `around` looks at a table that turns
            c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
            x, z, turn = x + c * dx - s * dz, z + s * dx + c * dz, turn + dt
        return np.cos(np.radians(turn)), np.sin(np.radians(turn)), x, z

    def turned(self, part: int, x: Array, z: Array, state: Array, at: Array | slice = slice(None)) -> tuple:
        """Corners (set, corner) of a part's pieces, where the joints put them."""
        c, s, dx, dz = (v[:, None] for v in self.pose(part, state, at))
        return c * x - s * z + dx, s * x + c * z + dz

    def placed(self, x: Array, z: Array, state: Array) -> tuple:
        """The same for all pieces (piece, set, corner)."""
        out = np.empty((2, *x.shape))
        for part in range(len(self.parts)):
            mine = self.of == part
            out[:, mine] = self.turned(part, x[mine], z[mine], state)
        return out[0], out[1]

    def way(self, j: Joint) -> tuple:
        if len(j.at) == 1:
            down = np.radians(self.len(j.at[0], kind=ANGLE))
            return np.cos(down), -np.sin(down)
        return j.at[0] / math.hypot(*j.at), j.at[1] / math.hypot(*j.at)

    def carried(self, a: Array, b: Array) -> Array:
        """The furthest a point of each piece goes from joint values `a` to `b`: (joints left out at the frame's end,
        piece, set)."""
        deep = max(map(len, self.chains), default=0) + 1
        out = np.zeros((deep, len(self.body), self.n))
        for part, chain in enumerate(self.chains):
            mine = np.flatnonzero(self.of == part)

            def far(k: int, x, z, chain=chain, mine=mine) -> Array:
                """How far these pieces can be from (x, z), carried by the joints from the k-th on."""
                if k == len(chain):
                    return np.hypot(self.cx[mine] - x, self.cz[mine] - z) + self.reach[mine]
                j = chain[k]
                if j.kind == "turn":
                    px, pz = self.middle[j.first]
                    return np.hypot(px - x, pz - z) + far(k + 1, px, pz)
                if j.kind == "loose":
                    ends = (np.hypot(s[j.first] - x, s[j.first + 1] - z) for s in (a, b))
                    return np.maximum(*ends) + far(k + 1, 0, 0)
                return far(k + 1, x, z) + np.maximum(*(np.abs(s[j.first]) for s in (a, b))) * (j.kind == "slide")

            for k in reversed(range(len(chain))):
                j, d = chain[k], np.abs(b - a)
                if j.kind == "turn":
                    go = np.radians(d[j.first]) * far(k + 1, *self.middle[j.first])
                elif j.kind == "loose":
                    go = np.hypot(d[j.first], d[j.first + 1]) + np.radians(d[j.first + 2]) * far(k + 1, 0, 0)
                else:
                    go = d[j.first] * (j.kind == "slide")
                out[k][mine] = out[k + 1][mine] + go
        return out

    # --- which pairs
    def pairs(self):
        """Pairs of pieces to compare, i < j, with what their bodies are to each other."""
        robot, names = self.robot, self.shapes.bodies
        nb = len(names)
        self.free, self.meant, self.near_by = (np.zeros((nb, nb), bool) for _ in range(3))
        fields = [p in robot.parts for p in self.shapes.part]
        for i, j in combinations(range(nb), 2):
            two, a, b = frozenset((names[i], names[j])), self.shapes.part[i], self.shapes.part[j]
            free = not (fields[i] and fields[j]) and two not in robot.welded and not (a == b and two in self.shapes.cut)
            free &= not (a != b and a.startswith("Left") and b.startswith("Left"))
            if core := two & self.shapes.cores:                     # it only has to stay out of what squeezes the piece
                free &= a != b and frozenset(n.removesuffix(" core") if n in core else n for n in two) in robot.squeezed
            self.free[i, j] = self.free[j, i] = free
            self.meant[i, j] = self.meant[j, i] = two in robot.contacts
            self.near_by[i, j] = self.near_by[j, i] = a != b and bool(
                core or robot.close(names[i], names[j]))
        i, j = np.triu_indices(len(self.body), 1)
        i, j = (v[self.free[self.body[i], self.body[j]]] for v in (i, j))
        apart = self.sideways(i, j)
        # where the middle of a round thing is as near from right to left, its narrower slabs can't be what is met first
        first = np.ones(len(i), bool)
        for a, b in ((i, j), (j, i)):
            k = np.flatnonzero(self.wider[a] != a)
            first[k] &= (self.sideways(self.wider[a[k]], b[k]) > apart[k] + 1e-9).any(1)
        i, j, apart = i[first], j[first], apart[first]
        both = self.there[i] & self.there[j] & self.live
        keep = (both & (apart < max(self.near, LEAST))).any(1)
        self.i, self.j, self.apart, self.both = i[keep], j[keep], apart[keep], both[keep]
        self.share = np.array([[next((k for k, (p, q) in enumerate(zip(a, b)) if p is not q), min(len(a), len(b)))
                                for b in self.chains] for a in self.chains])

    def sideways(self, i: Array, j: Array) -> Array:
        """How far apart these pieces are from right to left; below 0 they overlap that way."""
        return np.maximum(self.y0[i], self.y0[j]) - np.minimum(self.y1[i], self.y1[j])

    def standing(self, spot: str) -> Array:
        """Per body, whether it stands there at this position; what is only drawn for moves doesn't."""
        return np.array([spot not in self.shapes.away[b] and not p.startswith("Left ") and n not in self.shapes.cores
                         for b, (p, n) in enumerate(zip(self.shapes.part, self.shapes.bodies, strict=True))])

    # --- measuring
    def look(self, q: Array, n: Array, state: Array) -> tuple[Array, Array]:
        """Pairs `q` of sets `n` with the joints at `state`: their distance in the side view, below 0 how deep they are
        in each other, and the same from right to left."""
        flat, corners = np.zeros(len(q)), 1000 * self.corners[self.i[q]] + self.corners[self.j[q]]
        for kind in np.unique(corners):                             # alike in corners, so none is counted twice
            alike = np.flatnonzero(corners == kind)
            for at in np.array_split(alike, len(alike) // LOOKS + 1):
                m, shapes = n[at], []
                for p, many in zip((self.i[q[at]], self.j[q[at]]), divmod(kind, 1000), strict=True):
                    x, z = np.empty((2, len(at), many))
                    for part in np.unique(self.of[p]):
                        k = np.flatnonzero(self.of[p] == part)
                        x[k], z[k] = self.turned(part, self.x[p[k], m[k], :many], self.z[p[k], m[k], :many],
                                                 state[:, at[k]], m[k])
                    shapes.append((x, z, self.r[p, m]))
                flat[at] = _apart(*shapes)
        side = self.apart[q, n]
        if self.shapes.drums and (into := np.flatnonzero((flat < 0) & (side < 0))).size:
            flat[into[self.beside(q[into], n[into], state[:, into])]] = LEAST * 2
        return flat, side

    def beside(self, q: Array, n: Array, state: Array) -> Array:
        """Whether an upright drum really passes the other body, seen from above: its slabs are too big for that."""
        out = np.zeros(len(q), bool)
        for a, b in ((self.i, self.j), (self.j, self.i)):
            for k in np.flatnonzero([p in self.shapes.drums for p in self.body[a[q]]]):
                p, o, m = a[q[k]], b[q[k]], n[k]
                poses = [self.pose(self.of[v], state[:, [k]], m[None]) for v in (p, o)]
                if any(abs(s[0]) > 1e-9 or abs(x[0]) > 1e-9 for _, s, x, _ in poses):
                    continue
                cx, cy, inner, outer = (self.wide(v)[m] for v in self.shapes.drums[self.body[p]])
                x0, x1 = self.x[o, m].min() - self.r[o, m] - cx, self.x[o, m].max() + self.r[o, m] - cx
                y0, y1 = self.y0[o, m] - cy, self.y1[o, m] - cy
                out[k] |= (math.hypot(max(x0, -x1, 0), max(y0, -y1, 0)) >= outer - TOUCH or
                           math.hypot(max(abs(x0), abs(x1)), max(abs(y0), abs(y1))) <= inner + TOUCH)
        return out

    def note(self, where: str, q: Array, n: Array, deep: Array, start: Array, touches: bool = False) -> Array:
        """Writes hits down. Returns which of them count: not accepted, not just a meant touch."""
        names, counts = self.shapes.bodies, np.ones(len(q), bool)
        a, b = self.body[self.i[q]], self.body[self.j[q]]
        two = np.minimum(a, b) * len(names) + np.maximum(a, b)
        for t in np.unique(two):
            mine, (x, y) = two == t, sorted((names[t // len(names)], names[t % len(names)]))
            ok = {(where, x, y), (where, y, x)} & self.robot.accepted.keys()
            into = self.out.touches if touches else self.out.accepted if ok else self.out.hits
            counts[mine] = not ok and not touches
            if (where, x, y) not in into:
                into[where, x, y] = Hit(np.zeros(self.total), np.full(self.total, np.inf), np.full(self.total, -np.inf))
            hit, at = into[where, x, y], self.at[n[mine]]
            np.maximum.at(hit.depth, at, np.maximum(deep[mine], 1e-9))
            np.minimum.at(hit.start, at, start[mine])
            np.maximum.at(hit.end, at, start[mine])
        np.maximum.at(self.out.depth, self.at[n[counts]], deep[counts])
        return counts

    # --- the three steps
    def run(self):
        self.rules()
        if self.live.any() and len(self.body):
            self.pairs()
            self.positions()
            keep = self.live.copy()
            if self.live.any() and self.robot.moves:
                self.moves()
                self.outside()
            self.out.stage[self.at[keep & ~self.live]] = MOVE

    def stop(self, bad: Array, stage: int):
        """These sets have a fault: they go no further, unless every fault is asked for."""
        at = self.at[bad]
        self.out.stage[at] = np.minimum(self.out.stage[at], stage)
        if not self.every or stage == REFUSED:
            self.live &= ~bad

    def rules(self):
        """The design's own rules, sizes that can't be worked out, and joints past their ends."""
        now, bad = self.shapes.now, {}
        for name, v in now.items():
            self.out.sizes.setdefault(name, np.empty(self.total))[self.at] = v
            if name != "show" and not np.all(np.isfinite(v)) and not any(k.endswith("worked out") for k in bad):
                bad[f"{name} can't be worked out"] = ~np.isfinite(self.wide(v))
        for c, p in self.robot.commands:
            for rule in p["rules"] if c == "config.rule" else ():
                effect = rule["effect"]
                if effect["type"] == "parameter_range":
                    v, kind = now[effect["parameter"]], self.robot.sizes.kinds[effect["parameter"]]
                    low, high = (self.len(effect[k], kind=kind) for k in ("minimum", "maximum"))
                    bad[rule["name"]] = np.logical_not((v >= low - 1e-6) & (v <= high + 1e-6))
                elif effect.get("parameter") != "show":
                    self.out.unread.append(f"the rule {rule['name']!r}")
        self.rows = [self.robot.sizes.work({**self.changed, "show": k}) for k in range(1, len(self.robot.spots) + 1)]
        self.states = [self.state({}, now) for now in self.rows]
        rows = dict(zip(self.robot.spots, self.rows, strict=True))
        self.legs = [[self.state(p, rows[m.place or self.robot.spots[0]]) for p in m.points] for m in self.robot.moves]
        every = [*self.states, *(s for m in self.legs for s in m)]
        for name, j in self.robot.joints.items():
            for text, sign in zip(j.limits or (), (-1, 1), strict=False):
                if text is not None and j.kind != "unread":
                    end = self.len(text, kind=ANGLE if j.kind != "slide" else LENGTH)
                    past = np.any([sign * (s[j.first] - end) > 1e-6 for s in every], axis=0)
                    bad[f"{name} goes past its end"] = bad.get(f"{name} goes past its end", False) | past
        for why, broken in {**bad, **self.shapes.no_size}.items():
            broken = np.broadcast_to(broken, self.n)
            if broken.any():
                self.out.refused.setdefault(why, np.zeros(self.total, bool))[self.at] = broken
                self.stop(broken, REFUSED)

    def positions(self):
        same = self.of[self.i] == self.of[self.j]
        for k, spot in enumerate(self.robot.spots):
            state, stands = self.states[k], self.standing(spot)
            for j in self.robot.joints.values():
                if j.kind == "table" and np.any(np.abs(state[j.first]) > 1e-9):
                    self.out.unread.append(f"{spot}: seen from the side with the table turned")
            x, z = self.placed(self.x, self.z, state)
            low, high = ((x.min(-1) - self.r, z.min(-1) - self.r), (x.max(-1) + self.r, z.max(-1) + self.r))
            self.measure(self.out.by_spot, spot, stands, low, high)
            use = stands[self.body[self.i]] & stands[self.body[self.j]]
            if k and not self.shapes.away:
                use &= ~same                                        # one part's own bodies: once is enough
            i, j = self.i, self.j
            near = self.both & self.live & use[:, None] & (self.apart < -TOUCH)
            for a in (0, 1):
                near &= (low[a][i] < high[a][j]) & (low[a][j] < high[a][i])
            q, n = np.nonzero(near)
            flat, side = self.look(q, n, state[:, n])
            deep = np.minimum(-flat, -side)
            hit = deep > TOUCH
            counts = self.note(spot, q[hit], n[hit], deep[hit], np.zeros(hit.sum()))
            bad = np.zeros(self.n, bool)
            bad[n[hit][counts]] = True
            self.stop(bad, POSITION)

    def outside(self):
        """The robot's outside all along the moves, for the sets still in them. A turn is looked at every 4 degrees: a
        point 30 in from the hinge can be 0.02 in further out between two looks."""
        k = np.flatnonzero(self.live)
        turns = [j.first + 2 * (j.kind == "loose") for j in self.robot.joints.values() if j.kind in ("loose", "turn")]
        for move, legs in zip(self.robot.moves, self.legs, strict=True):
            for a, b in zip(legs, legs[1:]) if len(k) else ():
                n = max(1, math.ceil(np.abs(b - a)[turns][:, k].max(initial=0) / 4)) + 1
                t, at = np.linspace(0, 1, n), np.repeat(k, n)
                state = (a[:, k, None] * (1 - t) + b[:, k, None] * t).reshape(len(a), -1)
                low, high = np.empty((2, 2, len(self.body), len(k)))
                for part in range(len(self.parts)):
                    mine = np.flatnonzero(self.of == part)
                    for i, v in enumerate(self.turned(part, self.x[mine][:, at], self.z[mine][:, at], state, at)):
                        ends = v.min(-1) - self.r[mine][:, at], v.max(-1) + self.r[mine][:, at]
                        low[i, mine] = ends[0].reshape(-1, len(k), n).min(-1)
                        high[i, mine] = ends[1].reshape(-1, len(k), n).max(-1)
                stands = self.standing(move.place or self.robot.spots[0])
                self.measure(self.out.by_move, move.name, stands, low, high, k)

    def measure(self, by: dict, spot: str, stands: Array, low: tuple, high: tuple, sets: Array | slice = slice(None)):
        """The robot's outside at a position or along a move: `compare.py` leaves out the same bodies."""
        robot, body = self.robot, [self.shapes.bodies[b] for b in self.body]
        own = stands[self.body] & [self.shapes.part[b] not in robot.parts and n not in robot.pieces
                                   for b, n in zip(self.body, body, strict=True)]
        frame = self.wide(self.shapes.now.get("frame_front", np.nan))[sets]
        bumper, wheel = (np.array([n.startswith(v) for n in body]) for v in ("Bumper", "Wheel"))

        def most(v: Array, which: Array) -> Array:
            return np.where(self.there[:, sets] & which[:, None], v, -np.inf).max(0)

        here = by.setdefault(spot, {k: np.full(self.total, np.nan) for k in ("top", "out", "floor")})
        bare = own & ~bumper
        for k, worse, v in (("top", np.fmax, most(high[1], own)),
                            ("out", np.fmax, np.maximum(most(high[0], bare), most(-low[0], bare)) - frame),
                            ("floor", np.fmin, -most(-low[1], bare & ~wheel))):
            for into in (here[k], getattr(self.out, k)):
                into[self.at[sets]] = worse(into[self.at[sets]], v)

    def moves(self):
        """Every move's legs: first the middle of each, then halves for as long as a pair could have met there, or come
        closer than the least gap known."""
        i, j, body = self.i, self.j, self.body
        spans = [(m, k) for m, s in enumerate(self.legs) for k in range(len(s) - 1)]
        a, b = (np.array([self.legs[m][k + e] for m, k in spans]) for e in (0, 1))              # leg, joint value, set
        move, first = (np.array(v) for v in zip(*spans, strict=True))
        many = np.array([len(s) - 1 for s in self.legs])
        best = np.full((len(self.legs), self.n), float(self.near))
        meant, close = self.meant[body[i], body[j]], self.near_by[body[i], body[j]]
        names = self.shapes.bodies
        known = np.zeros((len(self.legs), len(i)), bool)            # accepted: such a pair's room isn't counted
        for m, v in enumerate(self.robot.moves):
            for where, x, y in self.robot.accepted:
                if where == v.name:
                    known[m] |= [{names[p], names[q]} == {x, y} for p, q in zip(body[i], body[j], strict=True)]
        share = self.share[self.of[i], self.of[j]]
        todo, tables = [], [t for t in self.robot.joints.values() if t.kind == "table"]
        for g, (m, _) in enumerate(spans):
            use = self.used(self.robot.moves[m])
            if turning := [t for t in tables if np.any(np.abs([a[g][t.first], b[g][t.first]]) > 1e-9)]:
                self.around(self.robot.moves[m], a[g], b[g], turning, use, best[m])
                continue
            far = self.carried(a[g], b[g])
            travel = far[share, i] + far[share, j]
            mid = (a[g] + b[g]) / 2
            cx, cz = (v[..., 0] for v in self.placed(self.cx[..., None], self.cz[..., None], mid))
            room = np.where(meant | close, LEAST, max(self.near, LEAST))[:, None]
            near = self.both & self.live & use[:, None] & (
                np.hypot(cx[i] - cx[j], cz[i] - cz[j]) - self.reach[i] - self.reach[j] - travel / 2 <= room)
            q, n = np.nonzero(near)
            todo.append((q, n, np.full(len(q), g), np.full(len(q), 0.5), travel[q, n]))
        if not todo:
            return
        q, n, g, t, travel = (np.concatenate(v) for v in zip(*todo, strict=True))
        h = 0.5
        while len(q):
            far, m, state = travel * h, move[g], (a[g, :, n] * (1 - t)[:, None] + b[g, :, n] * t[:, None]).T
            flat, side = self.look(q, n, state)
            con, run, where = meant[q], close[q], (first[g] + t) / many[m]
            deep = np.minimum(-flat, -side)
            gap = np.where(side <= 0, flat, np.where(flat <= 0, side, np.hypot(flat, side)))
            low = np.where(side <= 0, flat - far, np.hypot(np.maximum(flat - far, 0), side))
            hit = np.where(con, deep > MEANT, gap <= LEAST)
            bad = np.zeros(self.n, bool)
            for v in np.unique(m):
                name, here = self.robot.moves[v].name, m == v
                light = here & con & ~hit & (deep > TOUCH)
                self.note(name, q[light], n[light], deep[light], where[light], touches=True)
                here = np.flatnonzero(here & hit)
                bad[n[here[self.note(name, q[here], n[here], np.maximum(deep[here], 0), where[here])]]] = True
            self.stop(bad, MOVE)
            if self.near:
                room = ~con & ~run & (travel > 0) & ~known[m, q]
                better = np.flatnonzero(room & (gap < best[m, n]))
                np.minimum.at(best, (m[better], n[better]), np.maximum(gap[better], 0))
                if self.every:
                    for e in better[np.maximum(gap[better], 0) <= best[m[better], n[better]]]:
                        self.out.gaps[self.robot.moves[m[e]].name][1][self.at[n[e]]] = tuple(
                            names[body[v[q[e]]]] for v in (i, j))
                more = np.where(room, low < best[m, n] - FINE, False)
            else:
                more = np.zeros(len(q), bool)
            more |= np.where(con, (low < 0) & (far > RUB / 2), (low <= LEAST) & (far > LEAST / 2))
            more &= ~hit | (self.every & (far > FINE * 2))
            more &= self.live[n]
            h /= 2
            q, n, g, travel = (np.repeat(v[more], 2) for v in (q, n, g, travel))
            t = np.repeat(t[more], 2) + np.tile([-h, h], int(more.sum()))
        self.out.gap[self.at] = np.minimum(self.out.gap[self.at], best.min(0))
        for m, v in enumerate(self.robot.moves):
            self.out.gaps[v.name][0][self.at] = best[m]

    def used(self, move: Move) -> Array:
        """Which pairs of pieces a move compares."""
        shapes, robot = self.shapes, self.robot
        stands = self.standing(move.place or robot.spots[0]) | np.isin(shapes.bodies, list(shapes.cores))
        if move.left:
            stands |= [p == f"Left {move.left}" for p in shapes.part]
            gone = robot.gone.get(move.left, set(robot.pieces))
            stands &= [b.removesuffix(" core") not in gone for b in shapes.bodies]
        skip = {frozenset(p) for p in move.skip}
        part = ["Left" if p.startswith("Left ") else p for p in self.parts]
        may = np.array([[a != b and frozenset((a, b)) not in skip for b in part] for a in part])
        squeezed = np.array([[frozenset((a, b)) in robot.squeezed for b in shapes.bodies] for a in shapes.bodies])
        a, b = self.body[self.i], self.body[self.j]
        return stands[a] & stands[b] & ~squeezed[a, b] & may[self.of[self.i], self.of[self.j]]

    def around(self, move: Move, a: Array, b: Array, turning: list[Joint], use: Array, best: Array):
        """Part of a move in which a table turns: each piece on it sweeps a ring about the upright through the middle,
        taken all the way round. Anything else that moves meanwhile can't be read."""
        rest = np.ones(len(a), bool)
        rest[[t.first for t in turning]] = False
        if np.any(np.abs(a[rest] - b[rest]) > 1e-9) or any(c.index(t) for t in turning for c in self.chains if t in c):
            self.out.unread.append(f"{move.name}: a table turns while something else moves, or on something that moves")
            return
        x, z = self.placed(self.x, self.z, a)
        x0, x1, z0, z1 = x.min(-1) - self.r, x.max(-1) + self.r, z.min(-1) - self.r, z.max(-1) + self.r
        near = np.hypot(np.maximum(np.maximum(x0, -x1), 0), np.maximum(np.maximum(self.y0, -self.y1), 0))
        out = np.hypot(np.maximum(abs(x0), abs(x1)), np.maximum(abs(self.y0), abs(self.y1)))
        for d, (cx, cy, inner, outer) in self.shapes.drums.items():
            if not np.any(cx) and not np.any(cy):
                near[self.body == d], out[self.body == d] = inner, outer
        on = np.array([any(t in c for t in turning) for c in self.chains])[self.of]
        i, j = self.i, self.j
        q = np.flatnonzero(use & (on[i] != on[j]))
        i, j = i[q], j[q]
        flat = np.maximum(near[i], near[j]) - np.minimum(out[i], out[j])
        up = np.maximum(z0[i], z0[j]) - np.minimum(z1[i], z1[j])
        gap = np.where((flat > 0) & (up > 0), np.hypot(flat, up), np.maximum(flat, up))
        con = self.meant[self.body[i], self.body[j]][:, None]
        p, n = np.nonzero(self.both[q] & self.live & np.where(con, gap < -MEANT, gap <= LEAST))
        counts = self.note(move.name, q[p], n, np.maximum(-gap[p, n], 0), np.zeros(len(p)))
        bad = np.zeros(self.n, bool)
        bad[n[counts]] = True
        self.stop(bad, MOVE)
        best[:] = np.minimum(best, np.where(con | ~self.both[q], np.inf, np.maximum(gap, 0)).min(0, initial=np.inf))


def _apart(one: tuple, two: tuple) -> Array:
    """Between two convex outlines, row by row: how far apart, or below 0 how deep they are in each other. Each is
    corners (row, corner) forward and up, and a rounding radius."""
    deep, near = np.full(len(one[0]), -np.inf), np.full(len(one[0]), np.inf)
    for (px, pz, _), (qx, qz, _) in ((one, two), (two, one)):
        for i in range(px.shape[1]) if px.shape[1] > 1 or qx.shape[1] == 1 else ():
            k = i - 1
            ex, ez = (px[:, i] - px[:, k])[:, None], (pz[:, i] - pz[:, k])[:, None]
            wx, wz, long = qx - px[:, [k]], qz - pz[:, [k]], ex * ex + ez * ez
            some = long[:, 0] > 1e-18                               # an outline with fewer corners repeats its last
            side = ((wx * ez - wz * ex) / np.sqrt(long + ~some[:, None])).min(1)
            deep = np.where(some, np.maximum(deep, side), deep)     # all of the other beyond this side: apart
            t = np.clip((wx * ex + wz * ez) / (long + ~some[:, None]), 0, 1)
            near = np.minimum(near, ((wx - t * ex) ** 2 + (wz - t * ez) ** 2).min(1))
    return np.where((deep < 0) & np.isfinite(deep), deep, np.sqrt(near)) - one[2] - two[2]


# --- telling --------------------------------------------------------------------------------------------------------
def lines(found: Found, k: int = 0) -> list[str]:
    """One set in words; check it with `every`."""
    out = [f"NOT READ, so never clear: {u}" for u in found.unread]
    out += [f"refused: {why}" for why, bad in found.refused.items() if bad[k]]
    for title, hits in (("", found.hits), ("accepted: ", found.accepted), ("meant to touch: ", found.touches)):
        for (where, a, b), h in hits.items():
            if h.depth[k]:
                way = f", from {h.start[k]:.0%} to {h.end[k]:.0%} of the way" if h.end[k] else ""
                out.append(f"{title}{where}: {a} is {h.depth[k]:.3f} in into {b}{way}")
    for name, (gap, pair) in found.gaps.items():
        if pair[k]:
            out.append(f"{name}: smallest gap {gap[k]:.2f} in, {pair[k][0]} to {pair[k][1]}")
    return out + (["clear"] if found.clear[k] else [])
