"""Quantities at the API as strings with units, read into SI (lengths stay mm, as cortex.units).

    mass("5 lb"), angle("90 deg"), speed_rpm("3000 rpm"), velocity("14 ft/s"), current("60 A"),
    voltage("12 V"), resistance("0.015 Ohm"), inertia("10 lb*in^2"), percent("90 %"), time("1 ms")

Bare numbers are refused, as for lengths: 90 could be degrees or radians, 0.9 or 90 %.
Conversion factors are the exact definitions (1 lb = 0.45359237 kg, 1 in = 0.0254 m).
"""

from __future__ import annotations

import math
import re

from cortex.calc.source import CalcError

LB = 0.45359237  # kg
IN = 0.0254  # m

_UNITS = {
    "mass": {"kg": 1.0, "g": 1e-3, "lb": LB, "lbs": LB, "oz": LB / 16},
    "angle": {"rad": 1.0, "deg": math.pi / 180, "rev": 2 * math.pi},
    "angular_speed": {"rad/s": 1.0, "rpm": math.pi / 30, "deg/s": math.pi / 180},
    "velocity": {"m/s": 1.0, "ft/s": 0.3048, "in/s": IN, "mm/s": 1e-3},
    "acceleration": {"m/s^2": 1.0, "m/s2": 1.0, "ft/s^2": 0.3048, "in/s^2": IN, "in/s2": IN},
    "current": {"a": 1.0, "ma": 1e-3},
    "voltage": {"v": 1.0, "mv": 1e-3},
    "resistance": {"ohm": 1.0, "mohm": 1e-3},
    "inertia": {
        "kg*m^2": 1.0,
        "kg*m2": 1.0,
        "lb*in^2": LB * IN**2,
        "lb*in2": LB * IN**2,
        "in^2*lb": LB * IN**2,
        "in2*lbs": LB * IN**2,
        "lb*ft^2": LB * 0.3048**2,
    },
    "time": {"s": 1.0, "ms": 1e-3},
    "percent": {"%": 0.01},
}
_Q = re.compile(
    r"^\s*(?P<num>[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?)\s*(?P<unit>[^\s\d.+-]\S*)\s*$", re.I
)


def read(value, kind: str, what: str) -> float:
    """`value` ("5 lb") as an SI float of `kind`; raises CalcError with an example otherwise."""
    units = _UNITS[kind]
    example = next(iter(units))
    if not isinstance(value, str):
        raise CalcError(f'{what} {value!r} has no unit: write it as a string, e.g. "1 {example}"')
    m = _Q.match(value)
    if not m:
        raise CalcError(f'cannot read {what} {value!r}: expected e.g. "1 {example}"')
    unit = m["unit"].lower() if kind in ("current", "voltage", "resistance") else m["unit"]
    if unit not in units:
        raise CalcError(
            f"{what} {value!r}: unknown unit {m['unit']!r}, use one of {', '.join(units)}"
        )
    return float(m["num"]) * units[unit]


def positive(value, kind: str, what: str, *, allow_zero: bool = False) -> float:
    v = read(value, kind, what)
    if not math.isfinite(v) or v < 0 or (v == 0 and not allow_zero):
        need = "zero or more" if allow_zero else "more than zero"
        raise CalcError(f"{what} must be {need}, got {value!r}")
    return v


def mass(v, what="mass", **kw):
    return positive(v, "mass", what, **kw)


def angle(v, what="angle"):
    return read(v, "angle", what)


def speed_rpm(v, what="speed", **kw):  # returns rad/s
    return positive(v, "angular_speed", what, **kw)


def velocity(v, what="velocity", **kw):
    return positive(v, "velocity", what, **kw)


def current(v, what="current", **kw):
    return positive(v, "current", what, **kw)


def voltage(v, what="voltage", **kw):
    return positive(v, "voltage", what, **kw)


def resistance(v, what="resistance"):
    return positive(v, "resistance", what, allow_zero=True)


def inertia(v, what="moment of inertia"):
    return positive(v, "inertia", what)


def percent(v, what="efficiency"):
    p = positive(v, "percent", what)
    if p > 1:
        raise CalcError(f"{what} must be at most 100 %, got {v!r}")
    return p
