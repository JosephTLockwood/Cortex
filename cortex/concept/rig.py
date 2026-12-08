"""The joints of a concept, read from its CX lines alone: `CX poses`, `CX limits`, `CX joint`, `CX link`, `CX sweep`,
`CX move` and the joints' `CX motor` lines (format: docs/plan.md, "The CX joint / CX link format").

- The chain is put back together by the product of exponentials at home (`Rig.place`), followers by their tables.
- The sweeps are the FeatureScript's (`CX sweep`, one per move): read, not redone.
- Each driven joint's motion time is worked out again here from its motor line on the Kraken curves with
  `cortex.calc` (ReCalc's linear and arm simulations), for any two poses, and set beside the block's own `CX move`
  time (no controller, 80 A stator). A cycle needs pairs the block never printed (the pickup pose to a scoring pose).
- Motion profiles (phase 4b): a joint's `accel:` / `vel:` caps (deg/s^2 and deg/s, or in/s^2 and in/s) when its
  block was given them, else the rig's `accel_default` (the pack's, set by `cortex.concept.capability`; None: no
  cap, the motor alone). A profiled move takes the longer of the motor's time and the profile's.
- `CX hold` lines: what the last arm's effector holds, where and which way it leaves (`Rig.holds`).
A concept with no `CX joint` line has no rig (`parse` returns None): a shooter.
"""
import re
from dataclasses import dataclass, field
from functools import cache

import numpy as np

from cortex.concept.cx import PAIR

IN, LB = 0.0254, 0.45359237
MOVE_STEPS = 24          # the FeatureScript's cap on a sweep's steps (docs/plan.md)


def _vec(s: str) -> np.ndarray:
    return np.array([float(v) for v in s.split(",")])


def _span(s: str) -> tuple[float, float]:
    lo, hi = s.split("..")
    return float(lo), float(hi)


def _num(s: str | None) -> float | None:
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


@dataclass
class Joint:
    name: str
    kind: str                     # revolute (deg) | prismatic (in)
    parent: str                   # the joint that moves this one's parent connector, or "robot"
    axis: np.ndarray
    origin: np.ndarray            # inches, robot frame at home
    range: tuple[float, float]
    stops: tuple[float, float]
    values: dict[str, float]      # pose -> value
    follows: str | None = None
    table: list[tuple[float, float]] | None = None
    accel: float | None = None    # profile caps: deg/s^2 and deg/s, or in/s^2 and in/s (None: not given)
    vel: float | None = None

    @property
    def arch(self) -> str:
        return self.name.split(".", 1)[0]

    @property
    def unit(self) -> str:
        return "deg" if self.kind == "revolute" else "in"


@dataclass
class Link:
    name: str
    joint: str
    lo: np.ndarray
    hi: np.ndarray
    lb: float | None


@dataclass
class Rig:
    poses: list[str]
    shown: str | None
    limits: dict[str, float | None]
    joints: dict[str, Joint]
    links: dict[str, Link]
    sweeps: list[dict]            # the CX sweep lines' fields, `ok` (bool) and `line` added
    moves: list[dict]             # the CX move lines: {from, to, t_s, slowest, per joint seconds}
    motors: dict[str, dict]       # arch.role -> its CX motor fields
    checks: list[str] = field(default_factory=list)   # the CX check / envelope lines that name a joint's block
    holds: list[dict] = field(default_factory=list)   # the CX hold lines' fields
    accel_default: dict | None = None   # {"revolute": deg/s^2, "prismatic": in/s^2} for joints that give none

    # ---- the chain -------------------------------------------------------------------------------
    def values(self, driven: dict[str, float]) -> dict[str, float]:
        v = {}
        for n, j in self.joints.items():
            if j.follows:
                q, t = zip(*j.table, strict=True)
                v[n] = float(np.interp(v[j.follows], q, t))
            else:
                v[n] = float(driven.get(n, 0.0))
        return v

    def pose_values(self, pose: str) -> dict[str, float]:
        return self.values({n: j.values.get(pose, 0.0) for n, j in self.joints.items()})

    def screw(self, name: str, q: float) -> np.ndarray:
        """4x4: turn q deg about the joint's axis through its origin, or slide q in along it."""
        j = self.joints[name]
        m = np.eye(4)
        a = j.axis / np.linalg.norm(j.axis)
        if j.kind == "prismatic":
            m[:3, 3] = a * q
            return m
        t = np.radians(q)
        k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
        r = np.eye(3) + np.sin(t) * k + (1 - np.cos(t)) * k @ k
        m[:3, :3] = r
        m[:3, 3] = j.origin - r @ j.origin
        return m

    def place(self, v: dict[str, float], name: str) -> np.ndarray:
        """Where a joint's frame is at these values (4x4, home coordinates in, robot frame out, inches)."""
        if name == "robot":
            return np.eye(4)
        return self.place(v, self.joints[name].parent) @ self.screw(name, v[name])

    def corners(self, link: str, v: dict[str, float]) -> np.ndarray:
        """A link box's eight corners at these values (robot frame, inches)."""
        lk = self.links[link]
        o = np.zeros(3) if lk.joint == "robot" else self.joints[lk.joint].origin
        c = np.array(np.meshgrid(*zip(lk.lo, lk.hi, strict=True))).T.reshape(-1, 3) + o
        m = self.place(v, lk.joint)
        return c @ m[:3, :3].T + m[:3, 3]

    def driven(self) -> list[Joint]:
        return [j for j in self.joints.values() if not j.follows]

    def descendants(self, name: str) -> set[str]:
        """The joint, its followers and every joint carried on it."""
        out = {name}
        grew = True
        while grew:
            grew = False
            for j in self.joints.values():
                if j.name not in out and (j.parent in out or j.follows in out):
                    out.add(j.name)
                    grew = True
        return out

    # ---- motion times --------------------------------------------------------------------------
    def motor(self, j: Joint) -> dict | None:
        """The joint's CX motor line: the same block's slot named for the joint (lift, pivot...), else its only one."""
        own = {k: m for k, m in self.motors.items() if k.split(".")[0] == j.arch}
        return own.get(j.name) or (next(iter(own.values())) if len(own) == 1 else None)

    def load_lb(self, j: Joint) -> float:
        """What a joint moves: its block's own `hold` load when it prints one, else every link it carries."""
        hold = next((dict(PAIR.findall(x)) for x in self.checks if x.startswith(f"CX check {j.arch} hold ")), None)
        if hold and "load_lb" in hold:
            return float(hold["load_lb"])
        carried = self.descendants(j.name)
        return sum(lk.lb or 0 for lk in self.links.values() if lk.joint in carried)

    def arm_reach_in(self, j: Joint, v: dict[str, float] | None = None) -> float:
        """The radius (in) at which the links a revolute joint carries, as one point load, have their inertia: at
        home, or at these values (a telescope it carries out where it is)."""
        carried = self.descendants(j.name)
        m = r2 = 0.0
        pj = np.eye(4) if v is None else self.place(v, j.name)
        a = pj[:3, :3] @ (j.axis / np.linalg.norm(j.axis))
        piv = pj[:3, :3] @ j.origin + pj[:3, 3]
        for lk in self.links.values():
            if lk.joint in carried and lk.lb:
                o = self.joints[lk.joint].origin
                pl = np.eye(4) if v is None else self.place(v, lk.joint)
                c = pl[:3, :3] @ (o + (lk.lo + lk.hi) / 2) + pl[:3, 3] - piv
                d = c - (c @ a) * a
                m += lk.lb
                r2 += lk.lb * float(d @ d)
        return float(np.sqrt(r2 / m)) if m else 0.0

    def joint_seconds(self, name: str, a: float, b: float, reach: float | None = None) -> tuple[float | None, str]:
        """(seconds, how) for one driven joint from value a to b, on its motor line by cortex.calc; None and why when
        it can't be worked out. `reach`: a revolute joint's load radius (in), when not the one at home."""
        t, how = _joint_seconds(self, name, round(a, 4), round(b, 4), None if reach is None else round(reach, 3))
        prof = self.profile(name)
        if t is None or prof is None or abs(b - a) < 1e-6:
            return t, how
        tp = profile_seconds(abs(b - a), *prof[:2])
        if tp > t:
            return tp, f"profile {prof[0]:g} {self.joints[name].unit}/s^2{prof[2]} ({how}: {t:.2f} s)"
        return t, how

    def profile(self, name: str) -> tuple[float, float | None, str] | None:
        """(accel, vel cap or None, where from) for a joint: its own caps, else the rig's default; None: no cap."""
        j = self.joints[name]
        if j.accel:
            return j.accel, j.vel, ", the block's"
        a = (self.accel_default or {}).get(j.kind)
        return (a, j.vel, ", the pack's default") if a else None

    def move_seconds(self, a: str, b: str) -> dict:
        """A move between two poses: every driven joint starts together; {t_s, slowest, joints: {name: (s, how)}}."""
        va, vb = self.pose_values(a), self.pose_values(b)
        got = {j.name: self.joint_seconds(j.name, va[j.name], vb[j.name], self._move_reach(j, va, vb))
               for j in self.driven()}
        known = {n: t for n, (t, _) in got.items() if t is not None}
        slow = max(known, key=known.get) if known and max(known.values()) > 0 else None
        return {"t_s": known[slow] if slow else 0.0, "slowest": slow, "joints": got}

    def _move_reach(self, j: Joint, va: dict[str, float], vb: dict[str, float]) -> float | None:
        """A revolute joint carrying a slide (a telescope): its load radius at the move's worse end; else None
        (the home radius stands)."""
        if j.kind != "revolute" or not any(self.joints[n].kind == "prismatic" for n in self.descendants(j.name)
                                           if n != j.name):
            return None
        return max(self.arm_reach_in(j, va), self.arm_reach_in(j, vb))

    def block_move(self, a: str, b: str) -> dict | None:
        return next((m for m in self.moves if m["from"] == a and m["to"] == b), None)

    def pose_of(self, setting: str) -> str | None:
        """The pose a `CX exit` setting stands for (`<arch>_<pose>`)."""
        for p in sorted(self.poses, key=len, reverse=True):
            if setting.endswith("_" + p):
                return p
        return None


def profile_seconds(distance: float, accel: float, vel: float | None = None) -> float:
    """A trapezoidal move from rest to rest: accelerate at `accel`, cruise at `vel` (None: no cap), brake."""
    if vel is None or distance < vel * vel / accel:
        return 2 * float(np.sqrt(distance / accel))
    return distance / vel + vel / accel


@cache
def _calc(kind: str, motor: str, count: int, reduction: float, a: float, b: float, extra: tuple) -> float:
    from cortex.calc.arm import arm
    from cortex.calc.linear import linear
    if kind == "prismatic":
        out_d, load, cascade = extra
        r = linear(f"Kraken {motor}", f"{reduction:g}:1", f"{out_d:g} in", f"{max(load, 0.1):g} lb", quantity=count,
                   cascade=cascade, travel=f"{abs(b - a):g} in")
        return r.travel.seconds
    load, reach = extra
    lo, hi = sorted((a, b))
    r = arm(f"Kraken {motor}", f"{reduction:g}:1", f"{max(reach, 0.1):g} in", f"{max(load, 0.1):g} lb", quantity=count,
            min_angle=f"{lo:g} deg", max_angle=f"{hi:g} deg")
    return (r.up if b > a else r.down).seconds


def _joint_seconds(rig: Rig, name: str, a: float, b: float, reach: float | None = None) -> tuple[float | None, str]:
    j = rig.joints[name]
    if abs(b - a) < 1e-6:
        return 0.0, "still"
    m = rig.motor(j)
    if not m or "reduction" not in m:
        return None, "no motor line"
    kind, count, red = m["kind"], int(m["count"]), float(m["reduction"])
    load = rig.load_lb(j)
    if j.kind == "prismatic":
        if "out_d_in" not in m:
            return None, "no drum (out_d_in) on its motor line"
        rigging = next((dict(PAIR.findall(x)).get("rigging") for x in rig.checks
                        if x.startswith(f"CX arch {j.arch} ")), None)
        cascade = rigging == "cascade"
        t = _calc("prismatic", kind, count, red, a, b, (float(m["out_d_in"]), load, cascade))
        # ReCalc's linear move always lifts: a lowering move is taken at the lifting time (ESTIMATED, gravity helps)
        return t, f"ReCalc linear, {load:.1f} lb{', cascade' if cascade else ''}{', as lifting' if b < a else ''}"
    if abs(j.axis[2]) > 0.9:
        return None, "a vertical axis (no gravity): the block's time stands"
    out = reach is not None
    reach = rig.arm_reach_in(j) if reach is None else reach
    t = _calc("revolute", kind, count, red, a, b, (load, reach))
    return t, f"ReCalc arm, {load:.1f} lb at {reach:.1f} in{' (its slide out)' if out else ''}"


def parse(lines: list[str]) -> Rig | None:
    """The rig in a concept's CX lines, or None when it has no joint."""
    joints, links, sweeps, moves, motors, checks, holds = {}, {}, [], [], {}, [], []
    poses, shown, limits = [], None, {}
    for ln in lines:
        f = dict(PAIR.findall(ln))
        if ln.startswith("CX joint "):
            vals = {k: float(v) for k, v in (p.split("=") for p in f["value"].split(","))} if "value" in f else {}
            j = Joint(f["name"], f["kind"], f.get("parent_joint", "robot"), _vec(f["axis"]), _vec(f["origin_in"]),
                      _span(f["range"]), _span(f.get("stops", f["range"])), vals)
            if "follows" in f:
                j.follows = f["follows"]
                j.table = [tuple(float(v) for v in p.split(":")) for p in f["table"].split(",")]
            j.accel, j.vel = _num(f.get("accel")), _num(f.get("vel"))
            if j.parent != "robot" and j.parent not in joints:
                raise ValueError(f"CX joint {j.name}: its parent joint {j.parent} comes later")
            joints[j.name] = j
        elif ln.startswith("CX link "):
            b = _vec(f["box_in"])
            links[f["name"]] = Link(f["name"], f["joint"], b[:3], b[3:], _num(f.get("lb")))
        elif ln.startswith("CX poses "):
            poses, shown = f.get("list", "").split(","), f.get("shown")
        elif ln.startswith("CX limits "):
            limits = {k.removesuffix("_in"): _num(v) for k, v in f.items()}
        elif ln.startswith("CX sweep "):
            s = dict(f)
            s["ok"] = ln.rstrip().endswith(" OK")
            s["line"] = ln
            s["why"] = ln.split(" WARNING ", 1)[1] if " WARNING " in ln else ""
            sweeps.append(s)
        elif ln.startswith("CX move "):
            mv = {"from": f["from"], "to": f["to"], "t_s": float(f["t_s"]), "slowest": f.get("slowest"),
                  "joints": {k: float(v) for k, v in re.findall(r"(\w+\.\w+):([\d.]+)", ln)}}
            moves.append(mv)
        elif ln.startswith("CX motor ") and " arch:" in ln:
            motors[f"{f['arch']}.{f['role']}"] = f
        elif ln.startswith(("CX check ", "CX arch ", "CX envelope ")):
            checks.append(ln)
        elif ln.startswith("CX hold "):
            holds.append(dict(f))
    if not joints:
        return None
    if not poses:
        poses = list(next(iter(joints.values())).values)
    return Rig(poses, shown, limits, joints, links, sweeps, moves, motors, checks, holds)


def moves_in_order(rig: Rig) -> list[tuple[str, str]]:
    """The block's moves: consecutive poses and back from the last to the first."""
    p = rig.poses
    return list(zip(p, p[1:] + p[:1], strict=True)) if len(p) > 1 else []


def summary(rig: Rig) -> dict:
    """What the report needs: every move (its sweep, the block's time and this one), the least link gap over them,
    the slowest move, and each joint's longest move."""
    out_moves = []
    for a, b in moves_in_order(rig):
        sw = next((s for s in rig.sweeps if s.get("from") == a and s.get("to") == b), None)
        mine = rig.move_seconds(a, b)
        blk = rig.block_move(a, b)
        out_moves.append({"from": a, "to": b, "sweep": sw, "calc": mine, "block": blk})
    gaps = [(float(m["sweep"]["link_clear_in"]), m) for m in out_moves
            if m["sweep"] and _num(m["sweep"].get("link_clear_in")) is not None]
    least = min(gaps, key=lambda g: g[0]) if gaps else None
    slow = max(out_moves, key=lambda m: m["calc"]["t_s"]) if out_moves else None
    per_joint = {}
    for j in rig.driven():
        ts = [(m["calc"]["joints"][j.name][0] or 0.0, m) for m in out_moves]
        top = max(ts, key=lambda t: t[0]) if ts else (0.0, None)
        per_joint[j.name] = {"joint": j, "longest_s": top[0], "move": top[1],
                             "how": top[1]["calc"]["joints"][j.name][1] if top[1] else ""}
    swept = [m for m in out_moves if m["sweep"]]
    return {"moves": out_moves, "least_gap": least, "slowest": slow, "joints": per_joint,
            "sweeps_ok": (sum(m["sweep"]["ok"] for m in swept), len(swept))}
