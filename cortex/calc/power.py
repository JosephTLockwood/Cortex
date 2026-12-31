"""Will the battery, the main breaker and the motors keep up? From a list of what runs, and for how long.

    python -m cortex.calc.power match.json

match.json: {"repeat": 8, "phases": [{"name": "drive to the goal", "seconds": 3, "loads": [
    {"what": "drive", "motor": "Kraken X60", "count": 4, "torque": 12, "rpm": 4000},
    {"what": "arm holds", "motor": "Kraken X60", "count": 1, "amps": 30, "rpm": 0},
    {"what": "electronics", "watts": 40}]}]}

`torque` is one motor's, in lb-in, at the motor. `amps` is one motor's own current (its stator limit) and takes the
place of a torque. `rpm` is the motor's. Losses inside the motor count; gearbox losses don't, so put them in `torque`.

Where the numbers come from. Battery: WPILib's "Robot Battery Basics" (read 2026-12-31): 12.7 to 13.5 V at rest, 0.011
ohm new, change it at 0.020. Breaker: posts on Chief Delphi that read its data sheet as "200 to 330 % for 10 seconds";
everything else about its curve is a GUESS drawn through that. Motors: CTRE's dyno. How long a Kraken can hold is a
GUESS: no maker publishes it. The answer is a range, so measure the real one.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

from cortex.calc.motors import motor
from cortex.calc.source import CalcError

REST, OHM_NEW, OHM_OLD = 12.7, 0.011, 0.020              # V and ohm
WIRE = 0.005                                             # ohm: GUESS for the leads, the breaker and the hub
LOW = 6.75                                               # V: a roboRIO 2's brownout. GUESS: Systemcore's is no worse
CAREFUL = 8.0                                            # V: below this something is close to a brownout
RATED = 120.0                                            # A, the main breaker
HOLDS = 1.35                                             # GUESS: it never trips at this many times its rating
EARLY, LATE = 2.0, 10 / 3                                # times its rating that trips it in 10 s: the first, the last
LB_IN = 0.112985                                         # N m
POUNDS = {"Kraken X60": 1.20, "Kraken X44": 0.75}        # WCP's product pages
HEAT = 0.45 * 453.6                                      # J for each pound and degree C: between copper and steel
WARM = 60.0                                              # C it may warm up. GUESS
SHARE = (0.3, 1.0)                                       # GUESS: how much of the motor warms up with its windings


@dataclass(frozen=True)
class Load:
    what: str
    watts: float                                         # from the battery, all of them together
    count: int = 1
    amps: float = 0.0                                    # in one motor
    needs: float = 0.0                                   # V the motor needs to do it
    heat: float = 0.0                                    # W in one motor's windings
    name: str = ""

    def holds(self) -> tuple[float, float]:
        """Seconds one motor can go on from cold, at worst and at best, with no cooling."""
        if not self.heat:
            return math.inf, math.inf
        lb = POUNDS[self.name.removesuffix(" FOC")]
        return tuple(HEAT * lb * share * WARM / self.heat for share in SHARE)


@dataclass(frozen=True)
class Phase:
    name: str
    seconds: float
    loads: tuple[Load, ...]
    amps: float                                          # from the battery
    volts: float                                         # what is left at the motors
    enough: bool = True                                  # whether the battery can give this at all


def load(row: dict) -> Load:
    what = row.get("what", "a load")
    if "watts" in row:
        if row["watts"] < 0:
            raise CalcError(f"{what}: watts can't be negative")
        return Load(what, float(row["watts"]))
    m, count = motor(row["motor"]), int(row.get("count", 1))
    if count < 1:
        raise CalcError(f"{what}: count has to be at least 1")
    if ("amps" in row) == ("torque" in row):
        raise CalcError(f"{what}: give either amps or torque, one of them")
    speed = float(row["rpm"]) * math.pi / 30
    amps = float(row["amps"]) if "amps" in row else row["torque"] * LB_IN / m.kt + m.free_current
    if amps < 0 or speed < 0:
        raise CalcError(f"{what}: amps, torque and rpm can't be negative")
    needs = amps * m.resistance + speed / m.kv
    return Load(what, needs * amps * count, count, amps, needs, amps**2 * m.resistance, m.name)


def battery(watts: float, ohm: float = OHM_OLD, rest: float = REST) -> tuple[float, float, bool]:
    """Amps from the battery, volts left at the motors, and whether it can give this many watts at all."""
    r = ohm + WIRE
    root = rest**2 - 4 * r * watts
    if root < 0:                                         # more than it can ever give: at best half its volts are left
        return rest / 2 / r, rest / 2, False
    amps = (rest - math.sqrt(root)) / (2 * r)
    return amps, rest - amps * r, True


def phase(row: dict, ohm: float = OHM_OLD) -> Phase:
    if row["seconds"] <= 0:
        raise CalcError(f"{row['name']}: seconds has to be more than zero")
    loads = tuple(load(r) for r in row["loads"])
    return Phase(row["name"], float(row["seconds"]), loads, *battery(sum(x.watts for x in loads), ohm))


def slow(times: float) -> float:
    """Seconds: how slowly a breaker warms up that trips after 10 s at `times` its rating."""
    return -10 / math.log(1 - (HOLDS / times) ** 2)


def trips(steps: list[tuple[float, float]], times: float = EARLY) -> float | None:
    """When the main breaker trips, in seconds from the start, for (seconds, amps) one after the other."""
    tau, warm, now = slow(times), 0.0, 0.0
    for seconds, amps in steps:
        end = (amps / RATED) ** 2
        if end > HOLDS**2 and warm < HOLDS**2:
            need = tau * math.log((end - warm) / (end - HOLDS**2))
            if need <= seconds:
                return now + need
        warm = end + (warm - end) * math.exp(-seconds / tau)
        now += seconds
    return None


def report(plan: dict) -> tuple[list[str], int]:
    """What to print, and how many lines say something is wrong."""
    repeat = int(plan.get("repeat", 1))
    new, old = ([phase(r, ohm) for r in plan["phases"]] for ohm in (OHM_NEW, OHM_OLD))
    out, bad = [], 0
    for a, b in zip(new, old, strict=True):
        out.append(f"{b.name} ({b.seconds:g} s): {b.amps:.0f} A, {b.volts:.1f} V left on a worn battery "
                   f"({a.volts:.1f} V on a new one)")
        if not b.enough or b.volts < LOW:
            out.append("  WRONG: a worn battery can't give this" if not b.enough else
                       f"  WRONG: under {LOW} V the robot browns out. Lower a current limit or run less at once")
            bad += 1
        elif b.volts < CAREFUL:
            out.append(f"  LOOK: close to a brownout ({LOW} V)")
        for x in b.loads:
            if x.needs > b.volts:
                out.append(f"  WRONG: {x.what} needs {x.needs:.1f} V for that; {b.volts:.1f} V are left")
                bad += 1
            low, high = x.holds()
            if low < b.seconds * repeat:
                word = "WRONG" if high < b.seconds else "LOOK"
                bad += word == "WRONG"
                often = f", {repeat} times" if repeat > 1 else ""
                out.append(f"  {word}: {x.what}: {x.amps:.0f} A makes {x.heat:.0f} W of heat in each motor. GUESS: "
                           f"it lasts {low:.0f} to {high:.0f} s from cold uncooled; asked: {b.seconds:g} s{often}")
    steps = [(p.seconds, p.amps) for p in old] * repeat
    first, last = trips(steps), trips(steps, LATE)
    if last is not None:
        out.append(f"WRONG: the main breaker trips, after {first:.0f} to {last:.0f} s")
        bad += 1
    elif first is not None:
        out.append(f"LOOK: a breaker that trips early would do so after {first:.0f} s")
    else:
        out.append("The main breaker holds, also one that trips early")
    used = sum(s * a for s, a in steps) / 3600
    out.append(f"{sum(s for s, _ in steps):.0f} s in all use {used:.1f} Ah of the battery's 18 (rated for a slow "
               "drain; a fast one gets less out of it)")
    return out, bad


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m cortex.calc.power")
    ap.add_argument("plan", type=Path)
    try:
        lines, bad = report(json.loads(ap.parse_args(argv).plan.read_text(encoding="utf-8")))
    except (CalcError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
