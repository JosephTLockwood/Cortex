"""Phase 4b, part 1: the capability table (cortex.concept.capability) and its checks, on a generic elevator and arm
(`elevator_arm_cx.txt`, the blocks' own output with the piece held along the claw) and a telescope's rig. No real
robot is recorded here: the answers are the pack's markers and the blocks' numbers."""
from pathlib import Path

import numpy as np
import pytest
from cortex.concept import capability, cx, rig
from cortex.concept.field import markers

GAME = "reefscape_2025"
DATA = Path(__file__).parent / "data"


def concept(name: str, piece_deg: float | None = None) -> cx.Concept:
    text = (DATA / name).read_text(encoding="utf-8").replace("\r", "")
    if piece_deg is not None:
        from test_rig import with_axis
        text = with_axis(text, piece_deg)
    return cx.parse(text)


@pytest.fixture(scope="module")
def field():
    from cortex.concept import field as fld
    return fld.load(GAME)[0]


@pytest.fixture(scope="module")
def marks():
    return markers.load(GAME)


def test_a_trapezoidal_profile_has_known_times():
    # 34.15 in at 400 in/s^2, 200 in/s: never reaches 200 (100 in to get there), so 2 sqrt(34.15 / 400) = 0.584 s
    assert rig.profile_seconds(34.15, 400, 200) == pytest.approx(0.5844, abs=1e-4)
    # long enough to cruise: 300 in at 400 in/s^2, 200 in/s = 300 / 200 + 200 / 400 = 2.0 s
    assert rig.profile_seconds(300, 400, 200) == pytest.approx(2.0)
    assert rig.profile_seconds(90, 600) == pytest.approx(2 * np.sqrt(90 / 600))


def test_a_joint_with_caps_is_timed_on_them_and_one_without_takes_the_packs_default():
    r = rig.parse((DATA / "telescope_rig_cx.txt").read_text(encoding="utf-8").replace("\r", "").splitlines())
    motor, _ = r.joint_seconds("tele.lift", 0, 30)
    r.accel_default = capability.accel_defaults(GAME)
    assert r.accel_default == {"revolute": 600, "prismatic": 400}
    t, how = r.joint_seconds("tele.lift", 0, 30)
    assert t == pytest.approx(max(motor, 2 * np.sqrt(30 / 400))) and "the pack's default" in how
    r.joints["tele.lift"].accel, r.joints["tele.lift"].vel = 400, 200
    t, how = r.joint_seconds("tele.lift", 5.6, 39.75)
    assert t == pytest.approx(0.5844, abs=1e-3) and "profile 400 in/s^2, the block's" in how


def test_the_columns_are_every_target_and_pickup_the_pack_names(marks):
    cols = capability.columns(marks)
    assert [c["label"] for c in cols] == ["reef_l4", "reef_l3", "reef_l2", "reef_l1", "processor", "net",
                                          "coral_station", "floor_coral", "reef_algae_high", "reef_algae_low"]
    assert {c["label"]: c["piece"] for c in cols}["reef_algae_low"] == "algae"


def test_a_hold_read_off_an_exit_gives_that_exit_back(marks):
    c = concept("elevator_arm_cx.txt", 26)
    hs = capability.holds_of(c)
    assert {h["joint"] for h in hs} == {"arm.pivot"} and {h["ends"] for h in hs} == {"front"}
    assert {h["poses"] for h in hs[:3]} == {"l2", "l3", "l4"} and "intake" in hs[3]["poses"]
    got = {x.pose: x for x in capability.held(c, GAME, marks)}
    for ex in c.settings.values():
        pose = c.rig.pose_of(ex.setting)
        assert np.allclose(got[pose].front * 0.0254, ex.local_p[0], atol=1e-5)
        lead = ex.local_a[0] if ex.local_a[0] @ ex.local_d[0] >= 0 else -ex.local_a[0]
        assert np.allclose(got[pose].way, lead, atol=1e-5)


def test_a_seated_piece_marker_is_checked_on_its_radius(field, marks):
    from cortex.concept.field import radii
    m = {k: dict(v) for k, v in marks.items() if k.startswith("reef_algae")}
    assert all(ok for ok, _ in markers.check(field, m, radii(GAME)))
    low = m["reef_algae_low_pos_x"]
    low["centre"] = low["centre"] - 0.05 * low["entry"]
    bad = [line for ok, line in markers.check(field, m, radii(GAME)) if not ok]
    assert len(bad) == 1 and "not the piece's radius" in bad[0]


def test_the_table_says_what_a_generic_elevator_and_arm_can_do(field):
    cells = capability.table(concept("elevator_arm_cx.txt", 26), field, GAME, "X", cycles=False)["cells"]
    for lvl in ("reef_l2", "reef_l3", "reef_l4"):
        assert cells[lvl]["front"] and not cells[lvl]["back"], lvl     # a claw on one side scores on one side
    assert cells["reef_l4"]["front"]["short_in"] == pytest.approx(0, abs=0.01)
    assert cells["reef_l2"]["front"]["short_in"] > 0                  # let go short of the branch
    assert cells["coral_station"]["front"]["ok"]
    has = {(k, s) for k, v in cells.items() for s, c in v.items() if c and c.get("ok", True)}
    assert {k for k, _ in has} == {"reef_l2", "reef_l3", "reef_l4", "coral_station"}   # nothing else is reached


def test_a_shooter_concepts_stow_height_is_read_whatever_the_pose_case():
    # shooter concepts print the CxPose enum (pose:STOW), rig concepts lowercase (pose:stow)
    for pose in ("STOW", "stow"):
        text = (DATA / "archetypes_concept_cx.txt").read_text(encoding="utf-8")
        c = cx.parse(text + f"\nCX envelope pose:{pose} height_in:21.5 extension OK")
        assert capability._envelope(c, "height_in") == 21.5


def test_a_target_nothing_reaches_says_which_check_the_shots_got_furthest_through():
    # counts by WHY[1:]: wrong side, not lined up, too fast, no bore. Too fast is the furthest a shot gets (it was
    # lined up); the field in the way beats every free-flight reason (it would have scored)
    assert "faster than" in capability.miss_reason(np.array([5, 900, 3, 0]), 0)
    assert "never lined up" in capability.miss_reason(np.array([5, 900, 0, 0]), 0)
    assert "in the way" in capability.miss_reason(np.array([5, 900, 3, 0]), 2)
    assert capability.miss_reason(np.zeros(4, int), 0) == "never gets there"
