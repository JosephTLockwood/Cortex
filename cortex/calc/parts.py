"""WCP gears, pulleys, sprockets, belts and planetaries from ReCalc's data (`data/wcp.json`).

Rows are ReCalc's, unchanged: lengths in mm (`width`, `pitch`), `bore` in ReCalc's names
(`'1/2" Hex'`, `"SplineXS"`, `"Falcon"`, ...). Source and checksums are in the file's `source`.
Rebuild it with `uv run python -m cortex.calc.ingest`.
"""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path

DATA = Path(__file__).with_name("data") / "wcp.json"

# Bore names ReCalc uses (app/lib/types/common.ts, zBoreSchema).
BORES = (
    "8mm",
    '1.125" Round',
    '1/4" Round',
    '1/2" Hex',
    '3/8" Hex',
    "SplineXS",
    "SplineXL",
    "MAXSpline",
    "Falcon",
    "RS775",
    "RS550",
    "BAG",
    "Vortex",
    "5mm Hex",
    "HXL",
)


@cache
def load(path: str | Path = DATA) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def source() -> dict:
    return load()["source"]


def table(name: str) -> list[dict]:
    return load()[name]


def gears(teeth: int | None = None, dp: int | None = None) -> list[dict]:
    return [
        g
        for g in table("gears")
        if (teeth is None or g["teeth"] == teeth) and (dp is None or g["dp"] == dp)
    ]


def _same(a: float, b: float) -> bool:
    return abs(a - b) < 1e-9


def pulleys(teeth: int | None = None, pitch_mm: float | None = None) -> list[dict]:
    return [
        p
        for p in table("pulleys")
        if (teeth is None or p["teeth"] == teeth)
        and (pitch_mm is None or _same(p["pitch"], pitch_mm))
    ]


def belts(teeth: int | None = None, pitch_mm: float | None = None) -> list[dict]:
    return [
        b
        for b in table("belts")
        if (teeth is None or b["teeth"] == teeth)
        and (pitch_mm is None or _same(b["pitch"], pitch_mm))
    ]


def sprockets(teeth: int | None = None, chain: str | None = None) -> list[dict]:
    return [
        s
        for s in table("sprockets")
        if (teeth is None or s["teeth"] == teeth) and (chain is None or s["chainType"] == chain)
    ]
