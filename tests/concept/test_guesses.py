"""The guesses are sorted, every test has a card, and a prototype's number changes the robots that share it."""
import re
import shutil

import pytest
from cortex.concept import goals, guesses, pack, side_view

GAMES = [g for g in pack.game_ids() if goals.ideas(g)]
SPEED = "crescendo_2024", "estimates.yaml", "note_exit_speed"
ROW = "{low: 430, likely: 480, high: 495, unit: in, tested: {date: 2027-01-12, tries: 20, card: %s}}"


@pytest.mark.parametrize("game", pack.game_ids())
def test_marks_and_cards_are_clean(game):
    assert guesses.check(game) == []


@pytest.mark.parametrize("game", GAMES)
def test_no_note_says_guess_any_more_and_the_list_is_in_order(game):
    assert not any("GUESS" in n for p in goals.ideas(game) for n in goals.raw(p)["notes"].values())
    found = guesses.find(game)
    assert {g.mark for g in found} == set(goals.MARKS)
    assert all(g.card for g in found if g.mark == "TEST")
    for mark in goals.MARKS:
        breaks = [bool(g.breaks) for g in found if g.mark == mark]
        assert breaks == sorted(breaks, reverse=True)
    # the swerve module's height is on every robot with a frame, and is listed once
    top = [g for g in found if g.size == "module_top"]
    assert len(top) == 1 and len(top[0].robots) == sum("module_top" in goals.raw(p)["dims"] for p in goals.ideas(game))
    assert "Look up or measure" in guesses.told(found)


def test_the_effect_of_a_size_by_hand():
    plan = goals.Plan((goals.Goal("reach", "the reach", "more", "10 in", value="arm + 2 in"),),
                      (goals.Limit("fits", "it fits", most="12 in", room="1 in", value="arm"),),
                      {"arm": goals.Range("arm", 4, 8, 12, "CHOOSE"), "ride": goals.Range("ride", 1, 1, 1, "CHOOSE")})
    idea = side_view.Idea("straight_through", None, {}, {}, {}, [])

    def sizes(_, changed=None):
        return {"arm": 8.0, **(changed or {})}
    with pytest.MonkeyPatch.context() as m:
        m.setattr(goals, "worked_out", sizes)
        assert guesses.effect(plan, idea) == {"arm": ({"it fits"}, (0.4, "the reach"))}


# --- a prototype's number comes back
def copied(root, game, *leave_out):
    """One game, and what games share."""
    root.mkdir(exist_ok=True)
    shutil.copytree(pack.GAMES / game, root / game, ignore=shutil.ignore_patterns("official", *leave_out))
    for f in pack.GAMES.glob("*.yaml"):
        shutil.copy(f, root)


def with_row(tmp_path, row):
    game, file, name = SPEED
    copied(tmp_path, game)
    text = (tmp_path / game / file).read_text(encoding="utf-8")
    new, n = re.subn(rf"(?m)^(  {name}:\n    ).*$", lambda m: m[1] + row, text)
    assert n == 1
    (tmp_path / game / file).write_text(new, encoding="utf-8")
    return tmp_path


def test_a_prototypes_number_changes_every_robot_that_shares_it(tmp_path, monkeypatch):
    game, file, name = SPEED
    root = with_row(tmp_path, ROW % "prototypes/shooter_speed.md")
    assert guesses.check(game, root) == []
    entry = pack.find(game, f"{file}:estimates.{name}", root)
    assert entry.kind == "tested" and entry.spread == (430, 480, 495)
    shooters = [p for p in goals.ideas(game) if "exit_speed" in goals.raw(p)["dims"]]
    assert len(shooters) == 3
    for p in shooters:
        before = goals.worked_out(goals.read(p, game)[1])
        plan, idea = goals.read(root / game / p.name, game, root)
        after = goals.worked_out(idea)
        assert (before["exit_speed"], after["exit_speed"]) == (449, 480)
        # a faster ring drops less, so it is aimed lower
        assert after["base_drop"] < before["base_drop"] and after["base_angle"] < before["base_angle"] - 0.1
        assert (plan.ranges["exit_speed"].low, plan.ranges["exit_speed"].high) == (430, 495)
    assert next(g for g in guesses.find(game, root) if g.size == "exit_speed").tested
    # and the drawing itself: what `build` sends to SolidCraft
    entries = pack.entries
    monkeypatch.setattr(pack, "entries", lambda g: entries(g, root))
    drawn = side_view.load(root / game / shooters[0].name, game)
    assert drawn.dims["exit_speed"] == "480 in" and "tested" in drawn.notes["exit_speed"]


def test_the_speed_is_typed_in_one_place_only():
    game, file, _ = SPEED
    typed = [p.name for p in (pack.GAMES / game).glob("*.yaml") if re.search(r"\b449\b", p.read_text(encoding="utf-8"))]
    assert typed == [file]


@pytest.mark.parametrize("row,word", [
    (ROW % "prototypes/no_such.md", "there is no card"),
    ("{low: 5, likely: 4, high: 6, unit: in, tested: {date: 2027-01-12, tries: 20, card: x}}", "low <= likely"),
    ("{low: 3, likely: 4, high: 6, unit: in, tested: {date: soon, tries: 0}}", "tested without tries"),
    ("{low: 3, nominal: 4, high: 6, unit: in, tested: {date: 2027-01-12, tries: 3, card: x}}", "pick one")])
def test_a_prototypes_number_without_its_test_is_caught(tmp_path, row, word):
    assert word in "\n".join(pack.entries(SPEED[0], with_row(tmp_path, row))[1])


def test_a_test_without_a_card_is_caught(tmp_path):
    for game in GAMES:
        copied(tmp_path / game, game, "prototypes")
        assert "marked TEST, and no card" in "\n".join(guesses.check(game, tmp_path / game))
