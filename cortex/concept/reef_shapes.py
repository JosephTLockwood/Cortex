"""Field: one face of the 2025 REEF as simple shapes, its near left-hand column of BRANCHES on the side view's plane.
It is worked out from the field's own numbers (`l2_top`, `l2_inset`, ...) and where the bumpers are, never from where a
robot aims, so it is the same for every robot.
"""
import math

from cortex.concept import robot_shapes, side_view
from cortex.concept.sc_design import Design

COLOR = "#8b5cf6"
PIECE, PIECE_PART, PARTS = "Coral", "Coral part", ("Reef",)

# --- for compare.py
SAME = ("The same frame, elevator, tray, reef and views for both. How a coral turns or drops after it is let go is not "
        "worked out.")
UNCHECKED = ["What a coral does once let go: turning, dropping, staying on.",
             "Speed, motors, weight and tipping.",
             "Driving up to the reef and away: the robot stands still with its bumpers against it.",
             "Electronics, wiring, chains and motors: they aren't drawn.",
             "Whether the sizes are good: many are first guesses."]


def view(spot: str) -> dict[str, dict]:
    """The cameras, the same for every robot; mm and radians."""
    return {"side": {"target": [130, 0, 1120], "yaw": 0, "pitch": 0, "distance": 10400, "fov": 0.25},
            "corner": {"target": [130, 0, 1040], "yaw": -0.7, "pitch": 0.35, "distance": 6600, "fov": 0.42}}


def title(spot: str) -> str:
    return "Loading" if spot == "load" else f"To {spot.upper()}"


leave = robot_shapes.coral                              # draws a coral left on a BRANCH


def ask(spots: list[str]) -> dict[str, str]:
    return {f"{s}_{k}": e for s in spots[1:] for k, e in zip("xz", tip(s), strict=True)}


def facts(robot, seen: dict, at: dict[str, float]) -> dict[str, str]:
    d, (load, *targets) = robot.dims, robot.spots
    nose, tail = ({s: side_view.face(v.piece, end) for s, v in seen.items()} for end in (":top", ":bottom"))
    front = {s: v.front for s, v in seen.items()}
    tray = seen[load].bodies["Tray floor"][1][2]
    down = {s: math.degrees(math.atan2(tail[s][1] - nose[s][1], nose[s][0] - tail[s][0])) for s in robot.spots}
    gap = {s: math.dist(nose[s], (at[f"{s}_x"], at[f"{s}_z"])) for s in targets}
    turns = [d[f"{s}_angle"] for s in robot.spots] if robot.turns else []

    def each(v: dict[str, float], unit: str, names=targets) -> str:
        return ", ".join(f"{s.upper()} {v[s]:.1f}{unit}" for s in names)

    return {
        "What moves, besides the rollers": "elevator and arm" if turns else "elevator",
        "Elevator travel used, loading to L4": f"{max(d[f'{s}_lift'] for s in robot.spots):.1f} in",
        "Arm swing used": f"{max(turns) - min(turns):.0f} deg" if turns else "no arm",
        "Height when loading (start limit 42 in)": f"{seen[load].top:.1f} in",
        "Height at L4": f"{seen[targets[-1]].top:.1f} in",
        "Past the front of the frame when loaded": f"{max(0, front[load]):.1f} in",
        "Past the front of the frame when scoring": each({s: max(0, front[s]) for s in targets}, " in"),
        "Coral's nose to the branch tip when let go": each(gap, " in"),
        "Coral's angle below level (branches: 35, 35, 90)": each(down, " deg"),
        "Top of the tray's floor at the back": f"{tray:.1f} in"}


def tip(s: str) -> tuple[str, str]:
    """The middle of a BRANCH's end as (x, z). Its top and inset are given for the pipe's upper edge."""
    x, z = f"frame_front + bumper + {s}_inset", f"{s}_top"
    if s == "l4":                                           # upright
        return x, z
    return f"{x} - pipe_od / 2 * sin(branch_angle)", f"{z} - pipe_od / 2 * cos(branch_angle)"


def parts(d: Design, spots: list[str]):
    base = "frame_front + bumper"                           # the REEF's front, against the bumpers
    d.parameter("post_x", f"{tip('l2')[0]} + branch_len * cos(branch_angle)", "worked out: the upright pipe's middle")
    names, (l4_x, l4_z) = ["Reef base"], tip("l4")
    d.box("Reef base", (base, f"{base} + 12 in"), ("(pipe_spacing - reef_face) / 2", "(pipe_spacing + reef_face) / 2"),
          ("0 in", "trough_height"), "#c4b5fd")
    for side, y in (("", "0 in"), (" 2", "pipe_spacing")):
        bend = f"{l4_z} - l4_upright"
        d.pipe(f"Reef post{side}", ("post_x", "trough_height"), ("post_x", f"{bend} - 4 in"), y, "pipe_od", COLOR)
        d.pipe(f"L4 bend{side}", ("post_x", f"{bend} - 4 in"), (l4_x, bend), y, "pipe_od", COLOR)
        d.pipe(f"L4 branch{side}", (l4_x, bend), (l4_x, l4_z), y, "pipe_od", COLOR)
        names += [f"Reef post{side}", f"L4 bend{side}", f"L4 branch{side}"]
        for s in ("l2", "l3"):
            x, z = tip(s)
            foot = (f"{x} + branch_len * cos(branch_angle)", f"{z} - branch_len * sin(branch_angle)")
            d.pipe(f"{s.upper()} branch{side}", foot, (x, z), y, "pipe_od", COLOR)
            names.append(f"{s.upper()} branch{side}")
    d.part("Reef", names, ground=True)
