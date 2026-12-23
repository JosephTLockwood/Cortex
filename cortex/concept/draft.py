"""A concept drafted on this computer, before Onshape (roadmap Q1): its joints and boxes as the FeatureScript library
makes them, its moves swept by the library's rules, and a block model SolidCraft draws.

- `from_result`: a geometry search result to a rig (`cortex.concept.rig.Rig`), the numbers rounded as `search.keys`
  prints them, so the draft is what Onshape would build from those keys. Mirrors cxElevator, cxArm and cxFrameSpec in
  featurescript/archetypes/archetypes.fs: change both together (tests/concept/test_draft.py compares them with
  recorded builds).
- `sweep`: cxSweepMove, the same steps, sample points and skipped pairs. One difference: the library stops looking for
  a deeper overlap once a clearance is 0 or less (its boxes' gap, never below 0, can't beat it), so it prints the
  first contact of a move, and a contact at exactly 0 hides a later overlap. `sweep` finds the least of the whole move;
  `library=True` repeats the library's own answer, for comparing with a recording.
- `commands`: the model as SolidCraft commands (boxes, joints, one motion study); `pictures` and `save` run them.

It checks boxes against boxes, the frame, bumpers and floor. It doesn't check the held piece, the field, a hand-off,
loads or anything a concept adds by hand (funnels, intakes): those stay Onshape's and `verdict`'s job.
"""
import json
import os
import shutil
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from itertools import product
from pathlib import Path

import numpy as np

from cortex.concept.rig import Joint, Link, Rig

SWEEP_MAX = 24                       # archetypes.fs: the most steps a move is checked in
STEP = {"revolute": 2.5, "prismatic": 0.5}
MOTOR_R, MOTOR_LEN = 1.3479, 2.6     # KRAKEN.X60, in: the motor every block in a search result gets
KINDS = ("link", "frame", "bumper", "floor")
MM = 25.4


# --- the rig a search result builds -----------------------------------------------------------------------------

def _joint_box(rig: Rig, name: str, joint: str, lo, hi):
    """A box at home (robot frame) as a link, kept relative to its joint's origin as `CX link` prints it."""
    o = np.zeros(3) if joint == "robot" else rig.joints[joint].origin
    rig.links[name] = Link(name, joint, np.asarray(lo, float) - o, np.asarray(hi, float) - o, None)


def _turned(base, tilt: float, lo, hi) -> tuple[np.ndarray, np.ndarray]:
    """elevBox: the upright box round a mast-local box leaned `tilt` deg forward about the mast's base."""
    t = np.radians(tilt)
    r = np.array([[np.cos(t), 0, np.sin(t)], [0, 1, 0], [-np.sin(t), 0, np.cos(t)]])
    pts = np.array(list(product(*zip(lo, hi, strict=True)))) @ r.T + base
    return pts.min(0), pts.max(0)


def _lean(tilt: float, x: float, z: float) -> np.ndarray:
    t = np.radians(tilt)
    return np.array([x * np.cos(t) + z * np.sin(t), 0.0, -x * np.sin(t) + z * np.cos(t)])


def _elevator(rig: Rig, name: str, parent: str, base, tilt: float, tube: float, travel: float, values: dict,
              car_w: float, car_h: float, stages: int) -> np.ndarray:
    """cxElevator (cascade, two X60s): its joints and links; returns its carriage connector at home."""
    base, axis, lift = np.asarray(base, float), _lean(tilt, 0, 1), f"{name}.lift"
    rig.joints[lift] = Joint(lift, "prismatic", parent, axis, base, (0.0, travel), (-0.25, travel + 0.25), values)
    for k in range(1, stages):
        n, top = f"{name}.stage{k + 1}", travel * k / stages
        rig.joints[n] = Joint(n, "prismatic", parent, axis, base, (0.0, top), (0.0, top),
                              {p: v * k / stages for p, v in values.items()}, lift, [(0.0, 0.0), (travel, top)])
    for k in range(stages):
        y = car_w / 2 + 0.75 + (stages - 1 - k) * 1.25
        for side, tag in ((-1, "r"), (1, "l")):
            _joint_box(rig, f"{name}.stage{k + 1}_{tag}", f"{name}.stage{k + 1}" if k else parent,
                       *_turned(base, tilt, (-1, side * y - 0.5, k), (1, side * y + 0.5, k + tube)))
    _joint_box(rig, f"{name}.carriage", lift,
               *_turned(base, tilt, (-1, -car_w / 2, stages), (1, car_w / 2, stages + car_h)))
    _joint_box(rig, f"{name}.motors", parent,
               *_turned(base, tilt, (-1.25 - MOTOR_LEN, -MOTOR_R, 1.5 - MOTOR_R), (-1.25, MOTOR_R, 4.4 + MOTOR_R)))
    return base + _lean(tilt, 1.0, stages + car_h / 2)


def _arm(rig: Rig, name: str, parent: str, pivot, length: float, width: float, depth: float, eff: float,
         values: dict, span: tuple[float, float]) -> np.ndarray:
    """cxArm: its joint, beam, effector and motor; returns its tip at home."""
    pivot, j = np.asarray(pivot, float), f"{name}.pivot"
    rig.joints[j] = Joint(j, "revolute", parent, np.array([0.0, -1.0, 0.0]), pivot, span,
                          (span[0] - 5, span[1] + 5), values)
    _joint_box(rig, f"{name}.beam", j, pivot + (-1, -width / 2, -depth / 2), pivot + (length, width / 2, depth / 2))
    if eff > 0:
        _joint_box(rig, f"{name}.effector", j, pivot + (length - eff, -3.25, -2.5), pivot + (length, 3.25, 2.5))
    face = pivot + (-2.0, -width / 2 - 0.25, -2.0)
    _joint_box(rig, f"{name}.motor", parent, face - (MOTOR_R, MOTOR_LEN, MOTOR_R), face + (MOTOR_R, 0, MOTOR_R))
    return pivot + (length, 0, 0)


def from_result(res, frame, rl) -> Rig:
    """The rig a concept built from `search.keys(res, frame, rl)` has."""
    from cortex.concept import search
    ch, s = search.Chain(res.family, frame, rl), res.sizes

    def n(v) -> float:                                        # as the keys print it
        return float(search._n(float(v)))

    rig = Rig(list(res.poses), None, {"height_max": rl.height, "extension_max": rl.ext, "start_height_max": rl.start,
                                      "bumper_gap": frame.gap}, {}, {}, [])
    h, w, b = frame.length / 2, frame.width / 2, frame.bumper
    z0, z1 = frame.bumper_lo, frame.bumper_hi
    for name, lo, hi in (("drive", (-h, -w, frame.bottom), (h, w, frame.deck)),
                         ("bumper_front", (h, -w - b, z0), (h + b, w + b, z1)),
                         ("bumper_back", (-h - b, -w - b, z0), (-h, w + b, z1)),
                         ("bumper_left", (-h, w, z0), (h, w + b, z1)),
                         ("bumper_right", (-h, -w - b, z0), (h, -w, z1))):
        _joint_box(rig, f"frame.{name}", "robot", lo, hi)
    parent, mount, tilt = "robot", None, 0.0
    for i, j in enumerate(ch.parts):
        last = i == len(ch.parts) - 1
        if j.kind == "slide":
            vals = {p: n(v[j.name]) for p, v in res.poses.items()}
            travel = float(np.ceil(max(v[j.name] for v in res.poses.values())))
            if j.on == "frame":
                tilt = n(s.get(f"{j.name}.tilt", 0.0))
                base = (n(s[f"{j.name}.x"]), 0.0, n(ch.base_z(s, j)))
                mount = _elevator(rig, j.name, parent, base, tilt, n(ch.tube(j, s)), travel, vals, 18.0,
                                  search.CAR_H[j.name], search.STAGES)
            else:                                             # a telescope along the arm it rides on
                tilt = 90.0
                mount = _elevator(rig, j.name, parent, mount + (search.TELE_AT, 0, 0), tilt,
                                  n(s[f"{j.name}.tube"]), travel, vals, 10.0, search.CAR_H[j.name], search.STAGES)
            parent = f"{j.name}.lift"
            continue
        if j.on == "frame":
            pivot = np.array([n(s[f"{j.name}.x"]), 0.0, n(s[f"{j.name}.z"])])
        elif j.on == "slide":
            off = _lean(tilt, float(ch.size(s, j, "dx")), float(ch.size(s, j, "dz")))
            pivot = mount + [n(v) for v in off]
        else:
            pivot = mount
        fixed = j.kind == "fixed"
        vals = {p: float(s[f"{j.name}.deg"] if fixed else v[j.name]) for p, v in res.poses.items()}
        span = search._range(vals)
        carries = not last and ch.parts[i + 1].kind == "slide"
        length = search.TELE_AT if carries else n(s[f"{j.name}.length"])
        width, depth = (1.0, 2.0) if fixed or carries else (5.0, 3.0)
        tip = _arm(rig, j.name, parent, pivot, length, width, depth, length if fixed else 6.0 if last else 0.0,
                   {p: n(v) for p, v in vals.items()}, span)
        mount, parent = pivot if carries else tip, f"{j.name}.pivot"
    return rig


# --- the moves --------------------------------------------------------------------------------------------------

def _arch(name: str) -> str:
    return name.split(".", 1)[0]


def skipped(rig: Rig, a: Link, b: Link) -> bool:
    """cxSkipPair: a link against its own joint's or its parent joint's links, and a block's own sliding parts."""
    def child(c: Link, p: Link) -> bool:
        if c.joint == "robot":
            return False
        pj = rig.joints[c.joint].parent
        return pj == p.joint and (pj != "robot" or _arch(c.joint) == _arch(p.name))

    def slides(k: Link) -> bool:
        return k.joint == "robot" or rig.joints[k.joint].kind == "prismatic"

    def block(k: Link) -> str:
        return _arch(k.name if k.joint == "robot" else k.joint)

    return (a.joint == b.joint or child(a, b) or child(b, a)
            or (block(a) == block(b) and slides(a) and slides(b)))


def _samples(lo: np.ndarray, hi: np.ndarray) -> np.ndarray:
    """linkSamples: a box's four long edges every 2 in, corners included."""
    d = hi - lo
    k = int(np.argmax(d))
    n = max(1, int(np.ceil(d[k] / 2 - 1e-9)))
    a, b = (k + 1) % 3, (k + 2) % 3
    out = np.zeros(((n + 1) * 4, 3))
    for r, (i, u, v) in enumerate(product(range(n + 1), (lo[a], hi[a]), (lo[b], hi[b]))):
        out[r, k], out[r, a], out[r, b] = lo[k] + d[k] * i / n, u, v
    return out


def _dist(p: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> float:
    """Least signed distance from points to a box (negative inside)."""
    out = np.linalg.norm(np.maximum(np.maximum(lo - p, p - hi), 0.0), axis=1)
    inside = np.minimum(p - lo, hi - p).min(1)
    return float(np.where(out > 0, out, -inside).min())


def _gap(a, b) -> float:
    return float(np.linalg.norm(np.maximum(np.maximum(b[0] - a[1], a[0] - b[1]), 0.0)))


@dataclass
class Move:
    start: str
    end: str
    steps: int
    clear: dict         # link, frame, bumper, floor -> the least clearance (in; inf: nothing to meet)
    at: dict            # the step of each
    pair: str           # the two links of `clear["link"]`
    height: float
    height_at: int
    extension: float
    extension_at: int
    joint: str          # "" or the joint out of its range
    why: list

    @property
    def ok(self) -> bool:
        return not self.why

    @property
    def problems(self) -> set[str]:
        """What is wrong, by kind: link, frame, bumper, floor, joint, extension, height."""
        return {w[0] for w in self.why}


def steps(rig: Rig, a: str, b: str) -> list[dict]:
    """cxRigSweep: every joint's value at each step of a move, the driven joints linear and together."""
    va, vb = rig.pose_values(a), rig.pose_values(b)
    n = max([1] + [int(np.ceil(abs(vb[j.name] - va[j.name]) / STEP[j.kind] - 1e-9)) for j in rig.driven()])
    n = min(n, SWEEP_MAX)
    return [rig.values({j.name: va[j.name] + (vb[j.name] - va[j.name]) * i / n for j in rig.driven()})
            for i in range(n + 1)]


def _frame_of(rig: Rig) -> tuple[list, list, float, float]:
    """The frame's box, the bumpers' and the frame's half length and width, from the `frame.` links."""
    if "frame.drive" not in rig.links:
        raise ValueError("no frame.drive link: nothing to check the moves against")
    d = rig.links["frame.drive"]
    bumpers = [(k.lo, k.hi) for k in rig.links.values() if k.name.startswith("frame.bumper")]
    return [(d.lo, d.hi)], bumpers, float(d.hi[0]), float(d.hi[1])


def sweep(rig: Rig, a: str, b: str, library: bool = False) -> Move:
    """cxSweepMove: a move from pose a to pose b, checked at every step."""
    frame, bumper, half_l, half_w = _frame_of(rig)
    body = [k for k in rig.links.values() if not k.name.startswith("frame.")]
    home = []
    for k in body:
        o = np.zeros(3) if k.joint == "robot" else rig.joints[k.joint].origin
        lo, hi = k.lo + o, k.hi + o
        home.append((lo, hi, _samples(lo, hi), np.array(list(product(*zip(lo, hi, strict=True))))))
    pairs = [(i, j) for i, p in enumerate(body) if p.joint != "robot" for j, q in enumerate(body)
             if j != i and (q.joint == "robot" or j > i) and not skipped(rig, p, q)]
    clear, at, pair = dict.fromkeys(KINDS, np.inf), dict.fromkeys(KINDS, -1), "none"
    height, height_at, ext, ext_at, joint = -np.inf, -1, -np.inf, -1, ""
    walk = steps(rig, a, b)

    def cannot(gap: float, kind: str) -> bool:       # the boxes' gap says this pair can't come closer than the least
        return gap >= clear[kind] and (library or gap > 0)

    def note(d: float, kind: str, step: int) -> bool:
        if d >= clear[kind]:
            return False
        clear[kind], at[kind] = d, step
        return True

    for step, vals in enumerate(walk):
        for n, j in rig.joints.items():
            v = vals[n]
            if not joint and not j.range[0] - 1e-6 <= v <= j.range[1] + 1e-6:
                past = not j.stops[0] - 1e-6 <= v <= j.stops[1] + 1e-6
                joint = f"{n} at {v:.2f} {j.unit}, step {step} (past its {'stops' if past else 'range'})"
        place = {n: rig.place(vals, n) for n in {k.joint for k in body}}
        back = {n: np.linalg.inv(m) for n, m in place.items()}
        boxes, pts = [], []
        for k, (_, _, smp, cor) in zip(body, home, strict=True):
            m = place[k.joint]
            c = cor @ m[:3, :3].T + m[:3, 3]
            boxes.append((c.min(0), c.max(0)))
            pts.append(smp @ m[:3, :3].T + m[:3, 3])
        if boxes:
            lo, hi = np.min([x[0] for x in boxes], 0), np.max([x[1] for x in boxes], 0)
            e = max(hi[0] - half_l, -lo[0] - half_l, hi[1] - half_w, -lo[1] - half_w)
            if hi[2] > height:
                height, height_at = float(hi[2]), step
            if e > ext:
                ext, ext_at = float(e), step
        for i, k in enumerate(body):
            if k.joint == "robot":
                continue
            note(float(boxes[i][0][2]), "floor", step)
            for kind, obstacles in (("frame", frame), ("bumper", bumper)):
                for o in obstacles:
                    if not cannot(_gap(boxes[i], o), kind):
                        note(_dist(pts[i], *o), kind, step)
        for i, j in pairs:
            if cannot(_gap(boxes[i], boxes[j]), "link"):
                continue
            mi, mj = back[body[i].joint], back[body[j].joint]
            d = min(_dist(pts[i] @ mj[:3, :3].T + mj[:3, 3], *home[j][:2]),
                    _dist(pts[j] @ mi[:3, :3].T + mi[:3, 3], *home[i][:2]))
            if note(d, "link", step):
                pair = f"{body[i].name}/{body[j].name}"

    why = []
    if joint:
        why.append(("joint", f"a joint leaves its range ({joint})"))
    # touching is not a collision: 0.001 in for the rounding of what the CX lines and the keys print
    for kind, text in (("link", f"{pair.replace('/', ' and ')} pass {{:.2f}} in into each other"),
                       ("frame", "a link passes {:.2f} in into the frame"),
                       ("bumper", "a link passes {:.2f} in into a bumper"),
                       ("floor", "a link goes {:.2f} in below the floor")):
        if clear[kind] < -1e-3:
            why.append((kind, text.format(-clear[kind]) + f" at step {at[kind]} of {len(walk) - 1}"))
    reach, tall = rig.limits.get("extension_max"), rig.limits.get("height_max")
    if reach is not None and ext > reach + 1e-3:
        why.append(("extension", f"reaches {ext:.2f} in past the frame at step {ext_at} of {len(walk) - 1} "
                                 f"(limit {reach:g})"))
    if tall is not None and height > tall + 1e-3:
        why.append(("height", f"{height:.2f} in tall at step {height_at} of {len(walk) - 1} (limit {tall:g})"))
    return Move(a, b, len(walk) - 1, clear, at, pair, height, height_at, ext, ext_at, joint, why)


def moves(rig: Rig, library: bool = False) -> list[Move]:
    """cxMoves: each pose to the next and the last back to the first."""
    p = rig.poses
    return [sweep(rig, a, b, library) for a, b in list(zip(p, p[1:])) + ([(p[-1], p[0])] if len(p) > 2 else [])]


def start(rig: Rig) -> list[str]:
    """The starting checks at `stow` (else the first pose): the height, and nothing past the frame perimeter."""
    pose = "stow" if "stow" in rig.poses else rig.poses[0]
    v = rig.pose_values(pose)
    pts = np.vstack([rig.corners(n, v) for n in rig.links if not n.startswith("frame.bumper")])
    _, _, half_l, half_w = _frame_of(rig)
    top, over = pts[:, 2].max(), (np.abs(pts[:, :2]).max(0) - (half_l, half_w)).max()
    out, cap = [], rig.limits.get("start_height_max")
    if cap is not None and top > cap + 1e-3:
        out.append(f"{pose}: {top:.2f} in tall (starting height {cap:g})")
    if over > 0.01:
        out.append(f"{pose}: sticks {over:.2f} in out of the frame perimeter")
    return out


def lines(rig: Rig, found: list[Move] | None = None) -> list[str]:
    """The draft's checks, a line per move, the last line the answer."""
    found = moves(rig) if found is None else found
    out = [f"  WARNING start {w}" for w in start(rig)]
    bad = len(out)
    for m in found:
        c = ", ".join(f"{k} {v:.1f}" for k, v in m.clear.items() if np.isfinite(v))
        tail = "OK" if m.ok else "WARNING " + "; ".join(w[1] for w in m.why)
        out.append(f"  {m.start} to {m.end}: least clearance in inches: {c} ({m.pair}): {tail}")
        bad += not m.ok
    out.append(f"draft: {len(found)} moves checked, " + ("no collision found" if not bad else f"{bad} WARNING")
               + " (boxes only: not the held piece, the field, or parts added by hand)")
    return out


# --- the model (SolidCraft) -------------------------------------------------------------------------------------

COLORS = {"frame.bumper": "#b3261e", "frame": "#8a9099", "effector": "#e0a030", "motor": "#30343a",
          "carriage": "#4f7fc0", "stage": "#a9bfd8", "beam": "#4f9a6a"}


def _name(s: str) -> str:
    return s.replace(".", "_")


def commands(rig: Rig, study: bool = True) -> list[dict]:
    """The block model as SolidCraft commands (mm): a box per link, a component per joint, the joints with their stops,
    and a motion study through the poses."""
    out = []

    def add(command: str, **params):
        out.append({"command": command, "params": params})

    groups, colors = {"robot": []}, {}
    for k in rig.links.values():
        o = np.zeros(3) if k.joint == "robot" else rig.joints[k.joint].origin
        d = (k.hi - k.lo) * MM
        add("solid.box", length=float(d[0]), width=float(d[1]), height=float(d[2]),
            corner=[float(v) for v in (k.lo + o) * MM], operation="new", body_name=_name(k.name), name=_name(k.name))
        groups.setdefault(k.joint, []).append(_name(k.name))
        color = next((c for key, c in COLORS.items() if key in k.name), "#9aa0a6")
        colors.setdefault(color, []).append(_name(k.name))
    for color, bodies in colors.items():
        add("appearance.assign", bodies=bodies, color=color)
    for j, bodies in groups.items():
        add("component.create", name=_name(j), parent="root", activate=False)
        if bodies:
            add("component.move_bodies", bodies=bodies, component=_name(j))
    add("occurrence.ground", occurrence="robot:1", grounded=True)
    for j in rig.joints.values():
        turn = j.kind == "revolute"
        at = {"point": [float(v) * MM for v in j.origin], "z": [float(v) for v in j.axis]}
        add("joint.create", type="revolute" if turn else "slider", name=j.name, flip=True,
            a={"occurrence": _name(j.parent), **at}, b={"occurrence": _name(j.name), **at})
    for j in rig.joints.values():
        if j.follows:
            (x0, y0), (x1, y1) = j.table[0], j.table[-1]
            ratio = (y1 - y0) / (x1 - x0)
            if any(abs(y0 + ratio * (x - x0) - y) > 1e-3 for x, y in j.table):
                raise ValueError(f"{j.name} doesn't follow {j.follows} by one ratio: SolidCraft can't draw it")
            add("joint.motion_link", a=j.follows, b=j.name, ratio=ratio)
    # the stops last: a joint whose stops leave out 0 moves its part when it gets them, and a joint made after that
    # would hold its parts where they no longer are
    for j in rig.driven():
        lo, hi = (v if j.kind == "revolute" else v * MM for v in j.stops)
        add("joint.limits", joint=j.name, min=lo, max=hi)
    if study and len(rig.poses) > 1:
        seg = SWEEP_MAX
        add("motion.study", name="Poses", steps=seg * (len(rig.poses) - 1),
            keys=[{"joint": j.name, "points": [[i * seg, _drive(rig, j, p)] for i, p in enumerate(rig.poses)]}
                  for j in rig.driven()])
    return out


def _drive(rig: Rig, j: Joint, pose: str) -> float:
    v = j.values.get(pose, 0.0)
    return float(v if j.kind == "revolute" else v * MM)


def solidcraft() -> str | None:
    """SolidCraft's command line: SOLIDCRAFT_CLI, the PATH, or its per-user install folder; None without it."""
    local = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "SolidCraft" / "solidcraft-cli.exe"
    return (os.environ.get("SOLIDCRAFT_CLI") or shutil.which("solidcraft-cli")
            or (str(local) if local.is_file() else None))


# At most two SolidCraft processes at once, below everything else the computer does. A precaution: it froze once with
# eight running and many other programs open, so the cause is not known (2026-12-22).
GATE = threading.BoundedSemaphore(2)
QUIETLY = {"creationflags": getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)}


def launch(args: list[str], timeout: float = 180) -> subprocess.CompletedProcess:
    """Run SolidCraft's command line and wait for it. If it takes too long, or we are stopped, it goes too: the
    command line only starts the real program, which would carry on alone if just the command line were killed."""
    with GATE:
        p = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                             errors="replace", **QUIETLY)
        try:
            out, err = p.communicate(timeout=timeout)
        except BaseException:
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
            p.kill()
            p.communicate()
            raise
    return subprocess.CompletedProcess(args, p.returncode, out, err)


def _run(cli: str, verb: str, todo: list[dict], script: Path, *args: str):
    script.write_text(json.dumps(todo), encoding="utf-8")
    r = launch([cli, verb, str(script), *args])
    if r.returncode:
        raise RuntimeError(f"SolidCraft {verb} failed: {(r.stderr or r.stdout).strip()[-600:]}")


def save(rig: Rig, folder: Path, name: str, cli: str) -> Path:
    """The model as a SolidCraft design (its joints drag, its "Poses" study plays)."""
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / f"{name}.sc"
    _run(cli, "run", commands(rig), folder / f"{name}.json", "--save", str(out), "--quiet")
    return out


def pictures(rig: Rig, folder: Path, name: str, cli: str) -> list[Path]:
    """A picture of each pose."""
    folder.mkdir(parents=True, exist_ok=True)
    base = commands(rig, study=False)

    def shot(pose: str) -> Path:
        out = folder / f"{name}_{pose}.png"
        drives = [{"command": "joint.drive", "params": {"joint": j.name, "value": _drive(rig, j, pose), "quiet": True}}
                  for j in rig.driven()]
        script = folder / f"{name}_{pose}.json"
        _run(cli, "snapshot", base + drives, script, "--out", str(out), "--width", "800", "--height", "800",
             "--no-axes")
        script.unlink()
        return out

    with ThreadPoolExecutor(4) as pool:
        return list(pool.map(shot, rig.poses))
