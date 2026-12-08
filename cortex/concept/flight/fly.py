"""A piece released at a point with a velocity, flown as a projectile with gravity and drag, and judged against one
field marker. A place is a short toss: this is the only way anything scores. The piece keeps the attitude it was
released with (no tumble) and is tested against the field mesh as a chain of spheres filling its shape.

Result codes per release: MISS (never got there, or got there wrong), BLOCKED (touched the field first), RIM (went
into an opening after touching its rim) and CLEAN.
"""
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from cortex.concept import pack

MISS, BLOCKED, RIM, CLEAN = 0, 1, 2, 3
WHY = ("", "from the wrong side", "not lined up with the peg", "arriving too fast", "this piece has no bore for a peg")
G = 9.80665
AIR_DENSITY = (1.1, 1.18, 1.23)   # ESTIMATED kg/m^3 when the pack has no estimates.air_density: indoor air, sea level
                                  # to about 1,000 m, 15 to 30 C
STEP_S = 0.02                     # longest time step: drag changes the velocity by under 1 % in it at these speeds
TMAX_S = 4.0                      # a flight still going after this is a miss
OPENING_ANGLE_MAX_DEG = 85        # a piece crossing an opening's plane flatter than this is skimming it, not entering
RIM_ZONE_M = 0.10                 # contact this close to an opening's rim plane, around the outline, is a rim touch
PEG_NEAR_M = 0.30                 # a piece passing the tip's plane further off than this was not aimed at the peg
POINT_TOL_M = 0.05                # ESTIMATED: a piece landing this far from a spot still counts as landing on it
PEG_TILT_MAX_DEG = 25.0           # ESTIMATED: the most a tube may lean off a peg as the tip enters its bore and
                                  # still be carried on by gravity; well inside the angle at which the leaning bore's
                                  # opening closes on the peg (65 deg for CORAL on a BRANCH); no trial
TOSS_SPEED_MAX = 2.0              # ESTIMATED m/s: "slowly enough" for a piece to stay where it lands or to go
                                  # onto a peg instead of bouncing off; 2 m/s is a 0.2 m drop; no piece was measured


@dataclass
class Piece:
    name: str
    shape: str
    mass: float
    cd: tuple            # drag coefficient: low, nominal, high
    area: float          # the area it shows the air
    radius: float        # of each sphere in the chain: half the piece's smallest extent
    body: np.ndarray     # (k, 3) sphere centres in the piece's frame; +z is the piece's own axis
    reach: float         # the farthest any part of the piece is from its centre
    length: float        # extent along the piece's axis
    bore: float | None   # inside diameter, if the piece has a hole along its axis
    rho: float           # air density


def piece(game: str, name: str, root: Path = pack.GAMES) -> Piece:
    """A piece's flight model from pieces.yaml. Its axis (+z) is a cylinder's length, a torus's hole, a box's first
    dimension."""
    found = {e.where: e for e in pack.entries(game, root)[0]}
    here = f"pieces/pieces.yaml:pieces.{name}."
    dim = {k.rsplit(".", 1)[1]: e.si for k, e in found.items() if k.startswith(here + "dimensions.")
           and isinstance(e.data.get("value"), (int, float))}
    shape = pack.load(game, "pieces/pieces.yaml", root)["pieces"][name]["shape"]
    if shape == "sphere":
        r, length, body = dim["diameter"] / 2, dim["diameter"], np.zeros((1, 3))
    elif shape == "cylinder":
        r, length = dim["diameter"] / 2, dim["length"]
        body = np.array([[0, 0, z] for z in np.linspace(r - length / 2, length / 2 - r, int(np.ceil(length / r)))])
    elif shape == "torus":
        r, length = dim["thickness"] / 2, dim["thickness"]
        ring = dim["outer_diameter"] / 2 - r
        a = np.linspace(0, 2 * np.pi, int(np.ceil(2 * np.pi * ring / r)), endpoint=False)
        body = np.column_stack([ring * np.cos(a), ring * np.sin(a), 0 * a])
    else:
        size = np.array([dim["width"], dim["height"], dim["length"]])
        r, length = size.min() / 2, dim["length"]
        axes = [np.linspace(r - s / 2, s / 2 - r, int(np.ceil(s / r))) for s in size]
        body = np.array([[x, y, z] for x in axes[0] for y in axes[1] for z in axes[2]])
    if here + "properties.aero_drag" not in found or here + "properties.mass" not in found:
        raise ValueError(f"{game}: piece {name!r} needs properties.mass and properties.aero_drag to be flown")
    drag = found[here + "properties.aero_drag"].data
    across = sorted(v for k, v in dim.items() if k != "inner_diameter")[:2] * 2
    air = found.get("estimates.yaml:estimates.air_density")
    return Piece(name, shape, found[here + "properties.mass"].si, (drag["low"], drag["nominal"], drag["high"]),
                 (1 if shape == "box" else np.pi / 4) * across[0] * across[1], r, body,
                 float(np.linalg.norm(body, axis=1).max() + r), length, dim.get("inner_diameter"),
                 air.si if air else AIR_DENSITY[1])


def _poses(axis: np.ndarray) -> np.ndarray:
    """(n, 3, 3) rotations taking the piece's frame to the world, +z onto each unit axis."""
    z = axis / np.linalg.norm(axis, axis=1, keepdims=True)
    x = np.cross(z, np.where(np.abs(z[:, 2:3]) < 0.9, [[0.0, 0, 1]], [[1.0, 0, 0]]))
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    return np.stack([x, np.cross(z, x), z], axis=2)


def _inside(xy: np.ndarray, polygon: np.ndarray) -> np.ndarray:
    """Which 2D points are inside a polygon (even-odd rule)."""
    x, y = xy[:, 0:1], xy[:, 1:2]
    ax, ay = polygon[:, 0], polygon[:, 1]
    bx, by = np.roll(ax, -1), np.roll(ay, -1)
    cross = ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / np.where(by == ay, 1e-12, by - ay) + ax)
    return cross.sum(1) % 2 == 1


def fly(field, pc: Piece, p0, v0, axis, mark: dict | None = None, cd: float | None = None) -> dict:
    """Fly n releases (positions p0, velocities v0, piece axes `axis`, all (n, 3)) and judge each against `mark`.
    With no field the piece cannot be blocked (a fast first pass). Returns {code, why (index into WHY), closest
    (metres the centre came to the marker), off ((n, 3) from the marker to that closest point), square (how
    squarely it went into an opening: cosine of its angle to the entry direction)}."""
    p, v = np.array(p0, float), np.array(v0, float)
    n = len(p)
    k = 0.5 * pc.rho * (pc.cd[1] if cd is None else cd) * pc.area / pc.mass
    turn = _poses(np.array(axis, float))
    body = np.einsum("nij,kj->nki", turn, pc.body)            # every sphere centre relative to the piece's centre
    code, why = np.zeros(n, int), np.zeros(n, int)
    closest, off, square = np.full(n, np.inf), np.zeros((n, 3)), np.zeros(n)
    live, touched, t = np.ones(n, bool), np.zeros(n, bool), np.zeros(n)
    free = np.full(n, np.inf) if field is None else field.distance(p) - pc.reach
    kind = mark["kind"] if mark else None
    if mark:
        at, entry = mark["position"], mark["entry"] / np.linalg.norm(mark["entry"])
    if kind == "opening":
        u = np.cross(entry, [0, 0, 1] if abs(entry[2]) < 0.9 else [1, 0, 0])
        u /= np.linalg.norm(u)
        w = np.cross(u, entry)
        rim = np.column_stack([(mark["outline"] - at) @ u, (mark["outline"] - at) @ w])
        wide = np.linalg.norm(rim, axis=1).max()
    if kind == "peg":
        lead = np.where((turn[:, :, 2] @ entry)[:, None] >= 0, 1, -1) * turn[:, :, 2]   # piece axis, pointing on
        slack = ((pc.bore or 0) - 2 * mark["radius"]) / 2      # room between the bore and the peg all round
    while live.any():
        i = np.flatnonzero(live)
        speed = np.linalg.norm(v[i], axis=1)
        dt = np.minimum(np.clip(free[i], 0.8 * pc.radius, None) / np.maximum(speed, 0.5), STEP_S)[:, None]
        acc = -k * speed[:, None] * v[i]
        acc[:, 2] -= G
        old, new, vel = p[i], p[i] + v[i] * dt + 0.5 * acc * dt * dt, v[i] + acc * dt
        t[i] += dt[:, 0]
        done = (t[i] > TMAX_S) | (new[:, 2] < -0.5)
        mine = np.zeros((len(i), len(pc.body)), bool)          # sphere contacts that are with the target itself
        pts = new[:, None, :] + body[i] if field is not None else None
        if mark:
            gap = np.linalg.norm(new - at, axis=1)
            better = gap < closest[i]
            closest[i[better]], off[i[better]] = gap[better], (new - at)[better]
        if kind == "opening":
            s0, s1 = (old - at) @ entry, (new - at) @ entry
            cross = (s0 < 0) & (s1 >= 0)
            back = (s0 > 0) & (s1 <= 0)
            hit = old + (new - old) * (s0 / np.where(s1 == s0, 1, s0 - s1))[:, None] - at
            inside = _inside(np.column_stack([hit @ u, hit @ w]), rim)
            flat = np.degrees(np.arccos(np.clip(vel @ entry / np.maximum(np.linalg.norm(vel, axis=1), 1e-9), -1, 1)))
            good = cross & inside & (flat <= OPENING_ANGLE_MAX_DEG)
            code[i[good]] = np.where(touched[i[good]], RIM, CLEAN)
            square[i[good]] = np.cos(np.radians(flat[good]))
            wrong = (back | (cross & ~good)) & inside
            why[i[wrong]] = 1
            done |= cross | (back & inside)
            if pts is not None:
                rel = pts - at
                mine = (np.abs(rel @ entry) < RIM_ZONE_M) & (
                    np.linalg.norm(rel - (rel @ entry)[..., None] * entry, axis=2) < wide + pc.radius + RIM_ZONE_M)
        elif kind == "peg":
            half = pc.length / 2
            s0, s1 = (old + half * lead[i] - at) @ entry, (new + half * lead[i] - at) @ entry
            mid = old + (new - old) * np.clip(s0 / np.where(s1 == s0, 1, s0 - s1), 0, 1)[:, None]
            nose = mid + half * lead[i] - at                  # the leading end as it passes the tip's plane
            aside = np.linalg.norm(nose - (nose @ entry)[:, None] * entry, axis=1)
            cross = (s0 < 0) & (s1 >= 0) & (aside < PEG_NEAR_M)
            tilt = np.arccos(np.clip(lead[i] @ entry, -1, 1))
            # the peg's tip must pass inside the bore's opening, which leaning narrows to bore/2 x cos(tilt) across;
            # once on, gravity lines the tube up. atan(2 slack / length) (11.2 deg for CORAL) is how far a tube
            # SEATED on the peg can lean, not the angle it must arrive at (2026-12-08)
            lined = ((aside + mark["radius"] <= (pc.bore or 0) / 2 * np.cos(tilt))
                     & (tilt <= np.radians(PEG_TILT_MAX_DEG)) & (slack > 0))
            slow = np.linalg.norm(vel, axis=1) <= TOSS_SPEED_MAX
            code[i[cross & lined & slow]] = CLEAN
            why[i[cross & lined & ~slow]] = 3
            why[i[cross & ~lined]] = 2 if slack > 0 else 4
            done |= cross
            if pts is not None:
                rel = pts - at
                along = rel @ entry
                mine = (along > -(pc.radius + 0.02)) & (along < mark["length"]) & (
                    np.linalg.norm(rel - along[..., None] * entry, axis=2) < mark["radius"] + pc.radius + 0.01)
        if field is not None:
            free[i] = field.distance(new) - pc.reach
            near = np.flatnonzero((free[i] < 0) & ~done)
            if len(near):
                wet = field.distance(pts[near].reshape(-1, 3)).reshape(len(near), -1) < pc.radius
                touched[i[near]] |= (wet & mine[near]).any(1) & (kind == "opening")
                struck = (wet & ~mine[near]).any(1)
                if kind == "point":
                    landed = struck & (gap[near] <= pc.reach + POINT_TOL_M)
                    slow = np.linalg.norm(vel[near], axis=1) <= TOSS_SPEED_MAX
                    right = vel[near] @ entry > 0
                    code[i[near[landed & slow & right]]] = CLEAN
                    why[i[near[landed & ~right]]] = 1
                    why[i[near[landed & right & ~slow]]] = 3
                    code[i[near[struck & ~landed]]] = BLOCKED
                else:
                    code[i[near[struck]]] = BLOCKED
                done[near[struck]] = True
        elif kind == "point":                                  # no field to land on: passing over the spot will do
            over = (gap <= pc.reach + POINT_TOL_M) & (vel @ entry > 0)
            code[i[over & (np.linalg.norm(vel, axis=1) <= TOSS_SPEED_MAX)]] = CLEAN
            why[i[over & (np.linalg.norm(vel, axis=1) > TOSS_SPEED_MAX)]] = 3
            done |= over
        p[i], v[i] = new, vel
        live[i[done]] = False
    return {"code": code, "why": why, "closest": closest, "off": off, "square": square}


def trace(pc: Piece, p0, v0, mark: dict, step: float = 0.01) -> np.ndarray:
    """The path of one release for the replay: points every `step` seconds until the piece is as close to the
    marker as it gets (no field; the release has already been judged)."""
    k = 0.5 * pc.rho * pc.cd[1] * pc.area / pc.mass
    p, v = np.array(p0, float), np.array(v0, float)
    path, gap = [p.copy()], np.linalg.norm(p - mark["position"])
    while len(path) < TMAX_S / step:
        acc = -k * np.linalg.norm(v) * v - [0, 0, G]
        p, v = p + v * step + 0.5 * acc * step * step, v + acc * step
        now = np.linalg.norm(p - mark["position"])
        if now > gap and gap < pc.reach + 0.3:
            break
        path.append(p.copy())
        gap = min(gap, now)
    return np.array(path)
