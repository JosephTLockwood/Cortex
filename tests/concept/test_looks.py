"""Phase C part 1: the archetypes drawn as their mechanisms (KrayonCAD style).

The looks change geometry and colours only. Every CX line the concepts printed before stays the same;
the one new line is the `CX look` legend. Captured from Onshape on 2026-12-07 with "Cortex Library" C0.3.
"""

from pathlib import Path

DATA = Path(__file__).parent / "data"
FS = Path(__file__).parents[2] / "featurescript"


def cx(name: str) -> list[str]:
    text = (DATA / name).read_text(encoding="utf-8").replace("\r", "")
    return [x for x in text.splitlines() if x.startswith("CX ")]


def test_the_bench_passes_with_a_case_per_look():
    # library C0.4 "lean" (2026-12-07): the turret, spindexer and cross hopper cases went with their blocks
    lines = cx("archetype_bench_looks_cx.txt")
    assert lines[0] == "CX bench archetypes cases_pass:26/26"
    cases = [x for x in lines if x.startswith("CX bench ") and not x.startswith("CX bench robot")][1:]
    assert all(x.endswith(" PASS") for x in cases)
    looks = [x for x in cases if x.startswith("CX bench look_")]
    for arch in ("frame", "intake", "hopper", "shooter"):
        assert any(x.startswith(f"CX bench look_on_envelope_{arch} ") for x in looks)
    kept = next(x for x in looks if x.startswith("CX bench look_connectors_kept "))
    assert "on_deleted:0 connectors:16 conn_lines:16" in kept
