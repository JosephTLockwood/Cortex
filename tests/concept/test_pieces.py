# ruff: noqa: E501  (CX lines are one line each)
"""The intake and hopper as rig pieces (pieces plan step 2). Recorded in Onshape from our own shooter example's keys
(docs/shooter_concept_example.md, "S drum"), no reference robot's numbers: `b2_template` builds them as the shooter
template (`cxConcept`), `b2_pieces` builds the same keys' intake and hopper as rig pieces (`cxRigConceptBuild` with
`d.intake` and `d.hopper`, the feeder met to the template shooter's entry). The archetype bench builds both from its
own keys in one context and compares the lines (`pieces_*` cases)."""
from pathlib import Path

import numpy as np
from cortex.concept import rig as rigmod
from cortex.concept.cx import PAIR

DATA = Path(__file__).parent / "data"


def lines(name: str) -> list[str]:
    return [ln.strip() for ln in (DATA / name).read_text(encoding="utf-8").splitlines() if ln.strip().startswith("CX ")]


TEMPLATE = lines("b2_template_cx.txt")
PIECES = lines("b2_pieces_cx.txt")


def starting(ls: list[str], *heads: str) -> list[str]:
    return [ln for ln in ls if ln.startswith(heads)]


def test_the_pieces_print_the_templates_hopper_and_handoff_lines():
    keep = ("CX arch hopper ", "CX handoff ", "CX check hopper ")
    got, want = starting(PIECES, *keep), starting(TEMPLATE, *keep)
    assert len(want) == 4 and got == want
    assert "CX check hopper holds:18 preload:8 OK" in got


def test_the_pieces_print_the_templates_intake_checks():
    keep = ("CX check intake ", "CX motor intake")
    assert starting(PIECES, *keep) == starting(TEMPLATE, *keep) and starting(PIECES, "CX check intake ")


def test_the_intake_is_a_pivot_on_the_rig_with_its_links():
    r = rigmod.parse(PIECES)
    j = r.joints["intake.pivot"]
    assert j.kind == "revolute" and j.parent == "robot"
    assert j.values == {"stow": 100, "intake": -20, "score": 100}
    moving = {n for n, lk in r.links.items() if lk.joint == "intake.pivot"}
    assert moving == {"intake.arm_r", "intake.arm_l", "intake.roller", "intake.motor_roller"}
    fixed = {n for n, lk in r.links.items() if n.startswith(("intake.", "hopper.")) and lk.joint == "robot"}
    assert fixed == {"intake.tower_r", "intake.tower_l", "intake.motor_pivot",
                     "hopper.floor", "hopper.wall_r", "hopper.wall_l", "hopper.feeder", "hopper.motor_floor"}


def test_the_mouth_hold_lands_where_the_template_puts_the_mouth():
    r = rigmod.parse(PIECES)
    (h,) = [h for h in r.holds if h["arch"] == "intake"]
    assert h["joint"] == "intake.pivot" and h["poses"] == "intake" and h["length_in"] == "0"
    at = np.array([float(v) for v in h["at_in"].split(",")])
    way = np.array([float(v) for v in h["dir"].split(",")])

    def placed(pose):
        m = r.place(r.pose_values(pose), "intake.pivot")
        return m[:3, :3] @ at + m[:3, 3], m[:3, :3] @ way

    # at intake: on the floor (a piece's half height) under the roller, the piece moving straight in
    p, d = placed("intake")
    f = dict(PAIR.findall(starting(TEMPLATE, "CX arch intake ")[0]))
    roller_x = float(f["roller_at_intake_in"].split(",")[0])
    assert np.allclose(p, [roller_x, 0, 5.91 / 2], atol=1e-3) and np.allclose(d, [-1, 0, 0], atol=1e-3)
    # stowed: the template's own mouth connector (it prints it at the stow angle when the pose shown is SCORE)
    c = dict(PAIR.findall(starting(TEMPLATE, "CX conn intake.mouth ")[0]))
    p, d = placed("stow")
    assert np.allclose(p, [float(v) for v in c["p_in"].split(",")], atol=1e-3)
    assert np.allclose(d, [float(v) for v in c["d"].split(",")], atol=1e-3)


def test_the_archetype_bench_compares_pieces_and_template():
    bench = lines("b2_archetype_bench_cx.txt")
    assert "CX bench archetypes cases_pass:30/30" in bench
    cases = [ln for ln in bench if ln.startswith("CX bench pieces_")]
    assert len(cases) == 4 and all(ln.endswith(" PASS") for ln in cases)
