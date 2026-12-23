"""Robot (2024): nothing moves but rollers. The ring comes in under the back bumper, up a sloped floor, round a bend and
out of a shooter fixed at the one angle that suits a shot from against the SPEAKER's base. The same frame, floor and
intake as low_arm.py, so it could be built first and grow into that one. See side_view.py for what a robot file has.
"""
import math

from cortex.concept import note_field, note_shapes
from cortex.concept import robot_shapes as shapes
from cortex.concept.note_shapes import FOLLOWS, GRAVITY, INTAKE_CONTACTS, ROLLER_CONTACTS, close  # noqa: F401
from cortex.concept.robot_shapes import TRAY
from cortex.concept.sc_design import Design, Move, pick

FIELD = note_field
TITLE = "Straight through"
MOVING, PICKS = "nothing", "floor, under the back bumper"
PROTOTYPE = [
    note_field.UNDER,
    ("The bend from the floor up to the shooter, with its guide and rollers",
     "How tight can the bend be before a real, soft ring slows down or jams? A tighter one makes the robot lower. "
     "How much should the feed roller squeeze?"),
    ("The shooter at its fixed angle, against the speaker's base",
     "Which roller speeds put the ring in, and how far off can the robot stand and still score?"),
    note_field.LOW_FLOOR,
    ("Only if it should score in the amp: a deflector that pops out (not drawn)",
     "Can a slow shot be turned down into the amp, and stay in?")]
SHOOTER = ("shooter_x", "shooter_z")
OUT = "chord"                                       # the shooter lets go when the back of the ring's foam passes it
# The floor's line, a bend and the shooter's line make one track, and both ends of a stiff ring ride on it.
WHOLE = "(2 * asin(chord / bend))"                  # the part of the bend that takes the whole ring
TURN = "(base_angle - ramp)"


def formulas(d: Design, spots: dict[str, dict]):
    note_shapes.chord(d)
    note_shapes.aim(d, "base", SHOOTER, "0 in", OUT)
    tilt = "base_angle"
    d.parameter("meet_x", f"({note_shapes.ramp_z('0 in')} - shooter_z + shooter_x * tan({tilt})) / (tan({tilt}) - "
                "tan(ramp))", "worked out: where the floor's line and the shooter's cross")
    d.parameter("run", f"bend * tan({TURN} / 2)", "worked out: from there to either end of the bend")
    d.parameter("in_x", "meet_x - run * cos(ramp)", "worked out: where the bend starts")
    d.parameter("in_z", note_shapes.ramp_z("in_x"), "worked out: where the bend starts")
    d.parameter("out_x", f"meet_x + run * cos({tilt})", "worked out: where the bend ends")
    d.parameter("straight", f"(shooter_x - out_x) / cos({tilt})", "worked out: from the bend's end to the shooter")
    d.parameter("bend_x", "in_x - bend * sin(ramp)", "worked out: the middle of the bend")
    d.parameter("bend_z", "in_z + bend * cos(ramp)", "worked out: the middle of the bend")
    for name, v in zip(("hold_x", "hold_z", "hold_turn"), _entering("hold_bend"), strict=True):
        d.parameter(name, v, "worked out: the held ring", *(["deg"] if name == "hold_turn" else []))
    # The ring's back is still `before` the bend when it gets from the carpet to the slope's line. Its front is partway
    # round the bend by then: the bend's middle, the ring's back and its front make a triangle with three known sides.
    d.parameter("before", f"(in_x - {note_shapes.SLOPE_START}) / cos(ramp)", "worked out: from there to the bend")
    far = "(before * before + bend * bend)"
    corner = f"acos(({far} + bend * bend - 4 * chord * chord) / (2 * sqrt({far}) * bend))"
    d.parameter("both_on", f"{corner} - atan(before / bend)", "worked out: how far round the bend its front is", "deg")
    d.keep("both_on", "0 deg", "hold_bend", "The ring meets the bend too early or late: change shooter_z or hold_bend")
    d.parameter("hold_back", "hold_x - (chord + note_thick / 2) * cos(hold_turn)", "worked out: the held ring's back")
    for name, v in zip(("fed_x", "fed_z"), note_shapes.on_tray(SHOOTER, tilt, "chord - straight", "0 in"), strict=True):
        d.parameter(name, v, "worked out: the ring's middle once all of it is out of the bend")
    d.keep("base_angle", "45 deg", "75 deg", "The shot from the base is outside 45 to 75 degrees")
    d.keep("straight", "0.5 in", "20 in", "The bend doesn't end before the shooter: raise shooter_z or shrink bend")
    d.keep("bend", f"chord / sin({TURN} / 2)", "40 in", "A stiff ring doesn't fit round the bend: make bend bigger")
    d.keep("hold_back", "-frame_front", "frame_front", "The held ring would stick out of the frame: raise hold_bend")


def _bent(angle: str, out: str) -> tuple[str, str]:
    """A point `out` from the middle of the bend, seen at `angle` round it (the track is at `bend`)."""
    return f"bend_x + ({out}) * sin({angle})", f"bend_z - ({out}) * cos({angle})"


def _entering(turned: str) -> tuple[str, str, str]:
    """The ring's middle and turn with its front `turned` round the bend and its back still on the floor."""
    up = f"(bend * (1 - cos({turned})))"
    along = f"(bend * sin({turned}) - sqrt(4 * chord * chord - {up} * {up}) / 2)"
    return (*note_shapes.on_tray(("in_x", "in_z"), "ramp", along, f"{up} / 2"), f"ramp + asin({up} / (2 * chord))")


def _carpet(turned: str) -> tuple[str, str, str]:
    """The same while its back is still flat on the carpet, not yet on the slope."""
    (x, z), low = _bent(f"(ramp + {turned})", "bend"), "note_thick / 2"
    turn = f"asin(({z} - {low}) / (2 * chord))"
    return f"{x} - chord * cos({turn})", f"({z} + {low}) / 2", turn


def _leaving(left: str) -> tuple[str, str, str]:
    """The same at the other end: its front on the shooter's line, its back `left` before the end of the bend."""
    up = f"(bend * (1 - cos({left})))"
    along = f"(sqrt(4 * chord * chord - {up} * {up}) / 2 - bend * sin({left}) - straight)"
    return (*note_shapes.on_tray(SHOOTER, "base_angle", along, f"{up} / 2"), f"base_angle - asin({up} / (2 * chord))")


def sketch(d: Design, spots: dict[str, dict]):
    """The held ring is given by its two ends on the track; the shot by its aim. Numbers only start it off."""
    at = d.at
    r, up = math.radians(at["ramp"]), at["note_thick"] / 2 + at["ride"]
    lip = at["lip_z"] + up / math.cos(r)
    # the line through the held ring, from a point its own length further on
    ahead = [f"hold_{k} + 20 in * {f}(hold_turn)" for k, f in (("x", "cos"), ("z", "sin"))]
    x, z = -3.0, lip + (-3.0 - at["lip_x"]) * math.tan(r)
    note_shapes.side(d, {
        "hold": ("hold_x", "hold_z", "0 in", *ahead, "0 in", "note_od / 2", (x, z, 0, x + 20, z + 3.6, 7)),
        "base": (*SHOOTER, "0 in", "base_x", "base_z", "base_drop", "chord - straight + note_od / 2",
                 (at["shooter_x"], at["shooter_z"], 0, at["base_x"], at["base_z"] + 6, 11))})


def parts(d: Design, spots: dict[str, dict]):
    fixed = shapes.chassis(d, under=True)
    fixed += note_shapes.intake(d, "in_x")
    # the feed roller presses the held ring on the floor just before the bend; `feed_up` lets a stiff ring turn under it
    feed = note_shapes.on_tray(("in_x", "in_z"), "ramp", "-2 in", "note_thick / 2 + feed_up + small_od / 2")
    middle = f"(bend * cos({WHOLE} / 2) - (note_thick + small_od) / 2 - ride)"      # above the ring in the bend
    rods = [("Feed roller top", feed, "small_od"),
            ("Bend roller", _bent("(ramp + base_angle) / 2", middle), "small_od")]
    for end, way in (("top", ""), ("bottom", "-")):
        where = note_shapes.on_tray(SHOOTER, "base_angle", "0 in", f"{way}((note_thick + wheel_od) / 2 + ride)")
        rods.append((f"Shooter roller {end}", where, "wheel_od"))
    for name, middle, size in rods:
        d.rod(name, (middle[0], "-7.25 in", middle[1]), "Y", "14.5 in", size, shapes.ROLLER)
        fixed.append(name)
    outer = "(bend + note_thick / 2 + ride)"
    turns = [f"(ramp + {TURN} * {i / 8})" for i in range(9)]
    d.plate("Bend guide", [_bent(a, f"{outer} + 0.03 in") for a in turns]
            + [_bent(a, f"{outer} + 0.155 in") for a in reversed(turns)], ("-7.2 in", "7.2 in"), TRAY)
    fixed.append("Bend guide")
    x, z = SHOOTER
    # between the back modules and the front ones, over which it goes
    side = [("in_x - 2.3 in", "0.4 in"), ("in_x + 4 in", "0.4 in"), (f"{x} + 3 in", f"{z} - 3 in"),
            (f"{x} + 3 in", f"{z} + 0.5 in"), (f"{x} - 1 in", f"{z} + 2.6 in"), (f"{x} - 4 in", f"{z} + 1 in"),
            ("in_x - 2.3 in", "in_z + 3.5 in")]
    fixed += note_shapes.side_plates(d, "Shooter plate", side)
    d.part("Robot", fixed, ground=True)
    note_shapes.put_ring(d, "Robot", [pick(["hold_x", "fed_x"]), pick(["hold_z", "fed_z"]),
                                      pick(["hold_turn", "base_angle"])])


# --- moves (moves.py checks them)
DRIVES = {"Robot": {}, "Ring part": {"Ring:0": 1, "Ring:1": 1, "Ring:2": "note_od / 2"}}
CONTACTS = {**INTAKE_CONTACTS, **ROLLER_CONTACTS, **note_shapes.PARKED,
            ("Ring", "Bend guide"): "the ring slides round the guide", ("Ring", "Bend roller"): "it pushes the ring on"}


def at(x: str, z: str, turn: str) -> dict[str, str]:
    return {"Ring:0": x, "Ring:1": z, "Ring:2": turn}


def _flight() -> list[dict[str, str]]:
    """The ring goes straight out of the shooter, then along its arc."""
    way = [(OUT, "0 in", "0 deg"), *note_shapes.flight("base", OUT, "0 in")]
    return [at(*note_shapes.on_tray(SHOOTER, "base_angle", along, off), "base_angle") for along, off, _ in way]


def moves(names: list[str], over: set[str]) -> list[Move]:
    held, fed = at("hold_x", "hold_z", "hold_turn"), at("fed_x", "fed_z", "base_angle")
    way_in = note_shapes.ring_in(("in_x", "in_z"))[:3]      # until its front is at the floor plate
    n = 8
    into = [at(*_carpet(f"(both_on * {i / 2})")) for i in range(3)]
    into += [at(*_entering(f"(both_on + (hold_bend - both_on) * {i / 3})")) for i in range(1, 4)]
    round_it = [at(*_entering(f"(hold_bend + ({WHOLE} - hold_bend) * {i / n})")) for i in range(1, n + 1)]
    out = [at(*_leaving(f"({WHOLE} * {1 - i / n})")) for i in range(n)]
    return [Move("ring in", [*(at(*p) for p in way_in), *into]),
            Move("hold to base", [held, *round_it, *out, fed], place="base"),
            Move("ring out at base", [fed, *_flight()], place="base")]
