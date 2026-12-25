"""Robot (2024): a tray on a turntable, so the top can point anywhere whichever way the robot drives. It loads from the
SOURCE: the tray tilts up in line with the chute and the ring slides straight in. The ring goes out the way it came, at
the SPEAKER, or with the tray tilted past straight up, into the AMP behind. Folded, it goes under the STAGE. See
side_view.py for what a robot file has, note_shapes.py for how the tray is aimed.

The side view is drawn with the tray pointing forward. The turn is checked by moves of its own.
"""
from itertools import combinations

from cortex.concept import note_field, note_shapes
from cortex.concept import robot_shapes as shapes
from cortex.concept.note_shapes import FOLLOWS, ROLLER_CONTACTS, close  # noqa: F401
from cortex.concept.sc_design import Design, Move, pick

FIELD = note_field
TITLE = "Turntable"
MOVING, PICKS = "turntable and tilting tray", "source"
PROTOTYPE = [
    ("The tray under a copy of the source's chute",
     "Does a ring that slides down the chute stop in the tray, at the same place each time? How far off can the robot "
     "park, to the side and away from the wall?"),
    ("The tray, tilted and turned quickly with a ring in it",
     "Do the feed rollers hold the ring still and clear of the shooter rollers?"),
    ("The tray's tip at the amp: the shooter rollers turned slowly, at the drawn angle and height",
     "Does the ring keep rising after the rollers let go, tip in and stay? Which roller speed and distance work?"),
    ("The shooter on the turntable's real bearing, at the angles for the speaker's base and the podium",
     "Which roller speeds score from each place? How much does play in the bearing move the shot?")]
HINGE = ("hinge_x", "hinge_z")
OUT = "(shooter_r + chord)"                 # the rollers let go when the back of the ring's foam passes them


def formulas(d: Design, spots: dict[str, dict]):
    note_shapes.chord(d)
    d.parameter("hold_angle", "folded", "worked out: the tray folded for driving", "deg")
    for s in spots:
        if s != "hold":
            note_shapes.aim(d, s, HINGE, "ring_off", OUT if "speed" in spots[s] else "")
            d.keep(f"{s}_angle", "0 deg", "150 deg", f"The tray can't point at the {s}")
    d.parameter("source_off", "chute - source_angle", "worked out: the chute's slope less the tray's", "deg")
    d.keep("source_off", "-3 deg", "3 deg", "The tray isn't in line with the source's chute: move the hinge")
    d.parameter("amp_in", note_shapes.into_amp("hinge_x", "ring_off"),
                "worked out: how far along the tray the ring is when its front reaches the back of the amp")


def sketch(d: Design, spots: dict[str, dict]):
    at = d.at
    here = (at["hinge_x"], at["hinge_z"], at["ring_off"])
    ahead = note_shapes.on_tray(HINGE, "folded", "20 in", "ring_off")
    lines = {"hold": (*HINGE, "ring_off", *ahead, "0 in", "held_r + note_od / 2",
                      (*here, here[0] + 20, here[1] + 3, 17))}
    for s in spots:
        if s != "hold":
            lines[s] = (*HINGE, "ring_off", f"{s}_x", f"{s}_z", f"{s}_drop", "held_r + note_od / 2",
                        (*here, at[f"{s}_x"], at[f"{s}_z"] + (6 if "speed" in spots[s] else 0), 17))
    note_shapes.side(d, lines)


def parts(d: Design, spots: dict[str, dict]):
    fixed = shapes.chassis(d)
    d.rod("Turntable base", ("0 in", "0 in", "frame_bottom"), "Z", "table_z - 0.1 in - frame_bottom", "table_od",
          shapes.FRAME, bore="table_od - 1.5 in")
    fixed.append("Turntable base")
    d.rod("Table", ("0 in", "0 in", "table_z"), "Z", "0.25 in", "table_od", shapes.STAGE)
    table = ["Table"]
    shapes.pair(d, table, "Hinge post", ("hinge_x - 0.75 in", "hinge_x + 0.75 in"), ("7.6 in", "8.1 in"),
                ("table_z + 0.25 in", "hinge_z + 0.75 in"), shapes.FRAME)
    low, high = "ring_off - note_thick / 2", "ring_off + note_thick / 2"
    tip = "shooter_r + 1.25 in"
    outline = [("-0.8 in", "-0.8 in"), ("6 in", "-0.8 in"), (tip, f"{low} - 1.6 in"), (tip, f"{high} + 1.6 in"),
               ("5 in", f"{high} + 0.5 in"), ("-0.8 in", f"{high} + 0.5 in")]
    tray = note_shapes.tray(d, "ring_off", outline)
    under = f"{low} - ride"
    d.box("Tray floor", ("1 in", "feed_r - 1.5 in"), ("-7 in", "7 in"), (f"{under} - 0.125 in", under), shapes.TRAY)
    d.part("Robot", fixed, ground=True)
    d.part("Table part", table)
    d.part("Tray part", [*tray, "Tray floor"])
    # The turntable's joint first: it is made at 0, and without it the tray's would move the loose table instead. Then
    # the outermost, made while everything is still where it was drawn.
    up = {"point": [0, 0, 0], "z": [0, 0, 1], "x": [1, 0, 0]}
    d.add("joint.create", type="revolute", name="Turn", flip=True, angle=0, value="turned", quiet=True,
          a={"occurrence": "Robot", **up}, b={"occurrence": "Table part", **up})
    note_shapes.put_ring(d, "Tray part", ["held_r", "ring_off", "0 deg"])
    d.loose("Tray", "Table part", "Tray part", [*HINGE, pick([f"{s}_angle" for s in spots])])


# --- moves (moves.py checks them)
_TRAY = {"Turn": "shooter_r + 4 in", "Tray:0": 1, "Tray:1": 1, "Tray:2": "shooter_r + wheel_od + 3 in"}
DRIVES = {"Robot": {}, "Table part": {"Turn": "table_od / 2 + 1 in"}, "Tray part": _TRAY,
          "Ring part": {**_TRAY, "Ring:0": 1, "Ring:1": 1, "Ring:2": "note_od / 2"}}
CONTACTS = {**ROLLER_CONTACTS, **note_shapes.PARKED, ("Ring", "Tray floor"): "the ring slides on the tray's floor",
            ("Ring", "Chute floor"): "the ring slides down the chute",
            ("Table", "Turntable base"): "the table turns on it: a bearing goes there"}
HELD = ("held_r", "ring_off", "0 deg")


def at(spot: str, ring: tuple[str, str, str] = HELD, turn: str = "0 deg") -> dict[str, str]:
    """The tray at a spot, the ring's middle along and off the tray, the turntable turned."""
    return dict(zip(("Turn", "Tray:0", "Tray:1", "Tray:2", "Ring:0", "Ring:1", "Ring:2"),
                    (turn, *HINGE, f"{spot}_angle", *ring), strict=True))


def _down_the_chute() -> list[tuple[str, str, str]]:
    """The ring's middle as the tilted tray sees it: down the chute, through the opening, into the tray."""
    mouth = "sqrt((source_x - hinge_x) * (source_x - hinge_x) + (source_z - hinge_z) * (source_z - hinge_z) - " \
            "ring_off * ring_off)"
    return [(f"{mouth} + 14 in * cos(source_off)", "ring_off + 14 in * sin(source_off)", "source_off"),
            (mouth, "ring_off", "source_off / 2"), (f"{mouth} - note_od / 2 - 1 in", "ring_off", "0 deg"), HELD]


def moves(names: list[str], over: set[str]) -> list[Move]:
    out = [Move("ring in", [at("source", p) for p in _down_the_chute()], place="source")]
    for a, b in combinations(names, 2):
        out.append(Move(f"{a} to {b}", [at(a), at(b)], place=b))
    for s in names:
        # with the tray up at the source or the amp the top is too close to the wall to turn; it folds first
        if s not in ("source", "amp"):
            out.append(Move(f"all the way round, {'folded' if s == 'hold' else f'aimed from the {s}'}",
                            [at(s), at(s, turn="180 deg"), at(s, turn="360 deg")], place=s))
    for s in names[1:]:
        if s != "source":
            way = ([("amp_in", "ring_off", "0 deg")] if s == "amp" else
                   [(OUT, "ring_off", "0 deg"), *note_shapes.flight(s, OUT, "ring_off")])
            out.append(Move(f"ring out at {s}", [at(s), *(at(s, p) for p in way)], place=s))
    return out


def film(spot: str) -> list[str]:
    """The moves an animation is made of; "-": backwards."""
    start = ["ring in", "-hold to source"]
    if spot == "source":
        return start
    turn = ["all the way round, folded"] if spot == "podium" else []
    return [*start, *turn, f"hold to {spot}", f"ring out at {spot}"]
