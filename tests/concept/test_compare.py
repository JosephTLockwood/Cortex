"""The compare page: robots that hold one game piece, several or none, with or without a field file that says how to
look at them. One test starts SolidCraft."""
from types import SimpleNamespace

import pytest
from cortex.concept import compare, launch, moves, pack, side_view
from cortex.concept.sc_design import Move


def robot(pieces, names, **module):
    return SimpleNamespace(pieces=dict.fromkeys(pieces, "Held"), spots=["low", "high"],
                           moves=[Move(n, []) for n in names], module=SimpleNamespace(**module))


@pytest.mark.parametrize("pieces, names, made", [
    (["Ring"], ["ring in", "low to high", "ring out at high"],
     {"high": ["ring in", "low to high", "ring out at high"]}),
    (["Ball", "Tube"], ["ball in", "tube in", "low to high", "tube out at high"],
     {"high": ["ball in", "tube in", "low to high", "tube out at high"]}),
    ([], ["low to high"], {"high": ["low to high"]}),
    (["Piece"], ["fold up", "piece in"], {"fold up": ["fold up"], "piece in": ["piece in"]})])
def test_the_animations_follow_the_moves_there_are(pieces, names, made):
    assert compare._films(robot(pieces, names)) == made


def test_a_robot_file_says_its_own():
    assert compare._films(robot(["Ring"], [], film=lambda s: ["-round", s])) == {"high": ["-round", "high"]}


@pytest.mark.skipif(launch.solidcraft() is None, reason="SolidCraft is not installed")
def test_an_intake_without_a_field_file(tmp_path, monkeypatch):
    game, name = "rebuilt_2026", "slide"
    design = tmp_path / "robot.sc"
    side_view.build(design, side_view.load(pack.GAMES / game / f"{name}.yaml", game))
    one = moves.read(design)
    shown = compare.pictures
    monkeypatch.setattr(compare, "pictures", lambda r, *more: shown(                    # one position is enough
        SimpleNamespace(**{**vars(r), "spots": r.spots[:1]}), *more))
    monkeypatch.setattr(compare, "animations", lambda r, *_: dict.fromkeys(compare._films(r), "a.gif"))
    page = compare.page([one, one], [[], []], tmp_path / "out").read_text(encoding="utf-8")
    assert "2_slide_intake_down_side.png" in page and "over the bumper (robot)" in page
    assert "Down to up" in page and "1_slide_intake_down_side.png" in page
    assert "Goal: how much of the robot" in page and "22.3 in, not met" in page
    assert "Highest point in any position" in page
