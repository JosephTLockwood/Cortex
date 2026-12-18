# ruff: noqa: E501  (CX lines are one line each)
"""Release points and held points on any joint (pieces plan step 1): exits named `<exit>_<pose>` or
`<exit>_<pose>@<v>` (the exit's aim joint at `<v>` inside the pose), read back by `rig` and flown by `reach`.
A made-up robot: a pivoting box with a hood on it (the aim joint) and a slide. No reference robot's numbers."""
from pathlib import Path

import numpy as np
import pytest
from cortex.concept import capability, cx
from cortex.concept.flight import reach

LINES = """\
CX concept stand:2,0 heading_deg:0 pose:high name:made up
CX poses list:stow,high shown:high
CX limits height_max_in:none extension_max_in:18 start_height_max_in:42
CX joint name:box.pivot kind:revolute parent:frame.top parent_joint:robot axis:0,-1,0 origin_in:0,0,20 range:-10..120 stops:-15..125 value:stow=0,high=45
CX joint name:box.hood kind:revolute parent:box.body parent_joint:box.pivot axis:0,-1,0 origin_in:10,0,20 range:0..60 stops:0..60 value:stow=0,high=20
CX joint name:lift.slide kind:prismatic parent:frame.side parent_joint:robot axis:0,0,1 origin_in:-8,0,4 range:0..30 stops:0..30 value:stow=0,high=30
CX link name:frame.drive joint:robot box_in:-13,-13,1,13,13,5 lb:55
CX link name:box.body joint:box.pivot box_in:0,-4,-2,10,4,2 lb:6
CX link name:box.hood joint:box.hood box_in:0,-4,0,6,4,1 lb:1
CX link name:lift.carriage joint:lift.slide box_in:-2,-4,0,2,4,6 lb:3
CX arch exit name:box joint:box.hood lanes:1 aim:box.hood
CX arch exit name:lift joint:lift.slide lanes:1 aim:none
CX hold arch:box joint:box.hood at_in:13,0,20 dir:1,0,0 length_in:0 ends:front speed:8 poses:high kind:shot
CX hold arch:lift joint:lift.slide at_in:-8,0,10 dir:0,0,1 length_in:0 ends:front speed:1 poses:high kind:place
CX exit lane:1 p:2.3,0,0.6 d:0.7,0,0.7 speed:8 setting:box_high@20
CX exit lane:1 p:2.3,0,0.62 d:0.5,0,0.86 speed:8 setting:box_high@40
CX exit lane:1 p:1.8,0,1.0 d:0,0,1 speed:1 setting:lift_high
"""


def concept():
    return cx.parse(LINES)


def test_exits_are_read_with_their_aim_joint():
    r = concept().rig
    assert set(r.exits) == {"box", "lift"}
    assert r.exits["box"]["aim"] == "box.hood" and r.exits["lift"]["aim"] == "none"


def test_a_setting_names_its_pose_and_aim_value():
    r = concept().rig
    assert r.pose_of("box_high@40") == "high" and r.pose_of("lift_high") == "high"
    assert r.aim_of("box_high@40") == ("box.hood", 40.0)
    assert r.aim_of("lift_high") is None and r.aim_of("box_high") is None
    v = r.setting_values("box_high@40")
    assert v["box.hood"] == 40 and v["box.pivot"] == 45 and v["lift.slide"] == 30
    assert r.setting_values("lift_high") == r.pose_values("high")
    # an old arm's setting still names its pose, with nothing to aim
    assert r.pose_of("arm_high") == "high" and r.aim_of("arm_high") is None


def test_reach_stands_the_links_at_the_aim_value():
    c = concept()
    a, _ = reach.rig_points(c, "box_high@20")
    b, _ = reach.rig_points(c, "box_high@40")
    plain, _ = reach.rig_points(c, "box_high")
    assert a.shape == b.shape and not np.allclose(a, b)
    assert np.allclose(a, plain)   # the pose's own hood value is 20
    assert len(c.__dict__["_rig_points"]) == 3   # one entry per (pose, aim value), the plain pose its own
    # the slide's carriage at its top: 30 in up from home
    s, _ = reach.rig_points(c, "lift_high")
    assert s[:, 2].max() == pytest.approx((4 + 30 + 6) * 0.0254, abs=1e-6)


def test_every_setting_is_flown_and_held_on_its_own_joint():
    c = concept()
    assert set(c.settings) == {"box_high@20", "box_high@40", "lift_high"}
    holds = capability.holds_of(c)
    assert {h["joint"] for h in holds} == {"box.hood", "lift.slide"}
    assert {h["kind"] for h in holds} == {"shot", "place"}


# ---- the B1 test concept, built in Onshape (2026-12-17): the library's reef elevator + arm with its tip as a cxExit,
# and a back slide carrying a hood (aim joint) with a 2-lane, 8 m/s exit aimed through 20, 40, 60 deg ----------------
DATA = Path(__file__).parent / "data"


def b1():
    return cx.parse((DATA / "b1_exits_cx.txt").read_text(encoding="utf-8"))


def test_the_arm_tip_through_cxexit_prints_the_old_tip_lines():
    old = cx.parse((DATA / "elevator_arm_cx.txt").read_text(encoding="utf-8"))
    new = b1()
    for s in ("arm_l2", "arm_l3", "arm_l4"):
        assert np.allclose(new.settings[s].p, old.settings[s].p) and np.allclose(new.settings[s].d, old.settings[s].d)


def test_the_slide_exit_prints_a_setting_per_pose_and_aim_value():
    c = b1()
    back = sorted(s for s in c.settings if s.startswith("back_"))
    assert back == [f"back_{p}@{v}" for p in ("l3", "l4") for v in (20, 40, 60)]
    ex = c.settings["back_l4@40"]
    assert len(ex.lanes) == 2 and ex.speed == 8
    assert np.linalg.norm(ex.p[0] - ex.p[1]) == pytest.approx(6 * 0.0254, abs=1e-3)   # lanes 6 in apart
    # the hood at 40 deg lifts the back shot 40 deg above level (the robot faces -x, so back is +x)
    assert np.allclose(ex.d[0], [np.cos(np.radians(40)), 0, np.sin(np.radians(40))], atol=1e-3)
    r = c.rig
    assert r.aim_of("back_l4@60") == ("back.hood", 60.0)
    hi, _ = reach.rig_points(c, "back_l4@60")
    lo, _ = reach.rig_points(c, "back_l4@20")
    assert hi.shape == lo.shape and not np.allclose(hi, lo)   # the hood stands at its aim value


def test_holds_on_the_slide_and_the_exits_reach_the_capability_table():
    got = {(h["arch"], h["joint"], h.get("kind")) for h in capability.holds_of(b1())}
    assert got == {("back", "back.slide", None), ("arm", "arm.pivot", "place"), ("back", "back.hood", "shot")}


def test_a_shot_exit_sends_the_concept_to_the_arcs(monkeypatch):
    from cortex.concept import verdict
    seen = []
    monkeypatch.setattr(verdict, "_columns", lambda game: ({"net": {"use": "target", "marker": "m"}}, {}))
    monkeypatch.setattr(verdict, "_shooter", lambda *a: seen.append("shooter") or [])
    monkeypatch.setattr(verdict, "_rig", lambda *a: seen.append("rig") or [])
    text = (DATA / "b1_exits_cx.txt").read_text(encoding="utf-8")
    verdict.judge(text, "g", {"score": ["net"]}, None)
    verdict.judge(text.replace(" kind:shot", " kind:place"), "g", {"score": ["net"]}, None)
    assert seen == ["shooter", "rig"]


def test_a_placing_exit_is_flown_no_faster_than_it_says_next_to_a_shooter():
    from cortex.concept import verdict
    from cortex.concept.field import markers
    cols, _ = verdict._columns("reefscape_2025")
    mark = markers.load("reefscape_2025")[cols["net"]["marker"]]
    found = reach.search(b1(), None, mark, "reefscape_2025")
    arm = [h for h in found["clean"] if h[3].startswith("arm_")]
    assert all(h[1] <= 1.0 + 1e-9 for h in arm)
    assert any(h[3].startswith("back_") for h in found["clean"])   # the shooter reaches the net
