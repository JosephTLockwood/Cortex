"""The weights in the idea files: the same numbers as step 5 worked out by hand-written code, following the sizes; and
a climb, several pieces and a misspelling do what the page says."""
import pytest
import yaml
from cortex.calc import quick
from cortex.concept import goals, pack, weights


def sums(game, name, **changed):
    path = pack.GAMES / game / f"{name}.yaml"
    return weights.sums(path, game, goals.worked_out(goals.read(path, game)[1], changed))


IDEAS = [(g, p.stem) for g in pack.game_ids() for p in goals.ideas(g)]


@pytest.mark.parametrize("game, name", IDEAS, ids=lambda v: v[-14:])
def test_every_idea_has_weights_that_can_be_worked_out(game, name):
    found = sums(game, name)
    assert found[0].what == "weight" and 0 < found[0].light < found[0].likely < found[0].heavy


@pytest.mark.parametrize("game, name, said", [      # cortex.calc.quick on step 5's own Python, 2026-12-25
    ("rebuilt_2026", "over_bumper", "weight 64/80/102 lb; balance inside the wheels 8.9/7.8/6.4 in; tips at "
     "1.63/1.33/1.01 g; fold hold 9.5/17.0/29.2 A LOOK, if heavy (limit 20); fold move 0.30/0.45/0.79 s"),
    ("rebuilt_2026", "slide", "weight 64/77/96 lb; balance inside the wheels 8.9/8.2/7.2 in; tips at 1.68/1.49/1.26 g; "
     "back hold 1.7/2.5/4.0 A; back move 0.33/0.41/0.56 s"),
    ("reefscape_2025", "lift_shooter", "weight 78/100/129 lb LOOK, if heavy (limit 115); balance inside the wheels "
     "10.7/10.3/9.9 in; tips at 0.76/0.57/0.44 g LOOK, even if light (limit 1); lift hold 7.5/12.3/19.6 A; lift move "
     "1.15/1.26/1.49 s LOOK, even if light (limit 1)")])
def test_the_same_numbers_as_step_5(game, name, said):
    assert quick.line("x", sums(game, name)[:5]) == f"x: {said}"


def test_they_follow_the_sizes():
    a, b = (sums("crescendo_2024", "low_arm", **s)[3] for s in ({}, {"shooter_r": 20.0}))
    assert a.what == b.what == "lift hold" and b.likely > 1.2 * a.likely


BASE = """robot: any
spots: {driving: {}}
weights:
  most: 115 lb
  wheels: 10 in
  lumps:
    frame: {lb: [50, 60, 70], x: 0 in, z: 5 in}
    three_balls: {lb: [1, 2, 3], x: 0 in, z: 9 in, in_rules: false}
    two_rings: {lb: [1, 2, 3], x: 0 in, z: 9 in, in_rules: false}
  joints:
    hook: {what: the climb, from: 0 in, to: high, radius: 0.5 in, motor: Kraken X60, count: 2, ratio: 20, amps: 60,
           lifts_robot: true}
  poses: {driving: {}}
"""


def idea(tmp_path, text):
    path = tmp_path / "idea.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_a_climb_lifts_all_of_it_with_two_kinds_of_piece(tmp_path):
    path = idea(tmp_path, BASE)
    found = {s.what: s for s in weights.sums(path, "rebuilt_2026", {"high": 20.0})}
    assert found["weight"].likely == 60                             # without the pieces
    case, m = quick.CASES[1], quick.motor("Kraken X60")
    torque = 64 * quick.LB * quick.G * 0.5 * quick.IN / (2 * 20 * case.eff)
    assert found["hook hold"].likely == pytest.approx(torque / (m.stall_torque / m.stall_current), rel=0.01)
    assert weights.called(path) == {"hook": "the climb"}


@pytest.mark.parametrize("old, new, said", [
    ("lb: [50", "pounds: [50", "no `lb`"), ("to: high", "to: hihg", "hihg"), ("  most", "  mots", "mots"),
    ("hook:", "high:", "both called high"), ("  poses: {driving: {}}", "", "at least one lump and one pose")])
def test_a_mistake_is_named(tmp_path, old, new, said):
    with pytest.raises(weights.Wrong, match=said):
        weights.sums(idea(tmp_path, BASE.replace(old, new)), "rebuilt_2026", {"high": 20.0})


def test_none_yet_and_dropped_ones(tmp_path):
    data = yaml.safe_load(BASE)
    data["weights"]["lumps"]["three_balls"] = None
    assert weights._checked(data["weights"])["lumps"].keys() == {"frame", "two_rings"}
    assert weights.sums(idea(tmp_path, "robot: any\nspots: {a: {}}\n"), "rebuilt_2026", {}) is None
