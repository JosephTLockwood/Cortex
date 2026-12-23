"""Robot: a lift with one arm whose tip goes to each target. See side_view.py for what a robot file has.

The idea file `side_view.yaml` draws it bare (roadmap S1: a mast and an arm). An idea file with a coral in it
(`lift_arm.yaml`, roadmap S3) puts the arm on the same frame, bumpers, elevator and tray as lift_shooter.py, and adds a
claw. The claw has no joint: it holds the coral at a fixed angle to the arm (`hold`), worked out so that the coral lines
up with the tray when loading. So the arm's angle alone sets the coral's angle.
"""
import math
from itertools import combinations

from cortex.concept import reef_shapes
from cortex.concept import robot_shapes as shapes
from cortex.concept.robot_shapes import CARRIAGE, CLEAR_OF_PLATES, HOLDER, SEAT, on_line
from cortex.concept.sc_design import MM, SIDE, Design, Move, pick
from cortex.concept.side_view import face_ends

FIELD = reef_shapes
TITLE = "Elevator and arm"
FOLLOWS = "Arm", face_ends(":-x", ":+x")    # the sketch line `<spot>` runs along this body, between these two end faces
WELDED = {("Hub", "Arm"), ("Hub", "Arm right")}      # drawn through each other, but one piece


def formulas(d: Design, spots: dict[str, dict]):
    """Where the joints go, worked out from the dimensions."""
    for s, spot in spots.items():
        sign = "" if spot.get("arm", "up") == "up" else "-"
        reach = f"{s}_reach"
        d.parameter(reach, f"{s}_x - pivot_x", "worked out: how far ahead of the pivot the target is")
        d.parameter(f"{s}_lift", f"{s}_z - {sign or '+'}sqrt(max(0, arm * arm - {reach} * {reach})) - pivot_low"
                    .replace("- +", "- ").replace("- -", "+ "), "worked out: how far the lift goes up")
        d.parameter(f"{s}_angle", f"{sign}acos(min(1, {reach} / arm))", "worked out: the arm above level", "deg")
        d.keep(reach, "0 in", "arm - 0.01 in",
               f"The arm can't reach {s}: lengthen arm or move pivot_x closer")
        d.keep(f"{s}_lift", "0 in", "travel",
               f"The lift can't reach {s}: it needs more travel, or a different pivot_low")
    if "coral_len" not in d.at:
        return
    load = next(iter(spots))
    d.parameter("hold", f"{load}_angle + tilt", "worked out: the held coral, below the line of the arm", "deg")
    d.parameter("feed", f"({load}_x + coral_len / 2 * cos(tilt) - tray_back) / cos(tilt)",
                "worked out: how far the coral slides in, from its nose at the tray's back end")
    for s in list(spots)[1:]:
        d.parameter(f"{s}_shot", f"stand_off + {SEAT}" if on_line(s, spots) else CLEAR_OF_PLATES,
                    "worked out: how far the coral's straight line out of the claw is checked")


def sketch(d: Design, spots: dict[str, dict]):
    """An arm line per spot, from the mast to its target. It solves on its own and does not use `formulas`."""
    at = d.at
    d.add("sketch.create", plane=SIDE, name="Side")
    d.add("sketch.line", points=[["pivot_x", "0 in"], ["pivot_x", "pivot_low + travel"]], ids=["mast"],
          construction=True)
    for s, spot in spots.items():
        x, z = at[f"{s}_x"], at[f"{s}_z"]
        rise = math.sqrt(max(0.01, at["arm"] ** 2 - (x - at["pivot_x"]) ** 2))
        # drawn where it belongs: the sketch keeps the arm on the side (up or down) it was drawn on
        px, pz = at["pivot_x"], z - rise * (1 if spot.get("arm", "up") == "up" else -1)
        d.add("sketch.line", points=[[px * MM, pz * MM], [x * MM, z * MM]], ids=[s])
        d.add("sketch.constraint.coincident", a=f"{s}.start", b="mast")
        d.dimension([s], "length", "arm")
        d.dimension(["origin", f"{s}.end"], "vertical", f"{s}_z")
        d.dimension(["origin", f"{s}.end"], "horizontal", f"{s}_x")
        d.dimension(["origin", f"{s}.start"], "vertical", name=f"{s}_drawn_pivot")
    d.add("sketch.finish")


def parts(d: Design, spots: dict[str, dict]):
    """The shapes as they sit with the lift down and the arm level, where the joints are 0."""
    if "coral_len" in d.at:
        return _full(d, spots)
    at = d.at
    d.box("Base", ("-frame_front", "frame_front"), ("-frame_front", "frame_front"), ("2 in", "5 in"), "#5b6470")
    d.box("Mast", ("pivot_x - 1 in", "pivot_x + 1 in"), ("2 in", "4 in"), ("5 in", "pivot_low + travel + 5 in"),
          "#9aa0a6")
    d.box("Carriage", ("pivot_x - 1.5 in", "pivot_x + 1.5 in"), ("0 in", "2 in"),
          ("pivot_low - 2.5 in", "pivot_low + 2.5 in"), "#3f7fbf")
    d.box("Hub", ("pivot_x - 1 in", "pivot_x + 1 in"), ("-2 in", "0 in"), ("pivot_low - 1 in", "pivot_low + 1 in"),
          "#d9822b")
    d.box("Arm", ("pivot_x", "pivot_x + arm"), ("-1.5 in", "-0.5 in"), ("pivot_low - 0.5 in", "pivot_low + 0.5 in"),
          "#d9822b")
    d.part("Robot", ["Base", "Mast"], ground=True)
    d.part("Lift", ["Carriage"])
    d.part("Arm part", ["Hub", "Arm"])
    pivot = [at["pivot_x"] * MM, 0, at["pivot_low"] * MM]
    d.slide_up("Lift height", "Robot", "Lift", pivot, pick([f"{s}_lift" for s in spots]), "travel")
    # on the faces where the hub meets the carriage, not at a point, so the joint moves with pivot_x and pivot_low
    face = {"face": pivot, "x": [1, 0, 0]}
    d.add("joint.create", type="revolute", name="Arm angle", value=pick([f"{s}_angle" for s in spots]), quiet=True,
          a={"occurrence": "Lift", **face}, b={"occurrence": "Arm part", **face})
    d.add("joint.limits", joint="Arm angle", min=-90, max=90, quiet=True)


def _full(d: Design, spots: dict[str, dict]):
    load, *_ = spots
    fixed = shapes.chassis(d)
    tubes, stage, lift = shapes.elevator(d)
    fixed += tubes + shapes.tray(d, (f"{load}_x", f"{load}_z"))
    front = ("lift_x + 1 in", "lift_x + 2 in")
    shapes.pair(d, lift, "Carriage post", front, ("3.75 in", "5.75 in"),
                (shapes.CARRIAGE_LOW, "pivot_low + 1 in"), CARRIAGE)
    shapes.pair(d, lift, "Pivot bracket", ("lift_x + 2 in", "pivot_x + 1 in"), ("3.75 in", "4.75 in"),
                ("pivot_low - 1 in", "pivot_low + 1 in"), CARRIAGE)
    for side, y in (("left", "3.65 in"), ("right", "-3.75 in")):
        d.rod(f"Pivot pin {side}", ("pivot_x", y, "pivot_low"), "Y", "0.1 in", "1 in", CARRIAGE)
        lift.append(f"Pivot pin {side}")

    # the arm: two bars either side of the coral, a round tube across them on the pivot, and the claw at their end
    arm: list[str] = []
    bar, height = ("pivot_x", "pivot_x + arm"), ("pivot_low - 0.5 in", "pivot_low + 0.5 in")
    shapes.box(d, arm, "Arm", bar, ("3.25 in", "3.5 in"), height, HOLDER)
    shapes.box(d, arm, "Arm right", bar, ("-3.5 in", "-3.25 in"), height, HOLDER)
    d.rod("Hub", ("pivot_x", "-3.65 in", "pivot_low"), "Y", "7.3 in", "2 in", HOLDER)
    held = ("pivot_x + arm", "pivot_low")
    arm += ["Hub", *shapes.holder(d, "Claw", held, "hold", "1.5 in")]
    shapes.coral(d, "Coral", held, "hold")

    d.part("Robot", fixed, ground=True)
    d.part("Stage", stage)
    d.part("Lift", lift)
    d.part("Arm part", arm)
    d.part("Coral part", ["Coral"])
    at = [d.at["pivot_x"] * MM, 0, d.at["pivot_low"] * MM]
    up = pick([f"{s}_lift" for s in spots])
    d.slide_along("Coral slide", "Arm part", "Coral part", "hold")      # first: made while the arm is still level
    d.slide_up("Stage height", "Robot", "Stage", at, f"({up}) / 2", "travel / 2")
    d.slide_up("Lift height", "Robot", "Lift", at, up, "travel")
    face = {"face": [at[0], 3.65 * MM, at[2]], "x": [1, 0, 0]}   # where the left pin's end meets the hub's
    d.add("joint.create", type="revolute", name="Arm angle", value=pick([f"{s}_angle" for s in spots]), quiet=True,
          a={"occurrence": "Lift", **face}, b={"occurrence": "Arm part", **face})
    d.add("joint.limits", joint="Arm angle", min=-90, max=90, quiet=True)


# --- moves (moves.py checks them)
# the joints that carry each part, frame first: 1 for a slide; for a turn, a length no point of the part is further from
# the pivot than (moves.py adds how far the coral has slid)
_ARM = "arm + coral_len / 2 + coral_od / 2"
DRIVES = {"Robot": {}, "Stage": {"Stage height": 1}, "Lift": {"Lift height": 1},
          "Arm part": {"Lift height": 1, "Arm angle": _ARM},
          "Coral part": {"Lift height": 1, "Arm angle": _ARM, "Coral slide": 1}}
CONTACTS = {**shapes.CONTACTS, **shapes.holder_contacts("Claw"),
            **{(x, f"Pivot {y} {side}"): "the arm turns on its pivot" for side in ("left", "right")
               for x, y in (("Hub", "pin"), ("Hub", "bracket"), ("Arm" if side == "left" else "Arm right", "pin"))}}


close = shapes.close
QUIET = ("Stage height",)          # joints not worth telling: it follows the other one


def at(spot: str, coral: str = "0 in", angle: str = "") -> dict[str, str]:
    """Where every joint is at a spot, with the coral `coral` further along its line than held; `angle`: the spot whose
    arm angle to use instead."""
    return {"Stage height": f"{spot}_lift / 2", "Lift height": f"{spot}_lift", "Arm angle": f"{angle or spot}_angle",
            "Coral slide": coral}


def left(spot: str) -> tuple[tuple[str, str], str]:
    """The middle and the angle of a coral that has gone out at a spot, for one left behind on the BRANCH."""
    way = f"(hold - {spot}_angle)"
    return shapes.spot_on((f"{spot}_x", f"{spot}_z"), way, f"{spot}_shot", "0 in"), way


def moves(names: list[str], over: set[str]) -> list[Move]:
    """To a spot the coral is let down onto (`over`), the lift goes first and the arm comes down last."""
    load, *targets = names

    def path(a: str, b: str) -> list[dict[str, str]]:
        return [at(a), at(b, angle=a), at(b)] if b in over else [at(a), at(b)]

    out = [Move("coral in", [at(load, "-feed"), at(load)])]
    out += [Move(f"{a} to {b}", path(a, b)) for a, b in combinations(names, 2)]
    return out + shapes.shots(targets, over, at, {s: path(load, s)[::-1] for s in targets})
