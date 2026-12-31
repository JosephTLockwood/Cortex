"""What mentors install is what git holds: a file that an ignore rule hides would be missing for them only."""
import subprocess

import pytest

from cortex.team import ROOT


@pytest.mark.skipif(not (ROOT / ".git").exists(), reason="Not a checkout")
def test_every_command_and_tool_is_in_git():
    hidden = subprocess.run(["git", "ls-files", "-o", "-i", "--exclude-standard", "--", "cortex", "docs", "hooks",
                             "reis", "skills", "teams", "tests"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    assert [f for f in hidden.splitlines() if "__pycache__" not in f] == []


def test_the_six_commands():
    assert {f.parent.name for f in ROOT.glob("skills/*/SKILL.md")} == {
        "setup", "kickoff", "sketch", "build", "check", "release"}
