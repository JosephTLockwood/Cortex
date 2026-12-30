"""A two-stage elevator with WCP's belt inside its tubes, in SolidCraft, from docs/research/elevator_spec.md.
Practice, not a robot to build.

Written before the building kit (`kit`), so it places its parts itself, at plain numbers: `draw` makes our own tubes and
plates from named dimensions, `fit` places the bought parts and the belt for the dimensions as they are now. After a
change run `fit` again. WCP's blocks are WCP's own STEP files.

x forward, y left, z up, inches; x = 0 is the middle of the uprights. "Frame" stands still, "Stage" slides on it by
`stage_up` and "Carriage" on the stage by `carriage_up`. The belt decides which moves first, so both may be anywhere.
"""
from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from cortex.concept import kit as joints
from cortex.concept import stock as kit
from cortex.concept.kit import Kit, Part
from cortex.concept.sc_design import MM, inches, run

SEASON = "5712-25-ELV"
PLATE, TUBE, BELT, PRINT, ROOM = "#3f7fbf", "#9aa0a6", "#2f3437", "#d98a2b", "#6b7280"

# WCP's blocks, measured on their STEP files: from a tube's end, unless it says otherwise
PULLEY_UP, PULLEY_IN = 0.551, 0.184                      # WCP-2113's pulley: past the end, and off the tube's middle
HOOK = 1.301                                             # WCP-2169: from the pulley to the shoulder that catches
SMOOTH_R = 0.366                                         # its pulley and WCP-1472
BACK_R, ROOT_R = 0.793, 0.643                            # the belt's back and its tooth tips on a 24T pulley
BELT_T, BELT_W = 0.147, 0.709                            # WCP-0598's drawing
MID_R = SMOOTH_R + BELT_T / 2                            # the belt's middle on a smooth pulley
LANE = PULLEY_IN + MID_R                                 # the belt's middle in the gap, from the tube's middle

DIMS = {
    "side": ("5.5 in", "robot's middle to the middle of a carriage upright"),
    "pitch": ("1.25 in", "from one tube to the next: WCP's bearings leave 1/4 in between 1 in tubes"),
    "top": ("41.5 in", "the top brace's upper face, elevator down"),
    "foot": ("2.35 in", "a fixed upright's lower end"),
    "carriage_len": ("9 in", "a carriage upright"),
    "stage_rest": ("4.85 in", "the stage's lowest face, down: just clear of the return pulleys"),
    "drive_z": ("2.75 in", "the drive shafts: the middle of the base tubes"),
    "half": ("1 in", "robot's middle to a drive shaft: half of two 40T gears' centres"),
    "return_z": ("4.25 in", "the return pulleys' shafts"),
    "plate_t": ("0.25 in", "gear plates"),
    "brace_t": ("0.25 in", "top brace"),
    "post": ("1.101 in", "a stop on the carriage: a 1 in spacer and a button head"),
    "rail_in": ("12 in", "robot's middle to a side rail's inner face"),
    "stage_y": ("side + pitch", "to a stage upright"),
    "fixed_y": ("side + 2 * pitch", "to a fixed upright"),
    "return_y": (f"stage_y - {LANE + MID_R:.4f} in", "to a return pulley's shaft"),
    "fixed_end": ("top - brace_t - 2.5 in", "a fixed upright's upper end, under WCP-2113 and WCP-2072"),
    "stage_foot": ("stage_rest + 3.5 in", "a stage upright's lower end, on a bar, WCP-2072 and WCP-2113"),
    "stage_end": ("top - 2.5 in", "a stage upright's upper end, under WCP-2113 and a bar"),
    "low_end": ("stage_rest + 1 in + post + 1 in", "a carriage upright's lower end, on WCP-1810 and its posts"),
    "high_end": ("low_end + carriage_len", "and its upper end"),
    "stage_most": (f"fixed_end - stage_foot + {2 * PULLEY_UP - 2 * HOOK:.4f} in", "the stage's travel, to the hooks"),
    "carriage_most": ("top - 1 in - post - 1 in - high_end", "the carriage's travel on the stage, to the top bar"),
    "stage_up": ("0 in", "the stage now"),
    "carriage_up": ("0 in", "the carriage now, up from its lowest place on the stage"),
}
TEN = "0.201 in"
SLIDE = 0.25                                             # the upper clamp's way up and down from where it is drawn
CLAMP_IN = 1.05                                          # a clamp's outer end, from the carriage upright's end
CLAMP_SCREWS, CLAMP_OFF = (1.55, 2.4), -0.22             # along the clamp, and off the tube's middle
CLAMP_JOIN = (1.15, 1.95)                                # where its halves are screwed together, at x +-JOIN_X
JOIN_X, CLAMP_X, CLAMP_Y, CLAMP_H = 0.62, 0.92, 0.42, 2.6
# WCP-2113's plug has tapped holes every 1/4 in from 0.25 to 1.0, WCP-1810's to 0.75. A button head is 0.36 in wide, so
# neighbours can't both have one.
PLUG4, PLUG3 = (0.25, 1.0), (0.25, 0.75)
GEARBOX = [(sy * math.sqrt(0.5), sz * math.sqrt(0.5)) for sy in (1, -1) for sz in (1, -1)]
PLATE_BOLTS = [("side - 1.2 in", -0.5), ("side - 1.2 in", 0.5), ("return_y + 0.4 in", -0.5)]   # y, off drive_z
REST_BOLTS = (0.05, 0.85)                                # from the stage upright's middle, outward
BLOCK_X = (-0.5, 0.0, 0.5)                               # screws through WCP-2072 into WCP-2113


# ------------------------------------------------------------------------------------------------- the belt's path
@dataclass(frozen=True)
class Turn:
    """A pulley on the path, seen along x: y to the right, z up. `way` is +1 for a turn to the left."""
    y: float
    z: float
    r: float
    way: int


def path(start: tuple[float, float], turns: list[Turn], end: tuple[float, float], step: float = 10) -> list[tuple]:
    """Points (y, z, heading) along a belt's middle, from point to point round the pulleys."""
    stops = [Turn(*start, 0, 1), *turns, Turn(*end, 0, 1)]
    way = []
    for a, b in zip(stops, stops[1:], strict=False):
        d, off = math.dist((a.y, a.z), (b.y, b.z)), b.way * b.r - a.way * a.r
        way.append(math.atan2(b.z - a.z, b.y - a.y) - math.asin(off / d))
    out = [(*start, way[0])]
    for t, a, b in zip(turns, way, way[1:], strict=False):
        by = (t.way * (b - a)) % (2 * math.pi)
        if by > 2 * math.pi - 1e-6:
            by = 0
        n = max(1, math.ceil(math.degrees(by) / step))
        r = t.r / math.cos(by / n / 2)                   # so the flats, not the corners, touch the pulley
        for k in range(n + 1):
            h = a + t.way * by * k / n
            out.append((t.y + t.way * r * math.sin(h), t.z - t.way * r * math.cos(h), h))
    return [*out, (*end, way[-1])]


def long(points: list[tuple]) -> float:
    return sum(math.dist(a[:2], b[:2]) for a, b in zip(points, points[1:], strict=False))


def side_of(points: list[tuple], off: float) -> list[tuple[float, float]]:
    """The path moved `off` to its left."""
    return [(y - off * math.sin(h), z + off * math.cos(h)) for y, z, h in points]


def band(points: list[tuple]) -> list[tuple[float, float]]:
    return side_of(points, BELT_T / 2) + side_of(points, -BELT_T / 2)[::-1]


def frame_path(v: dict[str, float]) -> list[tuple]:
    """The left belt from the carriage's side down to the drive pulley, and up inside the fixed upright."""
    lane2, lane1 = v["stage_y"] - LANE, v["fixed_y"] - LANE
    y, over = v["fixed_y"] - PULLEY_IN, v["fixed_end"] + PULLEY_UP
    return path((lane2, v["return_z"] + 0.02),
                [Turn(v["return_y"], v["return_z"], MID_R, -1), Turn(v["half"], v["drive_z"], BACK_R - BELT_T / 2, 1),
                 Turn(y, v["foot"] - PULLEY_UP, MID_R, 1), Turn(y, over, MID_R, 1)], (lane1, over - 0.02))


def stage_path(v: dict[str, float]) -> list[tuple]:
    """In from the gap under the stage's lower pulley, up inside its tube, and out over the upper one."""
    y, low, high = v["stage_y"], v["stage_foot"] - PULLEY_UP, v["stage_end"] + PULLEY_UP
    return path((y + LANE, low + 0.02), [Turn(y + PULLEY_IN, low, MID_R, -1), Turn(y - PULLEY_IN, high, MID_R, 1)],
                (y - LANE, high - 0.02))


BEND = 0.4                                               # the belt's middle where it bends into the carriage
LANE_IN = 1.25 - LANE                                    # the lane, from the carriage upright's middle


def clamp_path() -> list[tuple]:
    """From the gap into the carriage's tube: (off the tube's middle, along the clamp)."""
    a = math.radians(45)
    straight = (LANE_IN - 2 * BEND * (1 - math.cos(a))) / math.sin(a)
    down = 2 * BEND * math.sin(a) + straight * math.cos(a)
    return path((LANE_IN, 0), [Turn(LANE_IN - BEND, 0.001, BEND, 1), Turn(BEND, down, BEND, -1)],
                (0, CLAMP_H - 0.4), 15)


def clamp_halves() -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    """Outlines (off the tube's middle, along the clamp) of the half the belt bends round, and the one with teeth."""
    p = clamp_path()
    face, back = side_of(p, BELT_T / 2), side_of(p, -BELT_T / 2)
    inner = [(-CLAMP_Y, 0), *face, (0.09, CLAMP_H - 0.4), (0.09, CLAMP_H - 0.35), (CLAMP_Y, CLAMP_H - 0.35),
             (CLAMP_Y, CLAMP_H), (-CLAMP_Y, CLAMP_H)]
    first = next(k for k, q in enumerate(back) if q[0] < CLAMP_Y)
    (a, b), (c, e) = back[first - 1], back[first]
    outer = [(CLAMP_Y, b + (e - b) * (a - CLAMP_Y) / (a - c)), *back[first:], (CLAMP_Y, CLAMP_H - 0.4)]
    return inner, outer


def belt_lengths(v: dict[str, float]) -> dict[str, float]:
    """One side's belt, every piece, elevator where it is now."""
    s, c = v["stage_up"], v["carriage_up"]
    return {"frame": long(frame_path(v)), "stage": long(stage_path(v)), "clamps": 2 * long(clamp_path()),
            "fixed gap": v["fixed_end"] - v["stage_foot"] + 2 * PULLEY_UP - s,
            "stage gap": v["stage_end"] + PULLEY_UP - (v["high_end"] - CLAMP_IN - SLIDE) - c,
            "return": v["low_end"] + CLAMP_IN - v["return_z"] + s + c}


# --------------------------------------------------------------------------------------------- our own parts
def ends(s: int, a: str, b: str) -> tuple[str, str]:
    """Two ends across the robot, on the left (s = 1) or mirrored on the right."""
    return (a, b) if s > 0 else (f"-({b})", f"-({a})")


def pipe(d: Kit, name: str, along: int, box: list[tuple[str, str]], wall: str):
    """A rectangular tube along axis `along`."""
    d.box(name, *box, TUBE)
    lo = [f"({a}) - 0.01 in" if k == along else f"({a}) + {wall}" for k, (a, _) in enumerate(box)]
    size = [f"({b}) - ({a}) {'+ 0.02 in' if k == along else f'- 2 * {wall}'}" for k, (a, b) in enumerate(box)]
    d.add("solid.box", corner=lo, length=size[0], width=size[1], height=size[2], operation="cut", targets=[name])


def cut(d: Kit, name: str, box: list[tuple[str, str]]):
    d.add("solid.box", corner=[a for a, _ in box], operation="cut", targets=[name],
          **{k: f"({b}) - ({a})" for k, (a, b) in zip(("length", "width", "height"), box, strict=True)})


def slab(d: Kit, name: str, outline: list[tuple[str, str]], x: tuple[str, str], color: str, flat: bool = False):
    """A plate drawn from the front as (y, z) corners, between two x; or `flat`, from above as (x, y), between two z."""
    plane = "XY" if flat else {"origin": [0, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}
    d.add("sketch.create", plane=plane, name=f"{name} outline", offset=f"(({x[0]}) + ({x[1]})) / 2")
    d.add("sketch.line", points=[list(p) for p in outline], closed=True)
    d.add("sketch.finish")
    d.add("solid.extrude", distance=f"({x[1]}) - ({x[0]})", direction="symmetric", operation="new", body_name=name,
          name=name)
    d.add("appearance.assign", bodies=[name], color=color)


def draw() -> list[tuple[str, dict]]:
    d = Kit()
    for name, (value, text) in DIMS.items():
        d.parameter(name, value, text)
    for name in ("Room", "Frame", "Stage", "Carriage"):
        d.add("component.create", name=name, parent="root", activate=False, grounded=name in ("Room", "Frame"))
    one, thin, thick = ("-1 in", "1 in"), "0.0625 in", "0.125 in"
    names = defaultdict(list)

    def made(part: str, side: str) -> str:
        names[part].append(f"{part} {side}")
        return names[part][-1]

    for s, side in ((1, "left"), (-1, "right")):
        # --- the uprights
        for part, y, lo, hi, holes in (("Fixed upright", "fixed_y", "foot", "fixed_end", PLUG4),
                                       ("Stage upright", "stage_y", "stage_foot", "stage_end", PLUG4),
                                       ("Carriage upright", "side", "low_end", "high_end", PLUG3)):
            body = made(part, side)
            pipe(d, body, 2, [one, ends(s, f"{y} - 0.5 in", f"{y} + 0.5 in"), (lo, hi)], thin)
            for h in holes:
                for z in (f"{lo} + {h} in", f"{hi} - {h} in"):
                    cross(d, body, "X", ["-1.1 in", f"{s} * {y}", z], "2.2 in")
        body = f"Carriage upright {side}"                # the belt comes in at both ends, on the outside
        wall = ends(s, "side + 0.4 in", "side + 0.51 in")
        cut(d, body, [("-0.41 in", "0.41 in"), wall, ("low_end - 0.01 in", "low_end + 2 in")])
        cut(d, body, [("-0.41 in", "0.41 in"), wall, (f"high_end - {2 + 2 * SLIDE} in", "high_end + 0.01 in")])
        for a in CLAMP_SCREWS:
            y = f"{s} * (side + {CLAMP_OFF} in)"
            cross(d, body, "X", ["-1.1 in", y, f"low_end + {CLAMP_IN + a} in"], "2.2 in")
            slot(d, body, y, f"high_end - {CLAMP_IN + SLIDE + a} in", ("-1.1 in", "1.1 in"))
        # --- the belt clamps
        for up in (False, True):
            clamp(d, made("Clamp back", f"{'upper' if up else 'lower'} {side}"),
                  made("Clamp jaw", f"{'upper' if up else 'lower'} {side}"), s, up)
        # --- where the stage lands
        for e, end in ((1, "front"), (-1, "back")):
            body = made("Rest", f"{end} {side}")
            x = ends(e, "0.5 in", "1.95 in")
            d.box(body, x, ends(s, "stage_y - 0.3 in", "stage_y + 0.4 in"), ("drive_z + 1 in", "stage_rest"), PRINT)
            d.add("solid.box", corner=[ends(e, "1 in", "1.95 in")[0], ends(s, "stage_y", "stage_y + 1.2 in")[0],
                                       "drive_z + 1 in"], length="0.95 in", width="1.2 in", height="0.25 in",
                  operation="join", targets=[body])
            for b in REST_BOLTS:
                at = [f"{e * 1.5} in", f"{s} * (stage_y + {b} in)"]
                cross(d, body, "Z", [*at, "drive_z + 0.9 in"], "2 in")
                cross(d, body, "Z", [*at, "drive_z + 1.25 in"], "3 in", "0.45 in")

    # --- the bars across the stage: the return belt goes through slots in the lower one
    wide = ("-(stage_y + 0.5 in)", "stage_y + 0.5 in")
    for body, z in (("Stage foot bar", ("stage_rest", "stage_rest + 1 in")), ("Stage top bar", ("top - 1 in", "top"))):
        pipe(d, body, 1, [one, wide, z], thick)
        inside = body == "Stage foot bar"                # the screws' heads sit on the wall next to the block
        for s in (1, -1):
            for x in BLOCK_X:
                at = [f"{x} in", f"{s} * stage_y"]
                cross(d, body, "Z", [*at, f"{z[0]} - 0.1 in"], "1.2 in")
                far = f"{z[0]} - 0.1 in" if inside else f"{z[1]} - 0.15 in"
                cross(d, body, "Z", [*at, far], "0.25 in", "0.45 in")
            if inside:
                y = ends(s, f"stage_y - {LANE + 0.14:.4f} in", f"stage_y - {LANE - 0.115:.4f} in")
                cut(d, body, [("-0.42 in", "0.42 in"), y, ("stage_rest - 0.1 in", "stage_rest + 1.1 in")])

    # --- the base tubes, the gear plates and the top brace
    for e, end in ((1, "front"), (-1, "back")):
        body = made("Base tube", end)
        x = ends(e, "1 in", "2 in")
        pipe(d, body, 1, [x, ("-rail_in", "rail_in"), ("drive_z - 1 in", "drive_z + 1 in")], thick)
        near = x[0] if e > 0 else x[1]
        for s in (1, -1):
            for h in PLUG4:
                cross(d, body, "X", [f"{x[0]} - 0.1 in", f"{s} * fixed_y", f"foot + {h} in"], "1.2 in")
            d.add("solid.cylinder", axis="X", height="0.4 in", diameter="0.5 in", operation="cut", targets=[body],
                  base=[f"{near} - {'0.1' if e > 0 else '0.3'} in", f"{s} * (fixed_y - {PULLEY_IN} in)",
                        f"foot - {PULLEY_UP} in"])       # room for the pulley screw's head or nut
            cross(d, body, "X", [f"{x[0]} - 0.1 in", f"{s} * half", "drive_z"], "1.2 in", "0.875 in")
            for y, z in PLATE_BOLTS:
                cross(d, body, "X", [f"{x[0]} - 0.1 in", f"{s} * ({y})", f"drive_z + {z} in"], "1.2 in")
            for b in REST_BOLTS:
                cross(d, body, "Z", [f"{e * 1.5} in", f"{s} * (stage_y + {b} in)", "drive_z - 1.1 in"], "2.2 in")
            for z in (-0.5, 0.5):
                cross(d, body, "X", [f"{x[0]} - 0.1 in", f"{s} * (rail_in - 0.5 in)", f"drive_z + {z} in"], "1.2 in")
        for y, z in GEARBOX:
            cross(d, body, "X", [f"{x[0]} - 0.1 in", f"half + {y:.5f} in", f"drive_z + {z:.5f} in"], "1.2 in")
        plate = made("Gear plate", end)
        px = ends(e, "2 in", "2 in + plate_t")
        half = [("return_y + 0.76 in", "drive_z - 0.9 in"), ("return_y + 0.76 in", "return_z"),
                ("return_y + 0.4 in", "return_z + 0.7 in"), ("return_y - 0.5 in", "return_z + 0.7 in"),
                ("return_y - 1.7 in", "drive_z + 1.1 in")]
        slab(d, plate, half + [(f"-({y})", z) for y, z in half[::-1]], px, PLATE)
        over = f"{px[0]} - 0.1 in"
        for s in (1, -1):
            for y, z in (("half", "drive_z"), ("return_y", "return_z")):
                cross(d, plate, "X", [over, f"{s} * {y}", z], "plate_t + 0.2 in", "1.125 in")
            for y, z in PLATE_BOLTS:
                cross(d, plate, "X", [over, f"{s} * ({y})", f"drive_z + {z} in"], "plate_t + 0.2 in")
        for y, z in GEARBOX:
            cross(d, plate, "X", [over, f"half + {y:.5f} in", f"drive_z + {z:.5f} in"], "plate_t + 0.2 in")
        body = made("Carriage plate", end)
        y, z = "(side + 0.5 in)", ("low_end + 0.05 in", "high_end - 0.05 in")
        px = ends(e, "1 in", "1.25 in")
        slab(d, body, [(f"-{y}", z[0]), (y, z[0]), (y, z[1]), (f"-{y}", z[1])], px, PLATE)
        cut(d, body, [(f"{px[0]} - 0.1 in", f"{px[1]} + 0.1 in"), ("-(side - 0.8 in)", "side - 0.8 in"),
                      ("low_end + 1.3 in", "high_end - 1.3 in")])
        for s in (1, -1):
            for h in PLUG3:
                for at in (f"low_end + {h} in", f"high_end - {h} in"):
                    cross(d, body, "X", [f"{px[0]} - 0.1 in", f"{s} * side", at], "0.45 in")
            for a in CLAMP_SCREWS:
                y = f"{s} * (side + {CLAMP_OFF} in)"
                cross(d, body, "X", [f"{px[0]} - 0.1 in", y, f"low_end + {CLAMP_IN + a} in"], "0.45 in")
                slot(d, body, y, f"high_end - {CLAMP_IN + SLIDE + a} in", (f"{px[0]} - 0.1 in", f"{px[1]} + 0.1 in"))
    shim = ("2 in + plate_t", "2 in + plate_t + 0.0625 in")
    d.box("Gearbox shim", shim, ("half - 1.25 in", "half + 1.25 in"), ("drive_z - 1 in", "drive_z + 1 in"), PLATE)
    cross(d, "Gearbox shim", "X", [f"{shim[0]} - 0.1 in", "half", "drive_z"], "0.3 in", "1.3 in")
    for y, z in GEARBOX:
        cross(d, "Gearbox shim", "X", [f"{shim[0]} - 0.1 in", f"half + {y:.5f} in", f"drive_z + {z:.5f} in"], "0.3 in")
    i, o = "fixed_y - 0.5 in", "fixed_y + 0.5 in"
    slab(d, "Top brace", [("-3.25 in", f"-({o})"), ("1 in", f"-({o})"), ("1 in", f"-({i})"), ("-2 in", f"-({i})"),
                          ("-2 in", i), ("1 in", i), ("1 in", o), ("-3.25 in", o)],
         ("top - brace_t", "top"), PLATE, True)
    for s in (1, -1):
        for x in BLOCK_X:
            cross(d, "Top brace", "Z", [f"{x} in", f"{s} * fixed_y", "top - brace_t - 0.1 in"], "brace_t + 0.2 in")

    six = "6061-T6"
    for k, (parent, part, bodies, text, material) in enumerate((
            ("Frame", "Fixed uprights", names["Fixed upright"], "Fixed upright, WCP-0921 cut to length", six),
            ("Stage", "Stage uprights", names["Stage upright"], "Stage upright, WCP-0921 cut to length", six),
            ("Carriage", "Carriage uprights", names["Carriage upright"], "Carriage upright, WCP-0921, slotted", six),
            ("Frame", "Base tubes", names["Base tube"], "Base tube, WCP-0922 cut to length", six),
            ("Stage", "Stage foot bars", ["Stage foot bar"], "Stage foot bar, WCP-0922, slotted for the belt", six),
            ("Stage", "Stage top bars", ["Stage top bar"], "Stage top bar, WCP-0922 cut to length", six),
            ("Frame", "Gear plates", names["Gear plate"], "Gear plate, 1/4 in", six),
            ("Frame", "Shims", ["Gearbox shim"], "Gearbox shim, 1/16 in", six),
            ("Carriage", "Carriage plates", names["Carriage plate"], "Carriage plate, 1/4 in", six),
            ("Frame", "Top braces", ["Top brace"], "Top brace, 1/4 in", six),
            ("Carriage", "Clamp backs", names["Clamp back"], "Belt clamp, half the belt bends round", "nylon, printed"),
            ("Carriage", "Clamp jaws", names["Clamp jaw"], "Belt clamp, half with the teeth", "nylon, printed"),
            ("Frame", "Rests", names["Rest"], "Rest under the stage", "printed")), 1):
        d.own(parent, part, bodies, f"{SEASON}-{k:02d}", text, material)

    # --- the chassis, for checking only
    rails = []
    for s, side in ((1, "left"), (-1, "right")):
        body = f"Side rail {side}"
        rails.append(body)
        d.box(body, ("-8.75 in", "8.75 in"), ends(s, "rail_in", "rail_in + 1 in"), ("1.75 in", "3.75 in"), ROOM)
        for x in (1.5, -1.5):
            for z in (-0.5, 0.5):
                at = [f"{x} in", ends(s, "rail_in", "rail_in + 1 in")[0], f"drive_z + {z} in"]
                cross(d, body, "Y", at, "1 in")
                deep = ends(s, "rail_in + 0.125 in", "rail_in + 1.1 in")[0]
                cross(d, body, "Y", [at[0], deep, at[2]], "0.975 in", "0.5 in")      # for the head and the key
    d.box("Floor", ("-13 in", "13 in"), ("-13 in", "13 in"), ("-0.1 in", "0 in"), ROOM)
    rails.append("Floor")
    d.add("component.move_bodies", bodies=rails, component="Room")
    d.add("component.metadata.set", component="Room", bom_type="reference")
    d.add("appearance.assign", bodies=rails, color=ROOM, opacity=0.25)
    d.slide_up("Stage lift", "Frame:1", "Stage:1", [0, 0, 0], "stage_up", "stage_most")
    d.slide_up("Carriage lift", "Stage:1", "Carriage:1", [0, 0, 0], "carriage_up", "carriage_most")
    return d.todo


def cross(d: Kit, body: str, axis: str, at: list[str], through: str, dia: str = "0.201 in"):
    """A hole across a tube, both walls."""
    d.add("solid.cylinder", base=at, axis=axis, height=through, diameter=dia, operation="cut", targets=[body])


def slot(d: Kit, body: str, y: str, z: str, x: tuple[str, str]):
    """An upright slot for a #10 screw, SLIDE each way from z."""
    for k in (-1, 1):
        cross(d, body, "X", [x[0], y, f"{z} + {k * SLIDE} in"], f"({x[1]}) - ({x[0]})")
    cut(d, body, [x, (f"{y} - {TEN} / 2", f"{y} + {TEN} / 2"), (f"{z} - {SLIDE} in", f"{z} + {SLIDE} in")])


def clamp(d: Kit, back: str, jaw: str, s: int, up: bool):
    """A clamp in the end of a carriage upright; the upper one is the lower one the other way up."""
    end, way = (f"high_end - {CLAMP_IN + SLIDE} in", -1) if up else (f"low_end + {CLAMP_IN} in", 1)

    def at(q: tuple[float, float]) -> tuple[str, str]:
        return f"{s} * (side + {q[0]:.5f} in)", f"{end} + {way * q[1]:.5f} in"

    for body, outline in zip((back, jaw), clamp_halves(), strict=True):
        slab(d, body, [at(q) for q in outline], (f"{-CLAMP_X} in", f"{CLAMP_X} in"), PRINT)
    for x in (-1, 1):                                    # the nose goes through the tube's slot, 0.8 in wide
        y = ends(s, f"side + {CLAMP_Y} in", "side + 0.6 in")
        z = sorted((0, way))
        box = [ends(x, "0.4 in", "1 in"), y, tuple(f"{end} + {q} in" for q in z)]
        cut(d, back, box)
    for body in (back, jaw):
        for x in (-JOIN_X, JOIN_X):
            for a in CLAMP_JOIN:
                y, z = at((-0.5, a))
                y = y if s > 0 else f"{y} - 1 in"
                cross(d, body, "Y", [f"{x} in", y, z], "1 in", TEN if body == back else "0.159 in")
                if body == back:                         # sunk, so the head is inside the tube
                    y = ends(s, "side - 0.5 in", "side - 0.3 in")[0]
                    cross(d, body, "Y", [f"{x} in", y, z], "0.2 in", "0.39 in")
    for x in (-1, 1):
        for a in CLAMP_SCREWS:
            y, z = at((CLAMP_OFF, a))
            cross(d, back, "X", [ends(x, "0.4 in", "1 in")[0], y, z], "0.6 in", "0.159 in")


# ------------------------------------------------------------------------------------------ the parts we buy
STEPS = Path(".cache/elevator_parts")
# number: file, which of its solids (None: all), what it is. WCP-2113's needles are left out; its screw is ours to pick.
BLOCKS = {
    "WCP-2113": ("WCP-2113/WCP-2113/WCP-2113 - Smooth Pulley.STEP", (0, 1, 2, 3, 46), "Belt in tube block"),
    "WCP-2072 long": ("WCP-2072/WCP-2072/WCP-2072 - Long Spacers.STEP", None, "Corner bearing block"),
    "WCP-2072 short": ("WCP-2072/WCP-2072/WCP-2072 - Short Spacers.STEP", None, "Corner bearing block"),
    "WCP-1810 short": ("WCP-1810/WCP-1810/WCP-1810 - Short Spacers.STEP", None, "Corner bearing block with plug"),
    "WCP-1810 drilled": ("WCP-1810/WCP-1810/WCP-1810 - Short Spacers.STEP", None,
                         "Corner bearing block with plug, middle hole drilled through for the belt tightener"),
    "WCP-2169": ("WCP-2169.STEP", None, "Hard stop, half of a 2-pack"),
}
COLORS = {"belt idler": "#c3cad3", "24T pulley": "#26282b", "40T gear": "#8d9299", "#10-32 thin nut": "#3f6fb5"}
PULLEY_W, GEAR_W, IDLER_W = 1.1875, 0.498, 0.875         # measured on their STEP files; the pulley with two slices
OUTSIDE = 0.125                                          # spacer between the bearing's flange and the gear


def family(name: str) -> tuple[list, dict[str, float]]:
    cyl, hexa = kit.cyl, kit.hexagon
    if name == "belt idler":                             # its middle is z = 0
        w = IDLER_W
        return [cyl(2 * SMOOTH_R, w, -w / 2, "new"), cyl(1.062, 0.06, -w / 2, "join"),
                cyl(1.062, 0.06, w / 2 - 0.06, "join"), *hexa(0.502, w, -w / 2, "cut", "Bore")], {"WCP-1472": 0}
    if name == "24T pulley":                             # as wide as its teeth are deep: the belt fills the grooves
        w = PULLEY_W
        return [cyl(2 * ROOT_R, w, -w / 2, "new"), cyl(1.625, 0.09, -w / 2, "join"),
                cyl(1.625, 0.09, w / 2 - 0.09, "join"),
                *hexa(0.502, w, -w / 2, "cut", "Bore")], {"WCP-1444 + 2 x WCP-1445": 0}
    if name == "40T gear":                               # a plain disc of its pitch size
        return [cyl(1.998, 0.375, 0.0615, "new"), cyl(0.75, GEAR_W, 0, "join"),
                *hexa(0.502, GEAR_W, 0, "cut", "Bore")], {"WCP-0711": 0}
    if name == "#10-32 thin nut":
        return [*hexa(0.375, 0.1875, 0, "new", "Hex"), cyl(0.196, 0.1875, 0, "cut")], {"WCP-0326": 0}
    return joints.family(name)


def block_file(lib: Path, number: str) -> Path:
    f = lib / f"{number.replace(' ', '_')}.sc"
    if not f.exists():
        lib.mkdir(parents=True, exist_ok=True)
        name, which, text = BLOCKS[number]
        put = {"path": str((STEPS / name).resolve()), "flatten": True, "link": False}
        todo = [("file.insert_step", {**put, "body_index": k}) for k in which] if which else [("file.insert_step", put)]
        if "drilled" in number:                          # SolidCraft 0.69.1 puts more behind the part number
            body, = (b["name"] for b in run([*todo, ("inspect.measure", {})])[-1]["bodies"]
                     if b["name"].startswith("WCP-1810-001 "))
            todo += [("component.activate", {"component": Path(name).stem}),
                     ("solid.cylinder", {"base": kit.i(0, -1.6, 0), "axis": "Y", "height": "2.2 in", "operation": "cut",
                                         "diameter": TEN, "targets": [body]}),
                     ("component.activate", {"component": "root"})]
        meta = {"part_number": number.split()[0], "description": text}
        run([*todo, ("document.metadata.set", {"values": meta})], None, f)
    return f


@dataclass(frozen=True)
class Block:
    """One of WCP's blocks: where its own zero goes, which way its tube's end points, and which way its bearings or
    pulley face."""
    group: str
    row: str
    at: tuple[float, float, float]
    end: tuple[int, int, int]
    face: tuple[int, int, int]
    where: str
    family: str = "WCP block"
    length: None = None

    def matrix(self) -> list:
        y, z = self.end, self.face
        x = (y[1] * z[2] - y[2] * z[1], y[2] * z[0] - y[0] * z[2], y[0] * z[1] - y[1] * z[0])
        return [v for k in range(3) for v in (x[k], y[k], z[k], f"{self.at[k]:.6f} in")]


class Fitting:
    """The bought parts for these dimensions. Every screw says what it goes through, so its length can be checked."""

    def __init__(self, v: dict[str, float]):
        self.v, self.parts, self.problems, self.notes = v, [], [], []
        self.screws: list[Part] = []
        for s in (1, -1):
            self._towers(s)
            self._carriage(s)
        self._base()
        self._drive()

    def put(self, group: str, family: str, row: str, at: tuple, way: tuple, where: str, **more) -> Part:
        self.parts.append(Part(group, family, row, tuple(at), way, where, **more))
        return self.parts[-1]

    def tapped(self, group: str, at: tuple, way: tuple, grip: float, deep: tuple[float, float], where: str):
        """A button head at `at`, pointing out along `way`, through `grip` and into a thread `deep` from and to."""
        length = joints.longest(grip + deep[1], grip + deep[0])
        if length is None:
            self.problems.append(f"{where}: no stock screw between {grip + deep[0]:.3f} and {grip + deep[1]:.3f} in")
            return
        self.screws.append(self.put(group, "#10-32 button screw", kit.SCREWS[length], at, way, where))

    def through(self, group: str, at: tuple, way: tuple, grip: float, where: str, nut=("#10-32 Nylock", kit.NUT)):
        length = kit.through_bolt(grip)
        self.screws.append(self.put(group, "#10-32 button screw", kit.SCREWS[length], at, way, where))
        far = tuple(a - grip * w for a, w in zip(at, way, strict=True))
        self.put(group, *nut, far, tuple(-w for w in way), where)

    def block(self, group: str, number: str, at: tuple, up: int, face: int, where: str):
        self.parts.append(Block(group, number, tuple(at), (0, 0, up), (0, face, 0), where))

    def pulley_block(self, group: str, s: int, y: float, end: float, up: int, face: int, stops: bool, where: str):
        """WCP-2113 in the end of a tube, held by the four screws in its plug, with or without WCP-2169 under them."""
        self.block(group, "WCP-2113", (0, s * y, end + up * 0.75), up, s * face, where)
        out = 1.25 if stops else 1.0
        for x in (1, -1):
            if stops:
                self.block(group, "WCP-2169", (x * 1.125, s * y, end - up * 0.5), up, s * face, where)
            for h in PLUG4 if where != "fixed upright, foot" else ():
                self.tapped(group, (x * out, s * y, end - up * h), (x, 0, 0), out - 0.9375, (0.25, 0.32),
                            f"{where}, plug")
        z, py = end + up * PULLEY_UP, s * (y + face * PULLEY_IN)
        length = 2.75 if stops else 2.25
        self.screws.append(self.put(group, "#10-32 button screw", kit.SCREWS[length], (out, py, z), (1, 0, 0),
                                    f"{where}, pulley"))
        self.put(group, "#10-32 thin nut", "WCP-0326", (-out, py, z), (-1, 0, 0), f"{where}, pulley")

    def _towers(self, s: int):
        v = self.v
        y, end = v["fixed_y"], v["fixed_end"]
        self.pulley_block("Frame", s, y, v["foot"], -1, -1, False, "fixed upright, foot")
        self.pulley_block("Frame", s, y, end, 1, -1, True, "fixed upright, top")
        self.block("Frame", "WCP-2072 short", (0, s * y, end + 2), 1, -s, "fixed upright, top")
        for x in BLOCK_X:
            self.tapped("Frame", (x, s * y, v["top"]), (0, 0, 1), v["brace_t"] + 1, (0.2, 0.26), "top brace")
        y, foot, end = v["stage_y"], v["stage_foot"], v["stage_end"]
        self.pulley_block("Stage", s, y, foot, -1, 1, True, "stage upright, foot")
        self.block("Stage", "WCP-2072 long", (0, s * y, foot - 2), -1, s, "stage upright, foot")
        self.pulley_block("Stage", s, y, end, 1, -1, False, "stage upright, top")
        for x in BLOCK_X:
            self.tapped("Stage", (x, s * y, v["stage_rest"] + 0.875), (0, 0, -1), 1.125, (0.2, 0.26), "stage foot bar")
            self.tapped("Stage", (x, s * y, end + 1.625), (0, 0, 1), 0.125, (0.2, 0.26), "stage top bar")

    def _carriage(self, s: int):
        v, y = self.v, self.v["side"]
        for up, end in ((-1, v["low_end"]), (1, v["high_end"])):
            where = f"carriage, {'top' if up > 0 else 'bottom'}"
            number = f"WCP-1810 {'drilled' if up > 0 else 'short'}"
            self.block("Carriage", number, (0, s * y, end + up * 0.5), up, s, where)
            for x in (1, -1):
                for h in PLUG3:
                    self.tapped("Carriage", (x * 1.25, s * y, end - up * h), (x, 0, 0), 0.3125, (0.25, 0.32), where)
                self.put("Carriage", "#10 spacer", kit.SPACERS[1.0], (x * 0.5, s * y, end + up), (0, 0, up),
                         f"{where}, stop")
                self.tapped("Carriage", (x * 0.5, s * y, end + up * 2), (0, 0, up), 1.0, (0.2, 0.26), f"{where}, stop")
            first = end - up * (CLAMP_IN + (SLIDE if up > 0 else 0))
            for x in (1, -1):
                for a in CLAMP_SCREWS:
                    self.tapped("Carriage", (x * 1.25, s * (y + CLAMP_OFF), first - up * a), (x, 0, 0), 0.33,
                                (0.25, 0.32), f"{where}, belt clamp")
                for a in CLAMP_JOIN:
                    self.tapped("Carriage", (x * JOIN_X, s * (y - 0.3), first - up * a), (0, -s, 0),
                                0.3 + BELT_T / 2, (0.25, 0.34), f"{where}, clamp halves")
            if up > 0:
                self.screws.append(self.put("Carriage", "#10-32 button screw", kit.SCREWS[3.0],
                                            (0, s * y, first + 3), (0, 0, 1), "belt tightener"))

    def _base(self):
        v, z0 = self.v, self.v["drive_z"]
        for e in (1, -1):
            for s in (1, -1):
                for h in PLUG4:
                    self.tapped("Frame", (e * 2, s * v["fixed_y"], v["foot"] + h), (e, 0, 0), 1.0625, (0.25, 0.32),
                                "fixed upright on the base tubes")
                for y, z in ((v["side"] - 1.2, -0.5), (v["side"] - 1.2, 0.5), (v["return_y"] + 0.4, -0.5)):
                    self.through("Frame", (e * (2 + v["plate_t"]), s * y, z0 + z), (e, 0, 0), 1 + v["plate_t"],
                                 "gear plate")
                for b in REST_BOLTS:
                    self.through("Frame", (e * 1.5, s * (v["stage_y"] + b), z0 + 1.25), (0, 0, 1), 2.25, "rest")
                self.put("Frame", "tube plug", "WCP-2067", (e * 1.5, s * v["rail_in"], z0), (0, s, 0),
                         "base tube at the rail", turn=90.0)
                for z in (-0.5, 0.5):
                    self.tapped("Frame", (e * 1.5, s * (v["rail_in"] + 0.125), z0 + z), (0, s, 0), 0.125, (0.25, 0.375),
                                "base tube at the rail")
                    for x in (1, -1):
                        self.tapped("Frame", (e * 1.5 + x * 0.5, s * (v["rail_in"] - 0.5), z0 + z), (x, 0, 0), 0.125,
                                    (0.2, 0.25), "base tube, side of a plug")
        for y, z in GEARBOX:                             # these also hold the plates to the tubes
            y, z = v["half"] + y, z0 + z
            grip = 1 + v["plate_t"] + 0.0625
            self.tapped("Frame", (1, y, z), (-1, 0, 0), grip, (0.25, 0.5), "gearbox")
            self.through("Frame", (-2 - v["plate_t"], y, z), (-1, 0, 0), 1 + v["plate_t"], "gear plate, opposite")

    def _stack(self, x: float, to: float, y: float, z: float, where: str):
        fit = kit.stack(to - x, kit.HEX_SPACERS)
        if fit is None:
            self.problems.append(f"{where}: no stock hex spacers make {to - x:.4f} in")
        for one in fit or ():
            self.put("Frame", "1/2 hex spacer", kit.HEX_SPACERS[one], (x, y, z), (1, 0, 0), where)
            x += one

    def _drive(self):
        v = self.v
        seat = 2 + v["plate_t"]
        flange, face = seat + kit.FLANGE_T, seat - kit.BEARING_W + kit.FLANGE_T
        if face < 2 - 0.002:
            self.problems.append(f"gear plates {v['plate_t']:.4f} in thick: the bearings would reach the base tubes")
        for s in (1, -1):
            for y, z, part, row, wide, where in (
                    (v["half"], v["drive_z"], "24T pulley", "WCP-1444 + 2 x WCP-1445", PULLEY_W, "drive shaft"),
                    (v["return_y"], v["return_z"], "belt idler", "WCP-1472", IDLER_W, "return pulley")):
                y *= s
                for e in (1, -1):
                    self.put("Frame", "1/2 hex bearing", kit.BEARING, (e * seat, y, z), (e, 0, 0), where)
                self.put("Frame", part, row, (0, y, z), (1, 0, 0), where)
                self.put("Frame", "shaft collar", "WCP-0799", (wide / 2, y, z), (1, 0, 0), where)
                self._stack(-face, -wide / 2, y, z, where)
                self._stack(wide / 2 + joints.COLLAR_W, face, y, z, where)
                back, front = -flange - 0.05, flange + 0.05
                if part == "24T pulley":
                    gear = -flange - OUTSIDE - GEAR_W
                    self.put("Frame", "1/2 hex spacer", kit.HEX_SPACERS[OUTSIDE], (-flange - OUTSIDE, y, z), (1, 0, 0),
                             where)
                    self.put("Frame", "40T gear", "WCP-0711", (gear, y, z), (1, 0, 0), where)
                    self.put("Frame", "shaft collar", "WCP-0799", (gear, y, z), (-1, 0, 0), where)
                    back = gear - joints.COLLAR_W - 0.05
                    if s > 0:
                        front = flange + 0.48            # into the gearbox's socket
                self.put("Frame", "1/2 hex shaft", "WCP-2053, cut", (back, y, z), (1, 0, 0), where, length=front - back)
        box = kit.PX["base"] + 2 * kit.PX["stage"]
        self.put("Frame", "PlanetaryX", "WCP-1476 + 2 x WCP-1473", (flange, v["half"], v["drive_z"]), (-1, 0, 0),
                 "gearbox", length=box)
        self.put("Frame", "Kraken X60", "WCP-0940", (flange + box, v["half"], v["drive_z"]), (-1, 0, 0), "motor")


# ---------------------------------------------------------------------------------------- placing and checking
GROUPS = ("Frame", "Stage", "Carriage")


def belts(v: dict[str, float]) -> list[tuple[str, dict]]:
    """Both belts. The straight runs beside the tubes get longer and shorter with the elevator, so they stay with the
    frame; the bent parts go along with what they bend round. Drawn at rest, each group inside its own component, so
    that deleting it takes the sketches too."""
    d = Kit()
    x = (f"{-BELT_W / 2} in", f"{BELT_W / 2} in")
    gap1, gap2 = (f"({a} + pitch / 2)" for a in ("stage_y", "side"))
    low, high = v["low_end"] + CLAMP_IN, v["high_end"] - CLAMP_IN - SLIDE

    def bent(name: str, s: int, points: list[tuple[float, float]]):
        slab(d, name, [(f"{s * y:.5f} in", f"{z:.5f} in") for y, z in points], x, BELT)

    def run_up(name: str, s: int, y: str, *z: str):
        d.box(name, x, ends(s, f"{y} - 0.0705 in", f"{y} + 0.0705 in"), z, BELT)

    for g in GROUPS:
        d.add("component.create", name=f"Belts on {g}", parent=g, activate=True)
        for s, side in ((1, "left"), (-1, "right")):
            if g == "Frame":
                bent(f"Belt drive {side}", s, band(frame_path(v)))
                run_up(f"Belt gap fixed {side}", s, gap1, f"stage_foot + stage_up - {PULLEY_UP - 0.02} in",
                       f"fixed_end + {PULLEY_UP - 0.02} in")
                run_up(f"Belt gap stage {side}", s, gap2, f"high_end + stage_up + carriage_up - {CLAMP_IN + SLIDE} in",
                       f"stage_end + stage_up + {PULLEY_UP - 0.02} in")
                run_up(f"Belt return {side}", s, gap2, "return_z + 0.02 in",
                       f"low_end + stage_up + carriage_up + {CLAMP_IN} in")
            elif g == "Stage":
                bent(f"Belt stage {side}", s, band(stage_path(v)))
            else:
                for name, end, up in (("lower", low, 1), ("upper", high, -1)):
                    bent(f"Belt clamp {name} {side}", s, [(v["side"] + y, end + up * z) for y, z in band(clamp_path())])
        d.add("component.activate", component="root")
        meta = {"part_number": "WCP-0598", "description": "18 mm HTD 5 mm belt, 34 ft roll, cut in two"} \
            if g == "Frame" else {"bom_type": "reference"}
        d.add("component.metadata.set", component=f"Belts on {g}", **meta)
    return d.todo


def clear(design: Path) -> list[tuple[str, dict]]:
    names = {c["name"] for c in run([("component.list", {"compact": True})], design)[0]["components"]}
    return [("component.delete", {"component": n}) for g in GROUPS for n in (f"{g} hardware", f"Belts on {g}")
            if n in names]


DOWN = {"stage_up": "0 in", "carriage_up": "0 in"}


def fit(design: Path, out: Path, lib: Path, change: dict[str, str] | None = None) -> Fitting:
    """Change dimensions if asked, then place the bought parts and the belts. Any old ones come out first."""
    first = [*clear(design), ("parameters.change", {"changes": {**(change or {}), **DOWN}})]
    *_, holes, listed = run([*first, ("inspect.holes", {}), ("parameters.list", {"filter": "user"})], design)
    f = Fitting(inches(listed))
    f.problems += audit(f, holes["holes"])
    todo, seen = [*first, *belts(f.v)], set()
    for g in GROUPS:
        todo.append(("component.create", {"name": f"{g} hardware", "parent": g, "activate": False}))
    start = len(todo)
    for p in f.parts:
        if p.family == "WCP block":
            how = {"path": str(block_file(lib, p.row))}
        else:
            how = {"path": str(kit.library(lib, p.family, family, {**joints.COLORS, **COLORS}))}
            how |= {"parameters": {"length": f"{p.length:.4f} in", "pn": p.row}} if p.length else \
                {"configuration": p.row}
        key = (p.family, p.row)
        todo.append(("component.insert_design", {**how, "parent": f"{p.group} hardware", "name": f"{p.family} {p.row}",
                                                 "matrix": p.matrix(), **({"reuse": True} if key in seen else {})}))
        seen.add(key)
    got = run([*todo, ("assembly.bom", {})], design, out)
    f.made = {r["occurrence"]: p for r, p in zip(got[start:-1], f.parts, strict=True)}
    f.bom = got[-1]
    return f


LENGTH = {pn: length for length, pn in kit.SCREWS.items()}


def audit(f: Fitting, holes: list[dict]) -> list[str]:
    """Every #10 hole in our own parts has a screw through it."""
    bad = []
    for h in holes:
        d = h["diameter"] / MM
        if not 0.15 < d < 0.21:
            continue
        a, u = [q / MM for q in h["center"]], h["axis"]
        sunk = h.get("counterbore", {}).get("depth", 0)    # the hole is measured from the top of it
        mid = [p + q * (h["depth"] + sunk) / MM / 2 for p, q in zip(a, u, strict=True)]
        k = max(range(3), key=lambda k: abs(u[k]))
        if "Side rail" in h["body"]:
            continue

        def has(p: Part, k=k, mid=mid) -> bool:
            if not p.way[k]:
                return False
            off = math.dist([q for j, q in enumerate(p.at) if j != k], [q for j, q in enumerate(mid) if j != k])
            along = (p.at[k] - mid[k]) * p.way[k]
            slide = SLIDE if "clamp" in p.where and k == 0 else 0
            return off < slide + 0.004 and -0.02 < along < LENGTH[p.row] + 0.02
        if not any(has(p) for p in f.screws):
            bad.append(f"{h['body']}: {d:.3f} in hole at ({', '.join(f'{q:.3f}' for q in mid)}) has no screw")
    return bad


def moving(f: Fitting, design: Path, heights: list[tuple[float, float]], near: float = 0.05) -> list[dict]:
    """The frame, the stage and the carriage against each other at each (stage, carriage) height: overlaps, and gaps
    under `near`. What does not move against each other is left to `still`."""
    todo = []
    for s, c in heights:
        todo += [("parameters.change", {"changes": {"stage_up": f"{s:.4f} in", "carriage_up": f"{c:.4f} in"}}),
                 ("inspect.clearance", {"skip_within": "component", "clearance": near * MM, "min_volume": 0.05})]
    return run([("component.list", {}), *todo], design)


RING = math.pi / 4 * (0.19**2 - 0.156**2)                # a screw's thread, drawn as overlap in WCP's tapped holes


def label(f: Fitting, h: dict, end: str) -> str:
    """What one end ("a" or "b") of an overlap is."""
    i = owner(f, h[f"{end}_part"])
    if i is None:
        return h[end].split("@")[0].strip('"')
    p = f.made[i]
    return f"{p.row if p.family == 'WCP block' else p.family} ({p.where})"


def owner(f: Fitting, side: dict) -> int | None:
    return next((i for i in reversed(side.get("path_ids") or ()) if i in f.made), None)


def expected(f: Fitting, h: dict) -> str:
    """Why this overlap is right, or nothing."""
    a, b = owner(f, h["a_part"]), owner(f, h["b_part"])
    if a is not None and a == b:
        return "inside one of WCP's blocks"
    parts = [f.made.get(i) for i in (a, b)]
    screw = next((p for p in parts if p and "screw" in p.family), None)
    other = parts[1 - parts.index(screw)] if screw else None
    name = h["b"] if screw is parts[0] else h["a"]
    if screw and h["volume_mm3"] / MM**3 < RING * 0.36 and \
            ((other and other.family == "WCP block") or (not other and "Clamp" in name)):
        return "a screw's thread in its tapped hole"
    return ""


def still(f: Fitting, design: Path, stage: float, carriage: float) -> tuple[list[dict], dict]:
    """Every overlap that should not be there, with the elevator at this height; and what was compared."""
    move = ("parameters.change", {"changes": {"stage_up": f"{stage:.4f} in", "carriage_up": f"{carriage:.4f} in"}})
    check = run([move, ("inspect.clearance", {"min_volume": 0.05})], design)[1]
    again = [("inspect.interference", {"bodies": [h["a"]], "against": [h["b"]]})
             for h in (*check["overlaps"], *check["unchecked"]) if h["b"]]
    found = [h for r in run([move, *again], design)[1:] for h in r["interferences"]] if again else []
    why = defaultdict(int)
    for h in found:
        why[expected(f, h)] += 1
    about = {k: check[k] for k in ("pairs_checked", "unchecked", "elapsed_ms")}
    return [h for h in found if not expected(f, h)], {**about, "expected": dict(why)}


def lasers(f: Fitting, design: Path, folder: Path) -> dict[str, Path]:
    """The flat plates as 1:1 DXF files (in mm), one per part number; front and back plates are the same part."""
    v = f.v
    at = {"Gear plate front": (7, (2 + v["plate_t"], 0, v["drive_z"] + 0.8)),
          "Gearbox shim": (8, (2.0625 + v["plate_t"], v["half"], v["drive_z"] + 0.8)),
          "Carriage plate front": (9, (1.25, 0, v["low_end"] + 0.6)),
          "Top brace": (10, (-2.6, 0, v["top"]))}
    folder.mkdir(parents=True, exist_ok=True)
    out = {n: folder / f"{SEASON}-{k:02d}.dxf" for n, (k, _) in at.items()}
    run([("parameters.change", {"changes": DOWN}),
         *(("file.export_face_dxf", {"body": n, "point": [q * MM for q in p], "path": str(out[n].resolve())})
           for n, (_, p) in at.items())], design)
    return out
