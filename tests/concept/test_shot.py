"""The shooter search (cortex.concept.shot): its exits are the block's, and its ranking. The sweep itself flies
through flight.reach (tested there); these run without the field."""
import pytest
from cortex.concept import cx, shot

# the FeatureScript's own exit for one block (rebuilt_2026, 4 lanes, axle -8, 0, 12 in, 2 in wheel, hood 78), standing
# at -6.05, 0 heading 0: geometry the mirror must match, not a result (any build's exit line would do)
BUILT = "CX exit lane:1 p:-6.2961,-0.2252,0.3918 d:0.2079,0,0.9781 speed:9.75 setting:hood_78"
HOOD_TOP_IN = (18.163, 19.3374)     # its CX arch shooter hood_top_in over hood 60..82


def test_the_exit_and_hood_top_are_the_blocks():
    (x, z), (dx, dz) = shot.exit_at((-8, 12), 5.91, 2, 78)
    assert (x, z) == pytest.approx(((-6.2961 + 6.05) / 0.0254, 0.3918 / 0.0254), abs=0.005)
    assert (dx, dz) == pytest.approx((0.2079, 0.9781), abs=1e-4)
    assert (shot.hood_top(12, 5.91, 2, 82), shot.hood_top(12, 5.91, 2, 60)) == pytest.approx(HOOD_TOP_IN, abs=1e-3)


def test_the_lines_fly_the_outer_lanes_a_piece_apart():
    c = cx.parse(shot.lines(-8, 12, 5.91, 2, [78], 22, lanes=4))
    ex = c.settings["hood_78"]
    assert ex.lanes == [1, 4]
    assert ex.local_p[:, 1] / 0.0254 == pytest.approx([-8.865, 8.865], abs=0.005)
    assert ex.local_p[0] == pytest.approx([-6.2961 + 6.05, -0.2252, 0.3918], abs=1e-3)   # the built lane 1
    assert c.box[5] == pytest.approx(22 * 0.0254)


def cell(z, deg, goes_in):
    c = shot.Cell(z, deg, goes_in={d: (w, v) for d, w, v in goes_in})
    if goes_in:
        d, w, v = max(goes_in, key=lambda r: r[1])
        c.window, c.best = w, (d, v)
    return c


CELLS = [cell(10, 76, [(59, 5, 7.0), (69, 3, 7.0)]), cell(12, 78, [(59, 5, 7.0), (69, 4, 7.0), (79, 2, 7.25)]),
         cell(12, 64, [(150, 1, 9.0), (180, 1, 9.5)]), cell(12, 90, []), cell(14, 70, [(59, 2, 7.0)])]


def test_a_fixed_hood_is_ranked_flattest_of_those_near_the_most_distances_then_by_distances():
    # 78 deg goes in from 3 distances, 76 and 64 from 2 (half or more): 76 tops out lowest, 64 (9 m/s) highest;
    # 70 deg (1 distance) is under half and follows
    assert [(c.axle_z, c.deg) for c in shot.fixed(CELLS, 4)] == [(10, 76), (12, 78), (12, 64), (14, 70)]


def test_the_shooter_search_prefers_the_flatter_of_two_shots_that_both_score():
    # C1G: C1R's D took 82 deg (20 distances, best shot 10.75 m/s, about 19 ft up) over 76 deg (13 distances, 9 m/s)
    lob = cell(34, 82, [(137.8 + 9.8 * k, 16 if k == 0 else 3, 10.75) for k in range(20)])
    flat = cell(22, 76, [(137.8 + 9.8 * k, 15 if k == 0 else 3, 9.0) for k in range(13)])
    rare = cell(20, 50, [(206.7, 1, 8.25)])                   # flatter still, but from one distance
    assert shot.apex_in(lob) / 12 == pytest.approx(21.7, abs=0.1)       # 18.9 ft above a 34 in axle
    assert shot.apex_in(flat) / 12 == pytest.approx(14.6, abs=0.1)
    assert [c.deg for c in shot.fixed([lob, rare, flat])] == [76, 82, 50]


def test_an_adjustable_hood_covers_the_most_distances_within_its_span():
    best = shot.adjustable(CELLS, span=20)[0]
    assert (best["axle_z"], best["lo"], best["hi"]) == (12, 64, 78)
    assert sorted(best["distances"]) == [59, 69, 79, 150, 180]


def test_the_keys_carry_the_fastest_release_plus_the_air_margin():
    c = CELLS[1]
    rng = shot.adjustable(CELLS, span=20)[0]
    fixed = shot.keys(c, 2, -8)
    assert "d.hoodMin = 78 * degree;" in fixed and fixed[-1].startswith("d.speed = 8.7;")       # 7.25 x 1.2
    ranged = shot.keys(c, 2, -8, rng)
    assert "d.hoodMin = 64 * degree;" in ranged and "d.hoodStep = 2 * degree;" in ranged
    assert ranged[-1].startswith("d.speed = 11.4;")                                            # 9.5 x 1.2


def test_lanes_side_by_side_are_aimed_by_their_middle():
    # reach used to put lane 1 on the target's line: a 4-lane drum's lane 4 landed 17.7 in off the hub's centre
    import numpy as np
    from cortex.concept.flight import reach
    ex = cx.parse(shot.lines(-8, 12, 5.91, 2, [78], 22, lanes=4)).settings["hood_78"]
    mark = {"position": np.array([0.0, 0.0, 1.8])}
    where, p, d, _, _ = reach._releases(ex, mark, 0.0, 1.5)
    assert where[1] == pytest.approx(0.0, abs=1e-9)                          # straddling the target's line
    assert p[:, 1] == pytest.approx([-8.866 * 0.0254, 8.866 * 0.0254], abs=1e-3)
    assert -p[:, 0].mean() == pytest.approx(1.5)                             # the middle 1.5 m short


def test_a_rings_size_is_its_outside_diameter():
    from cortex.concept.flight.fly import piece
    assert shot.diameter_in(piece("crescendo_2024", "note")) == pytest.approx(14.0, abs=0.1)
    assert shot.diameter_in(piece("rebuilt_2026", "fuel")) == pytest.approx(5.91, abs=0.05)


# the FeatureScript's roller box (crescendo_2024, 1 lane, 14 in NOTE 2 in thick, pivot -6, 0, 10 in, 2 in rollers,
# reach 7, box at 135 deg, out the back): its exit connector and its CX arch shooter hood_top_in over 120..150
ROLLER_EXIT_IN = (-13.0711, 17.0711)
ROLLER_TOP_IN = (19.4167, 21.2103)


def test_a_roller_box_exits_along_its_angle_through_its_pivot():
    (x, z), (dx, dz) = shot.exit_at((-6, 10), 14, 2, 135, "rollers", 7)
    assert (x, z) == pytest.approx(ROLLER_EXIT_IN, abs=1e-3)
    assert (dx, dz) == pytest.approx((-0.7071, 0.7071), abs=1e-4)          # past 90 deg: out the back
    # the rollers squeeze the ring's thickness
    tops = [shot.roller_span(10, 2, 2, a, 7)[1] for a in range(120, 151, 5)]
    assert (min(tops), max(tops)) == pytest.approx(ROLLER_TOP_IN, abs=1e-3)


def test_the_roller_keys_name_the_kind():
    c = cell(10, 135, [(60, 3, 9.0)])
    ks = shot.keys(c, 2, -6, kind="rollers", reach_in=7)
    assert 'd.shooter = "rollers";' in ks[-2] and ks[-1] == "d.rollerReach = 7 * inch;"
    assert not any("rollers" in k for k in shot.keys(c, 2, -6))
