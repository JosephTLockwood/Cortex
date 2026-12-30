"""The building kit (docs/plan.md, step 6): joints that bring their own holes, bolts, bearings and spacers.

A mechanism is one function that makes a `Kit`: named sizes, our own plates and tubes, and the joints between them. The
kit knows where each plate's faces are, so a joint works out its grip and picks a stock length by itself. `Kit.todo`
draws our parts; `fit` places the bought ones.

Every place is an expression of the sizes ("hinge_x + 1 in"), and SolidCraft keeps it: after a changed size the bought
parts move along by themselves, in its window too. Only their lengths don't: for those, and to check, run `fit` again.

x forward, y left, z up, inches. A place on a face is given by the two coordinates across it: (x, z) on a plate that
faces y, (y, z) on one that faces x, (x, y) on one that faces z. The part tables are stock.py's.
"""
from __future__ import annotations

import contextlib
import csv
import itertools
import math
import re
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from cortex.calc.parts import table
from cortex.concept import gears, pockets, stock
from cortex.concept.sc_design import MM, SIDE, Design, inches, run

PLATE, TUBE, CHAIN, ROOM, WIRES = "#3f7fbf", "#9aa0a6", "#3c3c3c", "#6b7280", "#e8590c"
# every body that is only room for wires starts with this. GUESS: a motor's two power wires and its CAN pair lie flat,
# this wide and this thick; measure ours
WIRE, WIRE_WIDE, WIRE_THICK = "Wire room,", 0.5, 0.2
TEN, TAPPED, BEARING_HOLE = "0.201 in", "0.159 in", "1.125 in"      # #10 clearance; #10-32 tapped after the laser
IN_PLUG, IN_GEARBOX = (0.25, 0.375), (0.25, 0.5)         # how far a screw goes into a tube plug, a PlanetaryX
IN_PLATE = 0.1875                                        # the least thread in a tapped plate
NEAR = 0.05                                              # moving parts closer than this are listed
BELTS = {b["teeth"]: b["sku"] for b in reversed(table("belts")) if (b["profile"], b["width"]) == ("HTD", 9)}
PLANES = {0: ({"origin": [0, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}, ""), 1: (SIDE, "-"), 2: ("XY", "")}
Across = tuple[str, str]

# ----------------------------------------------------------------------------------------- expressions and numbers
WORDS = {"sin": lambda a: math.sin(math.radians(a)), "cos": lambda a: math.cos(math.radians(a)),
         "tan": lambda a: math.tan(math.radians(a)), "asin": lambda a: math.degrees(math.asin(a)), "sqrt": math.sqrt,
         "acos": lambda a: math.degrees(math.acos(a)), "atan": lambda a: math.degrees(math.atan(a)),
         "atan2": lambda y, x: math.degrees(math.atan2(y, x))}
UNIT = re.compile(r"(?<=[\d.]) ?(in|deg)\b")


def number(text: str, v: dict[str, float]) -> float:
    """One of our own expressions, in inches or degrees."""
    return float(eval(UNIT.sub("", text), {"__builtins__": {}}, {**WORDS, **v}))


def inch(x: float) -> str:
    return f"{x:.6f} in"


def off(start: str, s: int, by: str | float) -> str:
    """`by` further along (s = 1) or back."""
    return f"({start}) {'+' if s > 0 else '-'} ({by if isinstance(by, str) else inch(by)})"


def middle(span: tuple[str, str]) -> str:
    return f"(({span[0]}) + ({span[1]})) / 2"


def both(span: tuple[str, str]):
    """A left part's two ends across the robot, and the same part's on the right: (side, 1 or -1, ends)."""
    return ("left", 1, span), ("right", -1, (f"-({span[1]})", f"-({span[0]})"))


def put_in(k: int, across: Across, along: str) -> tuple[str, str, str]:
    p = list(across)
    p.insert(k, along)
    return tuple(p)


def round_at(c: Across, r: float, angles) -> list[Across]:
    """Places on a circle."""
    turns = [math.radians(a) for a in angles]
    return [(f"{c[0]} + {inch(r * math.cos(a))}", f"{c[1]} + {inch(r * math.sin(a))}") for a in turns]


def hexagon(c: Across, af: float) -> list[Across]:
    """Corners up and down, as the library's hex parts have them."""
    return round_at(c, af / math.sqrt(3), range(30, 390, 60))


def pitch_r(teeth: int) -> float:
    """An HTD 5 mm pulley's pitch radius."""
    return teeth * 5 / MM / math.tau


def longest(most: float, least: float) -> float | None:
    """The longest stock screw no longer than `most`, if it is at least `least`."""
    return max((s for s in stock.SCREWS if least - 1e-6 <= s <= most + 1e-6), default=None)


# -------------------------------------------------------------------------------------- bought parts we draw simply
PLUG = (1.74, 0.74, 0.75)                                # WCP-2067.step: tapped #10-32, 0.0625 in counterbores
HUB, TOOTH = 0.375, 0.118                                # WCP-0578.step and WCP-1995.step
LAND, GROOVE = 0.045, 0.04                               # the gearbox shaft's end, cut back, and WCP-1367.step's groove
COLLAR_W, IDLER = 0.25, (0.5, 0.196)                     # WCP-0799.step; an R3 bearing
RING_T = 0.035                                           # andymark.com am-2371
LINK_H = 0.114                                           # half a #25 link plate's height
# docs.wcproducts.com, Kraken X44: "Physical Specifications" and "Mounting" (2026-12-23), and WCP-0941.STEP: 11 #10-32
# holes every 30 deg but at the bump, on a 1.375 in circle, 0.25 in deep
X44 = {"pn": "WCP-0941", "circle": 1.375, "bump": 270, "d": 1.73, "over_bump": 1.866, "long": 2.96, "drilled": 0.25,
       "boss": (0.75, 0.1875), "shaft": (0.315, 1.25)}
# HTD 5 mm pulleys for a 9 mm belt: (number, over the flanges, bore). 24T: WCP-1444.STEP; 12T: GUESS for its flange,
# as far out as WCP-1802's
PULLEYS = {12: ("WCP-1017", 0.89, 0.32), 24: ("WCP-1444", 1.625, 0.502)}
PULLEY_W, BELT_W, BELT_OUT = 0.5625, 9 / MM, 0.041      # a pulley, a belt, and the belt's back past its pitch line
FLEX_W, FLEX_D, FLEX = 1.0, 2.0, "WCP-1296"              # its .step
# A smooth roller: a 2 in polycarbonate tube, 1/8 in wall, in a 1/16 in grippy sleeve, on two printed plugs with a hex
# bore. Sizes as 2056's 2026 one (docs/research/intake_comparison.md)
TUBE_OD, TUBE_ID, PLUG_W = 2.125, 1.75, 1.0
# SDS's "Kit, Corner Block (MK5)": from its CAD file (MK5 Corner Block.x_t, read 2026-12-23). Its outer corner is the
# frame's, it is as high as the rails, and each outer face has #10-32 holes at these places: in from the corner, up
BLOCK = {"pn": "SDS Kit, Corner Block (MK5)", "size": 1.156, "high": 2.0, "wall": 0.35,
         "holes": [(a, b) for a in (0.5, 1.0) for b in (0.5, 1.0, 1.5)]}
IN_BLOCK = (0.2, 0.34)
END_SCREW = (1.0, 0.06, 0.437, 0.132)                    # 1/4-20 button head on a fender washer: across, thick, twice
COLORS = {**stock.COLORS, "54T sprocket": "#26282b", "16T sprocket": "#26282b", "tube plug": "#c3cad3",
          "shaft collar": "#26282b", "R3 bearing": "#c9b037", "retaining ring": "#8d9299",
          "grooved hex shaft": "#8d9299", "Kraken X44": "#3a3d42", "12T pulley": "#26282b", "24T pulley": "#26282b",
          "flex wheel": "#2f9e6e", "roller tube": "#2f9e6e", "roller plug": "#d98a2b",
          "corner block": "#c3cad3", "1/4-20 end screw": "#2b2b2b"}


# Where a part sits along its own z, from its seat: for the check that nothing is loose on a shaft
EXTENT = {"1/2 hex bearing": (stock.FLANGE_T - stock.BEARING_W, stock.FLANGE_T), "shaft collar": (0, COLLAR_W),
          "retaining ring": (0, RING_T), "16T sprocket": (-HUB / 2, HUB / 2), "24T pulley": (0, PULLEY_W),
          "flex wheel": (0, FLEX_W), "roller plug": (0, PLUG_W)}
for _teeth, _motor in (*((t, False) for t in gears.HEX), *((t, True) for t in gears.MOTOR)):
    COLORS[gears.name(_teeth, _motor)], EXTENT[gears.name(_teeth, _motor)] = "#8d9299", (0, gears.SEAT)
LONG = {**{n: length for length, n in stock.HEX_SPACERS.items()}, **{n: length for length, n in stock.SPACERS.items()}}


def feet(family: str, length: float | None) -> list[tuple[float | list[tuple[float, float]], float, float]]:
    """What a bought part covers of a plate it lies against: how far out from its middle, or the corners of its box, and
    from where to where along its own z. A shaft covers nothing: it goes through a hole."""
    def rect(x: float, y: float) -> list[tuple[float, float]]:
        return [(-x / 2, -y / 2), (x / 2, -y / 2), (x / 2, y / 2), (-x / 2, y / 2)]

    m = {"Kraken X60": stock.X60, "Kraken X44": X44}.get(family)
    if m:
        return [(m["over_bump"] - m["d"] / 2, -m["long"], 0)]
    if family == "PlanetaryX":
        return [(rect(*stock.PX["size"]), -length, 0)]
    if family == "corner block":
        s = BLOCK["size"]
        return [([(-s, -s), (0, -s), (0, 0), (-s, 0)], 0, BLOCK["high"])]
    wide = {"#10-32 button screw": (stock.HEAD_D / 2, stock.HEAD_H),
            "#10-32 Nylock": (stock.NUT_AF / math.sqrt(3), stock.NUT_H),
            "1/2 hex bearing": (stock.FLANGE_D / 2, stock.FLANGE_T), "R3 bearing": (IDLER[0] / 2, IDLER[1]),
            "1/4-20 end screw": (END_SCREW[0] / 2, END_SCREW[1]), "#10 spacer": (0.1875, length or 0),
            "1/2 hex spacer": (0.375, length or 0), "shaft collar": (0.5, COLLAR_W),
            "retaining ring": (0.305, RING_T), "24T pulley": (PULLEYS[24][1] / 2, PULLEY_W),
            "12T pulley": (PULLEYS[12][1] / 2, PULLEY_W),
            "flex wheel": (FLEX_D / 2, FLEX_W),
            "roller tube": (TUBE_OD / 2, length or 0), "roller plug": (TUBE_ID / 2, PLUG_W),
            "54T sprocket": (2.2212, TOOTH)}
    if teeth := gears.teeth_of(family):
        return [(gears.tip(teeth), *gears.face(family))]
    if family == "16T sprocket":
        return [(HUB, -HUB / 2, HUB / 2)]
    return [(wide[family][0], 0, wide[family][1])] if family in wide else []


def family(name: str) -> tuple[list, dict[str, float]]:
    cyl, hexa = stock.cyl, stock.hexagon
    if name == "54T sprocket":                           # teeth drawn as a plain disc
        ring = [cyl(0.196, TOOTH, 0, "cut", math.cos(math.radians(a)), math.sin(math.radians(a)))
                for a in range(0, 360, 30)]
        return [cyl(4.4423, TOOTH, 0, "new"), *hexa(1.125, TOOTH, 0, "cut", "Bore"), *ring], {"WCP-1995": 0}
    if name == "16T sprocket":                           # its middle is z = 0
        return [cyl(1.386, 0.11, -0.055, "new"), cyl(0.75, HUB, -HUB / 2, "join"),
                *hexa(0.502, HUB, -HUB / 2, "cut", "Bore")], {"WCP-0578": 0}
    if name == "tube plug":                              # the seat is the tube's end
        x, y, z = PLUG
        side = [("solid.cylinder", {"base": stock.i(v, -0.4, -0.5), "axis": "Y", "height": "0.8 in",
                                    "operation": "cut", "diameter": "0.196 in", "targets": ["P"]})
                for v in (-0.5, 0, 0.5)]
        return [("solid.box", {"corner": stock.i(-x / 2, -y / 2, -z), "length": f"{x} in", "width": f"{y} in",
                               "height": f"{z} in", "operation": "new", "body_name": "P"}),
                *(cyl(0.196, z, -z, "cut", v) for v in (-0.5, 0, 0.5)), *side], {"WCP-2067": 0}
    if name == "shaft collar":
        return [cyl(1.0, COLLAR_W, 0, "new"), *hexa(0.5, COLLAR_W, 0, "cut", "Bore")], {"WCP-0799": 0}
    if name == "R3 bearing":
        return [cyl(IDLER[0], IDLER[1], 0, "new"), cyl(0.192, IDLER[1], 0, "cut")], {"R3-2RS": 0}
    if name == "retaining ring":
        return [cyl(0.61, RING_T, 0, "new"), cyl(0.47, RING_T, 0, "cut")], {"am-2371": 0}
    if name in ("12T pulley", "24T pulley"):             # teeth drawn as a plain disc just inside the belt
        teeth = int(name[:2])
        pn, flange, bore = PULLEYS[teeth]
        hole = hexa(bore, PULLEY_W, 0, "cut", "Bore") if teeth == 24 else [cyl(bore, PULLEY_W, 0, "cut")]
        return [cyl(2 * pitch_r(teeth) - 0.05, PULLEY_W, 0, "new"), cyl(flange, 0.06, 0, "join"),
                cyl(flange, 0.06, PULLEY_W - 0.06, "join"), *hole], {pn: 0}
    if teeth := gears.teeth_of(name):                    # just under its pitch circle, so a pair doesn't overlap
        motor, w, (lo, hi) = "motor" in name, gears.WIDE, gears.face(name)
        hub = [cyl(gears.HUB, w, 0, "join")] if hi - lo < w else []
        bore = [cyl(0.32, w, 0, "cut")] if motor else hexa(0.502, w, 0, "cut", "Bore")
        return [cyl(teeth / 20 - 0.01, hi - lo, lo, "new"), *hub, *bore], {
            (gears.MOTOR if motor else gears.HEX)[teeth][0]: 0}
    if name == "flex wheel":
        return [cyl(FLEX_D, FLEX_W, 0, "new"), *hexa(0.502, FLEX_W, 0, "cut", "Bore")], {FLEX: 0}
    if name == "roller tube":                            # with its sleeve on, as one
        return [cyl(TUBE_OD, "length", 0, "new"), cyl(TUBE_ID, "length", 0, "cut")], {}
    if name == "roller plug":
        return [cyl(TUBE_ID - 0.005, PLUG_W, 0, "new"), *hexa(0.502, PLUG_W, 0, "cut", "Bore")], {"roller plug": 0}
    if name == "1/4-20 end screw":                       # only what is outside: its thread is in the shaft's end
        wide, thin, head, high = END_SCREW
        return [cyl(wide, thin, 0, "new"), cyl(head, high, thin, "join")], {"1/4-20 x 3/4": 0}
    if name == "corner block":                           # its outer corner is the origin, its legs along -x and -y
        s, h, w = BLOCK["size"], BLOCK["high"], BLOCK["wall"]
        holes = [("solid.cylinder", {"base": stock.i(*((-a, -w - 0.01) if axis == "Y" else (-w - 0.01, -a)), b),
                                     "axis": axis, "height": f"{w + 0.02} in", "operation": "cut",
                                     "diameter": "0.196 in", "targets": ["P"]})
                 for axis in "XY" for a, b in BLOCK["holes"]]
        return [("solid.box", {"corner": stock.i(-s, -s, 0), "length": f"{s} in", "width": f"{s} in",
                               "height": f"{h} in", "operation": "new", "body_name": "P"}),
                ("solid.box", {"corner": stock.i(-s - 0.01, -s - 0.01, -0.01), "length": f"{s - w + 0.01} in",
                               "width": f"{s - w + 0.01} in", "height": f"{h + 0.02} in", "operation": "cut",
                               "targets": ["P"]}), *holes], {BLOCK["pn"]: 0}
    if name == "Kraken X44":                             # the seat is its face, like the X60's
        m = X44
        r = m["over_bump"] - m["d"] / 2
        bump = ("solid.box", {"corner": stock.i(-0.3, -r, -m["long"]), "length": "0.6 in", "width": "0.5 in",
                              "height": f"{m['long']} in", "operation": "join", "targets": ["P"]})
        holes = [cyl(0.196, m["drilled"], -m["drilled"], "cut", m["circle"] / 2 * math.cos(math.radians(a)),
                     m["circle"] / 2 * math.sin(math.radians(a))) for a in range(0, 360, 30) if a != m["bump"]]
        return [cyl(m["d"], m["long"], -m["long"], "new"), bump, *holes, cyl(m["boss"][0], m["boss"][1], 0, "join"),
                cyl(m["shaft"][0], m["shaft"][1], 0, "join")], {m["pn"]: 0}
    if name == "grooved hex shaft":                      # z = 0 is the end with the groove
        rest = LAND + GROOVE
        return [*hexa(0.498, f"length - {rest} in", rest, "new", "Hex"), cyl(0.468, rest, 0, "join"),
                *hexa(0.498, LAND, 0, "join", "End")], {}
    return stock.family(name)


@dataclass(frozen=True)
class Part:
    """One bought part. Its own z points along `way`, its x along the robot's x (y for a part along x), then turned."""
    group: str                                           # the component it moves with
    family: str
    row: str
    at: tuple                                            # three expressions, or three numbers in inches
    way: tuple[int, int, int]
    where: str
    turn: float = 0.0
    length: float | None = None

    def matrix(self) -> list:
        z = self.way
        x = (0, 1, 0) if z[0] else (1, 0, 0)
        y = (z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0])
        c, s = math.cos(math.radians(self.turn)), math.sin(math.radians(self.turn))
        a = [c * p + s * q for p, q in zip(x, y, strict=True)]
        b = [c * q - s * p for p, q in zip(x, y, strict=True)]
        return [v for k, at in enumerate(self.at) for v in (a[k], b[k], z[k], at if isinstance(at, str) else inch(at))]


@dataclass(frozen=True)
class ChainRun:
    """A chain in a side view: its big and small sprocket. `angle` is how far up the small one is from the big one."""
    big: Across
    small: Across
    centre: str
    angle: str
    big_r: str
    small_r: str

    def lean(self) -> str:
        return f"asin(({self.big_r} - {self.small_r}) / {self.centre})"

    def heading(self, up: bool) -> str:
        return f"({self.angle} {'-' if up else '+'} {self.lean()})"

    def beside(self, up: bool, along: str, out: str) -> Across:
        """A point beside the upper or lower straight run: `along` from the big sprocket, `out` from the pitch line."""
        way, r = self.heading(up), f"({'' if up else '-'}({self.big_r} + {out}))"
        return (f"({self.big[0]} + ({along}) * cos({way}) - {r} * sin({way}))",
                f"({self.big[1]} + ({along}) * sin({way}) + {r} * cos({way}))")


# How a plate is pocketed. PROPOSED, the lead has not settled them (2026-12-25). `rib` and `hole`: ribs measured on
# robots' 1/4 in plates are 0.150 to 0.197 in (docs/build_guide/plates.md, PL2); this is near the thick end. GUESSES:
# `edge`, one plate's thickness; `corner`, what a 1/4 in router bit leaves; `least`, 0.01 lb in 1/4 in aluminium;
# `apart`, how it looks on three plates. name: (expression, what it is)
POCKETS = {
    "rib": ("0.1875 in", "pockets: a rib's width"),
    "edge": ("0.25 in", "pockets: the wall along the plate's outline"),
    "hole": ("0.1875 in", "pockets: the wall round every hole"),
    "corner": ("0.125 in", "pockets: the radius in their corners"),
    "least": ("0.5", "pockets: the smallest one, square inches"),
    "apart": ("3 in", "pockets: about how far apart ribs meet"),
}
AGAIN = "Make the design again, or have its pockets cut again: they don't follow by themselves"
TOUCH = 0.01                                             # in: closer than this to a plate lies against it
LIGHTER: list[dict[str, str]] = []                       # inside `lighter`: the settings it was given


@contextlib.contextmanager
def lighter(**settings: str):
    """Kits made in here get pockets, wherever their file calls `pocket`: `with kit.lighter(rib="0.2 in"): ...`."""
    if odd := sorted({*settings} - {*POCKETS}):
        raise KeyError(f"no such pocket setting: {', '.join(odd)}")
    LIGHTER.append(settings)
    try:
        yield
    finally:
        LIGHTER.pop()


@dataclass(frozen=True)
class Pocketed:
    """A plate's pockets, and what they were worked out from: measured from `at`, which is where they are in inches."""
    bodies: list[str]
    at: tuple[float, float]
    found: list
    rim: list
    holes: list
    cuts: list
    solid: list
    settings: pockets.Settings


class Kit(Design):
    """Our own parts, and the joints between them with everything they need. `values` are a design's sizes as they are
    now; without them the sizes are worked out from `dims`, name: (expression, what it is)."""

    def __init__(self, dims: dict[str, tuple[str, str]] | None = None, values: dict[str, float] | None = None):
        super().__init__({})
        self.v = dict(values or {})
        self.items: list[Part] = []
        self.problems: list[str] = []                    # a person has to act
        self.notes: list[str] = []
        self.spans: dict[str, dict[int, tuple[str, str]]] = {}      # body: axis: its two faces
        self.flat: dict[str, tuple[int, list[tuple[float, float]]]] = {}
        self.made: dict[str, dict[tuple, Callable]] = defaultdict(dict)     # body: every hole and cut in it
        self.numbers: dict[str, str] = {}
        self.materials: dict[str, str] = {}
        self.chains: list[tuple[str, str, int, int, int]] = []      # name, centre, big, small, links
        self.belts: list[tuple[str, str, int, int, int]] = []       # the same for belts, in belt teeth
        self.gears: list[tuple[str, Across, Across, int, int]] = []     # name, two middles, teeth
        self.boxes: list[str] = []                       # our own gearboxes: why, and how big beside a planetary
        self.threads: set[tuple[str, str]] = set()       # (a screw's joint, the body it is screwed into)
        self.extras: list[tuple[str, int, str]] = []     # (part number, how many, what): bought, but not drawn
        self.cuts = 0
        self.exact: dict[str, dict[tuple, tuple]] = defaultdict(dict)       # body: a hole's middle and size, unrounded
        self.openings: dict[str, dict[tuple, list]] = defaultdict(dict)     # and a cut's corners
        self.pocketed: dict[str, Pocketed] = {}          # the first body of each lot that `pocket` was called for
        if values is None and LIGHTER:
            mine = {f"pocket_{n}": (LIGHTER[-1].get(n, e), what) for n, (e, what) in POCKETS.items()}
            dims = {**(dims or {}), **mine}
        for name, (text, what) in (dims or {}).items():
            self.parameter(name, text, what)
            if values is None:
                self.v[name] = number(text, self.v)

    def num(self, text: str) -> float:
        return number(text, self.v)

    # ------------------------------------------------------------------------------------------- our own parts
    def sheet(self, name: str, outline: list[Across], span: tuple[str, str], axis: int = 1, color: str = PLATE):
        """A flat part to cut: its outline across `axis`, and its two faces along it."""
        plane, sign = PLANES[axis]
        self.add("sketch.create", plane=plane, name=f"{name} outline", offset=f"{sign}({middle(span)})")
        self.add("sketch.line", points=[list(p) for p in outline], closed=True)
        self.add("sketch.finish")
        self.add("solid.extrude", distance=f"({span[1]}) - ({span[0]})", direction="symmetric", operation="new",
                 body_name=name, name=name)
        self.add("appearance.assign", bodies=[name], color=color)
        self.spans[name], self.flat[name] = {axis: span}, (axis, [(self.num(a), self.num(b)) for a, b in outline])

    def wrap(self, pads: list[tuple[Across, float]], lower: list[Across] | None = None) -> list[Across]:
        """An outline round these places, each with this much room, like a band round pegs. `lower`: corners it has to
        follow along its low side instead, from the left to the right; there it may go inwards."""
        # corners outside the circle, so its room is all there
        spots = [(p, False) for c, r in pads for p in round_at(c, r / math.cos(math.pi / 8), range(0, 360, 45))]
        spots += [(p, True) for p in lower or ()]
        at = sorted({(round(self.num(a), 6), round(self.num(b), 6)): ((a, b), low) for (a, b), low in spots}.items())
        rim: list = []
        for way in (at, at[::-1]):                       # Andrew's monotone chain
            part: list = []
            for one in way:
                while len(part) > 1 and _turn(part[-2][0], part[-1][0], one[0]) <= 1e-9:
                    part.pop()
                part.append(one)
            rim += part[:-1]
        if not lower:
            return [p for _, (p, _) in rim]
        first = next(i for i, (_, (_, low)) in enumerate(rim) if low and not rim[i - 1][1][1])
        rim = rim[first:] + rim[:first]
        return [*lower, *(p for _, (p, low) in rim if not low)]

    def disc(self, name: str, c: Across, span: tuple[str, str], d: float, axis: int = 1):
        self.rod(name, put_in(axis, c, span[0]), "XYZ"[axis], f"({span[1]}) - ({span[0]})", f"{d} in", PLATE)
        rim = [(self.num(a), self.num(b)) for a, b in round_at(c, d / 2, range(0, 360, 10))]
        self.spans[name], self.flat[name] = {axis: span}, (axis, rim)

    def tube(self, name: str, along: int, box: list[tuple[str, str]], wall: str = "0.125 in"):
        """A rectangular tube along axis `along`, from its two ends along x, y and z."""
        self.box(name, *box, TUBE)
        lo = [f"({a}) - 0.01 in" if k == along else f"({a}) + {wall}" for k, (a, _) in enumerate(box)]
        size = [f"({b}) - ({a}) {'+ 0.02 in' if k == along else f'- 2 * {wall}'}" for k, (a, b) in enumerate(box)]
        self.add("solid.box", corner=lo, length=size[0], width=size[1], height=size[2], operation="cut", targets=[name],
                 name=f"{name} inside")
        self.spans[name] = dict(enumerate(box))

    def there(self, name: str, span: tuple[str, str], axis: int = 1):
        """Something a bolt goes through that this file doesn't drill: a bought part, the chassis."""
        self.spans[name] = {axis: span}
        self.made.pop(name, None)

    def own(self, parent: str, name: str, bodies: list[str], number: str, text: str, material: str = "6061-T6"):
        """Our own part, as many alike as there are bodies: one row of the parts list."""
        self.add("component.create", name=name, parent=parent, activate=False, bom_quantity=str(len(bodies)))
        self.add("component.move_bodies", bodies=bodies, component=name)
        self.add("component.metadata.set", component=name, part_number=number, description=text, material=material)
        self.numbers |= dict.fromkeys(bodies, number)
        self.materials |= dict.fromkeys(bodies, material)

    def early(self, body: str):
        """A hole made after its part was put where it moves with others stays behind when they move."""
        if body in self.numbers:
            raise RuntimeError(f"{body} already has its part number: drill and cut it before calling `own`")

    def hole(self, body: str, c: Across, d: str = TEN, axis: int = 1):
        self.early(body)
        key = ("hole", axis, round(self.num(c[0]), 3), round(self.num(c[1]), 3), round(self.num(d), 3))
        if key in self.made[body]:
            return
        self.made[body][key] = lambda other: self.hole(other, c, d, axis)
        self.exact[body][key[1:]] = (self.num(c[0]), self.num(c[1])), self.num(d)
        lo, hi = self.spans[body][axis]
        self.add("solid.cylinder", base=list(put_in(axis, c, f"({lo}) - 0.01 in")), axis="XYZ"[axis],
                 height=f"({hi}) - ({lo}) + 0.02 in", diameter=d, operation="cut", targets=[body])

    def cut(self, body: str, outline: list[Across], axis: int = 1):
        self.early(body)
        at = [(self.num(a), self.num(b)) for a, b in outline]
        c = [sum(p[j] for p in at) / len(at) for j in (0, 1)]
        key = ("cut", axis, round(c[0], 3), round(c[1], 3), round(2 * max(math.dist(p, c) for p in at), 3))
        if key in self.made[body]:
            return
        self.made[body][key] = lambda other: self.cut(other, outline, axis)
        self.openings[body][key] = outline
        self.cuts += 1
        (plane, sign), (lo, hi) = PLANES[axis], self.spans[body][axis]
        self.add("sketch.create", plane=plane, name=f"{body} cut {self.cuts}", offset=f"{sign}({middle((lo, hi))})")
        self.add("sketch.line", points=[list(p) for p in outline], closed=True)
        self.add("sketch.finish")
        self.add("solid.extrude", distance=f"({hi}) - ({lo}) + 0.02 in", direction="symmetric", operation="cut",
                 targets=[body])

    def slot(self, body: str, a: Across, b: Across, side: str):
        """A #10 slot from `a` to `b`; `side` is the direction across it."""
        for p in (a, b):
            self.hole(body, p)
            key = next(k for k in reversed(self.made[body]) if k[0] == "hole")
            self.made[body][("end", *key[1:])] = self.made[body].pop(key)       # no whole hole is left of it
        x, z = f"0.1005 in * cos({side})", f"0.1005 in * sin({side})"
        self.cut(body, [(f"{p[0]} {s} {x}", f"{p[1]} {s} {z}") for p, s in ((a, "-"), (a, "+"), (b, "+"), (b, "-"))])

    def alike(self, a: str, b: str):
        """One part, used on both sides: each gets the holes the other has. Call it after the joints."""
        for one, other in ((a, b), (b, a)):
            new = [k for k in self.made[one] if k not in self.made[other]]
            for key in new:
                if key in self.made[other]:              # a slot brings its ends
                    continue
                again = self.made[one][key]
                again(other)
                if key[0] == "end":
                    self.made[other][key] = self.made[other].pop(("hole", *key[1:]))
            if new:
                self.notes.append(f"{other}: {len(new)} holes and cuts only used in {one} (both are the same part)")

    # ------------------------------------------------------------------------------------ pockets, to save weight
    def seats(self, body: str) -> list:
        """Where something lies against a flat part, on either side of it: bolt heads, nuts, bearings, spacers, our own
        plates and tubes. Each a (middle, radius) or its corners. What only `there` knows of has no size here."""
        k = self.flat[body][0]
        low, high = (self.num(e) for e in self.spans[body][k])
        out: list = []
        for p in self.items:
            if axis_of(p.way)[0] != k:
                continue
            at = [self.num(e) if isinstance(e, str) else e for e in p.at]
            m = p.matrix()
            for shape, *ends in feet(p.family, p.length or LONG.get(p.row)):
                a, b = sorted(at[k] + p.way[k] * e for e in ends)
                if a < high + TOUCH and b > low - TOUCH:
                    if isinstance(shape, list):
                        out.append([tuple(at[j] + x * m[4 * j] + y * m[4 * j + 1] for j in range(3) if j != k)
                                    for x, y in shape])
                    else:
                        out.append((tuple(v for j, v in enumerate(at) if j != k), shape))
        for other, span in self.spans.items():
            if other == body or k not in span:
                continue
            a, b = (self.num(e) for e in span[k])
            if a < high + TOUCH and b > low - TOUCH:
                if other in self.flat and self.flat[other][0] == k:
                    out.append(list(self.flat[other][1]))
                elif len(span) == 3:
                    (x0, x1), (y0, y1) = ([self.num(e) for e in span[j]] for j in range(3) if j != k)
                    out.append([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
        return out

    def pocket(self, bodies: list[str], at: Across, keep: list | None = None):
        """Pockets in a flat part, the same in all of `bodies` (one part, used in several places). Call it after every
        joint and `alike`, before `own`. `at`: a place on the plate, such as its hinge: the pockets move along with it.
        They follow no other size: after one changes, `fit` and `real_check` say to make them again. `keep`: what else
        has to stay whole, each a (middle, radius) or its corners: what the chassis touches, or an edge something
        pushes on. Nothing happens unless the design is made with pockets (`lighter`)."""
        if "pocket_rib" not in self.v:
            return
        s = pockets.Settings(**{n: self.v[f"pocket_{n}"] for n in POCKETS})
        body, (x0, z0) = bodies[0], (self.num(e) for e in at)
        axis, rim = self.flat[body]

        def here(p) -> tuple[float, float]:
            return round(p[0] - x0, 6), round(p[1] - z0, 6)

        def shape(one):
            return [here(p) for p in one] if isinstance(one, list) else (here(one[0]), one[1])
        named = [[(self.num(a), self.num(b)) for a, b in one] if isinstance(one, list) else
                 (tuple(self.num(e) for e in one[0]), one[1]) for one in keep or ()]
        solid = [shape(one) for one in [*(q for b in bodies for q in self.seats(b)), *named]]
        holes = [(here(c), d / 2) for key in self.made[body] if key[0] in ("hole", "end")
                 for c, d in (self.exact[body][key[1:]],)]
        cuts = [[here((self.num(a), self.num(b))) for a, b in self.openings[body][key]]
                for key in self.made[body] if key[0] == "cut"]
        found = pockets.pockets([here(p) for p in rim], holes, cuts, solid, s)
        mark = f"pockets_{re.sub(r'[^a-z0-9]+', '_', body.lower()).strip('_')}"
        now = round(sum(pockets.area(x) * (1 + p.a[0] / 11 + p.a[1] / 7) for x in found for p in x), 4)
        if mark in self.v and abs(self.v[mark] - now) > 0.002:
            self.problems.append(f"{body}: a size has changed since its pockets were cut. {AGAIN}")
        self.pocketed[body] = Pocketed(bodies, (x0, z0), found, [here(p) for p in rim], holes, cuts, solid, s)
        if mark not in self.v:
            self.v[mark] = now
            self.parameter(mark, f"{now}", f"tells whether the pockets in {body} still fit the sizes; not a size", "")
        if not found:
            self.notes.append(f"{body}: too little room for a pocket, left solid")
            return

        for one in bodies:
            self.early(one)
            lo, hi = self.spans[one][axis]
            self.windows(f"{one} pockets", found, at, axis, (off(lo, -1, 0.01), off(hi, 1, 0.01)), operation="cut",
                         targets=[one])

    def windows(self, name: str, found: list, at: Across, axis: int, span: tuple[str, str], **how):
        """A plate's pockets as one sketch, their places counted from `at`, and what to do with them along `span`."""
        def spot(p) -> list[float]:                      # plain numbers, in mm: as formulas they take a minute
            return [round(v * MM, 6) for v in p]
        ways = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
        x, y = (w for k, w in enumerate(ways) if k != axis)
        self.add("sketch.create", plane={"origin": list(put_in(axis, at, middle(span))), "x_dir": x, "y_dir": y},
                 name=name)
        for piece in (p for x in found for p in x):
            if isinstance(piece, pockets.Line):
                self.add("sketch.line", points=[spot(piece.a), spot(piece.b)])
            else:
                self.add("sketch.arc.three_point", start=spot(piece.a), through=spot(piece.at(0.5)), end=spot(piece.b))
        self.add("sketch.finish")
        self.add("solid.extrude", distance=f"({span[1]}) - ({span[0]})", direction="symmetric", name=name, **how)

    def pocketed_as(self, body: str) -> Pocketed | None:
        return next((q for q in self.pocketed.values() if body in q.bodies), None)

    # ------------------------------------------------------------------------------------- placing bought parts
    def face(self, body: str, k: int, s: int) -> str:
        """Where a body's face is on side `s` of axis `k`."""
        return self.spans[body][k][s > 0]

    def put(self, group: str, family: str, row: str, at: tuple, way: tuple, where: str, **more) -> Part:
        self.items.append(Part(group, family, row, tuple(at), way, where, **more))
        return self.items[-1]

    def fill(self, group: str, c: Across, way: tuple, start: str, long: float, where: str, hex_: bool = False) -> None:
        """Stock spacers from `start` along `way` that add up to `long`."""
        k, s = axis_of(way)
        table = stock.HEX_SPACERS if hex_ else stock.SPACERS
        name = "1/2 hex spacer" if hex_ else "#10 spacer"
        fit = stock.stack(long, table)
        if fit is None:
            self.problems.append(f"{where}: no stock spacers make {long:.4f} in")
        for one in fit or ():
            self.put(group, name, table[one], put_in(k, c, start), way, where)
            start = off(start, s, one)

    def screw(self, group: str, c: Across, way: tuple, head: str, least: float, most: float, where: str):
        length, k = longest(most, least), axis_of(way)[0]
        if length is None:
            self.problems.append(f"{where}: no stock screw between {least:.3f} and {most:.3f} in; left empty")
            return
        self.put(group, "#10-32 button screw", stock.SCREWS[length], put_in(k, c, head), way, where)

    # ------------------------------------------------------------------------------------------------ the joints
    def bolt(self, group: str, c: Across, way: tuple, through: list[str], where: str,
             into: tuple[float, float] | None = None, wall: str | None = None):
        """A #10-32 button head pointing out along `way`, through these bodies from the head on. It ends in a Nylock,
        or goes `into` a thread this far. `wall`: it only goes through a tube's near wall. Drills what is ours."""
        k, s = axis_of(way)
        for b in through:
            if b in self.flat or len(self.spans[b]) == 3:
                self.hole(b, c, axis=k)
        for a, b in itertools.pairwise(through):
            gap = abs(self.num(self.face(a, k, -s)) - self.num(self.face(b, k, s)))
            if gap > 0.002:
                self.problems.append(f"{where}: {gap:.3f} in of air between {a} and {b}")
        head = self.face(through[0], k, s)
        far = off(head, -s, wall) if wall else self.face(through[-1], k, -s)
        grip = abs(self.num(head) - self.num(far))
        if into:
            self.screw(group, c, way, head, grip + into[0], grip + into[1], where)
            return
        length = stock.through_bolt(grip)
        if length is None:
            self.problems.append(f"{where}: no stock screw for a grip of {grip:.3f} in; left empty")
            return
        self.screw(group, c, way, head, length, length, where)
        self.put(group, "#10-32 Nylock", stock.NUT, put_in(k, c, far), back(way), where)

    def tube_end(self, group: str, tube: str, end: int, to: str, where: str, wall: str = "0.125 in",
                 over: str | None = None):
        """A 2x1 tube's end on a plate: a WCP-2067 plug, three screws through the plate and four through the tube.
        `over`: something on the plate's other side that those three go through first."""
        k = next(a for a in range(3) if to in self.spans and a in self.spans[to])
        size = {a: self.num(hi) - self.num(lo) for a, (lo, hi) in self.spans[tube].items() if a != k}
        wide, thin = max(size, key=size.get), min(size, key=size.get)
        c = {a: middle(self.spans[tube][a]) for a in size}
        stop, way = self.face(tube, k, end), tuple(end * (a == k) for a in range(3))
        if abs(self.num(stop) - self.num(self.face(to, k, -end))) > 0.002:
            self.problems.append(f"{where}: {tube} doesn't touch {to}")
        self.put(group, "tube plug", "WCP-2067", put_in(k, tuple(c.values()), stop), way, where,
                 turn=0.0 if wide == (1 if k == 0 else 0) else 90.0)
        for d in (-0.5, 0, 0.5):
            p = {**c, wide: off(c[wide], 1, d)}
            self.bolt(group, tuple(p.values()), way, [*([over] if over else []), to], f"{where}, end", IN_PLUG)
        for d, s in itertools.product((-0.5, 0.5), (1, -1)):
            p = {k: off(stop, -end, 0.5), wide: off(c[wide], 1, d)}
            self.bolt(group, tuple(p[a] for a in sorted(p)), tuple(s * (a == thin) for a in range(3)), [tube],
                      f"{where}, side", IN_PLUG[:1] * 2, wall)

    def standoff(self, group: str, c: Across, way: tuple, plate: str, long: str, where: str):
        """A post on a plate: spacers and one screw into a hole tapped in it. Only for a light stop: one #10 screw bends
        easily, so put it on the load list. Where a motor pushes on it, stack plates instead, as bumper_intake does."""
        k, s = axis_of(way)
        self.hole(plate, c, TAPPED, k)
        self.threads.add((where, plate))
        reach, thick = self.num(long), self.num(f"({self.face(plate, k, 1)}) - ({self.face(plate, k, -1)})")
        self.fill(group, c, way, self.face(plate, k, s), reach, where)
        self.screw(group, c, way, off(self.face(plate, k, s), s, long), reach + IN_PLATE, reach + thick, where)

    def dead_axle(self, group: str, c: Across, pairs: list[tuple[str, str]], where: str):
        """A 1/2 in hex shaft that stands still in hex holes, with a part turning on it. `pairs`: (plate that holds the
        shaft, plate that turns inside it), left and right. Spacers and collars leave nothing free to slide."""
        ends = sorted((self.face(p, 1, s) for p, _ in pairs for s in (1, -1)), key=self.num)
        self.put(group, "1/2 hex shaft", "WCP-2053, cut", put_in(1, c, ends[0]), (0, 1, 0), f"{where} shaft",
                 length=self.num(ends[-1]) - self.num(ends[0]))
        body = stock.BEARING_W - stock.FLANGE_T
        for plate, turning in pairs:
            s = 1 if self.num(self.face(plate, 1, 1)) > self.num(self.face(turning, 1, 1)) else -1
            way, seat = (0, s, 0), self.face(turning, 1, s)
            self.cut(plate, hexagon(c, 0.502))
            self.hole(turning, c, BEARING_HOLE)
            # Drawn in one piece, so it stays with the shaft; really its outside turns.
            self.put(group, "1/2 hex bearing", stock.BEARING, put_in(1, c, seat), way, where)
            start = off(seat, s, stock.FLANGE_T)
            self.fill(group, c, way, start, abs(self.num(self.face(plate, 1, -s)) - self.num(start)), where, True)
            inner = max(self.face(turning, 1, -s), off(seat, -s, body), key=lambda e, s=s: -s * self.num(e))
            self.put(group, "shaft collar", "WCP-0799", put_in(1, c, inner), back(way), where)

    def spread(self, group: str, c: Across, way: tuple, near: str, far: str, where: str,
               tapped: bool = False):
        """Two plates held apart: spacers between them and one bolt through it all, its head on `near`'s outside.
        `way` is where the head points. `tapped`: into a thread in `far`, with no nut."""
        k, s = axis_of(way)
        start, stop = self.face(near, k, -s), self.face(far, k, s)
        self.fill(group, c, back(way), start, abs(self.num(start) - self.num(stop)), where)
        self.hole(near, c, axis=k)
        self.hole(far, c, TAPPED if tapped else TEN, k)
        head, end = self.face(near, k, s), self.face(far, k, -s)
        if tapped:
            self.threads.add((where, far))
            grip = abs(self.num(head) - self.num(stop))
            self.screw(group, c, way, head, grip + IN_PLATE, abs(self.num(head) - self.num(end)), where)
            return
        length = stock.through_bolt(abs(self.num(head) - self.num(end)))
        if length is None:
            self.problems.append(f"{where}: no stock screw is long enough")
            return
        self.screw(group, c, way, head, length, length, where)
        self.put(group, "#10-32 Nylock", stock.NUT, put_in(k, c, end), back(way), where)

    def corner_block(self, group: str, corner: tuple[str, str, str], side: int, plate: str, use: list[Across],
                     where: str):
        """SDS's block between a front swerve module's two plates, and a plate on its side face. `corner`: the frame's
        corner at the rail's bottom, its y without a sign; `side`: 1 left, -1 right; `use`: which of its holes, (in
        from the corner, up), take a screw."""
        x, y, z = corner
        self.put(group, "corner block", BLOCK["pn"], (x, f"{'' if side > 0 else '-'}({y})", z), (0, 0, 1), where,
                 turn=0.0 if side > 0 else -90.0)
        for a, b in use:
            if (a, b) not in BLOCK["holes"]:
                self.problems.append(f"{where}: the corner block has no hole {a} in from the corner and {b} up")
            self.bolt(group, (off(x, -1, a), off(z, 1, b)), (0, side, 0), [plate], f"{where} bolt", IN_BLOCK)

    def stub(self, group: str, c: Across, way: tuple, turning: str, holds: list[str], where: str,
             hole: Across | None = None, flush: bool = False):
        """A short 1/2 in hex shaft that stands still in hex holes, with one plate turning on it: nothing runs across
        the robot. `way` is from the turning plate to the ones that hold the shaft, listed in that order. A collar on
        each end, spacers between. `hole`: the turning plate's own place for it, when that is drawn somewhere else.
        `flush`: the far end stops at the plate, with a screw and a washer in it instead of a collar."""
        k, s = axis_of(way)
        for a, b in itertools.pairwise(holds):
            if abs(self.num(self.face(a, k, s)) - self.num(self.face(b, k, -s))) > 0.002:
                self.problems.append(f"{where}: air between {a} and {b}")
        for plate in holds:
            self.cut(plate, hexagon(c, 0.502), k)
        self.hole(turning, hole or c, BEARING_HOLE, k)
        seat, body = self.face(turning, k, s), stock.BEARING_W - stock.FLANGE_T
        low = max(self.face(turning, k, -s), off(seat, -s, body), key=lambda e: -s * self.num(e))
        high = self.face(holds[-1], k, s)
        start = off(seat, s, stock.FLANGE_T)
        self.put(group, "1/2 hex bearing", stock.BEARING, put_in(k, c, seat), way, where)
        self.fill(group, c, way, start, abs(self.num(self.face(holds[0], k, -s)) - self.num(start)), where, True)
        self.put(group, "shaft collar", "WCP-0799", put_in(k, c, low), back(way), where)
        if flush:
            self.put(group, "1/4-20 end screw", "1/4-20 x 3/4", put_in(k, c, high), way, where)
        else:
            self.put(group, "shaft collar", "WCP-0799", put_in(k, c, high), way, where)
        end = off(low, -s, COLLAR_W)
        self.put(group, "1/2 hex shaft", "WCP-2053, cut", put_in(k, c, end), way, f"{where} shaft",
                 length=abs(self.num(high) - self.num(end)) + (-0.01 if flush else COLLAR_W))

    def line(self, group: str, c: Across, way: tuple, start: str, things: list, where: str) -> str:
        """Everything on a turning 1/2 in hex shaft, one against the next from `start` along `way`. A thing is a
        family ("shaft collar", "24T pulley", "flex wheel"), a length of spacers in inches, ("to", place) for spacers
        up to there, ("roller", place) for a tube roller that ends there, or ("bearing", plate, "first" or "last"):
        which side of the plate its flange is on, the first or the last one we get to. Gives back where the last thing
        ends."""
        k, s = axis_of(way)
        at = start
        for thing in things:
            if isinstance(thing, int | float):
                self.fill(group, c, way, at, thing, where, True)
                at = off(at, s, float(thing))
            elif thing[0] == "to":
                self.fill(group, c, way, at, s * (self.num(thing[1]) - self.num(at)), where, True)
                at = thing[1]
            elif thing[0] == "roller":
                long = s * (self.num(thing[1]) - self.num(at))
                self.put(group, "roller tube", "2 in tube in a sleeve, cut", put_in(k, c, at), way, where,
                         length=long)
                self.put(group, "roller plug", "roller plug", put_in(k, c, at), way, where)
                self.put(group, "roller plug", "roller plug", put_in(k, c, off(thing[1], -s, PLUG_W)), way, where)
                at = thing[1]
            elif thing[0] == "bearing":
                _, plate, flange = thing
                first = flange == "first"
                self.hole(plate, c, BEARING_HOLE, k)
                seat = self.face(plate, k, -s if first else s)
                should = off(seat, -s, stock.FLANGE_T if first else stock.BEARING_W - stock.FLANGE_T)
                if abs(self.num(at) - self.num(should)) > 0.012:
                    miss = self.num(should) - self.num(at)
                    self.problems.append(f"{where}: the bearing in {plate} is {miss:+.3f} in from what comes before it")
                faces = back(way) if first else way
                self.put(group, "1/2 hex bearing", stock.BEARING, put_in(k, c, seat), faces, where)
                at = off(seat, s, stock.BEARING_W - stock.FLANGE_T if first else stock.FLANGE_T)
            else:
                lo, hi = EXTENT[thing]
                row = next(iter(family(thing)[1]))
                self.put(group, thing, row, put_in(k, c, off(at, s, -lo)), way, where)
                at = off(at, s, hi - lo)
        return at

    def shaft(self, group: str, c: Across, way: tuple, start: str, end: str, where: str):
        """The turning hex shaft itself."""
        k, _ = axis_of(way)
        self.put(group, "1/2 hex shaft", "WCP-2053, cut", put_in(k, c, start), way, f"{where} shaft",
                 length=abs(self.num(end) - self.num(start)))

    def motor44(self, group: str, c: Across, way: tuple, plate: str, angles: tuple[int, ...], where: str = "motor"):
        """A Kraken X44 on a plate, its shaft through it along `way`; the screws' heads are on the shaft's side."""
        self.kraken(group, c, way, plate, angles, where, "Kraken X44")

    def kraken(self, group: str, c: Across, way: tuple, plate: str, angles: tuple[int, ...], where: str = "motor",
               motor: str = "Kraken X60"):
        """Either Kraken on a plate, as `motor44`."""
        m, deep = (X44, X44["drilled"]) if motor == "Kraken X44" else (stock.X60, stock.X60["reach"])
        k, s = axis_of(way)
        self.hole(plate, c, "0.76 in", k)
        for p in round_at(c, m["circle"] / 2, angles):
            self.bolt(group, p, way, [plate], f"{where} bolt", (0.125, deep))
        self.put(group, motor, m["pn"], put_in(k, c, self.face(plate, k, -s)), way, where)

    def mesh(self, name: str, a: Across, b: Across, teeth: tuple[int, int]):
        """Two 20 DP gears that should mesh: `real_check` looks at their distance."""
        self.gears.append((name, a, b, *teeth))

    def gearbox(self, group: str, way: tuple, near: str, far: str, shafts: dict[str, Across],
                stages: list[gears.Stage], why: str, motor: str = "Kraken X60", past: dict[str, float] | None = None,
                angles: tuple[int, ...] = (30, 150, 210, 330), where: str = "gearbox") -> dict[str, str]:
        """Our own gearbox between two plates. `way` is from `near`, which the motor is on, to `far`. `shafts`: each
        one's middle; the one called "motor" is the motor's own (leave it out if something else drives the first).
        A stage's gears share one place along the shafts. Bearings, spacers and a collar on each shaft come by
        themselves; the gap between the plates has to be right, and when it isn't it says which one is. `past`: how far
        a shaft sticks out of `far`, for a sprocket on it. Gives back where each shaft's stack ends, for `line`.

        `why`: why a bought planetary won't do. That is the first choice; without a reason this is a fault."""
        (k, s), past = axis_of(way), past or {}
        inside, outside = self.face(near, k, s), self.face(near, k, -s)
        gap = s * (self.num(self.face(far, k, -s)) - self.num(inside))
        spots = {n: (self.num(a), self.num(b)) for n, (a, b) in shafts.items()}
        at = gears.places(stages, self.num)
        rows, bad = gears.plan(spots, stages, at, gap)
        if bad:
            fits = gears.wide(spots, stages, at)
            self.problems.append(f"{where}, plates {gap:.4f} in apart: {'; '.join(bad)}. " + (
                f"{fits:.4f} in apart works" if fits else "No distance up to 2 in more works: move a gear or a shaft"))
        ends = {}
        for shaft, c in shafts.items():
            if shaft == "motor":
                continue
            on = f"{where}, {shaft}"
            things = [w if gears.teeth_of(w) else "shaft collar" if w == "collar" else long
                      for w, long in rows.get(shaft, ())]
            things = [("bearing", near, "last"), *things, *([("bearing", far, "first")] if things else [])]
            ends[shaft] = self.line(group, c, way, off(inside, -s, stock.BEARING_W - stock.FLANGE_T), things, on)
            self.shaft(group, c, way, off(outside, s, 0.01),
                       off(self.face(far, k, s), s, past.get(shaft, -0.01)), on)
        if "motor" in shafts:
            self.kraken(group, shafts["motor"], way, near, angles, f"{where} motor", motor)
        shank = (X44 if motor == "Kraken X44" else stock.X60)["shaft"][1]
        thick = s * (self.num(inside) - self.num(outside))
        for i, (stage, u) in enumerate(zip(stages, at, strict=True), 1):
            (a, small), (b, big) = stage.small, stage.big
            self.mesh(f"{where}, stage {i}", shafts[a], shafts[b], (small, big))
            if a == "motor":
                under, over = thick + u, thick + u + gears.WIDE - shank
                if over > 0:
                    self.problems.append(f"{where}, stage {i}: the motor's shaft ends {over:.3f} in before its gear "
                                         "does")
                self.put(group, gears.name(small, True), gears.MOTOR[small][0],
                         put_in(k, shafts[a], off(inside, s, u)), way, f"{where}, motor")
                self.extras += [("WCP-1740", 1, f"screw in the end of the {where}'s motor shaft, holds its gear"),
                                ("SplineXS spacers", 1, f"fill the {where}'s motor shaft beside its gear: "
                                 f"{under - 0.1875:.2f} in under it and {max(0, -over):.2f} in past it")]
        self._own_box(where, near, stages, why, gap + 2 * thick)
        return ends

    def _own_box(self, where: str, near: str, stages: list[gears.Stage], why: str, deep: float):
        """Ours beside the planetary that comes nearest: nobody should draw a big box for a small job."""
        want, (px, long) = gears.ratio(stages), gears.planetary(gears.ratio(stages))
        (x, y), ours = stock.PX["size"], least_box(self.flat[near][1])
        self.boxes.append(f"{where}: ours is {want:.1f}:1 and {ours[1]:.1f} x {ours[0]:.1f} x {deep:.1f} in; a "
                          f"PlanetaryX of {math.prod(px)}:1 ({' x '.join(map(str, px))}) is {x} x {y} x {long} in, "
                          f"both without the motor. Ours because: {why.strip() or '(no reason given)'}")
        if not why.strip():
            self.problems.append(f"{where}: say why a bought planetary won't do (`why`)")

    def planetary(self, group: str, c: Across, way: tuple, plate: str, shim: str, stages: tuple[int, ...],
                  angles: tuple[int, ...], where: str = "gearbox", motor: str = "Kraken X60"):
        """A PlanetaryX with a Kraken X60 (or X44) on a plate's outside, and the output shaft's bearing in the plate.
        The shim between them makes room for the bearing's flange. `angles`: which of its tapped holes get a screw."""
        k, s = axis_of(way)
        self.hole(plate, c, BEARING_HOLE, k)
        self.hole(shim, c, "1.3 in", k)
        for p in round_at(c, stock.PX["circle"] / 2, angles):
            self.bolt(group, p, back(way), [plate, shim], f"{where} bolt", IN_GEARBOX)
        thick = [self.num(self.spans[b][k][1]) - self.num(self.spans[b][k][0]) for b in (plate, shim)]
        if thick[0] < stock.BEARING_W - stock.FLANGE_T - 0.002 or thick[1] < stock.FLANGE_T - 1e-6:
            self.problems.append(f"{where}: the plate or the shim is too thin for the bearing")
        self.put(group, "1/2 hex bearing", stock.BEARING, put_in(k, c, self.face(plate, k, s)), way, f"{where} shaft",
                 turn=90.0)
        seat, long = self.face(shim, k, s), stock.PX["base"] + len(stages) * stock.PX["stage"]
        row = [stock.PX["kit"], *(f"{stages.count(n)} x {stock.PX['stages'][n]}" for n in sorted({*stages}))]
        self.put(group, "PlanetaryX", " + ".join(row), put_in(k, c, seat), back(way), where, turn=90.0, length=long)
        number = {"Kraken X60": stock.X60, "Kraken X44": X44}[motor]["pn"]
        self.put(group, motor, number, put_in(k, c, off(seat, s, long)), back(way), f"{where}, motor")

    def plate_sprocket(self, group: str, c: Across, way: tuple, ring: str, plate: str, where: str = "sprocket"):
        """A 54T plate sprocket on a plate, over a ring plate, with four bolts on its 2 in circle."""
        k, s = axis_of(way)
        seat = self.face(ring, k, s)
        self.there("54T sprocket", (seat, off(seat, s, TOOTH))[::s], k)
        self.hole(ring, c, "1.35 in", k)
        for p in round_at(c, 1, (45, 135, 225, 315)):
            self.bolt(group, p, way, ["54T sprocket", ring, plate], f"{where} bolt")
        self.put(group, "54T sprocket", "WCP-1995", put_in(k, c, seat), way, where, turn=15.0)

    def shaft_sprocket(self, group: str, c: Across, way: tuple, plate: str, shim: str, beside: str, where: str):
        """The 16T sprocket on a planetary's output, in line with sprocket `beside`: its hub against the plate's
        bearing, held by a ring in the shaft's groove."""
        k, s = axis_of(way)
        mid = middle(self.spans[beside][k])
        room = s * (self.num(self.face(plate, k, -s)) - self.num(mid)) - HUB / 2
        if not 0 <= room < 0.03:
            self.problems.append(f"{where}: {room:.4f} in between the sprocket's hub and the bearing, not 0 to 0.03")
        hub = HUB / 2
        end, box = off(mid, -s, hub + GROOVE + LAND), self.face(shim, k, s)
        self.put(group, "16T sprocket", "WCP-0578", put_in(k, c, mid), way, where, turn=90.0)
        self.put(group, "retaining ring", "am-2371", put_in(k, c, off(mid, -s, hub + 0.002)), back(way), where)
        self.put(group, "grooved hex shaft", "WCP-1367, cut", put_in(k, c, end), way, where, turn=90.0,
                 length=abs(self.num(box) - self.num(end)) + 0.48)

    def output(self, group: str, c: Across, way: tuple, plate: str, shim: str, things: list, where: str):
        """What sits on a planetary's output shaft: `things` from the plate's bearing on (see `line`), then a ring in
        the shaft's groove."""
        k, s = axis_of(way)
        first = len(self.items)
        end = self.line(group, c, back(way), self.face(plate, k, -s), things, where)
        self.items[first:] = [replace(p, turn=90.0) for p in self.items[first:]]     # as the gearbox's hex socket is
        tip, box = off(end, -s, 0.002 + GROOVE + LAND), self.face(shim, k, s)
        self.put(group, "retaining ring", "am-2371", put_in(k, c, off(end, -s, 0.002)), back(way), where)
        self.put(group, "grooved hex shaft", "WCP-1367, cut", put_in(k, c, tip), way, where, turn=90.0,
                 length=abs(self.num(box) - self.num(tip)) + 0.48)

    def belt(self, group: str, run_: ChainRun, mid: str, teeth: tuple[int, int], belt: int, name: str):
        """A 9 mm HTD belt as a band, its middle at `mid` across the robot. `teeth`: the big pulley's and the small
        one's."""
        self.belts.append((name, run_.centre, *teeth, belt))
        self.band(name, run_, mid, BELT_W, BELT_OUT, 0.02)
        self.own(group, name, [name], BELTS.get(belt, "no WCP belt"), f"HTD 5 mm belt, 9 mm wide, {belt}T", "rubber")
        if belt not in BELTS:
            self.problems.append(f"{name}: WCP has no {belt}T belt 9 mm wide")

    def band(self, name: str, run_: ChainRun, mid: str, wide: float, out: float, into: float):
        """A loop round two circles, from `into` inside the pitch line to `out` past it."""
        far = f"{name} inside"
        rise = f"({run_.big_r} - {run_.small_r})"
        long = f"sqrt({run_.centre} * {run_.centre} - {rise} * {rise})"
        for body, half, by in ((name, wide / 2, out), (far, wide / 2 + 0.01, -into)):
            y, by = (off(mid, -1, half), off(mid, 1, half)), f"({inch(by)})"
            self.plate(body, [run_.beside(up, along, by) for up, along in
                              ((True, "0 in"), (True, long), (False, long), (False, "0 in"))], y, CHAIN)
            for c, r in ((run_.big, run_.big_r), (run_.small, run_.small_r)):
                self.add("solid.cylinder", base=list(put_in(1, c, y[0])), axis="Y", height=inch(2 * half),
                         diameter=f"2 * ({r} + {by})", operation="join", targets=[body])
        self.add("solid.combine", target=name, tools=[far], operation="cut")

    def chain(self, group: str, run_: ChainRun, beside: str, teeth: tuple[int, int], links: int, name: str = "Chain"):
        """#25 chain as a band as wide as its rivets and as high as its link plates, open where the teeth go."""
        self.chains.append((name, run_.centre, *teeth, links))
        mid = middle(self.spans[beside][1])
        self.band(name, run_, mid, 0.3, LINK_H, LINK_H)
        for c, d in ((run_.big, "4.48 in"), (run_.small, "1.44 in")):
            self.add("solid.cylinder", base=list(put_in(1, c, off(mid, -1, 0.0625))), axis="Y", height="0.125 in",
                     diameter=d, operation="cut", targets=[name])
        self.own(group, "Chains" if name == "Chain" else name, [name], f"#25 chain, {links} links",
                 "WCP roller chain, master link's clip inward",
                 "steel")

    def tightener(self, group: str, run_: ChainRun, way: tuple, plate: str, along: float,
                  up: bool = True):
        """A small bearing on a bolt in a slot in the plate, just touching the outside of the upper run. With the small
        sprocket behind the big one, `up` is the lower run."""
        where = "chain tightener"
        s, face = axis_of(way)[1], self.face(plate, 1, axis_of(way)[1])
        ends = [run_.beside(up, inch(along), inch(LINK_H + v)) for v in (-0.04, 0.36)]
        self.slot(plate, *ends, run_.heading(up))
        c = run_.beside(up, inch(along), inch(LINK_H + IDLER[0] / 2 + 0.01))
        self.put(group, "#10 spacer", stock.SPACERS[0.125], put_in(1, c, face), way, where)
        self.put(group, "R3 bearing", "R3-2RS", put_in(1, c, off(face, s, 0.125)), way, where)
        head, far = off(face, s, 0.125 + IDLER[1]), self.face(plate, 1, -s)
        length = stock.through_bolt(abs(self.num(head) - self.num(far)))
        self.put(group, "#10-32 button screw", stock.SCREWS[length], put_in(1, c, head), way, where)
        self.put(group, "#10-32 Nylock", stock.NUT, put_in(1, c, far), back(way), where)

    def hinge(self, name: str, fixed: str, moving: str, c: Across, value: str):
        """The joint `moving` turns on, about y. It follows a circle in each part, so it follows the sizes. `angle`:
        left out, SolidCraft adds half a turn to a part that starts more than 90 degrees from where it was drawn."""
        for part in (fixed, moving):
            self.add("component.activate", component=part)
            self.add("sketch.create", plane=SIDE, name=f"{name} on {part}")
            self.add("sketch.circle.center", center=list(c), radius="0.25 in", id="axle")
            self.add("sketch.finish")
        self.add("component.activate", component="root")
        a, b = ({"occurrence": f"{p}:1", "sketch": f"{name} on {p}", "curve": "axle"} for p in (fixed, moving))
        self.add("joint.create", type="revolute", name=name, flip=True, angle=0, value=value, quiet=True, a=a, b=b)

    def move(self, name: str, kind: str, fixed: str, moving: str, at: list[float], way: list[float], value: str):
        """Any other joint, a "slider" or a "revolute", through a point (inches). Unlike `hinge` it doesn't follow the
        sizes: a slide only needs its direction, but a turn has to be placed again when its middle moves."""
        turn = -1 if kind == "revolute" and abs(way[1]) > 0.5 else 1
        side = {"point": [v * MM for v in at], "z": [turn * v for v in way]}
        self.add("joint.create", type=kind, name=name, flip=True, angle=0, value=value, quiet=True,
                 a={"occurrence": f"{fixed}:1", **side}, b={"occurrence": f"{moving}:1", **side})

    # ------------------------------------------------------------------------------------------- room for the wires
    def wire(self, group: str, name: str, points: list[Across], span: tuple[str, str]):
        """A motor's wires, lying flat along `points` on a part that moves with `group`: nothing to buy or make, only
        room that has to stay free (`real_check` looks at it like at any part)."""
        body, wide = f"{WIRE} {name}", f"{WIRE_WIDE / 2} in"
        for i, (a, b) in enumerate(itertools.pairwise(points)):
            way = f"atan2(({b[1]}) - ({a[1]}), ({b[0]}) - ({a[0]}))"
            x, z = f"{wide} * sin({way})", f"{wide} * cos({way})"
            rim = [(f"({p[0]}) {s} {x}", f"({p[1]}) {t} {z}")
                   for p, s, t in ((a, "-", "+"), (a, "+", "-"), (b, "+", "-"), (b, "-", "+"))]
            self.plate(body if i == 0 else f"{body} {i + 1}", rim, span, WIRES)
            if i:
                self.add("solid.cylinder", base=list(put_in(1, a, span[0])), axis="Y", diameter=f"2 * {wide}",
                         height=f"({span[1]}) - ({span[0]})", operation="join", targets=[body])
                self.add("solid.combine", target=body, tools=[f"{body} {i + 1}"], operation="join")
        self._wires(group, body)

    def wire_through(self, group: str, name: str, c: Across, span: tuple[str, str]):
        """The same where they go across the robot."""
        body = f"{WIRE} {name}"
        self.rod(body, put_in(1, c, span[0]), "Y", f"({span[1]}) - ({span[0]})", f"{WIRE_WIDE} in", WIRES)
        self._wires(group, body)

    def wire_loop(self, group: str, name: str, c: Across, hub: float, room: float, span: tuple[str, str],
                  wedge: tuple[float, float] | None = None):
        """Where the slack at a joint swings: a flat ring round the pivot, out to `room`. `wedge`: only from this angle
        up to that one, in degrees up from forward."""
        body = f"{WIRE} {name}"
        self.rod(body, put_in(1, c, span[0]), "Y", f"({span[1]}) - ({span[0]})", f"{2 * room} in", WIRES,
                 f"{2 * hub} in")
        if wedge:
            a, b = wedge[1], wedge[0] + 360              # what is left out
            rim = [c, *round_at(c, 2 * room, [a + (b - a) * i / 4 for i in range(5)])]
            self.plate(f"{body}, not there", rim, (off(span[0], -1, 0.01), off(span[1], 1, 0.01)), WIRES)
            self.add("solid.combine", target=body, tools=[f"{body}, not there"], operation="cut")
        self._wires(group, body)

    def _wires(self, group: str, body: str):
        name = f"{group} wires"
        if not any(c == "component.create" and p["name"] == name for c, p in self.todo):
            self.add("component.create", name=name, parent=group, activate=False)
            self.add("component.metadata.set", component=name, bom_type="reference")
        self.add("component.move_bodies", bodies=[body], component=name)
        self.add("appearance.assign", bodies=[body], color=WIRES, opacity=0.35)

    # --------------------------------------------------------------------------------------- checks and laser files
    def audit(self, holes: list[dict]) -> list[str]:
        """The holes really in the design against the ones the joints made: a hole somebody added, moved or closed."""
        want = {(b, *k[1:]) for b, made in self.made.items() for k in made if k[0] == "hole"}
        found, bad = set(), []
        for h in holes:
            if h["body"] not in self.made:
                continue
            k = max(range(3), key=lambda k: abs(h["axis"][k]))
            c, d = [q / MM for j, q in enumerate(h["center"]) if j != k], h["diameter"] / MM
            hit = next((w for w in want if w[:2] == (h["body"], k) and math.dist(w[2:4], c) < 0.003
                        and abs(w[4] - d) < 0.002), None)
            if hit:
                found.add(hit)
            else:
                bad.append(f"{h['body']}: the {d:.3f} in hole at ({c[0]:.2f}, {c[1]:.2f}) belongs to no joint")
        gone = sorted(want - found)
        return bad + [f"{b}: the {d:.3f} in hole at ({x:.2f}, {z:.2f}) is gone" for b, _, x, z, d in gone]

    def clear_spot(self, body: str) -> tuple[float, float]:
        """A place on a flat part's face well away from its edges and holes."""
        edge = self.flat[body][1]
        lines = list(zip(edge, edge[1:] + edge[:1], strict=True))
        round_ = [(k[2:4], k[4] / 2) for k in self.made[body]]
        q = self.pocketed_as(body)
        windows = [pockets.dots(x) + q.at for x in q.found] if q else []
        x, z = ([p[j] for p in edge] for j in (0, 1))
        best, spot = -1.0, edge[0]
        for i, j in itertools.product(range(1, 40), repeat=2):
            p = (min(x) + (max(x) - min(x)) * i / 40, min(z) + (max(z) - min(z)) * j / 40)
            if within(p, edge) and not any(within(p, w[::3].tolist()) for w in windows):
                room = min([*(to_line(p, *ab) for ab in lines), *(math.dist(p, c) - r for c, r in round_),
                            *(float(np.linalg.norm(w - p, axis=1).min()) for w in windows)])
                if room > best:
                    best, spot = room, p
        return spot


def _turn(a: tuple, b: tuple, c: tuple) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def within(p: tuple, rim: list) -> bool:
    """Whether a point is inside an outline."""
    lines = zip(rim, rim[1:] + rim[:1], strict=True)
    return sum((a[1] > p[1]) != (b[1] > p[1])
               and p[0] < a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]) for a, b in lines) % 2 == 1


def axis_of(way: tuple) -> tuple[int, int]:
    k = next(k for k in range(3) if way[k])
    return k, way[k]


def back(way: tuple) -> tuple:
    return tuple(-w for w in way)


def to_line(p: tuple, a: tuple, b: tuple) -> float:
    d = (b[0] - a[0], b[1] - a[1])
    t = max(0, min(1, ((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / (d[0] ** 2 + d[1] ** 2)))
    return math.dist(p, (a[0] + t * d[0], a[1] + t * d[1]))


# ---------------------------------------------------------------------------------------- placing and checking
def fit(build: Callable[[dict[str, float]], Kit], design: Path, out: Path, lib: Path,
        change: dict[str, str] | None = None, after: dict[str, str] | None = None) -> Kit:
    """Change sizes if asked (and `after` once the parts are in), then choose the bought parts for the sizes as they
    are and place them. Any old ones come out first. The kit that comes back also has `made_as` (occurrence: part) and
    `bom`."""
    names = {c["name"] for c in run([("component.list", {"compact": True})], design)[0]["components"]}
    first = [("component.delete", {"component": n}) for n in sorted(names) if n.endswith(" hardware")]
    first += [("parameters.change", {"changes": change})] if change else []
    *_, holes, listed = run([*first, ("inspect.holes", {}), ("parameters.list", {"filter": "user"})], design)
    k = build(inches(listed))
    k.problems += k.audit(holes["holes"])
    todo, seen = [*first], set()
    for g in sorted({p.group for p in k.items}):
        todo.append(("component.create", {"name": f"{g} hardware", "parent": g, "activate": False}))
    start = len(todo)
    for p in k.items:
        file = str(stock.library(lib, p.family, family, COLORS))
        how = {"parameters": {"length": f"{p.length:.4f} in", "pn": p.row}} if p.length else {"configuration": p.row}
        key = (p.family, p.row)
        todo.append(("component.insert_design", {
            "path": file, **how, "parent": f"{p.group} hardware", "name": f"{p.family} {p.row}", "matrix": p.matrix(),
            **({"reuse": True} if key in seen else {})}))
        seen.add(key)
    last = [("parameters.change", {"changes": after})] if after else []
    got = run([*todo, *last, ("assembly.bom", {})], design, out)
    k.made_as = {r["occurrence"]: p for r, p in zip(got[start:start + len(k.items)], k.items, strict=True)}
    k.bom = got[-1]
    return k


def label(k: Kit, side: dict) -> str:
    part = k.made_as.get(side["path_ids"][-1]) if side.get("path_ids") else None
    return f"{part.family} ({part.where})" if part else side["name"]


def still(design: Path, change: dict[str, str]) -> tuple[list[dict], dict]:
    """Every overlap with the mechanism in this position."""
    turn = ("parameters.change", {"changes": change})
    check = run([turn, ("inspect.clearance", {"min_volume": 0.05})], design)[1]
    again = [("inspect.interference", {"bodies": [h["a"]], "against": [h["b"]]})
             for h in (*check["overlaps"], *check["unchecked"]) if h["b"]]
    found = [h for r in run([turn, *again], design)[1:] for h in r["interferences"]] if again else []
    return found, {k: check[k] for k in ("pairs_checked", "unchecked", "elapsed_ms")}


def swing(design: Path, part: str, joint: str, first: float, last: float, step: float = 1.0) -> list[dict]:
    """Move a part with everything on it from one joint value to another: each pair's nearest miss, and every place
    where it was closer than NEAR. Without a `clearance` SolidCraft leaves out pairs whose boxes never meet."""
    ask = {"occurrence": f"{part}:1", "joint": joint, "from": first, "to": last, "step": step, "clearance": NEAR * MM}
    got, tree = run([("inspect.sweep_clearance", ask), ("component.list", {})], design)
    owner = {b if isinstance(b, str) else b["name"]: c["name"] for c in tree["components"] for b in c["bodies"]}
    placed = {o["id"]: o["name"] for c in tree["components"] for o in c["children"]}

    def name(body: str) -> str:
        own, _, path = body.partition("@occ[")
        part = placed[int(path[:-1].split("/")[-1])] if path else owner.get(own, own)
        return part.split(":")[0] if own.strip('"').startswith("P (") or own.strip('"') == "P" else own.strip('"')

    return [{"a": name(p["a"]), "b": name(p["b"]), "miss": (p["min_clearance"] or 0) / MM, "at": p["at"],
             "near": p["overlap_intervals"], "unchecked": p["unchecked_steps"]} for p in got["pairs"]]


def lasers(k: Kit, design: Path, folder: Path, rest: dict[str, str]) -> dict[str, Path]:
    """The flat parts as 1:1 DXF files (in mm), one per part number, with the mechanism at `rest`, as drawn."""
    folder.mkdir(parents=True, exist_ok=True)
    out, todo, seen = {}, [("parameters.change", {"changes": rest})], set()
    for body, (axis, _) in k.flat.items():
        number = k.numbers[body]
        if number in seen:
            continue
        seen.add(number)
        out[body] = folder / f"{number}.dxf"
        s = 1 if k.num(middle(k.spans[body][axis])) > 0 else -1
        point = put_in(axis, k.clear_spot(body), k.num(k.face(body, axis, s)))
        todo.append(("file.export_face_dxf", {"body": body, "point": [q * MM for q in point],
                                              "path": str(out[body].resolve())}))
    run(todo, design)
    return out


def misread(k: Kit, files: dict[str, Path]) -> list[str]:
    """Where a laser file and the design disagree: the holes' sizes, how big the part is, or its pockets. How far it is
    turned doesn't count: one part can stand in the design at two angles, and has one file."""
    bad = []
    for body, path in files.items():
        holes, size, _ = read_dxf(path)
        rim = k.flat[body][1]
        want = sorted(round(key[4], 3) for key in k.made.get(body, ()) if key[0] == "hole")
        if size:
            across, big = least_box(corners(path)), least_box(rim)
        else:                                            # a disc: its outline is the biggest circle
            across, holes = [holes[-1]] * 2, holes[:-1]
            big = sorted(max(p[i] for p in rim) - min(p[i] for p in rim) for i in (0, 1))
        if [round(h, 3) for h in holes] != want:
            bad.append(f"{path.name}: {len(holes)} round holes in the file, {len(want)} in the design, or other sizes")
        if any(abs(a - b) > 0.002 for a, b in zip(across, big, strict=True)):
            bad.append(f"{path.name}: {across[0]:.3f} x {across[1]:.3f} in; the part is {big[0]:.3f} x {big[1]:.3f}")
        if q := k.pocketed_as(body):
            bad += [f"{path.name}: {b}" for b in as_cut(q, path)[0]]
    return bad


@dataclass(frozen=True)
class Cutout:
    """A pocketed plate as its laser file has it. Square inches, and what `pockets.measure` found."""
    pockets: int
    before: float                                        # the same plate with only its holes
    after: float
    walls: dict[str, float]


def as_cut(q: Pocketed, path: Path) -> tuple[list[str], Cutout]:
    """A pocketed plate's laser file, measured from the file alone: what is wrong with it, and what it is. Only which
    of its openings are pockets comes from us, by their sizes."""
    rim, *rest = sorted(loops(path), key=lambda x: -abs(pockets.area(x)))
    found, holes, want = [], [], sorted(pockets.area(x) for x in q.found)
    for x in rest:
        size = abs(pockets.area(x))
        hit = next((w for w in want if abs(w - size) < 0.002), None) if len(x) > 1 else None
        if hit is not None:
            want.remove(hit)
        (holes if hit is None else found).append(x)
    walls = pockets.measure(found, rim, holes)
    due = pockets.measure(q.found, pockets.outline(q.rim), [*(pockets.ring(*h) for h in q.holes),
                                                            *(pockets.outline(c) for c in q.cuts)])
    bad = [f"{len(want)} of its {len(q.found)} pockets are not in the file as they should be"] if want else []
    if len(holes) != len(q.cuts) + sum(not _in_a_cut(q, c) for c, _ in q.holes):
        bad.append(f"{len(holes)} openings that are no pockets, which is not how many holes it has")
    for n, what in (("rib", "a rib"), ("edge", "the outer wall"), ("hole", "the wall round a hole"),
                    ("corner", "a pocket's corner radius")):
        least = getattr(q.settings, n)
        if walls[n] < least - 0.0001:
            bad.append(f"{what} is {walls[n]:.4f} in, thinner than the {least:.4f} in asked for")
        elif not want and math.isfinite(due[n]) and abs(walls[n] - due[n]) > 0.002:
            bad.append(f"{what} is {walls[n]:.4f} in where it should be {due[n]:.4f} in: a pocket has moved")
    whole = abs(pockets.area(rim)) - sum(abs(pockets.area(x)) for x in holes)
    return bad, Cutout(len(found), whole, whole - sum(abs(pockets.area(x)) for x in found), walls)


def _in_a_cut(q: Pocketed, c: tuple) -> bool:
    """A slot's end: no hole of its own in the file."""
    return any(min(to_line(c, *ab) for ab in zip(cut, cut[1:] + cut[:1], strict=True)) < 0.001 for cut in q.cuts)


def loops(path: Path) -> list[list]:
    """Every closed line in a laser file, as lines and arcs. Inches."""
    out, left = [], []
    for kind, d in _shapes(path):
        if kind == "CIRCLE":
            out.append(pockets.ring((d[10], d[20]), d[40]))
        elif kind == "ARC":
            a, b = (math.radians(d[n]) for n in (50, 51))
            left.append(pockets.Arc((d[10], d[20]), d[40], a, (b - a) % math.tau))
        elif kind == "LINE":
            left.append(pockets.Line((d[10], d[20]), (d[11], d[21])))
    while left:
        loop = [left.pop()]
        while math.dist(loop[-1].b, loop[0].a) > 1e-3 or len(loop) == 1:
            end = loop[-1].b
            far = [min(math.dist(end, p.a), math.dist(end, p.b)) for p in left]
            i = min(range(len(left)), key=far.__getitem__, default=-1)
            if i < 0 or far[i] > 1e-3:
                raise ValueError(f"{path.name}: a line in it doesn't close")
            p = left.pop(i)
            loop.append(p if math.dist(end, p.a) <= math.dist(end, p.b) else p.back())
        out.append(loop)
    return out


def parts_list(k: Kit, path: Path) -> list[dict]:
    """The parts list as a table (.csv): what to make, then what to buy, with `k.extras`: what isn't drawn."""
    cut: dict[str, list[float]] = defaultdict(list)
    for p in k.items:
        if p.row.endswith(", cut"):
            cut[p.row].append(p.length)
    for body, span in k.spans.items():
        if len(span) == 3 and body in k.numbers:         # our own tubes
            cut[k.numbers[body]].append(max(k.num(b) - k.num(a) for a, b in span.values()))
    ours = {n for b, n in k.numbers.items() if b in k.spans}

    def lengths(number: str) -> str:
        many = Counter(round(v, 3) for v in cut[number]) if number in cut else {}
        return "; ".join(f"{n} x {v:.3f}" for v, n in sorted(many.items()))

    rows = [{"part number": r["part_number"], "how many": int(r.get("quantity") or r["count"]),
             "what": r.get("description") or r.get("name") or "", "cut to, in": lengths(r["part_number"]),
             "material": m if (m := r.get("material") or "") != "Default" else ""} for r in k.bom["rows"]
            if r["part_number"]]                             # a part of the design with nothing in it yet has none
    rows += [{"part number": n, "how many": q, "what": what, "cut to, in": "", "material": ""}
             for n, q, what in k.extras]
    rows.sort(key=lambda r: (r["part number"] not in ours, r["part number"]))
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["part number", "how many", "what", "cut to, in", "material"])
        w.writeheader()
        w.writerows(rows)
    return rows


def least_box(points: list[tuple[float, float]]) -> list[float]:
    """The smaller and the bigger side of the narrowest box round these points, however it has to be turned."""
    found = []
    points = sorted({(round(x, 4), round(y, 4)) for x, y in points})
    if len(points) > 60:                                 # a pocketed plate's: only the outermost count
        points = hull(points)
    for a, b in itertools.combinations(points, 2):
        long = math.dist(a, b)
        c, s = (b[0] - a[0]) / long, (b[1] - a[1]) / long
        across = [p[1] * c - p[0] * s for p in points]
        off_ = a[1] * c - a[0] * s
        if min(max(across) - off_, off_ - min(across)) < 1e-3:      # the line is an edge: the rest is on one side
            along = [p[0] * c + p[1] * s for p in points]
            found.append((max(across) - min(across), max(along) - min(along)))
    return sorted(min(found, key=lambda f: (round(f[0], 3), f[1])))


def hull(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    out: list = []
    for way in (sorted(points), sorted(points)[::-1]):
        part: list = []
        for p in way:
            while len(part) > 1 and _turn(part[-2], part[-1], p) <= 0:
                part.pop()
            part.append(p)
        out += part[:-1]
    return out


def corners(path: Path) -> list[tuple[float, float]]:
    """The ends of every straight line in a laser file. Inches."""
    return [(d[a], d[b]) for kind, d in _shapes(path) if kind == "LINE" for a, b in ((10, 20), (11, 21))]


def read_dxf(path: Path) -> tuple[list[float], list[tuple[float, float]], int]:
    """A file's hole sizes, the overall width and height, and how many lines and arcs it has. Inches."""
    shapes, ends = _shapes(path), corners(path)
    holes = sorted(round(2 * d[40], 4) for kind, d in shapes if kind == "CIRCLE")
    size = [(round(min(e[k] for e in ends), 4), round(max(e[k] for e in ends), 4)) for k in (0, 1)] if ends else []
    return holes, size, sum(kind in ("LINE", "ARC") for kind, _ in shapes)


def _shapes(path: Path) -> list[tuple[str, dict[int, float]]]:
    text = path.read_text(encoding="utf8", errors="replace").splitlines()
    pairs = [(int(a), b.strip()) for a, b in zip(text[::2], text[1::2], strict=False)]
    start = next(k for k, p in enumerate(pairs) if p == (2, "ENTITIES"))
    shapes: list[tuple[str, dict[int, float]]] = []
    for code, value in pairs[start + 1:]:
        if code == 0:
            shapes.append((value, {}))
        elif shapes and code in (10, 20, 11, 21, 40, 50, 51):
            shapes[-1][1][code] = float(value) / (1 if code > 41 else MM)
    return shapes
