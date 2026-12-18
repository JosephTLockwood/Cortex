"""Shooter search: where to put a shooter's axle and which hood angles to give it, before a block is built.

A shooter block (archetypes.fs cxShooterSpec / cxShooterExits) lets a piece go 3 in out along the hood and
`0.4 piece + wheelR - 2 in` above the axle, along the hood angle. This module writes the CX lines such a shooter
would print (an exit per hood angle, the robot box) and hands them to `fly`'s own reach search (flight.reach), so
what is ranked here is what `fly` will say of the built concept.

Geometry only: each release flies a gravity arc (no air) and counts if it goes in clean (no field, rim or robot in
the way). Nothing here guesses a piece's drag or a shooter's scatter.

Swept: the axle's height (every AXLE_STEP_IN up to where the hood still fits under the roof) and the hood angle
(every HOOD_STEP_DEG). The outermost lanes are flown (the lanes between fly between them). For each axle height and
hood angle: the distances a shot goes in from, and per distance the run of speeds that go in (geometry: how much
of the opening the arc has to spare). Ranked:
- fixed: one hood angle, by how many distances it goes in from, then its widest speed run;
- adjustable: per axle height, the hood range whose settings together go in from the most distances.
A result maps onto the concept keys over `cxConceptDefaults()` (axleZ, hood, hoodMin, hoodMax, hoodStep, speed: the
fastest release plus flight.fly.AIR_MARGIN for air). Inches and degrees in reports (robot frame: x forward, z up).
"""
from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field as dc_field

import numpy as np

IN = 0.0254
AXLE_STEP_IN = 2.0
HOOD_STEP_DEG = 2.0
HOOD_RANGE_DEG = (30.0, 86.0)
ROLLER_RANGE_DEG = (20.0, 160.0)    # a roller box past 90 deg fires out the back
REACH_IN = 7.0                      # a roller box's pivot to its nip (cxShooterSpec reach)
OUT_IN = 3.0                        # cxShooterExits: the exit 3 in out along the hood
FRAME_IN = 26.0                     # the frame square, bumper 3.25 in (cxConceptDefaults, the team pack's 26 x 26)
BUMPER_IN = 3.25
DECK_IN = 5.0
COVER_SHARE = 0.5                   # ESTIMATED: a hood scoring from half the best's distances "also scores" (C1G)


def hood_r(piece_in: float, wheel_in: float) -> float:
    """cxHoodR: the hood plate's distance from the axle."""
    return 0.85 * piece_in + wheel_in - 2.0


def hood_top(axle_z: float, piece_in: float, wheel_in: float, deg: float) -> float:
    """archetypes hoodTop: the hood plate's highest corner at this angle (in)."""
    a = np.radians(deg)
    return max(axle_z + x * np.sin(a) + (hood_r(piece_in, wheel_in) + cz) * np.cos(a)
               for x in (-1.5, 5.5) for cz in (-0.125, 0.125))


def thick_in(pc) -> float:
    """What a roller box squeezes (in): a ring's tube (it goes through flat), a ball's diameter."""
    return 2 * pc.radius / IN


def diameter_in(pc) -> float:
    """The piece's size across, as the block's `piece` (in): a ring's outside diameter (its centre circle plus its
    tube), a ball's diameter. (2026-12-16: a NOTE was taken as its 2 in tube.)"""
    if pc.shape == "torus" and pc.body is not None:
        return 2 * (float(np.linalg.norm(pc.body, axis=1).max()) + pc.radius) / IN
    return 2 * pc.radius / IN


def roller_corners(piece_in: float, wheel_in: float, reach_in: float = REACH_IN):
    """archetypes rollerCorners: a roller box's corners (u along the shot, n across it) about its pivot (in).
    piece_in: what the rollers squeeze (a ring's thickness, thick_in)."""
    half = 0.425 * piece_in + 2 * wheel_in + 0.25
    return [(u, n) for u in (-1.0, reach_in + wheel_in + 1.0) for n in (-half, half)]


def roller_span(pivot_z: float, piece_in: float, wheel_in: float, deg: float, reach_in: float = REACH_IN):
    """A roller box's lowest and highest corner at this angle (in): archetypes rollerTop is the second."""
    a = np.radians(deg)
    zs = [pivot_z + u * np.sin(a) + n * np.cos(a) for u, n in roller_corners(piece_in, wheel_in, reach_in)]
    return min(zs), max(zs)


def exit_at(axle: tuple[float, float], piece_in: float, wheel_in: float, deg: float, kind: str = "hood",
            reach_in: float = REACH_IN):
    """cxShooterExits for the middle lane: (exit point x, z in; direction x, z). A roller box's exit is 3 in past
    its nip, on the line through its pivot."""
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    if kind == "rollers":
        out = reach_in + OUT_IN
        return (axle[0] + out * c, axle[1] + out * s), (c, s)
    up = 0.4 * piece_in + wheel_in - 2.0
    return (axle[0] + OUT_IN * c - up * s, axle[1] + OUT_IN * s + up * c), (c, s)


def lines(axle_x: float, axle_z: float, piece_in: float, wheel_in: float, hoods, height_in: float,
          speed: float = 8.0, lanes: int = 1, kind: str = "hood", reach_in: float = REACH_IN) -> str:
    """The CX lines a fixed shooter with these hood settings would print, standing at the field's origin facing +x
    (the reach search moves it): per setting the outermost lanes' exits (the middle one for one lane; the lanes
    between them fly between them) and the robot box with bumpers."""
    half = FRAME_IN / 2 + BUMPER_IN
    out = ["CX concept stand:0,0 heading_deg:0 pose:SCORE name:shot_search",
           f"CX footprint box_in:{-half},{-half},1.5,{half},{half},{height_in} pose:SCORE"]
    for deg in hoods:
        (x, z), (dx, dz) = exit_at((axle_x, axle_z), piece_in, wheel_in, deg, kind, reach_in)
        for k in sorted({0, lanes - 1}):
            off = (k - (lanes - 1) / 2) * piece_in
            out.append(f"CX exit lane:{k + 1} p:{x * IN:.4f},{off * IN:.4f},{z * IN:.4f} d:{dx:.4f},0,{dz:.4f} "
                       f"speed:{speed} setting:hood_{deg:g}")
    return "\n".join(out) + "\n"


@dataclass
class Cell:
    """One axle height and hood angle: its speed run (m/s steps) at its best distance, the distances it goes in
    from (in) and, per distance, the widest speed run there."""
    axle_z: float
    deg: float
    window: int = 0
    best: tuple | None = None        # (distance in, speed m/s) in the middle of the widest run
    goes_in: dict = dc_field(default_factory=dict)   # distance in -> (speed run (steps), speed m/s in its middle)
    clean: int = 0                    # releases that go in


def _runs(hits) -> dict:
    """distance -> (widest run of neighbouring speeds that go in, from one side, the speed in its middle)."""
    from cortex.concept.flight.reach import SPEED_STEP
    out = {}
    for dist, side in sorted({h[0::2] for h in hits}):
        sp = sorted(h[1] for h in hits if h[0] == dist and h[2] == side)
        run, top = [sp[0]], (1, sp[0])
        for a, b in zip(sp, sp[1:], strict=False):
            run = run + [b] if b - a < 1.5 * SPEED_STEP else [b]
            if len(run) > top[0]:
                top = (len(run), run[len(run) // 2])
        if top[0] > out.get(dist, (0,))[0]:
            out[dist] = top
    return out


def sweep(game: str, field, mark: dict, axle_x: float = -8.0, wheel_in: float = 2.0, height_in: float | None = None,
          axle_zs=None, hoods=None, progress=None, lanes: int = 1, top: float | None = None, kind: str = "hood",
          reach_in: float = REACH_IN) -> list[Cell]:
    """Every axle height x hood angle that fits under `height_in`, flown by reach.search (one call per axle height:
    all its hood angles at once). `top`: the fastest release tried (m/s, a gravity arc; reach.arc_top of a cap).
    kind "rollers": the axle is a roller box's pivot and the hood its angle; it must also clear the deck."""
    from cortex.concept import cx
    from cortex.concept.flight import reach
    from cortex.concept.flight.fly import piece as piece_of
    pc = piece_of(game, mark["piece"])
    piece_in = diameter_in(pc)
    span = ROLLER_RANGE_DEG if kind == "rollers" else HOOD_RANGE_DEG
    hoods = list(np.arange(span[0], span[1] + 1e-9, HOOD_STEP_DEG)) if hoods is None else hoods
    lo = DECK_IN + wheel_in + piece_in / 2          # the wheel above the deck, a piece under it

    def fit(z, h):
        if kind != "rollers":
            return height_in is None or hood_top(z, piece_in, wheel_in, h) <= height_in + 1e-6
        bottom, top_z = roller_span(z, thick_in(pc), wheel_in, h, reach_in)
        return bottom >= DECK_IN - 1e-6 and (height_in is None or top_z <= height_in + 1e-6)
    if axle_zs is None:
        axle_zs = list(np.arange(np.ceil(lo), (height_in or 60.0) + 1e-9, AXLE_STEP_IN))
    out = []
    for z in axle_zs:
        fits = [float(h) for h in hoods if fit(z, h)]
        if not fits:
            continue
        concept = cx.parse(lines(axle_x, z, piece_in, wheel_in, fits, height_in or 60.0, lanes=lanes, kind=kind,
                                 reach_in=reach_in))
        found = reach.search(concept, field, mark, game, top=top)
        for h in fits:
            name = f"hood_{h:g}"
            hits = [(round(r[0] / IN, 1), r[1], r[4]) for r in found["clean"] if r[3] == name]
            cell = Cell(float(z), h, clean=sum(r[3] == name for r in found["clean"]))
            if hits:
                runs = _runs(hits)
                cell.goes_in = dict(runs)
                d = max(runs, key=lambda k: (runs[k][0], -k))
                cell.window, cell.best = runs[d][0], (d, runs[d][1])
            out.append(cell)
        if progress:
            progress(z, len(fits), max((c.window for c in out if c.axle_z == z), default=0))
    return out


def apex_in(cell: Cell) -> float:
    """How high it lobs (in above the floor, from the axle): the top of the highest gravity arc it scores with,
    over every distance it goes in from (a close shot alone says little of a steep hood)."""
    if not cell.goes_in:
        return np.inf
    vz = max(v for _, v in cell.goes_in.values()) * np.sin(np.radians(cell.deg))
    return cell.axle_z + vz * vz / (2 * 9.81) / IN


def fixed(cells: list[Cell], top: int = 3) -> list[Cell]:
    """The best single hood angles. Of those that go in from at least COVER_SHARE of the most distances, the
    flattest first (the lowest apex_in), then the rest by most distances, the widest speed run, the lower
    axle. C1G: most distances alone picked C1R's D at 82 deg, a lob about 19 ft up, over a 76 deg hood that also
    scores and tops out 6 ft lower; a high lob flies longer through air `fly` does not model."""
    live = sorted([c for c in cells if c.window], key=lambda c: (-len(c.goes_in), -c.window, c.axle_z))
    if not live:
        return []
    most = len(live[0].goes_in)
    flat = sorted([c for c in live if len(c.goes_in) >= COVER_SHARE * most],
                  key=lambda c: (round(apex_in(c)), -len(c.goes_in), -c.window, c.axle_z))
    return (flat + [c for c in live if c not in flat])[:top]


def adjustable(cells: list[Cell], span: float = 40.0, top: int = 3) -> list[dict]:
    """Per axle height, the hood range no wider than `span` deg whose settings together go in from the
    most distances (each distance at its widest window): {axle_z, lo, hi, distances {in: (window, deg, speed)}}."""
    out = []
    for z in sorted({c.axle_z for c in cells}):
        row = sorted((c for c in cells if c.axle_z == z and c.window), key=lambda c: c.deg)
        for i, a in enumerate(row):
            cover = {}
            for b in row[i:]:
                if b.deg - a.deg > span + 1e-9:
                    break
                for d, (w, v) in b.goes_in.items():
                    if w > cover.get(d, (0,))[0]:
                        cover[d] = (w, b.deg, v)
                hi = b.deg
            if cover:
                out.append({"axle_z": z, "lo": a.deg, "hi": hi, "distances": cover})
    # most distances, then the widest worst window, then the narrowest range
    return sorted(out, key=lambda r: (-len(r["distances"]), -min(v[0] for v in r["distances"].values()),
                                      r["hi"] - r["lo"]))[:top]


def keys(cell: Cell, wheel_in: float, axle_x: float, rng: dict | None = None, kind: str = "hood",
         reach_in: float = REACH_IN, thick: float | None = None) -> list[str]:
    """Concept keys over cxConceptDefaults() for a result: a fixed hood, or with `rng` (an adjustable() row at the
    cell's axle) its hood range. The exit speed is the fastest release it needs plus AIR_MARGIN for air."""
    from cortex.concept.flight.fly import AIR_MARGIN
    lo, hi = (cell.deg, cell.deg) if rng is None else (rng["lo"], rng["hi"])
    fast = max(v[-1] for v in (cell.goes_in.values() if rng is None else rng["distances"].values()))
    top = fast * AIR_MARGIN
    return [f"d.axleZ = {cell.axle_z:g} * inch;", f"d.axleX = {axle_x:g} * inch;", f"d.wheelR = {wheel_in:g} * inch;",
            f"d.hood = {cell.deg:g} * degree;   // the best single setting", f"d.hoodMin = {lo:g} * degree;",
            f"d.hoodMax = {hi:g} * degree;", f"d.hoodStep = {HOOD_STEP_DEG if hi > lo else 5.0:g} * degree;",
            f"d.speed = {round(top, 2):g};   // m/s exit speed: the fastest release it needs, with margin"] + (
            ['d.shooter = "rollers";   // a top and bottom roller box; axleX/axleZ its pivot, hood its angle',
             f"d.rollerReach = {reach_in:g} * inch;"]
            + ([f"d.pieceThick = {thick:g} * inch;   // the ring goes through flat"] if thick else [])
            if kind == "rollers" else [])
