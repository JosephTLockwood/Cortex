"""Rollers and swing of an intake, against sums by hand."""

import math

import pytest

from cortex.calc import intake
from cortex.calc.motors import MOTORS

DRIVE = ("Kraken X44", 1, 84.375, 40)
TURNS = [i * 10.0 for i in range(11)]


def test_roller_speed_and_pull_by_hand():
    """X44: 7757.6 rpm. 2:1 on a 2 in roller: 3878.8 rpm x 6.2832 in / 720 = 33.85 ft/s.
    kT = 4.11336 / 275.943 = 0.014907 N m/A; 40 A: 36.844 x 0.014907 = 0.5492 N m, x 2 = 9.72 in-lb,
    at 1 in: 9.72 lb."""
    assert intake.roller_speed("Kraken X44", 2, 2) == pytest.approx(33.85, abs=0.01)
    assert intake.keeps_up(33.85) == pytest.approx(13.54)
    assert intake.pull("Kraken X44", 1, 2, 2, 40) == pytest.approx(9.72, abs=0.01)
    assert intake.pull("Kraken X44", 2, 2, 2, 40) == pytest.approx(19.44, abs=0.02)


def test_a_light_swing_is_speed_and_a_heavy_one_is_push():
    top = MOTORS["Kraken X44"].free_speed / 84.375
    fast = intake.swing(*DRIVE, TURNS, [1e-3] * 10, [0] * 10)
    assert fast == pytest.approx(math.radians(100) / top, rel=0.02)
    # constant push T on J, up to half way and back down: t = 2 sqrt(angle J / T)
    heavy, push = 1e6, intake.torque(*DRIVE)
    by_hand = 2 * math.sqrt(math.radians(100) * heavy / 386.09 / push)
    assert intake.swing(*DRIVE, TURNS, [heavy] * 10, [0] * 10) == pytest.approx(by_hand, rel=0.02)


def test_weight_slows_it_going_up_and_can_stop_it():
    heavy = [3000.0] * 10
    level, up, down = (intake.swing(*DRIVE, TURNS, heavy, [w] * 10) for w in (0, 200, -200))
    # what helps it start is in the way of stopping
    assert up > level and down == pytest.approx(up, rel=0.1)
    assert intake.swing(*DRIVE, TURNS, heavy, [500] * 10) == math.inf


def test_a_slide_by_hand():
    """12 lb 13 in on the level, 1 in pinion at 20:1, 40 A: 0.5492 N m x 20 = 97.2 in-lb, 194.4 lb
    of push, 6256 in/s2. The motor would need sqrt(13 x 6256) = 285 in/s; at 20:1 it stops at 20.3
    in/s, so it runs near that nearly all the way: 13 / 20.3 = 0.64 s, and a little longer, as the
    motor pulls less and less close to its top speed."""
    top = MOTORS["Kraken X44"].free_speed / 20 * 0.5
    long = intake.slide("Kraken X44", 1, 20, 1, 40, 13, 12, 0)
    assert 13 / top < long < 1.06 * 13 / top
    # heavy enough never to reach top speed: t = 2 sqrt(travel / a)
    push = intake.torque("Kraken X44", 1, 20, 40) / 0.5
    by_hand = 2 * math.sqrt(13 / (push / 1e5 * 386.09))
    assert intake.slide("Kraken X44", 1, 20, 1, 40, 13, 1e5, 0) == pytest.approx(by_hand, rel=0.02)
    up, rubbing = (intake.slide("Kraken X44", 1, 20, 1, 40, 13, 300, *w) for w in ((24,), (0, 0.4)))
    assert up == pytest.approx(rubbing, rel=0.1)


def test_the_drawer_that_sticks():
    """10 lb pushed 8 in to one side, blocks 8 in apart: they turn it back with 10 lb each, and at
    0.2 that rubs 4 lb away."""
    assert intake.sticks(8, 8, 0.2) == pytest.approx(0.4)
    assert intake.sticks(11, 4, 0.2) > 1
