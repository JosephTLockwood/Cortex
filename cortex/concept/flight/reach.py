"""Scoring reach: where can the robot stand and how fast must it release so that the piece, flown from every exit
as a gravity arc (flight.fly: geometry, no air), ends up in or on the target. Shooting from 4 m and tossing from 5 cm
are the same search. A run of neighbouring speeds that all go in is how much of the opening the arc has to spare.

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
PLACE_SPEED_MAX = 2.5             # m/s: an exit printed slower than this places (FeatureScript's EXIT_SHOT_MS) and
                                   # is flown no faster than it says, even in a concept with a shooter
SPEED_MAX = 15.0                   # m/s (49 ft/s): the fastest release tried; the report says what speed a shot needs
PLANNED_MAX = 15.0                 # m/s (49 ft/s): the planned exit speed cap, air margin in, when the pack has no
                                   # exit_speed_max (docs/kickoff_onshape.md; C1F: no cap gave keys at 59 ft/s)
BACK_STEP_M = 0.0254               # how far short a blocked robot is: backed off along its approach this much at a time
BACK_MAX_M = 0.61                  # up to 24 in
BACK_TRIES = 6                     # the nearest blocked places backed off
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
    CX joint / link lines; None when the concept has no rig or the setting names no pose. A setting with an aim value
    (`<exit>_<pose>@<v>`) stands its aim joint at that value. Cached on the concept."""
    rig = concept.rig
    pose = rig.pose_of(setting) if rig is not None and setting else None
    if pose is None:
        return None
    aim = rig.aim_of(setting)
    key = pose if aim is None else (pose, aim)
    cache = concept.__dict__.setdefault("_rig_points", {})
    if key not in cache:
        v = rig.setting_values(setting)
        out, bump = [], []
        for lk in rig.links.values():
            o = np.zeros(3) if lk.joint == "robot" else rig.joints[lk.joint].origin
            pts = box_points(np.r_[lk.lo + o, lk.hi + o] * 0.0254) / 0.0254
            m = rig.place(v, lk.joint)
            out.append((pts @ m[:3, :3].T + m[:3, 3]) * 0.0254)
            bump.append(np.full(len(pts), "bumper" in lk.name))
        cache[key] = (np.vstack(out), np.concatenate(bump))
    return cache[key]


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


def has_cap(game: str, root: Path = pack.GAMES) -> bool:
    """Whether the pack sets exit_speed_max (else speed_cap is the default, PLANNED_MAX)."""
    try:
        pack.find(game, "estimates.yaml:estimates.exit_speed_max", root)
    except (KeyError, FileNotFoundError):
        return False
    return True


def speed_cap(game: str, root: Path = pack.GAMES) -> float:
    """The fastest exit speed a shooter may plan, air margin included (m/s): the high end of the pack's
    estimates.yaml exit_speed_max, else PLANNED_MAX (49 ft/s)."""
    try:
        e = pack.find(game, "estimates.yaml:estimates.exit_speed_max", root)
    except (KeyError, FileNotFoundError):
        return PLANNED_MAX
    return units.to_si(e.data["high"], e.data["unit"])


def arc_top(cap: float | None) -> float | None:
    """The fastest gravity-arc release to try under a planned cap (m/s): the cap less the air margin, since the
    plan adds AIR_MARGIN to what the arc needs."""
    from cortex.concept.flight.fly import AIR_MARGIN
    return None if cap is None else cap / AIR_MARGIN


def _fly(field, pc, mark, P, D, A, S):
    """Fly m releases of every lane: P, D, A are (m, lanes, 3) positions, unit directions and piece axes, S the m
    speeds. Returns the codes (m, lanes) and the raw result."""
    out = fly(field, pc, P.reshape(-1, 3), (S[:, None, None] * D).reshape(-1, 3), A.reshape(-1, 3), mark)
    return out["code"].reshape(P.shape[:2]), out


def search(concept: Concept, field, mark: dict, game: str, root: Path = pack.GAMES, at=None, keep=None,
           top: float | None = None) -> dict:
    """Everything known about the concept's exits against one target marker: {clean: [(distance, speed, where,
    setting, bearing, setting index)], ...}: every release whose gravity arc goes in with nothing in the way. Every
    joint setting the concept printed is tried. `at` replaces the places tried, [(bearing, distance)], and `keep`
    says which standing places (x, y, heading) are allowed. `top`: the fastest the concept lets a piece go (m/s; a
    placing arm's speed), else SPEED_MAX."""
    pc = piece(game, mark["piece"], root)
    sets = [held(ex, pc) for ex in concept.settings.values()]
    flat = np.hypot(*mark["entry"][:2])
    bearings = [np.degrees(np.arctan2(mark["entry"][1], mark["entry"][0]))] if flat > 0.3 else BEARINGS_DEG
    speeds = np.arange(SPEED_MIN, (SPEED_MAX if top is None else max(top, SPEED_MIN)) + 1e-9, SPEED_STEP)
    # first pass, no field: which (setting, bearing, distance, speed) would go in if nothing were in the way
    pairs = [(b, dist) for b in bearings for dist in DISTANCES_M] if at is None else at
    tur = turret_of(concept)
    cases = [(si, b, dist, *_releases(ex, mark, b, dist, pc.shape == "torus", tur))
             for si, ex in enumerate(sets) for b, dist in pairs]
    cases = [c[:7] for c in cases if within_travel(concept, c[7]) and (keep is None or keep(c[3]))]
    out = {"clean": [], "piece": pc, "tried": 0, "would": 0, "stood": 0, "nearest": None, "blocked": [],
           "settings": [ex.setting for ex in sets],
           "slope": f"{abs(np.degrees(np.arcsin(mark['entry'][2]))):.0f} deg "
                    f"{'below' if mark['entry'][2] < 0 else 'above'} level"}
    if not cases:
        return out | {"nowhere": True}
    n, m = len(speeds), len(cases)
    # exits with different lane counts (an arm's tip and a 2-lane shooter in one concept) are flown apart
    good = np.zeros((m, n), dtype=bool)
    why = np.zeros(len(WHY) - 1, dtype=int)
    near = None
    for lanes in sorted({len(c[4]) for c in cases}):
        idx = [k for k, c in enumerate(cases) if len(c[4]) == lanes]
        P, D, A = (np.repeat(np.array([cases[k][j] for k in idx]), n, axis=0) for j in (4, 5, 6))
        code, raw = _fly(None, pc, mark, P, D, A, np.tile(speeds, len(idx)))
        good[idx] = (code >= RIM).all(1).reshape(len(idx), n)
        why += np.bincount(raw["why"], minlength=len(WHY))[1:]
        k = int(raw["closest"].argmin())
        if near is None or raw["closest"][k] < near[0]:
            near = (float(raw["closest"][k]), raw["off"][k], cases[idx[k // (n * lanes)]][2],
                    float(speeds[(k // lanes) % n]))
        out["tried"] += len(idx) * n * lanes
    for k, c in enumerate(cases):
        sp = sets[c[0]].speed
        if sp is not None and sp < PLACE_SPEED_MAX:
            good[k] &= speeds <= sp + 1e-9
    out["nearest"] = (near[0], near[1], int(why.argmax()) + 1 if why.any() else 0, near[2], near[3])
    out["why"] = why                                     # misses by reason (WHY[1:]), nothing in the way
    # per place to stand, the CARRY settings with the most speeds that go in move on to the real field
    score = good.sum(1)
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
        for sp in maybe[(_fly(field, pc, mark, *tile, maybe)[0] == CLEAN).all(1)]:
            out["clean"].append((dist, float(sp), where, sets[si].setting, b, si))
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
    """What a search is summed up by: ("clean", the hits on the side most of them are on, the best release, its run
    of speeds); None when it scores nowhere. `describe` and the report both read it."""
    hits = found["clean"]
    if not hits:
        return None
    side = max({h[4] for h in hits}, key=lambda b: sum(h[4] == b for h in hits))
    hits = [h for h in hits if h[4] == side]
    return ("clean", hits, *best(hits))


def describe(found: dict, name: str) -> tuple[bool, str, tuple | None]:
    """One line for a search, and the release to plan around (None if it scores nowhere)."""
    from cortex.concept.flight.fly import AIR_MARGIN
    head = f"scores {name}: "
    summed = band(found)
    if summed:
        _, hits, top, run = summed
        fast = max(h[1] for h in hits)
        return True, (f"{head}a gravity arc goes in from {_span([h[0] for h in hits], 'in.', units.IN)} at "
                      f"{_span([h[1] for h in hits], 'ft/s', 0.3048)} (no air); best {top[0] / units.IN:.0f} in. at "
                      f"{top[1] / 0.3048:.1f} ft/s" + (f", setting {top[3]}" if len(found["settings"]) > 1 else "")
                      + f", speed run {run * SPEED_STEP / 0.3048:.1f} ft/s; plan an exit speed of "
                      f"{top[1] * AIR_MARGIN / 0.3048:.0f} ft/s there (plus {AIR_MARGIN - 1:.0%} for air), "
                      f"{fast * AIR_MARGIN / 0.3048:.0f} ft/s for the farthest"), top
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
