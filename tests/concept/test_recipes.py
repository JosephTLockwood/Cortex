# ruff: noqa: E501  (CX lines are one line each)
"""Shooter recipes, not blocks (pieces plan step 3). Recorded in Onshape from our own shooter example's keys
(docs/shooter_concept_example.md, "S drum"), no reference robot's numbers: `b3_template` builds them as the shooter
template (`cxConcept`), `b3_rig` as rig pieces (the B2 intake and hopper and the `cxHoodShooter` recipe, the hopper's
feeder met to the recipe's entry). `b3_elevator` is a check of the pieces: a `cxRollerBox` on an elevator's carriage,
its own made-up numbers. The archetype bench compares each recipe with the template in one context (`recipe_*`)."""
import re
from pathlib import Path

import numpy as np
import pytest
from cortex.concept import cx, verdict
from cortex.concept.flight import reach

DATA = Path(__file__).parent / "data"


def text(name: str) -> str:
    return (DATA / name).read_text(encoding="utf-8")


def lines(name: str) -> list[str]:
    return [ln.strip() for ln in text(name).splitlines() if ln.strip().startswith("CX ")]


def starting(ls: list[str], *heads: str) -> list[str]:
    return [ln for ln in ls if ln.startswith(heads)]


TEMPLATE, RIG, ELEV = "b3_template_cx.txt", "b3_rig_cx.txt", "b3_elevator_cx.txt"


def test_the_rig_prints_the_templates_exits_setting_for_setting():
    t, r = cx.parse(text(TEMPLATE)), cx.parse(text(RIG))
    # template hood_<deg> against the rig's <exit>_<pose>@<deg>: the same settings, nothing more
    want = {n.removeprefix("hood_"): e for n, e in t.settings.items()}
    got = {n.removeprefix("shooter_score@"): e for n, e in r.settings.items()}
    assert len(want) == 10 and set(got) == set(want)
    worst_in = worst_deg = 0.0
    for v, e in want.items():
        f = got[v]
        assert f.lanes == e.lanes == [1, 2, 3, 4] and f.speed == e.speed == 8
        worst_in = max(worst_in, float(np.abs(f.p - e.p).max()) / 0.0254)
        worst_deg = max(worst_deg, float(np.degrees(np.arccos(np.clip((f.d * e.d).sum(1), -1, 1))).max()))
    assert worst_in < 0.01 and worst_deg < 0.1


def test_the_hood_is_a_real_joint_and_its_settings_are_aim_values():
    r = cx.parse(text(RIG)).rig
    j = r.joints["shooter.hood"]
    assert j.kind == "revolute" and j.parent == "robot"
    # the template's hood: 60 at score, stowed at the lowest top (85), and only the three poses: no pose per setting
    assert j.values == {"stow": 85, "intake": 60, "score": 60}
    assert r.exits["shooter"]["aim"] == "shooter.hood"
    assert r.pose_of("shooter_score@45") == "score" and r.aim_of("shooter_score@45") == ("shooter.hood", 45.0)
    assert starting(lines(RIG), "CX poses ") == ["CX poses list:stow,intake,score shown:score"]
    (h,) = [ln for ln in lines(RIG) if ln.startswith("CX hold arch:shooter ")]
    assert "joint:shooter.hood" in h and h.endswith("kind:shot")


def test_the_hopper_meets_the_recipes_entry_as_it_met_the_template_shooter():
    keep = ("CX arch hopper ", "CX handoff ", "CX check hopper ")
    got, want = starting(lines(RIG), *keep), starting(lines(TEMPLATE), *keep)
    assert len(want) == 4 and got == want
    assert "CX handoff hopper.handoff_out->shooter.handoff_in gap_in:0 dx_in:0 dy_in:0 dz_in:0 turn_deg:39 OK" in got


def test_the_recipes_print_their_own_line():
    (h,) = starting(lines(RIG), "CX recipe ")
    assert h.startswith("CX recipe name:shooter kind:hood on_joint:robot aim:shooter.hood lanes:4") and "settings:10" in h
    (b,) = starting(lines(ELEV), "CX recipe ")
    assert b.startswith("CX recipe name:box kind:rollers on_joint:elevator.lift aim:box.pivot lanes:2") and "settings:6" in b


def test_a_roller_box_rides_the_elevator_carriage():
    c = cx.parse(text(ELEV))
    r = c.rig
    j = r.joints["box.pivot"]
    assert j.kind == "revolute" and j.parent == "elevator.lift"
    assert j.values == {"stow": 20, "low": 50, "high": 40}
    # 6 box angles at each of the two shooting poses
    assert len(c.settings) == 12 and {r.pose_of(n) for n in c.settings} == {"low", "high"}
    # same box angle, the lift 20 in higher: the exits 20 in higher, nothing else moved
    lo, hi = c.settings["box_low@50"], c.settings["box_high@50"]
    assert np.allclose(hi.p - lo.p, [0, 0, 20 * 0.0254], atol=2e-4) and np.allclose(hi.d, lo.d, atol=1e-4)
    # the box's links stand at the aim value: reach sees the box turn
    a, _ = reach.rig_points(c, "box_high@20")
    b, _ = reach.rig_points(c, "box_high@70")
    assert a.shape == b.shape and not np.allclose(a, b)
    assert re.search(r"^CX hold arch:box joint:box\.pivot .*poses:low,high kind:shot$", text(ELEV), re.M)


@pytest.mark.parametrize("name", [RIG, ELEV])
def test_verdict_judges_a_recipe_shooter_by_its_arcs(monkeypatch, name):
    # a release point that shoots sends the concept to its arcs, so the intake's mouth hold (speed 0) is never tried
    # as a place by the capability table (parked in B2, checked here)
    seen = []
    monkeypatch.setattr(verdict, "_columns", lambda game: ({"hub": {"use": "target", "marker": "hub"}}, {}))
    monkeypatch.setattr(verdict, "_shooter", lambda *a: seen.append("shooter") or [])
    monkeypatch.setattr(verdict, "_rig", lambda *a: seen.append("rig") or [])
    verdict.judge(text(name), "g", {"score": ["hub"]}, None)
    assert seen == ["shooter"]


def test_the_benches_pass_with_a_case_per_recipe():
    bench = lines("b3_archetype_bench_cx.txt")
    assert "CX bench archetypes cases_pass:34/34" in bench
    cases = [ln for ln in bench if ln.startswith("CX bench recipe_")]
    assert len(cases) == 4 and all(ln.endswith(" PASS") for ln in cases)
    assert any("worst_in:0 worst_deg:0" in ln for ln in cases if "recipe_hood_exits" in ln)
    joints = lines("b3_joint_bench_cx.txt")
    assert "CX bench joints cases_pass:40/40" in joints


def test_a_rollers_box_is_its_cylinder_not_padded_at_its_ends():
    # the rig boxed a roller with its radius added along its axle too (since 2026-12-12): the shooter example's 23.64 in
    # flywheel read 28.77 in, 1.88 in past a 25 in frame's sides. Rebuilt after the fix, only that box and the side
    # overhang it made change
    old, new = lines(RIG), lines("b3_rig_rollerfix_cx.txt")
    changed = [(a, b) for a, b in zip(old, new, strict=True) if a != b]
    assert {a.split(" ", 2)[1] for a, _ in changed} == {"link", "envelope"} and len(changed) == 4
    (box,) = [ln for ln in new if ln.startswith("CX link name:roller.shooter_flywheel ")]
    assert "box_in:-10.5625,-11.82,10.4375,-5.4375,11.82,15.5625 " in box
    assert all(" side_past_frame_in:0 " in ln for ln in new if ln.startswith("CX envelope "))
    bench = lines("b3_joint_bench_rollerfix_cx.txt")
    assert "CX bench joints cases_pass:41/41" in bench
    assert any(ln.startswith("CX bench rig_roller_box ") and ln.endswith(" PASS") for ln in bench)


def test_a_piece_wider_than_the_hopper_bin_holds_none_there():
    # C1F: the hopper's volume rule counted 3 algae in a bin shorter than one ball; it now checks the piece fits.
    # The archetype bench in Onshape (work document, tab "C1F bench"), every other line as B3's
    bench = lines("c1f_archetype_bench_cx.txt")
    assert "CX bench archetypes cases_pass:35/35" in bench
    wide = next(ln for ln in bench if " hopper_piece_wider " in ln)
    assert "bin:0 feeder:3 bin_by_volume:6" in wide and wide.endswith("PASS")
    old = {ln for ln in lines("b3_archetype_bench_cx.txt") if "cases_pass" not in ln}
    new = {ln for ln in bench if "cases_pass" not in ln and "hopper_piece_wider" not in ln}
    assert new == old
