"""The low arm's real drive in SolidCraft, from docs/research/arm_drive_spec.md, made with the building kit (`kit`).
Practice, not a robot to build.

`draw` makes our own plates and tubes from named sizes, `fit` places the bought parts. The arm is drawn level and turned
by the joint "Hinge". Whatever is ours and fixed is in the part "Frame", what swings in "Arm", and "Room" is what is
already there: swerve, rails, bumper, floor, ring.
"""
from __future__ import annotations

import math
from pathlib import Path

from cortex.calc.chains import chain_for
from cortex.concept import kit, pack, side_view
from cortex.concept.kit import ROOM, ChainRun, Kit, both

SEASON = "5712-24-ARM"
ANGLES = {"hold": 11.0, "podium": 38.077, "base": 59.427, "amp": 112.023}
BIG, SMALL, LINKS = 54, 16, 70
CENTRE = chain_for("#25", SMALL, BIG, LINKS).center_in


def pitch_r(teeth: int) -> float:
    return 0.125 / math.sin(math.pi / teeth)


# What the drive takes from the rough robot, under the same names: never typed in here (`side_view.differs` compares).
ROUGH = "low_arm"
SHARED = ("hinge_x", "hinge_z", "shooter_r", "ramp", "held_r", "ring_off", "note_od", "note_thick", "feed_r",
          "small_od", "lip_x", "lip_z", "intake_x", "intake_z", "frame_front", "frame_side", "frame_bottom",
          "rail_short", "module_in", "module_low", "module_top", "bumper", "bumper_bottom", "bumper_height")
# The drive's own sizes. name: (expression, what it is)
DIMS = {
    "arm_length": ("shooter_r + 1.5 in", "hinge to the arm's tip"),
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
    "stop_low": ("ramp", "the arm rests on its lower stops here: the hold angle, the lowest a held ring allows"),
    "stop_high": ("114 deg", "and against its upper stops here"),
    "tube_at": ("6.6 in", "the arm's tube, along the arm"),
    "tube_1": ("3.6 in", "the back frame tubes, ahead of the hinge"),
    "tube_2": ("7.1 in", "the front frame tubes, ahead of the hinge"),
    "rail_bottom": ("frame_bottom", "the frame rails, above the carpet"),
    "rail_in": ("frame_side - 1 in", "robot's middle to a side rail's inner face"),
    "angle": ("0 deg", "the arm now, up from level"),
}
OUT = "(inside + arm_t)"                                 # the arm plate's outer face
HP = f"({OUT} + lane)"                                   # the hinge plate's inner face
HP2 = f"({HP} + hinge_t)"
ARM = [("-1.3 in", "-1.25 in"), ("1.3 in", "-1.25 in"), ("6 in", "-3.7 in"), ("arm_length", "-4.9 in"),
       ("arm_length", "0.3 in"), ("5 in", "1.25 in"), ("-1.3 in", "1.25 in")]
ROOT = [(0.5, -1.25), (1.3, -1.25), (5.6, -3.49), (5.6, 1.2), (5, 1.25), (0.5, 1.25)]   # stays whole in a pocketed arm
HINGE_PLATE = [(-3.0, 1.7), (-2.85, 2.8), (1.2, 3.45), (4.95, 3.45), (4.95, 1.3), (7.55, 0.6), (7.55, -1.35),
               (3.0, -1.35), (2.6, -1.9), (1.4, -1.9), (-0.9, -0.8)]
LOW_AT, HIGH_AT = 2.1, 2.9                               # along the arm, where its edges meet the stops
PIN = 0.1875                                             # a stop's spacer, from its middle
GEARBOX_BOLTS = (45, 90, 225, 315)                       # the tapped holes that no chain runs over
REST = {"angle": "0 deg"}                                # how it is drawn
POSES = {"on the lower stops": {"angle": "stop_low"}, "podium": {"angle": f"{ANGLES['podium']} deg"},
         "amp": {"angle": f"{ANGLES['amp']} deg"}, "on the upper stops": {"angle": "stop_high"}}
MOVES = [("Arm", "Hinge", "stop_low", "stop_high")]      # part, its joint, from, to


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


def idea() -> side_view.Idea:
    """The rough robot, from the game pack that has it."""
    file, = pack.GAMES.glob(f"*/{ROUGH}.yaml")
    return side_view.load(file, file.parent.name)


def rough() -> dict[str, float]:
    """The rough robot's sizes, to 0.001 in and 0.001 deg."""
    found = side_view.sizes(idea())
    return {n: round(v, 3) for n, v in found.items()}


def build(values: dict[str, float] | None = None, sizes: dict[str, float] | None = None) -> Kit:
    """The whole drive: on a design's `values` as they are now, or new on the rough robot's sizes."""
    sizes = values or sizes or rough()
    shared = {n: (f"{sizes[n]} {'deg' if n == 'ramp' else 'in'}", f"from the rough robot, {ROUGH}") for n in SHARED}
    k = Kit({**shared, **DIMS}, values)
    for name in ("Room", "Frame", "Arm"):
        k.add("component.create", name=name, parent="root", activate=False, grounded=name != "Arm")
    hinge, gear = world("0 in", "0 in"), world("chain_centre * cos(drive_angle)", "chain_centre * sin(drive_angle)")
    run = ChainRun(hinge, gear, "chain_centre", "drive_angle", "big_r", "small_r")
    out = (0, 1, 0)

    # --- our parts, the arm drawn level
    for side, _, y in both(("inside", OUT)):
        k.sheet(f"Arm plate {side}", [world(*p) for p in ARM], y)
    for side, _, y in both((HP, HP2)):
        k.sheet(f"Hinge plate {side}", [world(f"{a} in", f"{b} in") for a, b in HINGE_PLATE], y)
    k.disc("Ring plate", hinge, (OUT, f"{OUT} + ring_t"), 2.5)
    (x0, x1), (z0, z1) = ((f"{v} - {r} in", f"{v} + {r} in") for v, r in zip(gear, (1, 1.25), strict=True))
    k.sheet("Gearbox shim", [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], (HP2, f"{HP2} + shim_t"))
    x, z = world("tube_at", "0 in")
    k.tube("Arm tube", 1, [(f"{x} - 1 in", f"{x} + 1 in"), ("-inside", "inside"), (f"{z} - 0.5 in", f"{z} + 0.5 in")])
    frame_tubes = []
    for t, (side, s, y) in ((t, one) for t in ("tube_1", "tube_2") for one in both((HP2, "rail_in"))):
        x, tube, rail = world(t, "0 in")[0], f"Frame tube {t[-1]} {side}", f"Side rail {side}, inner wall"
        frame_tubes.append(tube)
        k.tube(tube, 1, [(f"{x} - 0.5 in", f"{x} + 0.5 in"), y, ("rail_bottom", "rail_bottom + 2 in")])
        k.there(rail, dict((a, c) for a, _, c in both(("rail_in", "rail_in + 0.125 in")))[side])
        k.tube_end("Frame", tube, -s, f"Hinge plate {side}", tube)
        k.tube_end("Frame", tube, s, rail, f"{tube} at the rail")

    # --- the joints
    for side, s in (("left", 1), ("right", -1)):
        k.tube_end("Arm", "Arm tube", s, f"Arm plate {side}", f"arm tube {side}")
        for at in stops():
            k.standoff("Frame", at, (0, -s, 0), f"Hinge plate {side}", "arm_t + lane", f"stop {side}")
    k.dead_axle("Frame", hinge, [(f"Hinge plate {side}", f"Arm plate {side}") for side in ("left", "right")], "hinge")
    k.plate_sprocket("Arm", hinge, out, "Ring plate", "Arm plate left")
    k.planetary("Frame", gear, out, "Hinge plate left", "Gearbox shim", (5, 5), GEARBOX_BOLTS)
    k.shaft_sprocket("Frame", gear, out, "Hinge plate left", "Gearbox shim", "54T sprocket", "gearbox shaft")
    k.tightener("Frame", run, (0, -1, 0), "Hinge plate left", 2.42)
    for part in ("Arm plate", "Hinge plate"):
        k.alike(f"{part} left", f"{part} right")
    # only when it is made with pockets. Whole where the stops push on the arm's edges, and from the hinge to the arm's
    # tube, where it bends hardest (the lead, 2026-12-29)
    root = [world(f"{a} in", f"{b} in") for a, b in ROOT]
    edges = [(world(f"{LOW_AT} in", "-1.67 in"), 0.6), (world(f"{HIGH_AT} in", "1.25 in"), 0.6)]
    k.pocket(["Arm plate left", "Arm plate right"], hinge, [*edges, root])
    k.pocket(["Hinge plate left", "Hinge plate right"], hinge)

    # --- the parts list
    k.own("Arm", "Arm plates", ["Arm plate left", "Arm plate right"], f"{SEASON}-01", "Arm plate, 1/4 in")
    k.own("Frame", "Hinge plates", ["Hinge plate left", "Hinge plate right"], f"{SEASON}-02",
          "Hinge plate, 1/4 in; two holes tapped #10-32")
    k.own("Arm", "Ring plates", ["Ring plate"], f"{SEASON}-03", "Ring under the 54T sprocket, 1/4 in")
    k.own("Arm", "Arm tubes", ["Arm tube"], f"{SEASON}-04", "Arm tube, WCP-0922 cut to length")
    k.own("Frame", "Shims", ["Gearbox shim"], f"{SEASON}-05", "Gearbox shim, 1/16 in")
    k.own("Frame", "Frame tubes", frame_tubes, f"{SEASON}-06", "Frame tube, WCP-0922 cut to length")
    k.chain("Frame", run, "54T sprocket", (BIG, SMALL), LINKS)
    room(k)
    k.hinge("Hinge", "Frame", "Arm", hinge, "angle")
    return k


def room(k: Kit):
    """What the chassis and the concept already put there. For checking only, never in the parts list."""
    made, pad = [], ("bumper_bottom", "bumper_bottom + bumper_height")

    def box(name, x, y, z):
        k.box(name, x, y, z, ROOM)
        made.append(name)

    def across(side: str, a: str, b: str) -> tuple[str, str]:
        return (a, b) if side == "left" else (f"-({b})", f"-({a})")

    for side in ("left", "right"):
        box(f"Back module {side}", ("-frame_front", "-(frame_front - module_in)"),
            across(side, "frame_side - module_in", "rail_in - 0.05 in"), ("module_low", "module_top"))
        rail = f"Side rail {side}"
        box(rail, ("-(frame_front - rail_short / 2)", "frame_front - rail_short / 2"),
            across(side, "rail_in", "frame_side"), ("rail_bottom", "rail_bottom + 2 in"))
        for t in ("tube_1", "tube_2"):
            for up in (0.5, 1.0, 1.5):                   # the wide ones pass head and key, and don't touch
                for y, d in ((("rail_in", "frame_side"), "0.201 in"),
                             (("rail_in + 0.125 in", "frame_side"), "0.49 in")):
                    a, b = across(side, *y)
                    k.add("solid.cylinder", base=[world(t, "0 in")[0], f"({a}) - 0.01 in", f"rail_bottom + {up} in"],
                          axis="Y", height=f"({b}) - ({a}) + 0.02 in", diameter=d, operation="cut", targets=[rail])
        box(f"Side bumper {side}", ("-frame_front", "frame_front"), across(side, "frame_side", "frame_side + bumper"),
            pad)
    box("Raised back rail", ("-frame_front", "-(frame_front - 1 in)"),
        ("-(frame_side - module_in)", "frame_side - module_in"), ("frame_bottom + 2.25 in", "frame_bottom + 4.25 in"))
    box("Back bumper", ("-(frame_front + bumper)", "-frame_front"),
        ("-(frame_side + bumper)", "frame_side + bumper"), pad)
    end = "(hinge_x + (feed_r - 1.4 in) * cos(ramp))"
    top = [("lip_x", "lip_z"), (end, f"lip_z + ({end} - lip_x) * tan(ramp)")]
    k.plate("Floor plate", [*top, *((x, f"{z} - 0.125 in") for x, z in reversed(top))], ("-7 in", "7 in"), ROOM)
    k.rod("Intake roller", ("intake_x", "-7 in", "intake_z"), "Y", "14 in", "small_od", ROOM)
    made += ["Floor plate", "Intake roller"]
    x, z = world("held_r", "ring_off - note_thick / 2")
    k.rod("Ring", (x, "0 in", z), "Z", "note_thick", "note_od", "#d9822b", bore="10 in")
    k.add("component.create", name="Held ring", parent="Arm", activate=False)
    for bodies, part in ((made, "Room"), (["Ring"], "Held ring")):
        k.add("component.move_bodies", bodies=bodies, component=part)
        k.add("component.metadata.set", component=part, bom_type="reference")
    k.add("appearance.assign", bodies=[*made, "Ring"], color=ROOM, opacity=0.25)


def draw(sizes: dict[str, float] | None = None) -> list[tuple[str, dict]]:
    return build(sizes=sizes).todo


def fit(design: Path, out: Path, lib: Path, change: dict[str, str] | None = None) -> Kit:
    return kit.fit(build, design, out, lib, {**(change or {}), **REST})


def still(design: Path, angle: float) -> tuple[list[dict], dict]:
    """Every overlap with the arm at this angle."""
    return kit.still(design, {"angle": f"{angle} deg"})


def swing(design: Path, first: float, last: float, step: float = 1.0) -> list[dict]:
    return kit.swing(design, "Arm", "Hinge", first, last, step)


def lasers(k: Kit, design: Path, folder: Path) -> dict[str, Path]:
    return kit.lasers(k, design, folder, REST)
