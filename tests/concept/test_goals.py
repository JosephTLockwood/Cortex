"""Goals, limits and ranges: every rough robot has them, they are worked out right, and a bad one is caught. No
SolidCraft, but for one check of the worked out sizes against it."""
import math
import shutil

import numpy as np
import pytest
import yaml
from cortex.concept import goals, launch, pack, side_view

IDEAS = [(g, p.stem) for g in pack.game_ids() for p in goals.ideas(g)]
THREE = [("crescendo_2024", "low_arm"), ("reefscape_2025", "lift_arm"), ("rebuilt_2026", "over_bumper")]


def path(game, name, root=pack.GAMES):
    return root / game / f"{name}.yaml"


def test_there_are_rough_robots_from_three_games():
    assert len(IDEAS) >= 10 and len({g for g, _ in IDEAS}) >= 3


@pytest.mark.parametrize("game", pack.game_ids())
def test_every_rough_robot_is_clean(game):
    assert goals.check(game) == []


@pytest.mark.parametrize("game,name", IDEAS)
def test_every_rough_robot_has_goals_limits_and_ranges(game, name):
    plan, idea = goals.read(path(game, name), game)
    assert 2 <= len(plan.goals) <= 4 and len(plan.limits) >= 5 and any(r.ours for r in plan.ranges.values())
    assert idea.dims == side_view.load(path(game, name), game).dims     # the same sizes as are drawn
    for r in plan.ranges.values():
        assert r.low <= r.likely <= r.high
        assert not (r.source and r.ours)                                # the search never moves a fact
    # as drawn nothing is impossible, and something is still to be gained or shown by the shapes
    judged = goals.judge(plan, goals.worked_out(idea))
    assert all(j.value is None or math.isfinite(j.value) for j in judged)


@pytest.mark.skipif(launch.solidcraft() is None, reason="SolidCraft is not installed")
@pytest.mark.parametrize("game,name", THREE)
def test_the_sizes_are_what_solidcraft_works_out(game, name):
    mine = goals.worked_out(goals.read(path(game, name), game)[1])
    theirs = side_view.sizes(side_view.load(path(game, name), game))
    assert {n: theirs[n] for n in mine} == pytest.approx(mine, abs=1e-6)


def test_many_size_sets_at_once_give_what_each_gives_alone():
    game, name = THREE[0]
    plan, idea = goals.read(path(game, name), game)
    hinge = np.linspace(-10, -6, 5000)
    many = goals.judge(plan, goals.worked_out(idea, {"hinge_x": hinge}))
    one = goals.judge(plan, goals.worked_out(idea, {"hinge_x": hinge[1234]}))
    for m, o in zip(many, one, strict=True):
        assert (m.left is None) == (o.left is None)
        if m.left is not None:
            assert np.broadcast_to(m.left, hinge.shape)[1234] == pytest.approx(float(o.left))


def test_formulas_are_in_inches_and_degrees():
    f = goals.formula
    assert f("2 * arm + 1 in", {"arm": 3.0}) == 7
    assert f("25.4 mm", {}) == pytest.approx(1) and f("0.0254 m", {}) == pytest.approx(1)
    assert f("sin(30 deg)", {}) == pytest.approx(0.5) and f("atan2(1, 1)", {}) == pytest.approx(45)
    assert math.isnan(f("acos(2)", {}))


def test_room_counts_and_a_measure_nobody_handed_in_is_not_met():
    limit = goals.Limit("a", "a", least="0 in", most="arm", room="0.25 in", measure="gap")
    goal = goals.Goal("b", "b", "more", "4", value="rows * 2")
    plan = goals.Plan((goal,), (limit,), {})
    sizes = {"arm": 3.0, "rows": 3.0}
    assert plan.asks == {("gap", ())}
    (pieces, gap) = goals.judge(plan, sizes)
    assert pieces.met and pieces.left == 2 and gap.met is None and gap.value is None
    assert goals.judge(plan, sizes, {("gap", ()): 0.25})[1].met
    assert not goals.judge(plan, sizes, {("gap", ()): 0.2})[1].met
    assert not goals.judge(plan, sizes, {("gap", ()): 2.9})[1].met
    assert not goals.judge(plan, sizes, {("gap", ()): math.nan})[1].met         # a robot that can't be built


def test_the_rules_saved_in_a_design_are_limits_too():
    rule = {"id": "r1", "name": "too short", "effect": {"type": "parameter_range", "parameter": "reach",
                                                        "minimum": "0 in", "maximum": "arm - 0.01 in"}}
    show = {"id": "r2", "name": "show", "effect": {"type": "allow_parameter_values", "parameter": "show"}}
    limit, = goals.drawing_limits([("solid.box", {}), ("config.rule", {"rules": [rule, show]})])
    assert goals.judge(goals.Plan((), (limit,), {}), {"reach": 5.0, "arm": 6.0})[0].left == pytest.approx(0.99)


# --- a copy of a game with one idea edited
def copied(root, game, *leave_out):
    """One game, and what games share."""
    root.mkdir(exist_ok=True)
    shutil.copytree(pack.GAMES / game, root / game, ignore=shutil.ignore_patterns("official", *leave_out))
    for f in pack.GAMES.glob("*.yaml"):
        shutil.copy(f, root)


def edited(tmp_path, game, name, edit):
    copied(tmp_path, game)
    file = path(game, name, tmp_path)
    data = yaml.safe_load(file.read_text(encoding="utf-8"))
    edit(data)
    file.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize("game,name", THREE)
def test_a_robot_with_several_pieces_of_two_kinds_that_hangs_can_be_written_down(game, name, tmp_path):
    def edit(data):
        data["dims"] |= {"rows": 2, "in_row": 3, "eggs": 1}
        data["spots"]["hang"] = dict(next(iter(data["spots"].values())))
        data["ranges"] |= {"rows": {"low": 1, "high": 3}}
        data["goals"] |= {
            "holds": {"what": "how many sticks it holds", "value": "rows * in_row", "want": "more", "good": 6},
            "hangs": {"what": "how high it hangs", "measure": "bottom", "at": "hang", "want": "more", "good": "4 in"}}
        data["limits"] |= {"eggs": {"what": "how many eggs it holds", "value": "eggs", "most": 1, "room": 0}}
    root = edited(tmp_path, game, name, edit)
    plan, idea = goals.read(path(game, name, root), game, root)
    # the robot files know no such position, so the sizes are only the given ones here
    sizes = {n: goals.formula(idea.dims[n], {}) for n in ("rows", "in_row", "eggs")}
    asked = {i.name: i for i in (*plan.goals, *plan.limits)}
    few = goals.Plan((asked["holds"], asked["hangs"]), (asked["eggs"],), {})
    holds, hangs, eggs = goals.judge(few, sizes, {("bottom", ("hang",)): 5.0})
    assert holds.value == 6 and holds.met and hangs.met and eggs.met and holds.item.unit == ""
    assert ("bottom", ("hang",)) in plan.asks


@pytest.mark.parametrize("game,name", THREE)
def test_mistakes_are_named(game, name, tmp_path):
    def edit(data):
        first = next(iter(data["ranges"]))
        data["ranges"][first] = {"low": "1 in"}
        data["ranges"]["nothing"] = {"why": "x"}
        data["notes"][first] = "GUESS: hm"
        data["goals"]["a"] = {"what": "a", "value": "1 in", "want": "small", "good": "1 furlong"}
        data["limits"]["b"] = {"what": "b", "measure": "width", "at": "moon", "room": "0 in", "colour": "red"}
    bad = "\n".join(goals.check(game, edited(tmp_path, game, name, edit)))
    for word in ("both low and high", "no such size", "instead of GUESS", "less or more", "with its unit",
                 "no measure 'width'", "no position 'moon'", "no `least` or `most`", "unknown word 'colour'"):
        assert word in bad, word


@pytest.mark.parametrize("game,name", THREE)
def test_a_goal_with_an_unknown_size_and_a_marked_size_without_a_range_are_caught(game, name, tmp_path):
    def unknown(data):
        next(iter(data["goals"].values())).update(value="arm_that_is_not_there")
        next(iter(data["goals"].values())).pop("measure", None)

    def bare(data):
        data["ranges"].pop(next(n for n, note in data["notes"].items() if goals.mark(note) and n in data["ranges"]))
    assert "arm_that_is_not_there" in "\n".join(goals.check(game, edited(tmp_path, game, name, unknown)))
    assert "ranges: none for" in "\n".join(goals.check(game, edited(tmp_path / "b", game, name, bare)))
