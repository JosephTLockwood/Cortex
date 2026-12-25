"""Robot (2025, one rule changed: any number of coral): a leaning magazine on a lift. Coral comes off the floor end
first, up a ramp over the front bumper, into one of three lanes. In a lane the coral lie on top of each other, all
leaning `tilt` nose down to the front: the way the L2 and L3 BRANCHES want them. The lift brings each place of a lane
to the ramp to fill it, and then the lowest place to a BRANCH; that lane's exit wheels roll one coral out and the next
one drops. Nothing turns a coral and nothing hands it over. See side_view.py for what a robot file has.

Everything on the ramp is placed from one line, the coral's middle on its way in: `on(x, off)` is the point of it at
`x`, `off` square above it. Coral rides on two rails a lane, not on a sheet: a blunt pipe lying on the floor would run
into a sheet's edge, but the rails pass under its round sides.
"""
from itertools import combinations
from types import SimpleNamespace

from cortex.concept import reef_shapes
from cortex.concept import robot_shapes as shapes
from cortex.concept.kit import Kit
from cortex.concept.sc_design import SIDE, Design, Move, pick
from cortex.concept.side_view import face_ends

TITLE = "Leaning magazine on a lift"
FOLLOWS = "Coral", face_ends(":bottom", ":top")         # the lowest coral of the middle lane, tail to nose
LANES = {"": "0 in", " lane left": "lane", " lane right": "-lane"}
OUT, IN, MIDDLE = "Coral", "Loaded coral", "Stored coral"
PIECES = {**{f"{OUT}{n}": "Coral part" for n in LANES}, **{f"{IN}{n}": "Loaded part" for n in LANES}}
PROTOTYPE = [
    ("The ramp over a bumper with its rails, the floating front roller and the pivot roller, one lane wide",
     "Does a coral lying on carpet come in end first? How far askew, and how far off the lane's middle, does it still "
     "straighten? Does the front roller float up as the coral tips onto the ramp and keep its grip?"),
    ("One lane of the magazine: four coral lying on each other, a spring finger at each place and one exit wheel",
     "Do the fingers let a coral in and hold it? Does the wheel roll out only the lowest one, also the last one with "
     "nothing on top, and does the next drop square?"),
    ("The exit wheel and a branch at its real angle",
     "From how far does a coral let go by the wheel still land and stay on L2 and L3?")]


# --- the field: the reef stands there only when the robot scores: with the intake down it would stand in it
def _reef(d: Design, spots: list[str]):
    with d.station("Reef", [s for s in spots if s in ("l2", "l3")]):
        d.part = lambda *a, **k: None                   # the station is the part already
        try:
            reef_shapes.parts(d, spots)
        finally:
            del d.part


FIELD = SimpleNamespace(
    PARTS=("Reef",), PIECE=OUT, PIECE_PART="Coral part", parts=_reef, leave=reef_shapes.leave,
    view=lambda spot: {"side": {"target": [130, 0, 1000], "yaw": 0, "pitch": 0, "distance": 10400, "fov": 0.25},
                       "corner": {"target": [130, 0, 900], "yaw": -0.7, "pitch": 0.35, "distance": 6600, "fov": 0.42}},
    UNCHECKED=["The spring fingers that hold the upper coral in: they aren't drawn.",
               "What a coral does once let go, and how it straightens on the way in.",
               "A coral that comes in askew or lying across.",
               "Driving, and the rest of the field.",
               "Motors, belts, chains, wiring and electronics: they aren't drawn."])


# --- places
def on(x: str, off: str = "0 in") -> tuple[str, str]:
    return f"({x}) + ({off}) * sin(tilt)", f"line_z - ({x}) * tan(tilt) + ({off}) * cos(tilt)"


def low(x: str, off: str = "0 in") -> str:
    """How high the lowest coral's line, lift down, is at x; `off` square above it."""
    return f"slot_z + (mag_x - ({x})) * tan(tilt) + ({off}) / cos(tilt)"


def strip(a: str, b: str, n0: str, n1: str) -> list[tuple[str, str]]:
    return [on(a, n0), on(b, n0), on(b, n1), on(a, n1)]


RISES = 6                                               # steps while a coral tips from the floor onto the ramp


def formulas(d: Design, spots: dict[str, dict]):
    p = d.parameter
    p("rail_off", "sqrt(coral_od * coral_od / 4 - rail_in * rail_in) + 0.05 in",
      "worked out: from the coral's middle down to its two rails")
    p("grip", "coral_od / 2 + roller_od / 2 - bite", "worked out: from the coral's middle to a roller's")
    p("line_z", "bumper_top + (coral_od / 2 + over_bumper) / cos(tilt) + bumper_out * tan(tilt)",
      "worked out: the coral's line on the ramp, at the robot's middle")
    p("pitch", "(coral_od + 0.03 in) / cos(tilt)", "worked out: from one place in a lane up to the next")
    p("slot_z", "line_z - mag_x * tan(tilt) - (rows - 1) * pitch", "worked out: the lowest place, lift down")
    p("mag_front", "mag_x + coral_len / 2 * cos(tilt) + coral_od / 2 * sin(tilt) + 0.1 in", "worked out")
    p("mag_back", "mag_x - coral_len / 2 * cos(tilt) - coral_od / 2 * sin(tilt) - 0.16 in", "worked out")
    p("lift_x", "mag_back - 2 in", "worked out: the elevator, right behind the magazine")
    p("exit_x", "mag_x + exit_along * cos(tilt) - exit_grip * sin(tilt)", "worked out: the exit wheels")
    p("exit_z", "slot_z - exit_along * sin(tilt) - exit_grip * cos(tilt)", "worked out: as above")
    p("feed_z", on("feed_x - grip * sin(tilt)", "grip")[1], "worked out: the feed roller, on top of the coral")
    p("pivot_a", "pivot_x + grip * sin(tilt)", "worked out: where on the line the pivot roller touches")
    p("pivot_z", on("pivot_a", "-grip")[1], "worked out: the ramp's pivot, a roller under the coral")
    p("r2_x", on("pivot_a + r2_along * cos(tilt)", "grip")[0], "worked out: the back roller")
    p("r2_z", on("pivot_a + r2_along * cos(tilt)", "grip")[1], "worked out: as above")
    p("foot_a", "(line_z - foot_z - rail_off * cos(tilt)) / tan(tilt)", "worked out: the rails' front end, on the line")
    p("arm_len", "sqrt((r1_x - r2_x) * (r1_x - r2_x) + (r1_z - r2_z) * (r1_z - r2_z))", "worked out: the floating arm")
    p("arm_way", "atan2(r1_z - r2_z, r1_x - r2_x)", "worked out: the floating arm at rest, above level", "deg")
    p("exit_gap", "(l3_x - mag_x) / cos(tilt) - exit_along - coral_len",
      "worked out: from the coral's nose to the branch tip when the exit wheel lets go")
    p("held", "rows * lanes", "worked out: how many coral it holds")
    for s, spot in spots.items():
        if "row" in spot:
            p(f"{s}_lift", f"(rows - {s}_row) * pitch", "worked out: that place of the lane is at the ramp")
        else:
            p(f"{s}_lift", f"{s}_z + ({s}_x - mag_x) * tan(tilt) - slot_z", "worked out: how far the lift goes up")
            p(f"{s}_shot", f"({s}_x - mag_x) / cos(tilt) - coral_len / 2 + {shapes.SEAT}",
              "worked out: how far the coral's straight line out is checked")
            d.keep(f"{s}_lift", "0 in", "travel", f"The lift can't reach {s}: it needs more travel")
    _way_in(d)
    for s in spots:
        there = _lying("wait", f"{s}_lift") if s.startswith("floor") else HELD
        for k, v in zip(("x", "z", "turn"), there.values(), strict=True):
            p(f"{s}_in_{k}", v, "worked out: the coral that comes in", "deg" if k == "turn" else None)


def _way_in(d: Design):
    """Where the middle of a coral is on its way in, its angle below level, and how far the front roller has floated up.
    First it lies on the floor; then its nose climbs the rails while its tail is on the floor; then it lies on them."""
    p, why = d.parameter, "worked out: the coral on its way in"
    p("wait_x", "frame_front + out_limit + coral_len / 2 + 0.5 in", why)
    p("wait_z", "coral_od / 2 + 0.01 in", why)
    p("wait_down", "0 deg", why, "deg")
    p("lean_len", "sqrt(coral_len * coral_len + (coral_od / 2 - rail_off) * (coral_od / 2 - rail_off))", why)
    p("lean_way", "atan2(coral_od / 2 - rail_off, coral_len)", why, "deg")
    p("rise_end", "coral_len * sin(tilt) + (coral_od / 2 - rail_off) * cos(tilt) + 0.01 in", why)
    for i in range(RISES + 1):
        w, h = f"way{i}", f"(foot_z + (rise_end - foot_z) * {i} / {RISES})"         # h: how high its nose touches
        p(f"{w}_down", f"max(0 deg, asin(({h} - 0.01 in) / lean_len) - lean_way)", why, "deg")
        p(f"{w}_x", f"(line_z - rail_off / cos(tilt) - {h}) / tan(tilt) + coral_len / 2 * cos({w}_down) "
                    f"+ rail_off * sin({w}_down)", why)
        p(f"{w}_z", f"{h} - coral_len / 2 * sin({w}_down) + rail_off * cos({w}_down)", why)
        away = f"((r2_x - {w}_x) * sin({w}_down) + (r2_z - {w}_z) * cos({w}_down))"
        p(f"{w}_float", f"max(0 deg, asin(max(-1, min(1, (grip - {away}) / arm_len))) - {w}_down - arm_way)",
          "worked out: how far the front roller floats up on this coral", "deg")
    p("top_z", "line_z - mag_x * tan(tilt)", "worked out: the middle of a coral that has just come in")
    p("top_down", "tilt", why, "deg")


HELD = {"Load way:0": "0 in", "Load way:1": "0 in", "Load way:2": "0 deg"}


def _lying(w: str, lift: str) -> dict[str, str]:
    """The loaded coral's joint for its middle at the way's point `w`. The magazine carries it, and it turns about the
    robot's middle on the floor."""
    x, turn = ("mag_x" if w == "top" else f"{w}_x"), f"(tilt - {w}_down)"
    return {"Load way:0": f"{x} - (mag_x * cos({turn}) - top_z * sin({turn}))",
            "Load way:1": f"{w}_z - {lift} - (mag_x * sin({turn}) + top_z * cos({turn}))", "Load way:2": turn}


def sketch(d: Design, spots: dict[str, dict]):
    """The lowest coral's middle line per spot. At a branch it is drawn back from the tip, not from the lift."""
    d.add("sketch.create", plane=SIDE, name="Side")
    half = "coral_len / 2 * cos(tilt)"
    for s, spot in spots.items():
        def z(x: str, s=s, spot=spot) -> str:
            return (f"{low(x)} + (rows - {s}_row) * pitch" if "row" in spot
                    else f"{s}_z + ({s}_x - ({x})) * tan(tilt)")
        ends = f"mag_x - {half}", f"mag_x + {half}"
        d.add("sketch.line", points=[[x, z(x)] for x in ends], ids=[s])
    d.add("sketch.finish")


WALLS = (("left", "1.5 * lane"), ("mid left", "0.5 * lane"), ("mid right", "-0.5 * lane"), ("right", "-1.5 * lane"))


def _rails(side: str, y: str) -> tuple[str, str]:
    """Across: the rail under a wall, reaching `rail_in` from the middle of the lane on each side of it."""
    reach = "(lane / 2 - rail_in)"
    a = f"{y} - 0.125 in" if side == "right" else f"{y} - {reach}"
    b = f"{y} + 0.125 in" if side == "left" else f"{y} + {reach}"
    return a, b


def _track(d: Design, group: list, name: str, a: str, b: str, high: str, color: str, less: str = "0 in"):
    """Four rails and the low walls on them, along the coral's line; the walls end `less` before the rails do."""
    for side, y in WALLS:
        d.plate(f"{name} rail {side}", strip(a, b, "-(rail_off + 0.25 in)", "-rail_off"), _rails(side, y), color)
        d.plate(f"{name} wall {side}", strip(a, f"{b} - {less}", "-rail_off", high),
                (f"{y} - 0.125 in", f"{y} + 0.125 in"), color)
        group += [f"{name} rail {side}", f"{name} wall {side}"]


def _roller(d: Design, group: list, name: str, x: str, z: str, od: str = "roller_od"):
    d.rod(name, (x, "-roller_half", z), "Y", "2 * roller_half", od, shapes.ROLLER)
    group.append(name)


def _coral(d: Design, name: str, row: str, y: str, less: str = ""):
    """The coral in this place of a lane, lift down; `less`: thinner all round, and no bore."""
    x, z = shapes.spot_on(("mag_x", f"slot_z + ({row} - 1) * pitch"), "tilt", "-coral_len / 2", "0 in")
    d.rod(name, (x, y, z), ("cos(tilt)", "0", "-sin(tilt)"), "coral_len", f"coral_od - 2 * {less}" if less else
          "coral_od", "#f4f4f5", bore=None if less else "coral_id")


def _lift(d: Design) -> tuple[list[str], list[str], list[str]]:
    """As robot_shapes.elevator, but narrow enough to stand between the back swerve modules."""
    fixed, stage, lift = [], [], []
    tube, across = ("lift_x - 1 in", "lift_x + 1 in"), ("lift_x - 1 in", "lift_x + 0.75 in")
    base, box, pair = "frame_bottom", shapes.box, shapes.pair
    pair(d, fixed, "Outer tube", tube, ("5 in", "6 in"), (base, "mast_top"), shapes.TUBE)
    box(d, fixed, "Outer top bar", ("lift_x - 2.25 in", "lift_x - 1.25 in"), ("-6 in", "6 in"),
        ("mast_top - 2 in", "mast_top"), shapes.TUBE)
    pair(d, stage, "Stage tube", tube, ("3.75 in", "4.75 in"), (f"{base} + 0.25 in", "mast_top - 0.25 in"),
         shapes.STAGE)
    box(d, stage, "Stage top bar", across, ("-3.75 in", "3.75 in"), ("mast_top - 1.25 in", "mast_top - 0.25 in"),
        shapes.STAGE)
    box(d, stage, "Stage bottom bar", across, ("-3.75 in", "3.75 in"), (f"{base} + 0.25 in", f"{base} + 1.25 in"),
        shapes.STAGE)
    z = shapes.CARRIAGE_LOW
    pair(d, lift, "Carriage block", tube, ("2.5 in", "3.5 in"), (z, f"{z} + 6 in"), shapes.CARRIAGE)
    box(d, lift, "Carriage bar", tube, ("-2.5 in", "2.5 in"), (z, f"{z} + 2 in"), shapes.CARRIAGE)
    pair(d, lift, "Carriage post", ("lift_x + 1 in", "mag_back"), ("2.5 in", "3.5 in"), (z, "top_z"), shapes.CARRIAGE)
    return fixed, stage, lift


def parts(d: Design, spots: dict[str, dict]):
    """Drawn with the lift and the intake down and every place full."""
    fixed = shapes.chassis(d)
    # a window in the belly pan: with the lift down, the exit wheels reach through it
    d.add("solid.box", corner=["exit_x - pan_window / 2", "-(1.5 * lane + 0.3 in)", "0 in"], length="pan_window",
          width="3 * lane + 0.6 in", height="4 in", operation="cut", targets=["Belly pan"], name="Belly pan window")
    tubes, stage, mag = _lift(d)
    fixed += tubes
    y = ("1.5 * lane + 0.94 in", "1.5 * lane + 1.19 in")
    shapes.pair(d, fixed, "Pivot tower", ("pivot_x - 1 in", "pivot_x + 1 in"), y, ("module_top + 0.1 in",
                "pivot_z + 1 in"), shapes.FRAME)
    shapes.pair(d, fixed, "Feed post", ("feed_x - 0.75 in", "feed_x + 0.75 in"), y, (shapes.CARRIAGE_LOW,
                "feed_z + 0.75 in"), shapes.FRAME)
    _track(d, fixed, "Bridge", "bridge_back", "bridge_front", "-0.9 in", shapes.TRAY)
    _roller(d, fixed, "Bridge roller", *on("bridge_roller", "-grip"))
    _roller(d, fixed, "Feed roller", "feed_x", "feed_z")

    # the magazine: four tall walls, the lowest place's rails, and a wheel for each lane under it
    x1 = "mag_x + (slot_z - mag_low - rail_off / cos(tilt)) / tan(tilt)"     # where the walls' lower edge turns level
    top = "(rows - 1) * pitch"
    for side, wy in WALLS:
        d.plate(f"Magazine wall {side}", [
            ("mag_back", low("mag_back", "-rail_off")), (x1, "mag_low"), ("mag_front", "mag_low"),
            ("mag_front", f"{low('mag_front', 'coral_od / 2')} + {top}"),
            ("mag_back", f"{low('mag_back', 'coral_od / 2')} + {top}")], (f"{wy} - 0.125 in", f"{wy} + 0.125 in"),
            shapes.HOLDER)
        rail = [(x, low(x, off)) for x, off in (("mag_back", "-(rail_off + 0.25 in)"), (f"{x1} - 0.4 in",
                "-(rail_off + 0.25 in)"), (f"{x1} - 0.4 in", "-rail_off"), ("mag_back", "-rail_off"))]
        d.plate(f"Magazine rail {side}", rail, _rails(side, wy), shapes.HOLDER)
        mag += [f"Magazine wall {side}", f"Magazine rail {side}"]
    for n, at in LANES.items():
        d.rod(f"Exit wheel{n}", ("exit_x", f"{at} - 1.2 in", "exit_z"), "Y", "2.4 in", "exit_od", shapes.ROLLER)
        mag.append(f"Exit wheel{n}")

    # the intake: the ramp turns on the pivot roller; the front roller floats on an arm round the back roller
    ramp: list[str] = []
    _track(d, ramp, "Ramp", "ramp_back", "foot_a", "-1 in", shapes.CARRIAGE, "1.5 in")
    r2 = "pivot_a + r2_along * cos(tilt)"
    for side, wy in (WALLS[0], WALLS[3]):
        d.plate(f"Roller plate {side}", strip(f"{r2} - 0.6 in", f"{r2} + 0.6 in", "-1 in", "grip + 0.5 in"),
                (f"{wy} - 0.125 in", f"{wy} + 0.125 in"), shapes.CARRIAGE)
        ramp.append(f"Roller plate {side}")
    _roller(d, ramp, "Pivot roller", "pivot_x", "pivot_z")
    _roller(d, ramp, "Back roller", "r2_x", "r2_z")
    arm: list[str] = []
    for side, sign in (("left", ""), ("right", "-")):
        d.pipe(f"Front arm {side}", ("r2_x", "r2_z"), ("r1_x", "r1_z"), f"{sign}(1.5 * lane + 0.53 in)", "0.3 in",
               shapes.CARRIAGE)
        arm.append(f"Front arm {side}")
    _roller(d, arm, "Front roller", "r1_x", "r1_z")

    stored = []
    for n, at in LANES.items():
        _coral(d, f"{OUT}{n}", "1", at)
        for row in range(2, round(d.at["rows"])):
            _coral(d, f"{MIDDLE} {row}{n}", str(row), at)
            stored.append(f"{MIDDLE} {row}{n}")
        _coral(d, f"{IN}{n}", "rows", at)
    d.part("Robot", fixed, ground=True)
    d.part("Stage", stage)
    d.part("Magazine", mag)
    d.part("Ramp part", ramp)
    d.part("Front arm part", arm)
    d.part("Coral part", [f"{OUT}{n}" for n in LANES])
    d.part("Stored part", stored)
    d.part("Loaded part", [f"{IN}{n}" for n in LANES])

    def value(what: str) -> str:
        return pick([f"{s}_{what}" for s in spots])

    # the outermost joints first: made while everything is still where it was drawn
    d.slide_along("Coral slide", "Magazine", "Coral part", "tilt")
    d.slide_along("Stored seat", "Magazine", "Stored part", "tilt")
    d.loose("Load way", "Magazine", "Loaded part", [value("in_x"), value("in_z"), value("in_turn")])
    d.slide_up("Stage height", "Robot", "Stage", [0, 0, 0], f"({value('lift')}) / 2", "travel / 2")
    d.slide_up("Lift height", "Robot", "Magazine", [0, 0, 0], value("lift"), "travel")
    Kit.hinge(d, "Float angle", "Ramp part", "Front arm part", ("r2_x", "r2_z"), "0 deg")
    Kit.hinge(d, "Fold angle", "Robot", "Ramp part", ("pivot_x", "pivot_z"), value("turn"))


# --- moves (moves.py checks them)
_LIFT, _RAMP = {"Lift height": 1}, "(foot_a - pivot_x) / cos(tilt) + 4 in"
DRIVES = {"Robot": {}, "Stage": {"Stage height": 1}, "Magazine": _LIFT, "Ramp part": {"Fold angle": _RAMP},
          "Front arm part": {"Fold angle": _RAMP, "Float angle": "arm_len + roller_od"},
          "Coral part": {**_LIFT, "Coral slide": 1}, "Stored part": {**_LIFT, "Stored seat": 1},
          "Loaded part": {**_LIFT, "Load way:0": 1, "Load way:1": 1, "Load way:2": "top_z + coral_len"}}
_SIDES = ("left", "mid left", "mid right", "right")
_ALL = [*PIECES, *(f"{MIDDLE} {row}{n}" for row in range(2, 9) for n in LANES)]
CONTACTS = {("Bumper front", "Reef base"): "the robot is parked with its bumpers against the reef",
            **{(c, f"{g} {what} {s}"): "a coral slides on its lane's rails and along its walls" for c in _ALL
               for g in ("Magazine", "Bridge", "Ramp") for what in ("rail", "wall") for s in _SIDES},
            **{(a, b): "coral lie on each other in a lane" for a, b in combinations(_ALL, 2)}}
WELDED = {(f"Roller plate {s}", f"Ramp wall {s}") for s in ("left", "right")}
SQUEEZED = {**{(f"{IN}{n}", r): "the rollers grip the coral" for n in LANES
               for r in ("Front roller", "Back roller", "Pivot roller", "Bridge roller", "Feed roller")},
            **{(f"{OUT}{n}", f"Exit wheel{n}"): "the exit wheel grips the coral" for n in LANES},
            **{(f"{IN}{n}", f"Exit wheel{n}"): "the exit wheel grips the coral" for n in LANES}}
QUIET = ("Stage height", "Stored seat")


def core(d: Design, name: str):
    """What is left of a coral's outline where soft wheels may press into it: `soft` all round."""
    body = name.removesuffix(" core")
    row = "rows" if body.startswith(IN) else "1"
    _coral(d, name, row, LANES[body.removeprefix(IN if row == "rows" else OUT)], less="soft")


def close(a: str, b: str) -> bool:
    """The elevator's nested pieces, the coral beside the back roller's plates, and its floating arm beside those."""
    if all(x.startswith(("Outer ", "Stage ", "Carriage ", "Belly pan")) for x in (a, b)):
        return True
    beside = OUT, IN, "Front arm"
    return any(x.startswith("Roller plate") for x in (a, b)) and any(x.startswith(beside) for x in (a, b))


def gone(spot: str) -> list[str]:
    return [f"{OUT}{n}" for n in LANES]


def _at(lift: str, turn: str, load: dict[str, str] | None = None, coral: str = "0 in", up: str = "0 deg"):
    return {"Lift height": lift, "Stage height": f"({lift}) / 2", "Fold angle": turn, "Float angle": up,
            "Coral slide": coral, "Stored seat": "0 in", **(load or HELD)}


def left(spot: str) -> tuple[tuple[str, str], str]:
    return shapes.spot_on(("mag_x", f"slot_z + {spot}_lift"), "tilt", f"{spot}_shot", "0 in"), "tilt"


def moves(names: list[str], over: set[str]) -> list[Move]:
    first, floors = "start", [s for s in names if s.startswith("floor")]
    targets = [s for s in names if s in ("l2", "l3")]
    down = "0 deg"
    out = [Move("intake down and up", [_at(f"{first}_lift", f"{first}_turn"), _at("full_lift", down)]),
           Move("lift from place to place, intake down",
                [_at(f"{floors[0]}_lift", down), _at(f"{floors[-1]}_lift", down)])]
    last = f"way{RISES}"
    for s in floors:
        lift = f"{s}_lift"
        way = [_at(lift, down, _lying("wait", lift)),
               *(_at(lift, down, _lying(f"way{i}", lift), up=f"way{i}_float") for i in range(RISES + 1)),
               _at(lift, down, _lying("top", lift), up=f"{last}_float")]
        empty = {} if s == floors[-1] else {
            ("Loaded part", p): "those places are still empty, or it lies on them as in the last place" for p in
            ("Coral part", "Stored part")}
        out.append(Move(f"coral in at {s}", way, empty))
    for s in targets:
        here = _at(f"{s}_lift", f"{s}_turn")
        out += [Move(f"{first} to {s}", [_at(f"{first}_lift", f"{first}_turn"), here], place=s),
                Move(f"coral out at {s}", [here, _at(f"{s}_lift", f"{s}_turn", coral=f"{s}_shot")], place=s),
                Move(f"{s} back down, coral left on it", [here, _at(f"{first}_lift", f"{first}_turn")],
                     left=s, place=s)]
    return out
