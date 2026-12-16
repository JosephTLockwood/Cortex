"""Geometry search: Claude's sweep of an arm or elevator concept in the robot's side plane, before a block is built.

A concept is described by its joints and links, one family each: a single pivot `arm` on the frame, an `elevator`
with a fixed effector on its carriage, an `elevator_arm` (an arm on the carriage) and a `fourbar` (a crank and a
rocker from the frame, the effector on the coupler). Each family sweeps its sizes (pivot place, link lengths,
the way the piece is held) over a grid; the joints' values per pose (elevator height, arm angle) are solved for
each goal, and the robot stands wherever the held piece meets the goal (the stand-off falls out, never closer than
the field lets the bumpers come).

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
- an elevator's travel fits its tubes at the starting height (the block's `carriage_room_in` and overlap checks).

Ranked by the smallest margin (inches: field, bumper, extension, stow, travel; each counted to MARGIN_CAP), then
the least motion. A result maps onto the concept keys a concept file sets over `cxRigDefaults()` (`keys`), so
`/concept` builds the best one. Inches and degrees throughout (robot frame: x forward, z up; 0 deg forward, 90 up).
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


def goal(name: str, marks: dict, game: str, label: str | None = None, root: Path = pack.GAMES,
         bearing=None) -> Goal:
    """A marker as a goal. `bearing` (deg) overrides the approach."""
    from cortex.concept import capability
    from cortex.concept.field import radii
    from cortex.concept.flight.fly import piece
    m = marks[name]
    if bearing is not None:
        b = np.radians(float(bearing))
        h = np.array([np.cos(b), np.sin(b)])
    else:
        h = approach(name, marks)
        if h is None:
            raise ValueError(f"{name}: entered straight down with no marker of its piece near it: give --approach")
    pc = piece(game, m["piece"], root)
    r = radii(game, root).get(m["piece"], pc.radius) / IN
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


# --- the families ---------------------------------------------------------------------------------------------

def _grid(**axes) -> dict:
    keys = list(axes)
    mesh = np.meshgrid(*[np.asarray(axes[k], float) for k in keys], indexing="ij")
    return {k: m.reshape(-1) for k, m in zip(keys, mesh, strict=True)}


def _take(P: dict, idx) -> dict:
    return {k: v[idx] for k, v in P.items()}


class Family:
    """A kind of concept: its sizes on a grid, its joints' values for a goal, and its links at given values."""
    name = ""
    joints: tuple = ()
    fixed_way = False              # the held piece keeps (about) one angle in every pose
    EFF_LEN, EFF_H = 6.0, 5.0      # cxRigDefaults' claw

    def __init__(self, frame: Frame, rules: Rules, piece_len: float = 0.0, piece_r: float = 0.0):
        self.frame, self.rules, self.piece_len, self.piece_r = frame, rules, piece_len, piece_r

    def grid(self) -> dict:
        raise NotImplementedError

    def fk(self, P: dict, J: dict) -> Pose:
        raise NotImplementedError

    def candidates(self, P: dict, g: Goal) -> tuple[np.ndarray, dict]:
        """(combo index, joint values) of configurations whose held end is at the goal's height with its way."""
        raise NotImplementedError

    def stow(self, P: dict) -> tuple[np.ndarray, dict]:
        raise NotImplementedError

    def motion_between(self, P: dict, a: dict, b: dict) -> np.ndarray:
        """Inches a move takes from values a to b (an angle counted at the tip)."""
        raise NotImplementedError

    def angle_ok(self, way, g: Goal) -> np.ndarray:
        if g.deg is None:
            return np.ones(np.shape(way), bool)
        return np.abs((np.asarray(way) - g.deg + 180.0) % 360.0 - 180.0) <= DEG_TOL

    def summary(self, P: dict, i: int) -> dict:
        return {k: float(v[i]) for k, v in P.items()}


THETA_FINE = np.arange(-90.0, 270.0, 1.0)
THETA_STOW = np.arange(-90.0, 270.0, 5.0)


class Arm(Family):
    """A single pivot arm on the frame: pivot (px, pz), beam length, the piece's way turned from the beam (pd)."""
    name, joints = "arm", ("theta",)

    def grid(self):
        return _grid(px=np.arange(-10.0, 10.1, 2.5), pz=np.arange(8.0, 40.1, 2.0), length=np.arange(12.0, 40.1, 2.0),
                     pd=np.arange(0.0, 180.0, 15.0))

    def fk(self, P, J):
        pivot = np.stack([P["px"], P["pz"]], -1)
        way = down(J["theta"] + P["pd"])
        links = beam_links("arm", pivot, J["theta"], P["length"], self.EFF_LEN, self.EFF_H, way, self.piece_len,
                           self.piece_r)
        return Pose(links, links[0].p1, way)

    def _sweep(self, P, thetas, keep):
        n = len(P["px"])
        th = np.broadcast_to(thetas, (n, len(thetas)))
        tz = P["pz"][:, None] + P["length"][:, None] * np.sin(np.radians(th))
        way = down(th + P["pd"][:, None])
        i, j = np.nonzero(keep(tz, way))
        return i, {"theta": th[i, j]}

    def candidates(self, P, g):
        return self._sweep(P, THETA_FINE, lambda tz, way: (tz >= g.z_lo) & (tz <= g.z_hi) & self.angle_ok(way, g))

    def stow(self, P):
        return self._sweep(P, THETA_STOW, lambda tz, way: np.ones(tz.shape, bool))

    def motion_between(self, P, a, b):
        return P["length"] * np.radians(np.abs(a["theta"] - b["theta"]))


class Elevator(Family):
    """An elevator (cxRigDefaults' WCP layout: base 4 in up, 2 stages, a 13.5 in carriage) with tubes as tall as the
    starting height allows, and an arm on its carriage: mast place bx, the arm's pivot (dx, dz) from the carriage
    connector, its length, the piece's way turned from the beam (pd)."""
    name, joints = "elevator_arm", ("h", "theta")
    BASE_Z, STAGES, CAR_H, CAR_W, OVERLAP = 4.0, 2, 13.5, 18.0, 6.0

    @property
    def tube(self) -> float:
        return self.rules.start - self.BASE_Z - 1.0

    @property
    def travel(self) -> float:
        """The most travel the tubes take (the block's carriage_room_in and stage overlap both >= 0)."""
        return self.STAGES * min(self.tube - 1.0 - self.CAR_H, self.tube - 1.0 - self.OVERLAP)

    @property
    def car0(self) -> float:
        """The carriage connector's height at the bottom (cxElevatorConn)."""
        return self.BASE_Z + self.STAGES + self.CAR_H / 2

    def grid(self):
        return _grid(bx=np.arange(-6.0, 6.1, 3.0), dx=np.array([0.0, 3.0, 5.5, 8.0]), dz=np.array([0.0, 3.65, 7.0]),
                     length=np.arange(10.0, 26.1, 2.0), pd=np.arange(0.0, 180.0, 15.0))

    def pivot(self, P, h):
        return np.stack([P["bx"] + 1.0 + P["dx"], self.car0 + h + P["dz"]], -1)

    def mast(self, P, h) -> list[Link]:
        bx = P["bx"]
        z0 = np.full_like(bx, self.BASE_Z + 1.0)          # a 2 in tube: its ends 1 in in from the capsule's
        top = self.BASE_Z + self.tube - 1.0 + h * (self.STAGES - 1) / self.STAGES
        cz = self.car0 + h
        return [Link("elevator.mast", np.stack([bx, z0], -1), np.stack([bx, top], -1), 1.0, MID, False),
                Link("elevator.carriage", np.stack([bx + 1.0, cz - self.CAR_H / 2], -1),
                     np.stack([bx + 1.0, cz + self.CAR_H / 2], -1), 1.5, MID, False)]

    def fk(self, P, J):
        way = down(J["theta"] + P["pd"])
        arm = beam_links("arm", self.pivot(P, J["h"]), J["theta"], P["length"], self.EFF_LEN, self.EFF_H, way,
                         self.piece_len, self.piece_r)
        return Pose(self.mast(P, J["h"]) + arm, arm[0].p1, way)

    def thetas(self, P, g):
        """Arm angles to try per combo (n, m): the goal's way from either end of the beam, every 2.5 deg within
        DEG_TOL; every 5 deg when the goal has no way."""
        n = len(P["bx"])
        if g.deg is None:
            return np.broadcast_to(THETA_STOW, (n, len(THETA_STOW)))
        off = np.arange(-DEG_TOL, DEG_TOL + 1e-9, 2.5)
        base = g.deg - P["pd"][:, None]
        return wrap(np.concatenate([base + off, base + 180.0 + off], 1))

    def candidates(self, P, g):
        th = self.thetas(P, g)
        h = g.z - (self.car0 + P["dz"][:, None] + P["length"][:, None] * np.sin(np.radians(th)))
        way = down(th + P["pd"][:, None])
        i, j = np.nonzero((h >= 0) & (h <= self.travel) & self.angle_ok(way, g))
        return i, {"h": h[i, j], "theta": th[i, j]}

    def stow(self, P):
        n = len(P["bx"])
        i, j = np.nonzero(np.ones((n, len(THETA_STOW)), bool))
        return i, {"h": np.zeros(len(i)), "theta": THETA_STOW[j]}

    def motion_between(self, P, a, b):
        return np.abs(a["h"] - b["h"]) + P["length"] * np.radians(np.abs(a["theta"] - b["theta"]))


class FixedElevator(Elevator):
    """The elevator with a fixed effector on its carriage (`docs/rig_concept_example.md`): the effector's angle is a
    size (the piece leaves along it: pieceDeg 0), so every goal needs the same way in."""
    name, joints, fixed_way = "elevator", ("h", "theta"), True

    def grid(self):
        return _grid(bx=np.arange(-6.0, 6.1, 3.0), dx=np.array([0.0, 3.0, 6.0, 9.0]),
                     dz=np.array([-4.0, 0.0, 4.0, 8.0]), length=np.array([4.0, 6.0, 8.0, 10.0]),
                     eff=np.arange(-90.0, 90.1, 7.5), pd=np.array([0.0]))

    def thetas(self, P, g):
        return P["eff"][:, None]

    def stow(self, P):
        i = np.arange(len(P["bx"]))
        return i, {"h": np.zeros(len(i)), "theta": P["eff"]}


class FourBar(Family):
    """A four-bar from the frame: crank pivot A (ax, az), crank length a, rocker pivot B g in below A, rocker a + d
    long, the coupler g long (d = 0: a parallelogram, the effector keeps its angle; d an inch either way tilts it as
    it swings); the effector reaches e ahead of the crank's end, square to the coupler, and holds the piece pd
    turned from it."""
    name, joints, fixed_way = "fourbar", ("theta",), True
    THETA = np.arange(-90.0, 270.0, 1.5)

    def grid(self):
        return _grid(ax=np.arange(-8.0, 8.1, 4.0), az=np.arange(12.0, 36.1, 6.0), a=np.arange(12.0, 32.1, 4.0),
                     d=np.array([-1.0, 0.0, 1.0]), g=np.array([4.0, 6.0]), e=np.array([4.0, 8.0, 12.0]),
                     pd=np.arange(0.0, 180.0, 15.0))

    @staticmethod
    def solve(P, theta):
        """(P, Q, coupler angle deg) for crank angles; NaN where the linkage does not close."""
        A = np.stack([P["ax"], P["az"]], -1)
        B = A - np.stack([np.zeros_like(P["g"]), P["g"]], -1)
        while A.ndim < np.ndim(theta) + 1:
            A, B = A[:, None], B[:, None]
        r = np.radians(theta)
        a = P["a"].reshape(P["a"].shape + (1,) * (np.ndim(theta) - 1))
        g = P["g"].reshape(a.shape)
        c = a + P["d"].reshape(a.shape)
        Pp = A + a[..., None] * np.stack([np.cos(r), np.sin(r)], -1)
        d = Pp - B
        L = np.linalg.norm(d, axis=-1)
        # circles (B, c) and (P, g): Q on the side that makes a parallelogram when d = 0
        x = (L ** 2 + c ** 2 - g ** 2) / (2 * L)
        y2 = c ** 2 - x ** 2
        with np.errstate(invalid="ignore"):
            y = np.sqrt(y2)
        ux = d / L[..., None]
        uy = np.stack([-ux[..., 1], ux[..., 0]], -1)
        q1 = B + x[..., None] * ux + y[..., None] * uy
        q2 = B + x[..., None] * ux - y[..., None] * uy
        par = Pp - np.stack([np.zeros_like(g), g], -1)
        pick = (np.linalg.norm(q1 - par, axis=-1) <= np.linalg.norm(q2 - par, axis=-1))[..., None]
        Q = np.where(pick, q1, q2)
        psi = np.degrees(np.arctan2(Pp[..., 1] - Q[..., 1], Pp[..., 0] - Q[..., 0]))
        return Pp, Q, np.where(y2 >= 0, psi, np.nan), B

    def fk(self, P, J):
        Pp, Q, psi, B = self.solve(P, J["theta"])
        A = np.stack([P["ax"], P["az"]], -1)
        alpha = psi - 90.0
        tip = _seg(Pp, alpha, P["e"])
        way = down(alpha + P["pd"])
        links = [Link("fourbar.crank", A, Pp, 1.0, NARROW, True), Link("fourbar.rocker", B, Q, 1.0, NARROW, True),
                 Link("fourbar.coupler", Q, Pp, 1.0, NARROW, True),
                 Link("fourbar.effector", Pp, tip, self.EFF_H / 2, NARROW, True)]
        if self.piece_len > 0:
            links.append(Link("piece", tip, _seg(tip, way, -self.piece_len), self.piece_r, NARROW, True, piece=True))
        return Pose(links, tip, way, {"alpha": alpha})

    def _sweep(self, P, thetas, keep):
        n = len(P["ax"])
        th = np.broadcast_to(thetas, (n, len(thetas)))
        Pp, _, psi, _ = self.solve(P, th)
        alpha = psi - 90.0
        tz = Pp[..., 1] + P["e"][:, None] * np.sin(np.radians(alpha))
        way = down(alpha + P["pd"][:, None])
        ok = np.isfinite(psi) & keep(tz, way)
        i, j = np.nonzero(ok)
        return i, {"theta": th[i, j]}

    def candidates(self, P, g):
        return self._sweep(P, self.THETA, lambda tz, way: (tz >= g.z_lo) & (tz <= g.z_hi) & self.angle_ok(way, g))

    def stow(self, P):
        return self._sweep(P, THETA_STOW, lambda tz, way: np.ones(tz.shape, bool))

    def motion_between(self, P, a, b):
        return P["a"] * np.radians(np.abs(a["theta"] - b["theta"]))


FAMILIES = {f.name: f for f in (Arm, FixedElevator, Elevator, FourBar)}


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


def evaluate(fam: Family, P: dict, idx: np.ndarray, J: dict, g: Goal, prof: Profile | None, x_min: float,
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


def stow_eval(fam: Family, P: dict, idx: np.ndarray, J: dict) -> dict:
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
    family: str
    sizes: dict
    poses: dict           # pose name -> {joint values, tip, way, stand_in (bumper face to goal), stand (field)}
    margins: dict
    score: float
    motion: float
    warnings: list = dc_field(default_factory=list)
    goals: list = dc_field(default_factory=list)


@dataclass
class Outcome:
    family: str
    results: list
    combos: int
    seconds: float
    why: str = ""


def pose_names(gs: list[Goal]) -> list[str]:
    picks = [g for g in gs if g.use == "pickup"]
    out = []
    for g in gs:
        if g.use == "pickup":
            out.append("intake" if len(picks) == 1 else f"intake_{g.name}")
        else:
            out.append(g.name)
    return out


def run(fam: Family, gs: list[Goal], profiles: dict[str, Profile | None], top: int = 3) -> Outcome:
    """Sweep one family against every goal; the best `top` geometries (or why there are none)."""
    import time
    t0 = time.perf_counter()
    P = fam.grid()
    n = len(next(iter(P.values())))
    alive = np.ones(n, bool)
    chosen, scores = {}, np.full(n, np.inf)
    names = pose_names(gs)
    # the goals with a way in first: they cut the sizes down before the free ones, which take many tries each
    for g, pname in sorted(zip(gs, names, strict=True), key=lambda t: t[0].deg is None):
        prof = profiles.get(g.name)
        x_min = prof.stand_min(fam.frame) if prof is not None else -np.inf
        live = np.flatnonzero(alive)
        Pl = _take(P, live)
        ci, J = fam.candidates(Pl, g)
        if not len(ci):
            way = f"within {DEG_TOL:g} deg of {g.deg:.0f} deg" if g.deg is not None else "any way"
            degs = sorted({round(x.deg) for x in gs if x.deg is not None})
            hint = (f"; its effector keeps about one angle and the goals need {', '.join(map(str, degs))} deg: a "
                    "wrist (elevator_arm) or a drop tolerance" if fam.fixed_way and degs and degs[-1] - degs[0] >
                    2 * DEG_TOL else "")
            return Outcome(fam.name, [], n, time.perf_counter() - t0,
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
            return Outcome(fam.name, [], n, time.perf_counter() - t0,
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
    Pl = _take(P, live)
    si, SJ = fam.stow(Pl)
    st = stow_eval(fam, Pl, si, SJ)
    best = _best_per(si[st["ok"]], st["score"][st["ok"]], len(live))
    got = best >= 0
    if not got.any():
        k = int(np.argmax(np.minimum.reduce([st["height"], st["overhang"], st["bumper"]])))
        return Outcome(fam.name, [], n, time.perf_counter() - t0,
                       f"{len(live)} sizes reach every goal but none stows under {fam.rules.start:g} in inside "
                       f"the frame perimeter with the bumpers cleared (the nearest: {-st['height'][k]:+.1f} in over "
                       f"the start height, {-st['overhang'][k]:+.1f} in past the perimeter, "
                       f"{-st['bumper'][k]:+.1f} in into the bumper gap)")
    sidx = np.flatnonzero(st["ok"])[best[got]]
    live = live[got]
    stowJ = {k: v[sidx] for k, v in SJ.items()}
    stow_score = st["score"][sidx]
    # per surviving combo: its rows in each pose's choice
    rows = {}
    for pname, (combos, _, _, _) in chosen.items():
        where = {c: r for r, c in enumerate(combos)}
        rows[pname] = np.array([where[c] for c in live])
    total = np.minimum(scores[live], stow_score)
    motion = np.zeros(len(live))
    travel = np.full(len(live), FAR)
    Ps = _take(P, live)
    for pname, (_, J, _, _) in chosen.items():
        Jp = {k: v[rows[pname]] for k, v in J.items()}
        motion += fam.motion_between(Ps, stowJ, Jp)
        if "h" in Jp:
            travel = np.minimum(travel, fam.travel - Jp["h"])
    total = np.minimum(total, np.minimum(travel, MARGIN_CAP))
    order = np.lexsort((motion, -total))[:top]
    results = []
    for o in order:
        c = live[o]
        res = Result(fam.name, fam.summary(P, c), {}, {}, float(total[o]), float(motion[o]),
                     goals=[g.name for g in gs])
        res.poses["stow"] = {k: float(v[o]) for k, v in stowJ.items()}
        m = {"stow_in": float(st["height"][sidx[o]]), "stow_overhang_in": float(st["overhang"][sidx[o]]),
             "field_in": FAR, "bumper_in": float(st["bumper"][sidx[o]]), "extension_in": FAR}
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
        if hasattr(fam, "travel"):
            m["travel_in"] = float(travel[o])
        res.margins = m
        res.warnings = path_warnings(fam, P, c, res)
        results.append(res)
    return Outcome(fam.name, results, n, time.perf_counter() - t0)


def path_warnings(fam: Family, P: dict, c: int, res: Result) -> list[str]:
    """Moving straight from stow to each pose (the joints together): where a link comes within the bumper gap."""
    out = []
    Pc = _take(P, np.array([c]))
    s = np.linspace(0, 1, STEPS + 1)[1:-1]
    stow = res.poses["stow"]
    for pname, v in res.poses.items():
        if pname == "stow":
            continue
        J = {j: stow[j] + s * (v[j] - stow[j]) for j in fam.joints}
        b = body(fam.fk(_take(Pc, np.zeros(len(s), int)), J), fam.frame)
        if b["bumper"].min() < 0:
            out.append(f"stow to {pname} with the joints together comes {b['bumper'].min() + fam.frame.gap:.1f} in "
                       f"from the frame or bumpers (gap {fam.frame.gap:g} in): order the moves")
    return out


# --- what a concept file sets -----------------------------------------------------------------------------------

def _n(v: float) -> str:
    return f"{v:.4g}" if abs(v - round(v)) > 1e-4 else str(int(round(v)))


def _values(res: Result, joint: str, fn=lambda v: v) -> str:
    return "{ " + ", ".join(f'"{p}" : {_n(fn(v[joint]))}' for p, v in res.poses.items()) + " }"


def _range(res: Result, joint: str, fn=lambda v: v) -> tuple[float, float]:
    vals = [fn(v[joint]) for v in res.poses.values()]
    return float(np.floor(min(vals) - 5)), float(np.ceil(max(vals) + 5))


def _common(res: Result, frame: Frame) -> list[str]:
    places = [p for p, v in res.poses.items() if p != "stow" and "goal" in v]
    first = res.poses[places[0]] if places else None
    out = [f'd.poses = [{", ".join(chr(34) + p + chr(34) for p in res.poses)}];',
           'd.startPose = "stow";']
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


def keys(res: Result, frame: Frame, family: Family | None = None) -> str:
    """The lines a concept file sets over `cxRigDefaults()` for a result (docs/kickoff.md, step 3)."""
    s = res.sizes
    places = [p for p, v in res.poses.items() if p != "stow" and "intake" not in p]
    head = [f"// geometry search: {res.family}, margin {res.score:.1f} in ("
            + ", ".join(f"{k} {v:.1f}" for k, v in res.margins.items() if v < FAR) + ")"]
    out = head + _common(res, frame)
    exits = "[" + ", ".join(f'"{p}"' for p in places) + "]"
    if res.family in ("elevator_arm", "elevator"):
        fam = family or FAMILIES[res.family](frame, Rules())
        lo, hi = _range(res, "theta")
        out += ["var e = d.elevator;",
                f"e.base = w({_n(s['bx'])}, 0, {_n(fam.BASE_Z)});",
                f"e.tubeLen = {_n(fam.tube)} * inch;",
                f"e.travel = {_n(np.ceil(max(v['h'] for v in res.poses.values())))} * inch;",
                f"e.values = {_values(res, 'h')};",
                "d.elevator = e;",
                f'var arm = cxArmSpec("{"effector" if res.family == "elevator" else "arm"}", "elevator.carriage", '
                f'"elevator.lift", cxElevatorConn(e).carriage.p + w({_n(s["dx"])}, 0, {_n(s["dz"])}));',
                f"arm.length = {_n(s['length'])} * inch;"]
        if res.family == "elevator":
            out += ["arm.effLen = arm.length;", "arm.effW = 6.5 * inch;", "arm.effH = 5 * inch;"]
        else:
            out += ["arm.width = 5 * inch;", "arm.depth = 3 * inch;", "arm.effLen = 6 * inch;",
                    "arm.effW = 6.5 * inch;", "arm.effH = 5 * inch;"]
        out += [f"arm.range = [{_n(lo)}, {_n(hi)}];", f"arm.stops = [{_n(lo - 5)}, {_n(hi + 5)}];",
                f"arm.values = {_values(res, 'theta')};", f"arm.pieceDeg = {_n(s['pd'])};",
                f"arm.exitPoses = {exits};", "d.arms = [arm];"]
    elif res.family == "arm":
        lo, hi = _range(res, "theta")
        out += ["d.elevator = undefined;",
                f'var arm = cxArmSpec("arm", "frame.mount", "robot", w({_n(s["px"])}, 0, {_n(s["pz"])}));',
                f"arm.length = {_n(s['length'])} * inch;", "arm.width = 5 * inch;", "arm.depth = 3 * inch;",
                "arm.effLen = 6 * inch;", "arm.effW = 6.5 * inch;", "arm.effH = 5 * inch;",
                f"arm.range = [{_n(lo)}, {_n(hi)}];", f"arm.stops = [{_n(lo - 5)}, {_n(hi + 5)}];",
                f"arm.values = {_values(res, 'theta')};", f"arm.pieceDeg = {_n(s['pd'])};",
                f"arm.exitPoses = {exits};", "d.arms = [arm];"]
    elif res.family == "fourbar":
        # no four-bar block yet (docs/plan.md, Intake blocks): the crank as an arm, the coupler's effector as a wrist
        # on its tip turned by the coupler's angle at each pose; the rocker is in the comment
        P = {k: np.array([v]) for k, v in s.items()}
        rel = {}
        for p, v in res.poses.items():
            _, _, psi, _ = FourBar.solve(P, np.array([v["theta"]]))
            rel[p] = {"rel": float(wrap(psi[0] - 90.0 - v["theta"]))}
        rres = Result(res.family, s, rel, {}, 0, 0)
        lo, hi = _range(res, "theta")
        rlo, rhi = _range(rres, "rel")
        out += [f"// four-bar: rocker pivot w({_n(s['ax'])}, 0, {_n(s['az'] - s['g'])}), rocker "
                f"{_n(s['a'] + s['d'])} in, coupler {_n(s['g'])} in (no block yet: draw the rocker as an extra)",
                "d.elevator = undefined;",
                f'var crank = cxArmSpec("crank", "frame.mount", "robot", w({_n(s["ax"])}, 0, {_n(s["az"])}));',
                f"crank.length = {_n(s['a'])} * inch;",
                f"crank.range = [{_n(lo)}, {_n(hi)}];", f"crank.stops = [{_n(lo - 5)}, {_n(hi + 5)}];",
                f"crank.values = {_values(res, 'theta')};",
                'var eff = cxArmSpec("effector", "crank.tip", "crank.pivot", crank.pivot + vector(crank.length, '
                '0 * inch, 0 * inch));',
                f"eff.length = {_n(s['e'])} * inch;", "eff.effLen = eff.length;", "eff.effW = 6.5 * inch;",
                "eff.effH = 5 * inch;",
                f"eff.range = [{_n(rlo)}, {_n(rhi)}];", f"eff.stops = [{_n(rlo - 5)}, {_n(rhi + 5)}];",
                f"eff.values = {_values(rres, 'rel')};", f"eff.pieceDeg = {_n(s['pd'])};",
                f"eff.exitPoses = {exits};", "d.arms = [crank, eff];"]
    return "\n".join(out)


# --- the command ------------------------------------------------------------------------------------------------

def search(game: str, gs: list[Goal], profiles: dict, families=None, frame: Frame | None = None,
           top: int = 3, root: Path = pack.GAMES) -> tuple[list[Outcome], Frame, Rules]:
    from cortex.concept.flight.fly import piece
    frame = frame or team_frame()
    rl = rules(game, root)
    pc = piece(game, gs[0].piece, root)
    piece_len = 0.0 if pc.shape == "sphere" else pc.length / IN
    out = []
    for name in families or FAMILIES:
        fam = FAMILIES[name](frame, rl, piece_len, gs[0].radius)
        out.append(run(fam, gs, profiles, top))
    return out, frame, rl


def lines(outcomes: list[Outcome], gs: list[Goal], frame: Frame, rl: Rules) -> list[str]:
    out = [f"geometry search: {', '.join(g.name for g in gs)} (side plane, inches; frame {frame.length:g} x "
           f"{frame.width:g}, start {rl.start:g} tall, extension {rl.ext:g}"
           + (f", height {rl.height:g}" if rl.height is not None else "") + ")"]
    for g in gs:
        way = f"{-g.deg:.0f} deg below level" if g.deg is not None else "any way"
        out.append(f"  {g.name} ({g.marker}): held end at {g.z:.1f} in, {way}, approach "
                   f"{np.degrees(np.arctan2(g.bearing[1], g.bearing[0])) % 360:.0f} deg")
    for o in outcomes:
        head = f"{o.family}: {o.combos} sizes in {o.seconds:.1f} s: "
        if not o.results:
            out.append(head + f"none ({o.why})")
            continue
        out.append(head + f"best {len(o.results)}")
        for k, r in enumerate(o.results, 1):
            sizes = ", ".join(f"{a} {_n(b)}" for a, b in r.sizes.items())
            m = ", ".join(f"{a.removesuffix('_in')} {b:.1f}" for a, b in r.margins.items() if b < FAR)
            out.append(f"  {k}. margin {r.score:.1f} in ({m}); {sizes}")
            for p, v in r.poses.items():
                js = ", ".join(f"{j} {v[j]:.1f}" for j in ("h", "theta") if j in v)
                stand = f"; goal {v['x_t']:.1f} in ahead, bumper {v['gap_in']:.1f} in back" if "x_t" in v else ""
                out.append(f"     {p}: {js}{stand}")
            for w in r.warnings:
                out.append(f"     WARNING {w}")
    best = max((r for o in outcomes for r in o.results), key=lambda r: (r.score, -r.motion), default=None)
    if best:
        out.append(f"concept keys for the best ({best.family}), over cxRigDefaults():")
        out += ["  " + ln for ln in keys(best, frame).splitlines()]
    return out


def as_json(outcomes: list[Outcome], frame: Frame) -> str:
    def clean(v):
        if isinstance(v, dict):
            return {k: clean(x) for k, x in v.items()}
        if isinstance(v, (list, tuple)):
            return [clean(x) for x in v]
        if isinstance(v, (np.floating, float)):
            return None if not np.isfinite(v) else round(float(v), 4)
        return v
    data = [{"family": o.family, "sizes_tried": o.combos, "seconds": round(o.seconds, 2), "why": o.why,
             "results": [clean({"sizes": r.sizes, "poses": r.poses, "margins": r.margins, "score": r.score,
                                "motion": r.motion, "warnings": r.warnings, "keys": keys(r, frame)})
                         for r in o.results]} for o in outcomes]
    return json.dumps(data, indent=1)
