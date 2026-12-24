"""Geometry search: Claude's sweep of a mechanism in the robot's side plane, before a block is built.

A concept is a chain of pieces from the frame out (docs/decisions.md, "Building pieces"): up to three moving joints,
each a pivot or a slide, ending in what holds the piece (`parts`, `SHAPES`): `P` an arm, `S-F` an elevator with a
fixed effector, `S-P` an elevator with an arm, `P-S-P` a pivot with a telescope and a wrist, and so on. Each shape
sweeps its sizes (where its joints sit, link lengths, tube lengths, the way the piece is held) over a grid, pruned
first by what its links could reach at their longest; the joints' values per pose are solved for each goal (one
joint in closed form for the height, the last pivot set by the way in, any spare degree of freedom sampled), and the
robot stands wherever the held piece meets the goal (the stand-off falls out, never closer than the field lets the
bumpers come).

What is checked, all geometry (the reach and capability tools judge the piece afterwards):
- every chosen goal is reached: the held piece's leading end at the target's height (Z_TOL; a peg's: back from its
  tip along the way in by fly's PEG_CLEAR_M, so it drops on; a point target its rest height within POINT_TOL)
  and along its entry (DEG_TOL) where the target has a way in; a pickup opening's
  piece falls into the mouth (the capability table's PICKUP_DROP_M and PICKUP_TOL_M);
- nothing of the robot (links, the held piece) touches the field at a goal's pose: the field is a slice of the
  mesh along the goal's approach, one per width band (an arm is narrow, the carriage wider, the frame widest);
- the bumpers and frame are cleared by the moving links by the concept's `bumperGap` at every pose (between poses
  is a warning: the joints are moved together in a straight line);
- the rules: extension past the frame perimeter, the in-match height if the pack has one; a stow pose (found by
  the search) under the starting height and inside the perimeter's starting overhang;
- a slide's travel fits its tubes (the block's `carriage_room_in` and overlap checks; an elevator's tubes as tall as
  the starting height allows).

Within a shape, ranked by the smallest margin (inches: field, bumper, extension, stow, travel; each counted to
MARGIN_CAP), then the least motion. Across shapes (`ranked`), the simplest shape that clears MIN_MARGIN comes first:
fewest moving joints, then margin; the richer shapes follow with what their extra joints add ("a wrist adds 3.3 in
of margin"), because extra joints nearly always buy margin and the brief's goals, not the margin, decide when a
robot needs them. A slide on the frame is also swept over a few tilts (TILTS). A result maps onto the concept keys a
concept file sets over `cxRigDefaults()` (`keys`), so `/concept` builds the best one. Inches and degrees throughout
(robot frame: x forward, z up; 0 deg forward, 90 up).
"""
import json
from dataclasses import dataclass
from dataclasses import field as dc_field
from pathlib import Path

import numpy as np

from cortex.concept import pack

IN = 0.0254
CELL = 1.0                 # in: the field slice's grid
U_LO, U_HI = -60.0, 30.0   # in along the approach (the goal at 0, the robot on the negative side)
Z_TOP = 110.0              # in: the slice's top
SURFACE_IN = 0.9           # a grid point this near the mesh is field (half a cell's diagonal and a little)
Z_FLOOR = 2.0              # rows under this are the carpet and what lies on it (tape, a 1 in skirt): under the
                           # bumpers; links are checked against the floor on their own
Z_TOL = 1.0                # in: the held end's height against a target's
POINT_TOL = 3.0            # in: against a point target's rest height (a piece set down: the block's targetTol)
DEG_TOL = 10.0             # deg ESTIMATED: the piece's way against a target's entry (the block allows 25)
PEG_KEEP_IN = 2.5          # field this near a peg (tip to base) is what the piece goes on, not in its way
NEAR_M = 0.35              # a target entered straight down borrows the approach of a marker of its piece this near
MARGIN_CAP = 6.0           # in: a margin counts up to this in the ranking
MIN_MARGIN = 1.0           # in: across shapes, the fewest-joint shape with at least this margin ranks first (B8)
TILTS = (-15.0, -10.0, -5.0, 0.0, 5.0, 10.0, 15.0)   # deg: a slide on the frame leans back (-) or forward (+)
                           # (`elevator.tilt`); `search --tilts` sweeps others (C1F: C1 needed 25 deg)
ORDER_LOOK = 30            # geometries per shape whose moves are checked, to find one that needs no ordering
STEPS = 8                  # between stow and each pose, the joints moved together (the warning only)
FAR = 99.0                 # in: clearance where the slice has no field


# --- the robot and the rules ----------------------------------------------------------------------------------

@dataclass
class Frame:
    """The frame and bumpers in the side plane (cxFrameSpec, cxRigDefaults' bumperGap)."""
    length: float = 26.0
    width: float = 26.0
    bumper: float = 3.25
    bumper_lo: float = 1.5
    bumper_hi: float = 6.0
    bottom: float = 1.75
    deck: float = 5.0
    gap: float = 1.0

    @property
    def front(self) -> float:
        return self.length / 2 + self.bumper

    @property
    def bands(self) -> tuple[float, float, float]:
        """Half widths (in) of the slices: an arm and what it holds, a carriage and mast, the frame and bumpers."""
        return (4.0, 9.0, self.width / 2 + self.bumper)

    def boxes(self) -> list[tuple[float, float, float, float]]:
        """(x0, x1, z0, z1): the frame to the deck, the front and back bumpers."""
        h = self.length / 2
        return [(-h, h, self.bottom, self.deck), (h, h + self.bumper, self.bumper_lo, self.bumper_hi),
                (-h - self.bumper, -h, self.bumper_lo, self.bumper_hi)]


def team_frame() -> Frame:
    """The team pack's frame perimeter, else 26 x 26 in."""
    try:
        from cortex import team
        length, width = team.team()["robot"]["frame_perimeter_in"]
        return Frame(float(length), float(width))
    except (KeyError, FileNotFoundError, ValueError, TypeError):
        return Frame()


@dataclass
class Rules:
    start: float = 42.0              # starting height
    ext: float = 18.0                # past the frame perimeter
    overhang: float = 0.0            # past the perimeter in the starting configuration
    height: float | None = None      # in-match height, if the game has one


def rules(game: str, root: Path = pack.GAMES) -> Rules:
    found = {e.where: e for e in pack.entries(game, root)[0]}

    def get(key, default):
        e = found.get(f"rules.yaml:rules.{key}")
        return default if e is None else e.si / IN

    return Rules(get("starting_height_max", 42.0), get("extension_max", 18.0), get("starting_overhang_max", 0.0),
                 get("height_max", None))


# --- goals: the pack's markers in the side plane ----------------------------------------------------------------

@dataclass
class Goal:
    """One target or pickup in the side plane. The held end must reach z in [z_lo, z_hi] at u in [u_lo, u_hi] along
    the approach (0: the marker), its way within DEG_TOL of `deg` when that is set."""
    name: str
    marker: str
    use: str
    kind: str
    piece: str
    position: np.ndarray          # m, field frame
    bearing: np.ndarray           # unit (x, y): the way the robot drives in
    z_lo: float
    z_hi: float
    u_lo: float = 0.0
    u_hi: float = 0.0
    deg: float | None = None
    radius: float = 0.0           # in: the piece's
    length: float = 0.0           # in: the piece's along its way (0: a ball)
    floor: bool = False           # a piece on the carpet: the robot stays behind it
    base: np.ndarray | None = None   # m: a peg's base

    @property
    def z(self) -> float:
        return (self.z_lo + self.z_hi) / 2

    def stand(self, x_t: float) -> tuple[float, float, float]:
        """Where the robot stands (field frame: x, y in m, heading deg) when the goal is x_t in ahead of its centre."""
        xy = self.position[:2] - x_t * IN * self.bearing
        return float(xy[0]), float(xy[1]), float(np.degrees(np.arctan2(self.bearing[1], self.bearing[0])) % 360)


def _flat(v) -> np.ndarray | None:
    h = np.asarray(v[:2], float)
    n = np.hypot(*h)
    return h / n if n > 0.3 else None


def approach(name: str, marks: dict) -> np.ndarray | None:
    """The way a robot drives in to a marker: along a target's entry, against a pickup's (the piece comes out at
    the robot); a marker entered straight down borrows it from the nearest marker of its piece within NEAR_M that
    has one (the peg below it); None if none does."""
    m = marks[name]
    sign = 1.0 if m["use"] == "target" else -1.0
    own = _flat(m["entry"])
    if own is not None:
        return sign * own
    best = None
    for other, o in marks.items():
        h = _flat(o["entry"])
        if other == name or h is None or o["piece"] != m["piece"] or o["use"] not in ("target", "pickup"):
            continue
        d = np.hypot(*(o["position"][:2] - m["position"][:2]))
        if d <= NEAR_M and (best is None or d < best[0]):
            best = (d, (1.0 if o["use"] == "target" else -1.0) * h)
    return None if best is None else best[1]


def floor_approach(position) -> np.ndarray:
    """The way in to a piece lying on the carpet, which has none of its own (C1F): the robot drives at it straight
    out from the field's centre, the side that is open in every game, so a wall or station behind the piece is
    past it, not under the robot. A piece at the centre itself: along +x."""
    xy = np.asarray(position[:2], float)
    n = np.hypot(*xy)
    return xy / n if n > 0.3 else np.array([1.0, 0.0])


def goal(name: str, marks: dict, game: str, label: str | None = None, root: Path = pack.GAMES,
         bearing=None) -> Goal:
    """A marker as a goal. `bearing` (deg) overrides the approach."""
    from cortex.concept import capability
    from cortex.concept.field import radii
    from cortex.concept.flight.fly import piece
    m = marks[name]
    pc = piece(game, m["piece"], root)
    r = radii(game, root).get(m["piece"], pc.radius) / IN
    if bearing is not None:
        b = np.radians(float(bearing))
        h = np.array([np.cos(b), np.sin(b)])
    else:
        h = approach(name, marks)
        if h is None and m["use"] == "pickup" and m["position"][2] / IN < 2 * r + 1:
            h = floor_approach(m["position"])
        if h is None:
            raise ValueError(f"{name}: entered straight down with no marker of its piece near it: give --approach")
    length = 0.0 if pc.shape == "sphere" else pc.length / IN
    pos = np.asarray(m["position"], float)
    z = pos[2] / IN
    e = np.asarray(m["entry"], float)
    deg = float(np.degrees(np.arctan2(e[2], e[:2] @ h)))
    g = Goal(label or name, name, m["use"], m["kind"], m["piece"], pos, h, z - Z_TOL, z + Z_TOL, radius=r,
             length=length)
    if m["use"] == "target":
        if m["kind"] == "point":                          # set down: its centre one radius off the surface
            c = (pos - r * IN * e)[2] / IN
            g.z_lo, g.z_hi, g.deg = c - POINT_TOL, c + POINT_TOL, None
        elif m["kind"] == "peg" or m.get("align"):
            g.deg = deg
        if m["kind"] == "peg":
            g.base = pos + float(m["length"]) * e
            # the held end back from the tip along the way in (fly's PEG_CLEAR_M), so it drops on: what the
            # capability table's flight needs
            from cortex.concept.flight.fly import PEG_CLEAR_M
            rise = -e[2] / np.linalg.norm(e)
            g.z_lo, g.z_hi = z + PEG_CLEAR_M[0] / IN * rise, z + PEG_CLEAR_M[1] / IN * rise
        return g
    tol, drop = capability.PICKUP_TOL_M / IN, capability.PICKUP_DROP_M / IN
    if m["kind"] == "opening":                            # the piece falls out of the opening into the mouth
        zs = np.asarray(m["outline"])[:, 2] / IN
        g.z_lo, g.z_hi, g.u_lo, g.u_hi = zs.min() - drop, zs.max(), -drop, tol
    else:                                                 # a piece sitting there: the mouth comes to its centre
        c = (np.asarray(m.get("centre", pos - r * IN * e)))[2] / IN
        g.z_lo, g.z_hi, g.u_lo, g.u_hi = c - tol, c + tol, -tol, tol
        g.floor = c < 2 * r + 1
    return g


def goals(game: str, marks: dict, picks: list[str] | None = None, root: Path = pack.GAMES,
          bearing=None) -> list[Goal]:
    """Goals by column label (the capability table's: one marker stands for the group) or marker name. None: every
    target column of the game's main piece."""
    from cortex.concept import capability
    cols = capability.columns(marks)
    if not picks:
        main = capability.main_piece(game, marks, root)
        picks = [c["label"] for c in cols if c["use"] == "target" and (main is None or c["piece"] == main)]
    out = []
    for p in picks:
        col = next((c for c in cols if c["label"] == p), None)
        if col is None and p not in marks:
            raise ValueError(f"no column or marker {p!r} (columns: {', '.join(c['label'] for c in cols)})")
        out.append(goal(col["marker"] if col else p, marks, game, p, root, bearing))
    return out


# --- the field along a goal's approach ------------------------------------------------------------------------

class Profile:
    """The field in the side plane of one goal: grid cells (u, z in, the goal at u = 0) that hold field, per width
    band, and the distance from every grid point to the nearest of them."""

    def __init__(self, cells: list[np.ndarray], bands: tuple):
        self.bands = tuple(bands)
        self.cells = [np.asarray(c, float).reshape(-1, 2) for c in cells]
        self.us = np.arange(U_LO, U_HI + 1e-9, CELL)
        self.zs = np.arange(0.0, Z_TOP + 1e-9, CELL)
        grid = np.stack(np.meshgrid(self.us, self.zs, indexing="ij"), -1).reshape(-1, 2)
        self.dist = []
        for c in self.cells:
            d = np.full(len(grid), FAR)
            for k in range(0, len(c), 1500):
                block = c[k:k + 1500]
                d = np.minimum(d, np.sqrt(((grid[:, None, :] - block[None]) ** 2).sum(-1)).min(1))
            self.dist.append(d.reshape(len(self.us), len(self.zs)))

    def clearance(self, band: int, u, z) -> np.ndarray:
        """Distance (in) from points to the field in a band, less half a cell; FAR off the slice."""
        u, z = np.asarray(u, float), np.asarray(z, float)
        fu, fz = (u - U_LO) / CELL, z / CELL
        inside = (fu >= 0) & (fu <= len(self.us) - 1) & (fz >= 0) & (fz <= len(self.zs) - 1)
        i = np.clip(np.floor(fu).astype(int), 0, len(self.us) - 2)
        j = np.clip(np.floor(fz).astype(int), 0, len(self.zs) - 2)
        a, b = np.clip(fu - i, 0, 1), np.clip(fz - j, 0, 1)
        d = self.dist[band]
        v = (d[i, j] * (1 - a) * (1 - b) + d[i + 1, j] * a * (1 - b) + d[i, j + 1] * (1 - a) * b
             + d[i + 1, j + 1] * a * b)
        return np.where(inside, v - CELL / 2, FAR)

    def stand_min(self, frame: Frame) -> float:
        """The least distance (in) from the robot's centre to the goal, driving in along the approach until the
        frame or a bumper meets the field; -inf when nothing stops it. Field already under the robot where it
        starts (the slice's far end) is not counted."""
        c = self.cells[-1]
        lo, hi = min(frame.bumper_lo, frame.bottom) - CELL / 2, max(frame.bumper_hi, frame.deck) + CELL / 2
        row = c[(c[:, 1] >= lo) & (c[:, 1] <= hi) & (c[:, 0] >= U_LO + 2 * frame.front + CELL)]
        if not len(row):
            return -np.inf
        return frame.front + CELL / 2 - row[:, 0].min()

    def to_json(self) -> dict:
        return {"bands_in": list(self.bands), "cells": [c.astype(int).tolist() for c in self.cells]}

    @classmethod
    def from_json(cls, d: dict) -> "Profile":
        return cls([np.array(c, float) for c in d["cells"]], d["bands_in"])


def profile(field, g: Goal, frame: Frame) -> Profile:
    """Slice the field mesh along a goal's approach: a grid every CELL across the widest band, each band's cells
    the ones with field anywhere across its width. What the piece goes on (a peg, tip to base) is left out."""
    us = np.arange(U_LO, U_HI + 1e-9, CELL)
    zs = np.arange(0.0, Z_TOP + 1e-9, CELL)
    bands = frame.bands
    ys = np.arange(-np.floor(bands[-1]), np.floor(bands[-1]) + 1e-9, CELL)
    h = np.r_[g.bearing, 0.0]
    side = np.array([-h[1], h[0], 0.0])
    U, Y, Z = np.meshgrid(us, ys, zs, indexing="ij")
    pts = (g.position[None, :2] + (U.reshape(-1, 1) * h[:2] + Y.reshape(-1, 1) * side[:2]) * IN)
    pts = np.c_[pts, Z.reshape(-1) * IN]
    hit = (field.distance(pts) < SURFACE_IN * IN).reshape(U.shape)
    hit[:, :, zs < Z_FLOOR] = False
    if g.base is not None:                                  # the peg the piece slides on
        local = np.stack([U, Y, Z], -1)
        a = np.array([0.0, 0.0, g.position[2] / IN])
        rel = (g.base - g.position) / IN
        b = a + np.array([rel @ h, rel @ side, rel[2]])
        t = np.clip(((local - a) @ (b - a)) / max((b - a) @ (b - a), 1e-9), 0, 1)
        hit &= np.linalg.norm(local - (a + t[..., None] * (b - a)), axis=-1) > PEG_KEEP_IN
    cells = []
    for w in bands:
        band = hit[:, np.abs(ys) <= w + 1e-9, :].any(1)
        i, j = np.nonzero(band)
        cells.append(np.c_[us[i], zs[j]])
    return Profile(cells, bands)


def record(path: Path, profiles: dict[str, Profile], gs: list[Goal]) -> None:
    """Write goals' slices to a file the tests read (no mesh needed)."""
    out = {g.name: {"marker": g.marker, "bearing": [float(v) for v in g.bearing], **profiles[g.name].to_json()}
           for g in gs}
    path.write_text(json.dumps(out, separators=(",", ":")) + "\n", encoding="utf-8")


def recorded(path: Path) -> dict[str, tuple[Profile, list[float]]]:
    """{goal name: (its slice, its bearing)} from `record`."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return {k: (Profile.from_json(v), v["bearing"]) for k, v in data.items()}


# --- link geometry ----------------------------------------------------------------------------------------------

NARROW, MID, WIDE = 0, 1, 2


@dataclass
class Link:
    name: str
    p0: np.ndarray        # (k, 2) in
    p1: np.ndarray
    radius: float
    band: int
    moving: bool          # checked against the frame and bumpers
    piece: bool = False   # the held piece: counted for the field, not for the rules


@dataclass
class Pose:
    """k configurations: their links, the held end and its way (deg)."""
    links: list[Link]
    tip: np.ndarray
    way: np.ndarray
    extra: dict = dc_field(default_factory=dict)


def down(deg) -> np.ndarray:
    """A piece leaves downward at a place pose (cxRigHolds flips it 180 deg when the beam points it up)."""
    deg = np.asarray(deg, float)
    deg = np.where(np.sin(np.radians(deg)) > 1e-9, deg + 180.0, deg)
    return (deg + 180.0) % 360.0 - 180.0


def wrap(deg) -> np.ndarray:
    """An arm angle in [-90, 270): forward, up and over the top to the back, down."""
    return (np.asarray(deg, float) + 90.0) % 360.0 - 90.0


def _seg(origin, deg, length):
    r = np.radians(deg)
    return origin + np.asarray(length, float)[..., None] * np.stack([np.cos(r), np.sin(r)], -1)


def beam_links(name: str, pivot, theta, length, eff_len, eff_h, way, piece_len, piece_r, band=NARROW) -> list[Link]:
    """An arm's beam (from 1 in behind its pivot, 3 in deep), its effector box at the tip and the held piece back
    from the tip against its way (cxArmLinks)."""
    tip = _seg(pivot, theta, length)
    out = [Link(f"{name}.beam", _seg(pivot, theta, -1.0), tip, 1.5, band, True),
           Link(f"{name}.effector", _seg(pivot, theta, length - eff_len), tip, eff_h / 2, band, True)]
    if piece_len > 0:
        out.append(Link("piece", tip, _seg(tip, way, -piece_len), piece_r, band, True, piece=True))
    return out


def points(lk: Link, n: int = 15) -> np.ndarray:
    s = np.linspace(0.0, 1.0, n)[None, :, None]
    return lk.p0[:, None, :] + s * (lk.p1 - lk.p0)[:, None, :]


def box_distance(p: np.ndarray, box) -> np.ndarray:
    x0, x1, z0, z1 = box
    dx = np.maximum(np.maximum(x0 - p[..., 0], p[..., 0] - x1), 0)
    dz = np.maximum(np.maximum(z0 - p[..., 1], p[..., 1] - z1), 0)
    return np.hypot(dx, dz)


def body(pose: Pose, frame: Frame) -> dict:
    """What the rules and the frame see at k configurations: {top, top_moving (the moving links' top), ext (past
    the perimeter, front or back), floor, bumper (moving links' clearance to the frame and bumpers, less the gap)}.
    The held piece is not the robot."""
    k = len(pose.tip)
    top, ext, top_moving = np.full(k, -np.inf), np.full(k, -np.inf), np.full(k, -np.inf)
    floor, bump = np.full(k, np.inf), np.full(k, np.inf)
    h = frame.length / 2
    for lk in pose.links:
        p = points(lk)
        if not lk.piece:
            top = np.maximum(top, p[..., 1].max(1) + lk.radius)
            if lk.moving:
                top_moving = np.maximum(top_moving, p[..., 1].max(1) + lk.radius)
            ext = np.maximum(ext, np.abs(p[..., 0]).max(1) + lk.radius - h)
        floor = np.minimum(floor, p[..., 1].min(1) - lk.radius)
        if lk.moving:
            for box in frame.boxes():
                bump = np.minimum(bump, box_distance(p, box).min(1) - lk.radius)
    return {"top": top, "top_moving": top_moving, "ext": ext, "floor": floor, "bumper": bump - frame.gap}


def field_clearance(pose: Pose, prof: Profile, x_t: np.ndarray) -> np.ndarray:
    """The least clearance (in) of every link and the piece to the field, the goal x_t in ahead of the centre."""
    out = np.full(len(x_t), FAR)
    for lk in pose.links:
        p = points(lk)
        c = prof.clearance(lk.band, p[..., 0] - x_t[:, None], p[..., 1]).min(1) - lk.radius
        out = np.minimum(out, c)
    return out


# --- chains of pieces -------------------------------------------------------------------------------------------

def _grid(**axes) -> dict:
    keys = list(axes)
    mesh = np.meshgrid(*[np.asarray(axes[k], float) for k in keys], indexing="ij")
    return {k: m.reshape(-1) for k, m in zip(keys, mesh, strict=True)}


def _take(P: dict, idx) -> dict:
    return {k: v[idx] for k, v in P.items()}


def angle_ok(way, g: Goal) -> np.ndarray:
    if g.deg is None:
        return np.ones(np.shape(way), bool)
    return np.abs((np.asarray(way) - g.deg + 180.0) % 360.0 - 180.0) <= DEG_TOL


def _cs(deg):
    """cos and sin of an axis angle, exact at the right angles (a slide straight up is exactly vertical)."""
    r = np.radians(deg)
    c, s = np.cos(r), np.sin(r)
    return np.where(np.abs(c) < 1e-12, 0.0, c), np.where(np.abs(s) < 1e-12, 0.0, s)


def _on(ax, v, u) -> np.ndarray:
    """A point v square to a slide's axis and u along it from its base: ax = (base x, base z, axis cos, sin, square
    cos, sin)."""
    bx, bz, uc, us, vc, vs = ax
    return np.stack(np.broadcast_arrays(bx + vc * v + uc * u, bz + vs * v + us * u), -1)


def _first_range(a):
    """A pivot on the frame or a slide: its angle in [-90, 270), left as it is when it already is."""
    a = np.asarray(a, float)
    return np.where((a >= -90.0) & (a < 270.0), a, wrap(a))


def _rel_range(a):
    """A pivot on a pivot: its angle from its parent in [-180, 180)."""
    a = np.asarray(a, float)
    return np.where((a >= -180.0) & (a < 180.0), a, (a + 180.0) % 360.0 - 180.0)


THETA_FINE = np.arange(-90.0, 270.0, 1.0)     # a lone pivot, swept
THETA_STOW = np.arange(-90.0, 270.0, 5.0)     # a pivot's stow tries; a way-setting pivot's when the goal has no way
THETA_SAMPLE = np.arange(-90.0, 270.0, 5.0)   # a chain's spare degree of freedom: a pivot's angle to the world
REL_STOW = np.arange(-180.0, 180.0, 15.0)     # a pivot on a pivot: its stow tries, from its parent
BASE_Z, STAGES, OVERLAP = 4.0, 2, 6.0         # cxRigDefaults' WCP elevator: base 4 in up, 2 stages, 6 in overlap
CAR_H = {"elevator": 13.5, "telescope": 8.0}  # in: the carriage (cxRigDefaults' elevator; cxElevatorSpec's)
TELE_AT = 2.0                                 # in: a telescope's base out along its pivot's link
PREFILTER_AT = 500_000                        # tries at a goal past which the tip is checked before the links
STOW_CUT_AT = 1000                            # stow tries per combination past which the cheap cut runs first
PARALLEL_DEG = 5.0                            # a wrist this near one angle to the world: a parallelogram would do


@dataclass(frozen=True)
class Joint:
    kind: str     # "pivot", "slide" or "fixed" (an effector bolted on: a size, not a joint)
    name: str     # the joint's (and its spec's) name in the concept: elevator, telescope, arm, elbow, wrist, effector
    on: str       # what it hangs on: "frame", "pivot" or "slide"
    noun: str


def parts(shape: str) -> list[Joint]:
    """A chain's joints from its shape: P a pivot, S a slide, F a fixed effector, frame out (`S-P`: an elevator with
    an arm on its carriage). Up to three moving joints; it ends in a pivot or a fixed effector (what holds the piece);
    no slide straight on a slide (one longer slide)."""
    kinds = shape.split("-")
    if (not kinds or any(k not in "PSF" or len(k) != 1 for k in kinds) or kinds[-1] == "S"
            or "F" in kinds[:-1] or sum(k != "F" for k in kinds) > 3
            or any(a == b == "S" for a, b in zip(kinds, kinds[1:])) or kinds == ["F"]):
        raise ValueError(f"no chain {shape!r}: P (pivot), S (slide) and F (fixed effector) from the frame out, "
                         "up to three moving joints, ending in P or F, no slide on a slide")
    out = []
    for i, k in enumerate(kinds):
        on = "frame" if i == 0 else {"P": "pivot", "S": "slide"}[kinds[i - 1]]
        last = i == len(kinds) - 1
        if k == "S":
            j = Joint("slide", "elevator", on, "an elevator") if on == "frame" else \
                Joint("slide", "telescope", on, "a telescope")
        elif k == "F":
            j = Joint("fixed", "effector", on, "a fixed effector")
        elif on == "frame":
            j = Joint("pivot", "arm", on, "a pivot" if not last and kinds[i + 1] == "S" else "an arm")
        elif on == "slide":
            j = Joint("pivot", "arm", on, "an arm") if out[-1].name == "elevator" else \
                Joint("pivot", "wrist", on, "a wrist")
        else:
            j = Joint("pivot", "wrist", on, "a wrist") if last else Joint("pivot", "elbow", on, "an elbow")
        out.append(j)
    return out


def describe(shape: str) -> str:
    """What a chain is: "an elevator with an arm", "a pivot with a telescope and a wrist"."""
    ps = parts(shape)
    rest = [p.noun for p in ps[1:]]
    return ps[0].noun + ("" if not rest else " with " + (rest[0] if len(rest) == 1 else
                                                         ", ".join(rest[:-1]) + " and " + rest[-1]))


ALIASES = {"arm": "P", "elevator": "S-F", "elevator_arm": "S-P"}   # the old families' names


def shape_of(name: str) -> str:
    """A shape code (or an old family's name) checked: a chain `parts` takes, with a grid of sizes."""
    s = ALIASES.get(name, name)
    parts(s)
    if s not in GRIDS:
        raise ValueError(f"no grid for {s} (have: {', '.join(GRIDS)})")
    return s


_r = np.arange
PD = _r(0.0, 180.0, 15.0)
# the sizes each shape sweeps, in order (the first three are the old families' grids, unchanged)
GRIDS = {
    "P": {"arm.x": _r(-10.0, 10.1, 2.5), "arm.z": _r(8.0, 40.1, 2.0), "arm.length": _r(12.0, 40.1, 2.0), "pd": PD},
    "S-F": {"elevator.x": _r(-6.0, 6.1, 3.0), "effector.dx": [0.0, 3.0, 6.0, 9.0], "effector.dz": [-4.0, 0.0, 4.0, 8.0],
            "effector.length": [4.0, 6.0, 8.0, 10.0], "effector.deg": _r(-90.0, 90.1, 7.5), "pd": [0.0]},
    "S-P": {"elevator.x": _r(-6.0, 6.1, 3.0), "arm.dx": [0.0, 3.0, 5.5, 8.0], "arm.dz": [0.0, 3.65, 7.0],
            "arm.length": _r(10.0, 26.1, 2.0), "pd": PD},
    "P-P": {"arm.x": _r(-8.0, 8.1, 4.0), "arm.z": _r(8.0, 40.1, 8.0), "arm.length": _r(12.0, 36.1, 6.0),
            "wrist.length": [4.0, 8.0, 12.0], "pd": PD},
    "P-S-F": {"arm.x": _r(-8.0, 8.1, 4.0), "arm.z": _r(6.0, 22.1, 4.0), "telescope.tube": [20.0, 26.0, 32.0],
              "effector.dx": [0.0, 3.0], "effector.length": [4.0, 8.0], "effector.deg": _r(-90.0, 90.1, 15.0),
              "pd": [0.0]},
    "P-S-P": {"arm.x": _r(-8.0, 8.1, 4.0), "arm.z": _r(6.0, 22.1, 4.0), "telescope.tube": [20.0, 26.0, 32.0],
              "wrist.dx": [0.0, 3.0], "wrist.length": [6.0, 10.0, 14.0, 18.0], "pd": PD},
    "S-P-P": {"elevator.x": _r(-6.0, 6.1, 6.0), "arm.dx": [0.0, 4.0], "arm.dz": [0.0, 6.0],
              "arm.length": [8.0, 14.0, 20.0], "wrist.length": [4.0, 8.0, 12.0], "pd": PD},
    "P-P-P": {"arm.x": _r(-8.0, 8.1, 8.0), "arm.z": _r(10.0, 40.1, 10.0), "arm.length": [12.0, 20.0, 28.0],
              "elbow.length": [8.0, 14.0, 20.0], "wrist.length": [4.0, 8.0], "pd": PD},
}
SHAPES = tuple(GRIDS)


class Chain:
    """A concept as a chain of joints in the side plane (`parts`): its sizes on a grid, its joints' values for a
    goal, and its links at given values. Joint values are a slide's travel (in) and a pivot's angle (deg) from its
    parent's link (from level for a pivot on the frame or on an elevator's carriage), as a concept's joints take
    them."""
    EFF_LEN, EFF_H = 6.0, 5.0      # cxRigDefaults' claw

    def __init__(self, shape: str, frame: Frame, rules: Rules, piece_len: float = 0.0, piece_r: float = 0.0,
                 tilts=TILTS):
        self.shape = shape_of(shape)
        self.tilts = tuple(float(t) for t in tilts)
        self.parts = parts(self.shape)
        self.name = describe(self.shape)
        self.frame, self.rules, self.piece_len, self.piece_r = frame, rules, piece_len, piece_r
        self.joints = tuple(j.name for j in self.parts if j.kind != "fixed")
        self.pivots = [j for j in self.parts if j.kind == "pivot"]
        self.slides = [j for j in self.parts if j.kind == "slide"]
        self.fixed_way = not self.pivots          # the held piece keeps one angle in every pose

    # sizes
    def grid(self) -> dict:
        """The shape's sizes (`GRIDS`), with a slide on the frame swept over `tilts` (none added at tilt 0 alone, so
        the old shapes' grids are unchanged)."""
        if self.shape not in GRIDS:
            raise ValueError(f"no grid for {self.shape} (have: {', '.join(GRIDS)})")
        axes = dict(GRIDS[self.shape])
        first = self.parts[0]
        if first.kind == "slide" and self.tilts != (0.0,):
            axes = {k: v for k, v in axes.items() if k == f"{first.name}.x"} | {f"{first.name}.tilt": self.tilts} \
                | {k: v for k, v in axes.items() if k != f"{first.name}.x"}
        return _grid(**axes)

    @staticmethod
    def size(P: dict, j: Joint, key: str, default: float = 0.0):
        return P.get(f"{j.name}.{key}", default)

    def base_z(self, P: dict, j: Joint):
        """A slide on the frame's base height: BASE_Z, raised when it leans by what its mast's corner dips (it leans
        about its base, as the FeatureScript draws it: a 1 in tube's corner drops sin t + 1 - cos t)."""
        t = np.radians(self.size(P, j, "tilt"))
        return BASE_Z + np.abs(np.sin(t)) + 1.0 - np.cos(t)

    def tube(self, j: Joint, P: dict):
        """A slide's tube: an elevator's as tall as the starting height allows, a telescope's a size."""
        return self.rules.start - self.base_z(P, j) - 1.0 if j.on == "frame" else P[f"{j.name}.tube"]

    def travel(self, j: Joint, P: dict):
        """The most travel the tubes take (the block's carriage_room_in and stage overlap both >= 0)."""
        t = self.tube(j, P)
        return STAGES * np.minimum(t - 1.0 - CAR_H[j.name], t - 1.0 - OVERLAP)

    def reach(self, P: dict):
        """(base x, base z, the most any point of the chain is from its base) per combination: a bound for pruning."""
        first = self.parts[0]
        bx = P[f"{first.name}.x"]
        bz = P[f"{first.name}.z"] if first.kind == "pivot" else np.zeros_like(bx) + self.base_z(P, first)
        total = np.zeros_like(bx)
        for i, j in enumerate(self.parts):
            if j.kind == "slide":
                nxt = self.parts[i + 1]
                total = total + STAGES + CAR_H[j.name] + self.travel(j, P) + 1.0 + np.abs(self.size(P, nxt, "dx")) \
                    + np.abs(self.size(P, nxt, "dz")) + (TELE_AT if j.on == "pivot" else 0.0)
            elif i + 1 < len(self.parts) and self.parts[i + 1].kind == "slide":
                continue
            else:
                total = total + P[f"{j.name}.length"]
        return bx, bz, total

    def reaches(self, P: dict, g: Goal, x_min: float) -> np.ndarray:
        """Combinations whose links, at their longest, could put the held end at the goal's height ahead of where
        the field stops the bumpers (a bound: what it drops cannot reach)."""
        bx, bz, total = self.reach(P)
        x_lo = self._x_lo(g, x_min)
        dx = np.maximum(x_lo - bx, 0.0) if np.isfinite(x_lo) else np.zeros_like(bx)
        dz = np.maximum(np.maximum(g.z_lo - bz, bz - g.z_hi), 0.0)
        return np.hypot(dx, dz) <= total + 1e-6

    def _x_lo(self, g: Goal, x_min: float) -> float:
        """The least x of the held end that can reach the goal: the robot stands no closer than x_min (and behind a
        piece on the carpet)."""
        lo = x_min
        if g.floor:
            lo = max(lo, self.frame.front + g.radius)
        return lo + g.u_lo

    # the chain at given values
    def _walk(self, P: dict, V: dict, absolute: bool, links: bool = False):
        """The held end (x, z), the last link's angle, each slide's axis angle and (links=True) the links, at joint
        values V (absolute: a pivot's value is its angle to the world). Arrays broadcast."""
        R = 0.0
        mount = None
        out, betas, marks = [], {}, []
        tip = None
        moving_base = False
        for i, j in enumerate(self.parts):
            last = i == len(self.parts) - 1
            if j.kind == "slide":
                if j.on == "frame":
                    bx, bz = P[f"{j.name}.x"], self.base_z(P, j)
                    beta = 90.0 - self.size(P, j, "tilt")
                else:
                    c, s = _cs(R)
                    bx, bz = mount[0] + TELE_AT * c, mount[1] + TELE_AT * s
                    beta = R
                betas[j.name] = beta
                uc, us = _cs(beta)
                vc, vs = us, -uc                      # square to the axis: forward when it stands up
                sv = V[j.name]
                carh = CAR_H[j.name]
                ucar = STAGES + carh / 2 + sv
                nxt = self.parts[i + 1]
                dx, dz = self.size(P, nxt, "dx"), self.size(P, nxt, "dz")
                mount = (bx + vc * (1.0 + dx) + uc * (ucar + dz), bz + vs * (1.0 + dx) + us * (ucar + dz))
                marks.append((mount[0], mount[1], 1.5))
                if links:
                    tube = self.tube(j, P)
                    top = tube - 1.0 + sv * (STAGES - 1) / STAGES
                    ax = (bx, bz, uc, us, vc, vs)
                    out += [Link(f"{j.name}.mast", _on(ax, 0.0, np.ones_like(np.asarray(top, float))),
                                 _on(ax, 0.0, top), 1.0, MID, moving_base),
                            Link(f"{j.name}.carriage", _on(ax, 1.0, ucar - carh / 2), _on(ax, 1.0, ucar + carh / 2),
                                 1.5, MID, moving_base)]
                continue
            origin = (P[f"{j.name}.x"], P[f"{j.name}.z"]) if j.on == "frame" else mount
            if j.kind == "fixed":
                alpha = R + P[f"{j.name}.deg"]
            else:
                alpha = V[j.name] if absolute else R + V[j.name]
                moving_base = True
            R = alpha
            if not last and self.parts[i + 1].kind == "slide":
                mount = origin                        # a telescope starts on its pivot
                continue
            L = P[f"{j.name}.length"]
            r = np.radians(alpha)
            tip = (origin[0] + L * np.cos(r), origin[1] + L * np.sin(r))
            marks.append((tip[0], tip[1], self.EFF_H / 2 if last else 1.5))
            if links:
                o = np.stack(np.broadcast_arrays(*origin), -1)
                if last:
                    way = down(alpha + P["pd"])
                    out += beam_links(j.name, o, alpha, L, self.EFF_LEN, self.EFF_H, way, self.piece_len,
                                      self.piece_r)
                else:
                    out.append(Link(f"{j.name}.beam", _seg(o, alpha, -1.0), _seg(o, alpha, L), 1.5, NARROW, True))
            mount = tip
        return tip, R, betas, out, marks

    def fk(self, P: dict, J: dict) -> Pose:
        tip, end, _, links, _ = self._walk(P, J, absolute=False, links=True)
        return Pose(links, np.stack(np.broadcast_arrays(*tip), -1), down(end + P["pd"]))

    def angles(self, P: dict, J: dict) -> dict:
        """Each pivot's (and fixed effector's) angle to the world at joint values J."""
        R, out = 0.0, {}
        for j in self.parts:
            if j.kind == "pivot":
                R = R + J[j.name]
            elif j.kind == "fixed":
                R = R + P[f"{j.name}.deg"]
            if j.kind != "slide":
                out[j.name] = R
        return out

    def relative(self, A: dict) -> dict:
        """Absolute pivot angles to joint values (the first pivot's from level, later ones' from their parent)."""
        out, prev = {}, None
        for j in self.pivots:
            a = A[j.name]
            out[j.name] = _first_range(a) if prev is None else _rel_range(a - prev)
            prev = a
        return out

    # joint values for a goal
    def candidates(self, P: dict, g: Goal, x_min: float = -np.inf) -> tuple[np.ndarray, dict]:
        """(combo index, joint values) of configurations whose held end is at the goal's height with its way."""
        n = len(next(iter(P.values())))
        Pc = {k: np.asarray(v)[:, None] for k, v in P.items()}
        if len(self.pivots) == 1 and not self.slides:            # a lone pivot sets height and way: swept
            p = self.pivots[0]
            th = np.broadcast_to(THETA_FINE, (n, len(THETA_FINE)))
            tip, end, _, _, _ = self._walk(Pc, {p.name: th}, absolute=True)
            way = down(end + Pc["pd"])
            i, j = np.nonzero((tip[1] >= g.z_lo) & (tip[1] <= g.z_hi) & angle_ok(way, g))
            return i, {p.name: th[i, j]}
        setter = self.pivots[-1] if self.pivots else None
        solver = self.slides[0] if self.slides else self.pivots[0]
        sampled = [p for p in self.pivots if p is not setter and p is not solver]
        m_way = 1
        if setter is not None:
            m_way = 2 * len(np.arange(-DEG_TOL, DEG_TOL + 1e-9, 2.5)) if g.deg is not None else len(THETA_STOW)
        m = m_way * len(THETA_SAMPLE) ** len(sampled) * (2 if solver.kind == "pivot" else 1)
        prefilter = n * m > PREFILTER_AT
        x_lo = self._x_lo(g, x_min)
        step = max(1, 2_000_000 // max(m, 1))
        ci, Js = [], {k: [] for k in self.joints}
        for s0 in range(0, n, step):
            sl = slice(s0, s0 + step)
            i, J = self._solve(_take(Pc, sl), g, setter, solver, sampled, x_lo if prefilter else -np.inf)
            ci.append(i + s0)
            for k in Js:
                Js[k].append(J[k])
        return np.concatenate(ci), {k: np.concatenate(v) for k, v in Js.items()}

    def _solve(self, Pc: dict, g: Goal, setter, solver, sampled, x_lo: float):
        n = len(Pc["pd"])
        axes = []
        for p in sampled:
            axes.append((p.name, np.broadcast_to(THETA_SAMPLE, (n, len(THETA_SAMPLE)))))
        if setter is not None:
            if g.deg is not None:      # the goal's way from either end of the beam, every 2.5 deg within DEG_TOL
                off = np.arange(-DEG_TOL, DEG_TOL + 1e-9, 2.5)
                eff = Pc["effector.deg"] if self.parts[-1].kind == "fixed" else 0.0
                base = g.deg - Pc["pd"] - eff
                vals = wrap(np.concatenate(np.broadcast_arrays(base + off, base + 180.0 + off), 1))
            else:
                vals = np.broadcast_to(THETA_STOW, (n, len(THETA_STOW)))
            axes.append((setter.name, vals))
        m = int(np.prod([a.shape[1] for _, a in axes])) if axes else 1
        cols = np.arange(m)
        inner = m
        V = {}
        for name, a in axes:
            inner //= a.shape[1]
            V[name] = a[:, (cols // inner) % a.shape[1]]
        zero = np.zeros((n, m))
        V[solver.name] = zero
        tip, end, betas, _, _ = self._walk(Pc, V, absolute=True)
        tx, tz = np.broadcast_to(tip[0], (n, m)), np.broadcast_to(tip[1], (n, m))
        if solver.kind == "slide":
            bc, bs = _cs(np.broadcast_to(betas[solver.name], (n, m)))
            with np.errstate(divide="ignore", invalid="ignore"):
                s = np.where(np.abs(bs) > 0.1, (g.z - tz) / np.where(bs == 0, 1.0, bs), np.nan)
            ok = np.isfinite(s) & (s >= 0) & (s <= np.broadcast_to(self.travel(solver, Pc), (n, m)))
            V[solver.name] = s
            tx = tx + np.nan_to_num(s) * bc
            way = down(np.broadcast_to(end, (n, m)) + Pc["pd"])
        else:                          # the first pivot of a chain of pivots: L sin(a) makes up the height
            L = np.broadcast_to(Pc[f"{solver.name}.length"], (n, m))
            x = (g.z - tz) / L
            a1 = np.degrees(np.arcsin(np.clip(x, -1.0, 1.0)))
            fit = np.abs(x) <= 1.0
            V = {k: np.concatenate([np.broadcast_to(v, (n, m))] * 2, 1) for k, v in V.items()}
            roots = np.concatenate([a1, 180.0 - a1], 1)
            V[solver.name] = roots
            tx = np.concatenate([tx - L + L * np.cos(np.radians(a1)), tx - L + L * np.cos(np.radians(180.0 - a1))], 1)
            ok = np.concatenate([fit, fit], 1)
            # the last link's angle: the setter's (or a sampled pivot's) unless the solver is the last pivot
            end_abs = self.angles_abs(Pc, V)
            way = down(end_abs + Pc["pd"])
        ok &= angle_ok(way, g)
        if np.isfinite(x_lo):
            ok &= tx >= x_lo - 1e-9
        i, j = np.nonzero(ok)
        A = {k: v[i, j] for k, v in V.items()}
        J = self.relative({p.name: A[p.name] for p in self.pivots})
        for sd in self.slides:
            J[sd.name] = A[sd.name]
        return i, J

    def angles_abs(self, Pc: dict, V: dict):
        """The last link's angle to the world from absolute pivot angles."""
        a = V[self.pivots[-1].name]
        return a + Pc["effector.deg"] if self.parts[-1].kind == "fixed" else a

    def stow_fits(self, P: dict, J: dict) -> np.ndarray:
        """Stow tries whose joints and held end (each with its link's radius) are under the starting height and
        inside the starting overhang: what the links cannot do better than (a cheap cut before building them)."""
        _, _, _, _, marks = self._walk(P, J, absolute=False)
        ok = np.ones(len(next(iter(J.values()))), bool)
        for x, z, r in marks:
            over = np.abs(x) + r - self.frame.length / 2
            ok &= (z + r <= self.rules.start + 1e-9) & (over <= self.rules.overhang + 1e-9)
        return ok

    def stow(self, P: dict) -> tuple[np.ndarray, dict]:
        """Stow tries per combination: slides down, the first pivot every 5 deg, later pivots every 15 deg."""
        n = len(next(iter(P.values())))
        axes = [(p.name, THETA_STOW if k == 0 else REL_STOW) for k, p in enumerate(self.pivots)]
        m = int(np.prod([len(a) for _, a in axes])) if axes else 1
        cols = np.arange(m)
        inner = m
        J = {}
        for name, a in axes:
            inner //= len(a)
            J[name] = np.tile(a[(cols // inner) % len(a)], n)
        for sd in self.slides:
            J[sd.name] = np.zeros(n * m)
        return np.repeat(np.arange(n), m), J

    def motion_between(self, P: dict, a: dict, b: dict) -> np.ndarray:
        """Inches a move takes from values a to b (a slide's travel; a pivot's angle counted at the end of what it
        carries)."""
        tot = 0.0
        for i, j in enumerate(self.parts):
            if j.kind == "slide":
                tot = tot + np.abs(a[j.name] - b[j.name])
            elif j.kind == "pivot":
                tot = tot + self.lever(P, i) * np.radians(np.abs(a[j.name] - b[j.name]))
        return tot

    def lever(self, P: dict, i: int):
        lever = 0.0
        for k in range(i, len(self.parts)):
            j = self.parts[k]
            if j.kind == "slide":
                lever = lever + TELE_AT + self.tube(j, P)
            elif k + 1 < len(self.parts) and self.parts[k + 1].kind == "slide":
                continue
            else:
                lever = lever + P[f"{j.name}.length"]
        return lever

    def slack(self, P: dict, J: dict) -> np.ndarray:
        """The travel left at the top, the least over the chain's slides (FAR with none)."""
        out = np.full(len(next(iter(J.values()))), FAR)
        for sd in self.slides:
            out = np.minimum(out, self.travel(sd, P) - J[sd.name])
        return out

    def summary(self, P: dict, i: int) -> dict:
        return {k: float(v[i]) for k, v in P.items()}


# --- the search -------------------------------------------------------------------------------------------------

def _best_per(combo: np.ndarray, score: np.ndarray, n: int) -> np.ndarray:
    """Per combo, the index of its best-scoring entry (-1 for none)."""
    out = np.full(n, -1)
    if not len(combo):
        return out
    order = np.lexsort((-score, combo))
    first = np.r_[True, combo[order][1:] != combo[order][:-1]]
    out[combo[order][first]] = order[first]
    return out


CHECKS = ("height and way", "the stand (the field stops the bumpers short of where it reaches)",
          "the field (a link or the piece in it)", "the bumper gap", "the extension limit", "the in-match height",
          "the floor")


def evaluate(fam: "Chain", P: dict, idx: np.ndarray, J: dict, g: Goal, prof: Profile | None, x_min: float,
             chunk: int = 40000) -> dict:
    """Every configuration at a goal: {x_t, field, bumper, ext, height, ok, score, fail (first check it fails)}."""
    k = len(idx)
    out = {key: np.empty(k) for key in ("x_t", "field", "bumper", "ext", "height", "floor", "short", "score")}
    out["fail"] = np.zeros(k, int)
    for s in range(0, k, chunk):
        sl = slice(s, s + chunk)
        Pi, Ji = _take(P, idx[sl]), {kk: v[sl] for kk, v in J.items()}
        pose = fam.fk(Pi, Ji)
        b = body(pose, fam.frame)
        tx = pose.tip[:, 0]
        x_t = np.maximum(tx - g.u_hi, x_min)                       # stand as close as the goal and field allow
        if g.floor:
            x_t = np.maximum(x_t, fam.frame.front + g.radius)
        reach = (tx - x_t >= g.u_lo - 1e-9) & (tx - x_t <= g.u_hi + 1e-9)
        fc = field_clearance(pose, prof, x_t) if prof is not None else np.full(len(x_t), FAR)
        height = (fam.rules.height - b["top"]) if fam.rules.height is not None else np.full(len(x_t), FAR)
        ext = fam.rules.ext - b["ext"]
        fail = np.select([~reach, fc < 0, b["bumper"] < 0, ext < 0, height < 0, b["floor"] < 0],
                         [2, 3, 4, 5, 6, 7], 0)
        out["x_t"][sl], out["field"][sl], out["bumper"][sl] = x_t, fc, b["bumper"]
        out["ext"][sl], out["height"][sl], out["fail"][sl] = ext, height, fail
        out["floor"][sl], out["short"][sl] = b["floor"], np.maximum(x_t - tx + g.u_lo, tx - x_t - g.u_hi)
        out["score"][sl] = np.minimum.reduce([np.minimum(v, MARGIN_CAP) for v in (fc, b["bumper"], ext, height)])
    out["ok"] = out["fail"] == 0
    return out


def stow_eval(fam: "Chain", P: dict, idx: np.ndarray, J: dict) -> dict:
    """Stow configurations: under the starting height, inside the starting overhang, the bumpers cleared. Ranked
    on the moving links' height (an elevator's tubes are as tall as the start allows, by construction)."""
    pose = fam.fk(_take(P, idx), J)
    b = body(pose, fam.frame)
    height = fam.rules.start - b["top"]
    over = fam.rules.overhang - b["ext"]
    score = np.minimum.reduce([np.minimum(v, MARGIN_CAP) for v in (fam.rules.start - b["top_moving"], over,
                                                                    b["bumper"])])
    ok = (height >= 0) & (over >= 0) & (b["bumper"] >= 0) & (b["floor"] >= 0)
    return {"ok": ok, "score": score, "height": height, "overhang": over, "bumper": b["bumper"]}


@dataclass
class Result:
    family: str           # the chain's shape (`S-P`)
    sizes: dict
    poses: dict           # pose name -> {joint values, tip, way, stand_in (bumper face to goal), stand (field)}
    margins: dict
    score: float
    motion: float
    warnings: list = dc_field(default_factory=list)
    goals: list = dc_field(default_factory=list)
    notes: list = dc_field(default_factory=list)

    @property
    def name(self) -> str:
        return describe(self.family)


@dataclass
class Outcome:
    family: str
    results: list
    combos: int
    seconds: float
    why: str = ""

    @property
    def name(self) -> str:
        return describe(self.family)


def pose_names(gs: list[Goal]) -> list[str]:
    picks = [g for g in gs if g.use == "pickup"]
    out = []
    for g in gs:
        if g.use == "pickup":
            out.append("intake" if len(picks) == 1 else f"intake_{g.name}")
        else:
            out.append(g.name)
    return out


def _stow_best(fam: Chain, P: dict, live: np.ndarray, chunk: int = 200_000):
    """The best stow configuration per live combo: (found, joint values, stow_eval's fields at it) per live combo,
    in chunks of tries."""
    m = len(fam.stow(_take(P, live[:1]))[0]) if len(live) else 1
    step = max(1, chunk // max(m, 1))
    found = np.zeros(len(live), bool)
    J = {k: np.zeros(len(live)) for k in fam.joints}
    st = {k: np.zeros(len(live)) for k in ("ok", "score", "height", "overhang", "bumper")}
    near = None                 # the nearest miss (height, overhang, bumper) when none stows
    for s0 in range(0, len(live), step):
        sl = np.arange(s0, min(s0 + step, len(live)))
        Pl = _take(P, live[sl])
        si, SJ = fam.stow(Pl)
        if m > STOW_CUT_AT and near is not None:        # many tries: the ones that can't fit are cut first
            keep = fam.stow_fits(_take(Pl, si), SJ)
            if not keep.any():
                continue
            si, SJ = si[keep], {k: v[keep] for k, v in SJ.items()}
        ev = stow_eval(fam, Pl, si, SJ)
        best = _best_per(si[ev["ok"]], ev["score"][ev["ok"]], len(sl))
        got = best >= 0
        idx = np.flatnonzero(ev["ok"])[best[got]]
        found[sl[got]] = True
        for k in J:
            J[k][sl[got]] = SJ[k][idx]
        for k in st:
            st[k][sl[got]] = ev[k][idx]
        worst = np.minimum.reduce([ev["height"], ev["overhang"], ev["bumper"]])
        k = int(np.argmax(worst))
        if near is None or worst[k] > near[0]:
            near = (worst[k], ev["height"][k], ev["overhang"][k], ev["bumper"][k])
    return found, J, st, near


def run(fam: Chain, gs: list[Goal], profiles: dict[str, Profile | None], top: int = 3) -> Outcome:
    """Sweep one chain against every goal; the best `top` geometries (or why there are none)."""
    import time
    t0 = time.perf_counter()
    P = fam.grid()
    n = len(next(iter(P.values())))
    alive = np.ones(n, bool)
    chosen, scores = {}, np.full(n, np.inf)
    names = pose_names(gs)
    x_mins = {g.name: (profiles[g.name].stand_min(fam.frame) if profiles.get(g.name) is not None else -np.inf)
              for g in gs}
    for g in gs:                # what the links can't reach at their longest is dropped before any solving
        alive &= fam.reaches(P, g, x_mins[g.name])
    if not alive.any():
        return Outcome(fam.shape, [], n, time.perf_counter() - t0,
                       "no size is long enough to reach every goal ahead of where the field stops the bumpers")
    # the goals with a way in first: they cut the sizes down before the free ones, which take many tries each
    for g, pname in sorted(zip(gs, names, strict=True), key=lambda t: t[0].deg is None):
        prof = profiles.get(g.name)
        x_min = x_mins[g.name]
        live = np.flatnonzero(alive)
        Pl = _take(P, live)
        ci, J = fam.candidates(Pl, g, x_min)
        if not len(ci):
            way = f"within {DEG_TOL:g} deg of {g.deg:.0f} deg" if g.deg is not None else "any way"
            degs = sorted({round(x.deg) for x in gs if x.deg is not None})
            hint = (f"; its effector keeps one angle and the goals need {', '.join(map(str, degs))} deg: a "
                    "wrist (S-P, an elevator with an arm) or a drop tolerance" if fam.fixed_way and degs
                    and degs[-1] - degs[0] > 2 * DEG_TOL else "")
            return Outcome(fam.shape, [], n, time.perf_counter() - t0,
                           f"{g.name}: no size reaches its height with its way ({way}){hint}")
        ev = evaluate(fam, Pl, ci, J, g, prof, x_min)
        ok = ev["ok"]
        best = _best_per(ci[ok], ev["score"][ok], len(live))
        got = best >= 0
        if not got.any():
            # the check the tries got furthest through, and by how much the nearest misses it
            far = int(ev["fail"].max())
            at = ev["fail"] == far
            by = {2: ev["short"], 3: -ev["field"], 4: -ev["bumper"], 5: -ev["ext"], 6: -ev["height"],
                  7: -ev["floor"]}[far][at].min()
            return Outcome(fam.shape, [], n, time.perf_counter() - t0,
                           f"{g.name}: no size gets past {CHECKS[far - 1]} ({at.sum()} of {len(ci)} tries get "
                           f"that far; the nearest misses by {by:.1f} in)")
        okidx = np.flatnonzero(ok)[best[got]]
        combos = live[got]
        chosen[pname] = (combos, {k: v[okidx] for k, v in J.items()}, {k: ev[k][okidx] for k in ev}, g)
        scores[combos] = np.minimum(scores[combos], ev["score"][okidx])
        mask = np.zeros(n, bool)
        mask[combos] = True
        alive &= mask
    # stow: the best stow configuration per surviving combo
    live = np.flatnonzero(alive)
    got, stowJ, st, near = _stow_best(fam, P, live)
    if not got.any():
        return Outcome(fam.shape, [], n, time.perf_counter() - t0,
                       f"{len(live)} sizes reach every goal but none stows under {fam.rules.start:g} in inside "
                       f"the frame perimeter with the bumpers cleared (the nearest: {-near[1]:+.1f} in over "
                       f"the start height, {-near[2]:+.1f} in past the perimeter, "
                       f"{-near[3]:+.1f} in into the bumper gap)")
    live = live[got]
    stowJ = {k: v[got] for k, v in stowJ.items()}
    st = {k: v[got] for k, v in st.items()}
    # per surviving combo: its rows in each pose's choice
    rows = {}
    for pname, (combos, _, _, _) in chosen.items():
        where = {c: r for r, c in enumerate(combos)}
        rows[pname] = np.array([where[c] for c in live])
    total = np.minimum(scores[live], st["score"])
    motion = np.zeros(len(live))
    travel = np.full(len(live), FAR)
    Ps = _take(P, live)
    for pname, (_, J, _, _) in chosen.items():
        Jp = {k: v[rows[pname]] for k, v in J.items()}
        motion += fam.motion_between(Ps, stowJ, Jp)
        travel = np.minimum(travel, fam.slack(Ps, Jp))
    total = np.minimum(total, np.minimum(travel, MARGIN_CAP))
    # the best by margin, then least motion; a geometry whose moves need ordering (the build can't) after one that
    # doesn't, among the first few dozen (path_warnings is cheap)
    order = np.lexsort((motion, -total))[:max(top, ORDER_LOOK)]
    results = []
    for o in order:
        c = live[o]
        res = Result(fam.shape, fam.summary(P, c), {}, {}, float(total[o]), float(motion[o]),
                     goals=[g.name for g in gs])
        res.poses["stow"] = {k: float(v[o]) for k, v in stowJ.items()}
        m = {"stow_in": float(st["height"][o]), "stow_overhang_in": float(st["overhang"][o]),
             "field_in": FAR, "bumper_in": float(st["bumper"][o]), "extension_in": FAR}
        for pname in names:
            _, J, ev, g = chosen[pname]
            r = rows[pname][o]
            res.poses[pname] = {k: float(v[r]) for k, v in J.items()} | {
                "x_t": float(ev["x_t"][r]), "stand": g.stand(float(ev["x_t"][r])),
                "gap_in": float(ev["x_t"][r] - fam.frame.front), "goal": g.name, "marker": g.marker,
                "z": g.z, "deg": g.deg}
            m["field_in"] = min(m["field_in"], float(ev["field"][r]))
            m["bumper_in"] = min(m["bumper_in"], float(ev["bumper"][r]))
            m["extension_in"] = min(m["extension_in"], float(ev["ext"][r]))
        if fam.slides:
            m["travel_in"] = float(travel[o])
        res.margins = m
        res.warnings = path_warnings(fam, P, c, res)
        res.notes = parallel_notes(fam, res, names)
        results.append(res)
    free = [r for r in results if not needs_order(r)]
    results = (free + [r for r in results if needs_order(r)])[:top]
    return Outcome(fam.shape, results, n, time.perf_counter() - t0)


ORDER = "order the moves"     # a path warning's last words: the build sweeps the joints together, so it collides


def path_warnings(fam: Chain, P: dict, c: int, res: Result) -> list[str]:
    """Moving the joints together, as the build sweeps them (cxRigSweep): from stow to each pose, and each pose to
    the next and back to stow (cxMoves, the poses in their order): where a link comes within the bumper gap, goes
    below the floor or past the extension limit. The rig can't move joints one after another, so such a result
    needs its moves ordered by hand and ranks below one that doesn't (`ranked`)."""
    out = []
    Pc = _take(P, np.array([c]))
    s = np.linspace(0, 1, STEPS + 1)[1:-1]
    names = list(res.poses)
    moves = [("stow", p) for p in names if p != "stow"]
    moves += [m for m in zip(names, names[1:] + names[:1], strict=True) if m not in moves and m[0] != m[1]]
    for a, b in moves:
        va, vb = res.poses[a], res.poses[b]
        J = {j: va[j] + s * (vb[j] - va[j]) for j in fam.joints}
        bd = body(fam.fk(_take(Pc, np.zeros(len(s), int)), J), fam.frame)
        what = []
        if bd["bumper"].min() < 0:
            what.append(f"comes {bd['bumper'].min() + fam.frame.gap:.1f} in from the frame or bumpers (gap "
                        f"{fam.frame.gap:g} in)")
        if bd["floor"].min() < 0:
            what.append(f"goes {-bd['floor'].min():.1f} in below the floor")
        if (fam.rules.ext - bd["ext"]).min() < 0:
            what.append(f"reaches {bd['ext'].max():.1f} in past the frame (limit {fam.rules.ext:g})")
        if what:
            out.append(f"{a} to {b} with the joints together {', '.join(what)}: {ORDER}")
    return out


def needs_order(r: Result) -> bool:
    """Its moves collide unless its joints move one after another (path_warnings)."""
    return any(w.endswith(ORDER) for w in r.warnings)


def parallel_notes(fam: Chain, res: Result, goal_poses: list[str]) -> list[str]:
    """A pivot on a pivot whose link keeps (about) one angle to the world at every goal: a parallelogram four-bar
    could hold it there instead of a motor."""
    out = []
    P = {k: np.array([v]) for k, v in res.sizes.items()}
    for j in fam.pivots:
        if j.on != "pivot":
            continue
        a = np.array([float(fam.angles(P, {k: np.array([res.poses[p][k]]) for k in fam.joints})[j.name][0])
                      for p in goal_poses])
        spread = np.abs((a[:, None] - a[None, :] + 180.0) % 360.0 - 180.0).max()
        if spread <= PARALLEL_DEG:
            out.append(f"the {j.name} holds within {spread:.1f} deg of {wrap(a[0]):.0f} deg to the world at every "
                       "goal: a parallelogram four-bar could replace the wrist motor")
    return out


# --- what a concept file sets -----------------------------------------------------------------------------------

def _n(v: float) -> str:
    return f"{v:.4g}" if abs(v - round(v)) > 1e-4 else str(int(round(v)))


def _values(vals: dict) -> str:
    return "{ " + ", ".join(f'"{p}" : {_n(v)}' for p, v in vals.items()) + " }"


def _range(vals: dict) -> tuple[float, float]:
    return float(np.floor(min(vals.values()) - 5)), float(np.ceil(max(vals.values()) + 5))


def _limits(rl: Rules) -> list[str]:
    """The game's limits (its pack's rules.yaml), which FeatureScript cannot read: cxRigDefaults() has the library's
    18 in extension and 42 in start height, and verdict refuses a concept whose start height differs."""
    out = [f"d.startMax = {_n(rl.start)} * inch;   // the game's rules: starting_height_max",
           f"d.extMax = {_n(rl.ext)} * inch;   // extension_max"]
    if rl.height is not None:
        out.append(f"d.heightMax = {_n(rl.height)} * inch;   // height_max")
    return out


def _common(res: Result, frame: Frame, rl: Rules) -> list[str]:
    places = [p for p, v in res.poses.items() if p != "stow" and "goal" in v]
    first = res.poses[places[0]] if places else None
    out = [f'd.poses = [{", ".join(chr(34) + p + chr(34) for p in res.poses)}];',
           'd.startPose = "stow";'] + _limits(rl)
    if frame.length != 26.0 or frame.width != 26.0:
        out.append(f"d.length = {_n(frame.length)} * inch;\nd.width = {_n(frame.width)} * inch;")
    targets = {p: res.poses[p] for p in places if not p.startswith("intake")}
    if targets:
        out.append("d.targets = { " + ", ".join(f'"{p}" : w({_n(v["x_t"])}, 0, {_n(v["z"])})'
                                                for p, v in targets.items()) + " };")
        degs = {p: v["deg"] for p, v in targets.items() if v.get("deg") is not None}
        if degs:
            out.append("d.targetDeg = { " + ", ".join(f'"{p}" : {_n(-d)}' for p, d in degs.items()) + " };")
    if first:
        x, y, hdg = first["stand"]
        out.append(f"d.standX = {x:.4f} * meter;   // {first['goal']} ({first['marker']})\n"
                   f"d.standY = {y:.4f} * meter;\nd.heading = {hdg:.1f} * degree;")
    return out


def keys(res: Result, frame: Frame, rl: Rules, family: Chain | None = None) -> str:
    """The lines a concept file sets over `cxRigDefaults()` for a result (docs/kickoff_onshape.md, step 3): the limits
    (`rl`, from `rules(game)`); a slide on the frame is `d.elevator`; pivots, telescopes (an elevator spec on an arm)
    and a fixed effector are `d.arms` in chain order; the last arm holds the piece (pieceDeg, exitPoses)."""
    ch = family or Chain(res.family, frame, rl)
    s = res.sizes
    places = [p for p, v in res.poses.items() if p != "stow" and "intake" not in p]
    head = [f"// geometry search: {res.family} ({res.name}), margin {res.score:.1f} in ("
            + ", ".join(f"{k} {v:.1f}" for k, v in res.margins.items() if v < FAR) + ")"]
    out = head + _common(res, frame, rl)
    exits = "[" + ", ".join(f'"{p}"' for p in places) + "]"
    first = ch.parts[0]
    if first.kind == "slide":
        h = {p: v[first.name] for p, v in res.poses.items()}
        out += ["var e = d.elevator;",
                f"e.base = w({_n(s['elevator.x'])}, 0, {_n(ch.base_z(s, first))});"]
        if s.get("elevator.tilt", 0.0):
            out.append(f"e.tilt = {_n(s['elevator.tilt'])} * degree;")
        out += [f"e.tubeLen = {_n(ch.tube(first, s))} * inch;",
                f"e.travel = {_n(np.ceil(max(h.values())))} * inch;",
                f"e.values = {_values(h)};",
                "d.elevator = e;"]
    else:
        out.append("d.elevator = undefined;")
    arms = []
    for i, j in enumerate(ch.parts):
        if j.kind == "slide" and j.on == "frame":
            continue
        last = i == len(ch.parts) - 1
        parent = ch.parts[i - 1] if i else None
        if j.kind == "slide":                                 # a telescope on the pivot before it
            t = {p: v[j.name] for p, v in res.poses.items()}
            out += [f"var {j.name} = cxElevatorSpec(cxFrameSpec(d.length, d.width));",
                    f'{j.name}.name = "{j.name}";',
                    f'{j.name}.parentJoint = "{parent.name}.pivot";',
                    f"{j.name}.base = {parent.name}.pivot + vector({_n(TELE_AT)}, 0, 0) * inch;",
                    f"{j.name}.tilt = 90 * degree;   // along its arm at 0 deg",
                    f"{j.name}.stages = {STAGES};",
                    f"{j.name}.tubeLen = {_n(s[f'{j.name}.tube'])} * inch;",
                    f"{j.name}.carriageH = {_n(CAR_H[j.name])} * inch;",
                    f"{j.name}.travel = {_n(np.ceil(max(t.values())))} * inch;",
                    f"{j.name}.values = {_values(t)};"]
            arms.append(j.name)
            continue
        if j.on == "frame":
            where = f'"frame.mount", "robot", w({_n(s[f"{j.name}.x"])}, 0, {_n(s[f"{j.name}.z"])})'
        elif j.on == "slide" and parent.on == "frame":       # its offset leans with the carriage (as `_walk`)
            t = np.radians(s.get(f"{parent.name}.tilt", 0.0))
            dx, dz = ch.size(s, j, "dx"), ch.size(s, j, "dz")
            ox, oz = dx * np.cos(t) + dz * np.sin(t), -dx * np.sin(t) + dz * np.cos(t)
            where = (f'"{parent.name}.carriage", "{parent.name}.lift", cxElevatorConn(e).carriage.p + '
                     f'w({_n(ox)}, 0, {_n(oz)})')
        elif j.on == "slide":                                 # on a telescope: its offset turned along the arm
            where = (f'"{parent.name}.carriage", "{parent.name}.lift", cxElevatorConn({parent.name}).carriage.p + '
                     f'w({_n(ch.size(s, j, "dz"))}, 0, {_n(-ch.size(s, j, "dx"))})')
        else:
            where = (f'"{parent.name}.tip", "{parent.name}.pivot", {parent.name}.pivot + '
                     f'vector({parent.name}.length, 0 * inch, 0 * inch)')
        if j.kind == "fixed":
            vals = {p: s[f"{j.name}.deg"] for p in res.poses}
        else:
            vals = {p: v[j.name] for p, v in res.poses.items()}
        lo, hi = _range(vals)
        carries = not last and ch.parts[i + 1].kind == "slide"
        out += [f'var {j.name} = cxArmSpec("{j.name}", {where});',
                f"{j.name}.length = {_n(TELE_AT if carries else s[f'{j.name}.length'])} * inch;"]
        if j.kind == "fixed":
            out += [f"{j.name}.effLen = {j.name}.length;", f"{j.name}.effW = 6.5 * inch;", f"{j.name}.effH = 5 * inch;"]
        elif last:
            out += [f"{j.name}.width = 5 * inch;", f"{j.name}.depth = 3 * inch;", f"{j.name}.effLen = 6 * inch;",
                    f"{j.name}.effW = 6.5 * inch;", f"{j.name}.effH = 5 * inch;"]
        elif not carries:
            out += [f"{j.name}.width = 5 * inch;", f"{j.name}.depth = 3 * inch;"]
        out += [f"{j.name}.range = [{_n(lo)}, {_n(hi)}];", f"{j.name}.stops = [{_n(lo - 5)}, {_n(hi + 5)}];",
                f"{j.name}.values = {_values(vals)};"]
        if last:
            out += [f"{j.name}.pieceDeg = {_n(s['pd'])};", f"{j.name}.exitPoses = {exits};"]
        arms.append(j.name)
    out.append(f"d.arms = [{', '.join(arms)}];")
    return "\n".join(out)


# --- the command ------------------------------------------------------------------------------------------------

def search(game: str, gs: list[Goal], profiles: dict, families=None, frame: Frame | None = None,
           top: int = 3, root: Path = pack.GAMES, tilts=TILTS) -> tuple[list[Outcome], Frame, Rules]:
    """Run each chain shape (`SHAPES` by default; the old family names are aliases) against the goals; a slide on
    the frame leans to each of `tilts` (deg)."""
    from cortex.concept.flight.fly import piece
    frame = frame or team_frame()
    rl = rules(game, root)
    pc = piece(game, gs[0].piece, root)
    piece_len = 0.0 if pc.shape == "sphere" else pc.length / IN
    out = []
    for name in families or SHAPES:
        out.append(run(Chain(name, frame, rl, piece_len, gs[0].radius, tilts), gs, profiles, top))
    return out, frame, rl


def moving(shape: str) -> int:
    """A shape's moving joints (a fixed effector is not one)."""
    return sum(j.kind != "fixed" for j in parts(shape))


def clears(r: Result) -> bool:
    return r.score >= MIN_MARGIN - 1e-9


def ranked(outcomes: list[Outcome]) -> list[Result]:
    """Each shape's best result, the simplest that works first: the ones that clear MIN_MARGIN and move as the
    build sweeps them (no `order the moves`) by fewest moving joints, then margin, then least motion; then those
    that clear but need their moves ordered (C1G: C1R's P-P-P went 7.9 in below the floor moving all at once);
    then the ones that don't clear, by margin."""
    best = [o.results[0] for o in outcomes if o.results]
    return sorted(best, key=lambda r: (not clears(r), clears(r) and needs_order(r),
                                       moving(r.family) if clears(r) else 0, -r.score, r.motion))


def adds(r: Result, base: Result) -> str:
    """What a result has over the ranking's first: "a wrist adds 3.3 in of margin"."""
    gain = r.score - base.score
    if not clears(r):
        return f"under the {MIN_MARGIN:g} in minimum"
    n, m = moving(r.family), moving(base.family)
    if n == m:
        return f"as many moving joints, {gain:+.1f} in of margin"
    mine = [j.kind for j in parts(r.family)]
    theirs = [j.kind for j in parts(base.family) if j.kind != "fixed"]
    extra = parts(r.family)[len(theirs):] if n > m and mine[:len(theirs)] == theirs else None
    if extra:
        nouns = [j.noun for j in extra if j.kind != "fixed"]
        what = nouns[0] if len(nouns) == 1 else ", ".join(nouns[:-1]) + " and " + nouns[-1]
        verb = "adds" if len(nouns) == 1 else "add"
        return f"{what} {verb} {gain:.1f} in of margin" if gain > 0.05 else f"{what} {verb} no margin ({gain:+.1f} in)"
    return f"{n} moving joints against {m}: {gain:+.1f} in of margin"


def lines(outcomes: list[Outcome], gs: list[Goal], frame: Frame, rl: Rules) -> list[str]:
    out = [f"geometry search: {', '.join(g.name for g in gs)} (side plane, inches; frame {frame.length:g} x "
           f"{frame.width:g}, start {rl.start:g} tall, extension {rl.ext:g}"
           + (f", height {rl.height:g}" if rl.height is not None else "") + ")"]
    for g in gs:
        way = f"{-g.deg:.0f} deg below level" if g.deg is not None else "any way"
        out.append(f"  {g.name} ({g.marker}): held end at {g.z:.1f} in, {way}, approach "
                   f"{np.degrees(np.arctan2(g.bearing[1], g.bearing[0])) % 360:.0f} deg")
    for o in outcomes:
        head = f"{o.family} ({o.name}): {o.combos} sizes in {o.seconds:.1f} s: "
        if not o.results:
            out.append(head + f"none ({o.why})")
            continue
        out.append(head + f"best {len(o.results)}")
        joints = [j.name for j in parts(o.family) if j.kind != "fixed"]
        for k, r in enumerate(o.results, 1):
            sizes = ", ".join(f"{a} {_n(b)}" for a, b in r.sizes.items())
            m = ", ".join(f"{a.removesuffix('_in')} {b:.1f}" for a, b in r.margins.items() if b < FAR)
            out.append(f"  {k}. margin {r.score:.1f} in ({m}); {sizes}")
            for p, v in r.poses.items():
                js = ", ".join(f"{j} {v[j]:.1f}" for j in joints if j in v)
                stand = f"; goal {v['x_t']:.1f} in ahead, bumper {v['gap_in']:.1f} in back" if "x_t" in v else ""
                out.append(f"     {p}: {js}{stand}")
            for w in r.warnings:
                out.append(f"     WARNING {w}")
            for note in r.notes:
                out.append(f"     NOTE {note}")
    order = ranked(outcomes)
    best = order[0] if order else None
    if best:
        head = (f"the simplest shape with at least {MIN_MARGIN:g} in of margin first (moves the build can sweep "
                "as they are, then fewest moving joints, then margin)" if clears(best)
                else f"no shape clears {MIN_MARGIN:g} in of margin: by margin")
        out.append(f"ranking: {head}:")
        for k, r in enumerate(order, 1):
            tilt = r.sizes.get("elevator.tilt", 0.0)
            lean = f", elevator tilted {_n(abs(tilt))} deg {'forward' if tilt > 0 else 'back'}" if tilt else ""
            what = "" if k == 1 else f": {adds(r, best)}"
            seq = (", its moves must be ordered (the build sweeps the joints together: ranked after those that "
                   "needn't be)" if clears(r) and needs_order(r) else "")
            out.append(f"  {k}. {r.family} ({r.name}): {moving(r.family)} moving joints, margin {r.score:.1f} in"
                       f"{lean}{seq}{what}")
        out.append(f"concept keys for the best ({best.family}, {best.name}), over cxRigDefaults():")
        out += ["  " + ln for ln in keys(best, frame, rl).splitlines()]
    return out


def as_json(outcomes: list[Outcome], frame: Frame, rl: Rules) -> str:
    def clean(v):
        if isinstance(v, dict):
            return {k: clean(x) for k, x in v.items()}
        if isinstance(v, (list, tuple)):
            return [clean(x) for x in v]
        if isinstance(v, (np.floating, float)):
            return None if not np.isfinite(v) else round(float(v), 4)
        return v
    order = ranked(outcomes)
    rank = {r.family: k for k, r in enumerate(order, 1)}
    data = [{"family": o.family, "name": o.name, "sizes_tried": o.combos, "seconds": round(o.seconds, 2),
             "why": o.why, "moving_joints": moving(o.family), "rank": rank.get(o.family),
             "adds": adds(o.results[0], order[0]) if o.results and rank[o.family] > 1 else "",
             "results": [clean({"sizes": r.sizes, "poses": r.poses, "margins": r.margins, "score": r.score,
                                "motion": r.motion, "warnings": r.warnings, "notes": r.notes,
                                "keys": keys(r, frame, rl)})
                         for r in o.results]} for o in outcomes]
    return json.dumps(data, indent=1)
