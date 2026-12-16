"""The geometry search (cortex.concept.search) and capability's "how far short". The field slices are recorded in
`data/search_slices.json` (reef L1 to L4 and the coral station, red face 1, from the pack's mesh with
`search --record`), so these run without the mesh; a box wall checks the slicing itself."""
from pathlib import Path

import numpy as np
import pytest
from cortex.concept import capability, search
from cortex.concept.field import markers
from cortex.concept.flight import reach

GAME = "reefscape_2025"
DATA = Path(__file__).parent / "data"
SLICES = DATA / "search_slices.json"
PLACES = ["reef_l2", "reef_l3", "reef_l4"]


@pytest.fixture(scope="module")
def marks():
    return markers.load(GAME)


@pytest.fixture(scope="module")
def recorded():
    return search.recorded(SLICES)


def slices(gs, recorded):
    for g in gs:
        g.bearing = np.array(recorded[g.name][1])
    return {g.name: recorded[g.name][0] for g in gs}


@pytest.fixture(scope="module")
def places(marks, recorded):
    gs = search.goals(GAME, marks, PLACES)
    return gs, slices(gs, recorded)


def test_the_rules_come_from_the_pack():
    r = search.rules(GAME)
    assert (r.start, r.ext, r.overhang, r.height) == (pytest.approx(42), pytest.approx(18), 0, None)
    assert search.rules("crescendo_2024").height == pytest.approx(48)        # a game with an in-match height


def test_goals_are_the_capability_columns_of_the_main_piece(marks):
    assert [g.name for g in search.goals(GAME, marks)] == ["reef_l4", "reef_l3", "reef_l2", "reef_l1"]
    with pytest.raises(ValueError, match="no column or marker"):
        search.goals(GAME, marks, ["nowhere"])


def test_a_target_entered_straight_down_borrows_the_approach_of_the_peg_below(marks):
    l4, l3, l1 = search.goals(GAME, marks, ["reef_l4", "reef_l3", "reef_l1"])
    assert l3.bearing == pytest.approx([-1, 0], abs=0.01)                    # along the peg's entry, into the reef
    assert l4.bearing == pytest.approx(l3.bearing, abs=0.01)
    assert l1.bearing == pytest.approx([-1, 0], abs=0.01)                    # the trough: the L2 peg 9 in away
    assert l3.deg == pytest.approx(-35, abs=0.5) and l4.deg == pytest.approx(-90, abs=0.5)
    assert l1.deg is None                                                    # a point: set down any way
    assert l4.base is not None


def test_a_peg_is_aimed_above_its_tip_so_the_piece_drops_on(marks):
    # capability's flight needs the held end to cross the tip's plane: a search result at the tip (0.01 in) missed L4
    from cortex.concept.flight.fly import PEG_CLEAR_M
    l4, l3 = search.goals(GAME, marks, ["reef_l4", "reef_l3"])
    tip4 = marks["red_reef_f1_a_l4"]["position"][2] / 0.0254
    assert (l4.z_lo, l4.z_hi) == pytest.approx((tip4 + PEG_CLEAR_M[0] / 0.0254, tip4 + PEG_CLEAR_M[1] / 0.0254))
    tip3 = marks["red_reef_f1_a_l3"]["position"][2] / 0.0254
    assert tip3 < l3.z_lo < l3.z_hi < tip4                                   # 35 deg down: a little above its tip


def test_a_pickup_opening_is_driven_to_against_its_entry_and_the_piece_falls_into_the_mouth(marks):
    (st,) = search.goals(GAME, marks, ["coral_station"])
    entry = marks["coral_station_pos_x_pos_y"]["entry"]
    assert st.bearing == pytest.approx(-entry[:2] / np.hypot(*entry[:2]))
    drop, tol = capability.PICKUP_DROP_M / 0.0254, capability.PICKUP_TOL_M / 0.0254
    zs = marks["coral_station_pos_x_pos_y"]["outline"][:, 2] / 0.0254
    assert (st.z_lo, st.z_hi, st.u_lo, st.u_hi) == pytest.approx((zs.min() - drop, zs.max(), -drop, tol))


def test_the_reef_stops_the_bumpers_about_three_inches_ahead_of_the_l2_peg(places):
    gs, prof = places
    # the base wall's face is the first field the frame meets: 13 in frame + 3.25 in bumper + the wall ~3 in out
    x_min = prof["reef_l2"].stand_min(search.Frame())
    assert x_min - search.Frame().front == pytest.approx(3.5, abs=1.0)
    # what the piece slides on is not in its way: the peg's own cells are left out round its tip
    assert prof["reef_l2"].clearance(search.NARROW, 0.0, gs[0].z) > 1.0


def test_a_box_wall_is_sliced_where_it_stands():
    from test_field import boxes
    # a wall 0.3 m deep and 0.5 m tall whose near face is at x = 0; a goal 0.6 m up over the face, driven in along +x
    wall = boxes(((0.0, -1.0, 0.0), (0.3, 1.0, 0.5)))
    g = search.Goal("shelf", "shelf", "target", "point", "ball", np.array([0.0, 0.0, 0.6]), np.array([1.0, 0.0]),
                    23.0, 25.0)
    prof = search.profile(wall, g, search.Frame())
    assert prof.stand_min(search.Frame()) == pytest.approx(search.Frame().front + 0.5, abs=0.6)
    assert prof.clearance(search.WIDE, -10.0, 10.0) == pytest.approx(9.5, abs=0.6)   # 10 in short of the face
    assert prof.clearance(search.WIDE, 5.0, 30.0) > 9.0                                # over its top (19.7 in)
    # an arm over the wall to the goal never touches it
    fam = search.Arm(search.Frame(), search.Rules(), 0.0, 0.0)
    out = search.run(fam, [g], {"shelf": prof}, top=1)
    assert out.results and out.results[0].margins["field_in"] >= 0


def test_the_piece_leaves_downward_and_a_parallelogram_keeps_its_coupler_square():
    assert search.down(80) == pytest.approx(-100) and search.down(-35) == pytest.approx(-35)
    P = {k: np.array([v]) for k, v in dict(ax=0.0, az=30.0, a=20.0, d=0.0, g=4.0, e=8.0, pd=0.0).items()}
    _, _, psi, _ = search.FourBar.solve(P, np.array([[-60.0, 0.0, 45.0, 120.0]]))
    assert psi == pytest.approx(90.0)
    P["d"] = np.array([1.0])                                                 # the rocker an inch longer: it tilts
    _, _, psi, _ = search.FourBar.solve(P, np.array([[-30.0, 60.0]]))
    assert np.isfinite(psi).all() and abs(psi[0, 0] - psi[0, 1]) > 2


def check_result(res, gs, fam):
    """A result's poses put the held end on each goal with its way, and its margins hold."""
    for g in gs:
        v = res.poses[g.name]
        P = {k: np.array([x]) for k, x in res.sizes.items()}
        pose = fam.fk(P, {j: np.array([v[j]]) for j in fam.joints})
        assert pose.tip[0] == pytest.approx([v["x_t"], g.z], abs=search.Z_TOL + 1e-6)
        assert abs((pose.way[0] - g.deg + 180) % 360 - 180) <= search.DEG_TOL + 1e-6
        assert v["x_t"] >= search.Frame().front                              # the bumpers stay out of the reef
    m = res.margins
    assert min(m["stow_in"], m["stow_overhang_in"], m["field_in"], m["bumper_in"], m["extension_in"]) >= 0


def test_an_elevator_with_an_arm_places_on_l2_l3_and_l4(places):
    gs, prof = places
    outcomes, frame, rl = search.search(GAME, gs, prof, ["elevator_arm"], frame=search.Frame())
    (out,) = outcomes
    assert out.results, out.why
    assert out.seconds < 15                                                  # seconds, not minutes
    fam = search.Elevator(frame, rl)
    for res in out.results:
        check_result(res, gs, fam)
        assert max(v["h"] for v in res.poses.values()) <= fam.travel
    assert [r.score for r in out.results] == sorted((r.score for r in out.results), reverse=True)
    # what /concept builds from: the keys a concept file sets over cxRigDefaults()
    keys = search.keys(out.results[0], frame)
    for k in ('d.poses = ["stow", "reef_l2", "reef_l3", "reef_l4"];', "e.values = {", "e.tubeLen = 37 * inch;",
              "cxElevatorConn(e).carriage.p + w(", "arm.values = {", "arm.pieceDeg = ",
              'arm.exitPoses = ["reef_l2", "reef_l3", "reef_l4"];', "d.targets = {", "d.targetDeg = {",
              "d.standX = ", "d.heading = 180.0 * degree;"):
        assert k in keys, k
    text = "\n".join(search.lines(outcomes, gs, frame, rl))
    assert "elevator_arm: 6480 sizes" in text and "concept keys for the best (elevator_arm)" in text


def test_a_fixed_effector_cannot_meet_two_ways_in_and_says_a_wrist_would(places):
    gs, prof = places
    outcomes, _, _ = search.search(GAME, gs, prof, ["elevator", "fourbar"], frame=search.Frame())
    for out in outcomes:
        assert not out.results and "wrist" in out.why, out.why


def test_a_fixed_effector_meets_one_way_in_but_sticks_out_at_the_start(places):
    gs, prof = places
    two = [g for g in gs if g.name != "reef_l4"]
    (out,), _, _ = search.search(GAME, two, prof, ["elevator"], frame=search.Frame())
    # the rig example's own warning: an effector fixed at the L2/L3 angle sticks out past the frame at the start
    assert not out.results and "past the perimeter" in out.why, out.why


def test_a_single_arm_says_how_far_it_misses(places):
    gs, prof = places
    (out,), _, _ = search.search(GAME, gs, prof, ["arm"], frame=search.Frame())
    assert not out.results and "misses by" in out.why, out.why


def test_a_four_bar_maps_onto_a_crank_and_an_effector_wrist(places):
    gs, prof = places
    two = [g for g in gs if g.name != "reef_l4"]
    (out,), frame, rl = search.search(GAME, two, prof, ["fourbar"], frame=search.Frame(), top=1)
    assert out.results, out.why
    check_result(out.results[0], two, search.FourBar(frame, rl))
    keys = search.keys(out.results[0], frame)
    assert 'cxArmSpec("crank", "frame.mount", "robot"' in keys and "d.arms = [crank, eff];" in keys
    assert "rocker pivot" in keys


def test_capability_says_how_far_short_a_blocked_robot_is(monkeypatch):
    # touching while the robot's centre is past x = -3.3 m: from -3.0 m on bearing 0 it clears 0.3 m back
    monkeypatch.setattr(reach, "touches", lambda field, concept, where, *a, **k: where[0] > -3.3)
    pc = type("P", (), {"radius": 0.05})()
    found = {"blocked": [(0.4, (-3.0, 0.0, 0.0), "nominal", 0.0, 0.0)], "piece": pc}
    assert reach.in_the_way(None, None, found, {}) == pytest.approx(0.3048, abs=1e-6)   # 12 in, a step at a time
    monkeypatch.setattr(reach, "touches", lambda *a, **k: True)
    assert reach.in_the_way(None, None, found, {}) == np.inf
    assert reach.in_the_way(None, None, {"blocked": [], "piece": pc}, {}) is None
    why = np.array([5, 900, 3, 0])
    assert "it is 12 in short" in capability.miss_reason(why, 2, 12.0)
    assert "more than 24 in short" in capability.miss_reason(why, 2, np.inf)
    assert capability.miss_reason(why, 2) == "the robot or the field is in the way where it would score"
