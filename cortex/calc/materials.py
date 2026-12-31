"""What we make parts from: how strong, how stiff, how heavy, and where each number came from.

    python -m cortex.calc.materials                               the table
    python -m cortex.calc.materials plate --moment 200 --wide 2   how thick a flat plate of each has to be

Inches, pounds, psi. `strong`: the stress that leaves it bent (metal) or breaks it (print, wood). `across`: the same
the weak way: between a print's layers, or across a plywood's face grain. Nothing here covers a hole's edge, a crash,
heat or thousands of hits. A print here is solid; how we slice ours is not, so test a piece before trusting one.
"""
from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass

MPA = 145.038                                            # psi in one MPa
G_CM3 = 0.0361273                                        # lb/in3 in one g/cm3
BAMBU = "Bambu's data sheet, printed solid, read 2026-12-31"


@dataclass(frozen=True)
class Material:
    name: str
    kind: str                                            # metal, sheet, print, wood
    strong: float
    stiff: float
    dense: float
    source: str
    across: float | None = None
    guess: str = ""                                      # which of its numbers is not from a source
    note: str = ""

    @property
    def weakest(self) -> float:
        return min(self.strong, self.across or self.strong)


def _print(name: str, flat: float, layers: float, stiff: float, dense: float, note: str = "",
           sheet: str = "V2.0") -> Material:
    return Material(name, "print", flat * MPA, stiff * MPA, dense * G_CM3, f"{BAMBU} ({sheet})", layers * MPA,
                    note=note)


HANDBOOK = "stiffness and weight are the usual handbook figures, not checked against a maker's sheet"
MATERIALS = {m.name: m for m in (
    Material("6061-T6", "metal", 35e3, 10.0e6, 0.0975, "aluminum.org table 11.1: least for extrusions", guess=HANDBOOK,
             note="loses a good part of its strength beside a weld"),
    Material("7075-T6", "metal", 63e3, 10.4e6, 0.1015, "the low end found, 2026-12-23", guess=HANDBOOK,
             note="does not weld, cracks when bent"),
    Material("5052-H32", "metal", 23e3, 10.2e6, 0.0968, "McMaster-Carr's least; Protolabs' typical is 28 ksi",
             note="the sheet to bend"),
    Material("polycarbonate", "sheet", 9e3, 340e3, 0.0434, "none yet", guess="all of its numbers",
             note="bends a long way before it breaks; never use thread locker or solvent on it"),
    Material("birch plywood", "wood", 40 * MPA, 10000 * MPA, 680 / 1000 * G_CM3,
             "Doka's sheet for 10 to 18 mm, Metsa Wood's density", 33 * MPA,
             guess="that our 1/16 to 1/8 in laser sheet is as good", note="prototypes"),
    _print("PLA", 39, 35, 2680, 1.24, "goes soft at 135 F: not for a car in the sun"),
    _print("PETG HF", 34, 23, 1810, 1.28, sheet="V1.0"),
    _print("PETG-CF", 59, 38, 2460, 1.25),
    _print("PAHT-CF", 88, 64, 3860, 1.06, "dry it first"),
    _print("PA6-CF", 102, 48, 5460, 1.09, "weaker once it has taken up water; stiffness is its bending figure",
           "V3.0"),
)}


def material(name: str) -> Material:
    if name not in MATERIALS:
        raise ValueError(f"no numbers for {name!r}: we have {', '.join(MATERIALS)}. Find its maker's sheet first")
    return MATERIALS[name]


def plate(moment: float, wide: float, times: float = 2.0) -> list[tuple[Material, float, float]]:
    """For a flat strip `wide` inches across, bent by `moment` lb-in: each material, how thick it has to be to be
    `times` as strong as needed, and what an inch of its length weighs. Prints count between their layers."""
    if moment <= 0 or wide <= 0:
        raise ValueError("moment and width have to be more than zero")
    out = []
    for m in MATERIALS.values():
        thick = math.sqrt(6 * moment * times / (wide * m.weakest))
        out.append((m, thick, thick * wide * m.dense))
    return sorted(out, key=lambda r: r[2])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m cortex.calc.materials")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("plate", help="how thick a flat plate has to be")
    p.add_argument("--moment", type=float, required=True, help="lb-in: the push times how far away it is")
    p.add_argument("--wide", type=float, required=True, help="inches, less its holes")
    p.add_argument("--times", type=float, default=2.0, help="times as strong as needed")
    a = ap.parse_args(argv)
    if a.cmd == "plate":
        print(f"{a.moment:g} lb-in on a strip {a.wide:g} in wide, {a.times:g} times the strength needed")
        for m, thick, lb in plate(a.moment, a.wide, a.times):
            guess = f"  GUESS: {m.guess}" if m.guess else ""
            print(f"  {m.name:14} {thick:.3f} in thick, {lb:.3f} lb per inch{guess}")
        return 0
    for m in MATERIALS.values():
        weak = f" ({m.across / 1000:.1f} the weak way)" if m.across else ""
        print(f"{m.name:14} {m.strong / 1000:.1f} ksi{weak}, stiffness {m.stiff / 1e6:.2f} Msi, {m.dense:.4f} lb/in3")
        for word, text in (("from", m.source), ("GUESS", m.guess), ("note", m.note)):
            if text:
                print(f"{'':15}{word}: {text}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
