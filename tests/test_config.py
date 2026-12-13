"""cortex.example.toml has the values CLAUDE.md reads; the local copy stays out of git."""
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_example_config_has_every_section():
    cfg = tomllib.loads((ROOT / "cortex.example.toml").read_text(encoding="utf-8"))
    assert {"number", "name", "part_prefix"} <= cfg["team"].keys()
    onshape = cfg["onshape"]
    assert {"workspace", "work_document", "library_document", "library_version"} <= onshape.keys()
    assert onshape["work_document"] == "", "the template names no work document: Claude asks"
    assert {"motors", "controller", "frame_perimeter_in", "swerve_modules"} <= cfg["robot"].keys()


def test_local_config_is_git_ignored():
    assert "cortex.local.toml" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
