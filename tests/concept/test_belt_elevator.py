"""The belt-in-tube elevator against docs/research/elevator_spec.md. Every expected number was worked out by hand from
that page and WCP's sizes, not copied from the tool. Needs WCP's STEP files in .cache/elevator_parts; the page has the
links."""
import math
from pathlib import Path

import pytest
from cortex.concept import arm_drive, draft
from cortex.concept import belt_elevator as b
from cortex.concept.sc_design import run

needs_app = pytest.mark.skipif(
    draft.solidcraft() is None or not all((b.STEPS / name).exists() for name, *_ in b.BLOCKS.values()),
    reason="SolidCraft or WCP's STEP files are missing")
STAGE, CARRIAGE = 28.9, 21.448
# Screws by length. 3/8: 8 in the stage's top plugs, 6 in its top bar, 16 beside the base tubes' plugs. 5/8: 16 through
# the stops, 16 through the carriage plates into plugs and 16 into clamps, 16 joining clamps. 1 3/8: 8 uprights to base
# tubes, 6 under the stage. 1 5/8: 12 gear plate bolts, 4 opposite the gearbox. 2 3/4: 4 pulleys with stops, 8 rests.
BOUGHT = {"WCP-0252": 30, "WCP-0253": 8, "WCP-1631": 64, "WCP-0256": 8, "WCP-2238": 14, "WCP-0257": 6, "WCP-2239": 16,
          "WCP-0258": 4, "WCP-0260": 4, "WCP-0262": 12, "WCP-0263": 2, "90631A411": 24, "WCP-0326": 8, "WCP-0204": 8,
          "WCP-2113": 8, "WCP-2072": 4, "WCP-1810": 4, "WCP-2169": 8, "WCP-0598": 1, "WCP-1472": 2, "WCP-0711": 2,
          "WCP-1444 + 2 x WCP-1445": 2, "WCP-0783": 8, "WCP-0799": 6, "WCP-2053, cut": 4, "WCP-2067": 4,
          "WCP-0791": 8, "WCP-0790": 2, "WCP-0789": 4, "WCP-0788": 6, "WCP-0787": 4, "WCP-0786": 4,
          "WCP-1476 + 2 x WCP-1473": 1, "WCP-0940": 1}
OURS = dict(zip([f"{b.SEASON}-{k:02d}" for k in range(1, 14)], [2, 2, 2, 2, 1, 1, 2, 1, 2, 1, 4, 4, 4], strict=True))


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("elevator")
    run(b.draw(), None, folder / "own.sc")
    return b.fit(folder / "own.sc", folder / "full.sc", folder / "lib"), folder


def test_path_over_two_equal_pulleys():
    """Up, over the tops of two pulleys 10 apart, and down: two quarter turns and the 10 between."""
    p = b.path((-1, 0), [b.Turn(0, 0, 1, -1), b.Turn(10, 0, 1, -1)], (11, 0))
    assert b.long(p) == pytest.approx(10 + math.pi, rel=0.002)


def test_belt_bends_the_other_way_inside_the_stage():
    """The stage's pulleys are on opposite sides of its tube, so the belt crosses from one wall to the other."""
    v = {"stage_y": 6.75, "stage_foot": 8.35, "stage_end": 39.0}
    p = b.stage_path(v)
    inside = [y for y, z, _ in p if 10 < z < 38]
    low = min(y for y, z, _ in p if z < 9)
    assert not inside and low == pytest.approx(6.75 + 0.184 - 0.4395, abs=0.003)
    assert max(z for _, z, _ in p) == pytest.approx(39.551 + 0.4395, abs=0.003)


def test_clamp_halves_leave_the_belts_thickness():
    back, jaw = b.clamp_halves()      # 2.2 along the clamp the belt runs straight, just before its end
    behind = next(y for y, z in back if z == pytest.approx(2.2) and -0.4 < y < 0)
    front = min(y for y, z in jaw if z == pytest.approx(2.2))
    assert (behind, front) == (pytest.approx(-0.0735), pytest.approx(0.0735))


@needs_app
def test_sizes_and_belt(built):
    f, _ = built
    assert f.v["stage_most"] == pytest.approx(STAGE, abs=0.001)
    assert f.v["carriage_most"] == pytest.approx(CARRIAGE, abs=0.001)
    down = sum(b.belt_lengths(f.v).values())
    up = sum(b.belt_lengths({**f.v, "stage_up": STAGE, "carriage_up": CARRIAGE}).values())
    assert down == pytest.approx(up) and 2 * down < 34 * 12          # both come out of one roll


@needs_app
def test_parts_list(built):
    f, _ = built
    assert f.problems == []
    assert {r["part_number"]: int(r.get("quantity") or r["count"]) for r in f.bom["rows"]} == {**BOUGHT, **OURS}


@needs_app
def test_laser_files(built):
    f, folder = built
    out = {n: arm_drive.read_dxf(p) for n, p in b.lasers(f, folder / "full.sc", folder / "laser").items()}
    holes, (wide, high), edges = out["Gear plate front"]
    assert holes == [0.201] * 10 + [1.125] * 4 and edges == 10
    assert wide[1] == pytest.approx(5.687 + 0.76) and (high[0], high[1]) == (pytest.approx(1.85), pytest.approx(4.95))
    holes, (wide, high), _ = out["Carriage plate front"]
    assert holes == [0.201] * 12 and wide[1] - wide[0] == pytest.approx(12) and high[1] - high[0] == pytest.approx(8.9)
    assert out["Gearbox shim"][0] == [0.201] * 4 + [1.3]
    holes, (_, high), edges = out["Top brace"]
    assert holes == [0.201] * 6 and edges == 8 and high[1] - high[0] == pytest.approx(17)


@needs_app
def test_nothing_overlaps_when_down(built, monkeypatch):
    f, folder = built
    slow(monkeypatch)
    bad, about = b.still(f, folder / "full.sc", 0, 0)
    assert bad == [] and about["unchecked"] == []
    assert about["expected"]["a screw's thread in its tapped hole"] > 100       # it does look at touching parts


@needs_app
def test_the_ends_of_travel_are_clear(built, monkeypatch):
    f, folder = built
    slow(monkeypatch)
    got = b.moving(f, folder / "full.sc", [(0, 0), (STAGE, 0), (0, CARRIAGE), (STAGE, CARRIAGE), (14, 9)])[2::2]
    assert [(g["overlaps"], g["unchecked"], g["truncated"]) for g in got] == [([], [], False)] * 5
    over = b.moving(f, folder / "full.sc", [(0, CARRIAGE)], near=0)[2]
    assert over["overlaps"] == []


@needs_app
def test_wider_and_back(built):
    f, folder = built

    def places(g):
        return sorted((p.row, p.length or 0, *(round(q, 4) for q in p.at)) for p in g.parts)
    wide = b.fit(folder / "full.sc", folder / "wide.sc", folder / "lib", {"side": "7 in"})
    assert wide.problems == [] and len(wide.parts) == len(f.parts) and places(wide) != places(f)
    again = b.fit(folder / "wide.sc", folder / "again.sc", folder / "lib", {"side": "5.5 in"})
    assert places(again) == places(f)


@needs_app
def test_thin_gear_plate_is_refused(built):
    f, _ = built
    thin = b.Fitting({**f.v, "plate_t": 0.1875})
    assert any("bearings" in p for p in thin.problems)


def slow(monkeypatch):
    launch = draft.launch
    monkeypatch.setattr(draft, "launch", lambda args, **k: launch(args, **{**k, "timeout": 580}))


def test_wcps_files_are_named_right():
    assert all(Path(name).suffix.upper() == ".STEP" for name, *_ in b.BLOCKS.values())
