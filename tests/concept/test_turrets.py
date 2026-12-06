"""Phase B part 2b: two turret robots under the TRENCH. featurescript/concepts/turrets.fs, posted from Part Studios 4
(spindexer, turret in the middle) and 5 (floor rollers and a cross belt to a back-left corner turret) of "Cortex
Concept Spike C0" as tests/concept/data/turret_*_cx.txt. The archetypes' own numbers are bench cases in
archetypes.fs."""
import re
from pathlib import Path

import numpy as np
import pytest
from cortex.concept import cx, pack
from cortex.concept.field import markers
from cortex.concept.flight import reach
from cortex.concept.rate import budget, tests
from cortex.concept.rate.budget import Budget

GAME = "rebuilt_2026"
DATA = Path(__file__).parent / "data"
NAMES = ["turret_spindexer", "turret_corner"]


def text(name):
    return (DATA / f"{name}_cx.txt").read_text(encoding="utf-8")


def fields(lines, head):
    return dict(re.findall(r"(\w+):(\S+)", next(x for x in lines.splitlines() if x.startswith(head + " "))))


@pytest.mark.parametrize("name", NAMES)
def test_the_turret_robots_hand_off_and_fit_under_the_trench_stowed(name):
    t = text(name)
    assert all(x.endswith(" OK") for x in t.splitlines() if x.startswith("CX handoff "))
    assert all(x.endswith(" OK") for x in t.splitlines() if x.startswith("CX check "))
    stowed = float(fields(t, "CX arch shooter")["hood_top_in"].split("..")[0])
    clearance = pack.load(GAME, "field/field.yaml")["dimensions"]["trench_clearance"]["value"]["height"]
    assert stowed == pytest.approx(21.3457, abs=1e-4) and stowed < clearance - 0.8
    # nothing past the frame where it stands (the spindexer's X44 stuck 0.17 in out until R went to 10.75 in)
    if name == "turret_spindexer":
        assert fields(t, "CX envelope")["side_past_frame_in"] == "0"


def test_the_turret_line_is_read():
    c = cx.parse(text("turret_spindexer"))
    assert c.turret == {"axis": (0.0, 0.0), "yaw": -70.15, "travel": (-200.0, 200.0)}
    corner = cx.parse(text("turret_corner")).turret
    assert corner["axis"] == pytest.approx((-7.5 * 0.0254, 7.5 * 0.0254))


def test_a_turret_aims_and_the_body_keeps_its_heading():
    # aimed from any bearing, the body stays at its posted heading (0) and its centre where the axis puts it;
    # every exit stays the same distance from the axis (it turned about it)
    c = cx.parse(text("turret_corner"))
    mark = markers.load(GAME)["red_hub"]
    ex = c.settings["hood_60"]
    tur = reach.turret_of(c)
    for bearing in (0, 90, 200):
        where, p, _, _, turn = reach._releases(ex, mark, bearing, 3.0, turret=tur)
        assert where[2] == 0
        axis = np.array(where[:2]) + tur[0]
        r0 = np.hypot(*(ex.local_p[0, :2] - tur[0]))
        assert np.hypot(*(p[0, :2] - axis)) == pytest.approx(r0, abs=1e-9)
        assert reach.within_travel(c, turn)


def test_travel_limits_the_aim():
    c = cx.parse(text("turret_spindexer"))
    c.turret["travel"] = (-90.0, 90.0)
    assert reach.within_travel(c, 0) and not reach.within_travel(c, 180)   # posted -70: 110 is out, -70 in


@pytest.mark.parametrize("name, limit, holds", [("turret_spindexer", "spindexer drum", 13),
                                                ("turret_corner", "feeder", 14)])
def test_the_rate_budget_reads_the_new_stages(name, limit, holds):
    from cortex.concept.flight.fly import piece
    c = cx.parse(text(name))
    n = Budget(c, GAME, piece(GAME, "fuel"), "red_hub").numbers(6.7)
    assert n["binding"] == limit and n["holds"] == holds
    assert ("hopper", "cross") in budget.slots(c) or ("spindexer", "drum") in budget.slots(c)


@pytest.mark.slow
@pytest.mark.parametrize("name", NAMES)
def test_the_turret_robots_score_robustly_from_the_trench(name):
    from cortex.concept import field
    marks = markers.load(GAME)
    found = tests.place_search(cx.parse(text(name)), field.load(GAME)[0], marks["red_hub"], marks["red_trench"], GAME)
    assert reach.describe(found, "red_hub")[0]
    assert all(h[2][2] == 0 for h in found["robust"])   # the body faces along the TRENCH; the turret aims
