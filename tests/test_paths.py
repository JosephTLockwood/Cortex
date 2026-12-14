"""The work folder: made with 5712's defaults, never overwritten, found from inside it."""
import json

from cortex import paths


def test_init_makes_a_work_folder_with_5712_defaults(tmp_path):
    done = paths.init_work(tmp_path)
    assert (tmp_path / "cortex.local.toml").read_text(encoding="utf-8").count("number = 5712") == 1
    assert (tmp_path / "games" / "registry.yaml").exists()
    assert not list((tmp_path / "games").rglob("*.step"))
    for d in paths.WORK_DIRS:
        assert (tmp_path / d).is_dir()
    assert "Bash(./cx *)" in json.loads((tmp_path / ".claude" / "settings.json").read_text())[
        "permissions"]["allow"]
    assert any("team 5712" in line for line in done)


def test_init_keeps_what_is_there(tmp_path):
    paths.init_work(tmp_path, team=1234, document="https://cad.onshape.com/documents/x/w/y")
    toml = tmp_path / "cortex.local.toml"
    assert "number = 1234" in toml.read_text(encoding="utf-8")
    marker = next((tmp_path / "games").rglob("markers.yaml"))
    marker.write_text("mine\n", encoding="utf-8")
    done = paths.init_work(tmp_path)
    assert "number = 1234" in toml.read_text(encoding="utf-8")
    assert marker.read_text(encoding="utf-8") == "mine\n"
    assert any("kept" in line for line in done) and any("differ" in line for line in done)


def test_work_folder_found_from_inside(tmp_path, monkeypatch):
    monkeypatch.delenv("CORTEX_WORK", raising=False)
    (tmp_path / "cortex.local.toml").write_text("", encoding="utf-8")
    inner = tmp_path / "featurescript" / "concepts"
    inner.mkdir(parents=True)
    assert paths.find_work(inner) == tmp_path.resolve()
    monkeypatch.setenv("CORTEX_WORK", str(inner))
    assert paths.find_work(tmp_path) == inner.resolve()
