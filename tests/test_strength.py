"""The strength sums against textbook formulas worked out another way, and the slack of a wire."""

import math

import pytest

from cortex.calc import strength as s
from cortex.calc import wires as w


def test_a_hex_bar_lies_between_its_inner_and_outer_circle():
    def round_(d):
        return 32 * 100 / (math.pi * d**3)

    assert round_(0.5 / math.cos(math.pi / 6)) < s.hex_bending(100) < round_(0.5)
    assert s.hex_bending(100) == pytest.approx(100 / 0.0130, rel=0.01)  # Z = 0.104 d^3
    assert s.hex_bending(100, bore=0.201) > s.hex_bending(100)
    assert 16 * 100 / (math.pi * (0.5 / math.cos(math.pi / 6)) ** 3) < s.hex_twist(100)
    assert s.hex_twist(100) < 1.1 * 16 * 100 / (math.pi * 0.5**3)


def test_a_tube_is_a_block_with_a_block_taken_out():
    block = 6 * 100 / (2 * 1**2)
    assert s.tube_bending(100, 1, 2, 0.5) == pytest.approx(block)  # no hole left
    assert s.tube_bending(100, 1, 2) == pytest.approx(100 * 0.5 / ((2 - 1.75 * 0.75**3) / 12))


def test_what_a_tipping_shaft_presses_adds_up_to_the_moment():
    """The pressure goes evenly from one way at one face to the other way at the other: added
    up over the hole, times how far each bit is from the middle, it is the moment again."""
    most, thick, n = s.tipped(50, 0, 0.5, 0.25), 0.25, 2000
    bits = [(i + 0.5) / n * thick - thick / 2 for i in range(n)]
    assert sum(most * y / (thick / 2) * y * 0.5 * thick / n for y in bits) == pytest.approx(
        50, rel=1e-3
    )


def test_what_a_tipping_hub_bends_adds_up_to_the_moment():
    thick, r, n = 0.25, 0.45, 720
    line = s.hub(50, r, thick) * thick**2 / 6  # in-lb for each inch round it
    turns = [2 * math.pi * i / n for i in range(n)]
    assert sum(line * math.cos(t) ** 2 * r * 2 * math.pi / n for t in turns) == pytest.approx(50)
    assert s.hub(50, r, thick, 2) == pytest.approx(s.hub(50, r, thick) / 2)


def test_screws_and_gears_by_hand():
    assert s.screw_pull(65, 0, 0.65, 2) == pytest.approx(65 / 0.65 / 2 / 0.02)
    assert s.gear_tooth(90, 36) == pytest.approx(
        100 * 20 / (0.5 * 0.37)
    )  # 0.9 in radius: 100 lb on the tooth


def test_a_load_says_how_strong_it_is():
    good, bad = s.Load("a", "why", 10, 25, "lb"), s.Load("a", "why", 10e3, 19e3, guess="that")
    assert not good.weak and bad.weak
    assert "2.5 times as strong as needed (why: 10.0 of 25 lb)" in str(good)
    assert "10.0 of 19 ksi). GUESS: that" in str(bad)


# --------------------------------------------------------------------------------------- wires
def test_the_shortest_way_round_a_hub():
    assert w.straight(3, 4, 1, 90) == pytest.approx(5)
    assert w.straight(2, 2, 1, 120) == pytest.approx(2 * math.sqrt(3))  # just touches
    assert w.straight(2, 2, 1, 180) == pytest.approx(2 * math.sqrt(3) + math.pi / 3)


def test_a_loose_wire_is_as_long_as_it_should_be_and_ends_at_its_ties():
    for apart in (40, 114, 200):
        spots, bend = w.arc(2, 3.4, apart, 7.8)
        ends = (2, 0), tuple(3.4 * f(math.radians(-apart)) for f in (math.cos, math.sin))
        assert (
            min(math.dist(spots[0], e) for e in ends)
            < 1e-6
            > min(math.dist(spots[-1], e) for e in ends)
        )
        assert sum(
            math.dist(a, b) for a, b in zip(spots, spots[1:], strict=False)
        ) == pytest.approx(7.8, rel=0.01)
        assert bend > 0


def test_a_loop_without_enough_room_is_named():
    loop = w.Loop("x", 2, 3.4, 1.35, tuple(w.turns(129, 233)), 3.9, (12, 242))
    assert loop.bad() == [] and loop.long > w.straight(2, 3.4, 1.35, 233)
    assert any("swings" in b for b in w.Loop("x", 2, 3.4, 1.35, loop.apart, 3.5).bad())
    assert any(
        "round from its tie" in b
        for b in w.Loop("x", 2, 3.4, 1.35, loop.apart, 3.9, (12, 200)).bad()
    )
    assert any("bends to" in b for b in w.Loop("x", 0.4, 0.4, 0.1, (20, 170), 9).bad())
