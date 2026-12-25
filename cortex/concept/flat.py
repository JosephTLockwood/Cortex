"""A rough robot's positions and moves checked for collisions in our own Python, for thousands of sets of sizes at once
(docs/plan.md, step 4). A quick filter before SolidCraft, which still has the last word on the few sets that are kept.

    robot = flat.read(side_view.load(path, game))                    once per idea; `robot.unread`: what it can't read
    found = flat.check(robot, {"arm": arms, "pivot_x": pivots})      arrays of one length, inches and degrees
    found.clear, found.gap, found.sizes["travel"], found.top ...     an array each, one value per set

For a search (step 8): `check(robot, sets, near=0.25)` stops at a set's first fault and measures gaps up to 0.25 in;
`found.stage` says how far a set got (REFUSED, POSITION, MOVE, CLEAR) and `found.depth` how deep the first things found
are in each other. For one robot's full story: `every=True` and `lines`.

It reads the drawing commands SolidCraft gets, so no formula is copied. Everything in a rough robot moves in the side
view's plane, so a body is a few PIECES: a convex outline in that view, a rounding radius, and how far it runs from
right to left. Exact for boxes, plates and rods across the robot; a round thing lying another way is a few slabs in each
other, a bit too big. An outline with a corner that points inwards, or a turn out of that view, isn't read.

What it can't read is named in `unread`, and then no set is ever `clear`. Meant touches (`CONTACTS`) and hits the team
accepted (`ACCEPTED`) are listed apart. Between two looked-at moments of a move nothing can have gone further than its
joints carried it: a gap larger than that is safe, otherwise the middle is looked at too, as `moves.py` does.
"""
import math
import re
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field, replace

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
LOOKS = 20_000          # pairs measured together
REFUSED, POSITION, MOVE, CLEAR = range(4)
SLABS = ((0, .4), (.4, .7), (.7, .9), (.9, 1))        # of a round thing: shares of its radius
NAME = re.compile(r"[A-Za-z_]\w*")
Commands = list[tuple[str, dict]]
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
        self.sizes, self.changing = Sizes(self.commands), _changing(self.commands)
        self.joints, self.chain = {}, {}
        _follows(self)
        _joints(self)
        self.unread += _Shapes(self, {}, 1, self.unread, self.notes).no_size
        known, now = {n for j in self.joints.values() for n in j.values}, self.sizes.work()
        for m in self.moves:
            odd = {n for p in m.points for n in p} - known
            self.unread += [f"{m.name}: no joint is called {n}" for n in sorted(odd)]
            if m.left and m.left not in self.left:
                self.unread.append(f"{m.name}: what it leaves at {m.left} isn't drawn")
            self.notes += [f"{m.name}: {a} and {b} aren't compared, {why}" for (a, b), why in m.skip.items()]
        try:
            for v in {v for m in self.moves for p in m.points for v in p.values()}:
                self.sizes.also(v, now, None)
        except Unreadable as e:
            self.unread.append(f"the moves: {e}")
            self.moves = []
        if not self.moves:
            self.unread.append("the moves: there are none to check")


def read(idea: side_view.Idea) -> Robot:
    """An idea ready to check: its robot file's drawing, moves and lists of what may touch."""
    at, module, names = sizing.values(idea.dims), side_view.robot_file(idea.robot), list(idea.spots)
    todo = module.moves(names, {s for s in names if f"{s}_over" in at}) if hasattr(module, "moves") else []
    pieces, spots = list(side_view.pieces(module)), {m.left for m in todo if m.left}
    squeezed = set(map(frozenset, getattr(module, "SQUEEZED", ())))

    def drawn(at: dict[str, float]) -> tuple[dict[str, Commands], dict[str, Commands]]:
        """What moves.py adds to the design: the piece left at a spot, and what is left of a squeezed one."""
        left = {s: Design(at) for s in spots}
        cores = {p: Design(at) for p in pieces if p in frozenset().union(*squeezed)}
        for s, d in left.items():
            module.FIELD.leave(d, f"{pieces[0]} left", *module.left(s))
        for body, d in cores.items():
            module.core(d, f"{body} core")
        return {s: d.todo for s, d in left.items()}, {b: d.todo for b, d in cores.items()}

    left, cores = drawn(at)
    follows = drawn({n: v * 1.01 for n, v in at.items()}) == (left, cores)
    gone = getattr(module, "gone", lambda spot: pieces)
    return Robot(
        side_view.commands(idea, at), names, list(todo), left, set(module.FIELD.PARTS), pieces,
        {s: set(gone(s)) for s in spots}, squeezed, cores, set(map(frozenset, getattr(module, "CONTACTS", ()))),
        set(map(frozenset, getattr(module, "WELDED", ()))), getattr(module, "ACCEPTED", {}),
        getattr(module, "close", lambda a, b: False), set(idea.dims), _again(idea), [] if follows else [
            "the piece left behind or squeezed: drawn from a number that doesn't follow the sizes"])


def _again(idea: side_view.Idea) -> list[Commands]:
    """The robot drawn twice more with every plain length and angle changed a little: a number that then differs was
    worked out while drawing, and wouldn't follow a size."""
    out, way = [], np.random.default_rng(1)
    for far in (0.03, 0.02, 0.01, 0.003, 0.001):
        dims = {n: re.sub(r"^\s*-?[\d.]+(?=\s*[a-z]+\s*$)",
                          lambda m, far=far: f"{float(m[0]) * (1 + far * way.uniform(-1, 1)):.12g}", str(text))
                for n, text in idea.dims.items()}
        try:
            out.append(side_view.commands(replace(idea, dims=dims), sizing.values(dims)))
        except (ValueError, ZeroDivisionError):                     # it can't be drawn like that
            continue
    return out[:2]


def _changing(commands: Commands) -> set[str]:
    """`show` and every size worked out from it."""
    out = {"show"}
    for c, p in commands:
        if c == "parameters.add" and out & set(NAME.findall(str(p["expression"]))):
            out.add(p["name"])
    return out


def _follows(robot: Robot):
    """Names what was drawn from a number instead of a size, by drawing the robot again. Joints look for themselves, and
    the lines of a sketch that nothing is made from don't matter."""
    odd = [] if robot.again else ["the drawing: it couldn't be drawn again at other sizes to see if it follows them"]
    for other in robot.again:
        if [c for c, _ in other] != [c for c, _ in robot.commands]:
            odd.append("the drawing: what is in it depends on its sizes")
            continue
        sketch = ""
        for (c, a), (_, b) in zip(robot.commands, other, strict=True):
            sketch = a["name"] if c == "sketch.create" else sketch
            own = c == "parameters.add" and a["name"] == b["name"] in robot.own
            idle = c.startswith("sketch.") and not a.get("closed") and c != "sketch.circle.center"
            if a != b and not own and not idle and c != "joint.create":
                name = a.get("body_name") or a.get("name") or sketch or c
                odd.append(f"{name}: drawn from a number that doesn't follow the sizes")
    robot.unread += dict.fromkeys(odd)


# --- joints ---------------------------------------------------------------------------------------------------------
@dataclass
class Joint:
    kind: str                       # "loose" (forward, up, turn), "slide", "turn" or "unread"
    values: dict[str, str]          # by what a move calls them
    at: tuple = ()                  # turn: its middle; slide: its direction; forward and up
    limits: tuple = ()
    first: int = 0                  # its place in a row of joint values


LOOSE = {"point": [0, 0, 0], "z": [0, -1, 0], "x": [1, 0, 0]}


def _joints(robot: Robot):
    """The robot's joints, and `chain`: the names of those that carry each part, from the frame on."""
    planes, circles, parent, sketch = {}, defaultdict(list), {}, {}
    for c, p in robot.commands:
        if c == "sketch.create":
            sketch = p
        elif c == "sketch.circle.center" and sketch.get("plane") == SIDE:
            circles[sketch["name"]].append(tuple(map(str, p["center"])))
        elif c.startswith("sketch.") and c not in ("sketch.line", "sketch.finish"):
            circles[sketch["name"]].append(None)
        elif c == "construct.plane.at_angle" and (p["axis"], p["base"]) == ("Y", "YZ"):
            planes[p["name"]] = p["angle"]
        elif c == "joint.create":
            a, b = (p[k]["occurrence"].removesuffix(":1") for k in "ab")
            made = _joint(p, planes, {n: v[0] for n, v in circles.items() if len(v) == 1})
            if made is None or b in parent:
                robot.unread.append(f"{p['name']}: " + (
                    "a second joint on the same part" if made else "a joint not known here; a hinge has to turn in the "
                    "side view and follow a circle on both parts (Kit.hinge), not a number"))
                made = Joint("unread", {p["name"]: "0"})
            made.first = sum(len(j.values) for j in robot.joints.values())
            robot.joints[p["name"]], parent[b] = made, (p["name"], a)
        elif c == "joint.limits" and p["joint"] in robot.joints:
            robot.joints[p["joint"]].limits = p.get("min"), p.get("max")
    for part in parent:
        way, at = [], part
        while at in parent and len(way) < len(parent):
            name, at = parent[at]
            way.insert(0, name)
        robot.chain[part] = way


def _joint(p: dict, planes: dict, circles: dict) -> Joint | None:
    a, b = ({k: v for k, v in p[x].items() if k != "occurrence"} for x in "ab")
    value, flip, kind = {p["name"]: str(p.get("value", 0))}, p.get("flip", False), p["type"]
    # `angle` 0: a part that starts folded isn't put on half a turn round (kit.hinge); any other angle turns it
    if p.keys() - {"type", "name", "flip", "angle", "value", "values", "quiet", "a", "b"} or p.get("angle", 0):
        return None
    if kind == "planar" and flip and a == b == LOOSE and len(p["values"]) == 3:
        return Joint("loose", {f"{p['name']}:{i}": str(v) for i, v in enumerate(p["values"])})
    if kind == "slider" and {"plane"} == a.keys() == b.keys() and not flip:
        down, other = (planes.get(x["plane"]) for x in (a, b))
        return Joint("slide", value, (f"cos({down})", f"-sin({down})")) if down and down == other else None
    if kind == "slider" and flip and a.get("z") and a.get("z") == b.get("z") and "point" in a and not a["z"][1]:
        return Joint("slide", value, tuple(v / math.hypot(*a["z"]) for v in a["z"][::2]))
    middles = {circles.get(x.get("sketch")) for x in (a, b)}
    if kind == "revolute" and flip and len(middles) == 1 and None not in middles:
        return Joint("turn", value, middles.pop())
    return None


# --- shapes ---------------------------------------------------------------------------------------------------------
NEW = {"operation", "body_name", "name"}
KEYS = {"solid.box": NEW | {"corner", "length", "width", "height"},
        "solid.cylinder": NEW | {"base", "axis", "height", "diameter"},
        "solid.sphere": NEW | {"center", "diameter"}, "solid.torus": NEW | {"center", "major", "minor"},
        "solid.extrude": NEW | {"distance", "direction"}}
HARMLESS = {"parameters.add", "config.activate", "config.column", "config.rule", "appearance.assign", "document.units",
            "occurrence.ground", "joint.create", "joint.limits", "construct.plane.at_angle", *KEYS}


@dataclass
class _Piece:
    body: int
    corners: list[tuple]            # (x, z), a number or an array each
    r: "float | Array"
    y0: "float | Array"
    y1: "float | Array"


class _Shapes:
    """The bodies of a robot as pieces, for `n` sets of sizes at once. Lists what it can't read in `unread`."""

    def __init__(self, robot: Robot, changed: dict[str, Array], n: int, unread: list[str], notes: list[str]):
        self.robot, self.n, self.unread, self.notes = robot, n, unread, notes
        self.now = robot.sizes.work(changed)
        self.bodies, self.part, self.pieces = [], [], []            # names, each body's part, and what they are made of
        self.no_size: dict[str, Array] = {}                         # why SolidCraft can't draw it: in which sets
        self.cut: set[frozenset] = set()
        self.away: dict[str, set[str]] = defaultdict(set)           # body: the spots it doesn't stand at
        self.read(robot.commands, "root")
        for s, commands in robot.left.items():
            self.read(commands, f"Left {s}")
        for name in self.away.keys() - set(self.bodies):
            self.no(name, "something other than a body comes and goes with the position")
        for body, commands in robot.cores.items():
            if body in self.bodies:
                self.read(commands, self.part[self.bodies.index(body)])

    def len(self, text):
        return self.robot.sizes.also(text, self.now)

    def read(self, commands: Commands, home: str):
        sketch, lines, odd, active, index, cuts = {}, [], False, home, {}, defaultdict(list)
        for c, p in commands:
            for name in p.get("targets", ()):
                cuts[name].append((c, p))
        for c, p in commands:
            if c == "sketch.create":
                sketch, lines, odd = p, [], bool(p.keys() - {"plane", "name", "offset"})
            elif c == "sketch.line":
                lines.append(p)
            elif c == "component.create":
                active = p["name"] if p.get("activate") else active
                if p.get("parent", "root") != "root":
                    self.no(p["name"], "a part inside another part")
            elif c == "component.activate":
                active = p["component"]
            elif c == "component.move_bodies":
                for b in index.keys() & p["bodies"]:
                    self.part[index[b]] = p["component"]
            elif c == "config.row":
                for name, gone in p["values"].items():
                    if gone and name.startswith("suppress:"):
                        self.away[name.removeprefix("suppress:")].add(p["name"])
            elif c == "solid.combine":
                if p["operation"] != "cut" or not p.get("keep_tools"):
                    self.no(p.get("target", "the drawing"), "combined in a way not known here")
                self.cut |= {frozenset((p["target"], t)) for t in p["tools"]}               # those can't be in it
            elif c in KEYS and p["operation"] != "cut":
                name = p.get("body_name", p.get("name", c))
                if name in self.bodies and not home.startswith("Left "):
                    self.no(name, "two bodies have this name")
                index[name] = b = len(self.bodies)
                self.bodies.append(name)
                self.part.append(active)
                texts = set(NAME.findall(str([p, sketch.get("offset"), lines, cuts[name]])))
                try:
                    if p.keys() - KEYS[c] or p["operation"] != "new" or self.robot.changing & texts:
                        raise Unreadable("drawn in a way not known here")
                    if c == "solid.box":
                        self.box(b, p, cuts[name])
                    elif c == "solid.cylinder":
                        self.rod(b, p, cuts[name])
                    elif c == "solid.extrude":
                        self.plate(b, p, sketch, lines, odd)
                    else:
                        self.ball(b, p)
                    if cuts[name]:
                        self.no(name, "a cut isn't counted", self.notes)
                except Unreadable as e:
                    self.no(name, str(e))
            elif c.startswith("sketch."):
                odd = odd or c != "sketch.finish"
            elif c not in HARMLESS:
                self.no(p.get("body_name") or p.get("name") or "the drawing", f"{c} isn't known here")

    def no(self, name: str, why: str, to: list[str] | None = None):
        """Names what can't be read, or in `notes` what is read as larger than it is."""
        to = self.unread if to is None else to
        if f"{name}: {why}" not in to:
            to.append(f"{name}: {why}")

    def fails(self, why: str, bad):
        """SolidCraft won't draw these sets."""
        if np.any(bad):
            self.no_size[why] = self.no_size.get(why, False) | np.broadcast_to(bad, self.n)

    def size(self, name: str, *lengths):
        for v in lengths:
            self.fails(f"{name} has no size left", ~(np.asarray(v) > 0))

    # --- one body
    def ends(self, p: dict) -> tuple[list, list]:
        """A box's lowest and highest corner."""
        a = [self.len(v) for v in p["corner"]]
        return a, [v + self.len(p[k]) for v, k in zip(a, ("length", "width", "height"), strict=True)]

    def box(self, body: int, p: dict, cuts: list):
        a, b = self.ends(p)
        self.size(self.bodies[body], *(w - v for v, w in zip(a, b, strict=True)))
        made = [(a, b)]
        for cut in [q for q in cuts if q[0] == "solid.box"]:        # an upright hole through it leaves four boxes
            lo, hi = self.ends(cut[1])
            if np.all((lo[2] <= a[2] + TOUCH) & (hi[2] >= b[2] - TOUCH)):
                cuts.remove(cut)
                whole, made = made, []
                for (x0, y0, z0), (x1, y1, z1) in whole:
                    xa, xb = (np.clip(v[0], x0, x1) for v in (lo, hi))
                    ya, yb = (np.clip(v[1], y0, y1) for v in (lo, hi))
                    made += [((x0, y0, z0), (xa, y1, z1)), ((xb, y0, z0), (x1, y1, z1)),
                             ((xa, y0, z0), (xb, ya, z1)), ((xa, yb, z0), (xb, y1, z1))]
        made = [(p, q) for p, q in made if np.any((q[0] - p[0] > TOUCH) & (q[1] - p[1] > TOUCH)) or len(made) == 1]
        for (x0, y0, z0), (x1, y1, z1) in made:
            self.pieces.append(_Piece(body, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], 0.0, y0, y1))

    def plate(self, body: int, p: dict, sketch: dict, lines: list[dict], odd: bool):
        if (odd or len(lines) != 1 or not lines[0].get("closed") or lines[0].keys() - {"points", "closed", "ids"}
                or sketch.get("plane") != SIDE or p["direction"] != "symmetric"):
            raise Unreadable("its outline isn't one closed line of straight pieces in the side view")
        points = [(self.len(x), self.len(z)) for x, z in lines[0]["points"]]
        y, half = -self.len(sketch.get("offset", 0)), self.len(p["distance"]) / 2
        self.size(self.bodies[body], half)
        x, z = (np.array([np.broadcast_to(np.asarray(q[i], float), self.n) for q in points]) for i in (0, 1))
        way = np.arctan2(z - np.roll(z, 1, 0), x - np.roll(x, 1, 0))
        turns = (way - np.roll(way, 1, 0) + np.pi) % (2 * np.pi) - np.pi                        # at each corner
        if turns[:, 0].sum() < 0:                                   # drawn going round to the right
            turns, points = -turns, points[::-1]
        convex = (turns > -1e-9).all(0) & (np.abs(turns.sum(0) - 2 * np.pi) < 0.01)
        self.fails(f"{self.bodies[body]}: its outline has a corner that points inwards, which isn't read here", ~convex)
        self.pieces.append(_Piece(body, points, 0.0, y - half, y + half))

    def rod(self, body: int, p: dict, cuts: list):
        """Straight across the robot it is exact; another way it is cut into slabs, those of a tube with a gap."""
        r, long, inner = self.len(p["diameter"]) / 2, self.len(p["height"]), 0.0
        if cuts and p["axis"] != "Y" and all(cuts[0][1].get(k) == p[k] for k in ("base", "axis", "height")):
            inner = self.len(cuts.pop(0)[1]["diameter"]) / 2        # a tube
        self.size(self.bodies[body], r, long)
        x, y, z = (self.len(v) for v in p["base"])
        if p["axis"] == "Y":
            self.pieces.append(_Piece(body, [(x, z)], r, y, y + long))
            return
        named = {"X": (1.0, 0.0, 0.0), "Z": (0.0, 0.0, 1.0)}.get(p["axis"]) if isinstance(p["axis"], str) else None
        ux, uy, uz = named or (self.robot.sizes.also(v, self.now, None) for v in p["axis"])
        whole = np.hypot(ux, uz)
        if np.any(np.abs(uy) > 1e-9) or not np.all(whole > 0):
            raise Unreadable("a round bar that leans out of the side view")
        ux, uz = ux / whole, uz / whole

        def slab(low, high, y0, y1):
            self.pieces.append(_Piece(body, [(x + ux * a - uz * o, z + uz * a + ux * o) for a, o in (
                (0.0, low), (long, low), (long, high), (0.0, high))], 0.0, y + y0, y + y1))

        for a, b in SLABS:
            if np.ndim(inner) == 0 and not inner:
                half = r * math.sqrt(1 - a * a)
                slab(-half, half, -r * b, r * b)
                continue
            out, hole = np.sqrt(r * r - (inner * a) ** 2), inner * math.sqrt(1 - b * b)
            for y0, y1 in ((inner * a, inner * b), (-inner * b, -inner * a)):
                slab(-out, -hole, y0, y1)
                slab(hole, out, y0, y1)
        if np.ndim(inner) or inner:
            half = np.sqrt(np.maximum(r * r - inner * inner, 0))
            slab(-half, half, -r, -inner)
            slab(-half, half, inner, r)

    def ball(self, body: int, p: dict):
        """A ball, or a ring lying flat: that is a flat ball with a rounded edge."""
        x, y, z = (self.len(v) for v in p["center"])
        ring = "major" in p
        big, r = (self.len(p["major"]), self.len(p["minor"])) if ring else (0.0, self.len(p["diameter"]) / 2)
        self.size(self.bodies[body], r, big - r if ring else r)
        if ring:
            self.no(self.bodies[body], "the hole in the ring counts as filled", self.notes)
        for a, b in SLABS:
            half = (big + r) * math.sqrt(1 - a * a)
            flat = np.maximum(half - r, 0)
            self.pieces.append(_Piece(body, [(x - flat, z), (x + flat, z)][:1 + ring], np.minimum(r, half),
                                      y - (big + r) * b, y + (big + r) * b))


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
    stage: Array                                    # REFUSED, POSITION, MOVE or CLEAR
    depth: Array                                    # in: the deepest hit; stops at the first ones without `every`
    gap: Array                                      # in: the least room in any move, `near` or more counts as `near`
    top: Array                                      # in, over all positions and moves: the robot's highest point
    out: Array                                      # the furthest past the frame's front or back, bumpers not counted
    floor: Array                                    # the least room over the carpet, but for wheels and bumpers
    by_spot: dict[str, dict[str, Array]] = field(default_factory=dict)      # the last three, per position and move
    sizes: dict[str, Array] = field(default_factory=dict)
    refused: dict[str, Array] = field(default_factory=dict)     # a broken rule, or what can't be drawn: in which sets
    hits: dict[tuple[str, str, str], Hit] = field(default_factory=dict)
    accepted: dict[tuple[str, str, str], Hit] = field(default_factory=dict)
    touches: dict[tuple[str, str, str], Hit] = field(default_factory=dict)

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
    sets = dict(zip(sets, np.broadcast_arrays(*sets.values()), strict=True))    # refuses lists of unlike lengths
    n = max(map(len, sets.values()), default=1)
    out = Found(list(robot.unread), list(robot.notes), np.full(n, CLEAR), np.zeros(n), np.full(n, float(near)),
                np.full(n, -np.inf), np.full(n, -np.inf), np.full(n, np.inf))
    for k in range(0, n, CHUNK):
        at = np.arange(k, min(k + CHUNK, n))
        _Check(robot, {s: v[at] for s, v in sets.items()}, out, at, near, every).run()
    return out


class _Check:
    """One chunk of sets. Joint values are rows, one per value."""

    def __init__(self, robot: Robot, changed: dict[str, Array], out: Found, at: Array, near: float, every: bool):
        self.robot, self.changed, self.out, self.at = robot, changed, out, at
        self.near, self.every, self.n = near, every, len(at)
        self.shapes = s = _Shapes(robot, changed, self.n, out.unread, out.notes)
        self.live = np.ones(self.n, bool)
        self.names, self.part = np.array(s.bodies), np.array(s.part)                            # of each body

        def grid(values) -> Array:
            return np.array([self.wide(v) for v in values])

        self.corners = np.array([len(p.corners) for p in s.pieces])
        k = self.corners.max(initial=1)                             # one with fewer corners repeats its last
        full = [[*p.corners, *[p.corners[-1]] * (k - len(p.corners))] for p in s.pieces]
        self.x, self.z = (np.stack([grid(c[i][a] for c in full) for i in range(k)], axis=-1) for a in (0, 1))
        self.r, self.y0, self.y1 = (grid(getattr(p, a) for p in s.pieces) for a in ("r", "y0", "y1"))
        self.cx, self.cz = self.x.mean(-1), self.z.mean(-1)
        self.reach = np.hypot(self.x - self.cx[..., None], self.z - self.cz[..., None]).max(-1) + self.r
        self.body = np.array([p.body for p in s.pieces])
        self.parts = list(dict.fromkeys(s.part))
        self.of = np.array([self.parts.index(s.part[b]) for b in self.body])                    # piece: its part
        self.chains = [[robot.joints[j] for j in robot.chain.get(p, ())] for p in self.parts]
        self.ways = {j.first: [self.wide(self.len(v, kind=LENGTH if j.kind == "turn" else None)) for v in j.at]
                     for j in robot.joints.values()}

    def len(self, text, now=None, kind=LENGTH) -> Array:
        return self.robot.sizes.also(text, now or self.shapes.now, kind)

    def wide(self, v) -> Array:
        return np.broadcast_to(np.asarray(v, float), self.n)

    # --- joints
    def state(self, values: dict[str, str], now: dict) -> Array:
        """A row per joint value, for joints named as a move names them; the rest is as the drawing shows it."""
        rows = []
        for j in self.robot.joints.values():
            for i, (known, text) in enumerate(j.values.items()):
                kind = ANGLE if j.kind == "turn" or i == 2 else LENGTH
                rows.append(self.wide(0 if j.kind == "unread" else self.len(values.get(known, text), now, kind)))
        return np.array(rows).reshape(-1, self.n)

    def poses(self, state: Array, at: Array | slice = slice(None)) -> Array:
        """Every part's pose: cos and sin of its turn, forward, up (4, part, set)."""
        out = np.empty((4, len(self.parts), state.shape[1]))
        for part, chain in enumerate(self.chains):
            turn, x, z = np.zeros((3, state.shape[1]))
            for j in chain:
                v, dx, dz, dt = state[j.first], 0.0, 0.0, 0.0
                if j.kind == "loose":
                    dx, dz, dt = state[j.first:j.first + 3]
                elif j.kind == "turn":
                    px, pz = (m[at] for m in self.ways[j.first])
                    c, s, dt = np.cos(np.radians(v)), np.sin(np.radians(v)), v
                    dx, dz = px - c * px + s * pz, pz - s * px - c * pz
                elif j.kind == "slide":
                    dx, dz = (v * u[at] for u in self.ways[j.first])
                c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
                x, z, turn = x + c * dx - s * dz, z + s * dx + c * dz, turn + dt
            out[:, part] = np.cos(np.radians(turn)), np.sin(np.radians(turn)), x, z
        return out

    def placed(self, x: Array, z: Array, state: Array) -> tuple[Array, Array]:
        """Corners of all pieces (piece, set, corner), where the joints put them."""
        c, s, dx, dz = self.poses(state)[:, self.of, :, None]
        return c * x - s * z + dx, s * x + c * z + dz

    def carried(self, a: Array, b: Array) -> Array:
        """The furthest a point of each piece goes from joint values `a` to `b`: (joints left out at the frame's end,
        piece, set). Works its way in from the outermost joint, with how far the piece reaches from a point (x, z)."""
        out, d = np.zeros((max(map(len, self.chains), default=0) + 1, len(self.body), self.n)), np.abs(b - a)
        for part, chain in enumerate(self.chains):
            mine = self.of == part
            x, z, far = self.cx[mine], self.cz[mine], self.reach[mine]
            for k, j in reversed(list(enumerate(chain))):
                go, (px, pz) = d[j.first], self.ways[j.first] if j.kind == "turn" else (0.0, 0.0)
                if j.kind == "slide":
                    far = far + np.maximum(np.abs(a[j.first]), np.abs(b[j.first]))
                else:
                    x, z, far = px, pz, far + np.hypot(x - px, z - pz)
                if j.kind == "turn":
                    go = np.radians(go) * far
                elif j.kind == "loose":
                    go = np.hypot(go, d[j.first + 1]) + np.radians(d[j.first + 2]) * far
                    x, z, far = a[j.first], a[j.first + 1], far + np.hypot(d[j.first], d[j.first + 1])
                out[k, mine] = out[k + 1, mine] + go
        return out

    # --- which pairs
    def among(self, pairs: set[frozenset], names: Array) -> Array:
        """Which two bodies (body, body) are one of these pairs, by their own names or their parts'."""
        out = np.zeros((len(names), len(names)), bool)
        for two in pairs:
            one = np.isin(names, list(two))
            out |= one[:, None] & one
        return out & (names[:, None] != names)

    def pairs(self):
        """Pairs of pieces to compare, i < j, and what their bodies are to each other."""
        robot, names, part = self.robot, self.names, self.part
        fields, left = np.isin(part, list(robot.parts)), np.char.startswith(part, "Left ")
        self.same = part[:, None] == part
        free = ~(fields[:, None] & fields) & ~self.among(robot.welded, names) & ~np.eye(len(names), dtype=bool)
        free &= ~(self.same & self.among(self.shapes.cut, names)) & (self.same | ~(left[:, None] & left))
        self.close = ~self.same & np.array([[bool(robot.close(a, b)) for b in names] for a in names])
        # what is left of a squeezed piece only has to stay out of what squeezes it, and that gap says nothing
        self.squeezed = self.among(robot.squeezed, names)
        core = {frozenset(f"{b} core" if b in robot.cores else b for b in two) for two in robot.squeezed}
        self.core, core = np.isin(names, [f"{b} core" for b in robot.cores]), self.among(core, names)
        free &= ~(self.core[:, None] | self.core) | core
        self.close |= core
        i, j = np.triu_indices(len(self.body), 1)
        i, j = (v[free[self.body[i], self.body[j]]] for v in (i, j))
        # from right to left; below 0 they overlap that way
        apart = np.maximum(self.y0[i], self.y0[j]) - np.minimum(self.y1[i], self.y1[j])
        keep = (apart < max(self.near, LEAST)).any(1)
        self.i, self.j, self.apart = i[keep], j[keep], apart[keep]
        # how many joints two parts have in common, from the frame on: those carry them together
        self.share = np.array([[next((k for k, (p, q) in enumerate(zip(a, b)) if p is not q), min(len(a), len(b)))
                                for b in self.chains] for a in self.chains])

    def standing(self, spot: str, move: Move | None) -> Array:
        """Which bodies stand there at a position, or in a move from it."""
        out = np.array([spot not in self.shapes.away[b] for b in self.shapes.bodies])
        out &= ~np.char.startswith(self.part, "Left ")
        if move is None:
            return out & ~self.core
        if move.left:
            gone = self.robot.gone.get(move.left, set(self.robot.pieces))
            out |= self.part == f"Left {move.left}"
            out &= ~np.isin(self.names, [*gone, *(f"{b} core" for b in gone)])
        return out

    # --- measuring
    def look(self, q: Array, n: Array, state: Array) -> tuple[Array, Array]:
        """Pairs `q` of sets `n` with the joints at `state`: their distance in the side view, below 0 how deep they are
        in each other, and the same from right to left."""
        flat, corners = np.zeros(len(q)), np.maximum(self.corners[self.i[q]], self.corners[self.j[q]])
        for at in np.array_split(np.argsort(corners), len(q) // LOOKS + 1):                     # the simple ones first
            shapes, s, poses = [], n[at], self.poses(state[:, at], n[at])
            for p in (self.i[q[at]], self.j[q[at]]):
                c, sin, dx, dz = poses[:, self.of[p], np.arange(len(at)), None]
                x, z = (v[p, s, :corners[at].max(initial=1)] for v in (self.x, self.z))
                shapes.append((c * x - sin * z + dx, sin * x + c * z + dz, self.r[p, s]))
            flat[at] = _apart(*shapes)
        return flat, self.apart[q, n]

    def note(self, where: str, q: Array, n: Array, deep: Array, start: Array, touches: bool = False) -> Array:
        """Writes hits down. Returns which of them count: not accepted, not just a meant touch."""
        names, counts, total = self.names, np.full(len(q), not touches), len(self.out.stage)
        a, b = self.body[self.i[q]], self.body[self.j[q]]
        for c, d in np.unique(np.stack([a, b]), axis=1).T:
            mine, (x, y) = (a == c) & (b == d), sorted((str(names[c]), str(names[d])))
            ok = {(where, x, y), (where, y, x)} & self.robot.accepted.keys()
            counts[mine] &= not ok
            hit = (self.out.touches if touches else self.out.accepted if ok else self.out.hits).setdefault(
                (where, x, y), Hit(np.zeros(total), np.full(total, np.inf), np.full(total, -np.inf)))
            at = self.at[n[mine]]
            np.maximum.at(hit.depth, at, np.maximum(deep[mine], 1e-9))
            np.minimum.at(hit.start, at, start[mine])
            np.maximum.at(hit.end, at, start[mine])
        np.maximum.at(self.out.depth, self.at[n[counts]], deep[counts])
        return counts

    # --- the three steps
    def run(self):
        spots, moves = self.robot.spots, self.robot.moves
        rows = [self.robot.sizes.work({**self.changed, "show": k}) for k in range(1, len(spots) + 1)]
        self.rest = [[self.state({}, now)] * 2 for now in rows]     # a position is a move that goes nowhere
        rows = dict(zip(spots, rows, strict=True))
        self.legs = [[self.state(p, rows[m.place or spots[0]]) for p in m.points] for m in moves]
        self.rules()
        if self.live.any() and len(self.body):
            self.pairs()
            self.follow([(s, None) for s in spots], self.rest)
            if self.live.any() and moves:
                self.follow([(m.place or spots[0], m) for m in moves], self.legs)

    def stop(self, bad: Array, stage: int):
        """These sets have a fault: they go no further, unless every fault is asked for."""
        self.out.stage[self.at[bad]] = np.minimum(self.out.stage[self.at[bad]], stage)
        if not self.every or stage == REFUSED:
            self.live &= ~bad

    def rules(self):
        """The design's own rules, sizes that can't be worked out, and joints past their ends."""
        now, bad = self.shapes.now, dict(self.shapes.no_size)
        for name, v in now.items():
            self.out.sizes.setdefault(name, np.empty(len(self.out.stage)))[self.at] = v
            if not np.all(np.isfinite(v)) and not any(k.endswith("worked out") for k in bad):
                bad[f"{name} can't be worked out"] = ~np.isfinite(v)
        for rule in (r for c, p in self.robot.commands if c == "config.rule" for r in p["rules"]):
            effect = rule["effect"]
            if effect["type"] == "parameter_range":
                v, kind = now[effect["parameter"]], self.robot.sizes.kinds[effect["parameter"]]
                low, high = (self.len(effect[k], kind=kind) for k in ("minimum", "maximum"))
                bad[rule["name"]] = np.logical_not((v >= low - 1e-6) & (v <= high + 1e-6))
            elif effect.get("parameter") != "show":
                self.shapes.no("a rule not known here", rule["name"])
        states = [s for legs in (*self.rest, *self.legs) for s in legs]
        for name, j in self.robot.joints.items():
            for text, sign in zip(j.limits, (-1, 1), strict=False):
                if text is not None and j.kind in ("slide", "turn"):
                    end = self.len(text, kind=LENGTH if j.kind == "slide" else ANGLE)
                    past = np.any([sign * (s[j.first] - end) > 1e-6 for s in states], axis=0)
                    bad[f"{name} goes past its end"] = past | bad.get(f"{name} goes past its end", False)
        for why, broken in bad.items():
            if np.any(broken):
                self.out.refused.setdefault(why, np.zeros(len(self.out.stage), bool))[self.at] = broken
                self.stop(self.wide(broken) > 0, REFUSED)

    def follow(self, what: list[tuple[str, Move | None]], legs: list[list[Array]]):
        """Every move's legs: first the middle of each, then halves for as long as a pair could have met there, or come
        closer than the least gap known. A position is looked at once, for bodies that overlap."""
        i, j, bodies, moving = self.i, self.j, (self.body[self.i], self.body[self.j]), what[0][1] is not None
        names, stage = [m.name if m else s for s, m in what], MOVE if moving else POSITION
        spans = [(m, k) for m, s in enumerate(legs) for k in range(len(s) - 1)]
        a, b = (np.array([legs[m][k + e] for m, k in spans]) for e in (0, 1))                   # leg, joint value, set
        move, first = (np.array(v) for v in zip(*spans, strict=True))
        many = np.array([len(s) - 1 for s in legs])
        meant, run = (self.among(self.robot.contacts, self.names) & moving)[bodies], self.close[bodies]
        known, use = [], []                                         # accepted: such a pair's room isn't counted
        for name, (spot, m) in zip(names, what, strict=True):
            stands = self.standing(spot, m)
            may = stands[:, None] & stands
            if m:
                label = np.where(np.char.startswith(self.part, "Left "), "Left", self.part)
                may &= ~self.same & ~self.squeezed & ~self.among(set(map(frozenset, m.skip)), label)
            use.append(may[bodies])
            accepted = {frozenset(k[1:]) for k in self.robot.accepted if k[0] == name}
            known.append(self.among(accepted, self.names)[bodies])
        known = np.array(known)
        share, todo = self.share[self.of[i], self.of[j]], []
        room = np.where(meant | run, LEAST, max(self.near, LEAST))[:, None] if moving else -TOUCH
        for g, m in enumerate(move):
            self.outside(names[m], self.standing(*what[m]), a[g], b[g])
            far = self.carried(a[g], b[g])
            travel = far[share, i] + far[share, j]
            cx, cz = (v[..., 0] for v in self.placed(self.cx[..., None], self.cz[..., None], (a[g] + b[g]) / 2))
            near = self.live & use[m][:, None] & (self.apart <= room) & (
                np.hypot(cx[i] - cx[j], cz[i] - cz[j]) - self.reach[i] - self.reach[j] - travel / 2 <= room)
            q, n = np.nonzero(near)
            todo.append((q, n, np.full(len(q), g), np.full(len(q), 0.5), travel[q, n]))
        q, n, g, t, travel = (np.concatenate(v) for v in zip(*todo, strict=True))
        h, least = 0.5, np.full(self.n, float(self.near))
        while len(q):
            far, m, state = travel * h, move[g], (a[g, :, n] * (1 - t)[:, None] + b[g, :, n] * t[:, None]).T
            flat, side = self.look(q, n, state)
            con, where, deep = meant[q], (first[g] + t) / many[m] if moving else t * 0, np.minimum(-flat, -side)
            # how far apart, and how far at the least on the way here
            gap, low = (np.where(side <= 0, f, np.hypot(np.maximum(f, 0), side)) for f in (flat, flat - far))
            hit = np.where(con, deep > MEANT, gap <= LEAST) if moving else deep > TOUCH
            bad = np.zeros(self.n, bool)
            for v in np.unique(m):
                light, here = (np.flatnonzero((m == v) & w) for w in (con & ~hit & (deep > TOUCH), hit))
                self.note(names[v], q[light], n[light], deep[light], where[light], touches=True)
                counts = self.note(names[v], q[here], n[here], np.maximum(deep[here], 0), where[here])
                bad[n[here[counts]]] = True
            self.stop(bad, stage)
            counted = ~con & ~run[q] & (travel > 0) & ~known[m, q] & (self.near > 0)
            np.minimum.at(least, n[counted], np.maximum(gap[counted], 0))
            more = counted & (low < least[n] - FINE)
            more |= np.where(con, (low < 0) & (far > RUB / 2), (low <= LEAST) & (far > LEAST / 2))
            more &= (~hit | (self.every & (far > FINE * 2))) & self.live[n]
            h /= 2
            q, n, g, travel = (np.repeat(v[more], 2) for v in (q, n, g, travel))
            t = np.repeat(t[more], 2) + np.tile([-h, h], int(more.sum()))
        self.out.gap[self.at] = np.minimum(self.out.gap[self.at], least)

    def outside(self, name: str, stands: Array, a: Array, b: Array):
        """The robot's outside at a position or along a leg of a move; `compare.py` leaves out the same bodies. A turn
        is looked at every 4 degrees: 30 in from the hinge that can be 0.02 in short."""
        robot, body = self.robot, self.names[self.body]
        own = (stands & ~self.core & ~np.isin(self.part, list(robot.parts)) & ~np.isin(self.names, robot.pieces)
               & ~np.char.startswith(self.part, "Left "))[self.body]
        bare = own & ~np.char.startswith(body, "Bumper")
        over = bare & ~np.char.startswith(body, "Wheel")
        turns = [j.first + 2 * (j.kind == "loose") for j in robot.joints.values() if j.kind in ("loose", "turn")]
        looks = math.ceil(np.abs(b - a)[turns].max(initial=0) / 4) + 1 + bool(np.any(a != b))
        here = self.out.by_spot.setdefault(name, {})

        def most(v: Array, which: Array) -> Array:
            return np.where(which[:, None], v + self.r, -np.inf).max(0)

        for t in np.linspace(0, 1, looks):
            x, z = self.placed(self.x, self.z, a + (b - a) * t)
            out = np.maximum(most(x.max(-1), bare), most(-x.min(-1), bare)) - self.shapes.now.get("frame_front", np.nan)
            for k, v, worse in (("top", most(z.max(-1), own), np.fmax), ("out", out, np.fmax),
                                ("floor", -most(-z.min(-1), over), np.fmin)):
                for into in (here.setdefault(k, np.full(len(self.out.stage), np.nan)), getattr(self.out, k)):
                    at = self.at[self.live]                         # not of a set that has stopped
                    into[at] = worse(into[at], v[self.live])


def _apart(one: tuple, two: tuple) -> Array:
    """Between two convex outlines, row by row: how far apart, or below 0 how deep they are in each other. Each is
    corners (row, corner) forward and up, and a rounding radius."""
    deep, near = np.full(len(one[0]), -np.inf), np.full(len(one[0]), np.inf)
    for (px, pz, _), (qx, qz, _) in ((one, two), (two, one)):
        for i in range(px.shape[1]):
            k = i - 1
            ex, ez = (px[:, i] - px[:, k])[:, None], (pz[:, i] - pz[:, k])[:, None]
            wx, wz, long = qx - px[:, [k]], qz - pz[:, [k]], ex * ex + ez * ez
            some = long[:, 0] > 1e-18                               # an outline with fewer corners repeats its last
            if i and not some.any():
                continue
            side = ((wx * ez - wz * ex) / np.sqrt(long + ~some[:, None])).min(1)
            deep = np.where(some, np.maximum(deep, side), deep)     # all of the other beyond this side: apart
            t = np.clip((wx * ex + wz * ez) / (long + ~some[:, None]), 0, 1)
            near = np.minimum(near, ((wx - t * ex) ** 2 + (wz - t * ez) ** 2).min(1))
    return np.where((deep < 0) & np.isfinite(deep), deep, np.sqrt(near)) - one[2] - two[2]


def lines(found: Found, k: int = 0) -> list[str]:
    """One set in words; check it with `every`."""
    out = [f"NOT READ, so never clear: {u}" for u in found.unread]
    out += [f"refused: {why}" for why, bad in found.refused.items() if bad[k]]
    for title, hits in (("", found.hits), ("accepted: ", found.accepted), ("meant to touch: ", found.touches)):
        for (where, a, b), h in hits.items():
            if h.depth[k]:
                way = f", from {h.start[k]:.0%} to {h.end[k]:.0%} of the way" if h.end[k] else ""
                out.append(f"{title}{where}: {a} is {h.depth[k]:.3f} in into {b}{way}")
    out.append(f"smallest gap in the moves: {found.gap[k]:.2f} in")
    return out + (["clear"] if found.clear[k] else [])
