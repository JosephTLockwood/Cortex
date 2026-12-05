"""Mechanism calculators ported from ReCalc (https://github.com/tervay/recalc, MIT).

Copyright 2026 Justin Tervay; the MIT notice is in `LICENSE-RECALC.txt`. Ported at commit
`source.RECALC_COMMIT`; every formula cites its ReCalc file and lines.

Stage 1 (geometry): belts (GT2, HTD, RT25), chains (#25, #35), gears, ratio, Ratio Finder, with
West Coast Products parts only (`data/wcp.json`, from ReCalc's tables).
Stage 2 (physics): arm, flywheel, linear mechanism, intake, on Kraken X60 / X44 constants from
CTRE's dyno data (`motors.py`), with the WPILib simulation pieces ReCalc uses (`wpilib.py`, BSD,
notice in `LICENSE-WPILIB.md`). Physics calculators share their module's name, so import them
from it: `from cortex.calc.arm import arm` (likewise flywheel, linear, intake).
"""

from .belts import belt_centers, belt_for
from .chains import chain_centers, chain_for
from .gears import gear_mesh
from .motors import motor
from .ratio import gear_ratio
from .ratio_finder import find_ratios
from .source import CalcError

__all__ = [
    "CalcError",
    "belt_centers",
    "belt_for",
    "chain_centers",
    "chain_for",
    "find_ratios",
    "gear_mesh",
    "gear_ratio",
    "motor",
]
