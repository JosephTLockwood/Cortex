"""The verdict reads a brief's goals and the CX lines' own numbers; capability and fly do the judging."""
import pytest
from cortex.concept import verdict

BRIEF = """# Brief: S

## Open questions

1. Something. Default: yes.

## Goals

- score: hub, outpost
- holds: 80
- height_in: 22.25
- pickup: <a pickup column>

## Answers

defaults
"""

CX = """CX concept stand:-6.05,0 heading_deg:0 pose:SCORE hood_deg:60 speed:8 lanes:4 name:S
CX arch hopper lanes:4 bin_in:18.9x20x16 holds:33 bin_holds:33 feeder_holds:0
CX mass total_lb:88 with_bumpers_lb:102 pose:SCORE
CX check mass r103_lb:74.99 limit_lb:115 OK
CX envelope pose:SCORE height_in:21 front_past_frame_in:0 extension OK
CX envelope pose:STOW height_in:23.5 front_past_frame_in:0 WARNING sticks 3 in out
"""


def test_goals_are_read_from_the_goals_section_and_template_values_skipped():
    assert verdict.goals(BRIEF) == {"score": ["hub", "outpost"], "holds": 80, "height_in": 22.25}


def test_a_top_exit_speed_is_read_as_a_number():
    assert verdict.goals("## Goals\n- score: hub\n- exit_speed_ft_s: 39\n") == {"score": ["hub"],
                                                                              "exit_speed_ft_s": 39}


def test_an_unknown_goal_is_an_error_and_no_section_is_no_goals():
    with pytest.raises(ValueError, match="reads score"):
        verdict.goals("## Goals\n- speed: 5\n")
    assert verdict.goals("# Brief\n## Answers\n") == {}


def test_a_time_or_weight_goal_says_kickoff_does_not_check_it():
    for key in ("cycle_s", "per_s", "weight_lb"):
        with pytest.raises(ValueError, match="geometry only"):
            verdict.goals(f"## Goals\n- {key}: 5\n")


def test_facts_are_the_tallest_envelope_and_the_hopper():
    assert verdict.facts(CX) == {"holds": 33, "height_in": 23.5, "warnings": 1}


def test_the_summary_counts_only_met_goals_and_names_the_misses():
    lines = [verdict.Line(verdict.MET, "score hub", "goes in"), verdict.Line(verdict.MISS, "holds", "33 of 80"),
             verdict.Line(verdict.MISS, "score l4", "scores nowhere; release higher"),
             verdict.Line(verdict.UNCHECKED, "pickup depot", "not measured")]
    s = verdict.summary(lines, 2)
    assert s.startswith("verdict: meets 1 of 3 goals") and "holds (33 of 80)" in s and "score l4 (scores nowhere)" in s
    assert s.endswith("(and 2 build warnings)")


def test_a_turret_shooter_is_judged_by_its_flights_not_the_rig(monkeypatch):
    # a turret prints a CX joint line, which makes a rig; the shooter's own flights must still judge it
    from cortex.concept import cx
    seen = []
    monkeypatch.setattr(verdict, "_columns", lambda game: ({"hub": {"use": "target", "marker": "red_hub"}}, {}))
    monkeypatch.setattr(verdict, "_shooter", lambda *a: seen.append("shooter") or [])
    monkeypatch.setattr(verdict, "_rig", lambda *a: seen.append("rig") or [])
    monkeypatch.setattr(cx, "parse", lambda text: type("C", (), {"rig": object()})())
    turret = CX.replace("CX arch hopper", "CX arch shooter lanes:2\nCX arch hopper")
    verdict.judge(turret, "g", {"score": ["hub"]}, None)
    assert seen == ["shooter"]


def test_an_extending_hopper_counts_what_it_holds_with_the_intake_out():
    out = CX.replace("holds:33 bin_holds:33 feeder_holds:0",
                     "holds:37 bin_holds:37 feeder_holds:0 extend_in:12 holds_out:66")
    assert verdict.facts(out)["holds"] == 66


def test_the_brief_templates_height_is_the_lowest_in_match_roof_not_the_start_height():
    # C1F: "(a trench or the start height)" was written as 42 in and every raised pose then missed
    root = __import__("pathlib").Path(__file__).parents[2]
    line = next(ln for ln in (root / "docs" / "brief_template.md").read_text(encoding="utf-8").splitlines()
                if ln.startswith("- height_in:"))
    assert "lowest roof" in line and "leave it out if the game has none" in line and "or the start height" not in line
