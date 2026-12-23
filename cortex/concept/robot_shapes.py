"""Shapes robot files share, so robots are compared on the same frame, bumpers and wheels. The rest here is for the two
coral robots (lift_shooter.py, lift_arm.py): elevator, tray and coral. Each function draws its bodies and returns
their names. The dimensions they use (`frame_front`, `lift_x`, `mast_top`, `coral_od`, ...) are the idea file's.

`way` is an angle below level, a dimension's name or an expression: the coral lies along it, nose down.
"""
from cortex.concept.sc_design import Design, Move

FRAME, TUBE, STAGE, CARRIAGE, HOLDER, ROLLER, TRAY = ("#4b5563", "#9aa0a6", "#c3cad3", "#3f7fbf", "#d9822b", "#2f9e6e",
                                                      "#e0b84c")
CORNERS = (("front left", "", ""), ("front right", "", "-"), ("back left", "-", ""), ("back right", "-", "-"))
CARRIAGE_LOW = "frame_bottom + 1.5 in"
SEAT = "7 in"                               # how far onto a BRANCH the coral's nose is followed: its foot is 7.4 in on
CLEAR_OF_PLATES = "coral_len / 2 + 5 in"    # the coral's tail past the end of the shooter's or claw's plates

# Bodies that touch because they are meant to. They are still a collision if one goes into the other.
CONTACTS = {("Bumper front", "Reef base"): "the robot is parked with its bumpers against the reef",
            ("Coral", "Tray floor"): "the coral slides on the tray's floor"}
# Bodies made to run close to each other: the elevator's nested pieces, the arm at its pivot, and the side plates the
# coral lies between.
ELEVATOR = ("Outer ", "Stage ", "Carriage ", "Belly pan")
PIVOT = ("Pivot ", "Arm", "Hub")
PLATES = ("Shooter plate", "Claw plate")


def holder_contacts(name: str) -> dict[tuple[str, str], str]:
    why = f"the {name.lower()}'s rollers hold the coral"
    return {("Coral", "Top roller"): why, ("Coral", "Bottom roller"): why}


def on_line(spot: str, spots: dict[str, dict]) -> bool:
    """Whether the coral's straight line goes onto this spot's BRANCH. Not for one it is aimed `over`."""
    return "over" not in spots[spot]


def close(a: str, b: str) -> bool:
    """Two bodies made to run close to each other: the gap is drawn in, the same all the way, and says nothing of the
    move."""
    return (any(all(x.startswith(group) for x in (a, b)) for group in (ELEVATOR, PIVOT))
            or ("Coral" in (a, b) and any(x.startswith(PLATES) for x in (a, b))))


def box(d: Design, group: list, name: str, x, y, z, color):
    d.box(name, x, y, z, color)
    group.append(name)


def pair(d: Design, group: list, name: str, x, y, z, color):
    box(d, group, f"{name} left", x, y, z, color)
    box(d, group, f"{name} right", x, (f"-({y[1]})", f"-({y[0]})"), z, color)


def chassis(d: Design, under: bool = False) -> list[str]:
    """Frame, swerve modules, wheels and bumpers. With `under`, something comes in under the back bumper: the back rail
    is raised over it, and the robot draws its own floor. How the raised rail joins the frame isn't drawn."""
    fixed: list[str] = []
    ff, fs, rail = "frame_front", "frame_side", ("frame_bottom", "frame_bottom + 2 in")
    out, wide = f"{ff} + bumper", f"{fs} + bumper"
    pad = ("bumper_bottom", "bumper_bottom + bumper_height")

    def half(side: str) -> tuple[str, str]:                 # four rails, not joined at the corners, as ours are
        return f"-({side} - rail_short / 2)", f"{side} - rail_short / 2"

    pair(d, fixed, "Rail", half(ff), (f"{fs} - 1 in", fs), rail, FRAME)
    box(d, fixed, "Rail front", (f"{ff} - 1 in", ff), half(fs), rail, FRAME)
    back = (f"-{ff}", f"-({ff} - 1 in)")
    if under:       # over the module's own rail height, so only between the modules
        box(d, fixed, "Rail back", back, (f"-({fs} - module_in)", f"{fs} - module_in"),
            ("frame_bottom + 2.25 in", "frame_bottom + 4.25 in"), FRAME)
    else:
        box(d, fixed, "Rail back", back, half(fs), rail, FRAME)
        box(d, fixed, "Belly pan", (f"-{ff}", ff), (f"-{fs}", fs), ("frame_bottom - 0.125 in", "frame_bottom"),
            "#6b7280")
    for name, sx, sy in CORNERS:
        def ends(side: str, sign: str, far: str) -> tuple[str, str]:
            return (f"{side} - {far}", side) if not sign else (f"-{side}", f"-({side} - {far})")

        if not under:
            (x0, x1), (y0, y1) = ends(ff, sx, "pan_corner"), ends(fs, sy, "pan_corner")
            d.add("solid.box", corner=[x0, y0, "0 in"], length=f"({x1}) - ({x0})", width=f"({y1}) - ({y0})",
                  height="4 in", operation="cut", targets=["Belly pan"], name=f"Belly pan corner {name}")
        wheel, module = f"Wheel {name}", f"Module {name}"
        d.rod(wheel, (f"{sx}({ff} - wheel_in)", f"{sy}({fs} - wheel_in) - 1.125 in", "2 in"), "Y", "2.25 in", "4 in",
              "#1f2937")
        # as far as the module reaches, all of it taken as solid but the room for the rails it bolts to and its wheel
        box(d, fixed, module, ends(ff, sx, "module_in"), ends(fs, sy, "module_in"), ("module_low", "module_top"),
            "#57606f")
        end, side = name.split()
        room = [wheel, f"Rail {side}", *([] if under and end == "back" else [f"Rail {end}"])]
        d.add("solid.combine", target=module, tools=room, operation="cut", keep_tools=True, offset="0.05 in",
              name=f"{module} room")
        fixed.append(wheel)
    box(d, fixed, "Bumper front", (ff, out), (f"-({wide})", wide), pad, "#b3261e")
    box(d, fixed, "Bumper back", (f"-({out})", f"-{ff}"), (f"-({wide})", wide), pad, "#b3261e")
    pair(d, fixed, "Bumper", (f"-{ff}", ff), (fs, wide), pad, "#b3261e")
    return fixed


def elevator(d: Design) -> tuple[list[str], list[str], list[str]]:
    """Outer tubes on the frame, a middle stage, a carriage; nothing crosses the coral's path when it is down.
    The three groups move apart."""
    fixed, stage, lift = [], [], []
    tube, behind = ("lift_x - 1 in", "lift_x + 1 in"), ("lift_x - 2.25 in", "lift_x - 1.25 in")
    pair(d, fixed, "Outer tube", tube, ("7.25 in", "8.25 in"), ("frame_bottom", "mast_top"), TUBE)
    box(d, fixed, "Outer top bar", behind, ("-8.25 in", "8.25 in"), ("mast_top - 2 in", "mast_top"), TUBE)
    # the bar sits 1/4 in behind everything that slides past it, on a spacer at each end
    pair(d, fixed, "Outer spacer", ("lift_x - 1.25 in", "lift_x - 1 in"), ("7.25 in", "8.25 in"),
         ("mast_top - 2 in", "mast_top"), TUBE)
    pair(d, stage, "Stage tube", tube, ("6 in", "7 in"), ("frame_bottom + 0.25 in", "mast_top - 0.25 in"), STAGE)
    across = ("lift_x - 1 in", "lift_x + 0.75 in")
    box(d, stage, "Stage top bar", across, ("-6 in", "6 in"), ("mast_top - 1.25 in", "mast_top - 0.25 in"), STAGE)
    box(d, stage, "Stage bottom bar", across, ("-6 in", "6 in"), ("frame_bottom + 0.25 in", "frame_bottom + 1.25 in"),
        STAGE)
    low = CARRIAGE_LOW
    pair(d, lift, "Carriage block", tube, ("4.75 in", "5.75 in"), (low, f"{low} + 4 in"), CARRIAGE)
    box(d, lift, "Carriage bar", tube, ("-4.75 in", "4.75 in"), (low, f"{low} + 2 in"), CARRIAGE)
    return fixed, stage, lift


# --- on the coral's line
def spot_on(held: tuple[str, str], way: str, along: str, off: str) -> tuple[str, str]:
    """The (x, z) point `along` the coral's line from the held coral's middle, and `off` square above it."""
    return (f"({held[0]}) + ({along}) * cos({way}) + ({off}) * sin({way})",
            f"({held[1]}) - ({along}) * sin({way}) + ({off}) * cos({way})")


def slab(held: tuple[str, str], way: str, a0: str, a1: str, low: str, high: str) -> list[tuple[str, str]]:
    """The outline of a plate along the coral's line, square at its ends."""
    return [spot_on(held, way, a, o) for a, o in ((a0, low), (a1, low), (a1, high), (a0, high))]


def holder(d: Design, name: str, held: tuple[str, str], way: str, half: str) -> list[str]:
    """What holds the coral: two side plates reaching `half` each way, a roller above and below its middle."""
    side = slab(held, way, f"-({half})", half, "-(coral_od / 2 + roller_od)", "coral_od / 2 + roller_od")
    d.plate(f"{name} plate left", side, ("2.75 in", "3.25 in"), HOLDER)
    d.plate(f"{name} plate right", side, ("-3.25 in", "-2.75 in"), HOLDER)
    for roller, off in (("Top roller", "coral_od / 2 + roller_od / 2"),
                        ("Bottom roller", "-(coral_od + roller_od) / 2")):
        x, z = spot_on(held, way, "0 in", off)
        d.rod(roller, (x, "-2.75 in", z), "Y", "5.5 in", "roller_od", ROLLER)
    return [f"{name} plate left", f"{name} plate right", "Top roller", "Bottom roller"]


def coral(d: Design, name: str, middle: tuple[str, str], way: str):
    x, z = spot_on(middle, way, "-coral_len / 2", "0 in")
    d.rod(name, (x, "0 in", z), (f"cos({way})", "0", f"-sin({way})"), "coral_len", "coral_od", "#f4f4f5",
          bore="coral_id")


def _upright(held: tuple[str, str], x: str, off: str) -> tuple[str, str]:
    """The (x, z) point `off` square above the loading line, from the point of the line at `x`."""
    return (f"({x}) + ({off}) * sin(tilt)",
            f"({held[1]}) + (({held[0]}) - ({x})) * tan(tilt) + ({off}) * cos(tilt)")


def tray(d: Design, held: tuple[str, str]) -> list[str]:
    """A tray at the back, on the line of the coral as `held` for loading, ending short of the elevator."""
    back, end, under = "tray_back", "lift_x - 3.5 in", "-coral_od / 2"

    def side(low: str, high: str) -> list[tuple[str, str]]:
        return [_upright(held, x, o) for x, o in ((back, low), (end, low), (end, high), (back, high))]

    d.plate("Tray floor", side(f"{under} - 0.25 in", under), ("-3 in", "3 in"), TRAY)
    wall = side(f"{under} - 0.25 in", "0 in")
    d.plate("Tray wall left", wall, ("3 in", "3.25 in"), TRAY)
    d.plate("Tray wall right", wall, ("-3.25 in", "-3 in"), TRAY)
    out = ["Tray floor", "Tray wall left", "Tray wall right"]
    leg = f"(({back}) + ({end})) / 2 - 1 in"
    pair(d, out, "Tray leg", (f"{leg} - 0.5 in", f"{leg} + 0.5 in"), ("3.25 in", "4.25 in"),
         ("frame_bottom", f"{_upright(held, leg, '0 in')[1]} - 1 in"), FRAME)
    return out


# --- moves both robots make
def shots(targets: list[str], over: set[str], at, back: dict[str, list]) -> list[Move]:
    """The coral's straight line out at each target, and the way back down with the coral left on the BRANCH."""
    out = []
    for s in targets:
        skip = {("Coral part", "Reef"): "how the coral turns and drops onto this branch is for a prototype"}
        out.append(Move(f"coral out at {s}", [at(s), at(s, f"{s}_shot")], skip if s in over else {}))
    return out + [Move(f"{s} back down, coral left on it", back[s], left=s) for s in targets if s not in over]
