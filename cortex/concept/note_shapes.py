"""Shapes and sums the 2024 robots share (straight_through.py, low_arm.py, turntable.py): the floor a ring slides in on,
a tray that swings on a hinge with two pairs of rollers at its tip, and how such a tray is aimed.

A point "on the tray" is `along` its line from the hinge and `off` square above it. The tray and the ring are drawn at
the origin, the tray level with its hinge there, and put in place by loose joints (`Design.loose`).

Aiming: the ring's line passes the hinge `<off>` above it. For a shot the target is raised by how far gravity drops the
ring on the way, worked out in a few rounds because the way depends on the angle. The sketch finds the same line from
the raised target by itself, and test_note_robots.py flies the shot step by step.
"""
import math

from cortex.concept import robot_shapes as shapes
from cortex.concept.note_field import FACE, GRAVITY, ring, ring_ends
from cortex.concept.robot_shapes import CARRIAGE, HOLDER, ROLLER, TRAY
from cortex.concept.sc_design import MM, SIDE, Design

FOLLOWS = "Ring", ring_ends                 # the sketch line `<spot>` runs along the held ring, back edge to front edge
SIDES = ("7.25 in", "7.5 in")               # the plates either side of the 14 in ring
ROUNDS = 5
ARC = 8                                     # straight pieces a flight is checked in; the furthest off is under 0.1 in


def chord(d: Design):
    d.parameter("chord", "(note_od - note_thick) / 2", "worked out: from the ring's middle to the middle of its foam")


# --- aiming
def aim(d: Design, s: str, hinge: tuple[str, str], off: str, out: str = ""):
    """`<s>_angle`, the line past `hinge` that ends at the target (`<s>_x`, `<s>_z`). With `out`, a shot: how far along
    the ring's middle is when the rollers let go; then also `<s>_drop`, `<s>_flight` and where it lets go."""
    dx, dz = f"({s}_x - ({hinge[0]}))", f"({s}_z - ({hinge[1]}))"
    drop = "0 in"
    for i in range(ROUNDS if out else 0):
        up = f"({dz} + {drop})"
        d.parameter(f"{s}_way{i}", f"sqrt({dx} * {dx} + {up} * {up} - ({off}) * ({off})) - ({out})",
                    f"worked out: the flight's length, round {i + 1}")
        d.parameter(f"{s}_drop{i}", f"{GRAVITY} * {s}_way{i} * {s}_way{i} / (2 * {s}_speed * {s}_speed)",
                    f"worked out: how far the ring drops on it, round {i + 1}")
        drop = f"{s}_drop{i}"
    d.parameter(f"{s}_drop", drop, "worked out: how far the ring drops on the way to the target")
    far = f"sqrt({dx} * {dx} + ({dz} + {drop}) * ({dz} + {drop}))"
    d.parameter(f"{s}_angle", f"acos({dx} / {far}) - asin(({off}) / {far})", "worked out: the ring's line above level",
                "deg")
    if out:
        d.parameter(f"{s}_flight", f"{s}_way{ROUNDS - 1}", "worked out: how far the ring flies to the target")
        x, z = on_tray(hinge, f"{s}_angle", out, off)
        d.parameter(f"{s}_out_x", x, "worked out: where the ring leaves the rollers, forward")
        d.parameter(f"{s}_out_z", z, "worked out: where the ring leaves the rollers, up")


def on_tray(hinge: tuple[str, str], angle: str, along: str, off: str) -> tuple[str, str]:
    """A point on the tray as (x, z) in the robot."""
    return (f"({hinge[0]}) + ({along}) * cos({angle}) - ({off}) * sin({angle})",
            f"({hinge[1]}) + ({along}) * sin({angle}) + ({off}) * cos({angle})")


def flight(s: str, out: str, off: str, on: str = "0 deg") -> list[tuple[str, str, str]]:
    """The ring's middle on the tray, and its turn, from the rollers to half a ring past the target. It keeps the angle
    it left at. `on`: the tray's own angle, when it is not the shot's."""
    made = []
    for i in range(1, ARC + 1):
        far = f"(({s}_flight + note_od / 2 + 1 in) * {i / ARC})"
        drop = f"({GRAVITY} * {far} * {far} / (2 * {s}_speed * {s}_speed))"
        made.append((f"({out}) + {far} - {drop} * sin({s}_angle)", f"({off}) - {drop} * cos({s}_angle)", on))
    return made


# --- the side view
def side(d: Design, lines: dict[str, tuple]):
    """The ring's line per spot: (hinge x, hinge z, off, target x, target z, drop, the front edge along the line). It
    solves on its own; of the formulas it uses only the drop. `at` numbers only start it on the right side."""
    d.add("sketch.create", plane=SIDE, name="Side")
    for s, (hx, hz, off, tx, tz, drop, nose, (x, z, o, x1, z1, n)) in lines.items():
        far = math.hypot(x1 - x, z1 - z)
        a = math.atan2(z1 - z, x1 - x) - math.asin(o / far)
        foot = (x - o * math.sin(a), z + o * math.cos(a))
        length = d.at["note_od"]

        def on(r: float, foot=foot, a=a) -> list[float]:
            return [(foot[0] + r * math.cos(a)) * MM, (foot[1] + r * math.sin(a)) * MM]

        d.add("sketch.line", points=[[hx, "0 in"], [hx, hz]], ids=[f"{s}_post"], construction=True)
        d.add("sketch.line", points=[[tx, "0 in"], [tx, f"({tz}) + {drop}"]], ids=[f"{s}_target"], construction=True)
        d.add("sketch.line", points=[on(0), [x1 * MM, z1 * MM]], ids=[f"{s}_aim"], construction=True)
        d.add("sketch.line", points=[on(n - length), on(n)], ids=[s])
        d.add("sketch.constraint.coincident", a=f"{s}_aim.end", b=f"{s}_target.end")
        if o:
            d.add("sketch.line", points=[[x * MM, z * MM], on(0)], ids=[f"{s}_off"], construction=True)
            d.add("sketch.constraint.coincident", a=f"{s}_off.start", b=f"{s}_post.end")
            d.add("sketch.constraint.coincident", a=f"{s}_off.end", b=f"{s}_aim.start")
            d.add("sketch.constraint.perpendicular", a=f"{s}_off", b=f"{s}_aim")
            d.dimension([f"{s}_off"], "length", f"abs({off})")
        else:
            d.add("sketch.constraint.coincident", a=f"{s}_aim.start", b=f"{s}_post.end")
        d.add("sketch.constraint.coincident", a=f"{s}.start", b=f"{s}_aim")
        d.add("sketch.constraint.coincident", a=f"{s}.end", b=f"{s}_aim")
        d.dimension([s], "length", "note_od")
        d.dimension([f"{s}_aim.start", f"{s}.end"], "distance", nose)
    d.add("sketch.finish")


# --- the floor under the bumper
RISE = "(note_thick / 2 + ride) / cos(ramp)"        # the ring's middle straight above the floor plate it lies on


def ramp_z(x: str) -> str:
    """Up to the middle of a ring lying on the sloped floor, at `x`."""
    return f"lip_z + (({x}) - lip_x) * tan(ramp) + {RISE}"


# where the ring's line up the slope, carried on down, meets its line along the carpet
SLOPE_START = f"(lip_x - (lip_z + {RISE} - note_thick / 2) / tan(ramp))"


def ring_in(held: tuple[str, str]) -> list[tuple[str, str, str]]:
    """The ring's middle (x, z) and turn on its way in: flat on the carpet, under the bumper, its front edge up onto the
    floor plate, then up the slope to `held`. It is rigid here; a real one squeezes and bends."""
    low = "note_thick / 2"
    front = "(lip_x + 3 in)"                                # its front on the slope, its back still on the carpet
    lifted = f"asin((lip_z + {RISE} - {low}) / (2 * chord))"
    later = f"asin(({ramp_z(front)} - {low}) / (2 * chord))"
    return [("lip_x - 24 in", low, "0 deg"),
            # 2 in ahead of the plate: from nearer, the straight line up cuts the corner that a real ring rolls round
            ("lip_x - 2 in - chord", low, "0 deg"),
            (f"lip_x - chord * cos({lifted})", f"{low} + chord * sin({lifted})", lifted),
            (f"{front} - chord * cos({later})", f"{low} + chord * sin({later})", later),
            (f"{SLOPE_START} + chord * cos(ramp)", f"{low} + chord * sin(ramp)", "ramp"),
            (*held, "ramp")]


def intake(d: Design, end: str) -> list[str]:
    """The sloped floor plate up to `end`, and the roller that pulls the ring in."""
    under = "0.125 in"

    def top(x: str) -> str:
        return f"lip_z + (({x}) - lip_x) * tan(ramp)"

    d.plate("Floor plate", [("lip_x", top("lip_x")), (end, top(end)), (end, f"{top(end)} - {under}"),
                            ("lip_x", f"{top('lip_x')} - {under}")], ("-7 in", "7 in"), TRAY)
    d.rod("Intake roller", ("intake_x", "-7 in", "intake_z"), "Y", "14 in", "small_od", ROLLER)
    return ["Floor plate", "Intake roller"]


PARKED = {("Bumper front", "Speaker base base"): "the robot is parked against the speaker's base",
          ("Bumper back", "Amp below"): "the robot is parked against the amp",
          ("Bumper front", "Source below"): "the robot is parked against the source"}
INTAKE_CONTACTS = {("Ring", "Floor plate"): "the ring slides on the floor plate"}


# --- the tray that swings
def rollers(d: Design, name: str, along: str, off: str, size: str) -> list[str]:
    """One roller above and one below the ring's line, `ride` off it: SolidCraft can't work with an exact touch."""
    made = []
    for n, way in ((f"{name} top", 1), (f"{name} bottom", -1)):
        z = f"({off}) + {way} * ((note_thick + {size}) / 2 + ride)"
        d.rod(n, (along, "-7.25 in", z), "Y", "14.5 in", size, ROLLER)
        made.append(n)
    return made


def side_plates(d: Design, name: str, outline: list[tuple[str, str]]) -> list[str]:
    """The plates either side of the ring, see-through so that it shows."""
    made = [f"{name} left", f"{name} right"]
    d.plate(made[0], outline, SIDES, CARRIAGE)
    d.plate(made[1], outline, (f"-{SIDES[1]}", f"-{SIDES[0]}"), CARRIAGE)
    d.add("appearance.assign", bodies=made, color=CARRIAGE, opacity=0.35)
    return made


def tray(d: Design, off: str, outline: list[tuple[str, str]]) -> list[str]:
    """Two side plates, the hinge tube, the pair that holds the ring and the pair that throws it."""
    side_plates(d, "Tray plate", outline)
    d.rod("Hinge tube", ("0 in", "-7.25 in", "0 in"), "Y", "14.5 in", "1 in", HOLDER)
    return ["Tray plate left", "Tray plate right", "Hinge tube", *rollers(d, "Feed roller", "feed_r", off, "small_od"),
            *rollers(d, "Shooter roller", "shooter_r", off, "wheel_od")]


ROLLER_CONTACTS = {("Ring", f"{n} {w}"): "the rollers hold the ring" for n in ("Feed roller", "Shooter roller")
                   for w in ("top", "bottom")}


def close(a: str, b: str) -> bool:
    """The ring runs between the side plates all the way."""
    return "Ring" in (a, b) and any(x.startswith(("Tray plate", "Shooter plate")) for x in (a, b))


def into_amp(hinge_x: str, off: str) -> str:
    """How far along its line the ring's middle is when its front touches the back of the AMP's pocket."""
    back = f"(-({FACE}) - amp_deep + note_thick / 2 + 0.1 in)"
    return f"({back} - ({hinge_x}) + ({off}) * sin(amp_angle)) / cos(amp_angle) - chord"


def put_ring(d: Design, on: str, values: list[str]):
    ring(d)
    d.part("Ring part", ["Ring"])
    d.loose("Ring", on, "Ring part", values)


chassis = shapes.chassis
