"""The size table: a size may go as far as the table says and no further, what it says stops it is what stops it, and
what nobody looked at is never called fine. The search: it finds the known best of textbook problems, allowed always
beats not allowed, and SolidCraft has the last word. Two tests start SolidCraft."""
from dataclasses import replace
from types import SimpleNamespace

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


# --- the search
def textbook(value, wrong=None, n=10):
    def key(x):
        bad = wrong(x) if wrong else np.zeros(len(x))
        return np.where(bad > 0, tune.NOT_ALLOWED + bad, value(x))
    return SimpleNamespace(low=np.zeros(n), high=np.full(n, 10.0), key=key)


@pytest.mark.parametrize("seed", range(4))
def test_it_finds_the_best_of_textbook_problems(seed):
    """Its first version didn't: points outside the ranges made its step grow without end."""
    middle, rng = np.linspace(2, 8, 10), np.random.default_rng(seed)

    def away(x):
        return np.sqrt(((x - middle) ** 2).sum(1))

    x = tune._cma(textbook(lambda x: away(x) ** 2), rng.random(10), 0.3, rng)
    assert x == pytest.approx(middle, abs=0.3)
    x = tune._cma(textbook(lambda x: x.sum(1), lambda x: np.maximum(0, away(x) - 1)), rng.random(10), 0.3, rng)
    assert middle.sum() - 10 ** 0.5 <= x.sum() + 1e-9 < middle.sum() - 10 ** 0.5 + 0.2          # on the ball's edge
    x = tune._cma(textbook(lambda x: x.sum(1)), rng.random(10), 0.3, rng)
    assert x == pytest.approx(np.zeros(10), abs=0.01)                                           # in a corner


def test_out_of_time_it_gives_the_best_so_far():
    rng, turns = np.random.default_rng(0), []

    def value(x):
        turns.append(len(x))
        return x.sum(1)
    x = tune._cma(textbook(value), np.full(10, 0.5), 0.3, rng, until=0)
    assert len(turns) == 1 and x.sum() < 50


@pytest.fixture(scope="module")
def intake():
    case = read("rebuilt_2026", "over_bumper")
    return case, {n: float(v[0]) for n, v in tune.judge(case, {}, every=True).values.items()}


# found by the search, 2026-12-25
FOUND = {"crank_x": 7.35, "crank_z": 7.95, "rocker_x": 11.63, "a_x": 14.57, "a_z": 13.2, "b_x": 18.48, "b_z": 12.75,
         "r1_z": 6.33, "roller_way": 40.69, "up_turn": 85.0}


def row(q, sizes):
    return np.array([sizes.get(r.name, q.case.now[r.name]) for r in q.sizes])


def test_allowed_beats_not_allowed_and_impossible_is_the_worst(intake):
    case, drawn = intake
    q = tune._Question(case, tune.ALL, drawn)
    now, found, meets, apart = q.key(np.array([row(q, {}), row(q, FOUND), row(q, {"r1_x": 23.0}),
                                               row(q, {"crank_x": 1.0, "a_x": 23.0, "a_z": 20.0})]))
    assert found < now < tune.NOT_ALLOWED < meets < apart


def test_two_sizes_at_once(intake):
    """Every limit is kept, and what is told of a set is what it does."""
    case, drawn = intake
    two = replace(case, plan=replace(case.plan, ranges={n: r for n, r in case.plan.ranges.items()
                                                        if n in ("a_x", "up_turn", "module_top")}))
    q = tune._Question(two, "low_fold", drawn)
    x = tune._fewer(q, tune._cma(q, np.array([0.5, 0.5]), 0.3, np.random.default_rng(0)))
    p = tune._pick(q, x)
    assert p.values["low_fold"] < drawn["low_fold"] - 1 and p.values["swing"] <= 105 * (1 + tune.SLACK)
    assert all(v >= case.stuck.get(n, 0) - 1e-4 for n, v in p.left.items())
    assert not p.counts and "not yet checked" in "\n".join(tune.pick_lines(case, [p]))


def test_a_pick_says_what_it_leans_on(intake):
    case, drawn = intake
    q = tune._Question(case, tune.ALL, drawn)
    p = tune._pick(q, row(q, FOUND))
    assert any("up_turn is at the low end" in e for e in p.ends)
    assert any(f.startswith("module_top at 7") for f in p.facts)


@pytest.mark.skipif(launch.solidcraft() is None, reason="SolidCraft is not installed")
def test_only_what_solidcraft_passes_counts(tmp_path, intake):
    case, drawn = intake
    design = tmp_path / "robot.sc"
    side_view.build(design, side_view.load(case.path, case.game))
    before, q = design.read_bytes(), tune._Question(case, tune.ALL, drawn)
    good, bad = (tune._pick(q, row(q, s)) for s in (FOUND, {"r1_x": 23.0}))
    tune.prove(case, design, [good, bad])
    assert good.counts and not bad.counts and "Roller 1" in bad.solid
    assert design.read_bytes() == before
