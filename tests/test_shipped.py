"""What mentors install is what git holds: a file that an ignore rule hides would be missing for them only."""
import json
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
