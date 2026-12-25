"""Mechanism calculators ported from ReCalc (https://github.com/tervay/recalc, MIT).

Copyright 2026 Justin Tervay; the MIT notice is in `LICENSE-RECALC.txt`. Ported at commit
`source.RECALC_COMMIT`; every formula cites its ReCalc file and lines.

Belts (GT2, HTD, RT25) and chains (#25, #35), with West Coast Products parts only
(`data/wcp.json`, from ReCalc's tables), and Kraken X60 / X44 constants from CTRE's dyno data
(`motors.py`).
"""

from .belts import belt_centers, belt_for
from .chains import chain_centers, chain_for
from .motors import motor
from .source import CalcError

__all__ = [
    "CalcError",
    "belt_centers",
    "belt_for",
    "chain_centers",
    "chain_for",
    "motor",
]
