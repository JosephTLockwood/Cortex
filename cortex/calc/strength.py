"""Hand sums for the few parts of a mechanism that carry force: is it at least twice as strong as
it has to be?

Inches, pounds and psi. A `Load` says what a part feels against what it can take before it stays
bent (metal), breaks (chain) or is rated for (a belt). Simple on purpose: no fatigue, no notches, no
friction, and a load that stands still. A crash at full speed is not in it. Twice (`ENOUGH`) is
there to cover that much, not to cover a wrong guess.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

ENOUGH = 2.0
# Yield, psi, the low end of what was found (read 2026-12-23). 6061-T6: 35 ksi least for extrusions,
# aluminum.org table 11.1 (typical is 40). 7075-T6: 63 ksi, the low end on Wikipedia; WCP's hex
# stock is 7075-T6 by CTRE's shop page. GUESSES: polycarbonate 9 ksi, and 65 ksi for a #10-32 screw of a
# grade we don't know (alloy steel is about twice that)
YIELD = {"6061-T6": 35e3, "7075-T6": 63e3, "polycarbonate": 9e3, "screw": 65e3}
# lb, ANSI's least breaking load, from Tsubaki's RS25 page. For years of running it is rated 140 lb
CHAIN = {"#25": 780.0}
# in2 that pulls: 0.7854 (d - 0.9743 / threads per inch)^2
SCREW_AREA = {"#10-32": 0.0200, "1/4-20": 0.0318}


@dataclass(frozen=True)
class Load:
    part: str
    why: str  # what loads it, in words, with the number
    feels: float
    takes: float
    unit: str = "psi"
    guess: str = ""  # what in it is a guess; then too little is no fault yet

    @property
    def margin(self) -> float:
        return self.takes / self.feels if self.feels else math.inf

    @property
    def weak(self) -> bool:
        return self.margin < ENOUGH

    def __str__(self) -> str:
        by = 1000 if self.unit == "psi" else 1
        unit = "ksi" if self.unit == "psi" else self.unit
        guess = f". GUESS: {self.guess}" if self.guess else ""
        return (f"{self.part}: {self.margin:.1f} times as strong as needed ({self.why}: "
                f"{self.feels / by:.1f} of {self.takes / by:.0f} {unit}){guess}")


def hex_bending(moment: float, across: float = 0.5, bore: float = 0.0) -> float:
    """Stress in a hex bar bent toward its corners, the weak way."""
    i = 5 * math.sqrt(3) / 144 * across**4 - math.pi / 64 * bore**4
    return moment * (across / math.sqrt(3)) / i


def hex_twist(torque: float, across: float = 0.5) -> float:
    """The most shear stress in a twisted hex bar: Roark's 0.188 for a hexagon, about."""
    return torque / (0.188 * across**3)


def together(bending: float, shear: float) -> float:
    """Bending and shear at one spot, as one stress to hold against yield (von Mises)."""
    return math.sqrt(bending**2 + 3 * shear**2)


def tube_bending(moment: float, deep: float, wide: float, wall: float = 0.125) -> float:
    """`deep` is its size along the push."""
    i = (wide * deep**3 - (wide - 2 * wall) * (deep - 2 * wall) ** 3) / 12
    return moment * deep / 2 / i


def tipped(moment: float, push: float, wide: float, thick: float) -> float:
    """How hard a shaft that sticks out of a plate presses in its hole: it tips, so it presses at
    both faces."""
    return 6 * moment / (wide * thick**2) + push / (wide * thick)


def hub(moment: float, r: float, thick: float, plates: int = 1) -> float:
    """Stress in a plate where something round, bolted flat to it, tries to tip out of it. All of it
    is taken as bending along the edge at `r`: moment / (pi r) for each inch of it at the worst
    place. In truth twist carries a good part, so this is on the safe side. `plates`: how many,
    bolted together, share it."""
    return 6 * moment / (math.pi * r) / thick**2 / plates


def screw_pull(
    moment: float, push: float, lever: float, count: int, size: str = "#10-32"
) -> float:
    """Screws that keep a block from tipping: `lever` from the edge it tips over. They carry the
    sideways push too."""
    area = SCREW_AREA[size]
    return together(moment / lever / count / area, push / count / area)


def gear_tooth(
    torque: float, teeth: int, pitch: float = 20, wide: float = 0.5, form: float = 0.37
) -> float:
    """Lewis: the whole load on one tooth's tip. `form` for a 36T full-depth tooth of 20 degrees."""
    return torque / (teeth / pitch / 2) * pitch / (wide * form)
