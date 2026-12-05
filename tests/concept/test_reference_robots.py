"""Phase A part 3: proven REBUILT robots measured from their released CAD (1678-26c-0000.step, 1690-26-Top Level.step,
in Downloads; measured with OCP, docs/phase_a_results.md) and written as CX lines (tests/concept/data/ref_*_cx.txt).
A proven robot must come out scoring robustly; when the tool called them bad, the tool was wrong. Each surprise is a
case here."""
from pathlib import Path

import numpy as np
import pytest
from cortex.concept import cx
from cortex.concept.field import markers
from cortex.concept.flight import reach
from cortex.concept.flight.fly import piece

GAME = "rebuilt_2026"
DATA = Path(__file__).parent / "data"


def concept(name: str, keep=lambda line: True) -> cx.Concept:
    text = (DATA / f"{name}_cx.txt").read_text(encoding="utf-8")
    return cx.parse("\n".join(line for line in text.splitlines() if keep(line)))


def test_scatter_is_the_one_sigma_ellipse():
    # speed and pitch errors are independent 1-sigma scatter: no point tried is further out than 1 sigma. The box's
    # corners (both at 1 sigma, 1.41 sigma out) called 1678 bad.
    r = [np.hypot(a, b) for a, b in reach.SCATTER]
    assert max(r) == pytest.approx(1.0, abs=1e-3) and len(reach.SCATTER) == 8


def test_long_shots_are_tried_every_quarter_metre():
    # 0.5 m and then 1 m steps beyond 2 m hid a long shot's band (1690 at 46.5 deg scores from 5 m on)
    far = [d for d in reach.DISTANCES_M if d >= 1.0]
    assert np.allclose(np.diff(far), 0.25) and far[-1] == 6.0


def test_drag_is_tuned_out_not_scatter():
    # 1690 at its modelled hood, 4.5 m from the hub, no field: some speed goes in at each drag the pack allows
    # (0.4 and 0.6), but not the same one. A team tunes its speed on real FUEL, so that is robust.
    c = concept("ref_1690", lambda line: not line.startswith("CX exit") or "hood_46.5" in line)
    mark = markers.load(GAME)["red_hub"]
    pc, err = piece(GAME, "fuel"), reach.scatter(GAME)
    ex = next(iter(c.settings.values()))
    _, p, d, a = reach._releases(ex, mark, 180, 4.5)
    grid = np.arange(reach.SPEED_MIN, err["top"] + 1e-9, reach.SPEED_STEP)
    low = reach._survives(None, pc, mark, p, d, a, grid, err, pc.cd[0])
    high = reach._survives(None, pc, mark, p, d, a, grid, err, pc.cd[2])
    assert low.any() and high.any() and not (low & high).any()


@pytest.fixture(scope="module")
def mesh():
    from cortex.concept import field
    return field.load(GAME)[0]


@pytest.fixture(scope="module")
def hub():
    return markers.load(GAME)["red_hub"]


@pytest.mark.slow
def test_1678_scores_robustly(mesh, hub):
    # drum 3.63 in, 4 X60 18T:24T, fixed 72.6 deg exit from 20.1 in up, 3 lanes, fires over its back
    firm, line, top = reach.describe(reach.search(concept("ref_1678"), mesh, hub, GAME), "red_hub")
    assert firm and top[0] < 70 * 0.0254, line          # robust from 59 in (the bumpers stop it closer)


@pytest.mark.slow
def test_1690_scores_robustly_with_its_hood_turning(mesh, hub):
    # turret, 4 in flywheel, 2 X60 28T:42T; the hood turns on the flywheel axle (annular side plates). At the one
    # angle the CAD shows (46.5 deg) it only goes in from 5 m and never robustly; turned up to 76.5 deg it does
    only = concept("ref_1690", lambda line: not line.startswith("CX exit") or "hood_46.5" in line)
    firm, _, _ = reach.describe(reach.search(only, mesh, hub, GAME), "red_hub")
    assert not firm
    firm, line, top = reach.describe(reach.search(concept("ref_1690"), mesh, hub, GAME), "red_hub")
    assert firm and top[3] != "hood_46.5", line


@pytest.mark.slow
def test_four_lanes_miss_on_their_outer_lanes(mesh, hub):
    # the calibrated concept (axle 18.8 in, 4 X60 1.333:1, X60 3:1 floor, feeder meeting the shooter) with 4 lanes is
    # robust with its middle lanes; its outer lanes, 8.9 in off centre on a 41.7 in opening, are what fail
    c = concept("archetypes_calibrated_4lane")
    assert not reach.describe(reach.search(c, mesh, hub, GAME), "red_hub")[0]
    mid = concept("archetypes_calibrated_4lane", lambda line: not line.startswith("CX exit") or " lane:2 " in line
                  or " lane:3 " in line)
    assert reach.describe(reach.search(mid, mesh, hub, GAME), "red_hub")[0]


@pytest.mark.slow
def test_the_calibrated_concept_scores_robustly_with_three_lanes(mesh, hub):
    # 3 lanes (1678's), 5.9 in apart: the default since 2026-12-05. Robust 59 to 98 in, best at hood_75
    firm, line, top = reach.describe(reach.search(concept("archetypes_calibrated"), mesh, hub, GAME), "red_hub")
    assert firm and top[0] < 70 * 0.0254, line


def test_the_calibrated_concept_meets_itself():
    lines = (DATA / "archetypes_calibrated_cx.txt").read_text(encoding="utf-8").splitlines()
    assert sum(" OK" in line for line in lines if line.startswith("CX handoff")) == 2
    assert any("gap_in:0 " in line and "turn_deg:39 " in line for line in lines if "hopper.handoff_out" in line)
    env = next(line for line in lines if line.startswith("CX envelope"))
    assert "height_in:25.3172" in env
    assert {line.split()[2] for line in lines if line.startswith("CX exit")} == {"lane:1", "lane:2", "lane:3"}
    assert any("holds:23 " in line for line in lines if line.startswith("CX arch hopper"))
