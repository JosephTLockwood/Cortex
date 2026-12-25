"""Quick sums for a rough robot: is it too heavy, will it tip, can its motors hold and move it, are
its rollers fast enough?

Every answer comes three times, light / likely / heavy, with a flag to look at. **A flag never
rejects a robot**: most of what goes in is a guess. Inches, pounds, degrees, seconds.

How to call it (the dial page does, once per robot):

    lumps = [
        Lump("frame", (45, 55, 65), (0, 5)),                      # stands still: x, z
        Lump("battery", (12.5, 13, 13.5), (-6, 4), ruled=False),  # not in the rules' weight
        Lump("carriage", (8, 12, 17), lambda p: (4, 13 + p["lift"])),  # moves with a joint
        Lump("two pieces", (2, 3, 4), lambda p: (9, 15 + p["lift"]), ruled=False),
    ]
    joints = [Joint("lift", 0, 50, "Kraken X60", 1, 9, 60, radius=0.75)]
    poses = {"down": {"lift": 0}, "up": {"lift": 50}}
    rollers = [Roller("intake", "Kraken X44", 2, 2, needs=15)]
    found = sums(lumps, joints, poses, rollers, most=115)
    print(line("my robot", found))  # or read each Sum's light, likely, heavy, flag and note

- **A lump's weight is a list of real parts**, weighed or looked up, plus about 40 % for hardware.
  Never the weight of the drawn blocks.
- Several held pieces, two kinds of piece, a second arm: more lumps, more joints. A lump that hangs
  on two joints reads both.
- **A climb** is a joint that lifts the whole robot: `Joint("climb", 0, 20, ..., radius=0.5,
  target=3)`, with `p["climb"]` added to the height of every lump. In `poses` it stays 0: tipping
  is for wheels on the floor.
- A linkage: `through` makes a lump's path from a few positions the drawing already has.

**Left out:** tipping sideways, two joints moving at once, a lump's own spin (split a long arm in
two or three lumps), springs, hard stops, and what a shot, a grip or a squeeze does. **Move times
are flat out.** ReCalc's lift, which also has to settle, took 1 to 8 % longer in eight cases out of
ten, and 17 and 27 % when the gearing was too fast for the weight (2026-12-25). Nothing here was
ever checked against a real, timed mechanism.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

import numpy as np

from cortex.calc.intake import roller_speed
from cortex.calc.motors import motor
from cortex.calc.source import CalcError

LB, IN, G = 0.45359237, 0.0254, 9.80665
Three = tuple[float, float, float]  # light, likely, heavy
LIFT_TIME, ARM_TIME = 1.0, 0.8  # s, the lead's targets (2026-12-25), unless a joint has its own
HOLD = 0.5  # GUESS: holding still may take this share of the current limit
GRIP = 1.0  # GUESS, g: the hardest the wheels can brake or speed up; makers say 0.95 to 1.1
KEPT = (0.92, 0.8, 0.65)  # GUESS: share of its free speed a roller keeps with a piece in it
RATIOS = np.geomspace(1, 400, 80)  # the gearings tried for the best one, 8 % apart
STEPS = 100


@dataclass(frozen=True)
class Case:
    """What a joint has to work with besides its weight."""

    eff: float  # GUESS: share of the torque left after gears, chain and rubbing
    volts: float  # GUESS: the battery, before this joint pulls on it
    ohms: float = 0.018  # GUESS: battery and wires; WPILib says 0.015 to 0.02
    rotor: float = 7e-5  # GUESS, kg m2: the motor's own spinning part; no maker's number found


CASES = Case(0.92, 12.6, rotor=3e-5), Case(0.82, 12.0), Case(0.70, 11.0, rotor=1.5e-4)


@dataclass(frozen=True)
class Lump:
    name: str
    lb: Three
    # x forward, z up, from the robot's middle on the floor
    at: tuple[float, float] | Callable[[dict], tuple[float, float]]
    ruled: bool = True  # in the rules' weight? Not: battery, bumpers, held pieces

    def where(self, pose: dict) -> tuple[float, float]:
        return self.at(pose) if callable(self.at) else self.at


@dataclass(frozen=True)
class Joint:
    name: str
    start: float  # degrees, or inches if it has a `radius`
    end: float
    motor: str
    count: int
    ratio: float | None  # motor turns for one of the joint's or its drum's; None: the best
    amps: float  # the motor's (stator) limit, each
    radius: float | None = None  # of the drum, pulley or pinion that pulls a slide, in
    target: float | None = None  # s; else LIFT_TIME or ARM_TIME
    supply: float = 60.0  # the battery side's limit, each, A
    others: dict = field(default_factory=dict)  # the other joints; else as in the first pose


@dataclass(frozen=True)
class Roller:
    name: str
    motor: str
    ratio: float
    across: float
    needs: float  # ft/s: how fast the robot drives, or how fast a shot leaves


@dataclass(frozen=True)
class Sum:
    what: str
    light: float
    likely: float
    heavy: float
    unit: str
    limit: float
    most: bool = True  # is `limit` the most it may be, or the least?
    note: str = ""

    @property
    def flag(self) -> str:
        """Empty, or the mildest case that is already past the limit."""
        values = self.light, self.likely, self.heavy
        for value, words in zip(values, ("even if light", "likely", "if heavy"), strict=True):
            if value > self.limit if self.most else value < self.limit:
                return words
        return ""


def through(joint: str, positions: Iterable[float], points: Iterable[tuple[float, float]]):
    """A lump's path: a smooth curve through where it is at three to six positions of `joint`."""
    at, xz = np.asarray(positions, float), np.asarray(points, float)
    middle, wide = (at.max() + at.min()) / 2, (at.max() - at.min()) / 2
    curve = np.linalg.solve(np.vander((at - middle) / wide), xz)
    return lambda pose: tuple(np.vander([(pose[joint] - middle) / wide], len(at))[0] @ curve)


def _load(lumps: list[Lump], joint: Joint, rest: dict):
    """Per case and stretch of the way, at the joint's own shaft: inertia (kg m2) and what the
    weight asks (N m; more is harder this way). Also how long a stretch is, in radians."""
    if joint.start == joint.end:
        raise CalcError(f"{joint.name} goes nowhere: start and end are both {joint.start:g}")
    way = np.linspace(joint.start, joint.end, STEPS + 1)
    poses = [{**rest, **joint.others, joint.name: q} for q in way]
    xz = np.array([[lump.where(p) for p in poses] for lump in lumps], float) * IN
    turn = abs(joint.end - joint.start) / STEPS
    turn = turn / joint.radius if joint.radius else math.radians(turn)
    per = np.diff(xz, axis=1) / turn  # m for each radian
    kg = np.array([lump.lb for lump in lumps]).T * LB
    return kg @ (per**2).sum(2), kg @ per[:, :, 1] * G, turn


def _hold(joint: Joint, asks, ratio, cases=CASES):
    """Amps for each motor, per case (and gearing), where it is hardest."""
    m = motor(joint.motor)
    eff = np.array([c.eff for c in cases]).reshape(-1, *[1] * np.ndim(ratio))
    hardest = np.abs(asks).max(1).reshape(eff.shape)
    return hardest / (joint.count * ratio * eff * m.stall_torque / m.stall_current)


def _time(joint: Joint, inertia, asks, turn, ratios, cases=CASES):
    """Least time from standing to standing, in seconds, per case and gearing: as hard as the limits
    allow, then braking as hard. Speed squared is followed along the way, forwards from the start
    and backwards from the end."""
    m, n, N = motor(joint.motor), joint.count, np.asarray(ratios, float)
    ohm, kt = m.resistance, m.stall_torque / m.stall_current
    eff, volts, wire, rotor = (
        np.array([[getattr(c, k)] for c in cases]) for k in ("eff", "volts", "ohms", "rotor")
    )
    wire = wire * n  # the motors pull on one battery together
    heavy = inertia[:, None, :] + (n * rotor * N**2)[..., None]
    asks = asks[:, None, :]

    def pull(square):
        back = np.sqrt(square) * N / m.kv  # the volts a turning motor makes itself
        full = (volts - back) / (ohm + wire)
        spare = np.maximum(volts - wire * joint.supply, 1)
        fed = (np.sqrt(back**2 + 4 * ohm * joint.supply * spare) - back) / (2 * ohm)
        return n * kt * N * eff * np.clip(np.minimum(full, fed), 0, joint.amps)

    top = (volts * m.kv / N) ** 2  # nothing goes faster by its own motor
    ahead, stuck = [np.zeros(heavy.shape[:2])], np.zeros(heavy.shape[:2], bool)
    for i in range(STEPS):
        now, step = ahead[-1], 2 * turn / heavy[..., i]
        gain = step * (pull(now) - asks[..., i])
        on = np.clip(gain, 1e-6 * top, np.maximum(top - now, 1e-6 * top))
        slope = np.minimum(step * (pull(now + on) - pull(now)) / on, 0)
        # divided by (1 - slope), it settles at top speed instead of swinging round it
        ahead.append(np.maximum(now + gain / (1 - slope), 0))
        stuck |= ahead[-1] <= 0
    behind = [np.zeros(heavy.shape[:2])]
    brake = n * kt * N * joint.amps / eff  # rubbing helps
    for i in reversed(range(STEPS)):
        behind.append(np.maximum(behind[-1] + 2 * turn / heavy[..., i] * (brake + asks[..., i]), 0))
        stuck |= behind[-1] <= 0
    speed = np.sqrt(np.minimum(ahead, behind[::-1]))
    with np.errstate(divide="ignore"):
        return np.where(stuck, np.inf, (2 * turn / (speed[1:] + speed[:-1])).sum(0))


def move(lumps: list[Lump], joint: Joint, rest: dict, cases=CASES) -> list[Sum]:
    """Holding still, and the time from start to end, at the joint's gearing. The note has the best
    gearing: the fastest with everything heavy that still holds within the limit."""
    inertia, asks, turn = _load(lumps, joint, rest)
    limit = HOLD * joint.amps
    times = _time(joint, inertia, asks, turn, RATIOS, cases)
    holds = _hold(joint, asks, RATIOS, cases)[-1] <= limit
    best = int(np.where(holds, times[-1], np.inf).argmin())
    ratio = joint.ratio or RATIOS[best]
    held = _hold(joint, asks, ratio, cases)
    took = _time(joint, inertia, asks, turn, [ratio], cases)[:, 0]
    target = joint.target or (LIFT_TIME if joint.radius else ARM_TIME)
    many = f"{joint.count} {joint.motor}, {ratio:.3g}:1"
    fastest = "/".join(f"{t:.2f}" for t in times[:, best])
    note = f"best gearing about {round(RATIOS[best], int(RATIOS[best] < 10)):g}:1, {fastest} s"
    if not holds.any():
        note = f"no gearing up to {RATIOS[-1]:g}:1 holds it"
    return [
        Sum(f"{joint.name} hold", *map(float, held), "A", limit, note=many),
        Sum(f"{joint.name} move", *map(float, took), "s", target, note=note),
    ]


def _spread(lb, top, under) -> Three:
    """The most, the likely and the least that sum(lb * top) / sum(lb * under) can be, with each
    lump anywhere in its own range."""
    light, likely, heavy = lb.T
    out = [float(likely @ top / (likely @ under))]
    for more, less in (heavy, light), (light, heavy):
        value = out[0]
        for _ in range(len(lb) + 1):  # each turn puts at least one more lump at its right end
            pick = np.where(top > value * under, more, less)
            value = float(pick @ top / (pick @ under))
        out.append(value)
    return out[1], out[0], out[2]


def stand(
    lumps: list[Lump], poses: dict[str, dict], wheels: tuple[float, float], grip: float = GRIP
) -> list[Sum]:
    """The balance point and tipping, in the worst of the poses. "Heavy" here is the worst mix: what
    tips it heavy, what steadies it light. `wheels`: where the back and the front ones touch the
    floor, from the robot's middle."""
    lb = np.array([lump.lb for lump in lumps], float)
    inside, tips = [], []
    for name, pose in poses.items():
        x, z = np.array([lump.where(pose) for lump in lumps], float).T
        for room, way in (wheels[1] - x, "forward, braking"), (x - wheels[0], "back, speeding up"):
            inside.append((_spread(lb, room, np.ones(len(lb))), f"{name}, {way.split(',')[0]}"))
            tips.append((_spread(lb, room, z), f"{name}, {way}"))
    (near, where), (tip, how) = (min(rows, key=lambda r: r[0][2]) for rows in (inside, tips))
    return [
        Sum("balance inside the wheels", *near, "in", 0, most=False, note=where),
        Sum("tips at", *tip, "g", grip, most=False, note=how),
    ]


def sums(
    lumps: list[Lump],
    joints: Iterable[Joint],
    poses: dict[str, dict],
    rollers: Iterable[Roller] = (),
    *,
    most: float,
    wheels: tuple[float, float] = (-10.375, 10.375),
    grip: float = GRIP,
) -> list[Sum]:
    """Everything for one robot. `poses`: where the joints are in each position it drives in, the
    first one at rest; `most`: the rules' weight limit; `wheels`: see `stand`, the default is a
    26 in frame with its wheels 2.625 in inside."""
    for lump in lumps:
        if not 0 <= lump.lb[0] <= lump.lb[1] <= lump.lb[2]:
            raise CalcError(f"{lump.name}: its weight must be light, likely, heavy, got {lump.lb}")
    ruled = (sum(lump.lb[i] for lump in lumps if lump.ruled) for i in range(3))
    out = [Sum("weight", *ruled, "lb", most)]
    out += stand(lumps, poses, wheels, grip)
    rest = next(iter(poses.values()))
    for joint in joints:
        out += move(lumps, joint, rest)
    for r in rollers:
        free = roller_speed(r.motor, r.ratio, r.across)
        speeds, note = (free * k for k in KEPT), f"{free:.1f} empty"
        out.append(Sum(f"{r.name} runs at", *speeds, "ft/s", r.needs, most=False, note=note))
    return out


def line(name: str, found: list[Sum]) -> str:
    """One robot in one line, each sum light / likely / heavy, with LOOK where a flag is up."""

    def one(s: Sum) -> str:
        digits = 0 if s.unit == "lb" else 2 if s.unit in ("g", "s") else 1
        values = s.light, s.likely, s.heavy
        three = "/".join("never" if math.isinf(v) else f"{v:.{digits}f}" for v in values)
        look = f" LOOK, {s.flag} (limit {s.limit:g})" if s.flag else ""
        return f"{s.what} {three} {s.unit}{look}"

    return f"{name}: " + "; ".join(map(one, found))
