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


def test_the_looks_leave_every_line_as_it_was():
    # the only lines that may change: the legend, which is new
    assert sum(x.startswith("CX look ") for x in new) == 1


def test_the_legend_names_one_appearance_per_subsystem():
    fields = dict(f.split(":", 1) for f in line.split()[2:])
    assert set(fields) == {"frame", "wheels", "bumpers", "battery", "electronics", "intake", "storage",
                           "storage_walls", "shooter", "turret", "motors"}
    # "turret" stays in the legend (yellow) so the recorded lines hold; the turret returns as a yaw joint
    assert fields["bumpers"] == "red"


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


def test_the_trench_concept_rebuilds_from_c04_with_the_same_lines():
    # C0.4 "lean" (2026-12-07): every line as recorded, except the three the bin's side-drive width moves
    # (docs/decisions.md, "Bin width leaves room for side drives": 19.8 -> 17.3 in, 20 -> 17 pieces)
    assert len(old) == len(new)
    moved = [(a, b) for a, b in zip(old, new) if a != b]
    assert [b.split(" holds:")[0].split(" cg_in:")[0][:24] for _, b in moved] == [
        "CX arch hopper lanes:2 b", "CX check hopper", "CX mass total_lb:83 with"]
    assert "bin_in:18.6765x17.3x10" in moved[0][1] and "holds:17 " in moved[0][1]
    assert moved[1][1] == "CX check hopper holds:17 preload:8 OK"
    assert "with_bumpers_lb:97 " in moved[2][1]


def test_the_concepts_import_the_library_release_with_the_looks():
    pin = ('"8fa6f01de0a747cbdbdb4ad9/85799366e7af09a5cc979994/2e201f2b15e0fabe47e264e4",'
           ' version : "0fd9f0c2d96ec7498c653d7e"')
