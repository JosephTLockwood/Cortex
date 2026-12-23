"""Roadmap T1: the low arm's real drive in SolidCraft, from docs/research/arm_drive_spec.md.
Practice, not a robot to build.

`draw` makes our own plates and tubes from named dimensions, so a changed dimension moves them. `fit` then reads the
holes that are really there, picks the bought parts for them (shaper_trial's tables and rules) and places them. After a
change run `fit` again: it takes its old parts out first.

x forward, y left, z up, inches. The arm is drawn level and turned by the joint "Hinge". Whatever is ours and fixed is
in the part "Frame", what swings in "Arm", and "Room" is what is already there: swerve, rails, bumper, floor, ring.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

from cortex.calc.chains import chain_for
from cortex.concept import shaper_trial as kit
from cortex.concept.sc_design import MM, SIDE, Design, inches, run

SEASON = "5712-24-ARM"
ANGLES = {"hold": 11.0, "podium": 38.077, "base": 59.427, "amp": 112.023}
BIG, SMALL, LINKS = 54, 16, 70
CENTRE = chain_for("#25", SMALL, BIG, LINKS).center_in
PLATE, TUBE, CHAIN, ROOM = "#3f7fbf", "#9aa0a6", "#3c3c3c", "#6b7280"


def pitch_r(teeth: int) -> float:
    return 0.125 / math.sin(math.pi / teeth)


# name: (expression, what it is). The first three are S6's names, so the two layouts can be compared.
DIMS = {
    "hinge_x": ("-8 in", "the hinge, from the robot's middle"),
    "hinge_z": ("3.135 in", "the hinge, above the carpet"),
    "arm_length": ("18 in", "hinge to the arm's tip"),
    "arm_t": ("0.25 in", "arm plate"),
    "hinge_t": ("0.25 in", "hinge plate"),
    "ring_t": ("0.25 in", "plate between the arm and its sprocket"),
    "shim_t": ("0.0625 in", "plate between the hinge plate and the gearbox: room for the bearing's flange"),
    "inside": ("7.25 in", "robot's middle to an arm plate's inner face"),
    "lane": ("0.5 in", "between an arm plate and its hinge plate: sprocket and chain"),
    "drive_angle": ("29.5 deg", "how far up from the hinge the small sprocket is"),
    "chain_centre": (f"{CENTRE:.5f} in", f"what {LINKS} links of #25 set for {BIG}T and {SMALL}T"),
    "big_r": (f"{pitch_r(BIG):.5f} in", f"{BIG}T pitch radius"),
    "small_r": (f"{pitch_r(SMALL):.5f} in", f"{SMALL}T pitch radius"),
    "stop_low": ("11 deg", "the arm rests on its lower stops here: the hold angle, the lowest a held ring allows"),
    "stop_high": ("114 deg", "and against its upper stops here"),
    "tube_at": ("6.6 in", "the arm's tube, along the arm"),
    "tube_1": ("3.6 in", "the back frame tubes, ahead of the hinge"),
    "tube_2": ("7.1 in", "the front frame tubes, ahead of the hinge"),
    "rail_bottom": ("1.75 in", "the frame rails, above the carpet"),
    "rail_in": ("14 in", "robot's middle to a side rail's inner face"),
    "angle": ("0 deg", "the arm now, up from level"),
}
OUT = "(inside + arm_t)"                                 # the arm plate's outer face
HP = f"({OUT} + lane)"                                   # the hinge plate's inner face
HP2 = f"({HP} + hinge_t)"
SPROCKET = f"({OUT} + ring_t + 0.059 in)"                # the chain's middle
DX, DZ = "(hinge_x + chain_centre * cos(drive_angle))", "(hinge_z + chain_centre * sin(drive_angle))"
LEAN = "asin((big_r - small_r) / chain_centre)"
TIP, CHAIN_H = 1.0, "0.114 in"                           # half a #25 link plate's height
ARM = [("-1.3 in", "-1.25 in"), ("1.3 in", "-1.25 in"), ("6 in", "-3.7 in"), ("arm_length", "-4.9 in"),
       ("arm_length", "0.3 in"), ("5 in", "1.25 in"), ("-1.3 in", "1.25 in")]
HINGE_PLATE = [(-3.0, 1.7), (-2.85, 2.8), (1.2, 3.45), (4.95, 3.45), (4.95, 1.3), (7.55, 0.6), (7.55, -1.35),
               (3.0, -1.35), (2.6, -1.9), (1.4, -1.9), (-0.9, -0.8)]
LOW_AT, HIGH_AT = 2.1, 2.9                               # along the arm, where its edges meet the stops
PIN = 0.1875                                             # a stop's spacer, from its middle
GEARBOX_BOLTS = (45, 90, 225, 315)                       # the tapped holes that no chain runs over


def world(x: str, z: str) -> tuple[str, str]:
    return f"(hinge_x + ({x}))", f"(hinge_z + ({z}))"


def turned(x: float, z: float, by: str) -> tuple[str, str]:
    """A point of the arm, in the robot, with the arm at `by`."""
    return world(f"({x:.5f} in) * cos({by}) - ({z:.5f} in) * sin({by})",
                 f"({x:.5f} in) * sin({by}) + ({z:.5f} in) * cos({by})")


def stops() -> tuple[tuple[str, str], tuple[str, str]]:
    slope = (-3.7 + 1.25) / (6 - 1.3)
    n = math.hypot(1, slope)
    low = (LOW_AT + PIN * slope / n, -1.25 + slope * (LOW_AT - 1.3) - PIN / n)
    return turned(*low, "stop_low"), turned(HIGH_AT, 1.25 + PIN, "stop_high")


def on_strand(up: bool, along: str, off: str) -> tuple[str, str]:
    """A point beside the chain's straight run, `off` outward of it."""
    way = f"(drive_angle {'-' if up else '+'} {LEAN})"
    s = "" if up else "-"
    return world(f"({along}) * cos({way}) - ({s}(big_r + {off})) * sin({way})",
                 f"({along}) * sin({way}) + ({s}(big_r + {off})) * cos({way})")


class Drive(Design):
    def __init__(self):
        super().__init__({})
        self.cuts = 0

    def hole(self, body: str, x: str, z: str, y: tuple[str, str], d: str):
        self.add("solid.cylinder", base=[x, f"({y[0]}) - 0.01 in", z], axis="Y",
                 height=f"({y[1]}) - ({y[0]}) + 0.02 in", diameter=d, operation="cut", targets=[body])

    def cut(self, body: str, outline: list[tuple[str, str]], y: tuple[str, str]):
        self.cuts += 1
        self.add("sketch.create", plane=SIDE, name=f"{body} cut {self.cuts}", offset=f"-(({y[0]}) + ({y[1]})) / 2")
        self.add("sketch.line", points=[list(p) for p in outline], closed=True)
        self.add("sketch.finish")
        self.add("solid.extrude", distance=f"({y[1]}) - ({y[0]}) + 0.02 in", direction="symmetric", operation="cut",
                 targets=[body])

    def both(self, y: tuple[str, str]):
        """A left part's y ends, and the same part's on the right."""
        return ("left", y), ("right", (f"-({y[1]})", f"-({y[0]})"))

    def own(self, parent: str, name: str, bodies: list[str], number: str, text: str, material: str):
        """Our own part, as many alike as there are bodies: one row of the parts list."""
        self.add("component.create", name=name, parent=parent, activate=False, bom_quantity=str(len(bodies)))
        self.add("component.move_bodies", bodies=bodies, component=name)
        self.add("component.metadata.set", component=name, part_number=number, description=text, material=material)


def hexagon(x: str, z: str, af: float) -> list[tuple[str, str]]:
    """Corners up and down, as the library's hex parts have them."""
    r = af / math.sqrt(3)
    turns = [math.radians(60 * k + 30) for k in range(6)]
    return [(f"{x} + {r * math.cos(a):.5f} in", f"{z} + {r * math.sin(a):.5f} in") for a in turns]


def tube(d: Drive, name: str, x: tuple[str, str], y: tuple[str, str], z: tuple[str, str]):
    """A 2x1x1/8 tube along y."""
    d.box(name, x, y, z, TUBE)
    w = "0.125 in"
    d.add("solid.box", corner=[f"{x[0]} + {w}", f"({y[0]}) - 0.01 in", f"{z[0]} + {w}"], operation="cut",
          length=f"({x[1]}) - ({x[0]}) - 0.25 in", width=f"({y[1]}) - ({y[0]}) + 0.02 in",
          height=f"({z[1]}) - ({z[0]}) - 0.25 in", targets=[name], name=f"{name} inside")


def cross(d: Drive, body: str, axis: str, at: list[str], through: str, dia: str = "0.201 in"):
    """A hole across a tube, both walls."""
    d.add("solid.cylinder", base=at, axis=axis, height=through, diameter=dia, operation="cut", targets=[body])


def draw() -> list[tuple[str, dict]]:
    d = Drive()
    for name, (value, text) in DIMS.items():
        d.parameter(name, value, text)
    for name in ("Room", "Frame", "Arm"):
        d.add("component.create", name=name, parent="root", activate=False, grounded=name != "Arm")
    hinge = world("0 in", "0 in")
    ten, r45 = "0.201 in", math.sqrt(0.5)

    # --- what swings, drawn level
    arm_y, plates = ("inside", OUT), []
    for side, y in d.both(arm_y):
        body = f"Arm plate {side}"
        plates.append(body)
        d.plate(body, [world(*p) for p in ARM], y, PLATE)
        d.hole(body, *hinge, y, "1.125 in")
        for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
            d.hole(body, *world(f"{sx * r45:.5f} in", f"{sz * r45:.5f} in"), y, ten)
        for k in (-0.5, 0, 0.5):
            d.hole(body, *world(f"tube_at + {k} in", "0 in"), y, ten)
    d.own("Arm", "Arm plates", plates, f"{SEASON}-01", "Arm plate, 1/4 in", "6061-T6")
    ring = (OUT, f"{OUT} + ring_t")
    d.rod("Ring plate", (hinge[0], ring[0], hinge[1]), "Y", "ring_t", "2.5 in", PLATE)
    d.hole("Ring plate", *hinge, ring, "1.35 in")
    for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        d.hole("Ring plate", *world(f"{sx * r45:.5f} in", f"{sz * r45:.5f} in"), ring, ten)
    d.own("Arm", "Ring plates", ["Ring plate"], f"{SEASON}-03", "Ring under the 54T sprocket, 1/4 in", "6061-T6")
    x = world("tube_at", "0 in")[0]
    tube(d, "Arm tube", (f"{x} - 1 in", f"{x} + 1 in"), ("-inside", "inside"), ("hinge_z - 0.5 in", "hinge_z + 0.5 in"))
    for y in ("inside - 0.5 in", "-(inside - 0.5 in)"):
        for k in (-0.5, 0.5):
            cross(d, "Arm tube", "Z", [f"{x} + {k} in", y, "hinge_z - 0.6 in"], "1.2 in")
    d.own("Arm", "Arm tubes", ["Arm tube"], f"{SEASON}-04", "Arm tube, WCP-0922 cut to length", "6061-T6")

    # --- what holds it
    low, high = stops()
    hp, plates, x_gear = (HP, HP2), [], (DX, DZ)
    zs = [f"(rail_bottom + {v} in)" for v in (0.5, 1.0, 1.5)]
    for side, y in d.both(hp):
        body = f"Hinge plate {side}"
        plates.append(body)
        d.plate(body, [world(f"{a} in", f"{b} in") for a, b in HINGE_PLATE], y, PLATE)
        d.cut(body, hexagon(*hinge, 0.502), y)
        d.hole(body, *x_gear, y, "1.125 in")
        for a in GEARBOX_BOLTS:
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            d.hole(body, f"{DX} + {c:.5f} in", f"{DZ} + {s:.5f} in", y, ten)
        for p in (low, high):
            d.hole(body, *p, y, "0.159 in")              # tapped #10-32 after the laser
        for t in ("tube_1", "tube_2"):
            for z in zs:
                d.hole(body, world(t, "0 in")[0], z, y, ten)
        ends = [on_strand(True, "2.42 in", f"{CHAIN_H} + {v} in") for v in (-0.04, 0.36)]     # the tightener's slot
        for p in ends:
            d.hole(body, *p, y, ten)
        way = f"(drive_angle - {LEAN})"
        half = (f"0.1005 in * cos({way})", f"0.1005 in * sin({way})")
        d.cut(body, [(f"{ends[0][0]} - {half[0]}", f"{ends[0][1]} - {half[1]}"),
                     (f"{ends[0][0]} + {half[0]}", f"{ends[0][1]} + {half[1]}"),
                     (f"{ends[1][0]} + {half[0]}", f"{ends[1][1]} + {half[1]}"),
                     (f"{ends[1][0]} - {half[0]}", f"{ends[1][1]} - {half[1]}")], y)
    d.own("Frame", "Hinge plates", plates, f"{SEASON}-02", "Hinge plate, 1/4 in; two holes tapped #10-32", "6061-T6")
    y = (HP2, f"{HP2} + shim_t")
    d.box("Gearbox shim", (f"{DX} - 1 in", f"{DX} + 1 in"), y, (f"{DZ} - 1.25 in", f"{DZ} + 1.25 in"), PLATE)
    d.hole("Gearbox shim", *x_gear, y, "1.3 in")
    for a in GEARBOX_BOLTS:
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        d.hole("Gearbox shim", f"{DX} + {c:.5f} in", f"{DZ} + {s:.5f} in", y, ten)
    d.own("Frame", "Shims", ["Gearbox shim"], f"{SEASON}-05", "Gearbox shim, 1/16 in", "6061-T6")
    tubes = []
    for t in ("tube_1", "tube_2"):
        x = world(t, "0 in")[0]
        for side, y in d.both((HP2, "rail_in")):
            body = f"Frame tube {t[-1]} {side}"
            tubes.append(body)
            tube(d, body, (f"{x} - 0.5 in", f"{x} + 0.5 in"), y, ("rail_bottom", "rail_bottom + 2 in"))
            for end in (f"{y[0]} + 0.5 in", f"{y[1]} - 0.5 in"):
                for z in (zs[0], zs[2]):
                    cross(d, body, "X", [f"{x} - 0.6 in", end, z], "1.2 in")
    d.own("Frame", "Frame tubes", tubes, f"{SEASON}-06", "Frame tube, WCP-0922 cut to length", "6061-T6")
    chain(d)
    room(d, tubes, zs)

    for part in ("Frame", "Arm"):                        # the hinge follows this circle, so it follows the dimensions
        d.add("component.activate", component=part)
        d.add("sketch.create", plane=SIDE, name=f"Hinge on {part}")
        d.add("sketch.circle.center", center=list(hinge), radius="0.25 in", id="axle")
        d.add("sketch.finish")
    d.add("component.activate", component="root")
    d.add("joint.create", type="revolute", name="Hinge", flip=True, value="angle", quiet=True,
          a={"occurrence": "Frame:1", "sketch": "Hinge on Frame", "curve": "axle"},
          b={"occurrence": "Arm:1", "sketch": "Hinge on Arm", "curve": "axle"})
    return d.todo


def chain(d: Drive):
    """The chain as a band as wide as its rivets and as high as its link plates, open where the sprockets' teeth go."""
    y = (f"{SPROCKET} - 0.15 in", f"{SPROCKET} + 0.15 in")
    name = "Chain"
    for op, off in (("new", f"({CHAIN_H})"), ("cut", f"(-({CHAIN_H}))")):
        body, wide = (name, y) if op == "new" else ("Chain inside", (f"{y[0]} - 0.01 in", f"{y[1]} + 0.01 in"))
        long = "sqrt(chain_centre * chain_centre - (big_r - small_r) * (big_r - small_r))"
        r2 = f"(small_r + {off})"

        def end(up: bool, far: bool, off=off, long=long):
            return on_strand(up, long if far else "0 in", off)

        d.plate(body, [end(True, False), end(True, True), end(False, True), end(False, False)], wide, CHAIN)
        for c, r in ((world("0 in", "0 in"), f"(big_r + {off})"), ((DX, DZ), r2)):
            d.add("solid.cylinder", base=[c[0], wide[0], c[1]], axis="Y", height=f"({wide[1]}) - ({wide[0]})",
                  diameter=f"2 * {r}", operation="join", targets=[body])
    d.add("solid.combine", target=name, tools=["Chain inside"], operation="cut")
    for c, r in ((world("0 in", "0 in"), "2.24 in"), ((DX, DZ), "0.72 in")):
        d.hole(name, *c, (f"{SPROCKET} - 0.0525 in", f"{SPROCKET} + 0.0525 in"), f"2 * {r}")
    text = "WCP roller chain, master link's clip inward"
    d.own("Frame", "Chains", [name], f"#25 chain, {LINKS} links", text, "steel")


def room(d: Drive, tubes: list[str], zs: list[str]):
    """What the chassis and the concept already put there. For checking only, never in the parts list."""
    made = []

    def box(name, x, y, z, color=ROOM):
        d.box(name, x, y, z, color)
        made.append(name)

    for side, s in (("left", 1), ("right", -1)):
        def span(a: float, b: float, s=s) -> tuple[str, str]:
            return tuple(f"{v} in" for v in sorted((s * a, s * b)))
        box(f"Back module {side}", ("-13 in", "-6.3 in"), span(8.3, 13.95), ("1.5 in", "6.17 in"))
        rail = f"Side rail {side}"
        box(rail, ("-8.75 in", "8.75 in"), span(14, 15), ("rail_bottom", "rail_bottom + 2 in"))
        for t in ("tube_1", "tube_2"):
            for z in zs:
                x = world(t, "0 in")[0]
                d.hole(rail, x, z, span(14, 15), "0.201 in")
                d.hole(rail, x, z, span(14.125, 15), "0.5 in")          # for the head and the key
        box(f"Side bumper {side}", ("-13 in", "13 in"), span(15, 18.386), ("2.5 in", "7.5 in"))
    box("Raised back rail", ("-13 in", "-12 in"), ("-8.3 in", "8.3 in"), ("4 in", "6 in"))
    box("Back bumper", ("-16.386 in", "-13 in"), ("-18.386 in", "18.386 in"), ("2.5 in", "7.5 in"))
    slope = "tan(11 deg)"
    top = [("-4 in", "0.5 in"), ("2 in", f"0.5 in + 6 in * {slope}")]
    d.plate("Floor plate", [*top, *((x, f"{z} - 0.125 in") for x, z in reversed(top))], ("-7 in", "7 in"), ROOM)
    d.rod("Intake roller", ("-10.9 in", "-7 in", "3.1 in"), "Y", "14 in", "1.25 in", ROOM)
    made += ["Floor plate", "Intake roller"]
    d.add("component.move_bodies", bodies=made, component="Room")
    d.add("component.metadata.set", component="Room", bom_type="reference")
    ring = world("7.3 in", "-3.3 in")
    d.rod("Ring", ring[:1] + ("0 in",) + ring[1:], "Z", "2 in", "14 in", "#d9822b", bore="10 in")
    d.add("component.create", name="Held ring", parent="Arm", activate=False)
    d.add("component.move_bodies", bodies=["Ring"], component="Held ring")
    d.add("component.metadata.set", component="Held ring", bom_type="reference")
    d.add("appearance.assign", bodies=[*made, "Ring"], color=ROOM, opacity=0.25)


# ------------------------------------------------------------------------------------------ the parts we buy
PLUG = (1.74, 0.74, 0.75)                                # WCP-2067.step: tapped #10-32, 0.0625 in counterbores
HUB, TOOTH = 0.375, 0.118                                # WCP-0578.step and WCP-1995.step
LAND, GROOVE = 0.045, 0.04                               # the gearbox shaft's end, cut back, and WCP-1367.step's groove
COLLAR_W, IDLER = 0.25, (0.5, 0.196)                     # WCP-0799.step; an R3 bearing
NEAR = 0.05                                              # moving parts closer than this are listed
RING_T = 0.035                                           # andymark.com am-2371
COLORS = {"54T sprocket": "#26282b", "16T sprocket": "#26282b", "tube plug": "#c3cad3", "shaft collar": "#26282b",
          "R3 bearing": "#c9b037", "retaining ring": "#8d9299", "grooved hex shaft": "#8d9299"}


def family(name: str) -> tuple[list, dict[str, float]]:
    cyl, hexa = kit.cyl, kit.hexagon
    if name == "54T sprocket":                           # teeth drawn as a plain disc
        ring = [cyl(0.196, TOOTH, 0, "cut", math.cos(math.radians(a)), math.sin(math.radians(a)))
                for a in range(0, 360, 30)]
        return [cyl(4.4423, TOOTH, 0, "new"), *hexa(1.125, TOOTH, 0, "cut", "Bore"), *ring], {"WCP-1995": 0}
    if name == "16T sprocket":                           # its middle is z = 0
        return [cyl(1.386, 0.11, -0.055, "new"), cyl(0.75, HUB, -HUB / 2, "join"),
                *hexa(0.502, HUB, -HUB / 2, "cut", "Bore")], {"WCP-0578": 0}
    if name == "tube plug":                              # the seat is the tube's end
        x, y, z = PLUG
        side = [("solid.cylinder", {"base": kit.i(v, -0.4, -0.5), "axis": "Y", "height": "0.8 in", "operation": "cut",
                                    "diameter": "0.196 in", "targets": ["P"]}) for v in (-0.5, 0, 0.5)]
        return [("solid.box", {"corner": kit.i(-x / 2, -y / 2, -z), "length": f"{x} in", "width": f"{y} in",
                               "height": f"{z} in", "operation": "new", "body_name": "P"}),
                *(cyl(0.196, z, -z, "cut", v) for v in (-0.5, 0, 0.5)), *side], {"WCP-2067": 0}
    if name == "shaft collar":
        return [cyl(1.0, COLLAR_W, 0, "new"), *hexa(0.5, COLLAR_W, 0, "cut", "Bore")], {"WCP-0799": 0}
    if name == "R3 bearing":
        return [cyl(IDLER[0], IDLER[1], 0, "new"), cyl(0.192, IDLER[1], 0, "cut")], {"R3-2RS": 0}
    if name == "retaining ring":
        return [cyl(0.61, RING_T, 0, "new"), cyl(0.47, RING_T, 0, "cut")], {"am-2371": 0}
    if name == "grooved hex shaft":                      # z = 0 is the end with the groove
        rest = LAND + GROOVE
        return [*hexa(0.498, f"length - {rest} in", rest, "new", "Hex"), cyl(0.468, rest, 0, "join"),
                *hexa(0.498, LAND, 0, "join", "End")], {}
    return kit.family(name)


# --------------------------------------------------------------------------------------------- choosing them
@dataclass(frozen=True)
class Part:
    """One bought part. Its own z points along `way`, its x along the robot's x (y for a part along x), then turned."""
    group: str                                           # Arm or Frame: what it moves with
    family: str
    row: str
    at: tuple[float, float, float]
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
        return [v for k in range(3) for v in (a[k], b[k], z[k], f"{self.at[k]:.6f} in")]


def longest(most: float, least: float) -> float | None:
    """The longest stock screw no longer than `most`, if it is at least `least`."""
    fits = [s for s in kit.SCREWS if least - 1e-6 <= s <= most + 1e-6]
    return max(fits, default=None)


class Fitting:
    """Reads the holes, names the joint each belongs to, and gives it its parts. A hole nobody claims is a problem."""

    def __init__(self, holes: list[dict], v: dict[str, float]):
        self.v, self.parts, self.problems, self.notes = v, [], [], []
        self.out = v["inside"] + v["arm_t"]
        self.hp = self.out + v["lane"]
        self.hp2 = self.hp + v["hinge_t"]
        self.box = self.hp2 + v["shim_t"]
        self.mid = self.out + v["ring_t"] + TOOTH / 2
        self.lines: dict[tuple, dict[str, dict]] = {}
        across = []
        for h in (h for h in holes if h["body"] != "Chain"):
            c, a = [q / MM for q in h["center"]], h["axis"]
            k = max(range(3), key=lambda k: abs(a[k]))
            one = {"body": h["body"], "d": h["diameter"] / MM, "c": c, "axis": k}
            if k == 1:
                key = (1 if c[1] > 0 else -1, round(c[0], 3), round(c[2], 3))
                same = next((o for o in self.lines if o[0] == key[0] and math.dist(o[1:], key[1:]) < 0.003), key)
                name = h["body"].removesuffix(" left").removesuffix(" right")
                self.lines.setdefault(same, {})[f"{name} {one['d']:.3f}"] = one
            else:
                across.append(one)
        for (s, x, z), at in self.lines.items():
            self._line(s, x, z, at)
        self._across(across)
        self._hinge()
        self._gearbox()
        self._tightener()

    def put(self, group: str, family: str, row: str, x: float, y: float, z: float, way: int, where: str, **more):
        self.parts.append(Part(group, family, row, (x, y, z), (0, way, 0), where, **more))

    def screw(self, group: str, x: float, y: float, z: float, way: int, most: float, least: float, where: str):
        length = longest(most, least)
        if length is None:
            self.problems.append(f"{where}: no stock screw between {least:.3f} and {most:.3f} in; left empty")
        else:
            self.put(group, "#10-32 button screw", kit.SCREWS[length], x, y, z, way, where)
        return length

    def _line(self, s: int, x: float, z: float, at: dict[str, dict]):
        v, names, side = self.v, {n.rsplit(" ", 1)[0] for n in at}, "left" if s > 0 else "right"
        d = max(h["d"] for h in at.values())
        where = f"{side}, at ({x:.2f}, {z:.2f})"
        if "Arm plate" in names and d > 1:
            return                                       # the hinge's bearing
        if names == {"Arm plate", "Ring plate"}:
            face = self.out + v["ring_t"] + TOOTH
            grip = face - v["inside"]
            length = kit.through_bolt(grip)
            self.put("Arm", "#10-32 button screw", kit.SCREWS[length], x, s * face, z, s, f"sprocket bolt {where}")
            self.put("Arm", "#10-32 Nylock", kit.NUT, x, s * v["inside"], z, -s, f"sprocket bolt {where}")
        elif names == {"Arm plate"} and math.hypot(x - v["hinge_x"], z - v["hinge_z"]) < 1.01:
            self.notes.append(f"{where}: sprocket hole, not used on this side (both arm plates are the same part)")
        elif names == {"Arm plate"}:
            self.screw("Arm", x, s * self.out, z, s, v["arm_t"] + 0.375, v["arm_t"] + 0.25, f"arm tube {where}")
        elif "Side rail" in names and "Hinge plate" in names:
            self.screw("Frame", x, s * self.hp, z, -s, v["hinge_t"] + 0.375, v["hinge_t"] + 0.25, f"frame tube {where}")
            self.screw("Frame", x, s * (v["rail_in"] + 0.125), z, s, 0.5, 0.375, f"frame tube at the rail {where}")
        elif "Gearbox shim" in names and d < 1:
            grip = v["hinge_t"] + v["shim_t"]
            self.screw("Frame", x, s * self.hp, z, -s, grip + 0.5, grip + 0.25, f"gearbox bolt {where}")
        elif names == {"Hinge plate"} and d < 0.17:
            long = v["arm_t"] + v["lane"]
            self.screw("Frame", x, s * v["inside"], z, -s, long + v["hinge_t"], long + 0.1875, f"stop {where}")
            y, fit = self.hp, kit.stack(long, kit.SPACERS)
            if fit is None:
                self.problems.append(f"stop {where}: no stock spacers make {long:.4f} in")
            for one in fit or ():
                self.put("Frame", "#10 spacer", kit.SPACERS[one], x, s * y, z, -s, f"stop {where}")
                y -= one
        elif names <= {"Hinge plate", "Gearbox shim"} and (s < 0 or d > 1):
            if s < 0:
                self.notes.append(f"{where}: gearbox hole, not used on this side (both hinge plates are the same part)")
        elif names == {"Side rail"} or not names & {"Arm plate", "Hinge plate", "Ring plate", "Gearbox shim"}:
            pass
        else:
            self.problems.append(f"{where}: {d:.3f} in hole through {', '.join(sorted(names))} has no part")

    def _across(self, holes: list[dict]):
        """The screws through a tube's wide sides into its plugs, and the plugs."""
        tubes: dict[str, list[dict]] = {}
        for h in holes:
            if "tube" in h["body"]:
                tubes.setdefault(h["body"], []).append(h)
        v = self.v
        for body, hs in tubes.items():
            arm = body == "Arm tube"
            k, group = (2 if arm else 0), "Arm" if arm else "Frame"
            mid = v["hinge_z"] if arm else v["hinge_x"] + v[f"tube_{body.split()[2]}"]
            for c in sorted({(tuple(round(q, 4) for i, q in enumerate(h["c"]) if i != k)) for h in hs}):
                for s in (1, -1):
                    at = list(c)
                    at.insert(k, mid + s * 0.5)
                    way = tuple(s if i == k else 0 for i in range(3))
                    self.parts.append(Part(group, "#10-32 button screw", kit.SCREWS[0.375], tuple(at), way,
                                           f"{body}, side of a plug"))
            if arm:
                ends = [(s, s * v["inside"]) for s in (1, -1)]
                x, z, turn = v["hinge_x"] + v["tube_at"], v["hinge_z"], 0.0
            else:
                s = 1 if body.endswith("left") else -1
                ends = [(-s, s * self.hp2), (s, s * v["rail_in"])]
                x, z, turn = mid, v["rail_bottom"] + 1, 90.0
            for way, y in ends:
                self.put(group, "tube plug", "WCP-2067", x, y, z, way, body, turn=turn)

    def _hinge(self):
        v, (x, z) = self.v, (self.v["hinge_x"], self.v["hinge_z"])
        long = 2 * self.hp2
        self.put("Frame", "1/2 hex shaft", "WCP-2053, cut", x, -self.hp2, z, 1, "hinge shaft", length=long)
        body = kit.BEARING_W - kit.FLANGE_T
        for s in (1, -1):
            # Drawn in one piece, so it stays with the shaft; really its outside turns with the arm.
            self.put("Frame", "1/2 hex bearing", kit.BEARING, x, s * self.out, z, s, "hinge")
            y = self.out + kit.FLANGE_T
            fit = kit.stack(self.hp - y, kit.HEX_SPACERS)
            if fit is None:
                self.problems.append(f"hinge: no stock hex spacers make {self.hp - y:.4f} in")
            for one in fit or ():
                self.put("Frame", "1/2 hex spacer", kit.HEX_SPACERS[one], x, s * y, z, s, "hinge")
                y += one
            inner = min(v["inside"], self.out - body)
            self.put("Frame", "shaft collar", "WCP-0799", x, s * inner, z, -s, "hinge")
        self.put("Arm", "54T sprocket", "WCP-1995", x, self.out + v["ring_t"], z, 1, "sprocket", turn=15.0)

    def _gearbox(self):
        v = self.v
        a = math.radians(v["drive_angle"])
        x, z = v["hinge_x"] + v["chain_centre"] * math.cos(a), v["hinge_z"] + v["chain_centre"] * math.sin(a)
        self.driver = (x, z)
        bearing = self.hp2 - kit.BEARING_W + kit.FLANGE_T
        if bearing < self.hp - 0.002 or v["shim_t"] < kit.FLANGE_T - 1e-6:
            self.problems.append("gearbox bearing: the hinge plate or the shim is too thin for it")
        play = min(bearing, self.hp) - self.mid - HUB / 2
        if not 0 <= play < 0.03:
            self.problems.append(f"small sprocket: {play:.4f} in between its hub and the bearing; it needs 0 to 0.03")
        hub = self.mid - HUB / 2
        end = hub - GROOVE - LAND
        self.put("Frame", "1/2 hex bearing", kit.BEARING, x, self.hp2, z, 1, "gearbox shaft", turn=90.0)
        self.put("Frame", "16T sprocket", "WCP-0578", x, self.mid, z, 1, "gearbox shaft", turn=90.0)
        self.put("Frame", "retaining ring", "am-2371", x, hub - 0.002, z, -1, "gearbox shaft")
        self.put("Frame", "grooved hex shaft", "WCP-1367, cut", x, end, z, 1, "gearbox shaft", turn=90.0,
                 length=self.box + 0.48 - end)
        long = kit.PX["base"] + 2 * kit.PX["stage"]
        self.put("Frame", "PlanetaryX", "WCP-1476 + 2 x WCP-1475", x, self.box, z, -1, "gearbox", turn=90.0,
                 length=long)
        self.put("Frame", "Kraken X60", "WCP-0940", x, self.box + long, z, -1, "motor")

    def _tightener(self):
        """A bearing on a bolt in the slot, just touching the chain's slack side."""
        v = self.v
        way = math.radians(v["drive_angle"]) - math.asin((v["big_r"] - v["small_r"]) / v["chain_centre"])
        along, off = 2.42, v["big_r"] + 0.114 + IDLER[0] / 2 + 0.01
        x = v["hinge_x"] + along * math.cos(way) - off * math.sin(way)
        z = v["hinge_z"] + along * math.sin(way) + off * math.cos(way)
        y = self.hp - 0.125 - IDLER[1]
        where = "chain tightener"
        self.put("Frame", "#10 spacer", kit.SPACERS[0.125], x, self.hp, z, -1, where)
        self.put("Frame", "R3 bearing", "R3-2RS", x, self.hp - 0.125, z, -1, where)
        length = kit.through_bolt(self.hp2 - y)
        self.put("Frame", "#10-32 button screw", kit.SCREWS[length], x, y, z, -1, where)
        self.put("Frame", "#10-32 Nylock", kit.NUT, x, self.hp2, z, 1, where)


# ---------------------------------------------------------------------------------------- placing and checking
def clear(design: Path) -> list[tuple[str, dict]]:
    names = {c["name"] for c in run([("component.list", {"compact": True})], design)[0]["components"]}
    return [("component.delete", {"component": f"{g} hardware"}) for g in ("Arm", "Frame") if f"{g} hardware" in names]


def fit(design: Path, out: Path, lib: Path, change: dict[str, str] | None = None) -> Fitting:
    """Change dimensions if asked, read the holes, choose the parts and place them. Any old parts come out first."""
    first = [*clear(design), ("parameters.change", {"changes": {**(change or {}), "angle": "0 deg"}})]
    *_, holes, listed = run([*first, ("inspect.holes", {}), ("parameters.list", {"filter": "user"})], design)
    f = Fitting(holes["holes"], inches(listed))
    todo, seen = [*first], set()
    for g in ("Arm", "Frame"):
        todo.append(("component.create", {"name": f"{g} hardware", "parent": g, "activate": False}))
    start = len(todo)
    for p in f.parts:
        file = str(kit.library(lib, p.family, family, {**kit.COLORS, **COLORS}))
        how = {"parameters": {"length": f"{p.length:.4f} in", "pn": p.row}} if p.length else {"configuration": p.row}
        key = (p.family, p.row)
        todo.append(("component.insert_design", {
            "path": file, **how, "parent": f"{p.group} hardware", "name": f"{p.family} {p.row}", "matrix": p.matrix(),
            **({"reuse": True} if key in seen else {})}))
        seen.add(key)
    got = run([*todo, ("assembly.bom", {})], design, out)
    f.made = {r["occurrence"]: p for r, p in zip(got[start:-1], f.parts, strict=True)}
    f.bom = got[-1]
    return f


EXPECTED = {("#10-32 button screw", "Hinge plate"): "a stop's thread in its tapped hole"}


def label(f: Fitting, side: dict) -> str:
    part = f.made.get(side["path_ids"][-1]) if side.get("path_ids") else None
    return f"{part.family} ({part.where})" if part else side["name"]


def still(f: Fitting, design: Path, angle: float) -> tuple[list[dict], dict]:
    """Every overlap with the arm at this angle."""
    turn = ("parameters.change", {"name": "angle", "expression": f"{angle} deg"})
    check = run([turn, ("inspect.clearance", {"min_volume": 0.05})], design)[1]
    again = [("inspect.interference", {"bodies": [h["a"]], "against": [h["b"]]})
             for h in (*check["overlaps"], *check["unchecked"]) if h["b"]]
    found = [h for r in run([turn, *again], design)[1:] for h in r["interferences"]] if again else []
    return found, {k: check[k] for k in ("pairs_checked", "unchecked", "elapsed_ms")}


def swing(design: Path, first: float, last: float, step: float = 1.0) -> list[dict]:
    """Swing the arm with everything on it from one angle to another: each pair's nearest miss, and every angle where it
    was closer than NEAR. Without a `clearance` SolidCraft leaves out pairs whose boxes never meet, however close."""
    ask = {"occurrence": "Arm:1", "joint": "Hinge", "from": first, "to": last, "step": step, "clearance": NEAR * MM}
    got, tree = run([("inspect.sweep_clearance", ask), ("component.list", {})], design)
    owner = {b if isinstance(b, str) else b["name"]: c["name"] for c in tree["components"] for b in c["bodies"]}
    placed = {o["id"]: o["name"] for c in tree["components"] for o in c["children"]}

    def name(body: str) -> str:
        own, _, path = body.partition("@occ[")
        part = placed[int(path[:-1].split("/")[-1])] if path else owner.get(own, own)
        return part.split(":")[0] if own.strip('"').startswith("P (") or own.strip('"') == "P" else own.strip('"')

    return [{"a": name(p["a"]), "b": name(p["b"]), "miss": (p["min_clearance"] or 0) / MM, "at": p["at"],
             "near": p["overlap_intervals"], "unchecked": p["unchecked_steps"]} for p in got["pairs"]]


def lasers(f: Fitting, design: Path, folder: Path) -> dict[str, Path]:
    """The flat plates as 1:1 DXF files (in mm), one per part number. The mirror-image plates need no second file."""
    v, (gx, gz) = f.v, f.driver
    x, z = v["hinge_x"], v["hinge_z"]
    at = {"Arm plate left": (f"{SEASON}-01", (x + 5, f.out, z - 1)),
          "Hinge plate left": (f"{SEASON}-02", (x + 0.5, f.hp2, z + 1.5)),
          "Ring plate": (f"{SEASON}-03", (x + 0.8, f.out + v["ring_t"], z)),
          "Gearbox shim": (f"{SEASON}-05", (gx, f.box, gz - 0.8))}
    folder.mkdir(parents=True, exist_ok=True)
    out = {n: folder / f"{pn}.dxf" for n, (pn, _) in at.items()}
    run([("parameters.change", {"name": "angle", "expression": "0 deg"}),
         *(("file.export_face_dxf", {"body": n, "point": [q * MM for q in p], "path": str(out[n].resolve())})
           for n, (_, p) in at.items())], design)
    return out


def read_dxf(path: Path) -> tuple[list[float], list[tuple[float, float]], int]:
    """A file's hole sizes, the overall width and height, and how many lines and arcs it has. Inches."""
    text = path.read_text(encoding="utf8", errors="replace").splitlines()
    pairs = [(int(a), b.strip()) for a, b in zip(text[::2], text[1::2], strict=False)]
    start = next(k for k, p in enumerate(pairs) if p == (2, "ENTITIES"))
    shapes: list[tuple[str, dict[int, float]]] = []
    for code, value in pairs[start + 1:]:
        if code == 0:
            shapes.append((value, {}))
        elif shapes and code in (10, 20, 11, 21, 40, 50, 51):
            shapes[-1][1][code] = float(value) / (1 if code > 41 else MM)
    holes = sorted(round(2 * d[40], 4) for kind, d in shapes if kind == "CIRCLE")
    ends = [(d[a], d[b]) for kind, d in shapes if kind == "LINE" for a, b in ((10, 20), (11, 21))]
    size = [(round(min(e[k] for e in ends), 4), round(max(e[k] for e in ends), 4)) for k in (0, 1)] if ends else []
    return holes, size, sum(kind in ("LINE", "ARC") for kind, _ in shapes)
