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
import re
from types import SimpleNamespace

from cortex.concept import robot_shapes as shapes
from cortex.concept.kit import Kit
from cortex.concept.sc_design import MM, SIDE, Design, Move, pick
from cortex.concept.side_view import face_ends

# only the floor and the piece lying on it: nothing else of the field is drawn
FIELD = SimpleNamespace(PARTS=(), PIECE="Piece", PIECE_PART="Waiting piece")
TITLE = "4-bar intake over the bumper"
# the links' outer face, the head's half width: the towers stand on the frame's outside, so all of it fits inside them
WAITS = "frame_front + out_limit + 0.5 in + piece_od / 2"        # the waiting piece's middle, forward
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


def pose(turn: str, s: str = "", ruled: bool = False) -> Sizes:
    """Every link's angle once the crank has turned up by `turn`; `s` goes in front of the names. `ruled`: a rule says
    so when the links don't reach each other, so the angle itself is not what stops SolidCraft."""
    far = f"{s}far"
    bend = f"(coupler_len * coupler_len + {far} * {far} - rocker_len * rocker_len) / (2 * coupler_len * {far})"
    bend = f"max(-1, min(1, {bend}))" if ruled else bend
    return {
        f"{s}crank": (f"crank_down + {turn}", "the crank above level"),
        f"{s}ax": (f"crank_x + crank_len * cos({s}crank)", "the head's crank pivot"),
        f"{s}az": (f"crank_z + crank_len * sin({s}crank)", "as above"),
        far: (f"sqrt((rocker_x - {s}ax) * (rocker_x - {s}ax) + (rocker_z - {s}az) * (rocker_z - {s}az))",
              "from there to the rocker's pivot"),
        f"{s}coupler": (f"atan2(rocker_z - {s}az, rocker_x - {s}ax) + acos({bend})",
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


def head_reach(v: dict[str, float]) -> str:
    """No point of the head is further from the crank's end than this: its places as drawn, and 2 in for what is
    round them."""
    places = [name.removesuffix("_u") for name in head(v) if name.endswith("_u")]
    far = [f"sqrt(({p}_u - a_u) * ({p}_u - a_u) + ({p}_w - a_w) * ({p}_w - a_w))" for p in places]
    most = far[0]
    for one in far[1:]:
        most = f"max({most}, {one})"
    return most + (" + ramp_len" if v["ramp"] else "") + " + 2 in"


def formulas(d: Design, spots: dict[str, dict]):
    for name, (text, what) in {**linkage(), **head(d.at)}.items():
        d.parameter(name, text, f"worked out: {what}")
    d.parameter("head_reach", head_reach(d.at), "worked out: how far the head reaches from the crank's end, at most")
    way_in(d)
    for s in spots:
        for name, (text, what) in pose(f"{s}_turn", f"{s}_", ruled=True).items():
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
        bend = (l2 * l2 + far * far - l3 * l3) / (2 * l2 * far)     # past 1 the rule in `formulas` says what is wrong
        up = math.atan2(o4[1] - a[1], o4[0] - a[0]) + math.acos(max(-1.0, min(1.0, bend)))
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
    d.part("Waiting piece", waiting)
    for name, bodies in (("Crank part", crank), ("Head part", top), ("Rocker part", rocker)):
        d.part(name, bodies)

    def value(what: str) -> str:
        return pick([f"{s}_{what}" for s in spots])

    # the outermost first: it is made while the crank is still where it was drawn
    Kit.hinge(d, "Elbow angle", "Crank part", "Head part", ("a_u", "a_w"), value("elbow"))
    Kit.hinge(d, "Crank angle", "Robot", "Crank part", ("crank_x", "crank_z"), value("crank"))
    Kit.hinge(d, "Rocker angle", "Robot", "Rocker part", ("rocker_x", "rocker_z"), value("rocker"))
    d.loose("Piece way", "Robot", "Waiting piece", ["0 in", "0 in", "0 deg"])


def piece(d: Design, name: str, y: str = "0 in", less: str = "") -> list[str]:
    """The game piece on the floor, just ahead of the farthest the intake may reach. `piece_lies`: 0 a ball, 1 a ring
    flat on the floor, 2 a tube lying across. `less`: that much thinner all round."""
    x, lies = WAITS, round(d.at["piece_lies"])
    off = f" - 2 * {less}" if less else ""
    od = f"piece_od{off}"
    if lies == 1:
        d.rod(name, (x, y, f"0.01 in + {less}" if less else "0.01 in"), "Z", f"piece_long{off}", od, PIECE,
              bore=f"piece_od - 2 * piece_long{off.replace('-', '+')}")
    elif lies == 2:
        d.rod(name, (x, f"{y} - piece_long / 2", "piece_od / 2 + 0.01 in"), "Y", "piece_long", od, PIECE)
    else:
        d.add("solid.sphere", center=[x, y, "piece_od / 2 + 0.01 in"], diameter=od, operation="new",
              body_name=name, name=name)
        d.add("appearance.assign", bodies=[name], color=PIECE)
    return [name]


# --- the piece's way in, for slide_intake.py too
WAY = 7                                     # points from where it leaves the floor to where the last roller lets go
SQUEEZE = "(0.3 * if(eq(piece_lies, 1), piece_long, piece_od))"      # TEST: squeezed more than this is too much


def way_in(d: Design):
    """`way<i>_x` and `way<i>_z`, where the piece's middle goes, and `way_turn`, how it lies on the way. It rolls or
    slides in on the floor, up the ramp (or the bumper's front, without one), and over, 0.01 in off them.

    It stays stiff. For a ball or a tube that is right. A ring bends where the ramp starts, and a stiff one can't get
    round there: it is checked flat on the floor, and lying along the ramp the whole way up. While it goes up, the part
    of it still under the ramp's foot is not where it would be; nothing but the floor is there."""
    v, off = d.at, "(piece_od / 2 + 0.01 in)"
    ring = round(v["piece_lies"]) == 1
    turn, up = "0 deg", "(piece_long / 2 + 0.01 in)" if ring else off
    last = "r2" if v.get("rollers", 2) > 1 else "r1"
    if v.get("ramp"):
        def on(along: str) -> tuple[str, str]:                  # `along` the ramp from its foot, lying on it
            return (f"foot_x - ({along}) * cos(tilt) + {up} * sin(tilt)",
                    f"foot_z + ({along}) * sin(tilt) + {up} * cos(tilt)")

        half = "(piece_od / 2)"
        # a ring: its front edge at the foot; a round one: where it touches the floor and the ramp
        start = f"-{half}" if ring else f"(({up} * (1 - cos(tilt)) - foot_z) / sin(tilt))"
        end = f"((foot_x - {last}_x) * cos(tilt) + ({last}_z - foot_z) * sin(tilt) + roller_od / 2 + {half})"
        points = [on(f"{start} + ({end} - {start}) * {i} / {WAY - 1}") for i in range(WAY)]
        floor = f"foot_x + {half} + 0.01 in" if ring else points[0][0]
        turn = "-tilt" if ring else turn
    else:
        # round the bumper's top corner in straight pieces that stay outside the round way
        step = 90 / (WAY - 2)
        wide = f"{up} / cos({step / 2} deg)"
        points = [(f"bumper_out + {up}", up),
                  *((f"bumper_out + {wide} * cos({step * (i + 0.5)} deg)",
                     f"bumper_top + {wide} * sin({step * (i + 0.5)} deg)") for i in range(WAY - 2)),
                  ("frame_front - piece_od / 2", f"bumper_top + {up}")]
        floor = points[0][0]
    d.parameter("floor_x", floor, "worked out: how far in the piece gets on the floor")
    d.parameter("way_turn", turn, "worked out: how the piece lies on its way up, nose up")
    for i, (x, z) in enumerate(points):
        d.parameter(f"way{i}_x", x, "worked out: the piece's middle on its way in, forward")
        d.parameter(f"way{i}_z", z, "worked out: the same, up")


def lying(x: str, z: str, turn: str = "0 deg") -> dict[str, str]:
    """The piece's joint for its middle at (x, z). It turns about the robot's middle on the floor, not its own."""
    x0, z0 = f"({WAITS})", "(if(eq(piece_lies, 1), piece_long, piece_od) / 2 + 0.01 in)"
    return {"Piece way:0": f"{x} - ({x0} * cos({turn}) - {z0} * sin({turn}))",
            "Piece way:1": f"{z} - ({x0} * sin({turn}) + {z0} * cos({turn}))", "Piece way:2": turn}


WAITING = {"Piece way:0": "0 in", "Piece way:1": "0 in", "Piece way:2": "0 deg"}
PIECE_DRIVES = {"Piece way:0": 1, "Piece way:1": 1, "Piece way:2": f"{WAITS} + piece_od"}
PIECE_CONTACTS = {("Piece", "Ramp"): "the piece slides up the ramp",
                  ("Piece", "Bumper front"): "the piece rolls up the bumper"}
SQUEEZED = {("Piece", f"Roller {n}"): "the rollers squeeze the piece" for n in (1, 2)}


def core(d: Design, name: str):
    """What is left of the piece once it is squeezed as far as it may be: moves.py keeps the rollers out of this."""
    piece(d, name, less=SQUEEZE)


def piece_moves(down: dict[str, str]) -> list[Move]:
    """The piece on the floor up to the intake, then up and over the bumper; `down` is the intake's own joints."""
    way = [lying(f"way{i}_x", f"way{i}_z", "way_turn") for i in range(WAY)]
    return [Move("piece to the intake", [{**down, **WAITING},
                                         {**down, **WAITING, "Piece way:0": f"floor_x - ({WAITS})"}]),
            Move("piece in", [{**down, **p} for p in way])]


# --- moves (moves.py checks them)
# the joints that carry each part: 1 for a slide; for a turn, a length no point of the part is further from the pivot
DRIVES = {"Robot": {}, "Crank part": {"Crank angle": "crank_len + 1.2 in"},
          "Head part": {"Crank angle": "crank_len + head_reach", "Elbow angle": "head_reach"},
          "Rocker part": {"Rocker angle": "rocker_len + 1.2 in"}, "Waiting piece": PIECE_DRIVES}
CONTACTS = PIECE_CONTACTS
TOGETHER = ("Crank angle", "Elbow angle", "Rocker angle")      # one motor turns all three: none ever turns alone
STEPS = 40                                  # of the fold: the links are never more than 0.005 in off between two


def close(a: str, b: str) -> bool:
    """The links lie flat next to the towers and the head's side: that gap is drawn in, the same all the way."""
    links, flat = ("Crank ", "Rocker "), ("Tower ", "Coupler ")
    return any(x.startswith(links) and y.startswith(flat) for x, y in ((a, b), (b, a)))


def _at(turn: str) -> dict[str, str]:
    """The three hinges once the crank has turned up by `turn`, each written out in the robot's own sizes."""
    made: dict[str, str] = {}
    for name, (text, _) in pose(turn, "at_", ruled=True).items():
        made[name] = re.sub(r"\bat_\w+", lambda m: f"({made[m[0]]})", text)
    return {f"{link.capitalize()} angle": made[f"at_{link}"] for link in ("crank", "elbow", "rocker")}


def moves(names: list[str], over: set[str]) -> list[Move]:
    """The fold through every position, in small steps because the three hinges don't turn in proportion; and the piece
    coming in with the intake at its first position."""
    legs, each = list(zip(names, names[1:])), math.ceil(STEPS / (len(names) - 1))
    turns = [f"({a}_turn + ({b}_turn - {a}_turn) * {i} / {each})" for a, b in legs for i in range(each)]
    fold = [{**_at(t), **WAITING} for t in (*turns, f"{names[-1]}_turn")]
    return [Move(f"{names[0]} to {names[-1]}", fold), *piece_moves(_at(f"{names[0]}_turn"))]
