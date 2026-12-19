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


# C1G: no goal is met in a pose whose build warns of a collision or past a limit
SWEEPS = ("CX envelope pose:stow height_in:41.1 front_past_frame_in:0.03 start_height OK WARNING sticks 0.03 in out "
          "of the frame perimeter stowed (starting overhang)\n"
          "CX sweep from:stow to:intake steps:24 joints:OK WARNING a.b/c.d pass 0.81 in into each other at step 0; "
          "a link goes 7.92 in below the floor at step 15\n") + """CX envelope pose:SCORE height_in:41.1 extension OK
CX sweep from:intake to:reef_l2 steps:24 joints:OK WARNING reaches 24.95 in past the frame at step 11 (limit 18)
CX sweep from:reef_l2 to:reef_l3 steps:21 joints:OK OK
CX sweep from:reef_l3 to:reef_l4 steps:24 joints:OK WARNING a link passes 0 in into the frame at step 24
CX sweep from:reef_l4 to:stow steps:24 joints:OK WARNING a.b/c.d pass 0.12 in into each other at step 24
CX handoff x pose:reef_l3 gap_in:2.4 WARNING the piece turns 51.31 deg (allowed 30)
"""


def test_a_sweep_warning_is_the_pose_at_its_step_and_a_mid_move_one_is_both_ends():
    bad = verdict.faults(SWEEPS)
    assert set(bad) == {"stow", "intake", "reef_l2"}           # reef_l3 (a handoff, a 0 in sliver) and reef_l4 clean
    assert bad["intake"] == ["a link goes 7.92 in below the floor (stow to intake, step 15 of 24)",
                             "reaches 24.95 in past the frame (limit 18) (intake to reef_l2, step 11 of 24)"]
    assert bad["reef_l2"] == ["reaches 24.95 in past the frame (limit 18) (intake to reef_l2, step 11 of 24)"]
    assert "a.b/c.d pass 0.81 in into each other (stow to intake, step 0 of 24)" in bad["stow"]
    assert any("starting overhang" in w for w in bad["stow"])


def test_a_goal_reached_only_in_a_pose_that_warns_is_a_miss_that_says_why():
    bad = verdict.faults(SWEEPS)
    l2 = {"front": {"pose": "reef_l2", "end": "front", "short_in": 0.0}, "back": None}
    v, why = verdict._pick(l2, "target", bad)
    assert v is None and why == ("only from reef_l2, whose build warns: reaches 24.95 in past the frame (limit 18) "
                                 "(intake to reef_l2, step 11 of 24)")
    l3 = {"front": {"pose": "reef_l3", "end": "front", "short_in": 0.0}, "back": None}
    assert verdict._pick(l3, "target", bad) == (l3["front"], None)
    st = {"front": {"pose": "intake", "ok": True}, "back": {"pose": "station", "ok": True}}
    assert verdict._pick(st, "pickup", bad) == (st["back"], None)
    s = verdict.summary([verdict.Line(verdict.MISS, "score reef_l2", why)], 5)
    assert s.startswith("verdict: meets 0 of 1 goals, 1 lost to a collision or a limit in the build; misses: "
                        "score reef_l2 (only from reef_l2, whose build warns:")


def test_a_place_more_than_about_an_inch_short_is_a_miss():
    # C1R: E let go 9 in above the trough and the verdict met reef_l1
    def cell(short):
        return {"front": {"pose": "reef_l1", "end": "front", "short_in": short}, "back": None}
    assert verdict._pick(cell(1.2), "target", {})[0] is not None                # printed "1 in short": met
    v, why = verdict._pick(cell(9.0), "target", {})
    assert v is None and why == "lets go 9 in short at reef_l1 (more than 1.5 in short is not met)"


C1R = {  # concept: the goals met before C1G, after (C1R's recordings and briefs, judged again)
    "a_lift_claw": (6, 6), "b_lean_box": (3, 1), "c_pivot_arm": (4, 1), "d_algae_shooter": (2, 2),
    "e_trough_chute": (3, 0)}


@pytest.mark.parametrize("name", sorted(C1R))
def test_c1r_judged_again_loses_the_goals_its_collisions_touch(name):
    # C1G: B, C and E met every goal through their collisions; A and D (no collision) are unchanged
    from pathlib import Path

    from cortex.concept import field
    root = Path(__file__).parents[2]
    game = "reefscape_2025"
    text = (root / "tests" / "concept" / "data" / f"c1r_{name}_cx.txt").read_text(encoding="utf-8")
    want = verdict.goals((root / "games" / game / "briefs" / f"c1r_{name}.md").read_text(encoding="utf-8"))
    lines = verdict.judge(text, game, want, field.load(game)[0])
    got = {ln.goal: ln for ln in lines}
    assert sum(ln.state == verdict.MET for ln in lines) == C1R[name][1], "\n".join(map(str, lines))
    if name == "b_lean_box":
        assert got["score reef_l2"].state == verdict.MET
        assert all("whose build warns" in got[g].text for g in ("score reef_l3", "pickup coral_station"))
    if name == "c_pivot_arm":
        assert got["score reef_l3"].state == verdict.MET
        assert "past the frame" in got["score reef_l2"].text and "into each other" in got["score reef_l4"].text
        assert "reef_l2" not in got["pickup coral_station"].text      # the station is not taken from a scoring pose
    if name == "e_trough_chute":
        assert all("whose build warns" in ln.text for ln in lines)
    if name == "a_lift_claw":
        assert got["pickup reef_algae_low"].state == verdict.MISS and got["score processor"].state == verdict.MET


def test_c3_whole_concept_example_meets_all_seven_goals_on_l18():
    # C3: C1R's concept A with the algae held against the claw's front (7.75 in ahead of the tip, not centred
    # on it), built in the work document's "C3 example" from featurescript/example_lift_claw.fs at L1.8
    import re
    from pathlib import Path

    from cortex.concept import field
    root = Path(__file__).parents[2]
    game = "reefscape_2025"
    src = (root / "featurescript" / "example_lift_claw.fs").read_text(encoding="utf-8")
    # the library at L1.8 (docs/pins.md), never by workspace
    assert '"37cb9ebabbd2a1ca1883ba26/5da385b4c4fa3cffbfd6b978/261b42bd0af409b257a5db40"' in src
    assert 'version : "a22ee62cb64cb2ac2b2b10f2"' in src
    text = (root / "tests" / "concept" / "data" / "c3_example_cx.txt").read_text(encoding="utf-8")
    assert "name:Example: leaning lift, tilting claw, coral and algae" in text
    assert "WARNING" not in text and "FAIL" not in text
    # the recording is the source as it stands: the algae poses and the hold
    assert "algae_low=16.43,algae_high=16.78" in src.replace('"', "").replace(" : ", "=").replace(", ", ",")
    assert "algae_low=16.43,algae_high=16.78,processor=0" in text
    hold = re.search(r"^CX hold .* piece:algae at_in:([\d.]+),", text, re.M)
    assert hold and abs(float(hold.group(1)) - (8.3578 + 16 + 7.75)) < 1e-3
    want = verdict.goals((root / "featurescript" / "example_lift_claw.md").read_text(encoding="utf-8"))
    assert sum(len(v) for v in want.values()) == 7
    lines = verdict.judge(text, game, want, field.load(game)[0])
    assert [ln.state for ln in lines] == [verdict.MET] * 7, "\n".join(map(str, lines))
