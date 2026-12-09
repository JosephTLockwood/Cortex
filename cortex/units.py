"""Lengths at the API are strings with a unit ("2 in", "1/16 in", "50.8 mm").

Inside, everything is mm (SI, scaled). Bare numbers are refused at the
API so an inch value can never be read as mm by accident.
"""

from __future__ import annotations

import re
from fractions import Fraction

MM_PER = {"mm": 1.0, "cm": 10.0, "m": 1000.0, "in": 25.4, "inch": 25.4, "ft": 304.8}

_NUM = r"(?:\d+(?:\.\d*)?|\.\d+)(?:/\d+)?"
_LENGTH = re.compile(rf"^\s*(?P<sign>[+-]?)(?P<num>{_NUM}(?:\s+\d+/\d+)?)\s*(?P<unit>[a-z]+)\s*$")


class UnitError(ValueError):
    """A length could not be read."""


def length_mm(value: str) -> float:
    """Parse a length such as "2 in", "1/16 in", "1 1/4 in" or "50.8 mm" into mm."""
    if not isinstance(value, str):
        raise UnitError(
            f'length {value!r} has no unit: write it as a string with a unit, e.g. "2 in"'
        )
    m = _LENGTH.match(value.lower())
    if not m:
        raise UnitError(f'cannot read length {value!r}: expected e.g. "2 in", "1/16 in", "50.8 mm"')
    unit = m.group("unit")
    if unit not in MM_PER:
        raise UnitError(f"unknown unit {unit!r} in {value!r}: use one of {', '.join(MM_PER)}")
    number = sum((Fraction(p) for p in m.group("num").split()), Fraction(0))
    if m.group("sign") == "-":
        number = -number
    return float(number) * MM_PER[unit]


def inches(mm: float) -> float:
    return mm / 25.4
