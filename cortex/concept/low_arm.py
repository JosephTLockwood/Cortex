"""Robot (2024, the lead's idea): as low as it can be, one joint. The ring comes in under the back bumper onto a sloped
floor, and an arm lies flat on top of it: floor and arm are the magazine. The arm hinges at the intake side. Lifted
partway it shoots over the front at the SPEAKER; past straight up its tip is over the intake for the AMP. The same
rollers do both. See side_view.py for what a robot file has, note_shapes.py for how the arm is aimed.
"""
from itertools import combinations

from cortex.concept import note_field, note_shapes
from cortex.concept import robot_shapes as shapes
from cortex.concept.note_shapes import FOLLOWS, INTAKE_CONTACTS, ROLLER_CONTACTS, close  # noqa: F401
from cortex.concept.sc_design import Design, Move, pick

FIELD = note_field
TITLE = "Low arm (the lead's idea)"
MOVING, PICKS = "the arm", "floor, under the back bumper"
PROTOTYPE = [
    note_field.UNDER,
    ("The floor and the arm above it, as the magazine",
     "Does the ring slide on into the arm's rollers and stop at the same place each time? Does it stay there, clear of "
     "the shooter rollers, while the arm lifts?"),
    ("The arm's tip at the amp: the shooter rollers turned slowly, at the drawn angle and height",
     "Does the ring keep rising after the rollers let go, tip in and stay? Which roller speed, angle and distance from "
     "the wall work? If none does, what has to push it the rest of the way?"),
    ("The same tip as a shooter, at the angles for the speaker's base and the podium",
     "Which roller speeds score from each place, and how much can the angle be off? Can the same rollers do this and "
     "the slow amp shot?"),
    note_field.LOW_FLOOR]
HINGE = ("hinge_x", "hinge_z")
OUT = "(shooter_r + chord)"                 # the rollers let go when the back of the ring's foam passes them


def formulas(d: Design, spots: dict[str, dict]):
    note_shapes.chord(d)
    d.parameter("hinge_z", f"{note_shapes.ramp_z('hinge_x')} - ring_off / cos(ramp)",
                "worked out: so that the arm, down, lies on the ring")
    d.parameter("hold_angle", "ramp", "worked out: the arm lies along the floor", "deg")
    for s in spots:
        if s != "hold":
            note_shapes.aim(d, s, HINGE, "ring_off", OUT if "speed" in spots[s] else "")
            d.keep(f"{s}_angle", "ramp", "150 deg", f"The arm can't point at the {s}")
    d.parameter("amp_in", note_shapes.into_amp("hinge_x", "ring_off"),
                "worked out: how far along the arm the ring is when its front reaches the back of the amp")


def sketch(d: Design, spots: dict[str, dict]):
    at = d.at
    here = (at["hinge_x"], 3.5, at["ring_off"])
    ahead = note_shapes.on_tray(HINGE, "ramp", "20 in", "ring_off")
    lines = {"hold": (*HINGE, "ring_off", *ahead, "0 in", "held_r + note_od / 2", (*here, here[0] + 20, 4, 17))}
    for s in spots:
        if s != "hold":
            lines[s] = (*HINGE, "ring_off", f"{s}_x", f"{s}_z", f"{s}_drop", "held_r + note_od / 2",
                        (*here, at[f"{s}_x"], at[f"{s}_z"] + (6 if "speed" in spots[s] else 0), 17))
    note_shapes.side(d, lines)


def parts(d: Design, spots: dict[str, dict]):
    fixed = shapes.chassis(d, under=True)
    fixed += note_shapes.intake(d, "hinge_x + (feed_r - 1.4 in) * cos(ramp)")
    # what the hinge turns in, on the floor rails' height
    shapes.pair(d, fixed, "Hinge post", ("hinge_x - 0.75 in", "hinge_x + 0.75 in"), ("7.6 in", "8.1 in"),
                ("frame_bottom", "hinge_z + 0.75 in"), shapes.FRAME)
    low, high = "ring_off - note_thick / 2", "ring_off + note_thick / 2"
    tip = "shooter_r + 1.5 in"
    outline = [("-0.8 in", "-0.8 in"), ("6 in", f"{low} - 0.4 in"), (tip, f"{low} - 1.6 in"),
               (tip, f"{high} + 1.6 in"), ("5 in", "0.9 in"), ("-0.8 in", "0.8 in")]
    arm = note_shapes.tray(d, "ring_off", outline)
    d.part("Robot", fixed, ground=True)
    d.part("Arm part", arm)
    note_shapes.put_ring(d, "Arm part", ["held_r", "ring_off", "0 deg"])     # first: made while the arm is at 0
    d.loose("Arm", "Robot", "Arm part", [*HINGE, pick([f"{s}_angle" for s in spots])])


# --- moves (moves.py checks them)
_ARM = {"Arm:0": 1, "Arm:1": 1, "Arm:2": "shooter_r + wheel_od + 2 in"}
DRIVES = {"Robot": {}, "Arm part": _ARM,
          "Ring part": {**_ARM, "Ring:0": 1, "Ring:1": 1, "Ring:2": "note_od / 2"}}
CONTACTS = {**INTAKE_CONTACTS, **ROLLER_CONTACTS, **note_shapes.PARKED}


def at(spot: str, ring: tuple[str, str, str] = ("held_r", "ring_off", "0 deg")) -> dict[str, str]:
    """The arm at a spot, the ring's middle along and off the arm."""
    return dict(zip(("Arm:0", "Arm:1", "Arm:2", "Ring:0", "Ring:1", "Ring:2"), (*HINGE, f"{spot}_angle", *ring),
                    strict=True))


def _on_arm(x: str, z: str, turn: str) -> tuple[str, str, str]:
    """A place in the robot as the arm sees it when it is down."""
    dx, dz = f"(({x}) - hinge_x)", f"(({z}) - hinge_z)"
    return (f"{dx} * cos(ramp) + {dz} * sin(ramp)", f"{dz} * cos(ramp) - {dx} * sin(ramp)", f"{turn} - ramp")


def moves(names: list[str], over: set[str]) -> list[Move]:
    held = note_shapes.on_tray(HINGE, "ramp", "held_r", "ring_off")
    out = [Move("ring in", [at("hold", _on_arm(*p)) for p in note_shapes.ring_in(held)])]
    for a, b in combinations(names, 2):
        # from one place to the next the arm goes with the robot driving, away from both; it is checked at the second
        out.append(Move(f"{a} to {b}", [at(a), at(b)], place=b))
    for s in names[1:]:
        way = ([("amp_in", "ring_off", "0 deg")] if s == "amp" else
               [(OUT, "ring_off", "0 deg"), *note_shapes.flight(s, OUT, "ring_off")])
        out.append(Move(f"ring out at {s}", [at(s), *(at(s, p) for p in way)], place=s))
    return out
