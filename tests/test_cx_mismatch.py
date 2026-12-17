"""fly and rate refuse CX lines from another game (a stale .cache/cx/latest.txt)."""
from cortex.concept.__main__ import mismatch

REEF = ("CX concept stand:0,0 name:A\n"
        "CX limits height_max_in:none extension_max_in:18 start_height_max_in:42 bumper_gap_in:1\n")
REBUILT = ("CX concept stand:0,0 name:S\n"
           "CX limits height_max_in:30 extension_max_in:12 start_height_max_in:30\n")


def test_other_games_lines_are_refused():
    assert "start_height_max_in is 42" in mismatch(REEF, "rebuilt_2026")


def test_this_games_lines_pass():
    assert mismatch(REBUILT, "rebuilt_2026") is None
    assert mismatch(REEF, "reefscape_2025") is None


def test_lines_without_limits_are_refused():
    assert mismatch("CX arc lane:1\n", "rebuilt_2026")


def test_shooter_lines_have_no_limits_line_and_pass():
    lines = "CX concept stand:-6.05,0 hood_deg:60 name:S\nCX arch frame size_in:26x26\n"
    assert mismatch(lines, "rebuilt_2026") is None
