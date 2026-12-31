"""Which stock length fits: worked out by hand first."""
from cortex.calc import hardware as s


def test_a_through_bolt_leaves_two_threads_past_the_nut():
    # grip + 15/64 Nylock + 2/32: 2.797, 2.297, 2.547, 3.797 in
    assert [s.through_bolt(g) for g in (2.5, 2.0, 2.25, 3.5)] == [3.0, 2.5, 2.75, 4.75]
    assert s.through_bolt(4.6) is None


def test_a_motor_bolt_reaches_and_does_not_bottom_out():
    # 0.25 in of thread in a Kraken; WCP's own table says 1/2 in for a 1/4 in plate
    assert [s.motor_bolt(g, 0.25) for g in (0.25, 0.125, 0.19, 0.2)] == [0.5, 0.375, 0.375, 0.375]
    assert s.motor_bolt(3.2, 0.25) is None                           # nothing between 3 and 4-3/4 in
    assert s.X60["drilled"] - s.X60["reach"] > 0.03                  # and that stops short of the bottom


def test_spacers_add_up_or_say_so():
    assert s.stack(2.0, s.SPACERS) == [2.0]
    assert s.stack(1.25, s.HEX_SPACERS) == [1.0, 0.25]
    assert s.stack(2.04, s.SPACERS) is None
