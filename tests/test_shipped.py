"""What mentors install is what git holds: a file that an ignore rule hides would be missing for them only."""
import json
import os
import subprocess

import pytest

from cortex.team import ROOT


@pytest.mark.skipif(not (ROOT / ".git").exists(), reason="Not a checkout")
def test_every_command_and_tool_is_in_git():
    folders = ["cortex", "docs", "hooks", "reis", "skills", "teams", "tests"]
    hidden = subprocess.run(["git", "ls-files", "-o", "-i", "--exclude-standard", "--", *folders],
                            cwd=ROOT, capture_output=True, text=True, check=True).stdout
    assert [f for f in hidden.splitlines() if "__pycache__" not in f] == []


def test_the_six_commands():
    assert {f.parent.name for f in ROOT.glob("skills/*/SKILL.md")} == {
        "setup", "kickoff", "sketch", "build", "check", "release"}


def test_updates_reach_mentors_without_an_ssh_key():
    """Claude Code's update of a "github" source asks for an SSH key; a plain web address doesn't."""
    plugin = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))["plugins"][0]
    assert plugin["source"]["url"].startswith("https://") and plugin["source"]["ref"] == "release"


def test_every_command_sets_up_first():
    for f in ROOT.glob("skills/*/SKILL.md"):
        if f.parent.name != "setup":
            assert "CORTEX/skills/setup/SKILL.md" in f.read_text(encoding="utf-8"), f


def test_the_startup_line_says_when_setup_is_needed(tmp_path):
    env = {**os.environ, "CLAUDE_PLUGIN_ROOT": str(ROOT), "CLAUDE_PROJECT_DIR": str(tmp_path)}
    hook = ["bash", (ROOT / "hooks/session-start.sh").as_posix()]
    assert "setup needed" in subprocess.run(hook, env=env, capture_output=True, text=True).stdout
    (tmp_path / "cortex.local.toml").write_text("", encoding="utf-8")
    assert (tmp_path / "cx").exists() is False
    subprocess.run(hook, env=env, capture_output=True, text=True)
    assert (tmp_path / "cx").exists()
