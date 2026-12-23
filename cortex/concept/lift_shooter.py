"""Robot: an elevator carrying a fixed shooter, one roller above the coral and one below (the lead's idea for S2). No
arm and no tilting joint: the only motors are the elevator's and the rollers'. The coral comes down a tray at the back,
straight through the elevator into the shooter. See side_view.py for what a robot file has.

`tilt` is the coral's angle below level, everywhere. In a scoring spot the coral's centre line passes through the
target point (`<spot>_x`, `<spot>_z`), `<spot>_over` above it when given. That is where the coral points when it is let
go. What it does after that (how far it drops, whether it turns and stays on) is for a prototype, not this model.
"""
import math
from itertools import combinations

from cortex.concept import reef_shapes
from cortex.concept import robot_shapes as shapes
from cortex.concept.robot_shapes import CARRIAGE, CLEAR_OF_PLATES, SEAT, on_line
from cortex.concept.sc_design import MM, SIDE, Design, Move, pick
from cortex.concept.side_view import face_ends

FIELD = reef_shapes
TITLE = "Elevator and fixed shooter"
FOLLOWS = "Coral", face_ends(":bottom", ":top")     # the sketch line `<spot>` is this body's centre line, tail to nose


def _targets(spots: dict[str, dict]) -> list[str]:
    return [s for s, spot in spots.items() if "x" in spot]      # a spot with no target is the loading one: lift down


def _over(s: str, spots: dict[str, dict]) -> str:
    return f"{s}_z + {s}_over" if "over" in spots[s] else f"{s}_z"


def formulas(d: Design, spots: dict[str, dict]):
    """Where the elevator goes, worked out from the dimensions."""
    d.parameter("stage_travel", "travel / 2", "worked out: the middle stage goes half as far as the shooter")
    d.keep("tilt", "5 deg", "60 deg", "tilt is from 5 to 60 degrees")
    d.parameter("feed", "(shooter_x + coral_len / 2 * cos(tilt) - tray_back) / cos(tilt)",
                "worked out: how far the coral slides in, from its nose at the tray's back end")
    for s in spots:
        if s not in _targets(spots):
            d.parameter(f"{s}_lift", "0 in", "the elevator is all the way down to load")
            continue
        d.parameter(f"{s}_lift", f"{_over(s, spots)} + ({s}_x - shooter_x) * tan(tilt) - lift_low",
                    "worked out: how far the shooter goes up")
        d.parameter(f"{s}_gap", f"({s}_x - shooter_x) / cos(tilt) - coral_len / 2",
                    "worked out: from the coral's nose to level with the branch tip, along its line")
        d.keep(f"{s}_lift", "0 in", "travel",
               f"The elevator can't reach {s}: it needs more travel, or a different lift_low")
        d.parameter(f"{s}_shot", f"{s}_gap + {SEAT}" if on_line(s, spots) else CLEAR_OF_PLATES,
                    "worked out: how far the coral's straight line out of the shooter is checked")
        d.keep(f"{s}_gap", "0 in", "100 in", f"The coral would already be on the {s} branch: move shooter_x back")


def sketch(d: Design, spots: dict[str, dict]):
    """The coral's centre line per spot, its middle on the shooter's path, aimed at the target. It solves on its own
    and does not use `formulas`."""
    at = d.at
    t = math.radians(at["tilt"])
    x, half = at["shooter_x"], at["coral_len"] / 2
    d.add("sketch.create", plane=SIDE, name="Side")
    d.add("sketch.line", points=[["shooter_x", "lift_low"], ["shooter_x", "lift_low + travel"]], ids=["path"],
          construction=True)
    for s in spots:
        aimed = s in _targets(spots)
        far = at[f"{s}_x"] - x if aimed else at["coral_len"]
        z = at[f"{s}_z"] + at.get(f"{s}_over", 0) + far * math.tan(t) if aimed else at["lift_low"]
        d.add("sketch.line", points=[[x * MM, z * MM], [(x + far) * MM, (z - far * math.tan(t)) * MM]],
              ids=[f"{s}_aim"], construction=True)
        d.add("sketch.line", points=[[(x - half * math.cos(t)) * MM, (z + half * math.sin(t)) * MM],
                                     [(x + half * math.cos(t)) * MM, (z - half * math.sin(t)) * MM]], ids=[s])
        d.add("sketch.constraint.midpoint", point=f"{s}_aim.start", line=s)
        d.add("sketch.constraint.parallel", a=s, b=f"{s}_aim")
        d.dimension([s], "length", "coral_len")
        d.dimension(["path", f"{s}_aim"], "angle", "90 deg + tilt",
                    text_at=[(x + 3) * MM, (z + 4) * MM])
        if aimed:
            d.add("sketch.constraint.coincident", a=f"{s}_aim.start", b="path")
            d.dimension(["origin", f"{s}_aim.end"], "vertical", _over(s, spots))
            d.dimension(["origin", f"{s}_aim.end"], "horizontal", f"{s}_x")
        else:
            d.add("sketch.constraint.coincident", a=f"{s}_aim.start", b="path.start")
            d.dimension([f"{s}_aim"], "length", "coral_len")
    d.add("sketch.finish")


def parts(d: Design, spots: dict[str, dict]):
    """The shapes as they sit with the elevator down."""
    fixed = shapes.chassis(d)
    tubes, stage, lift = shapes.elevator(d)
    fixed += tubes
    low = shapes.CARRIAGE_LOW

    front = ("lift_x + 1 in", "lift_x + 2 in")
    shapes.pair(d, lift, "Carriage post", front, ("3.25 in", "5.75 in"), (low, "lift_low + 1 in"), CARRIAGE)
    shapes.pair(d, lift, "Shooter bracket", ("lift_x + 2 in", "shooter_x + 1 in"), ("3.25 in", "4.25 in"),
                ("lift_low - 1 in", "lift_low + 1 in"), CARRIAGE)

    # shooter: two tilted side plates, a roller above and below the middle of the coral, and the coral it holds
    held, way = ("shooter_x", "lift_low"), "tilt"
    lift += shapes.holder(d, "Shooter", held, way, "4.5 in")
    shapes.coral(d, "Coral", held, way)
    fixed += shapes.tray(d, held)                           # on the same line as the shooter

    d.part("Robot", fixed, ground=True)
    d.part("Stage", stage)
    d.part("Shooter", lift)
    d.part("Coral part", ["Coral"])
    at = [d.at["lift_x"] * MM, 0, d.at["lift_low"] * MM]
    height = pick([f"{s}_lift" for s in spots])
    d.slide_up("Stage height", "Robot", "Stage", at, f"({height}) / 2", "travel / 2")
    d.slide_up("Shooter height", "Robot", "Shooter", at, height, "travel")
    d.slide_along("Coral slide", "Shooter", "Coral part", way)


# --- moves (moves.py checks them)
DRIVES = {"Robot": {}, "Stage": {"Stage height": 1}, "Shooter": {"Shooter height": 1},
          "Coral part": {"Shooter height": 1, "Coral slide": 1}}
CONTACTS = {**shapes.CONTACTS, **shapes.holder_contacts("Shooter")}
close = shapes.close
QUIET = ("Stage height",)          # joints not worth telling: it follows the other one


def at(spot: str, coral: str = "0 in") -> dict[str, str]:
    """Where every joint is at a spot, with the coral `coral` further along its line than held."""
    return {"Stage height": f"{spot}_lift / 2", "Shooter height": f"{spot}_lift", "Coral slide": coral}


def left(spot: str) -> tuple[tuple[str, str], str]:
    """The middle and the angle of a coral that has gone out at a spot, for one left behind on the BRANCH."""
    return shapes.spot_on(("shooter_x", f"lift_low + {spot}_lift"), "tilt", f"{spot}_shot", "0 in"), "tilt"


def moves(names: list[str], over: set[str]) -> list[Move]:
    load, *targets = names
    out = [Move("coral in", [at(load, "-feed"), at(load)])]
    out += [Move(f"{a} to {b}", [at(a), at(b)]) for a, b in combinations(names, 2)]
    return out + shapes.shots(targets, over, at, {s: [at(s), at(load)] for s in targets})
