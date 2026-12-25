"""Robot: only a frame and an intake over the front bumper that slides out and in on two sloped rails, to put beside the
folding one (`over_bumper.py`). Two rollers and a front bar ride on the rails; a shaft across the robot drives a rack on
each rail, so both sides move together. No game is named here. See side_view.py for what a robot file has.

Drawn with the intake down. `<spot>_back` is how far it has slid back up the rails. `slope` is how steep they are: the
first roller has to pass over the bumper's top corner, and that is what decides it.

KNOWN FAULT, for the team to decide: the drive shaft is in the piece's way. It crosses the whole robot 10.4 in up and
8.7 in ahead of the middle, just where a 5.9 in ball comes over the bumper: about 1.0 cu in of the ball goes into it on
the last 4 % of "piece in", after the last roller has let go. The ball can't drop in front of it either: only 4.1 in is
free between the shaft and the frame's front. It is left as a hit, not hidden.
"""

from cortex.concept import over_bumper as fold
from cortex.concept import robot_shapes as shapes
from cortex.concept.sc_design import SIDE, Design, Move, pick
from cortex.concept.side_view import face_ends

FIELD = fold.FIELD
TITLE = "sliding intake over the bumper"
FOLLOWS = "Slide rail left", face_ends(":bottom", ":top")
WELDED = [(f"Bar arm {s}", other) for s in ("left", "right") for other in (f"Side {s}", "Front bar")]
RAIL_Y, ARM_Y = "(frame_side - 0.75 in)", "(frame_side - 1.875 in)"


def along(back: str) -> tuple[str, str]:
    """A place on the rails' line, this far up from its front end with the intake down."""
    return f"rail_x - ({back}) * cos(slope)", f"rail_z + ({back}) * sin(slope)"


def formulas(d: Design, spots: dict[str, dict]):
    for name, x, z in (("tail", *along("rail_len")), ("m", "r1_x + belt_reach * cos(motor_way)",
                                                      "r1_z + belt_reach * sin(motor_way)")):
        d.parameter(f"{name}_x", x, "worked out")
        d.parameter(f"{name}_z", z, "worked out")
    d.parameter("over", "(r1_z - bumper_top) * cos(slope) + (r1_x - bumper_out) * sin(slope) - roller_od / 2",
                "worked out: between the first roller and the bumper's top corner as it passes")
    d.keep("over", "0.125 in", "20 in", "The first roller hits the bumper on its way in: make the slope steeper")
    d.keep("block_far", "block_near + 2 in", "rail_len - 0.5 in", "The rails leave their back blocks: make them longer")
    fold.way_in(d)
    for s in spots:
        d.keep(f"{s}_back", "0 in", "block_near - 0.5 in", f"The rails leave their front blocks at {s}: they have to "
               "reach further forward, or slide less")


def sketch(d: Design, spots: dict[str, dict]):
    d.add("sketch.create", plane=SIDE, name="Side")
    for s in spots:
        d.add("sketch.line", points=[list(along(f"{s}_back")), list(along(f"{s}_back + rail_len"))], ids=[s])
    d.add("sketch.finish")


def parts(d: Design, spots: dict[str, dict]):
    fixed, head = shapes.chassis(d), []
    front, far = along("block_near"), along("block_far")
    outline = [("-2 in", "bumper_top + 0.05 in"), ("frame_front - 0.1 in", "bumper_top + 0.05 in"),
               ("frame_front - 0.1 in", f"{front[1]} + 0.8 in"), (f"{far[0]} + 0.6 in", f"{far[1]} + 0.9 in"),
               (f"{far[0]} - 0.8 in", f"{far[1]} + 0.9 in")]
    for side, s in (("left", ""), ("right", "-")):
        y = ("frame_side", "frame_side + 0.25 in")
        d.plate(f"Tower {side}", outline, y if not s else (f"-({y[1]})", f"-({y[0]})"), shapes.FRAME)
        fixed.append(f"Tower {side}")
        d.pipe(f"Slide rail {side}", ("rail_x", "rail_z"), ("tail_x", "tail_z"), f"{s}{RAIL_Y}", "1 in", fold.LINK)
        d.pipe(f"Side {side}", ("r1_x", "r1_z"), ("r2_x", "r2_z"), f"{s}{ARM_Y}", "0.5 in", fold.HEAD)
        d.pipe(f"Bar arm {side}", ("r1_x", "r1_z"), ("bar_x", "bar_z"), f"{s}{ARM_Y}", "0.5 in", fold.HEAD)
        head += [f"Slide rail {side}", f"Side {side}", f"Bar arm {side}"]
    shaft = along("block_near + 2.5 in")
    d.rod("Drive shaft", (f"{shaft[0]} - 1.1 in * sin(slope)", "-frame_side", f"{shaft[1]} - 1.1 in * cos(slope)"), "Y",
          "2 * frame_side", "0.5 in", shapes.TUBE)
    fixed.append("Drive shaft")
    half = f"({fold.IN} - 0.875 in)"
    for n in (1, 2):
        d.rod(f"Roller {n}", (f"r{n}_x", f"-{half}", f"r{n}_z"), "Y", f"2 * {half}", "roller_od", shapes.ROLLER)
    d.rod("Motor", ("m_x", "7 in", "m_z"), "Y", "3 in", "1.73 in", "#3a3d42")
    d.box("Front bar", ("bar_x - 0.5 in", "bar_x + 0.5 in"), (f"-({fold.IN})", fold.IN),
          ("bar_z - 1 in", "bar_z + 1 in"), shapes.TUBE)
    head += ["Roller 1", "Roller 2", "Motor", "Front bar"]
    waiting = fold.piece(d, "Piece")
    d.part("Robot", fixed, ground=True)
    d.part("Waiting piece", waiting)
    d.part("Head part", head)
    back = pick([f"{s}_back" for s in spots])
    d.loose("Slide", "Robot:1", "Head part:1", [f"-({back}) * cos(slope)", f"({back}) * sin(slope)", "0 deg"])
    d.loose("Piece way", "Robot", "Waiting piece", ["0 in", "0 in", "0 deg"])


# --- moves (moves.py checks them)
DRIVES = {"Robot": {}, "Head part": {"Slide:0": 1, "Slide:1": 1, "Slide:2": "rail_len"},
          "Waiting piece": fold.PIECE_DRIVES}
CONTACTS, SQUEEZED, core = fold.PIECE_CONTACTS, fold.SQUEEZED, fold.core


def close(a: str, b: str) -> bool:
    """The rails run along the towers: that gap is drawn in, the same all the way."""
    return any(x.startswith("Slide rail ") and y.startswith("Tower ") for x, y in ((a, b), (b, a)))


def _at(spot: str) -> dict[str, str]:
    return {"Slide:0": f"-{spot}_back * cos(slope)", "Slide:1": f"{spot}_back * sin(slope)", "Slide:2": "0 deg"}


def moves(names: list[str], over: set[str]) -> list[Move]:
    """In through every position, and the piece coming in with the intake at its first one."""
    return [Move(f"{names[0]} to {names[-1]}", [{**_at(s), **fold.WAITING} for s in names]),
            *fold.piece_moves(_at(names[0]))]
