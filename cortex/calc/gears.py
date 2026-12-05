"""Gear calculator: centre distance of two meshing spur gears.

Port of ReCalc `app/lib/math/gears.ts` (calculateSpacing, L3-16) at the commit in
`cortex.calc.source`: centre = (teeth1 + teeth2) / DP / 2, with DP in teeth per inch.

ReCalc's caveat (app/routes/gears.tsx L128-143): many small gears have a pitch diameter that
does not match their tooth count, e.g. WCP-1720 is 16T on an 18T centre distance; give the
calculator the centre-distance tooth count.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from cortex.calc import parts
from cortex.calc.source import CalcError, cite, teeth
from cortex.units import inches

# The diametral pitches ReCalc's Ratio Finder meshes (ratioFinder.worker.ts L595-602).
DPS = (20, 32)


def spacing_in(t1: int, t2: int, dp: float) -> float:
    """gears.ts L3-16, in inches as ReCalc returns it (0 for a zero input)."""
    if t1 == 0 or t2 == 0 or dp == 0:
        return 0.0
    return t1 / dp / 2 + t2 / dp / 2


@dataclass(frozen=True)
class GearMesh:
    teeth1: int
    teeth2: int
    dp: int
    center_mm: float
    wcp_gears: list[dict] = field(default_factory=list)
    source: str = cite("app/lib/math/gears.ts", "3-16")

    @property
    def center_in(self) -> float:
        return inches(self.center_mm)

    def pitch_diameter_mm(self, n: int) -> float:
        return n / self.dp * 25.4

    @property
    def ratio(self) -> float:
        """Reduction from gear 1 (driving) to gear 2 (driven)."""
        return self.teeth2 / self.teeth1

    def report(self) -> str:
        skus = ", ".join(f"{g['sku']} {g['teeth']}T {g['bore']}" for g in self.wcp_gears)
        return (
            f"Gears {self.teeth1}T : {self.teeth2}T at {self.dp} DP: centre "
            f"{self.center_in:.4f} in\n  WCP gears: {skus or 'none'}"
        )


def gear_mesh(teeth1: int, teeth2: int, dp: int = 20) -> GearMesh:
    """Centre distance of two gears of diametral pitch `dp` (teeth per inch of pitch diameter)."""
    t1, t2 = teeth(teeth1, "teeth1"), teeth(teeth2, "teeth2")
    if isinstance(dp, bool) or not isinstance(dp, int | float) or dp <= 0:
        raise CalcError(
            f"dp (diametral pitch, teeth per inch) must be a number more than zero, got {dp!r}"
        )
    wcp = parts.gears(t1, dp) + (parts.gears(t2, dp) if t2 != t1 else [])
    return GearMesh(t1, t2, dp, spacing_in(t1, t2, dp) * 25.4, wcp)
