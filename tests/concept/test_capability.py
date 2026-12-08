"""Phase 4b, part 1: the capability table (cortex.concept.capability) and its checks, on the REEFSCAPE dry run's
its exits), with known answers."""
from pathlib import Path

import numpy as np
import pytest
from cortex.concept import capability, cx, rig
from cortex.concept.field import markers

GAME = "reefscape_2025"
DATA = Path(__file__).parent / "data"


def concept(name: str) -> cx.Concept:
    return cx.parse((DATA / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def field():
    from cortex.concept import field as fld
    return fld.load(GAME)[0]


@pytest.fixture(scope="module")
def marks():
    return markers.load(GAME)


def test_a_trapezoidal_profile_has_known_times():
    assert rig.profile_seconds(34.15, 400, 200) == pytest.approx(0.5844, abs=1e-4)
    # long enough to cruise: 300 in at 400 in/s^2, 200 in/s = 300 / 200 + 200 / 400 = 2.0 s
    assert rig.profile_seconds(300, 400, 200) == pytest.approx(2.0)
    assert rig.profile_seconds(90, 600) == pytest.approx(2 * np.sqrt(90 / 600))


    assert (r.joints["arm.pivot"].accel, r.joints["arm.pivot"].vel) == (600, 1000)
    assert (r.joints["tele.lift"].accel, r.joints["tele.lift"].vel) == (400, 200)
    t, how = r.joint_seconds("tele.lift", 5.6, 39.75)
    assert t == pytest.approx(0.5844, abs=1e-3) and "profile 400 in/s^2, the block's" in how
    # the station to L4: the slide is the slowest, at its profile (the motors alone take about 0.3 s)
    assert r.move_seconds("intake", "l4")["t_s"] == pytest.approx(0.5844, abs=1e-3)


def test_a_concept_without_caps_takes_the_packs_default():
    motor, _ = r.joint_seconds("tele.lift", 0, 60)
    r.accel_default = capability.accel_defaults(GAME)
    assert r.accel_default == {"revolute": 600, "prismatic": 400}
    t, how = r.joint_seconds("tele.lift", 0, 60)
    assert t == pytest.approx(max(motor, 2 * np.sqrt(60 / 400))) and "the pack's default" in how


def test_the_columns_are_every_target_and_pickup_the_pack_names(marks):
    cols = capability.columns(marks)
    assert [c["label"] for c in cols] == ["reef_l4", "reef_l3", "reef_l2", "reef_l1", "processor", "net",
                                          "coral_station", "floor_coral", "reef_algae_high", "reef_algae_low"]
    assert {c["label"]: c["piece"] for c in cols}["reef_algae_low"] == "algae"


def test_the_hold_lines_put_the_coral_where_the_place_check_does(marks):
    hs = {(h.pose, h.piece): h for h in capability.held(c, GAME, marks)}
    l2 = hs[("l2", "coral")]
    assert np.allclose(l2.front, [22.5965, 0, 35.435], atol=1e-3)                  # CX check place pose:l2 tip_in
    assert np.degrees(np.arcsin(-l2.way[2])) == pytest.approx(24, abs=0.01)         # piece_below_level_deg:24
    (_, front, _), (_, back, way) = l2.ends_at()
    assert np.linalg.norm(front - back) == pytest.approx(11.875) and way[0] < 0     # the other end leaves backward
    assert ("net", "algae") in hs and ("net", "coral") not in hs


def test_a_hold_read_off_an_exit_gives_that_exit_back(marks):
    hs = capability.holds_of(c)
    assert {h["joint"] for h in hs} == {"wrist.pivot"} and {h["ends"] for h in hs} == {"front"}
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


    for lvl in ("reef_l2", "reef_l3", "reef_l4"):
        for side in ("front", "back"):
            assert d[lvl][side], (lvl, side)
    assert d["reef_l2"]["back"]["end"] == "back"                # the coral's other end: passing through
    for col, side in (("net", "front"), ("processor", "front"), ("floor_coral", "front"),
                      ("coral_station", "front"), ("reef_algae_high", "front"), ("reef_algae_low", "front")):
        cell = d[col][side]
        assert cell and cell.get("ok", True), (col, side, cell)
    has = {(k, s) for k, v in e.items() for s, c in v.items() if c and c.get("ok", True)}
    assert has == {("reef_l2", "front"), ("reef_l3", "front"), ("reef_l4", "front"), ("coral_station", "front")}
