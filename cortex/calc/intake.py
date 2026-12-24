"""What a powered roller intake does by the motor's own data: how fast and how hard its rollers
pull, and how long it takes to swing out. SI inside `swing`, inches and pounds at the edges. No
friction, unless said.

The rule of thumb behind `keeps_up` (sources: docs/research/intake_comparison.md): rollers at least
twice as fast as the robot drives, because a piece rolling between one roller and the floor moves at
half the roller's speed. A flag to look at, never a reason to refuse a design: 254's own 2025 intake
states less.
"""
from __future__ import annotations

import itertools
import math

from cortex.calc.motors import MOTORS

LOSSES = 0.8  # share of free speed left with belts and a load on
FASTER = 2.0  # rollers against robot
LB, IN = 0.45359237, 0.0254
NM = 8.850746  # in-lb


def roller_speed(motor: str, ratio: float, across: float) -> float:
    """How fast a roller's surface runs with nothing in it, in ft/s. `ratio`: motor turns for one
    of the roller's."""
    return MOTORS[motor].free_speed_rpm / ratio * math.pi * across / 12 / 60


def keeps_up(speed: float) -> float:
    """The fastest robot, in ft/s, that rollers with this free speed still outrun by enough."""
    return speed * LOSSES / FASTER


def torque(motor: str, count: int, ratio: float, amps: float) -> float:
    """What the motors give at the end of their reduction, in in-lb, at this many amps each."""
    m = MOTORS[motor]
    return m.kt * (min(amps, m.stall_current) - m.free_current) * count * ratio * NM


def pull(motor: str, count: int, ratio: float, across: float, amps: float) -> float:
    """How hard the rollers pull at their surface, all together, in lb."""
    return torque(motor, count, ratio, amps) / (across / 2)


def slide(
    motor: str, count: int, ratio: float, pinion: float, amps: float, travel: float, lb: float,
    slope: float, rub: float = 0.0,
) -> float:
    """The same for something that slides: `lb` pushed `travel` inches along a `slope` (degrees,
    minus is down) by a rack on a pinion this many inches across. `rub`: the share of its weight
    that rubbing takes. `pinion`, `travel` in inches."""
    r = pinion / 2
    turn = math.degrees(travel / r)
    way = math.radians(slope)
    asks = lb * r * (math.sin(way) + rub * math.cos(way))
    return swing(motor, count, ratio, amps, [0, turn / 2, turn], [lb * r * r] * 2, [asks] * 2)


def sticks(off: float, apart: float, rub: float) -> float:
    """The drawer that sticks: what share of a push along the rails is lost to rubbing, when it
    comes `off` inches to one side of them and each rail has two blocks this far `apart`. The
    blocks hold it straight with off / apart times the push each, and rub that much harder. From 1
    up it doesn't move, however hard the push."""
    return 2 * rub * off / apart


def swing(
    motor: str,
    count: int,
    ratio: float,
    amps: float,
    turns: list[float],
    heavy: list[float],
    lift: list[float],
) -> float:
    """The least time to go from the first to the last of `turns` (degrees), from standing to
    standing, in seconds: speeding up as hard as the current limit allows, then slowing down just as
    hard. For each stretch between two turns, `heavy` is its inertia (lb in2) and `lift` what its
    weight asks (in-lb, more is harder in this direction). The motor's own rotor is not in it, so
    the real one is slower."""
    m = MOTORS[motor]
    top = m.free_speed / ratio  # rad/s
    most = torque(motor, count, ratio, amps) / NM
    stall = m.stall_torque * count * ratio

    def run(order, sign, braking):
        """Speed squared at every turn, setting off from standing."""
        out = [0.0]
        for i in order:
            fast, wide = math.sqrt(out[-1]), math.radians(abs(turns[i + 1] - turns[i]))
            for _ in range(5):  # the motor gives less the faster it turns
                give = most if braking else min(most, stall * (1 - fast / top))
                gain = (give - sign * lift[i] / NM) / (heavy[i] * LB * IN**2)
                fast = min(top, math.sqrt(max(0.0, fast**2 + 2 * gain * wide / 5)))
            out.append(fast**2)
        return out

    fine = 20  # every stretch in this many pieces, so setting off is timed right
    ends = turns[-1]
    turns = [a + (b - a) * i / fine for a, b in itertools.pairwise(turns) for i in range(fine)]
    turns.append(ends)
    heavy, lift = ([v for v in row for _ in range(fine)] for row in (heavy, lift))
    count_ = range(len(turns) - 1)
    ahead, back = run(count_, 1, False), run(reversed(count_), -1, True)[::-1]
    speed = [math.sqrt(min(a, b)) for a, b in zip(ahead, back, strict=True)]
    if any(v == 0 for v in speed[1:-1]):
        return math.inf  # it can't lift itself past here
    stretches = zip(itertools.pairwise(turns), itertools.pairwise(speed), strict=True)
    return sum(math.radians(abs(b - a)) * 2 / (u + v) for (a, b), (u, v) in stretches)
