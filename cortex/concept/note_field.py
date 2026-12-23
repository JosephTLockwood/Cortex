"""Field and game piece: the 2024 NOTE (a foam ring) and the places it is picked up and scored, as simple shapes. Only
the place the robot is at stands there (`Design.station`): turn to another position and that one appears.

The robot looks at the SPEAKER and the SOURCE along +x and backs up to the AMP, at -x. Everything is placed from the
field's own numbers and the bumpers, never from where a robot aims, so it is the same for every robot.
"""
import math

from cortex.concept.sc_design import MM, Design

PIECE, PIECE_PART = "Ring", "Ring part"
PARTS = ("Speaker at base", "Speaker at podium", "Amp", "Source")
STANDS = {"base": "Speaker at base", "podium": "Speaker at podium", "amp": "Amp", "source": "Source"}  # position: part
WALL, EDGE, RING = "#c7cdd6", "#8b5cf6", "#f97316"
FACE = "frame_front + bumper"                       # the front of the bumpers, against whatever the robot is at
GRAVITY = "386.09 in"                               # in the arc below: inches per second, twice

# --- for compare.py
SAME = ("The same swerve modules, bumpers, ring, field and views for all of them. Their frames are as wide as each one "
        "needs (see the numbers). The ring's flight is a plain gravity arc at a guessed exit speed.")
UNCHECKED = ["How well the rollers grip the ring, and how far it squeezes: every roller is drawn 0.05 in off it.",
             "The real exit speed, the spin, the ring's lift and drag in the air, and how accurate the shot is.",
             "The amp needs a prototype. The rollers let go before the ring is in: its front still has to go on to the "
             "back of the pocket, with its back edge still below the pocket and outside the wall (see the numbers). It "
             "has to keep rising and tip in by itself.",
             "How a back frame rail raised over the ring joins the swerve modules, on the robots that pick up from the "
             "floor: a module bolts to rails at their normal height. The drawing leaves that joint out.",
             "The swerve modules' real shape: each is drawn as a block as far as it reaches; its height is a guess.",
             "Speed, motors, weight and tipping.",
             "Driving: the robot stands still at each place, squarely in front of it.",
             "Motors, gears, bearings, wiring and electronics: they aren't drawn.",
             "Whether the sizes are good: many are first guesses."]

# what more than one of the robots has to try (a robot file's `PROTOTYPE`: what to build, what the test should answer)
UNDER = ("The way in: a bumper at its real height, the intake roller and the start of the floor plate",
         "How high should the roller sit, and how fast should it turn, so that the ring comes in every time: driving, "
         "off to one side, and at an angle? Does the ring rub or jam under the bumper?")
LOW_FLOOR = ("The floor plate's front edge, as low as drawn, pushed over carpet",
             "Does it catch on the carpet, or on a second ring lying in the way?")


def view(spot: str) -> dict[str, dict]:
    """The cameras, the same for every robot; mm and radians."""
    middle = {"base": (18, 40, 124), "amp": (-4, 24, 84), "podium": (50, 46, 196)}         # x, z, height seen: inches
    x, z, high = middle.get(spot, (0, 24, 66))
    at = [x * MM, 0, z * MM]
    # from behind the robot where it faces a wall; nearly side-on at the amp, so that no wall is in front of the robot
    yaw = {"hold": -0.7, "amp": -0.3}.get(spot, 0.7)
    out = {"side": {"target": at, "yaw": 0, "pitch": 0, "distance": high * MM / 0.2513, "fov": 0.25},
           "corner": {"target": at, "yaw": yaw, "pitch": 0.35, "distance": high * MM / 0.4267, "fov": 0.42}}
    if spot == "hold":
        out["top"] = {"target": [0, 0, 0], "yaw": 0, "pitch": 1.5, "distance": high * MM / 0.2513, "fov": 0.25}
    return out


def title(spot: str) -> str:
    return {"hold": "Driving, ring held", "base": "Speaker, from its base", "podium": "Speaker, from the podium",
            "amp": "Amp", "source": "Loading from the source"}[spot]


def ask(spots: list[str]) -> dict[str, str]:
    return {}


def facts(robot, seen: dict, at: dict[str, float]) -> dict[str, str]:
    d, spots = robot.dims, robot.spots
    low, tall = seen["hold"], max(spots, key=lambda s: seen[s].top)
    out = {s: max(v.front, v.back) for s, v in seen.items()}
    far = max(out, key=out.get)
    shots = [s for s in spots if f"{s}_speed" in d]
    names = {"base": "base", "podium": "podium", "amp": "amp"}
    ends = {s: ring_ends(v.piece) for s, v in seen.items()}

    def slope(s: str) -> float:
        (x0, z0), (x1, z1) = ends[s]
        return math.degrees(math.atan2(z1 - z0, abs(x1 - x0)))

    told = {
        "What moves, besides rollers": robot.module.MOVING,
        "Picks up from": robot.module.PICKS,
        "Height when driving (stage 27.9 in, limit 48 in)": f"{low.top:.1f} in",
        "Tallest position (limit 48 in)": f"{seen[tall].top:.1f} in, {title(tall).lower()}",
        "Furthest past the frame (limit 12 in)": (f"{out[far]:.1f} in, {title(far).lower()}" if out[far] > 0.005
                                                  else "never"),
        "Inside the frame at the start": "yes" if out["hold"] < 0.005 else f"no, {out['hold']:.1f} in out",
        "Shot's angle above level": ", ".join(f"{names[s]} {slope(s):.0f} deg" for s in shots),
        "Height the ring leaves at": ", ".join(f"{names[s]} {d[f'{s}_out_z']:.0f} in" for s in shots),
        "Exit speeds that still go in": "; ".join(
            f"{names[s]} {_speeds(d, s)}" for s in shots)
        + f" (drawn at {d[f'{shots[0]}_speed'] / 12:.0f} ft/s, a guess)"}
    told["Amp"] = (f"ring goes in {slope('amp'):.0f} deg above level; {share(d):.0%} of it is past the wall when it "
                   "reaches the back" if "amp" in spots else "can't")
    if "amp" in spots:
        a = math.radians(d["amp_angle"])
        out = d["shooter_r"] + d["chord"]                   # the ring's middle along its line when it is let go
        back = d["hinge_z"] + (out - d["note_od"] / 2) * math.sin(a) + d["ring_off"] * math.cos(a)
        told["Amp, when the rollers let go"] = (f"front still {d['amp_in'] - out:.1f} in from the pocket's back; back "
                                                f"edge {d['amp_low'] - back:.1f} in below the pocket")
    return told


def share(d: dict[str, float]) -> float:
    """How much of the ring's length is in the AMP's pocket when its nose reaches the back of it."""
    return min(1.0, d["amp_deep"] / abs(math.cos(math.radians(d["amp_angle"]))) / d["note_od"])


def _speeds(d: dict[str, float], s: str) -> str:
    """The exit speeds, feet per second, at which the whole ring still passes between the opening's two edges with the
    shot's angle as drawn. Its plain arc only: no lift, no drag."""
    a, half = math.radians(d[f"{s}_angle"]), d["note_od"] / 2
    x0, z0 = d[f"{s}_out_x"], d[f"{s}_out_z"]
    wall = d[f"{s}_x"] + d["opening_in"] / 2
    edges = (wall, d["opening_low"], 1), (wall - d["opening_in"], d["opening_high"], -1)   # it goes above, below

    def fits(v: float) -> bool:
        for x, z, side in edges:
            for i in range(-20, 21):                        # each point along the ring as it passes the edge
                r = half * i / 20
                t = (x - x0 - r * math.cos(a)) / (v * math.cos(a))
                here = z0 + r * math.sin(a) + v * math.sin(a) * t - 193.045 * t * t
                if side * (here - z) < d["note_thick"] / 2 / math.cos(a):
                    return False
        return True

    good = [f for f in range(10, 101) if fits(12 * f)]
    if not good:
        return "none"
    return f"{good[0]} ft/s or more" if good[-1] == 100 else f"{good[0]} to {good[-1]} ft/s"


# --- the ring
def ring(d: Design, name: str = PIECE):
    """The NOTE flat at the origin; its joint (`Design.loose`) puts it where it goes."""
    d.add("solid.torus", major="(note_od - note_thick) / 2", minor="note_thick / 2", center=[0, 0, 0],
          operation="new", body_name=name, name=name)
    d.add("appearance.assign", bodies=[name], color=RING)


def ring_ends(faces: dict) -> tuple[tuple[float, float], tuple[float, float]]:
    """The ring's back and front edge in the side view, off the solid."""
    t = next(f["torus"] for f in faces["faces"] if f.get("torus"))
    (x, _, z), (ax, _, az), r = t["center"], t["axis"], t["major"] + t["minor"]
    return ((x - r * az) / MM, (z + r * ax) / MM), ((x + r * az) / MM, (z - r * ax) / MM)


# --- the places
def _speaker(d: Design, s: str):
    """The tilted opening's edges and sides, the wall under it and the SUBWOOFER, for a robot at `s`."""
    n, wall, w = f" {s}", f"({s}_x + opening_in / 2)", "opening_w / 2"
    d.box(f"Speaker wall{n}", (wall, f"{wall} + 1 in"), ("-30 in", "30 in"), ("base_high", "opening_low"), WALL)
    lip = f"{wall} - opening_in"
    d.box(f"Speaker lip{n}", (f"{lip} - 1 in", lip), (f"-({w})", w), ("opening_high", "opening_high + 6 in"), EDGE)
    cheek = [(wall, "opening_low"), (lip, "opening_high"), (lip, "opening_high + 6 in"), (wall, "opening_high + 6 in")]
    d.plate(f"Speaker side left{n}", cheek, (w, f"{w} + 0.5 in"), EDGE)
    d.plate(f"Speaker side right{n}", cheek, (f"-({w}) - 0.5 in", f"-({w})"), EDGE)
    front = f"{wall} - base_deep"
    d.plate(f"Speaker base{n}", [(wall, "0 in"), (wall, "base_high"), (f"{wall} - 12 in", "base_high"),
                                 (front, "base_front"), (front, "0 in")], ("-20 in", "20 in"), WALL)


def _amp(d: Design):
    wall, back, half = f"-({FACE})", f"-({FACE}) - amp_deep", "amp_w / 2"
    x = (f"{back} - 0.5 in", wall)
    top = "amp_low + amp_high"
    d.box("Amp below", x, ("-24 in", "24 in"), ("0 in", "amp_low"), WALL)
    d.box("Amp above", x, ("-24 in", "24 in"), (top, f"{top} + 8 in"), WALL)
    d.box("Amp side left", x, (half, "24 in"), ("amp_low", top), WALL)
    d.box("Amp side right", x, ("-24 in", f"-({half})"), ("amp_low", top), WALL)
    d.box("Amp back", (f"{back} - 0.5 in", back), (f"-({half})", half), ("amp_low", top), EDGE)


def _source(d: Design):
    """The wall and the sloped CHUTE behind its opening."""
    wall, high = FACE, "slot_low + slot_high"
    y = ("-slot_w / 2", "slot_w / 2")
    d.box("Source below", (wall, f"{wall} + 0.5 in"), y, ("0 in", "slot_low"), WALL)
    d.box("Source above", (wall, f"{wall} + 0.5 in"), y, (high, f"{high} + 14 in"), WALL)
    far = "(chute_top - slot_low) / tan(chute)"
    for name, z, thick in (("Chute floor", "slot_low", "-0.5 in"), ("Chute roof", high, "0.5 in")):
        a, b = f"{wall} + 0.5 in", f"{wall} + 0.5 in + {far}"
        rise = f"({far}) * tan(chute)"
        d.plate(name, [(a, z), (b, f"{z} + {rise}"), (b, f"{z} + {rise} + ({thick})"), (a, f"{z} + ({thick})")], y,
                EDGE)


def parts(d: Design, spots: list[str]):
    draw = {"base": lambda: _speaker(d, "base"), "podium": lambda: _speaker(d, "podium"), "amp": lambda: _amp(d),
            "source": lambda: _source(d)}
    for s in spots:
        if s in draw:
            with d.station(STANDS[s], [s]):
                draw[s]()
