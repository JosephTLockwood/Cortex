"""Where the ported formulas and data come from, and the shared input checks.

Every formula in `cortex.calc` is a port of ReCalc (https://github.com/tervay/recalc, MIT, Copyright
2026 Justin Tervay; the notice is in `LICENSE-RECALC.txt` in licenses/) at commit
`RECALC_COMMIT`. Each function cites its source file and lines at that commit.

The source tarball is cached (git-ignored) at `.cache/recalc/` and is only needed to rebuild the
WCP data file (`python -m cortex.calc.ingest`) and to run the tests that compare against
ReCalc's own snapshot; everything else works from the data file in the repo.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from cortex.units import UnitError, length_mm

RECALC_REPO = "https://github.com/tervay/recalc"
RECALC_COMMIT = "08bfa53c4fd351e62fac740012a24fc61bf4ff9a"
RECALC_TARBALL = f"https://codeload.github.com/tervay/recalc/tar.gz/{RECALC_COMMIT}"
RECALC_TARBALL_SHA256 = "8791c7e98b7436383126dd7f0745fa04fa70eadcc8a4d81b31394e7df302f028"


def cite(path: str, lines: str = "") -> str:
    """A citation of a ReCalc source file (and lines) at the pinned commit."""
    anchor = f"#L{lines.replace('-', '-L')}" if lines else ""
    return f"{RECALC_REPO}/blob/{RECALC_COMMIT}/{path}{anchor}"


def recalc_root() -> Path | None:
    """The unpacked ReCalc source at the pinned commit, if it is in the cache."""
    base = Path(os.environ.get("CORTEX_RECALC", Path(__file__).resolve().parents[2] / ".cache"))
    root = base / "recalc" / "src" / f"recalc-{RECALC_COMMIT}"
    return root if root.is_dir() else None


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


_RATIO = re.compile(r"^\s*(?P<a>\d+(?:\.\d*)?|\.\d+)\s*:\s*(?P<b>\d+(?:\.\d*)?|\.\d+)\s*$")


def ratio(value, what: str = "ratio") -> float:
    """A ratio string as a reduction (input turns per output turn): "20:1" is 20, "1:4" is 0.25.

    Bare numbers are refused: 4 could be a 4:1 reduction or a 1:4 step-up.
    """
    if not isinstance(value, str):
        raise CalcError(
            f'{what} {value!r} has no direction: write it as a string, "20:1" for a reduction '
            'or "1:4" for a step-up'
        )
    m = _RATIO.match(value)
    if not m:
        raise CalcError(f'cannot read {what} {value!r}: expected e.g. "20:1" or "1:4"')
    a, b = float(m["a"]), float(m["b"])
    if a <= 0 or b <= 0:
        raise CalcError(f"{what} {value!r} must have both sides more than zero")
    return a / b
