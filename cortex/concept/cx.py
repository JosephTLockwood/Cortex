"""What the concept checks know of a robot: the CX lines its FeatureScript prints in Onshape (read with cx.notices()
or posted to tools/fs_serve.py by cx.watch()). Replaces Cerebellum's robot bundle.

Lines read (any other CX line is kept as text):

    CX concept stand:<x>,<y> heading_deg:<deg> ...            where the robot stands, field frame, metres
    CX exit lane:<n> p:<x>,<y>,<z> d:<dx>,<dy>,<dz> speed:<m/s> [setting:<label>] [axis:<ax>,<ay>,<az>]
    CX footprint box_in:<xmin>,<ymin>,<zmin>,<xmax>,<ymax>,<zmax>   the robot with bumpers, its own frame, inches
    CX arch turret axis_in:<x>,<y>,<z> yaw_deg:<deg> travel_deg:<lo>..<hi>   a turret: the exits turn about this axis

`setting` names one joint setting of a pose (for example `hood_77`) when the feature prints the exits for several:
the reach search tries each, as Cerebellum tried a free joint across its range. No setting: one, `nominal`.
`axis` is the piece's own axis as it leaves (an arm's held piece, set at an angle to the beam); without it the piece
leaves lengthwise along `d`. The joint lines (`CX joint`, `CX link`, `CX sweep`, `CX move`) are read by
`cortex.concept.rig` into `Concept.rig` (None for a robot with no joint).
"""
import re
from dataclasses import dataclass, field

import numpy as np

PAIR = re.compile(r"(\w+):(\S+)")


@dataclass
class Exits:
    """One joint setting's exits: field-frame positions and unit directions (lanes, 3), and in the robot's own frame
    (origin at its stand on the carpet, +x its heading)."""
    setting: str
    lanes: list[int]
    p: np.ndarray
    d: np.ndarray
    speed: float | None
    local_p: np.ndarray = field(default=None)
    local_d: np.ndarray = field(default=None)
    a: np.ndarray | None = None          # the piece's axis (lanes, 3) when the line prints one
    local_a: np.ndarray | None = None


@dataclass
class Concept:
    stand: tuple[float, float, float]          # x, y (m), heading (deg)
    settings: dict[str, Exits]
    lines: list[str]
    box: tuple[float, ...] | None = None       # robot box with bumpers, robot frame, metres (CX footprint)
    turret: dict | None = None                 # {axis (x, y) robot frame m, yaw (deg, as posted), travel (lo, hi) deg}
    rig: object = None                         # cortex.concept.rig.Rig: the joints, links, sweeps and moves


def _turn(deg: float) -> np.ndarray:
    a = np.radians(deg)
    return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])


def parse(text: str) -> Concept:
    """The concept in a page's CX lines. Raises ValueError when there is no stand or no exit."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("CX ")]
    stand, rows, box, turret = None, {}, None, None
    for line in lines:
        f = dict(PAIR.findall(line))
        if line.startswith("CX concept") and "stand" in f:
            x, y = (float(v) for v in f["stand"].split(","))
            stand = (x, y, float(f.get("heading_deg", 0)))
        elif line.startswith("CX arch turret") and "axis_in" in f:
            x, y, _ = (float(v) * 0.0254 for v in f["axis_in"].split(","))
            lo, hi = (float(v) for v in f["travel_deg"].split(".."))
            turret = {"axis": (x, y), "yaw": float(f["yaw_deg"]), "travel": (lo, hi)}
        elif line.startswith("CX footprint") and "box_in" in f:
            box = tuple(float(v) * 0.0254 for v in f["box_in"].split(","))
        elif line.startswith("CX exit"):
            rows.setdefault(f.get("setting", "nominal"), []).append(
                (int(f["lane"]), [float(v) for v in f["p"].split(",")], [float(v) for v in f["d"].split(",")],
                 float(f["speed"]) if "speed" in f else None,
                 [float(v) for v in f["axis"].split(",")] if "axis" in f else None))
    if stand is None:
        raise ValueError("no 'CX concept stand:' line")
    if not rows:
        raise ValueError("no 'CX exit' line")
    back = _turn(-stand[2])
    settings = {}
    for name, got in rows.items():
        got.sort()
        p = np.array([g[1] for g in got], float)
        d = np.array([g[2] for g in got], float)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        a = None
        if all(g[4] is not None for g in got):
            a = np.array([g[4] for g in got], float)
            a /= np.linalg.norm(a, axis=1, keepdims=True)
        settings[name] = Exits(name, [g[0] for g in got], p, d, got[0][3],
                               (p - [stand[0], stand[1], 0]) @ back.T, d @ back.T, a,
                               None if a is None else a @ back.T)
    from cortex.concept import rig
    return Concept(stand, settings, lines, box, turret, rig.parse(lines))
