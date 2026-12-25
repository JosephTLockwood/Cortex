"""The local draft (roadmap Q1) against Onshape's own recorded builds: the joints and boxes made from a search result's
sizes, every recorded sweep, and the SolidCraft model's corners (skipped where SolidCraft is not installed)."""
import json
import subprocess
from pathlib import Path

import numpy as np
import pytest
from cortex.concept import draft, launch, search
from cortex.concept import rig as rigs

DATA = Path(__file__).parent / "data"
REEFSCAPE = search.Rules(42.0, 18.0, 0.0, None)
SWEPT = ["b1_exits", "b2_pieces", "b3_elevator", "b3_rig", "b3_rig_rollerfix", "b6_limits", "b7_spp_check",
         "b8_sp_tilt", "c1_a_lift_arm_coral", "c1_a_lift_arm", "c1_b_lean_lift", "c1_d_tele_arm", "c1r_a_lift_claw",
         "c1r_b_lean_box", "c1r_c_pivot_arm", "c1r_e_trough_chute", "c3_example", "elevator_arm", "telescope_rig"]


def load(name: str) -> rigs.Rig | None:
    return rigs.parse([ln.strip() for ln in (DATA / f"{name}_cx.txt").read_text(encoding="utf-8").splitlines()])


def recorded(s: dict, key: str) -> float:
    return np.inf if s[key] == "none" else float(s[key])


@pytest.mark.parametrize("name", SWEPT)
def test_the_librarys_way_repeats_every_recorded_sweep(name):
    r = load(name)
    assert r.sweeps
    for s in r.sweeps:
        m = draft.sweep(r, s["from"], s["to"], library=True)
        got = {**{f"{k}_clear_in": v for k, v in m.clear.items()}, "height_in": m.height, "extension_in": m.extension}
        for k, v in got.items():
            assert v == pytest.approx(recorded(s, k), abs=0.003), (s["from"], s["to"], k)


def onshape_found(s: dict) -> set[str]:
    """What a recorded sweep warns of, without the overlaps under 0.001 in that are only rounding."""
    out = {k for k in draft.KINDS if recorded(s, f"{k}_clear_in") < -1e-3}
    return out | ({"extension"} if "past the frame" in s["why"] else set())


# collisions Onshape missed (its sweep stops looking once a clearance is 0): (recording, from, to) -> what
MISSED = {("c1r_c_pivot_arm", "intake", "reef_l2"): {"link"}}


@pytest.mark.parametrize("name", [n for n in SWEPT if n.startswith("c1r_")])
def test_c1rs_concepts_have_the_collisions_onshape_found_and_no_false_ones(name):
    r = load(name)
    for s in r.sweeps:
        m = draft.sweep(r, s["from"], s["to"])
        assert m.problems == onshape_found(s) | MISSED.get((name, s["from"], s["to"]), set()), (s["from"], s["to"])
        if "link" in onshape_found(s):
            assert m.pair == s["pair"]


def test_the_missed_collision_is_real():
    """C at its intake pose, no sweep needed: a point of the wrist's effector is inside the arm's beam."""
    r = load("c1r_c_pivot_arm")
    v = r.pose_values("intake")
    beam, eff = r.links["arm.beam"], r.links["wrist.effector"]
    x, y, z = (np.linspace(eff.lo[i], eff.hi[i], 13) for i in range(3))
    p = np.array(np.meshgrid(x, y, z)).T.reshape(-1, 3) + r.joints[eff.joint].origin
    to_beam = np.linalg.inv(r.place(v, beam.joint)) @ r.place(v, eff.joint)
    q = p @ to_beam[:3, :3].T + to_beam[:3, 3] - r.joints[beam.joint].origin
    assert ((q > beam.lo) & (q < beam.hi)).all(1).any()


def test_a_touch_does_not_hide_a_later_overlap():
    """b3_rig: Onshape passed the move into `score` and warned on the move out of it, from the same place."""
    r = load("b3_rig")
    into, out = (next(s for s in r.sweeps if s[k] == "score") for k in ("to", "from"))
    assert into["ok"] and not out["ok"]
    assert draft.sweep(r, into["from"], "score", library=True).ok
    m = draft.sweep(r, into["from"], "score")
    assert m.problems == {"link"} and m.clear["link"] == pytest.approx(float(out["link_clear_in"]), abs=0.003)


def test_a_fixed_shooter_has_no_rig():
    assert load("c1r_d_algae_shooter") is None


# --- a search result to a rig, against the build of its keys ---------------------------------------------------

def result(family: str, sizes: dict, r: rigs.Rig) -> search.Result:
    """A search result with these sizes, its joint values the recording's."""
    ch = search.Chain(family, search.Frame(), REEFSCAPE)
    own = {j.name: f"{j.name}.{'lift' if j.kind == 'slide' else 'pivot'}" for j in ch.parts if j.kind != "fixed"}
    return search.Result(family, sizes, {p: {k: r.joints[n].values[p] for k, n in own.items()} for p in r.poses},
                         {}, 0.0, 0.0)


BUILT = [
    ("b7_spp_check", "S-P-P", {"elevator.x": 0, "arm.dx": 4, "arm.dz": 6, "arm.length": 14, "wrist.length": 12}),
    ("b8_sp_tilt", "S-P", {"elevator.x": 3, "elevator.tilt": 5, "arm.dx": 3, "arm.dz": 7, "arm.length": 16}),
    ("c1_d_tele_arm", "P-S-P", {"arm.x": 8, "arm.z": 10, "telescope.tube": 32, "wrist.dx": 0, "wrist.length": 14}),
    ("c1r_c_pivot_arm", "P-P-P", {"arm.x": 8, "arm.z": 30, "arm.length": 20, "elbow.length": 20,
                                  "wrist.length": 8}),
]


@pytest.mark.parametrize("name, family, sizes", BUILT)
def test_a_search_result_makes_the_joints_and_boxes_onshape_built(name, family, sizes):
    want = load(name)
    got = draft.from_result(result(family, sizes, want), search.Frame(), REEFSCAPE)
    assert set(got.links) == set(want.links) and set(got.joints) == set(want.joints)
    for n, k in want.links.items():
        assert got.links[n].joint == k.joint
        assert np.allclose([got.links[n].lo, got.links[n].hi], [k.lo, k.hi], atol=1e-3), n
    for n, j in want.joints.items():
        g = got.joints[n]
        assert (g.kind, g.parent, g.follows) == (j.kind, j.parent, j.follows)
        assert np.allclose(g.origin, j.origin, atol=1e-3) and np.allclose(g.axis, j.axis, atol=1e-4), n
        assert g.values == pytest.approx(j.values, abs=1e-3)
        assert np.allclose(g.range, j.range, atol=1.01 if j.kind == "prismatic" else 1e-6), n
    assert got.limits == pytest.approx(want.limits)


def test_a_fixed_box_effector_is_built_as_onshape_built_it():
    """C1R B, the S-F shape; the funnel added by hand is not the search's."""
    want = load("c1r_b_lean_box")
    lift = want.joints["elevator.lift"].values
    sizes = {"elevator.x": -6, "elevator.tilt": 25, "effector.dx": 3, "effector.dz": 4, "effector.length": 8,
             "effector.deg": -37.5}
    res = search.Result("S-F", sizes, {p: {"elevator": v} for p, v in lift.items()}, {}, 0.0, 0.0)
    got = draft.from_result(res, search.Frame(), REEFSCAPE)
    assert set(want.links) - set(got.links) == {"plate.funnel_floor"}
    for n, k in got.links.items():
        assert np.allclose([k.lo, k.hi], [want.links[n].lo, want.links[n].hi], atol=1e-3), n


# --- the SolidCraft model --------------------------------------------------------------------------------------

def test_stops_come_after_every_joint():
    """A joint given stops that leave out 0 moves its part; one made after it would then start in the wrong place."""
    ids = [c["command"] for c in draft.commands(load("c1r_c_pivot_arm"))]
    assert max(i for i, c in enumerate(ids) if c == "joint.create") < ids.index("joint.limits")


@pytest.mark.skipif(launch.solidcraft() is None, reason="SolidCraft is not installed")
@pytest.mark.parametrize("name", ["c1r_a_lift_claw", "c1r_c_pivot_arm", "c1_d_tele_arm"])
def test_solidcraft_poses_the_model_as_the_rig_does(name, tmp_path):
    r = load(name)
    todo, at = draft.commands(r), []
    for p in r.poses:
        todo += [{"command": "joint.drive", "params": {"joint": j.name, "value": draft._drive(r, j, p), "quiet": True}}
                 for j in r.driven()]
        at.append(len(todo))
        todo.append({"command": "component.list", "params": {"compact": True}})
    (tmp_path / "in.json").write_text(json.dumps(todo), encoding="utf-8")
    subprocess.run([launch.solidcraft(), "run", str(tmp_path / "in.json"), "--results", "--json-out",
                    str(tmp_path / "out.json")], check=True, capture_output=True, timeout=120)
    found = json.loads((tmp_path / "out.json").read_text(encoding="utf-8"))
    found = found["results"] if isinstance(found, dict) else found
    for p, i in zip(r.poses, at, strict=True):
        got = found[i].get("result", found[i])
        place = {o["name"].split(":")[0]: np.array(o.get("transform", np.eye(4)), float).T
                 for c in got["components"] for o in c["occurrences"]}
        for n, k in r.links.items():
            origin = np.zeros(3) if k.joint == "robot" else r.joints[k.joint].origin
            home = (np.array(np.meshgrid(*zip(k.lo, k.hi, strict=True))).T.reshape(-1, 3) + origin) * draft.MM
            m = place[k.joint.replace(".", "_")]
            assert np.allclose((home @ m[:3, :3].T + m[:3, 3]) / draft.MM, r.corners(n, r.pose_values(p)),
                               atol=1e-6), (p, n)


def test_search_drafts_its_best_in_json_too(capsys, monkeypatch):
    from cortex.concept.__main__ import main
    monkeypatch.setattr(launch, "solidcraft", lambda: None)
    main(["search", "--game", "reefscape_2025", "--profiles", str(DATA / "search_slices.json"), "--targets",
          "reef_l2,reef_l3,reef_l4", "--families", "S-P,P", "--tilts", "5", "--json", "--draft"])
    shapes = {s["family"]: s for s in json.loads(capsys.readouterr().out)}
    assert "no collision found" in "\n".join(shapes["S-P"]["draft"]) and "draft" not in shapes["P"]


def test_draft_reads_a_concepts_lines(capsys, monkeypatch):
    from cortex.concept.__main__ import main
    monkeypatch.setattr(launch, "solidcraft", lambda: None)
    assert main(["draft", "--file", str(DATA / "c1r_c_pivot_arm_cx.txt")]) == 0
    assert "arm.beam and wrist.effector pass 0.75 in" in capsys.readouterr().out
    assert main(["draft", "--file", str(DATA / "c1r_d_algae_shooter_cx.txt")]) == 1
