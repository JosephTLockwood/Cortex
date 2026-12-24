"""A person's own robot and field files: found in the work folder's `robots/`, never in place of
Cortex's."""
import pytest

from cortex import concept, paths
from cortex.concept import low_arm, side_view


@pytest.fixture
def own(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "WORK", tmp_path)
    monkeypatch.setattr(concept, "__path__", list(concept.__path__))
    (tmp_path / "robots").mkdir()
    return tmp_path / "robots"


def test_a_robot_and_its_field_from_the_work_folder(own):
    (own / "own_field_a.py").write_text("PIECE = 'Ball'\n", encoding="utf-8")
    text = "from cortex.concept import own_field_a as FIELD\n"
    (own / "own_robot_a.py").write_text(text, encoding="utf-8")
    assert side_view.robot_file("own_robot_a").FIELD.PIECE == "Ball"


def test_cortexs_own_file_wins(own):
    (own / "low_arm.py").write_text("TITLE = 'mine'\n", encoding="utf-8")
    assert side_view.robot_file("low_arm") is low_arm


def test_a_missing_file_says_where_it_looked(own):
    with pytest.raises(side_view.Refused, match="no_such_robot.py.*robots"):
        side_view.robot_file("no_such_robot")


def test_a_missing_import_inside_a_robot_is_not_hidden(own):
    (own / "own_robot_b.py").write_text("import no_such_thing\n", encoding="utf-8")
    with pytest.raises(ModuleNotFoundError, match="no_such_thing"):
        side_view.robot_file("own_robot_b")


def test_a_mistyped_idea_names_the_ones_there():
    folder = paths.CODE / "games" / "crescendo_2024"
    with pytest.raises(side_view.Refused, match="low_arm, over_bumper, straight_through"):
        side_view.load(folder / "low_arn.yaml", "crescendo_2024")
