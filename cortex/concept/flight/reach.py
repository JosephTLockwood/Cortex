"""Scoring reach: where can the robot stand and how fast must it release so that the piece, flown from every exit,
ends up in or on the target, and how forgiving is that. Shooting from 4 m and tossing from 5 cm are the same search.

The exits come from the concept's CX lines (cortex.concept.cx), one set per joint setting the FeatureScript printed.
The robot's own limits at each joint setting are the FeatureScript's (it prints no exits for a setting the robot may
not take); the robot touching the field where it stands uses the box the FeatureScript prints (`CX footprint`).
The box is sampled on its faces, so a field part entirely inside it is not seen;
what a robot stands next to (HUB, walls, bumps) is larger than it.
"""
from pathlib import Path

import numpy as np

from cortex.concept import pack, units
from cortex.concept.cx import Concept, Exits, _turn
from cortex.concept.flight.fly import CLEAN, PEG_TILT_MAX_DEG, RIM, WHY, fly, piece

# horizontal distances from the first exit to the target that are tried: every inch for a toss, every 0.25 m for a
# shot (the 0.5 m steps beyond 2 m hid a long shot's band)
DISTANCES_M = (*np.arange(0.0, 0.6, 0.025).round(3), 0.6, 0.7, 0.8, *np.arange(1.0, 6.01, 0.25).round(3))
BEARINGS_DEG = (0, 90, 180, 270)   # sides tried when a target can be approached from any side
SPEED_STEP = 0.25                  # m/s between release speeds tried; a speed window is counted in these steps
SPEED_MIN = 0.5                    # m/s: slower than this is a drop, not a toss
CARRY = 3                          # joint settings per place to stand that go on to the real field
# ESTIMATED shot-to-shot scatter (1 sigma) when the pack's estimates.yaml has none; basis: the two packs that carry
# shooter estimates use 2.0 to 2.4 degrees and 3 %
ANGLE_ERROR_DEG, YAW_ERROR_DEG, SPEED_ERROR = 2.0, 2.0, 0.03
SPEED_MAX = 12.0                   # ESTIMATED m/s when the pack has no estimates.exit_speed_max
BACK_STEP_M = 0.0254               # how far short a blocked robot is: backed off along its approach this much at a time
BACK_MAX_M = 0.61                  # up to 24 in
BACK_TRIES = 6                     # the nearest blocked places backed off
STAND_ERROR_M = 0.02               # ESTIMATED: how far off its standing position a robot may be when it releases
BOX_STEP_M = 0.04                  # sample spacing on the robot box's faces
BOX_SKIN_M = 0.03                  # a sample this close to the field touches it (a field face between samples is
                                   # at most BOX_STEP_M / sqrt(2) from one: 0.028 m)
FLOOR_SKIN_M = 0.035               # samples this low are not tested: the robot stands on the carpet, and the skin
                                   # round a sample 1 in up (the frame's bottom) reaches it


def box_points(box) -> np.ndarray:
    """Points every BOX_STEP_M on the faces of an axis-aligned box (xmin, ymin, zmin, xmax, ymax, zmax)."""
    lo, hi = np.array(box[:3]), np.array(box[3:])
    axes = [np.linspace(lo[k], hi[k], max(2, int(np.ceil((hi[k] - lo[k]) / BOX_STEP_M)) + 1)) for k in range(3)]
    out = []
    for k in range(3):
        a, b = [axes[j] for j in range(3) if j != k]
        A, B = np.meshgrid(a, b, indexing="ij")
        for v in (lo[k], hi[k]):
            pts = np.empty((A.size, 3))
            pts[:, k] = v
            pts[:, [j for j in range(3) if j != k]] = np.c_[A.ravel(), B.ravel()]
            out.append(pts)
    return np.unique(np.vstack(out).round(6), axis=0)


def rig_points(concept: Concept, setting: str | None):
    """(points on every link's box at the pose a setting stands for, robot frame m; which are a bumper's), from the
    CX joint / link lines; None when the concept has no rig or the setting names no pose. Cached on the concept."""
    rig = concept.rig
    pose = rig.pose_of(setting) if rig is not None and setting else None
    if pose is None:
        return None
    cache = concept.__dict__.setdefault("_rig_points", {})
    if pose not in cache:
        v = rig.pose_values(pose)
        out, bump = [], []
        for lk in rig.links.values():
            o = np.zeros(3) if lk.joint == "robot" else rig.joints[lk.joint].origin
            pts = box_points(np.r_[lk.lo + o, lk.hi + o] * 0.0254) / 0.0254
            m = rig.place(v, lk.joint)
            out.append((pts @ m[:3, :3].T + m[:3, 3]) * 0.0254)
            bump.append(np.full(len(pts), "bumper" in lk.name))
        cache[pose] = (np.vstack(out), np.concatenate(bump))
    return cache[pose]


def touches(field, concept: Concept, where, setting: str | None = None, mark: dict | None = None,
            near: float = 0.0, radius: float = 0.0) -> bool:
    """Does the robot touch the field standing at where = (x, y, heading)? A robot with joints: its links' boxes at
    the setting's pose but not the bumpers (standing against a wall is how a robot lines up; a robot pushed into one
    is caught by its frame's link behind them) and nothing within `near` of the target marker (a claw placing a piece
    touches what it places on); else its one box (CX footprint). A point marker is the surface a piece sits on, so
    `near` is measured from the seated piece's centre, `radius` back along the entry (its `centre` if it has one)."""
    if field is None:
        return False
    got = rig_points(concept, setting)
    if got is None:
        if concept.box is None:
            return False
        local, bump = box_points(concept.box), None
    else:
        local, bump = got
    pts = local @ _turn(where[2]).T + [where[0], where[1], 0]
    keep = pts[:, 2] > FLOOR_SKIN_M
    if mark is not None and near > 0:
        spot = mark["position"]
        if mark.get("kind") == "point":
            spot = mark.get("centre", spot - radius * mark["entry"] / np.linalg.norm(mark["entry"]))
        keep &= np.linalg.norm(pts - spot, axis=1) > near
    if bump is None:
        pts = pts[keep]
        return bool(len(pts) and field.touching(pts, BOX_SKIN_M).any())
    hard = pts[keep & ~bump]
    return bool(len(hard) and field.touching(hard, BOX_SKIN_M).any())


def scatter(game: str, root: Path = pack.GAMES) -> dict:
    """Shot errors and top release speed: the pack's estimates where it has them, else the constants above."""
    found = {e.where: e for e in pack.entries(game, root)[0]}

    def get(key, default):
        e = found.get(f"estimates.yaml:estimates.{key}")
        return e.si if e else default
    return {"angle": get("shot_angle_error", np.radians(ANGLE_ERROR_DEG)),
            "speed": get("shot_speed_error", SPEED_ERROR),
            "yaw": get("shot_yaw_error", np.radians(YAW_ERROR_DEG)), "top": get("exit_speed_max", SPEED_MAX)}


def _releases(ex: Exits, mark, bearing, distance, ring=False, turret=None):
    """Where the robot stands and what leaves each exit when the lanes' middle is `distance` from the target on this
    bearing, aimed at it: (stand (x, y, heading), positions, unit directions, piece axes), one row per lane. A ring
    leaves flat (its hole axis up); any other piece leaves lengthwise along its direction.
    turret = (axis (x, y) robot frame, body heading deg, turn deg): the exits turn about the turret's axis to aim and
    the body keeps its heading; `turn` is how far the turret turned from its posted yaw (None without a turret)."""
    pos, way = ex.local_p, ex.local_d
    end = pos + getattr(ex, "end", 0.0)   # what is put `distance` short of the target: a held piece's leading end
    # lanes side by side are aimed by their middle, as a driver or a heading snap aims the robot (2026-12-16: aiming
    # lane 1 put a 4-lane drum's lane 4 17.7 in off the hub's centre, and no setting scored robustly)
    mid = end.mean(axis=0)
    axis = np.tile([0.0, 0, 1], (len(pos), 1)) if ring else (way if ex.local_a is None else ex.local_a)
    # a shot aims its exit's direction along the bearing; a held piece (a place: its direction may lean back, or
    # point straight down onto an upright peg) is reached with the robot facing the target over its exit
    aim = way[0, :2] if ex.local_a is None and np.hypot(*way[0, :2]) > 1e-6 else mid[:2]
    heading = bearing - np.degrees(np.arctan2(aim[1], aim[0]))
    r = _turn(heading)
    b = np.radians(bearing)
    if turret is not None:
        a = np.array([*turret[0], 0.0])
        rel = pos - a
        ax, ay = mark["position"][:2] - distance * np.array([np.cos(b), np.sin(b)]) - (r @ (mid - a))[:2]
        x, y = np.array([ax, ay]) - (_turn(turret[1]) @ a)[:2]
        return ((float(x), float(y), float(turret[1] % 360)), rel @ r.T + [ax, ay, 0], way @ r.T, axis @ r.T,
                float(heading - turret[1]))
    x, y = mark["position"][:2] - distance * np.array([np.cos(b), np.sin(b)]) - (r @ mid)[:2]
    return (float(x), float(y), float(heading % 360)), pos @ r.T + [x, y, 0], way @ r.T, axis @ r.T, None


def held(ex: Exits, pc) -> Exits:
    """An exit as flown: with an `axis` (a held piece, an arm's place) the printed point is the piece's leading end in
    the claw, so its centre starts half a piece back along the axis; without one the point is the piece's centre."""
    if ex.local_a is None:
        return ex
    lead = np.where((ex.a * ex.d).sum(1, keepdims=True) >= 0, ex.a, -ex.a)
    local = np.where((ex.local_a * ex.local_d).sum(1, keepdims=True) >= 0, ex.local_a, -ex.local_a)
    half = pc.length / 2
    out = Exits(ex.setting, ex.lanes, ex.p - half * lead, ex.d, ex.speed, ex.local_p - half * local, ex.local_d,
                ex.a, ex.local_a)
    out.end = half * local      # from the centre to the leading end: the stand is set on the end
    return out


def turret_of(concept: Concept):
    """(axis, body heading) for _releases when the concept has a turret, else None: the body keeps the heading it
    was posted at, the turret aims."""
    if concept.turret is None:
        return None
    return concept.turret["axis"], concept.stand[2]


def within_travel(concept: Concept, turn: float | None) -> bool:
    """Can the turret reach this yaw (its posted yaw turned by `turn` deg)? True without a turret."""
    if turn is None or concept.turret is None:
        return True
    lo, hi = concept.turret["travel"]
    yaw = concept.turret["yaw"] + turn
    return any(lo - 1e-6 <= yaw + k * 360 <= hi + 1e-6 for k in (-2, -1, 0, 1, 2))


def _fly(field, pc, mark, P, D, A, S, cd=None):
    """Fly m releases of every lane: P, D, A are (m, lanes, 3) positions, unit directions and piece axes, S the m
    speeds. Returns the codes (m, lanes) and the raw result."""
    out = fly(field, pc, P.reshape(-1, 3), (S[:, None, None] * D).reshape(-1, 3), A.reshape(-1, 3), mark, cd)
    return out["code"].reshape(P.shape[:2]), out


def _pitched(d, by):
    """Unit directions (lanes, 3) tipped up by an angle about the horizontal axis square to the first lane's."""
    side = np.cross(d[0], [0, 0, 1])
    side /= max(np.linalg.norm(side), 1e-9)
    return d * np.cos(by) + np.cross(side, d) * np.sin(by)


# the speed and pitch errors are independent, each 1 sigma: they are tried on their 1-sigma ellipse (each alone, and
# both at 0.707), not at the corners of the box (both at 1 sigma together is 1.4 sigma, which called a good shooter bad)
SCATTER = ((1, 0), (-1, 0), (0, 1), (0, -1), *((a * 0.7071, b * 0.7071) for a in (-1, 1) for b in (-1, 1)))


def _survives(field, pc, mark, p, d, a, speeds, err, cd, blame=None) -> np.ndarray:
    """Which of these speeds go in clean at drag `cd` with every speed / pitch error on the ellipse, a heading error
    either way and the robot standing a little short or long."""
    side = np.cross(d[0], [0, 0, 1])
    side /= max(np.linalg.norm(side), 1e-9)
    fore = np.cross([0, 0, 1], side)
    variants = [(p, _pitched(d, da * err["angle"]), 1 + ds * err["speed"]) for ds, da in SCATTER]
    variants += [(p, d @ _turn(np.degrees(dy)).T, 1.0) for dy in (-err["yaw"], err["yaw"])]
    variants += [(p + s * fore, d, 1.0) for s in (-STAND_ERROR_M, STAND_ERROR_M)]
    labels = ["speed or pitch"] * len(SCATTER) + ["heading"] * 2 + ["standing position"] * 2
    n = len(speeds)
    P = np.concatenate([np.repeat(v[0][None], n, axis=0) for v in variants])
    D = np.concatenate([np.repeat(v[1][None], n, axis=0) for v in variants])
    S = np.concatenate([speeds * v[2] for v in variants])
    code, _ = _fly(field, pc, mark, P, D, np.repeat(a[None], len(P), axis=0), S, cd)
    went = (code == CLEAN).all(1).reshape(len(variants), n)
    if blame is not None:
        for label, row in zip(labels, went, strict=True):
            blame[label] = blame.get(label, 0) + int((~row).sum())
    return went.all(0)


def robust(field, pc, mark, p, d, a, speeds, err, blame=None) -> np.ndarray:
    """Which of these release speeds (at nominal drag) still go in clean with shot-to-shot scatter: a speed and pitch
    error, a heading error, the robot standing a little short or long. Drag is not scatter: a team tunes its speeds
    on real pieces, so the drag the pack is unsure of (low, high) must each leave *some* speed that survives the
    scatter, not the same one (one speed for both called long shots bad). `blame` counts which
    error broke the others."""
    ok = _survives(field, pc, mark, p, d, a, speeds, err, None, blame)
    if not ok.any():
        return ok
    grid = np.arange(SPEED_MIN, err["top"] + 1e-9, SPEED_STEP)
    for cd in (pc.cd[0], pc.cd[2]):
        if not _survives(field, pc, mark, p, d, a, grid, err, cd).any():
            if blame is not None:
                blame["drag (no speed tunes it out)"] = blame.get("drag (no speed tunes it out)", 0) + len(speeds)
            return np.zeros(len(speeds), bool)
    return ok


def search(concept: Concept, field, mark: dict, game: str, root: Path = pack.GAMES, at=None, keep=None,
           top: float | None = None) -> dict:
    """Everything known about the concept's exits against one target marker: {robust: [(distance, speed, where,
    setting, bearing, setting index)], clean: [...], ...}. Every joint setting the concept printed is tried. `at`
    replaces the places tried, [(bearing, distance)], and `keep` says which standing places (x, y, heading) are
    allowed: a game's test fixes where the robot stands. `top`: the fastest the concept lets a piece go (m/s; its
    exit speed), else the pack's."""
    err = scatter(game, root)
    pc = piece(game, mark["piece"], root)
    sets = [held(ex, pc) for ex in concept.settings.values()]
    flat = np.hypot(*mark["entry"][:2])
    bearings = [np.degrees(np.arctan2(mark["entry"][1], mark["entry"][0]))] if flat > 0.3 else BEARINGS_DEG
    speeds = np.arange(SPEED_MIN, (err["top"] if top is None else max(top, SPEED_MIN)) + 1e-9, SPEED_STEP)
    # first pass, no field: which (setting, bearing, distance, speed) would go in if nothing were in the way
    pairs = [(b, dist) for b in bearings for dist in DISTANCES_M] if at is None else at
    tur = turret_of(concept)
    cases = [(si, b, dist, *_releases(ex, mark, b, dist, pc.shape == "torus", tur))
             for si, ex in enumerate(sets) for b, dist in pairs]
    cases = [c[:7] for c in cases if within_travel(concept, c[7]) and (keep is None or keep(c[3]))]
    out = {"robust": [], "clean": [], "piece": pc, "tried": 0, "would": 0, "stood": 0, "nearest": None, "blame": {},
           "blocked": [],
           "settings": [ex.setting for ex in sets],
           "slope": f"{abs(np.degrees(np.arcsin(mark['entry'][2]))):.0f} deg "
                    f"{'below' if mark['entry'][2] < 0 else 'above'} level"}
    if not cases:
        return out | {"nowhere": True}
    lanes = len(cases[0][4])
    n, m = len(speeds), len(cases)
    P, D, A = (np.repeat(np.array([c[k] for c in cases]), n, axis=0) for k in (4, 5, 6))
    code, raw = _fly(None, pc, mark, P, D, A, np.tile(speeds, m))
    good = (code >= RIM).all(1).reshape(m, n)
    k = int(raw["closest"].argmin())
    why = np.bincount(raw["why"], minlength=len(WHY))[1:]
    out["nearest"] = (float(raw["closest"][k]), raw["off"][k], int(why.argmax()) + 1 if why.any() else 0,
                      cases[k // (n * lanes)][2], float(speeds[(k // lanes) % n]))
    out["tried"] = m * n * lanes
    out["why"] = why                                     # misses by reason (WHY[1:]), nothing in the way
    # which of those also take a pitch error and a speed step either way
    firm = good & np.roll(good, 1, axis=1) & np.roll(good, -1, axis=1)
    for sign in (-1, 1):
        tipped = np.repeat(np.array([_pitched(c[5], sign * err["angle"]) for c in cases]), n, axis=0)
        firm &= (_fly(None, pc, mark, P, tipped, A, np.tile(speeds, m))[0] >= RIM).all(1).reshape(m, n)
    # per place to stand, the CARRY settings with the most firm speeds go on to the real field
    score = firm.sum(1) + good.sum(1) / (n + 1)
    places = {}
    for k, case in enumerate(cases):
        if good[k].any():
            places.setdefault(case[1:3], []).append(k)
    cells = {}
    for place, ks in places.items():
        for k in sorted(ks, key=lambda k: -score[k])[:CARRY]:
            cells[(*place, cases[k][0])] = (*cases[k], speeds[good[k]])
    out["would"] = len(cells)
    clear = {}
    for si, b, dist, where, p, d, a, maybe in cells.values():
        near = pc.length if sets[si].local_a is not None else 0.0
        if (where, si) not in clear:
            clear[(where, si)] = not touches(field, concept, where, sets[si].setting, mark, near, pc.radius)
            if not clear[(where, si)]:
                out["blocked"].append((dist, where, sets[si].setting, b, near))
        if not clear[(where, si)]:
            continue
        out["stood"] += 1
        tile = [np.repeat(v[None], len(maybe), axis=0) for v in (p, d, a)]
        clean = maybe[(_fly(field, pc, mark, *tile, maybe)[0] == CLEAN).all(1)]
        firm = robust(field, pc, mark, p, d, a, clean, err, out["blame"]) if len(clean) else []
        for s, r in zip(clean, firm, strict=False):
            out["clean"].append((dist, float(s), where, sets[si].setting, b, si))
            if r:
                out["robust"].append(out["clean"][-1])
    return out


def in_the_way(field, concept: Concept, found: dict, mark: dict) -> float | None:
    """How far (m) the robot must back off along its approach, from the nearest places it would score from but
    touches the field, before nothing of it does: what its reach is short by. None if no place was blocked, inf if
    it is short by more than BACK_MAX_M."""
    blocked = sorted(found.get("blocked", []), key=lambda c: c[0])[:BACK_TRIES]
    if not blocked:
        return None
    for k in range(1, int(round(BACK_MAX_M / BACK_STEP_M)) + 1):
        back = k * BACK_STEP_M
        for _, where, setting, bearing, near in blocked:
            r = np.radians(bearing)
            moved = (where[0] - back * np.cos(r), where[1] - back * np.sin(r), where[2])
            if not touches(field, concept, moved, setting, mark, near, found["piece"].radius):
                return back
    return float("inf")


def _span(values, unit, scale):
    lo, hi = min(values) / scale, max(values) / scale
    return f"{lo:.1f} {unit}" if hi - lo < 0.05 else f"{lo:.1f} to {hi:.1f} {unit}"


def best(hits):
    """The distance with the widest run of neighbouring speeds: (hit in the middle of the run, run length)."""
    top = (0, None)
    for dist in sorted({h[0] for h in hits}):
        row = sorted((h for h in hits if h[0] == dist), key=lambda h: (h[5], h[1]))
        run = [row[0]] if row else []
        for prev, h in zip(row, row[1:] + [None], strict=True):
            if h is not None and h[5] == prev[5] and h[1] - prev[1] < 1.5 * SPEED_STEP:
                run.append(h)
                continue
            if len(run) > top[0]:
                top = (len(run), run[len(run) // 2])
            run = [h] if h is not None else []
    return top[1], top[0]


def band(found: dict) -> tuple[str, list, tuple, int] | None:
    """What a search is summed up by: ("robust" or "clean", the hits on the side most of them are on, the best
    release, its run of speeds); None when it scores nowhere. `describe` and the report both read it."""
    for key in ("robust", "clean"):
        hits = found[key]
        if not hits:
            continue
        side = max({h[4] for h in hits}, key=lambda b: sum(h[4] == b for h in hits))
        hits = [h for h in hits if h[4] == side]
        return (key, hits, *best(hits))
    return None


def describe(found: dict, name: str) -> tuple[bool, str, tuple | None]:
    """One line for a search, and the release to plan a cycle around (None if it scores nowhere)."""
    head = f"scores {name}: "
    summed = band(found)
    if summed:
        key, hits, top, run = summed
        label = "robust" if key == "robust" else "WARNING scores but not robustly: clean"
        setting = f", setting {top[3]}" if len(found["settings"]) > 1 else ""
        window = (f"{(run - 1) * SPEED_STEP / 0.3048:.1f} ft/s" if run > 1 else
                  f"under {SPEED_STEP / 0.3048:.1f} ft/s (one speed)")
        reach_out = max(h[0] for h in found["clean"])
        tail = (f"; clean but not robust out to {reach_out / units.IN:.0f} in." if reach_out > max(h[0] for h in hits)
                else "") if key == "robust" else (
                    f" (it most often fails when {max(found['blame'], key=found['blame'].get)} is off)")
        return key == "robust", (
            f"{head}{label} from {_span([h[0] for h in hits], 'in.', units.IN)} at "
            f"{_span([h[1] for h in hits], 'ft/s', 0.3048)}; best {top[0] / units.IN:.0f} in. at "
            f"{top[1] / 0.3048:.1f} ft/s{setting}, speed window {window}{tail}"), top
    if found["nearest"] is None:
        return False, f"WARNING {head}no allowed place to stand", None
    gap, off, why, dist, speed = found["nearest"]
    cures = {1: "come at it from the other side", 3: "release slower or from closer",
             2: f"the piece's axis must arrive within {PEG_TILT_MAX_DEG:.0f} deg of the peg ({found['slope']}), "
                "its tip inside the bore: print an exit setting nearer that", 4: "this piece cannot go on a peg"}
    if found["would"] and not found.get("stood", 1):
        fix = ("every place it would score from puts the robot against the field: reach further or release from "
               "further out")
    elif found["would"]:
        fix = "every release that would score hits the field first: release higher or steeper"
    else:
        fix = (f"closest is {gap / units.IN:.1f} in. off ({'low' if off[2] < 0 else 'high'}) from "
               f"{dist / units.IN:.0f} in. at {speed / 0.3048:.1f} ft/s")
        fix += f", {WHY[why]}" if why else ""
        fix += ": " + (cures[why] if why else "raise the exit, aim steeper or release faster" if off[2] < 0 else
                       "lower the exit, aim flatter or print more exit settings")
    return False, f"WARNING {head}scores nowhere in {found['tried']} releases; {fix}", None
