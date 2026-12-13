"""The capability table (phase 4b): what a concept can do, measured, with no pass, fail or ranking. The team reads it
and decides (docs/decisions.md, "Capabilities, not requirements").

The columns come from the game pack: every target and every pickup its markers name, grouped (the same target on
each face and alliance is one column; the first marker of a group stands for it), each from the robot's front and
from its back; then stow height, the slowest move, a cycle per pack test from its pickup, and weight. Every number is
geometry and timing: no physics past a piece's flight.

What a concept holds comes from its `CX hold` lines (the last arm's effector: where the piece is held, which way it
leaves, its length, whether it passes through, its exit speed, the poses it is held in). A record from before those
lines (concepts A to C, E) has its one hold read back off its first `CX exit` line with an `axis:`: the exit is the
piece's leading end at that pose, carried back to the arm's home frame through the rig.

The checks per column:
- **a target, front or back**: every pose's held piece, by its leading end and (passing through) by its other end,
  goes to the reach search (`cortex.concept.flight.reach`) as a setting. The robot may stand anywhere it does not
  touch the field, so a piece let go short of its target counts: it flies from where it is let go, at up to the
  hold's exit speed, and the table says how far short. Front or back is the side of the robot the end is on.
- **a pickup, front or back**: the end a piece comes in by (the front end; the other too when it passes through) is
  brought to the pickup spot with the robot (bumpers and all) clear of the field: an opening's piece drops into it
  from the opening (the end below the opening's top and no more than PICKUP_DROP_M below its bottom, within
  PICKUP_TOL_M of its plane); a piece on the floor or seated on a field element is reached when a held ball's
  centre comes within PICKUP_TOL_M of its centre, or a tube's end comes over it within PICKUP_TOL_M and within the
  piece's radius plus PICKUP_TOL_M of its height.
- **motion times** under the joints' profiles: each joint's `accel:` / `vel:` caps, else the pack's
  `joint_accel_revolute` / `joint_accel_prismatic` (cortex.concept.rig): the slowest move between the block's poses,
  and each cell's move from the main pickup's pose.
"""
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from cortex.concept import pack
from cortex.concept.cx import Concept, Exits, _turn

IN = 0.0254
PICKUP_TOL_M = 0.075     # ESTIMATED: how near an intake must bring its mouth to a piece to take it (3 in)
PICKUP_DROP_M = 0.25     # ESTIMATED: how far a piece let out of a pickup opening may fall into the robot (10 in)
STAND_STEPS_M = np.arange(-0.15, 0.60, 0.0127)   # where the robot stands, its end short (+) or past (-) the spot
BEARINGS_DEG = (0, 90, 180, 270)
SIDE_WORDS = {"red", "blue", "pos", "neg", "x", "y", "a", "b", "c"}   # marker-name words that say where, not what


@dataclass
class Held:
    """One pose's held piece, robot frame (inches): its leading end, the way it leaves, its length."""
    arch: str
    pose: str
    piece: str
    front: np.ndarray
    way: np.ndarray
    length: float
    ends: str
    speed: float
    tilt_max: float | None = None     # deg it may arrive tilted off a peg and still settle (a drop), else fly's

    def ends_at(self) -> list[tuple[str, np.ndarray, np.ndarray]]:
        """("front" | "back" of the piece, the end, the way that end leaves): the leading end, and the other end
        when the piece passes through."""
        out = [("front", self.front, self.way)]
        if self.ends == "both" and self.length > 0:
            out.append(("back", self.front - self.length * self.way, -self.way))
        return out


def side(end: np.ndarray) -> str:
    """The robot's side an end is on."""
    return "front" if end[0] >= 0 else "back"


def columns(marks: dict) -> list[dict]:
    """The pack's columns: {label, use, piece, kind, marker (the one that stands for the group)}, targets first."""
    seen = {}
    for name, m in marks.items():
        if m["use"] not in ("target", "pickup"):
            continue
        words = [w for w in name.split("_") if w not in SIDE_WORDS and not (w[0] == "f" and w[1:].isdigit())]
        label = "_".join(words) or name
        seen.setdefault((m["use"], label), {"label": label, "use": m["use"], "piece": m["piece"], "kind": m["kind"],
                                            "marker": name})
    return [c for c in seen.values() if c["use"] == "target"] + [c for c in seen.values() if c["use"] == "pickup"]


def main_piece(game: str, marks: dict, root: Path = pack.GAMES) -> str | None:
    from cortex.concept.rate import cycles
    found, _ = cycles.load(game, marks, root)
    first = next(iter(found.values()), None)
    return marks[first["target"]]["piece"] if first else None


def _vec(s: str) -> np.ndarray:
    return np.array([float(v) for v in s.split(",")])


def _arch_joint(rig, arch: str) -> str | None:
    for j in rig.joints.values():
        if j.arch == arch and not j.follows and j.kind == "revolute":
            return j.name
    return None


def holds_of(concept: Concept) -> list[dict]:
    """The concept's holds: its `CX hold` lines, else one read off its first exit with an axis (home frame)."""
    rig = concept.rig
    if rig is None:
        return []
    if rig.holds:
        return [dict(h) for h in rig.holds]
    # each exit pose as its exit says (those blocks turned the piece to point down at each pose), the other poses
    # as the first exit holds it
    out = []
    for ex in concept.settings.values():
        pose = rig.pose_of(ex.setting)
        joint = _arch_joint(rig, ex.setting[: -len(pose) - 1]) if pose else None
        if ex.local_a is None or joint is None:
            continue
        lead = ex.local_a[0] if ex.local_a[0] @ ex.local_d[0] >= 0 else -ex.local_a[0]
        m = rig.place(rig.pose_values(pose), joint)
        at = m[:3, :3].T @ (ex.local_p[0] / IN - m[:3, 3])
        way = m[:3, :3].T @ lead
        out.append({"arch": rig.joints[joint].arch, "joint": joint, "at_in": ",".join(f"{v:.6f}" for v in at),
                    "dir": ",".join(f"{v:.6f}" for v in way), "ends": "front", "speed": str(ex.speed or 1.0),
                    "poses": pose, "from": f"read off its exit {ex.setting}"})
    if out:
        rest = [p for p in rig.poses if p not in {h["poses"] for h in out}]
        if rest:
            out.append(out[0] | {"poses": ",".join(rest)})
    return out


def held(concept: Concept, game: str, marks: dict, root: Path = pack.GAMES) -> list[Held]:
    """Every pose's held piece in the robot's frame."""
    from cortex.concept.flight.fly import piece
    rig = concept.rig
    out = []
    main = main_piece(game, marks, root)
    for h in holds_of(concept):
        name = h.get("piece") or main
        length = float(h["length_in"]) if "length_in" in h else piece(game, name, root).length / IN
        at, way = _vec(h["at_in"]), _vec(h["dir"])
        for pose in h["poses"].split(","):
            if pose not in rig.poses:
                continue
            m = rig.place(rig.pose_values(pose), h["joint"])
            out.append(Held(h["arch"], pose, name, m[:3, :3] @ at + m[:3, 3], m[:3, :3] @ way / np.linalg.norm(way),
                            length, h.get("ends", "front"), float(h.get("speed", 1.0)),
                            float(h["tilt_max_deg"]) if "tilt_max_deg" in h else None))
    return out


def _exits(hs: list[Held]) -> tuple[dict, list[tuple[Held, str, str]]]:
    """Settings for the reach search, one per held piece's releasing end (robot at the origin, heading 0), and what
    each is: (held, which end, robot side)."""
    sets, what = {}, []
    for h in hs:
        for end, p, d in h.ends_at():
            name = f"{h.arch}{'.back' if end == 'back' else ''}_{h.pose}"
            P, D = (p * IN)[None], d[None] / np.linalg.norm(d)
            A = None if h.length <= 0 else D
            sets[name] = Exits(name, [1], P, D, h.speed, P, D, A, A)
            what.append((h, end, side(p)))
    return sets, what


def target(concept: Concept, field, col: dict, mark: dict, hs: list[Held], game: str, root=pack.GAMES) -> dict:
    """{front, back}: each None (it never gets there) or {how: robust | clean, pose, end, short_in, speed, drop}. A
    hold with its own tilt limit (a drop, ESTIMATED) is flown with that limit; `drop` says the cell leans on it."""
    from cortex.concept.flight import reach
    from cortex.concept.flight.fly import WHY
    mine = [h for h in hs if h.piece == col["piece"]]
    out = {"front": None, "back": None}
    if not mine:
        return out
    found, what, why, would = {"robust": [], "clean": []}, [], np.zeros(len(WHY) - 1, int), 0
    searched = []
    for tilt in dict.fromkeys(h.tilt_max for h in mine):      # one search per tilt limit; hits renumbered into `what`
        group = [h for h in mine if h.tilt_max == tilt]
        sets, these = _exits(group)
        m = mark if tilt is None else mark | {"tilt_max": tilt}
        variant = replace(concept, settings=sets)
        got = reach.search(variant, field, m, game, root, top=max(h.speed for h in group))
        searched.append((variant, got, m))
        for how in found:
            found[how] += [(*hit[:5], hit[5] + len(what)) for hit in got[how]]
        why += got.get("why", 0)
        would += got.get("would", 0)
        what += these
    for how in ("robust", "clean"):
        for s in ("front", "back"):
            if out[s]:
                continue
            hits = [h for h in found[how] if what[h[5]][2] == s]
            if not hits:
                continue
            top, run = reach.best(hits)
            hd, end, _ = what[top[5]]
            out[s] = {"how": how, "pose": hd.pose, "end": end, "short_in": top[0] / IN, "speed": top[1],
                      "stand": tuple(float(v) for v in top[2]), "drop": hd.tilt_max is not None}
    if out["front"] is None and out["back"] is None:
        short = None
        if would:
            backs = [b for b in (reach.in_the_way(field, v, got, m) for v, got, m in searched) if b is not None]
            short = min(backs) / IN if backs else None
        out["why"] = miss_reason(why, would, short)
    return out


def miss_reason(why, would: int, short_in: float | None = None) -> str:
    """Why nothing scored, the check the shots got furthest through: in the way of the field (with how far the
    robot must back off to clear it, `short_in`, when known), then too fast (lined up but over fly's arrival limit,
    ESTIMATED), not lined up, from the wrong side."""
    from cortex.concept.flight.fly import PEG_TILT_MAX_DEG, TOSS_SPEED_MAX
    from cortex.concept.flight.reach import BACK_MAX_M
    if would:
        head = "the robot or the field is in the way where it would score"
        if short_in is None:
            return head
        if not np.isfinite(short_in):
            return f"{head}: more than {BACK_MAX_M / IN:.0f} in short"
        return (f"{head}: it clears {short_in:.0f} in further back, so it is {short_in:.0f} in short (a longer "
                "beam, or the pivot forward or higher)")
    if why[2]:
        return f"lined up but arrives faster than {TOSS_SPEED_MAX:g} m/s (ESTIMATED: prototype it)"
    if why[1]:
        return f"never lined up: off-centre, or tilted past {PEG_TILT_MAX_DEG:g} deg (or its drop tolerance)"
    if why[0]:
        return "only from the wrong side"
    if why[3]:
        return "the piece has no bore for a peg"
    return "never gets there"


def _clear(field, concept: Concept, pose_setting: str, where: np.ndarray, spot: np.ndarray, near: float) -> np.ndarray:
    """Which stands (n, 3: x, y, heading deg) leave the whole robot, bumpers too, clear of the field; what is
    within `near` of the spot (the piece and what holds it) and on the carpet does not count."""
    from cortex.concept.flight import reach
    pts, _ = reach.rig_points(concept, pose_setting)
    ok = np.ones(len(where), bool)
    for k, (x, y, hdg) in enumerate(where):
        w = pts @ _turn(hdg).T + [x, y, 0]
        keep = (w[:, 2] > reach.FLOOR_SKIN_M) & (np.linalg.norm(w - spot, axis=1) > near)
        ok[k] = not (keep.any() and field.touching(w[keep], reach.BOX_SKIN_M).any())
    return ok


def pickup(concept: Concept, field, col: dict, mark: dict, hs: list[Held], radius: float) -> dict:
    """{front, back}: each {pose, end, ok, off_in (horizontal), dz_in (the end above the spot's centre or the
    opening's centre)} for the nearest reach of a clear robot; None when no held piece is that piece."""
    out = {"front": None, "back": None}
    opening = col["kind"] == "opening"
    spot = mark["position"] if opening else mark.get("centre", mark["position"] - radius * mark["entry"])
    if opening:
        z = mark["outline"][:, 2]
        lo, hi = z.min() - PICKUP_DROP_M, z.max() + PICKUP_TOL_M
        e = -mark["entry"][:2]
        bearings = [float(np.degrees(np.arctan2(e[1], e[0])))]
    else:
        bearings = BEARINGS_DEG
    for h in (h for h in hs if h.piece == col["piece"]):
        for end, p, _ in h.ends_at():
            E = p * IN
            s = side(p)
            for b in bearings:
                u = np.array([np.cos(np.radians(b)), np.sin(np.radians(b))])
                hdg = b - np.degrees(np.arctan2(E[1], E[0]))
                r = _turn(hdg)[:2, :2]
                stands = []
                for st in STAND_STEPS_M:
                    xy = spot[:2] - st * u - r @ E[:2]
                    stands.append((xy[0], xy[1], hdg))
                stands = np.array(stands)
                clear = _clear(field, concept, f"{h.arch}_{h.pose}", stands, spot, radius + PICKUP_TOL_M)
                if not clear.any():
                    continue
                k = np.flatnonzero(clear)[np.abs(STAND_STEPS_M[clear]).argmin()]
                off, dz = abs(STAND_STEPS_M[k]), E[2] - spot[2]
                if opening:
                    ok = off <= PICKUP_DROP_M and lo <= E[2] <= hi
                elif h.length <= 0:
                    ok = np.hypot(off, dz) <= PICKUP_TOL_M
                else:
                    ok = off <= PICKUP_TOL_M and abs(dz) <= radius + PICKUP_TOL_M
                got = {"pose": h.pose, "end": end, "ok": bool(ok), "off_in": off / IN, "dz_in": dz / IN,
                       "stand": tuple(float(v) for v in stands[k])}
                best = out[s]
                # a reach at the block's own pickup pose (`intake`) stands for the column, else the nearest
                rank = (ok, h.pose == "intake", -abs(dz))
                if best is None or rank > (best["ok"], best["pose"] == "intake", -abs(best["dz_in"] * IN)):
                    out[s] = got
    return out


def _envelope(concept: Concept, key: str, pose: str = "stow") -> float | None:
    """An envelope number at a pose; for "stow", a rig without one gives its start pose's (the line carrying the
    start checks)."""
    from cortex.concept.cx import PAIR
    env = [ln for ln in concept.lines if ln.startswith("CX envelope ")]
    starts = [ln for ln in env if "start_height" in ln or "(starting height)" in ln] if pose == "stow" else []
    for ln in env + starts:
        f = dict(PAIR.findall(ln))
        if f.get("pose", "").lower() == pose or ln in starts:   # shooter concepts print the CxPose enum (STOW)
            return float(f[key]) if key in f else None
    return None


def _weight(concept: Concept) -> float | None:
    from cortex.concept.cx import PAIR
    for ln in concept.lines:
        if ln.startswith("CX check mass "):
            return float(dict(PAIR.findall(ln))["r103_lb"])
    return None


def accel_defaults(game: str, root: Path = pack.GAMES) -> dict:
    """The pack's profile defaults: {"revolute": deg/s^2, "prismatic": in/s^2} (missing ones left out)."""
    found = {e.where: e for e in pack.entries(game, root)[0]}
    out = {}
    for kind in ("revolute", "prismatic"):
        e = found.get(f"estimates.yaml:estimates.joint_accel_{kind}")
        if e:
            out[kind] = float(e.data["nominal"])
    return out


def table(concept: Concept, field, game: str, label: str = "", root: Path = pack.GAMES, cycles: bool = True) -> dict:
    """One concept's row: {label, cells: {column: {front, back}}, columns, stow_in, slowest, weight_lb, cycles,
    tests (each pack test's result, its cycle's parts), pickup_pose, holds, why (column: why nothing
    scored)}. A cell's `stand` is where the robot
    stood for it (x, y in metres, heading in degrees, the field's frame)."""
    from cortex.concept.field import markers, radii
    from cortex.concept.rig import moves_in_order
    marks = markers.load(game, root)
    cols = columns(marks)
    row = {"label": label, "columns": cols, "cells": {}, "stow_in": _envelope(concept, "height_in"),
           "weight_lb": _weight(concept), "slowest": None, "cycles": {}, "tests": [], "holds": holds_of(concept),
           "why": {}}
    rig = concept.rig
    if rig is None:
        return row
    rig.accel_default = accel_defaults(game, root)
    hs = held(concept, game, marks, root)
    rad = radii(game, root)
    for col in cols:
        mark = marks[col["marker"]]
        cell = (target(concept, field, col, mark, hs, game, root) if col["use"] == "target"
                else pickup(concept, field, col, mark, hs, rad.get(col["piece"], 0.0)))
        if cell.get("why"):
            row["why"][col["label"]] = cell.pop("why")
        row["cells"][col["label"]] = cell
    # the main pickup (the pack tests') and its pose: the cells' moves start there
    from cortex.concept.rate import cycles
    found, _ = cycles.load(game, marks, root)
    first = next(iter(found.values()), None)
    pick = None
    if first:
        main = next(c for c in cols if c["marker"] == first["pickup"] or c["label"] == _label(first["pickup"]))
        got = [v for v in row["cells"][main["label"]].values() if v and v["ok"]]
        pick = got[0]["pose"] if got else None
        row["main_pickup"] = main["label"]
    # the moves start at the block's own pickup pose (`intake`, as the rate budget's), else where the main pickup is
    # reached
    row["pickup_pose"] = pick = "intake" if "intake" in rig.poses else (pick or rig.poses[0])
    for cell in row["cells"].values():
        for v in cell.values():
            if v and "pose" in v:
                v["move_s"] = rig.move_seconds(pick, v["pose"])["t_s"]
    moves = [(a, b, rig.move_seconds(a, b)) for a, b in moves_in_order(rig)]
    if moves:
        a, b, m = max(moves, key=lambda t: t[2]["t_s"])
        row["slowest"] = {"from": a, "to": b, "t_s": m["t_s"], "joint": m["slowest"]}
    if cycles:
        done, _ = cycles.results(concept, field, marks, game, root=root)
        row["cycles"] = {r["name"]: (r["cycle"]["total"] if r["cycle"] else None) for r in done}
        row["tests"] = done
    return row


def _label(name: str) -> str:
    return "_".join(w for w in name.split("_") if w not in SIDE_WORDS and not (w[0] == "f" and w[1:].isdigit()))


def cell_text(v: dict | None, use: str) -> str:
    if v is None:
        return "-"
    if use == "target":
        short = f", {v['short_in']:.0f} in short" if v["short_in"] >= 0.5 else ""
        drop = ", by a drop (ESTIMATED: prototype it)" if v.get("drop") else ""
        other = ", other end" if v["end"] == "back" else ""
        return f"{v['how']} ({v['pose']}{other}{short}{drop}, {v['move_s']:.2f} s)"
    if not v["ok"]:
        return f"- (nearest {v['pose']}: {v['off_in']:.0f} in off, {v['dz_in']:+.0f} in)"
    return f"yes ({v['pose']}{', other end' if v['end'] == 'back' else ''}, {v['move_s']:.2f} s)"


def lines(rows: list[dict]) -> list[str]:
    """The table as text: one block per column, a line per concept; then the other numbers."""
    if not rows:
        return []
    out = ["capabilities: what each concept does, measured (no pass, fail or ranking). Target cells: how it "
           "scores (robust / clean), the pose, how far short it lets go, the move from its pickup pose."]
    width = max(len(r["label"]) for r in rows)
    for col in rows[0]["columns"]:
        for s in ("front", "back"):
            out.append(f"{col['label']} ({col['use']}, {col['piece']}) from the {s}:")
            for r in rows:
                text = cell_text(r["cells"].get(col["label"], {}).get(s), col["use"])
                if text == "-" and r.get("why", {}).get(col["label"]):
                    text = f"- ({r['why'][col['label']]})"
                out.append(f"  {r['label']:<{width}}  {text}")
    out.append("other numbers:")
    for r in rows:
        sl = r["slowest"]
        cyc = ", ".join(f"{k} {v:.1f} s" if v else f"{k} -" for k, v in r["cycles"].items())
        stow = "-" if r["stow_in"] is None else f"{r['stow_in']:.1f} in"
        weight = "-" if r["weight_lb"] is None else f"{r['weight_lb']:.1f} lb"
        out.append(f"  {r['label']:<{width}}  stow {stow} tall; slowest move "
                   + (f"{sl['t_s']:.2f} s ({sl['from']} to {sl['to']}, {sl['joint']})" if sl else "-")
                   + f"; weight {weight}" + (f"; cycle from {r.get('main_pickup')}: {cyc}" if cyc else ""))
    return out
