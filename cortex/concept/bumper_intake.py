"""The real folding 4-bar intake over the bumper, made with the building kit (`kit`), to cut and to prototype. It takes
every size from a rough robot drawn by `over_bumper.py`; which piece it is for is that idea's business.

    uv run python -m cortex.concept.bumper_intake build --game <id> [--out FOLDER]   # and laser files, parts list
    uv run python -m cortex.concept.real_check bumper_intake FILE.sc [--full]

One Kraken X44 on a 25:1 PlanetaryX turns a shaft across the robot through a pair of gears; at each side a chain turns a
crank. The links and all that is fixed are the same for every head. The rollers, their motor and their belts are on two
plates of their own, bolted to the head's sides in one of three hole positions (`squeeze`), so a new squeeze needs no
other belt. From the outside in, at each side: tower, chain, links, head side, roller plate, belts.

The towers stand on the frame's outside, on SDS's corner blocks and the side rails, so everything else has the frame's
whole width. They make the frame 1/2 in wider, and the side bumpers sit 1/8 in off them, for the screw heads. Nothing
else sticks out of them.
"""
from __future__ import annotations

import argparse
import math
import sys
from collections.abc import Callable
from pathlib import Path

from cortex.calc import intake
from cortex.calc.chains import chain_for
from cortex.calc.strength import (
    CHAIN,
    YIELD,
    Load,
    gear_tooth,
    hex_bending,
    hex_twist,
    hub,
    screw_pull,
    tipped,
    together,
    tube_bending,
)
from cortex.calc.wires import Loop, turns
from cortex.concept import kit, over_bumper, pack, side_view, start
from cortex.concept.kit import ROOM, ChainRun, Kit, both, off, round_at

SEASON = "5712-INT"
ROUGH = "over_bumper"
BIG, SMALL, LINKS = 54, 16, 82
CENTRE = chain_for("#25", SMALL, BIG, LINKS).center_in
MOTOR, ROLLER, MOTOR_BELT = 12, 24, 45
BELT = {4.5276: 70, 9.9409: 125}                         # rollers this far apart: the belt between them
NOT_IN = {"tilt": "deg", "roller_way": "deg", "motor_way": "deg",
          **dict.fromkeys(("ramp", "rollers", "piece_lies", "tubes", "bar"), "")}


def chain_r(teeth: int) -> float:
    return 0.125 / math.sin(math.pi / teeth)


# The intake's own sizes. name: (expression, what it is)
DIMS = {
    "turn": ("0 deg", "how far the crank has turned up: 0 is on the floor, up_turn is folded"),
    "laid_out": ("0", "1 puts every part as it was drawn, links level: for placing bolts and for the laser files"),
    "squeeze": ("0", "which of the three hole positions the roller plates are in: -1 squeezes most, 1 least"),
    "squeeze_step": ("0.25 in", "how far one hole position moves the rollers"),
    "plate_t": ("0.25 in", "every plate"),
    "shim_t": ("0.0625 in", "plate between the gearbox and its plate: room for the bearing's flange"),
    "ramp_t": ("0.125 in", "the ramp's sheet"),
    "lane": ("0.5625 in", "between tower and links: the chain"),
    "gap": ("0.4375 in", "between the links and the head: room for the pivots' collars and the sprockets' bolts"),
    "box_room": ("1.3125 in", "between tower and gearbox plate: chain and gears"),
    "motor_room": ("1 in", "between a roller plate and the motor's plate: belts"),
    "link_half": ("0.8 in", "half a link's width"),
    "drive_angle": ("216 deg", "which way the cross shaft is from the crank's pivot"),
    "chain_centre": (f"{CENTRE:.5f} in", f"what {LINKS} links of #25 set for {BIG}T and {SMALL}T"),
    "big_r": (f"{chain_r(BIG):.5f} in", f"{BIG}T pitch radius"),
    "small_r": (f"{chain_r(SMALL):.5f} in", f"{SMALL}T pitch radius"),
    "gear_centre": ("1.803 in", "two 36T gears of 20 DP, and 0.003 in so they turn freely"),
    "gear_angle": ("-20 deg", "which way the gearbox is from the cross shaft"),
    "pulley_r": (f"{kit.pitch_r(ROLLER):.5f} in", f"{ROLLER}T pitch radius"),
    "motor_r": (f"{kit.pitch_r(MOTOR):.5f} in", f"{MOTOR}T pitch radius"),
    # faces across the robot, the left side's
    "tower_in": ("frame_side", "a tower's inner face, on the side rail's outer face"),
    "tower_out": ("tower_in + plate_t", "a tower's outer face"),
    "heads": ("0.125 in", "between the towers and the side bumpers: room for screw heads"),
    "link_out": ("tower_in - lane", "a link's outer face"),
    "link_in": ("link_out - plate_t", "a link's inner face"),
    "side_out": ("link_in - gap", "a head side's outer face"),
    "side_in": ("side_out - plate_t", "a head side's inner face"),
    "roller_in": ("side_in - plate_t", "a roller plate's inner face"),
    "motor_out": ("roller_in - motor_room", "the motor plate's outer face"),
    "box_out": ("tower_in - box_room", "the gearbox plate's outer face"),
}
# the roller plates' bolts to the head's sides: (along the rollers' line from the first one, away from the piece)
STEPS = {(1, 1): [(1.7, -1.1), (4.6, -0.7), (4.9, 1.3)], (1, 2): [(2.3, -1.1), (5.0, -1.5), (6.6, 0.1)],
         (0, 2): [(3.9, 0.0), (6.0, 0.0), (8.0, 0.0)]}
MOTOR_POSTS, OUT_OF_BELT = (0, 115, -115), 1.35          # round the motor, from the far side of its belt
FOOT = [(-1.4, 2.3), (-1.4, 3.2), (2.2, 2.3), (2.2, 3.2), (5.6, 2.3), (5.6, 3.2)]      # a tower's screws into its rail
IN_BLOCK = [(0.5, 0.5), (0.5, 1.5), (1.0, 0.5), (1.0, 1.5)]     # and into the corner block: in from the corner, up
# round holes that make a tower lighter, about 1 lb each: (x, z, across), with 1/2 in of metal round each
LIGHT = [(3.8, 7.6, 2.5), (6.7, 4.7, 2.5), (6.8, 7.7, 2.5), (9.4, 6.1, 2.5), (3.8, 10.6, 2.25), (10.4, 3.5, 2.0),
         (0.7, 3.3, 1.75), (4.2, 3.2, 1.5), (2.1, 5.0, 1.5), (9.2, 8.6, 1.5), (11.7, 5.3, 1.25), (1.4, 8.4, 1.125),
         (8.3, 3.0, 1.125), (0.2, 6.0, 1.0)]
TUBE_X, TUBE_Z = -0.8, 4.45                              # the cross tube, 2 in wide and 1 in high, over the rails
POSTS = [(0.4, 7.4), (0.7, 5.0), (3.4, 4.35), (5.0, 5.6)]    # between the left tower and the gearbox plate
# the hard stops: from where to where along their link, how deep, and their bolts: along the stop, and in from its edge
STOPS, STOP_DEEP = {"lower": (0.5, 1.4), "upper": (3.55, 4.45)}, 0.95
STOP_BOLTS, STOP_IN = (0.2, 0.7), 0.3
REST, SET_UP = {"turn": "0 deg", "laid_out": "1"}, {"laid_out": "0"}
POSES = {name: {"turn": f"{share} * up_turn", **SET_UP} for name, share in
         (("on the floor", 0), ("a quarter up", 0.25), ("half way", 0.5), ("three quarters up", 0.75), ("folded", 1))}
MOVES: list[tuple[str, str, str, str]] = []
WAY = ("turn", "0 deg", "up_turn")                       # the size that moves all of it at once, from, to

DRIVE = ("Kraken X44", 1, 25 * BIG / SMALL)               # the 36T gears are a pair
ROLLERS = ("Kraken X44", 1, ROLLER / MOTOR, "roller_od")
# what `loads` is worked out at: the lifting motor's current limit (a placeholder until the robot has one), the roller
# motor's, what the 12T belt takes in in-lb, and a hit on the front in lb
LOAD_AMPS, ROLLER_AMPS, BELT_TAKES, HIT = 80, 40, 6.0, 300
# the roller motor's wires: how far from the crank's ends they are tied to it, where on the tower (how far from the
# crank's pivot, which way), what they go round there, and how far out their slack may swing, across the robot too
ELBOW_TIE, CRANK_TIE, TOWER_TIE = 1.2, 2.0, (3.4, -100)
ELBOW_HUB, CRANK_HUB, WIRE_ROOM, WIRE_GAP = 0.65, 1.35, 3.9, ("side_out + 0.12 in", "link_in - 0.02 in")
CRANK_WEDGE = (12, 242)                                  # how far round from the tower's tie; the upper stop is past it
LIMITS = ("frame_front + out_limit", "high_limit", "frame_front")    # forward from the middle, up, and forward folded


def idea(game: str) -> side_view.Idea:
    return side_view.load(pack.GAMES / game / f"{ROUGH}.yaml", game)


def rough(game: str) -> dict[str, float]:
    """The rough robot's own sizes and how far its intake turns, to 0.0001."""
    one = idea(game)
    found = side_view.sizes(one)
    return {n: round(found[n], 4) for n in (*(n for n in one.dims if not n.endswith("_turn")), "up_turn")}


def world(x: str, z: str, dx: float = 0, dz: float = 0) -> tuple[str, str]:
    return off(x, 1, dx), off(z, 1, dz)


def build(values: dict[str, float] | None = None, sizes: dict[str, float] | None = None) -> Kit:
    """The whole intake: on a design's `values` as they are now, or new on a rough robot's `sizes`."""
    sizes = values or sizes
    shared = {n: (f"{v} {NOT_IN.get(n, 'deg' if n.endswith('_turn') else 'in')}".strip(),
                  f"from the rough robot, {ROUGH}") for n, v in sizes.items()}
    k = Kit({**shared, **DIMS, **over_bumper.linkage(), **over_bumper.pose("turn"), **over_bumper.head(sizes),
             "lean": ("roller_way - tilt", "the rollers' line as drawn, up from level"),
             "shift_u": ("squeeze * squeeze_step * sin(lean)", "the roller plates' hole position, forward"),
             "shift_w": ("squeeze * squeeze_step * cos(lean)", "and up")}, values)
    for name in ("Room", "Frame", "Crank", "Rocker", "Head"):
        k.add("component.create", name=name, parent="root", activate=False, grounded=name in ("Room", "Frame"))
    room(k)
    links(k)
    towers(k)
    drive(k)
    head(k)
    tie_holes(k)
    # only when it is made with pockets. Whole where the tower lies on the side rail, and from there up beside the front
    # module and round the gearbox plate's low post, which would stand on a thin stalk; and where the wires are tied
    # (the lead, 2026-12-29)
    ends, high = (f"{FOOT[0][0] - 0.45} in", "frame_front"), ("frame_bottom", "frame_bottom + 2 in")
    x, z = min(POSTS, key=lambda p: p[1])
    a, b, top = f"{x - 0.6} in", f"{x + 0.6} in", f"{z + 0.5} in"

    def whole(x, z):
        return [(x[0], z[0]), (x[1], z[0]), (x[1], z[1]), (x[0], z[1])]
    k.pocket(["Tower left", "Tower right"], ("crank_x", "crank_z"),
             [whole(ends, high), whole((a, b), (high[1], top)),
              whole(("frame_front - module_in", "frame_front"), (high[1], "module_top")),
              (tower_tie(), kit.WIRE_WIDE / 2)])
    names(k)
    wire_way(k)
    # the outermost joint first: it is made while the crank is still where it was drawn
    k.hinge("Elbow", "Crank", "Head", ("a_u", "a_w"), "elbow * (1 - laid_out)")
    k.hinge("Shoulder", "Frame", "Crank", ("crank_x", "crank_z"), "crank * (1 - laid_out)")
    k.hinge("Second link", "Frame", "Rocker", ("rocker_x", "rocker_z"), "rocker * (1 - laid_out)")
    return k


# ------------------------------------------------------------------------------------------- the same for every head
def links(k: Kit):
    c, r, h = ("crank_x", "crank_z"), ("rocker_x", "rocker_z"), "link_half"
    far, end = "crank_x + crank_len", "rocker_x + rocker_len"
    crank = [(f"{c[0]} - 1.35 in", -1), (f"{c[0]} - 0.6 in", "1.35 in"), (f"{c[0]} + 1 in", "1.35 in"),
             (f"{c[0]} + 2.2 in", h), (f"{far} + 0.4 in", h), (f"{far} + 0.8 in", "0.4 in")]
    crank[0] = (crank[0][0], "0.6 in")
    rocker = [(f"{r[0]} - 0.8 in", "0.4 in"), (f"{r[0]} - 0.4 in", h), (f"{end} + 0.4 in", h),
              (f"{end} + 0.8 in", "0.4 in")]
    for name, half, z in (("Crank", crank, c[1]), ("Rocker", rocker, r[1])):
        rim = [(x, f"{z} - {w}") for x, w in half] + [(x, f"{z} + {w}") for x, w in reversed(half)]
        for side, _, y in both(("link_in", "link_out")):
            k.sheet(f"{name} {side}", rim, y)
    for side, _, y in both(("link_out", "link_out + plate_t")):
        k.disc(f"Ring plate {side}", c, y, 2.5)


def names(k: Kit):
    """The parts list of what is the same for every head; after every hole is drilled."""
    for name, number in (("Crank", 1), ("Rocker", 2)):
        k.own(name, f"{name}s", [f"{name} left", f"{name} right"], f"{SEASON}-{number:02d}", f"{name}, 1/4 in")
    k.own("Crank", "Ring plates", ["Ring plate left", "Ring plate right"], f"{SEASON}-03",
          "Ring under the 54T sprocket, 1/4 in")
    k.own("Frame", "Towers", ["Tower left", "Tower right"], f"{SEASON}-04", "Tower, 1/4 in")
    k.own("Frame", "Rocker pads", ["Lower stop left 1", "Lower stop right 1"], f"{SEASON}-05",
          "Rocker pad and first plate of the lower stop, 1/4 in; two holes tapped #10-32")
    k.own("Frame", "Stop plates", [f"{w} stop {side} {n}" for w in ("Lower", "Upper") for side in ("left", "right")
                                   for n in (1, 2, 3) if (w, n) != ("Lower", 1)], f"{SEASON}-09",
          "Hard stop plate, 1/4 in")
    k.own("Frame", "Cross tubes", ["Cross tube"], f"{SEASON}-06", "Cross tube, WCP-0922 cut to length")
    k.own("Frame", "Gearbox plates", ["Gearbox plate"], f"{SEASON}-07", "Gearbox plate, 1/4 in")
    k.own("Frame", "Shims", ["Gearbox shim"], f"{SEASON}-08", "Gearbox shim, 1/16 in")


def cross_shaft() -> tuple[str, str]:
    return "(crank_x + chain_centre * cos(drive_angle))", "(crank_z + chain_centre * sin(drive_angle))"


def gearbox() -> tuple[str, str]:
    x, z = cross_shaft()
    return f"({x} + gear_centre * cos(gear_angle))", f"({z} + gear_centre * sin(gear_angle))"


def stop_places() -> dict[str, Callable[[float, float], tuple[str, str]]]:
    """Places on the two hard stops: under the rocker with the intake down, and behind the crank with it folded. Each
    takes how far along the link from its pivot, and how far past the link's edge."""
    def lower(along: float, past: float) -> tuple[str, str]:
        by = f"(link_half + {past} in)"
        return (f"rocker_x + {along} in * cos(rocker_down) + {by} * sin(rocker_down)",
                f"rocker_z + {along} in * sin(rocker_down) - {by} * cos(rocker_down)")

    def upper(along: float, past: float) -> tuple[str, str]:
        by, up = f"(link_half + {past} in)", "(crank_down + up_turn)"
        return (f"crank_x + {along} in * cos({up}) - {by} * sin({up})",
                f"crank_z + {along} in * sin({up}) + {by} * cos({up})")
    return {"lower": lower, "upper": upper}


def stop_rim(name: str) -> list[tuple[str, str]]:
    at, (a, b) = stop_places()[name], STOPS[name]
    return [at(a, 0), at(b, 0), at(b, STOP_DEEP), at(a, STOP_DEEP)]


def hard_stops(k: Kit, side: str, s: int):
    """Plates stacked flat on the tower, as deep as the lane and most of the link: the link's edge lands on them. The
    lower stop's first plate also goes round the rocker's pivot, which takes the same push."""
    tower = f"Tower {side}"
    for name, at in stop_places().items():
        rim, stack = stop_rim(name), [f"{name.capitalize()} stop {side} {n}" for n in (1, 2, 3)]
        for n, body in enumerate(stack):
            span = (f"tower_in - {n + 1} * plate_t", f"tower_in - {n} * plate_t")
            first = name == "lower" and n == 0
            k.sheet(body, k.wrap([(("rocker_x", "rocker_z"), 0.92), *((p, 0.01) for p in rim)]) if first else rim,
                    span if s > 0 else (f"-({span[1]})", f"-({span[0]})"))
        for i, along in enumerate(STOP_BOLTS, 1):
            k.bolt("Frame", at(STOPS[name][0] + along, STOP_IN), (0, s, 0), [tower, *stack],
                   f"{name} stop bolt {i} {side}")
    pad = f"Lower stop {side} 1"
    for i, p in enumerate(round_at(("rocker_x", "rocker_z"), 0.72, (100, 190)), 1):
        where = f"rocker pad bolt {i} {side}"
        k.hole(pad, p, kit.TAPPED)
        k.threads.add((where, pad))
        k.bolt("Frame", p, (0, s, 0), [tower], where, (kit.IN_PLATE, 0.25))


def towers(k: Kit):
    j, c, r = cross_shaft(), ("crank_x", "crank_z"), ("rocker_x", "rocker_z")
    under = [(f"{FOOT[0][0] - 0.45} in", "1.9 in"), ("frame_front - 0.1 in", "1.9 in")]
    rim = k.wrap([(j, 0.95), (c, 1.2), (r, 1.2), *((p, 0.01) for n in STOPS for p in stop_rim(n)),
                  (("frame_front - 0.5 in", "3.25 in"), 0.37),
                  ((f"{TUBE_X - 0.5} in", f"{TUBE_Z} in"), 0.45)], under)
    for side, _, y in both(("tower_in", "tower_out")):
        k.sheet(f"Tower {side}", rim, y)
        for x, z, d in () if "pocket_rib" in k.v else LIGHT:     # pockets take their place
            k.hole(f"Tower {side}", (f"{x} in", f"{z} in"), f"{d} in")
    for side, _, y in both(("frame_side - 0.125 in", "frame_side")):
        k.there(f"Side rail {side}, outer wall", y)
    k.tube("Cross tube", 1, [(f"{TUBE_X - 1} in", f"{TUBE_X + 1} in"), ("-tower_in", "tower_in"),
                             (f"{TUBE_Z - 0.5} in", f"{TUBE_Z + 0.5} in")])
    for side, s, _ in both(("0 in", "0 in")):
        tower, wall = f"Tower {side}", f"Side rail {side}, outer wall"
        k.tube_end("Frame", "Cross tube", s, tower, f"cross tube {side}")
        for x, z in FOOT:
            k.bolt("Frame", (f"{x} in", f"{z} in"), (0, s, 0), [tower, wall], f"tower foot {side}")
        k.corner_block("Frame", ("frame_front", "frame_side", "frame_bottom"), s, tower, IN_BLOCK,
                       f"corner block {side}")
        hard_stops(k, side, s)
        for at, link, holds in ((c, "Crank", [tower]), (r, "Rocker", [f"Lower stop {side} 1", tower])):
            k.stub("Frame", at, (0, s, 0), f"{link} {side}", holds, f"{link.lower()} pivot {side}", flush=True)


def drive(k: Kit):
    j, g, c = cross_shaft(), gearbox(), ("crank_x", "crank_z")
    posts = [(f"{x} in", f"{z} in") for x, z in POSTS]
    k.sheet("Gearbox plate", k.wrap([(j, 0.85), (g, 1.35), *((p, 0.4) for p in posts)]),
            ("box_out - plate_t", "box_out"))
    (x0, x1), (z0, z1) = ((f"{v} - {r} in", f"{v} + {r} in") for v, r in zip(g, (1, 1.25), strict=True))
    k.sheet("Gearbox shim", [(x0, z0), (x1, z0), (x1, z1), (x0, z1)],
            ("box_out - plate_t - shim_t", "box_out - plate_t"))
    for p in posts:
        k.spread("Frame", p, (0, 1, 0), "Tower left", "Gearbox plate", "gearbox plate post")
    k.planetary("Frame", g, (0, -1, 0), "Gearbox plate", "Gearbox shim", (5, 5), (45, 90, 135, 225, 270, 315),
                motor="Kraken X44")
    k.output("Frame", g, (0, -1, 0), "Gearbox plate", "Gearbox shim", [0.125, "36T gear"], "gearbox shaft")
    # the cross shaft, from the left end to the right one: what is on it runs against the towers' bearings
    k.line("Frame", j, (0, -1, 0), "tower_out", [
        ("bearing", "Tower left", "last"), "16T sprocket", 0.25, "36T gear", 0.125,
        ("bearing", "Gearbox plate", "last"), "shaft collar"], "cross shaft")
    k.line("Frame", j, (0, -1, 0), "-(tower_in - 0.6875 in)", [
        "shaft collar", "16T sprocket", ("bearing", "Tower right", "first")], "cross shaft")
    k.shaft("Frame", j, (0, -1, 0), "tower_out - 0.01 in", "-(tower_out - 0.01 in)", "cross shaft")
    k.mesh("gearbox gears", j, g, (36, 36))
    chain = ChainRun(c, j, "chain_centre", "drive_angle", "big_r", "small_r")
    for side, s in (("left", 1), ("right", -1)):
        k.plate_sprocket("Crank", c, (0, s, 0), f"Ring plate {side}", f"Crank {side}", f"sprocket {side}")
        k.chain("Frame", chain, "54T sprocket", (BIG, SMALL), LINKS, f"Chain {side}")
        k.tightener("Frame", chain, (0, -s, 0), f"Tower {side}", 3.0, up=False)


# ------------------------------------------------------------------------------------------------- one head or another
def on_line(along: float, out: float, start: str = "r1") -> tuple[str, str]:
    """A place on the roller plates: `along` the rollers' line from the first one, `out` away from the piece. It moves
    with the hole position."""
    u, w = on_head(along, out, start)
    return f"{u} + shift_u", f"{w} + shift_w"


def on_head(along: float, out: float, start: str = "r1") -> tuple[str, str]:
    """The same place with the plates in the middle position."""
    return (f"{start}_u - {along:.4f} in * cos(lean) + {out:.4f} in * sin(lean)",
            f"{start}_w + {along:.4f} in * sin(lean) + {out:.4f} in * cos(lean)")


def head(k: Kit):
    ramp, rollers, tubes, bar = bool(k.v["ramp"]), round(k.v["rollers"]), bool(k.v["tubes"]), bool(k.v["bar"])
    tag = f"{SEASON}-{'R' if ramp else 'N'}{rollers}"
    bolts = STEPS[ramp, rollers]
    a, b = ("a_u", "a_w"), ("b_u", "b_w")
    spots = [on_line(0, 0), on_line(0, 0, "r2")][:rollers]
    motor, reach = on_line(0, 0, "m"), "(motor_way + tilt"
    posts = [(f"{motor[0]} + {OUT_OF_BELT} in * cos({reach} + {t} deg))",
              f"{motor[1]} + {OUT_OF_BELT} in * sin({reach} + {t} deg))") for t in MOTOR_POSTS]
    held = [on_head(p[0] + 0.5 * i, p[1] + 0.25 * i) for p in bolts for i in (-1, 0, 1)]
    used = round(k.v["squeeze"])

    # --- plates
    pads = [(a, 0.95), (b, 0.95), *((p, 0.5) for p in held)]
    if tubes:                                            # their shafts have no collars: the head's sides keep them in
        pads += [(c, 0.85) for c in [on_head(0, 0), on_head(0, 0, "r2")][:rollers]]
    if bar:
        pads += [(world("bar_u", "bar_w", x, z), 0.05) for x in (-0.4, 0.4) for z in (-1, 1)]
    rim = k.wrap(pads, ramp_side(k) if ramp else None)
    flat = [p for i in (-1, 0, 1) for p in ((on_line(q[0] + 0.5 * i, q[1])) for q in bolts)]
    plate = k.wrap([*((p, 0.95) for p in spots), *((p, 0.42) for p in [*posts, *flat])])
    for side, _, y in both(("side_in", "side_out")):
        k.sheet(f"Head side {side}", rim, y)
    for side, _, y in both(("roller_in", "side_in")):
        k.sheet(f"Roller plate {side}", plate, y)
    k.sheet("Motor plate", k.wrap([(motor, 1.05), *((p, 0.4) for p in posts)]), ("motor_out - plate_t", "motor_out"))

    # --- the two pivots, and what joins the sides
    for side, s in (("left", 1), ("right", -1)):
        for at, link in ((a, "Crank"), (b, "Rocker")):   # the hole is in the link as that is drawn
            k.stub("Head", at, (0, -s, 0), f"{link} {side}", [f"Head side {side}"], f"{link.lower()} end {side}",
                   (f"{link.lower()}_x + {link.lower()}_len", f"{link.lower()}_z"))
    if ramp:
        x, z = "foot_u - 2.2 in", "foot_w - ramp_t - 0.5 in"
        k.tube("Head tube", 1, [(f"{x} - 1 in", f"{x} + 1 in"), ("-side_in", "side_in"),
                                (f"{z} - 0.5 in", f"{z} + 0.5 in")])
        for side, s in (("left", 1), ("right", -1)):
            k.tube_end("Head", "Head tube", s, f"Head side {side}", f"head tube {side}")
        ramp_sheet(k, x)
    elif not bar:
        k.problems.append("no tube joins the head's sides: give the idea a ramp or a front bar")
    if bar:                                              # on edge would be stiffer, but there is 1.6 in for it
        k.tube("Front bar", 1, [("bar_u - 0.5 in", "bar_u + 0.5 in"), ("-side_in", "side_in"),
                                ("bar_w - 1 in", "bar_w + 1 in")])
        for side, s in (("left", 1), ("right", -1)):
            k.tube_end("Head", "Front bar", s, f"Head side {side}", f"front bar {side}")

    # --- the roller plates' screws, into threads in them, so nothing sticks out on the piece's side or the links':
    # a row of three holes on both; only one pair of them lines up at a time
    for side, s in (("left", 1), ("right", -1)):
        for n, p in enumerate(bolts, 1):
            for i in (-1, 0, 1):
                k.hole(f"Head side {side}", on_head(p[0] + 0.5 * i, p[1] + 0.25 * i))
                k.hole(f"Roller plate {side}", on_line(p[0] + 0.5 * i, p[1]), kit.TAPPED)
            where = f"roller plate bolt {n} {side}"
            k.threads.add((where, f"Roller plate {side}"))
            k.bolt("Head", on_line(p[0] + 0.5 * used, p[1]), (0, s, 0), [f"Head side {side}"], where,
                   (kit.IN_PLATE, 0.25))

    # --- rollers, motor and belts
    pulley = f"{ROLLER}T pulley"
    room = 2 * k.num("roller_in - 0.875 in")             # between the collars
    many = int((room + 1) // 2)                          # wheels every 2 in, with the rest shared by both ends
    for n, c in enumerate(spots):
        left = pulley if n == 0 else kit.PULLEY_W
        right = pulley if rollers > 1 else kit.PULLEY_W
        if tubes:
            grip = [("roller", "-(roller_in - 0.625 in)")]
        else:
            grip = ["shaft collar", (room - 2 * many + 1) / 2, *(["flex wheel", 1.0] * (many - 1)), "flex wheel",
                    ("to", "-(roller_in - 0.875 in)"), "shaft collar"]
        k.line("Head", c, (0, -1, 0), "side_in", [
            ("bearing", "Roller plate left", "last"), left, *grip, right, ("bearing", "Roller plate right", "first")],
            f"roller {n + 1}")
        k.shaft("Head", c, (0, -1, 0), "side_in - 0.01 in", "-(side_in - 0.01 in)", f"roller {n + 1}")
    lane = "roller_in - 0.0625 in"
    y = f"{lane} - {kit.PULLEY_W / 2} in"
    k.motor44("Head", motor, (0, 1, 0), "Motor plate", (30, 150, 210, 270, 330))
    k.put("Head", f"{MOTOR}T pulley", kit.PULLEYS[MOTOR][0], kit.put_in(1, motor, f"{lane} - {kit.PULLEY_W} in"),
          (0, 1, 0), "motor pulley")
    k.extras += [("WCP-1740", 1, "screw in the end of the roller motor's shaft, holds the 12T pulley"),
                 ("SplineXS spacers", 1, "fill the roller motor's shaft beside the 12T pulley: 0.31 in and 0.06 in")]
    if tubes:
        k.extras += [("two-part epoxy", 1, "holds the printed plugs in the roller tubes, with two #10 screws in each")]
    for p in posts:
        k.spread("Head", p, (0, -1, 0), "Motor plate", "Roller plate left", "motor plate post", tapped=True)
    for plate in ("Roller plate left", "Roller plate right"):
        k.hole(plate, motor, "0.5 in")                   # to reach the screw in the end of the motor's shaft
    k.belt("Head", ChainRun(spots[0], motor, "belt_reach", f"{reach})", "pulley_r", "motor_r"), y, (ROLLER, MOTOR),
           MOTOR_BELT, "Motor belt")
    if rollers > 1:
        apart = k.v["roller_apart"]
        belt = next((n for d, n in BELT.items() if abs(d - apart) < 0.01), 0)
        k.belt("Head", ChainRun(*spots, "roller_apart", "(180 deg - lean)", "pulley_r", "pulley_r"), f"-({y})",
               (ROLLER, ROLLER), belt, "Roller belt")
    k.hole("Head side left", head_hole(), "0.75 in")     # the wires' way through
    for part in ("Head side", "Roller plate"):
        k.alike(f"{part} left", f"{part} right")
    k.own("Head", "Head sides", ["Head side left", "Head side right"], f"{tag}-01", "Head side, 1/4 in",
          "polycarbonate")
    k.own("Head", "Roller plates", ["Roller plate left", "Roller plate right"], f"{tag}-02",
          "Roller plate, 1/4 in; twelve holes tapped #10-32")
    k.own("Head", "Motor plates", ["Motor plate"], f"{tag}-03", "Motor plate, 1/4 in")
    if ramp:
        k.own("Head", "Head tubes", ["Head tube"], f"{tag}-04", "Head tube, WCP-0922 cut to length")
    if bar:
        k.own("Head", "Front bars", ["Front bar"], f"{tag}-06", "Front bar, WCP-0922 cut to length")


def ramp_side(k: Kit) -> list[tuple[str, str]]:
    """A head side's low edge, from the ramp's top end to its foot: round the tube, and thin where the bumper's corner
    comes close."""
    corner = "(foot_x - bumper_out) * cos(tilt) + (bumper_top - foot_z) * sin(tilt)"     # along the ramp from its foot
    return [(f"foot_u - {s}", f"foot_w {w}") for s, w in (
        ("ramp_len", "+ 0.6 in"), ("ramp_len", "- 0.6 in"), (f"({corner} + 1 in)", "- 0.6 in"),
        (f"({corner} + 0.45 in)", "- 0.3 in"), (f"({corner} - 0.45 in)", "- 0.3 in"),
        (f"({corner} - 1.6 in)", "- 0.6 in"), ("3.5 in", "- 1.2 in"), ("1.15 in", "- 1.2 in"),
        ("0.3 in", "- 0.2 in"), ("0.3 in", "+ 0.6 in"))]


def ramp_sheet(k: Kit, tube_x: str):
    """The ramp: a flat sheet on the head tube, with two tabs a side in slots in the head's sides."""
    corner = "((foot_x - bumper_out) * cos(tilt) + (bumper_top - foot_z) * sin(tilt))"
    tabs = [f"({corner} - 2.6 in)", "(ramp_len - 0.6 in)"]
    left = [("foot_u", "side_in")]
    for t in tabs:
        left += [(f"foot_u - {t} + 0.5 in", "side_in"), (f"foot_u - {t} + 0.5 in", "side_out"),
                 (f"foot_u - {t} - 0.5 in", "side_out"), (f"foot_u - {t} - 0.5 in", "side_in")]
        for side in ("left", "right"):
            u, w = [f"foot_u - {t} {s} 0.51 in" for s in "+-"], ["foot_w + 0.005 in", "foot_w - ramp_t - 0.005 in"]
            k.cut(f"Head side {side}", [(u[0], w[0]), (u[0], w[1]), (u[1], w[1]), (u[1], w[0])])
    left.append(("foot_u - ramp_len", "side_in"))
    rim = [*left, *((x, f"-({y})") for x, y in reversed(left))]
    k.sheet("Ramp", rim, ("foot_w - ramp_t", "foot_w"), axis=2, color="#e0b84c")
    for y in (-8, -4, 0, 4, 8):
        k.bolt("Head", (tube_x, f"{y} in"), (0, 0, 1), ["Ramp", "Head tube"], "ramp bolt")
    for y in ("side_in - 0.5 in", "-(side_in - 0.5 in)"):    # over the heads of the tube's own side screws
        for d in (-0.5, 0.5):
            k.hole("Ramp", (f"{tube_x} + {d} in", y), "0.45 in", 2)
    k.own("Head", "Ramps", ["Ramp"], f"{SEASON}-R{round(k.v['rollers'])}-05", "Ramp, 1/8 in", "polycarbonate")


def wire_way(k: Kit):
    """Room for the roller motor's wires: from the motor's back end across to the left head side, through a hole in it,
    along the left crank's inner face, and to a tie on the left tower. Its slack hangs between the screw heads on the
    head's side and the crank. The lifting motor stands still."""
    hole, motor = head_hole(), on_line(0, 0, "m")
    rear = f"motor_out - plate_t - {kit.X44['long']} in"
    dx, dz = (f"(({h}) - ({m}))" for h, m in zip(hole, motor, strict=True))
    far = f"sqrt({dx} * {dx} + {dz} * {dz})"
    rim = tuple(f"({m}) + 1.12 in * (({h}) - ({m})) / {far}" for m, h in zip(motor, hole, strict=True))
    k.wire("Head", "motor to head side", [rim, hole], (rear, f"{rear} + {kit.WIRE_THICK} in"))
    k.wire_through("Head", "across to the head side", hole, (rear, WIRE_GAP[0]))
    c, tie = ("crank_x", "crank_z"), tower_tie()
    k.wire("Crank", "along the crank", crank_ties(), (f"link_in - {kit.WIRE_THICK} in", "link_in"))
    k.wire_loop("Head", "slack at the crank's end", ("a_u", "a_w"), ELBOW_HUB, WIRE_ROOM, WIRE_GAP)
    k.wire_loop("Frame", "slack at the crank's pivot", c, CRANK_HUB, WIRE_ROOM, WIRE_GAP,
                (TOWER_TIE[1] - CRANK_WEDGE[0], TOWER_TIE[1] + CRANK_WEDGE[1]))
    k.wire_through("Frame", "to the tower", tie, (WIRE_GAP[0], "tower_in"))


def head_hole() -> tuple[str, str]:
    """Half way between the head's two pivots."""
    return "(a_u + b_u) / 2", "(a_w + b_w) / 2"


def crank_ties() -> list[tuple[str, str]]:
    return [(f"crank_x + {CRANK_TIE} in", "crank_z"), (f"crank_x + crank_len - {ELBOW_TIE} in", "crank_z")]


def tie_holes(k: Kit):
    """For a zip tie on each side of the wires, where their slack starts."""
    for x, z in crank_ties():
        for d in (-0.42, 0.42):
            k.hole("Crank left", (x, f"{z} + {d} in"))
    x, z = tower_tie()
    for dx, dz in ((-0.35, 0), (0, -0.35)):              # between the tower's round holes
        k.hole("Tower left", (f"{x} + {dx} in", f"{z} + {dz} in"))
    for part in ("Crank", "Tower"):
        k.alike(f"{part} left", f"{part} right")


def tower_tie() -> tuple[str, str]:
    r, way = TOWER_TIE
    return f"crank_x + {r} in * cos({way} deg)", f"crank_z + {r} in * sin({way} deg)"


def wires(k: Kit) -> list[Loop]:
    """The slack at both ends of the crank, on the whole way."""
    n = k.num
    hole = [n(e) - n(p) for e, p in zip(head_hole(), ("a_u", "a_w"), strict=True)]
    way, poses = math.degrees(math.atan2(hole[1], hole[0])), []
    for turn in turns(0, n("up_turn")):
        v = {**k.v, "turn": turn}
        for name, (text, _) in over_bumper.pose("turn").items():
            v[name] = kit.number(text, v)
        poses.append((v["elbow"], v["crank"]))
    return [Loop("roller motor's, at the crank's end", ELBOW_TIE, math.hypot(*hole), ELBOW_HUB,
                 tuple(180 + way + elbow for elbow, _ in poses), WIRE_ROOM),
            Loop("roller motor's, at the crank's pivot", CRANK_TIE, TOWER_TIE[0], CRANK_HUB,
                 tuple(crank - TOWER_TIE[1] for _, crank in poses), WIRE_ROOM, CRANK_WEDGE)]


def loads(k: Kit) -> list[Load]:
    """The parts that carry force, read from the sizes as they are now: the motor pushing on a stop at `LOAD_AMPS`, and
    a hit on the front. Both sides share the motor's push. Its own weight is small next to it (real_check says how
    much), and coming down on a stop at full speed is not in here: the software has to slow it down first."""
    n, t = k.num, k.num("plate_t")
    side = intake.torque(*DRIVE, LOAD_AMPS) / 2              # in-lb at each crank
    push = f"motor at {LOAD_AMPS} A"

    def rocker(turn: float) -> float:
        v = {**k.v, "turn": turn}
        for name, (text, _) in over_bumper.pose("turn").items():
            v[name] = kit.number(text, v)
        return v["rocker"]

    aluminium, stiff, clear = YIELD["6061-T6"], YIELD["7075-T6"], YIELD["polycarbonate"]
    drop = n("lane") + t / 2                                 # from the tower to the middle of a link
    low, high = (sum(STOPS[w]) / 2 for w in ("lower", "upper"))
    on_low, on_high = side / (2 * (rocker(0.5) - rocker(0))) / low, side / high
    chain = side / n("big_r")
    head = side / n("crank_len") / abs(math.sin(math.radians(n("crank_down - coupler_down"))))   # along the coupler
    # the rocker's pivot takes the stop's push and the head's; two plates hold it
    pivot, bend = on_low + head, (on_low + head) * (drop - t)
    # the crank's: the run of chain that pulls, in the lane, and at the link the head (down) or the stop (folded)
    lean = math.degrees(math.asin(n("(big_r - small_r) / chain_centre")))

    def crank(run: float, link: float, way: float) -> tuple[float, float]:
        """What its hole feels: the push, and how hard that tips the shaft."""
        both_ = [(math.cos(math.radians(d)), math.sin(math.radians(d))) for d in (n("drive_angle") + run, way)]
        return tuple(math.hypot(*(chain * x * p + link * y * q for p, q in zip(*both_, strict=True)))
                     for x, y in ((1, 1), (n("lane") / 2, drop)))
    held = max((crank(lean, head, n("coupler_down + 180")), crank(-lean, on_high, n("crank_down + up_turn - 90"))),
               key=lambda f: f[1])
    turning = 2 * side * SMALL / BIG                         # in-lb in the cross shaft, all of it at the gear
    out = [
        Load("lower stop, its bolts", f"{push}, {on_low:.0f} lb a side", screw_pull(
            on_low * drop, on_low, STOP_DEEP - STOP_IN, len(STOP_BOLTS)), YIELD["screw"]),
        Load("lower stop, the two plates under it", f"{push}, {on_low:.0f} lb a side", hub(on_low * drop, 0.45, t, 2),
             aluminium),
        Load("upper stop, its bolts", f"{push}, {on_high:.0f} lb a side", screw_pull(
            on_high * drop, on_high, STOP_DEEP - STOP_IN, len(STOP_BOLTS)), YIELD["screw"]),
        Load("rocker's pivot shaft", f"{push}, {pivot:.0f} lb", hex_bending(bend, bore=0.201), stiff),
        Load("rocker's pivot, its hole in tower and pad", f"{push}, {pivot:.0f} lb", tipped(bend, pivot, 0.5, 2 * t),
             aluminium),
        Load("crank's pivot, its hole in the tower", f"{push}, chain {chain:.0f} lb",
             tipped(held[1], held[0], 0.5, t), aluminium),
        Load("chain", push, chain, CHAIN["#25"], "lb"),
        Load("cross shaft", f"{push}, {turning:.0f} in-lb", together(hex_bending(chain * n("lane") / 2),
                                                                      hex_twist(turning)), stiff),
        Load("36T gears", f"{push}, one tooth takes it all", gear_tooth(turning, 36), stiff,
             guess="that they are 7075-T6"),
        Load("roller motor's 12T belt", f"motor at {ROLLER_AMPS} A", intake.torque("Kraken X44", 1, 1, ROLLER_AMPS),
             BELT_TAKES, "in-lb", "the belt's rating: another project's reading, not checked"),
    ]
    span, hit = 2 * n("side_in"), f"a hit of {HIT} lb in the middle of the front"
    guess = f"the hit, {HIT} lb, about twice a robot's weight"
    if k.v["bar"]:
        out += [Load("front bar", hit, tube_bending(HIT * span / 4, 1, 2), aluminium, guess=guess)]
    else:
        out += [Load("front roller's shaft", hit, hex_bending(HIT * span / 4), stiff, guess=guess)]
    out += [Load("head sides, the pivots' hex holes", hit, tipped(
        HIT / 4 * (n("gap") + t / 2), HIT / 4, 0.5, t), clear, guess=guess + ", shared by the four pivots")]
    return out


def room(k: Kit):
    """What the chassis already put there, and the piece waiting on the floor. Only to check against."""
    made = []

    def box(name, x, y, z):
        k.box(name, x, y, z, ROOM)
        made.append(name)

    pad = ("bumper_bottom", "bumper_top")
    box("Front bumper", ("frame_front", "bumper_out"), ("-(frame_side + bumper)", "frame_side + bumper"), pad)
    box("Front rail", ("frame_front - 1 in", "frame_front"),
        ("-(frame_side - module_in - 0.02 in)", "frame_side - module_in - 0.02 in"),
        ("frame_bottom", "frame_bottom + 2 in"))
    box("Floor", ("-20 in", "frame_front + out_limit + 16 in"), ("-20 in", "20 in"), ("-0.25 in", "0 in"))
    for side, _, (y0, y1) in both(("frame_side - module_in", "frame_side")):
        box(f"Front module {side}", ("frame_front - module_in", "frame_front"), (y0, y1), ("module_low", "module_top"))
        size = kit.BLOCK["size"] + 0.01                  # where SDS's corner block goes
        k.box("Room for a block", (f"frame_front - {size} in", "frame_front + 0.01 in"),
              (off(y1, -1, size), off(y1, 1, 0.01)) if side == "left" else (off(y0, -1, 0.01), off(y0, 1, size)),
              ("frame_bottom - 0.01 in", "frame_bottom + 2.01 in"), ROOM)
        k.add("solid.combine", target=f"Front module {side}", tools=["Room for a block"], operation="cut")
    for side, _, y in both(("tower_out + heads", "tower_out + heads + bumper")):
        box(f"Side bumper {side}", ("-frame_front", "frame_front"), y, pad)
    for side, s, y in both(("frame_side - 1 in", "frame_side")):
        rail = f"Side rail {side}"
        box(rail, ("-(frame_front - rail_short / 2)", "frame_front - module_in - 0.02 in"), y,
            ("frame_bottom", "frame_bottom + 2 in"))
        for x, z in FOOT:                                # and a hole in the inner wall to put the nut on
            inner = ("frame_side - 1 in", "frame_side - 0.125 in")
            for (a, b), d in ((y, "0.201 in"), (inner if s > 0 else (f"-({inner[1]})", f"-({inner[0]})"), "0.49 in")):
                k.add("solid.cylinder", base=[f"{x} in", f"({a}) - 0.01 in", f"{z} in"], axis="Y",
                      height=f"({b}) - ({a}) + 0.02 in", diameter=d, operation="cut", targets=[rail])
    k.at = {**k.v}
    made += over_bumper.piece(k, "Waiting piece")
    for part in made:
        k.add("component.move_bodies", bodies=[part], component="Room")
    k.add("component.metadata.set", component="Room", bom_type="reference")
    k.add("appearance.assign", bodies=[m for m in made if m != "Waiting piece"], color=ROOM, opacity=0.25)


# ------------------------------------------------------------------------------------------------------- making files
def draw(sizes: dict[str, float]) -> list[tuple[str, dict]]:
    return build(sizes=sizes).todo


def fit(design: Path, out: Path, lib: Path, change: dict[str, str] | None = None) -> Kit:
    return kit.fit(build, design, out, lib, {**(change or {}), **REST}, SET_UP)


def lasers(k: Kit, design: Path, folder: Path) -> dict[str, Path]:
    return kit.lasers(k, design, folder, REST)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="bumper_intake", description="A real 4-bar intake from a rough one")
    p.add_argument("what", choices=["build"])
    p.add_argument("--game", required=True, help="its pack, such as those with an over_bumper.yaml")
    p.add_argument("--out", type=Path, help="a folder; default .cache/intake/<game>")
    p.add_argument("--pockets", nargs="*", metavar="SETTING=SIZE", help="lighter towers, in a folder of its own")
    a = p.parse_args(argv)
    out = a.out or Path(".cache/intake") / (a.game if a.pockets is None else f"{a.game}_pockets")
    with start.settings(a.pockets):
        k = start.make(sys.modules[__name__], "bumper_intake", out, Path(".cache/intake/lib"), rough(a.game))
    print("".join(f"{n}\n" for n in k.notes if "pocket" in n), end="")
    print("\n".join(f"FIX: {b}" for b in k.problems) or "nothing to fix")
    print(f"{len(k.items)} bought parts placed; {out / 'bumper_intake.sc'}, laser/ and parts.csv")
    return 1 if k.problems else 0


if __name__ == "__main__":
    sys.exit(main())
