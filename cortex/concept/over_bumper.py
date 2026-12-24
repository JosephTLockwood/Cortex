"""Robot: only a frame and a folding 4-bar intake that reaches over the front bumper (docs/plan.md, step 8). A crank
and a rocker carry the head: one or two rollers and, if the idea has one, a ramp in front of the bumper. No game is
named here: the idea file says which piece, `ramp` (0 or 1), `rollers` (1 or 2), `tubes` (1: smooth full-width rollers,
0: wheels) and `bar` (1: a tube at the very front that takes the hits). See side_view.py for what a robot
file has.

`bumper_intake.py` is the real mechanism; it takes its sizes and `linkage` from here. Both draw the crank and the rocker
level, and the head turned so that its ramp is level, in the place it has with the crank level. The joints put them
where they belong. `<name>_u` and `<name>_w` are such drawn places, forward and up; `<name>_x` and `_z` are the real
ones with the intake down.
"""
import math
from types import SimpleNamespace

from cortex.concept import robot_shapes as shapes
from cortex.concept.kit import Kit
from cortex.concept.sc_design import MM, SIDE, Design, pick
from cortex.concept.side_view import face_ends

FIELD = SimpleNamespace(PARTS=())                    # drawn without its field
TITLE = "4-bar intake over the bumper"
# the links' outer face, the head's half width: the towers stand on the frame's outside, so all of it fits inside them
OUT, LINK_IN, IN = "frame_side - 0.5625 in", "frame_side - 0.8125 in", "frame_side - 1.5 in"
LINK, HEAD, PIECE = shapes.CARRIAGE, shapes.HOLDER, "#e08a2e"


FOLLOWS = "Coupler left", face_ends(":bottom", ":top")


Sizes = dict[str, tuple[str, str]]


def linkage() -> Sizes:
    """What the links' places make: name: (expression, what it is)."""
    return {
        "crank_len": ("sqrt((a_x - crank_x) * (a_x - crank_x) + (a_z - crank_z) * (a_z - crank_z))", "the crank"),
        "coupler_len": ("sqrt((b_x - a_x) * (b_x - a_x) + (b_z - a_z) * (b_z - a_z))", "between the head's two pivots"),
        "rocker_len": ("sqrt((b_x - rocker_x) * (b_x - rocker_x) + (b_z - rocker_z) * (b_z - rocker_z))", "the rocker"),
        "crank_down": ("atan2(a_z - crank_z, a_x - crank_x)", "the crank above level, intake down"),
        "coupler_down": ("atan2(b_z - a_z, b_x - a_x)", "from the head's crank pivot to the other, intake down"),
        "rocker_down": ("atan2(b_z - rocker_z, b_x - rocker_x)", "the rocker above level, intake down"),
        "a_u": ("crank_x + crank_len", "the head's crank pivot as drawn"), "a_w": ("crank_z", "as above")}


def pose(turn: str, s: str = "") -> Sizes:
    """Every link's angle once the crank has turned up by `turn`; `s` goes in front of the names."""
    far = f"{s}far"
    return {
        f"{s}crank": (f"crank_down + {turn}", "the crank above level"),
        f"{s}ax": (f"crank_x + crank_len * cos({s}crank)", "the head's crank pivot"),
        f"{s}az": (f"crank_z + crank_len * sin({s}crank)", "as above"),
        far: (f"sqrt((rocker_x - {s}ax) * (rocker_x - {s}ax) + (rocker_z - {s}az) * (rocker_z - {s}az))",
              "from there to the rocker's pivot"),
        f"{s}coupler": (f"atan2(rocker_z - {s}az, rocker_x - {s}ax) + acos((coupler_len * coupler_len + {far} * {far} "
                        f"- rocker_len * rocker_len) / (2 * coupler_len * {far}))",
                        "from the head's crank pivot to the other, above level"),
        f"{s}rocker": (f"atan2({s}az + coupler_len * sin({s}coupler) - rocker_z, "
                       f"{s}ax + coupler_len * cos({s}coupler) - rocker_x)", "the rocker above level"),
        f"{s}elbow": (f"{s}coupler - coupler_down - tilt - {s}crank", "the head against the crank, from as drawn")}


def drawn(name: str, x: str, z: str) -> Sizes:
    """A place on the head, given with the intake down, as it is drawn."""
    x, z = f"({x} - a_x)", f"({z} - a_z)"
    return {f"{name}_u": (f"a_u + {x} * cos(tilt) - {z} * sin(tilt)", "as drawn, forward"),
            f"{name}_w": (f"a_w + {x} * sin(tilt) + {z} * cos(tilt)", "as drawn, up")}


def head(v: dict[str, float]) -> Sizes:
    """The head's places as drawn. `v` tells which head it is."""
    out = {**drawn("b", "b_x", "b_z"), **drawn("r1", "r1_x", "r1_z"),
           **drawn("m", "r1_x + belt_reach * cos(motor_way)", "r1_z + belt_reach * sin(motor_way)")}
    if v["rollers"] > 1:
        out |= drawn("r2", "r2_x", "r2_z")
    if v["bar"]:
        out |= drawn("bar", "bar_x", "bar_z")
    return out | (drawn("foot", "foot_x", "foot_z") if v["ramp"] else {})


def formulas(d: Design, spots: dict[str, dict]):
    for name, (text, what) in {**linkage(), **head(d.at)}.items():
        d.parameter(name, text, f"worked out: {what}")
    for s in spots:
        for name, (text, what) in pose(f"{s}_turn", f"{s}_").items():
            d.parameter(name, text, f"worked out: {what}")
        d.keep(f"{s}_far", "abs(coupler_len - rocker_len)", "coupler_len + rocker_len",
               f"The links don't reach each other at {s}: move a pivot or turn the crank less")


def sketch(d: Design, spots: dict[str, dict]):
    """The head's two pivots per spot. The sketch finds the second one by itself, from the two links' lengths."""
    at = d.at
    c, o4 = (at["crank_x"], at["crank_z"]), (at["rocker_x"], at["rocker_z"])
    a0, b0 = (at["a_x"], at["a_z"]), (at["b_x"], at["b_z"])
    l1, l2, l3 = math.dist(a0, c), math.dist(a0, b0), math.dist(b0, o4)
    d.add("sketch.create", plane=SIDE, name="Side")
    for s in spots:
        way = math.atan2(a0[1] - c[1], a0[0] - c[0]) + math.radians(at[f"{s}_turn"])
        a = c[0] + l1 * math.cos(way), c[1] + l1 * math.sin(way)
        far = math.dist(a, o4)
        up = math.atan2(o4[1] - a[1], o4[0] - a[0]) + math.acos((l2 * l2 + far * far - l3 * l3) / (2 * l2 * far))
        b = a[0] + l2 * math.cos(up), a[1] + l2 * math.sin(up)
        d.add("sketch.line", points=[["crank_x", "crank_z"], [f"{s}_ax", f"{s}_az"]], ids=[f"{s}_1"], construction=True)
        d.add("sketch.line", points=[[v * MM for v in a], [v * MM for v in b]], ids=[s])
        d.add("sketch.line", points=[["rocker_x", "rocker_z"], [v * MM for v in b]], ids=[f"{s}_3"], construction=True)
        d.add("sketch.constraint.coincident", a=f"{s}_1.end", b=f"{s}.start")
        d.add("sketch.constraint.coincident", a=f"{s}_3.end", b=f"{s}.end")
        d.dimension([s], "length", "coupler_len")
        d.dimension([f"{s}_3"], "length", "rocker_len")
    d.add("sketch.finish")


def parts(d: Design, spots: dict[str, dict]):
    at = d.at
    fixed = shapes.chassis(d)
    shapes.pair(d, fixed, "Tower", ("crank_x - 4 in", "rocker_x + 1 in"), ("frame_side", "frame_side + 0.25 in"),
                ("bumper_top + 0.05 in", "crank_z + 1 in"), shapes.FRAME)
    crank, rocker, top = [], [], []
    for group, name in ((crank, "crank"), (rocker, "rocker")):
        shapes.pair(d, group, name.capitalize(), (f"{name}_x - 0.8 in", f"{name}_x + {name}_len + 0.8 in"),
                    (LINK_IN, OUT), (f"{name}_z - 0.8 in", f"{name}_z + 0.8 in"), LINK)

    def bar(name: str, a: str, b: str, y: str = "(frame_side - 1.375 in)", wide: str = "0.5 in", color: str = HEAD):
        for side, sign in (("left", ""), ("right", "-")):
            d.pipe(f"{name} {side}", (f"{a}_u", f"{a}_w"), (f"{b}_u", f"{b}_w"), f"{sign}{y}", wide, color)
            top.append(f"{name} {side}")

    bar("Coupler", "a", "b")
    bar("Front arm", "b", "r1", "(frame_side - 1.875 in)")
    rollers = ["r1", "r2"][:round(at["rollers"])]
    if "r2" in rollers:
        bar("Back arm", "a", "r2", "(frame_side - 1.875 in)")
    for n, r in enumerate(rollers, 1):
        d.rod(f"Roller {n}", (f"{r}_u", f"-({IN} - 0.875 in)", f"{r}_w"), "Y", f"2 * ({IN} - 0.875 in)",
              "roller_od", shapes.ROLLER)
        top.append(f"Roller {n}")
    d.rod("Motor", ("m_u", "7 in", "m_w"), "Y", "3 in", "1.73 in", "#3a3d42")
    top.append("Motor")
    if at["ramp"]:
        d.box("Ramp", ("foot_u - ramp_len", "foot_u"), (f"-({IN})", IN), ("foot_w - 0.125 in", "foot_w"),
              shapes.TRAY)
        top.append("Ramp")
    if at["bar"]:
        d.box("Front bar", ("bar_u - 0.5 in", "bar_u + 0.5 in"), (f"-({IN})", IN), ("bar_w - 1 in", "bar_w + 1 in"),
              shapes.TUBE)
        top.append("Front bar")
    waiting = piece(d, "Piece")
    d.part("Robot", fixed, ground=True)
    d.part("Waiting piece", waiting, ground=True)
    for name, bodies in (("Crank part", crank), ("Head part", top), ("Rocker part", rocker)):
        d.part(name, bodies)

    def value(what: str) -> str:
        return pick([f"{s}_{what}" for s in spots])

    # the outermost first: it is made while the crank is still where it was drawn
    Kit.hinge(d, "Elbow angle", "Crank part", "Head part", ("a_u", "a_w"), value("elbow"))
    Kit.hinge(d, "Crank angle", "Robot", "Crank part", ("crank_x", "crank_z"), value("crank"))
    Kit.hinge(d, "Rocker angle", "Robot", "Rocker part", ("rocker_x", "rocker_z"), value("rocker"))


def piece(d: Design, name: str, y: str = "0 in") -> list[str]:
    """The game piece on the floor, just ahead of the farthest the intake may reach. `piece_lies`: 0 a ball, 1 a ring
    flat on the floor, 2 a tube lying across."""
    x, lies = "frame_front + out_limit + 0.5 in + piece_od / 2", round(d.at["piece_lies"])
    if lies == 1:
        d.rod(name, (x, y, "0.01 in"), "Z", "piece_long", "piece_od", PIECE, bore="piece_od - 2 * piece_long")
    elif lies == 2:
        d.rod(name, (x, f"{y} - piece_long / 2", "piece_od / 2 + 0.01 in"), "Y", "piece_long", "piece_od", PIECE)
    else:
        d.add("solid.sphere", center=[x, y, "piece_od / 2 + 0.01 in"], diameter="piece_od", operation="new",
              body_name=name, name=name)
        d.add("appearance.assign", bodies=[name], color=PIECE)
    return [name]
