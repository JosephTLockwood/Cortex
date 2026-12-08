"""Phase 2: joints, the elevator and arm blocks, the turret as a yaw joint.

Recorded in Onshape ("Cortex Library" workspace, 2026-12-07): the joint bench (`joint_bench_cx.txt`) and the
REEFSCAPE-style concept at L4 (`reef_elevator_arm_cx.txt`). These tests rebuild the chain from the `CX joint` and
`CX link` lines alone, as docs/plan.md ("The CX joint / CX link format") says a reader must, and check it against
what the CAD printed.
"""

import re
from pathlib import Path

import numpy as np
import pytest
from cortex.calc.linear import linear
from cortex.concept import cx

DATA = Path(__file__).parent / "data"
PAIR = re.compile(r"(\w+):(\S+)")


def lines(name: str) -> list[str]:
    text = (DATA / name).read_text(encoding="utf-8").replace("\r", "")
    return [x for x in text.splitlines() if x.startswith("CX ")]


def vec(s: str) -> np.ndarray:
    return np.array([float(v) for v in s.split(",")])


def joints(cx_lines: list[str]) -> dict:
    """The joints in chain order: kind, parent joint, axis, origin, values per pose, follower table."""
    out = {}
    for ln in cx_lines:
        if not ln.startswith("CX joint "):
            continue
        f = dict(PAIR.findall(ln))
        j = {"kind": f["kind"], "parent": f["parent_joint"], "axis": vec(f["axis"]), "origin": vec(f["origin_in"]),
             "range": tuple(float(v) for v in f["range"].split("..")),
             "values": {k: float(v) for k, v in (p.split("=") for p in f["value"].split(","))}}
        if "follows" in f:
            j["follows"] = f["follows"]
            j["table"] = [tuple(float(v) for v in p.split(":")) for p in f["table"].split(",")]
        assert j["parent"] == "robot" or j["parent"] in out, "a joint line comes after its parent's"
        out[f["name"]] = j
    return out


def links(cx_lines: list[str]) -> dict:
    out = {}
    for ln in cx_lines:
        if ln.startswith("CX link "):
            f = dict(PAIR.findall(ln))
            b = vec(f["box_in"])
            out[f["name"]] = {"joint": f["joint"], "lo": b[:3], "hi": b[3:]}
    return out


def values(js: dict, driven: dict) -> dict:
    v = {}
    for n, j in js.items():
        if "follows" in j:
            q, t = zip(*j["table"])
            v[n] = float(np.interp(v[j["follows"]], q, t))
        else:
            v[n] = driven.get(n, 0.0)
    return v


def screw(j: dict, q: float) -> np.ndarray:
    """4x4 homogeneous: turn q deg about the axis through the origin, or slide q in along the axis."""
    m = np.eye(4)
    a = j["axis"] / np.linalg.norm(j["axis"])
    if j["kind"] == "prismatic":
        m[:3, 3] = a * q
        return m
    t = np.radians(q)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    r = np.eye(3) + np.sin(t) * k + (1 - np.cos(t)) * k @ k
    m[:3, :3] = r
    m[:3, 3] = j["origin"] - r @ j["origin"]
    return m


def place(js: dict, v: dict, name: str) -> np.ndarray:
    if name == "robot":
        return np.eye(4)
    return place(js, v, js[name]["parent"]) @ screw(js[name], v[name])


def at(m: np.ndarray, p: np.ndarray) -> np.ndarray:
    return m[:3, :3] @ p + m[:3, 3]


def pose_values(js: dict, pose: str) -> dict:
    return values(js, {n: j["values"][pose] for n, j in js.items()})


REEF = lines("reef_elevator_arm_cx.txt")


def test_the_joint_bench_passes():
    got = lines("joint_bench_cx.txt")
    assert got[0] == "CX bench joints cases_pass:26/26"
    cases = [x for x in got if re.match(r"CX bench \w+ got:", x)]
    assert len(cases) == 26 and all(x.endswith(" PASS") for x in cases)
    # the plan's example line, '=' kept (the page helper posts the notices raw)
    assert any("value:stow=0,intake=0,l4=46" in x for x in cases)


def test_the_chain_rebuilds_from_the_lines_alone():
    js = joints(REEF)
    assert list(js) == ["elevator.lift", "elevator.stage2", "arm.pivot", "wrist.pivot"]
    lk = links(REEF)
    wrist_eff = lk["wrist.effector"]
    tip_home = js["wrist.pivot"]["origin"] + np.array([wrist_eff["hi"][0], 0, 0])
    places = {}
    for ln in REEF:
        m = re.match(r"CX check place pose:(\w+) tip_in:(\S+)", ln)
        if m:
            places[m[1]] = vec(m[2])
    assert set(places) == {"l2", "l3", "l4"}
    for pose, want in places.items():
        got = at(place(js, pose_values(js, pose), "wrist.pivot"), tip_home)
        assert np.allclose(got, want, atol=1e-3), pose


def test_the_shown_pose_connectors_match_the_chain():
    js = joints(REEF)
    v = pose_values(js, "l4")
    conn = {m[1]: vec(m[2]) for m in (re.match(r"CX conn (\S+) p_in:(\S+)", x) for x in REEF) if m}
    # the carriage connector moves with the lift; the arm's tip is the wrist's pivot
    assert np.allclose(at(place(js, v, "arm.pivot"), js["wrist.pivot"]["origin"]), conn["arm.tip"], atol=1e-3)
    assert np.allclose(conn["wrist.pivot"], conn["arm.tip"], atol=1e-3)
    assert np.isclose(conn["elevator.carriage"][2] - 11, js["elevator.lift"]["values"]["l4"], atol=1e-3)


def test_cascade_stage_follows_at_half_the_carriage():
    js = joints(REEF)
    s2 = js["elevator.stage2"]
    assert s2["follows"] == "elevator.lift"
    for pose, q in js["elevator.lift"]["values"].items():
        assert s2["values"][pose] == pytest.approx(q / 2, abs=1e-3)


def test_every_check_at_every_pose():
    poses = dict(PAIR.findall(next(x for x in REEF if x.startswith("CX poses "))))["list"].split(",")
    assert poses == ["stow", "intake", "l2", "l3", "l4"]
    moves = len(poses)  # consecutive poses and back to the first
    for pose in poses:
        assert any(x.startswith(f"CX check elevator pose:{pose} ") for x in REEF)
        assert any(x.startswith(f"CX envelope pose:{pose} ") for x in REEF)
        assert any(x.startswith(f"CX mass pose:{pose} ") for x in REEF)
        for arm in ("arm", "wrist"):
            assert sum(x.startswith(f"CX check {arm} pose:{pose} ") for x in REEF) == 2  # angle, tip and reach
    for arm in ("arm", "wrist"):
        assert any(x.startswith(f"CX check {arm} torque ") for x in REEF)
    sweeps = [dict(PAIR.findall(x)) for x in REEF if x.startswith("CX sweep ")]
    froms = [f["from"] + ">" + f["to"] for f in sweeps]
    assert froms == [f"{a}>{b}" for a, b in zip(poses, poses[1:] + poses[:1])]
    assert sum(x.startswith("CX move ") for x in REEF) == moves
    assert not [x for x in REEF if "WARNING" in x]


def sweep_steps(js: dict, a: str, b: str) -> list[dict]:
    """The FeatureScript's rule: 2.5 deg or 0.5 in on the longest driven joint, at most 24 steps."""
    n = 1
    for j in js.values():
        if "follows" not in j:
            step = 2.5 if j["kind"] == "revolute" else 0.5
            n = max(n, int(np.ceil(abs(j["values"][b] - j["values"][a]) / step - 1e-9)))
    n = min(n, 24)
    return [values(js, {k: j["values"][a] + (j["values"][b] - j["values"][a]) * i / n for k, j in js.items()})
            for i in range(n + 1)]


def test_the_sweep_lines_agree_with_the_chain():
    """Each `CX sweep` line's height and extension, recomputed from the joint and link lines at the same steps."""
    js, lk = joints(REEF), links(REEF)
    body = {n: lnk for n, lnk in lk.items() if not n.startswith("frame.")}
    for ln in (x for x in REEF if x.startswith("CX sweep ")):
        f = dict(PAIR.findall(ln))
        steps = sweep_steps(js, f["from"], f["to"])
        assert int(f["steps"]) == len(steps) - 1
        top, ext = [], []
        for v in steps:
            pts = []
            for lnk in body.values():
                o = np.zeros(3) if lnk["joint"] == "robot" else js[lnk["joint"]]["origin"]
                m = place(js, v, lnk["joint"])
                for c in np.array(np.meshgrid(*zip(lnk["lo"], lnk["hi"]))).T.reshape(-1, 3):
                    pts.append(at(m, o + c))
            pts = np.array(pts)
            top.append(pts[:, 2].max())
            ext.append(max(np.abs(pts[:, 0]).max(), np.abs(pts[:, 1]).max()) - 13)
        assert max(top) == pytest.approx(float(f["height_in"]), abs=1e-3)
        assert top[int(f["height_at"])] == pytest.approx(max(top), abs=1e-3)
        assert max(ext) == pytest.approx(float(f["extension_in"]), abs=1e-3)
        assert ext[int(f["extension_at"])] == pytest.approx(max(ext), abs=1e-3)
        assert f["joints"] == "OK" and float(f["link_clear_in"]) > 0 and ln.endswith(" OK")


def test_the_links_stay_inside_their_limits_at_every_pose():
    """What phase 3 will do between poses, here at the poses: the links' height and extension from the lines."""
    js, lk = joints(REEF), links(REEF)
    lim = dict(PAIR.findall(next(x for x in REEF if x.startswith("CX limits "))))
    assert lim["height_max_in"] == "none"
    for pose in js["elevator.lift"]["values"]:
        v = pose_values(js, pose)
        pts = []
        for name, lnk in lk.items():
            if name.startswith("frame.bumper"):
                continue
            o = np.zeros(3) if lnk["joint"] == "robot" else js[lnk["joint"]]["origin"]
            m = place(js, v, lnk["joint"])
            for c in np.array(np.meshgrid(*zip(lnk["lo"], lnk["hi"]))).T.reshape(-1, 3):
                pts.append(at(m, o + c))
        pts = np.array(pts)
        env = next(x for x in REEF if x.startswith(f"CX envelope pose:{pose} "))
        f = dict(PAIR.findall(env))
        assert pts[:, 2].max() == pytest.approx(float(f["height_in"]), abs=1e-3)
        assert pts[:, 0].max() - 13 == pytest.approx(float(f["front_past_frame_in"]), abs=1e-3)


def test_the_elevator_time_agrees_with_recalc():
    """The block's move (no controller, 80 A stator) against ReCalc's closed-loop simulation (cortex.calc)."""
    # the longest upward move is l3 to l4 (the moves are consecutive poses): 26.13 to 45.36 in, 19.23 in
    move = next(x for x in REEF if x.startswith("CX move from:l3 to:l4 "))
    t = float(re.search(r"elevator\.lift:(\S+)", move)[1])
    hold = dict(PAIR.findall(next(x for x in REEF if x.startswith("CX check elevator hold "))))
    r = linear("Kraken X60", "5:1", "1.757 in", f"{hold['load_lb']} lb", quantity=2, cascade=True, travel="19.23 in")
    assert r.travel.reached
    assert t == pytest.approx(r.travel.seconds, rel=0.15)


def test_the_tips_go_to_fly_as_exits():
    c = cx.parse("\n".join(REEF))
    assert set(c.settings) == {"wrist_l2", "wrist_l3", "wrist_l4"}
    # field frame: L2 and L3 placed along the branch (REEFSCAPE red_reef_f1_a_l2 entry -0.818, 0, -0.575)
    assert np.allclose(c.settings["wrist_l2"].d[0], [-0.8183, 0.0003, -0.5748], atol=0.002)
    assert np.allclose(c.settings["wrist_l4"].p[0], [5.0645, -0.1643, 1.8282], atol=0.002)


def test_the_turret_is_a_yaw_joint():
    bench = lines("joint_bench_cx.txt")
    got = [x.replace("CX bench turret ", "CX ") for x in bench if x.startswith("CX bench turret ")]
    js = joints(got)
    t = js["shooter.turret"]
    assert t["kind"] == "revolute" and np.allclose(t["axis"], [0, 0, 1])
    assert t["values"] == {"stow": 0.0, "intake": 0.0, "score": 30.0}
    assert t["range"] == (-200.0, 200.0)
    assert any(x.startswith("CX check turret need_deg:30 yaw_deg:30 ") and x.endswith(" OK") for x in got)
    # the reach search still reads the old line
    tur = next(x for x in got if x.startswith("CX arch turret "))
    assert "yaw_deg:30" in tur and "travel_deg:-200..200" in tur
