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
    fam = search.Chain("P", search.Frame(), search.Rules(), 0.0, 0.0)
    out = search.run(fam, [g], {"shelf": prof}, top=1)
    assert out.results and out.results[0].margins["field_in"] >= 0


def test_the_piece_leaves_downward():
    assert search.down(80) == pytest.approx(-100) and search.down(-35) == pytest.approx(-35)


def test_a_chain_is_named_by_what_it_is():
    assert search.describe("S-P") == "an elevator with an arm"
    assert search.describe("P-S-P") == "a pivot with a telescope and a wrist"
    assert search.describe("P-P-P") == "an arm with an elbow and a wrist"
    assert search.describe("S-F") == "an elevator with a fixed effector"
    assert [search.shape_of(a) for a in ("arm", "elevator", "elevator_arm")] == ["P", "S-F", "S-P"]
    assert [j.name for j in search.parts("P-S-P")] == ["arm", "telescope", "wrist"]
    for bad in ("S", "S-S-P", "P-P-P-P", "F-P", "fourbar", "P-F"):              # P-F: a chain with no grid
        with pytest.raises(ValueError):
            search.shape_of(bad)


def test_a_chain_at_its_values_puts_the_held_end_where_the_closed_form_says():
    # an elevator straight up with an arm on its carriage, by hand: base 4 in up, 2 stages and half a 13.5 in carriage
    ch = search.Chain("S-P", search.Frame(), search.Rules())
    P = {k: np.array([v]) for k, v in {"elevator.x": 3.0, "arm.dx": 5.5, "arm.dz": 7.0, "arm.length": 18.0,
                                         "pd": 30.0}.items()}
    pose = ch.fk(P, {"elevator": np.array([10.0]), "arm": np.array([-30.0])})
    pivot = np.array([3.0 + 1.0 + 5.5, 4.0 + 2.0 + 6.75 + 10.0 + 7.0])
    assert pose.tip[0] == pytest.approx(pivot + 18.0 * np.array([np.cos(np.radians(-30)), np.sin(np.radians(-30))]))
    assert ch.travel(ch.parts[0], P) == pytest.approx(2 * min(37 - 1 - 13.5, 37 - 1 - 6))
    # a telescope turns with its pivot: at 0 deg it runs forward, its carriage below its axis
    tel = search.Chain("P-S-P", search.Frame(), search.Rules())
    P = {k: np.array([v]) for k, v in {"arm.x": 0.0, "arm.z": 10.0, "telescope.tube": 26.0, "wrist.dx": 0.0,
                                         "wrist.length": 10.0, "pd": 0.0}.items()}
    pose = tel.fk(P, {"arm": np.array([0.0]), "telescope": np.array([5.0]), "wrist": np.array([0.0])})
    assert pose.tip[0] == pytest.approx([search.TELE_AT + 2 + 4 + 5 + 10, 10.0 - 1.0])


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


@pytest.fixture(scope="module")
def elevator_arm(places):
    gs, prof = places
    return search.search(GAME, gs, prof, ["elevator_arm"], frame=search.Frame(), tilts=(0.0,))   # B7's numbers


def test_an_elevator_with_an_arm_places_on_l2_l3_and_l4(places, elevator_arm):
    gs, prof = places
    outcomes, frame, rl = elevator_arm
    (out,) = outcomes
    assert out.results, out.why
    assert out.seconds < 15                                                  # seconds, not minutes
    fam = search.Chain("S-P", frame, rl)
    for res in out.results:
        check_result(res, gs, fam)
        assert max(v["elevator"] for v in res.poses.values()) <= fam.travel(fam.parts[0], res.sizes)
    # what the four-family search found before the chains (B7: the same best geometry and margin)
    best = out.results[0]
    assert list(best.sizes.values()) == [3, 5.5, 7, 18, 30] and best.score == pytest.approx(1.8, abs=0.05)
    assert [r.score for r in out.results] == sorted((r.score for r in out.results), reverse=True)
    # what /concept builds from: the keys a concept file sets over cxRigDefaults()
    keys = search.keys(out.results[0], frame, rl)
    for k in ('d.poses = ["stow", "reef_l2", "reef_l3", "reef_l4"];', "e.values = {", "e.tubeLen = 37 * inch;",
              "cxElevatorConn(e).carriage.p + w(", "arm.values = {", "arm.pieceDeg = ",
              'arm.exitPoses = ["reef_l2", "reef_l3", "reef_l4"];', "d.targets = {", "d.targetDeg = {",
              "d.standX = ", "d.heading = 180.0 * degree;"):
        assert k in keys, k
    text = "\n".join(search.lines(outcomes, gs, frame, rl))
    assert "S-P (an elevator with an arm): 6480 sizes" in text
    assert "concept keys for the best (S-P, an elevator with an arm)" in text


def test_the_simplest_shape_that_clears_the_minimum_ranks_first_and_the_richer_ones_say_what_they_add(places):
    # B8: margin alone put S-P-P (5.1 in) over S-P (1.8 in) on the reef; the fewest joints that clear MIN_MARGIN win.
    # C1G: that 5.1 in S-P-P must order its moves (the build can't), so S-P-P's best is now 4.5 in
    gs, prof = places
    outcomes, frame, rl = search.search(GAME, gs, prof, ["S-P-P", "S-P", "P"], frame=search.Frame(), tilts=(0.0,))
    order = search.ranked(outcomes)
    assert [r.family for r in order] == ["S-P", "S-P-P"]                    # P has no result
    sp, spp = order
    assert sp.score == pytest.approx(1.8, abs=0.05) and spp.score == pytest.approx(4.5, abs=0.05)
    assert not search.needs_order(sp) and not search.needs_order(spp)
    assert search.adds(spp, sp) == "a wrist adds 2.6 in of margin"
    text = "\n".join(search.lines(outcomes, gs, frame, rl))
    assert "  1. S-P (an elevator with an arm): 2 moving joints, margin 1.8 in" in text
    assert ("  2. S-P-P (an elevator with an arm and a wrist): 3 moving joints, margin 4.5 in: a wrist adds 2.6 in "
            "of margin") in text
    assert "concept keys for the best (S-P, an elevator with an arm)" in text
    data = {o["family"]: o for o in __import__("json").loads(search.as_json(outcomes, frame, rl))}
    assert (data["S-P"]["rank"], data["S-P-P"]["rank"], data["P"]["rank"]) == (1, 2, None)
    assert data["S-P-P"]["adds"] == "a wrist adds 2.6 in of margin" and data["S-P"]["moving_joints"] == 2


def test_under_the_minimum_a_simpler_shape_ranks_after_and_with_none_clearing_the_margin_decides():
    def res(shape, score):
        return search.Result(shape, {}, {}, {}, score, 0.0)
    out = [search.Outcome(s, [res(s, m)], 1, 0.0) for s, m in (("P", 0.5), ("S-P", 1.2), ("P-S-P", 4.0))]
    assert [r.family for r in search.ranked(out)] == ["S-P", "P-S-P", "P"]
    assert search.adds(search.ranked(out)[2], search.ranked(out)[0]) == "under the 1 in minimum"
    assert search.adds(res("P-S-P", 4.0), res("P", 1.5)) == "a telescope and a wrist add 2.5 in of margin"
    assert search.adds(res("P-P-P", 3.1), res("S-P", 3.0)) == "3 moving joints against 2: +0.1 in of margin"
    low = [search.Outcome(s, [res(s, m)], 1, 0.0) for s, m in (("P", 0.5), ("S-P-P", 0.8))]
    assert [r.family for r in search.ranked(low)] == ["S-P-P", "P"]


def test_a_frame_slide_is_swept_over_its_tilt(places):
    # B8: elevator.tilt in the grid (tilt 0 kept); S-P leans forward for more margin, and the keys set it
    gs, prof = places
    assert "elevator.tilt" not in search.Chain("S-P", search.Frame(), search.Rules(), tilts=(0.0,)).grid()
    ch = search.Chain("S-P", search.Frame(), search.Rules())
    assert sorted(set(ch.grid()["elevator.tilt"])) == sorted(search.TILTS) and 0.0 in search.TILTS
    assert "arm.tilt" not in search.Chain("P-S-P", search.Frame(), search.Rules()).grid()   # a telescope: no sweep
    (out,), frame, rl = search.search(GAME, gs, prof, ["S-P"], frame=search.Frame())
    best = out.results[0]
    assert best.score > 1.8 + 0.5 and best.sizes["elevator.tilt"] != 0
    for res in out.results:
        check_result(res, gs, search.Chain("S-P", frame, rl))
    assert f"e.tilt = {search._n(best.sizes['elevator.tilt'])} * degree;" in search.keys(best, frame, rl)
    # a forward lean brings an elevator with a fixed effector to L4 (1.4 in short upright); it then sticks out at stow
    l4 = [g for g in gs if g.name == "reef_l4"]
    (up,), _, _ = search.search(GAME, l4, prof, ["S-F"], frame=search.Frame(), tilts=(0.0,))
    (lean,), _, _ = search.search(GAME, l4, prof, ["S-F"], frame=search.Frame())
    assert "misses by 1.4 in" in up.why and "none stows" in lean.why, (up.why, lean.why)


def test_the_tilt_grid_is_15_deg_either_way_and_the_cli_takes_others(capsys):
    # C1F: S-F on L2 + L3 passed only leaning 25 deg forward, found from a scratch script; now `--tilts` sweeps it
    from cortex.concept.__main__ import main
    assert search.TILTS == (-15.0, -10.0, -5.0, 0.0, 5.0, 10.0, 15.0)
    argv = ["search", "--game", GAME, "--targets", "reef_l2,reef_l3", "--families", "S-F", "--profiles", str(SLICES)]
    assert main(argv + ["--tilts", "20,25"]) == 0
    out = capsys.readouterr().out
    assert "1. S-F (an elevator with a fixed effector): 1 moving joints, margin 1.0 in, elevator tilted 25 deg " \
        "forward" in out, out
    assert main(argv + ["--tilts", "0"]) == 1 and "elevator.tilt" not in capsys.readouterr().out
    assert main(argv + ["--tilts", "x"]) == 1 and "--tilts takes degrees" in capsys.readouterr().out


def test_a_negative_first_tilt_parses_as_a_value_not_an_option(capsys):
    # C1R: `--tilts -15,0` stopped with "expected one argument"; only `--tilts=-15,0` worked
    from cortex.concept.__main__ import _glued, main
    assert _glued(["search", "--tilts", "-15,0", "--top", "1"]) == ["search", "--tilts=-15,0", "--top", "1"]
    assert _glued(["search", "--tilts", "--top", "1"]) == ["search", "--tilts", "--top", "1"]   # left to argparse
    argv = ["search", "--game", GAME, "--targets", "reef_l2,reef_l3", "--families", "S-F", "--profiles", str(SLICES)]
    main(argv + ["--tilts", "-15,0"])
    out = capsys.readouterr().out
    assert "S-F (an elevator with a fixed effector)" in out and "--tilts takes degrees" not in out, out


def test_a_floor_pickup_is_driven_at_from_the_fields_centre(marks):
    # C1F: floor_coral errored "give --approach"; a piece on the carpet now gets one, straight out from the centre
    g = search.goal("floor_coral_pos_x_a", marks, GAME)
    assert g.bearing == pytest.approx([1.0, 0.0]) and g.floor
    b = search.goal("floor_coral_neg_x_b", marks, GAME).bearing
    assert b[0] < -0.9 and b[1] > 0.1                          # the blue end, out toward its +y side
    assert search.goal("floor_coral_pos_x_a", marks, GAME, bearing=180).bearing == pytest.approx([-1.0, 0.0])
    up = {"red_reef_f1_l1": marks["red_reef_f1_l1"] | {"use": "pickup", "position": np.array([0.0, 0.0, 1.0])}}
    with pytest.raises(ValueError, match="give --approach"):  # off the floor, nothing near: still asks
        search.goal("red_reef_f1_l1", up, GAME)


def test_the_keys_set_the_games_limits_not_the_librarys(elevator_arm):
    # B6: FeatureScript cannot read the rules, so the keys carry them; cxRigDefaults() has REEFSCAPE's 18 / 42 in
    (out,), frame, rl = elevator_arm
    reef = search.keys(out.results[0], frame, rl)
    assert "d.startMax = 42 * inch;" in reef and "d.extMax = 18 * inch;" in reef and "d.heightMax" not in reef
    rebuilt = search.rules("rebuilt_2026")                                   # 30 in start, 12 in out, 30 in roof
    assert (rebuilt.start, rebuilt.ext) != (42, 18)
    keys = search.keys(out.results[0], frame, rebuilt)
    for k in ("d.startMax = 30 * inch;", "d.extMax = 12 * inch;", "d.heightMax = 30 * inch;"):
        assert k in keys, k
    assert "42 * inch" not in keys and "d.extMax = 18" not in keys
    # the elevator's tubes follow the game's start height too (they were sized from the library's 42 in)
    assert f"e.tubeLen = {search._n(30 - search.BASE_Z - 1)} * inch;" in keys


def test_a_fixed_effector_cannot_meet_two_ways_in_and_says_a_wrist_would(places):
    gs, prof = places
    (out,), _, _ = search.search(GAME, gs, prof, ["elevator"], frame=search.Frame())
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


def test_an_arm_with_a_wrist_reaches_what_the_four_bar_did_and_says_when_a_parallelogram_would_do(places):
    # the old four-bar family placed on L2 and L3 (margin 5.0 in); an arm with a wrist reaches them too
    gs, prof = places
    two = [g for g in gs if g.name != "reef_l4"]
    (out,), frame, rl = search.search(GAME, two, prof, ["P-P"], frame=search.Frame(), top=3)
    assert out.results, out.why
    assert out.results[0].score >= 5.0
    for res in out.results:
        check_result(res, two, search.Chain("P-P", frame, rl))
    keys = search.keys(out.results[0], frame, rl)
    assert 'cxArmSpec("arm", "frame.mount", "robot"' in keys and "d.arms = [arm, wrist];" in keys
    assert 'cxArmSpec("wrist", "arm.tip", "arm.pivot", arm.pivot + vector(arm.length' in keys
    assert "wrist.pieceDeg = " in keys and 'wrist.exitPoses = ["reef_l2", "reef_l3"];' in keys
    notes = [n for r in out.results for n in r.notes]
    assert notes and all("parallelogram four-bar" in n for n in notes)


def test_an_elevator_on_a_pivot_is_found_with_no_class_of_its_own(places):
    gs, prof = places
    (out,), frame, rl = search.search(GAME, gs, prof, ["P-S-P"], frame=search.Frame())
    assert out.results, out.why
    assert out.seconds < 60
    fam = search.Chain("P-S-P", frame, rl)
    for res in out.results:
        check_result(res, gs, fam)
        assert max(v["telescope"] for v in res.poses.values()) <= fam.travel(fam.parts[1], res.sizes)
    keys = search.keys(out.results[0], frame, rl)
    for k in ('var telescope = cxElevatorSpec(', 'telescope.parentJoint = "arm.pivot";',
              "telescope.tilt = 90 * degree;",
              'cxArmSpec("wrist", "telescope.carriage", "telescope.lift", cxElevatorConn(telescope).carriage.p',
              "d.elevator = undefined;", "d.arms = [arm, telescope, wrist];", 'wrist.exitPoses = ["reef_l2", '):
        assert k in keys, k


def test_the_reach_bound_drops_only_what_cannot_reach(places):
    # every size with a result at a goal passes the bound (it is a bound, not a guess)
    gs, prof = places
    fam = search.Chain("S-P", search.Frame(), search.Rules())
    P = fam.grid()
    g = gs[0]
    x_min = prof[g.name].stand_min(fam.frame)
    ci, J = fam.candidates(P, g, x_min)
    ev = search.evaluate(fam, P, ci, J, g, prof[g.name], x_min)
    assert ev["ok"].any() and fam.reaches(P, g, x_min)[ci[ev["ok"]]].all()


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


def test_a_shape_whose_moves_must_be_ordered_ranks_after_one_that_needs_none():
    # C1G: C1R's P-P-P went 7.9 in below the floor moving all at once; the rig sweeps the joints together and has
    # no way to order them, so a shape that needs it ranks after those that don't (if they clear the minimum)
    def res(shape, score, order=False):
        w = [f"stow to reef_l2 with the joints together goes 7.9 in below the floor: {search.ORDER}"] if order else []
        return search.Result(shape, {}, {}, {}, score, 0.0, warnings=w)
    out = [search.Outcome(s, [res(s, m, o)], 1, 0.0)
           for s, m, o in (("P", 3.0, True), ("S-P", 1.8, False), ("P-P-P", 3.1, False), ("S-F", 0.5, False))]
    assert [r.family for r in search.ranked(out)] == ["S-P", "P-P-P", "P", "S-F"]
    assert search.needs_order(out[0].results[0]) and not search.needs_order(out[1].results[0])


def test_the_moves_are_checked_as_the_build_sweeps_them_and_ordered_ones_go_last(places):
    # stow to each pose, then each pose to the next and back (cxMoves), joints together: on the reef the third S-P
    # geometry swings its 24 in arm past the extension limit on the way; it is listed after the two that don't
    gs, prof = places
    (o,), _, _ = search.search(GAME, gs, prof, ["S-P"], frame=search.Frame(), tilts=(0.0,))
    flags = [search.needs_order(r) for r in o.results]
    assert flags == [False, False, True], [r.warnings for r in o.results]
    w = o.results[2].warnings
    assert "reef_l3 to reef_l4 with the joints together reaches 23.0 in past the frame (limit 18): order the moves" \
        in w, w
