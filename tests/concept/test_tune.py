"""The size table: a size may go as far as the table says and no further, what it says stops it is what stops it, and
what nobody looked at is never called fine. One test starts SolidCraft."""
import numpy as np
import pytest
from cortex.concept import launch, pack, side_view, tune

THREE = [("crescendo_2024", "low_arm", ("ring_off", "shooter_r")),
         ("reefscape_2025", "lift_arm", ("lift_x", "mast_top", "l4_tilt")),
         ("rebuilt_2026", "over_bumper", ("crank_x", "r1_x", "module_top"))]


def read(game, name):
    return tune.read(pack.GAMES / game / f"{name}.yaml", game)


@pytest.fixture(scope="module", params=THREE, ids=lambda p: p[1])
def made(request):
    game, name, sizes = request.param
    case = read(game, name)
    return case, tune.table(case, only=sizes)


def test_a_size_can_go_where_the_table_says_and_no_further(made):
    case, found = made
    line = tune._Lines(case)
    for r in found.rows:
        for stop, way in ((r.low, -1), (r.high, 1)):
            step = (r.range.high - r.range.low) / 500
            _, ok, _ = line.look([r.range.name] * 2, np.array([stop.at, stop.at + way * step]))
            assert ok[0]
            assert not (stop.why and ok[1])
            if not stop.why:
                assert stop.at == pytest.approx(r.range.low if way < 0 else r.range.high)
        assert all(r.low.at <= h.at <= r.high.at for h in r.helps)


def test_the_two_bodies_it_names_are_the_ones_that_come_closest(made):
    """Without them compared, the size can go on."""
    case, found = made
    named = [(r, s) for r in found.rows for s in (r.low, r.high) if "come closer" in s.why]
    assert named
    for r, stop in named:
        pair = tuple(stop.why.partition(" come closer")[0].split(" and "))
        step = (r.range.high - r.range.low) / 100 * (1 if stop is r.high else -1)
        there = {r.range.name: np.array([stop.at + step])}
        move = stop.why.partition("(")[2].partition(";")[0]
        gap = tune._nearest(case, there, [pair], move)[0][2]
        assert gap < tune.judge(case, there).found.gap[0] + 0.03 and gap < case.near


def test_what_is_wrong_as_drawn_is_told_and_doesnt_hide_the_rest(made):
    case, found = made
    j = tune.judge(case, {}, every=True)
    assert bool(found.wrong) == any(left[0] < 0 for left in j.left.values())
    assert all(w in "\n".join(tune.lines(found)) for w in found.wrong)
    assert max(r.high.at - r.low.at for r in found.rows) > 1        # a size still has a way to go


def test_a_robot_that_isnt_read_is_never_called_fine():
    for game, name in (("crescendo_2024", "straight_through"), ("crescendo_2024", "turntable")):
        found = tune.table(read(game, name))
        assert any("any collision" in u for u in found.unknown) and all(r.mends is None for r in found.rows)
        assert "not everything was looked at" in "\n".join(tune.lines(found))


@pytest.mark.skipif(launch.solidcraft() is None, reason="SolidCraft is not installed")
def test_solidcraft_looks_where_the_2d_check_cant(tmp_path):
    game, name = "crescendo_2024", "straight_through"
    design = tmp_path / "robot.sc"
    side_view.build(design, side_view.load(pack.GAMES / game / f"{name}.yaml", game))
    case = read(game, name)
    blind, seen = (tune.table(case, d, ("feed_up",)).rows[0] for d in (None, design))
    assert not blind.low.why and "meets" in seen.low.why and seen.low.at > blind.low.at
    assert side_view.tried(design, [{"feed_up": case.text("feed_up", seen.low.at)}])[0].clear
