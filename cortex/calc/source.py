"""Where the ported formulas and data come from, and the shared input checks.

Every formula in `cortex.calc` is a port of ReCalc (https://github.com/tervay/recalc, MIT, Copyright
2026 Justin Tervay; the notice is in `LICENSE-RECALC.txt` in licenses/) at commit
`RECALC_COMMIT`. Each function cites its source file and lines at that commit.

The WCP parts are in `data/wcp.json`, built from that commit's tables, so nothing here needs
ReCalc's source.
"""

from __future__ import annotations

from cortex.units import UnitError, length_mm

RECALC_REPO = "https://github.com/tervay/recalc"
RECALC_COMMIT = "08bfa53c4fd351e62fac740012a24fc61bf4ff9a"


def cite(path: str, lines: str = "") -> str:
    """A citation of a ReCalc source file (and lines) at the pinned commit."""
    anchor = f"#L{lines.replace('-', '-L')}" if lines else ""
    return f"{RECALC_REPO}/blob/{RECALC_COMMIT}/{path}{anchor}"


class CalcError(ValueError):
    """A calculator input is wrong; the message says what and how to fix it."""


def mm(value, what: str) -> float:
    """A length string ("2 in", "50.8 mm") as mm; bare numbers are refused, as in cortex.units."""
    try:
        return length_mm(value)
    except UnitError as e:
        raise CalcError(f"{what}: {e}") from None


def positive_mm(value, what: str, *, allow_zero: bool = False) -> float:
    v = mm(value, what)
    if v < 0 or (v == 0 and not allow_zero):
        raise CalcError(
            f"{what} must be {'zero or more' if allow_zero else 'more than zero'}, got {value!r}"
        )
    return v


def teeth(value, what: str) -> int:
    """A tooth (or link) count: a whole number of at least 1."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise CalcError(f"{what} must be a whole number of teeth, got {value!r}")
    if value < 1:
        raise CalcError(f"{what} must be at least 1, got {value}")
    return value
