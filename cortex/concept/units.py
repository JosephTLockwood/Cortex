"""Units. SI inside Python (metres, kilograms, seconds, radians, newtons); packs keep the unit the source prints."""
import math

IN = 0.0254
LB = 0.45359237
LBF = LB * 9.80665

# unit as written in a pack -> factor to SI
TO_SI = {
    "m": 1.0, "in": IN, "ft": 12 * IN,
    "kg": 1.0, "lb": LB, "oz": LB / 16,
    "s": 1.0, "deg": math.pi / 180, "deg/s": math.pi / 180, "deg/s^2": math.pi / 180,
    "in/s": IN, "in/s^2": IN,
    "m/s": 1.0, "m/s^2": 1.0, "1/s": 1.0, "1/s^2": 1.0,
    "kg/m": 1.0, "kg/m^3": 1.0, "A": 1.0, "N m s/rad": 1.0,
    "lbf/in": LBF / IN,
    "-": 1.0, "count": 1.0,
}
# units whose value is not a quantity
PLAIN = {"text", "bool"}


def known(unit: str) -> bool:
    return unit in TO_SI or unit in PLAIN


def to_si(value, unit: str):
    """A pack value in SI. A mapping (width, length...) or a list (a point, an outline) converts member by member."""
    if unit in PLAIN:
        return value
    if unit not in TO_SI:
        raise ValueError(f"unknown unit {unit!r}")
    if isinstance(value, dict):
        return {k: to_si(v, unit) for k, v in value.items()}
    if isinstance(value, list):
        return [to_si(v, unit) for v in value]
    return value * TO_SI[unit]


def inches(metres: float) -> float:
    return metres / IN


def pounds(kilograms: float) -> float:
    return kilograms / LB
