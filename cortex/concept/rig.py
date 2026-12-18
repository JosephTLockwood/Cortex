"""The joints of a concept, read from its CX lines alone: `CX poses`, `CX limits`, `CX joint`, `CX link` and
`CX sweep` (format: docs/cx_format.md). Geometry only: where things are at each pose, not how fast they get there.

- The chain is put back together by the product of exponentials at home (`Rig.place`), followers by their tables.
- The sweeps are the FeatureScript's (`CX sweep`, one per move): read, not redone.
- `CX hold` lines: what a joint's link holds, where and which way it leaves (`Rig.holds`).
- `CX arch exit` lines: a release point on a joint's link (`Rig.exits`); its settings are `<exit>_<pose>`, or
  `<exit>_<pose>@<v>` with its aim joint at `<v>` inside the pose (`Rig.setting_values`).
A concept with no `CX joint` line has no rig (`parse` returns None): a shooter.
"""
from dataclasses import dataclass, field

import numpy as np

from cortex.concept.cx import PAIR

IN, LB = 0.0254, 0.45359237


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
    checks: list[str] = field(default_factory=list)   # the CX check / envelope lines that name a joint's block
    holds: list[dict] = field(default_factory=list)   # the CX hold lines' fields
    exits: dict[str, dict] = field(default_factory=dict)   # CX arch exit lines' fields by exit name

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

    def pose_of(self, setting: str) -> str | None:
        """The pose a `CX exit` setting stands for (`<arch>_<pose>`, or `<exit>_<pose>@<v>`)."""
        base = setting.split("@", 1)[0]
        for p in sorted(self.poses, key=len, reverse=True):
            if base.endswith("_" + p):
                return p
        return None

    def aim_of(self, setting: str) -> tuple[str, float] | None:
        """(the aim joint, its value) a `<exit>_<pose>@<v>` setting holds, or None (no `@`, or no aim joint)."""
        if "@" not in setting:
            return None
        base, v = setting.rsplit("@", 1)
        pose = self.pose_of(setting)
        ex = self.exits.get(base.removesuffix("_" + pose)) if pose else None
        joint = ex.get("aim") if ex else None
        if not joint or joint == "none" or joint not in self.joints:
            return None
        return joint, float(v)

    def setting_values(self, setting: str) -> dict[str, float] | None:
        """Every joint's value at a setting: its pose's, the aim joint set to the setting's `@<v>`."""
        pose = self.pose_of(setting)
        if pose is None:
            return None
        aim = self.aim_of(setting)
        if aim is None:
            return self.pose_values(pose)
        driven = {n: j.values.get(pose, 0.0) for n, j in self.joints.items()}
        driven[aim[0]] = aim[1]
        return self.values(driven)


def parse(lines: list[str]) -> Rig | None:
    """The rig in a concept's CX lines, or None when it has no joint."""
    joints, links, sweeps, checks, holds, exits = {}, {}, [], [], [], {}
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
        elif ln.startswith(("CX check ", "CX arch ", "CX envelope ")):
            checks.append(ln)
            if ln.startswith("CX arch exit ") and "name" in f:
                exits[f["name"]] = dict(f)
        elif ln.startswith("CX hold "):
            holds.append(dict(f))
    if not joints:
        return None
    if not poses:
        poses = list(next(iter(joints.values())).values)
    return Rig(poses, shown, limits, joints, links, sweeps, checks, holds, exits)
