"""Personal settings (cortex.example.toml) and team packs (teams/<number>/)."""
import tomllib

import pytest

from cortex import team
from cortex.team import ROOT


def test_example_settings_are_personal_only():
    cfg = tomllib.loads((ROOT / "cortex.example.toml").read_text(encoding="utf-8"))
    assert set(cfg) == {"team", "onshape"}, "team-wide values go in teams/<number>/team.toml"
    assert cfg["onshape"]["work_document"] == "", "the template names no work document: Claude asks"
    assert cfg["team"]["number"] in team.packs()


def test_local_settings_are_git_ignored():
    assert "cortex.local.toml" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()


@pytest.mark.parametrize("number", team.packs())
def test_team_pack_is_complete(number):
    assert team.check(number) == []


def test_5712_pack():
    t = team.team(5712)
    assert t["team"]["part_prefix"] == "5712" and t["design"]["mode"] == "custom"
    assert {"WCP-0783", "WCP-0940", "WCP-0941"} <= team.parts(5712)
    assert any(e["name"] == "Frame Assembly" for e in team.examples(5712))


def test_check_finds_a_discontinued_part(tmp_path, monkeypatch):
    pack = tmp_path / "9999"
    pack.mkdir()
    for f in ("team.toml", "standards.md", "examples.yaml"):
        src = ROOT / "teams" / "5712" / f
        (pack / f).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    (pack / "team.toml").write_text(
        (pack / "team.toml").read_text(encoding="utf-8").replace("number = 5712", "number = 9999"),
        encoding="utf-8",
    )
    (pack / "inventory.yaml").write_text("sprockets:\n  - {part: WCP-0756, what: 12T hub}\n")
    monkeypatch.setattr(team, "TEAMS", tmp_path)
    assert team.check(9999) == ["inventory sprockets: WCP-0756 is discontinued"]
