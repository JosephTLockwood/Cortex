"""cortex.calc.fourbar: closed-form cases, worked by hand in the comments."""

import math

import pytest

from cortex.calc import motors
from cortex.calc.fourbar import fourbar, solve_pose
from cortex.calc.source import CalcError

IN = 25.4
LB = 0.45359237


def parallelogram(**kw):
    """Crank = rocker = 8 in, coupler = ground = 4 in, the frame pivots one above the other:
    the coupler stays vertical and every point on it moves like the crank tip."""
    args = dict(
        crank="8 in",
        coupler="4 in",
        rocker="8 in",
        ground=("0 in", "-4 in"),
        crank_pivot=("10 in", "12 in"),
        stow_angle="80 deg",
        deploy_angle="-30 deg",
        crank_mass="0 lb",
        coupler_mass="0 lb",
        rocker_mass="0 lb",
        roller_mass="0 lb",
    )
    args.update(kw)
    return fourbar(**args)


def test_345_triangle_closes_on_both_branches():
    # O2 (0,0), O4 (4,0), crank 3 at 90 deg puts A at (0,3), 5 from O4. Coupler 3, rocker 4:
    # a 3-4-5 triangle with the right angle at B. From A the line to O4 runs (0.8,-0.6); the
    # circles meet 1.8 along it and 2.4 off it: B = (2.88, 3.84) on the left, (0, 0) on the right.
    left = solve_pose((0, 0), (4, 0), 3, 3, 4, (0, 0), math.pi / 2, 1)
    right = solve_pose((0, 0), (4, 0), 3, 3, 4, (0, 0), math.pi / 2, -1)
    assert pytest.approx((2.88, 3.84)) == left.B
    assert pytest.approx((0.0, 0.0), abs=1e-9) == right.B
    assert math.degrees(left.transmission) == pytest.approx(90.0)


def test_parallelogram_coupler_stays_level():
    r = parallelogram()
    for p in r.poses:
        assert p.coupler_angle == pytest.approx(-math.pi / 2)
    assert r.coupler_turn_deg == pytest.approx(0.0, abs=1e-9)


def test_roller_at_a_follows_the_crank_tip_and_reaches_past_the_frame():
    # roller on joint A: x = 10 + 8 cos(theta). Deployed at -30 deg: 10 + 6.928 = 16.928 in; a
    # 2 in roller's front is 17.928 in, the frame front is 13 in: 4.928 in out. Stowed at 80 deg:
    # x = 10 + 8 cos 80 = 11.389, front 12.389 in, 0.611 in inside the frame. (Not 90 deg: with the
    # crank straight up and the rocker straight down the two circles just touch, the linkage's
    # dead point, so the helper stows at 80.)
    r = parallelogram(frame_front="13 in")
    assert r.deployed_extension_mm / IN == pytest.approx(
        10 + 8 * math.cos(math.radians(-30)) + 1 - 13
    )
    assert r.stow_extension_mm / IN == pytest.approx(10 + 8 * math.cos(math.radians(80)) + 1 - 13)
    # the tip is furthest forward when the crank is level (0 deg), 18 in + 1 - 13 = 6 in; deployed
    # at -30 it has come back in a little
    assert r.max_extension_mm / IN == pytest.approx(6.0, abs=0.01)
    assert r.max_extension_mm > r.deployed_extension_mm
    # z: pivot 12 in up, A at 12 + 8 sin(-30) = 8 in; underside 1 in lower
    assert r.lowest_roller_mm / IN == pytest.approx(7.0)


def test_roller_offset_on_the_coupler_uses_the_coupler_frame():
    # coupler points down (-90 deg): its u axis is down, its v (left of A -> B) is +x. A roller
    # at u = 4 in, v = 1 in sits at A + (1, -4) in.
    r = parallelogram(roller_at=("4 in", "1 in"), stow_angle="0 deg", deploy_angle="30 deg")
    p = r.poses[0]
    assert p.roller[0] / IN == pytest.approx(10 + 8 + 1)
    assert p.roller[1] / IN == pytest.approx(12 - 4)


def test_holding_torque_of_a_parallelogram_by_hand():
    # With the coupler level every point on it rises as the crank tip: a mass m on it needs
    # m g a cos(theta); a link's own mass sits at its middle: m g (a/2) cos(theta). Here
    # crank 1 lb, coupler 2 lb, rocker 1 lb, roller 3 lb, a = c = 8 in:
    # tau = g cos(theta) a (1/2 + 2 + 3) + g cos(theta) c (1/2) -> g cos(theta) a (6) in kg m.
    r = parallelogram(
        crank_mass="1 lb", coupler_mass="2 lb", rocker_mass="1 lb", roller_mass="3 lb"
    )
    k = 9.80665 * 0.2032 * 6 * LB
    for p, t in zip(r.poses, r.holding, strict=True):
        assert t == pytest.approx(k * math.cos(p.crank_angle), rel=1e-6, abs=1e-6)
    # the crank is level near 0 deg, where gravity's arm is longest
    assert r.peak_holding_nm == pytest.approx(k, rel=1e-3)
    assert abs(r.peak_holding_at_deg) < 5


def test_nothing_to_hold_when_massless():
    assert parallelogram().peak_holding_nm == 0


def test_drive_torque_and_margin():
    # X44 through 90:1 at 85 %, 80 A stator: kT x (80 A - free current) x 90 x 0.85 at the crank
    m = motors.motor("Kraken X44")
    r = parallelogram(roller_mass="3 lb", reduction="90:1", efficiency="85 %", stator_limit="80 A")
    want = m.stall_torque / (m.stall_current - m.free_current) * (80 - m.free_current) * 90 * 0.85
    assert r.available_nm == pytest.approx(want)
    assert r.margin == pytest.approx(want / r.peak_holding_nm)
    assert "lb*in" in r.report()
    # two motors double it
    assert parallelogram(roller_mass="3 lb", quantity=2).available_nm == pytest.approx(2 * want)


def test_links_that_cannot_close_say_so():
    # a 3 in coupler and 3 in rocker 4 in apart: the crank tip cannot be 8 in away
    with pytest.raises(CalcError, match="do not close"):
        fourbar(
            crank="8 in",
            coupler="3 in",
            rocker="3 in",
            ground=("0 in", "-4 in"),
            crank_pivot=("0 in", "0 in"),
            stow_angle="0 deg",
            deploy_angle="60 deg",
        )


def test_non_parallel_roller_turns_and_transmission_angle_is_reported():
    # a short rocker makes the coupler turn as it deploys
    r = fourbar(
        crank="8 in",
        coupler="8 in",
        rocker="6 in",
        ground=("-3 in", "-5 in"),
        crank_pivot=("10 in", "12 in"),
        stow_angle="100 deg",
        deploy_angle="-10 deg",
        roller_at=("8 in", "0 in"),
    )
    assert abs(r.coupler_turn_deg) > 5
    assert 0 < r.min_transmission_deg <= 90
    assert len(r.roller_path) == 36


def test_bare_numbers_and_bad_inputs_are_refused():
    with pytest.raises(CalcError):
        parallelogram(crank=8)
    with pytest.raises(CalcError):
        parallelogram(stow_angle="80 deg", deploy_angle="80 deg")
    with pytest.raises(CalcError):
        parallelogram(branch=2)
    with pytest.raises(CalcError):
        parallelogram(steps=1)
