"""Phase C part 1: the archetypes drawn as their mechanisms (KrayonCAD style).

The looks change geometry and colours only. Every CX line the concepts printed before stays the same;
the one new line is the `CX look` legend. Captured from Onshape on 2026-12-07 with "Cortex Library" C0.3.
"""

from pathlib import Path

import pytest

DATA = Path(__file__).parent / "data"
FS = Path(__file__).parents[2] / "featurescript"


def cx(name: str) -> list[str]:
    text = (DATA / name).read_text(encoding="utf-8").replace("\r", "")
    return [x for x in text.splitlines() if x.startswith("CX ")]


@pytest.mark.parametrize("before, after", [
    ("turret_spindexer_cx.txt", "turret_spindexer_looks_cx.txt"),
    ("turret_corner_cx.txt", "turret_corner_looks_cx.txt"),
])
def test_the_looks_leave_every_line_as_it_was(before, after):
    new = cx(after)
    # the only lines that may change: the legend, which is new
    assert [x for x in new if not x.startswith("CX look ")] == cx(before)
    assert sum(x.startswith("CX look ") for x in new) == 1


def test_the_legend_names_one_appearance_per_subsystem():
    fields = dict(f.split(":", 1) for f in line.split()[2:])
    assert set(fields) == {"frame", "wheels", "bumpers", "battery", "electronics", "intake", "storage",
                           "storage_walls", "shooter", "turret", "motors"}
    assert fields["bumpers"] == "red"
    # the same legend in every concept
    for name in ("turret_spindexer_looks_cx.txt", "turret_corner_looks_cx.txt"):
        assert line in cx(name)


def test_the_bench_passes_with_a_case_per_look():
    lines = cx("archetype_bench_looks_cx.txt")
    assert lines[0] == "CX bench archetypes cases_pass:40/40"
    cases = [x for x in lines if x.startswith("CX bench ") and not x.startswith("CX bench robot")][1:]
    assert all(x.endswith(" PASS") for x in cases)
    looks = [x for x in cases if x.startswith("CX bench look_")]
    for arch in ("frame", "intake", "hopper", "shooter", "turret", "turret_shooter", "spindexer", "cross_hopper"):
        assert any(x.startswith(f"CX bench look_on_envelope_{arch} ") for x in looks)
    kept = next(x for x in looks if x.startswith("CX bench look_connectors_kept "))
    assert "on_deleted:0 connectors:32 conn_lines:32" in kept


def test_the_concepts_import_the_library_release_with_the_looks():
    pin = ('"8fa6f01de0a747cbdbdb4ad9/50e5db989ad1d9c37cda8a66/2e201f2b15e0fabe47e264e4",'
           ' version : "2c3d85b132f9d9ce664d102c"')
        assert pin in (FS / name).read_text(encoding="utf-8")
