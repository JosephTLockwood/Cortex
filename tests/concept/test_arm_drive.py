"""T1: the low arm's drive in SolidCraft against docs/research/arm_drive_spec.md. Every expected number here was worked
out by hand from that page and the makers' sizes, not copied from the tool."""
import math

import pytest
from cortex.concept import arm_drive as a
from cortex.concept import kit, launch, side_view
from cortex.concept.sc_design import run

needs_app = pytest.mark.skipif(launch.solidcraft() is None, reason="SolidCraft is not installed")
# Screws by length. 3/8: 4 round each of 10 plugs. 1/2: 3 at the rail end of 4 tubes. 5/8: 3 at the plate end of 4 tubes
# and at both ends of the arm tube. 3/4: 4 in the gearbox (0.3125 grip). 7/8: the tightener (0.571 grip, 0.234 nut, 2
# threads: 0.868). 1: 4 sprocket bolts (0.618 grip: 0.915) and 4 stops (0.25 + 0.5 + 0.25).
BOUGHT = {"WCP-0252": 40, "WCP-0253": 12, "WCP-1631": 18, "WCP-0135": 4, "WCP-1463": 1, "WCP-0255": 8,
          "90631A411": 5, "WCP-0217": 4, "WCP-0307": 1, "WCP-0787": 2, "WCP-0788": 2, "WCP-0789": 2, "WCP-2067": 10,
          "WCP-0783": 3, "WCP-0799": 2, "WCP-1995": 1, "WCP-0578": 1, "R3-2RS": 1, "am-2371": 1, "WCP-0940": 1,
          "WCP-1476 + 2 x WCP-1475": 1, "WCP-2053, cut": 1, "WCP-1367, cut": 1, "#25 chain, 70 links": 1}
OURS = {f"{a.SEASON}-01": 2, f"{a.SEASON}-02": 2, f"{a.SEASON}-03": 1, f"{a.SEASON}-04": 1, f"{a.SEASON}-05": 1,
        f"{a.SEASON}-06": 4}


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("arm")
    run(a.draw(), None, folder / "plates.sc")
    return a.fit(folder / "plates.sc", folder / "arm.sc", folder / "lib"), folder


def bom(f):
    return {r["part_number"]: int(r.get("quantity") or r["count"]) for r in f.bom["rows"]}


def test_chain_centre_is_the_specs():
    assert pytest.approx(4.0959, abs=2e-4) == a.CENTRE
    where = math.radians(29.5)
    assert -8 + a.CENTRE * math.cos(where) == pytest.approx(-4.435, abs=1e-3)
    assert 3.135 + a.CENTRE * math.sin(where) == pytest.approx(5.152, abs=1e-3)


def places(k):
    return [(p.family, p.row, tuple(round(k.num(e), 4) for e in p.at)) for p in k.items]


@needs_app
def test_parts_list(built):
    f, _ = built
    assert f.problems == []
    assert bom(f) == {**BOUGHT, **OURS}


@needs_app
def test_laser_files(built):
    f, folder = built
    out = {n: kit.read_dxf(p) for n, p in a.lasers(f, folder / "arm.sc", folder / "laser").items()}
    holes, (wide, high), edges = out["Arm plate left"]
    assert holes == [0.201] * 7 + [1.125] and edges == 7
    assert wide[1] - wide[0] == pytest.approx(19.3) and high[1] - high[0] == pytest.approx(6.15)
    holes, (wide, high), edges = out["Hinge plate left"]       # 11 sides, 6 of the hex, 4 of the slot (one arc in two)
    assert holes == [0.159] * 2 + [0.201] * 10 + [1.125] and edges == 11 + 6 + 5
    assert wide[1] - wide[0] == pytest.approx(10.55) and high[1] - high[0] == pytest.approx(5.35)
    assert out["Ring plate"][0] == [0.201] * 4 + [1.35, 2.5]
    holes, (wide, high), _ = out["Gearbox shim"]
    assert holes == [0.201] * 4 + [1.3]
    assert (wide[1] - wide[0], high[1] - high[0]) == (pytest.approx(2), pytest.approx(2.5))


@needs_app
def test_only_the_stops_threads_overlap(built):
    f, folder = built
    hits, _ = a.still(folder / "arm.sc", a.ANGLES["amp"])
    names = [{kit.label(f, {**h["a_part"], "name": h["a"]}).split(" (")[0],
              kit.label(f, {**h["b_part"], "name": h["b"]}).split(" (")[0]} for h in hits]
    assert len(names) == 4 and all("#10-32 button screw" in n and any("Hinge plate" in x for x in n) for n in names)


@needs_app
@pytest.mark.parametrize(("first", "last"), [(12, 16), (108, 113)])
def test_the_swing_is_clear(built, first, last):
    _, folder = built
    for p in a.swing(folder / "arm.sc", first, last):
        fits = "bearing" in p["b"] and "Arm plate" in p["a"]         # the bearing sits in the plate
        assert p["miss"] > 0.003 or fits, p


@needs_app
@pytest.mark.parametrize(("name", "back", "moved"), [
    ({"arm_length": "20 in"}, {"arm_length": "18 in"}, 0),           # only the plates' tips
    ({"hinge_x": "-7.5 in", "hinge_z": "3.385 in"}, {"hinge_x": "-8 in", "hinge_z": "3.135 in"}, 122)])
def test_change_and_back(built, name, back, moved):
    f, folder = built
    key = places(f)
    new = a.fit(folder / "arm.sc", folder / "new.sc", folder / "lib", name)
    assert new.problems == [] and bom(new) == bom(f)
    there = places(new)
    if moved:                                                        # the frame tubes' screws keep their height
        assert all(math.dist(x[2], y[2]) >= 0.4999 for x, y in zip(there, key, strict=True))
    else:
        assert there == key
        assert kit.read_dxf(a.lasers(new, folder / "new.sc", folder / "new")["Arm plate left"])[1][0][0] == -12
    again = a.fit(folder / "new.sc", folder / "back.sc", folder / "lib", back)
    assert places(again) == key


@needs_app
def test_the_bought_parts_follow_a_moved_hinge_without_a_refit(built, tmp_path):
    """What a person sees who only types a size in SolidCraft's window."""
    f, folder = built
    typed = {"hinge_x": "-7.5 in", "hinge_z": "3.385 in"}
    a.fit(folder / "arm.sc", tmp_path / "refit.sc", folder / "lib", typed)
    alone = stands(folder / "arm.sc", ("parameters.change", {"changes": typed}))
    assert len(alone) == len(f.items) and alone == stands(tmp_path / "refit.sc")
    assert not set(alone) & set(stands(folder / "arm.sc"))


def stands(design, *first):
    """Every bought part's name and place in the file."""
    out = []
    for c in run([*first, ("component.list", {})], design)[-1]["components"]:
        if c["name"].endswith(" hardware"):
            for o in c["children"]:
                m = o["transform"]
                m = [v for row in m for v in row] if isinstance(m[0], list) else m
                out.append((o["name"].split(":")[0], *(round(v / 25.4, 3) for v in m[12:15])))
    return sorted(out)


@needs_app
def test_thinner_arm_plate_changes_the_hardware(built):
    """3/16: the stop's spacer is 0.1875 + 0.5 = 0.6875 = 7/16 + 1/4, its screw 0.6875 + 0.25 -> 7/8 (0.1875 in the
    plate); the sprocket's grip 0.5555 needs 0.852 -> 7/8; the arm tube's screw is 3/16 + 3/8 -> 1/2."""
    f, folder = built
    new = a.fit(folder / "arm.sc", folder / "thin.sc", folder / "lib", {"arm_t": "0.1875 in"})
    was, now = bom(f), bom(new)
    assert new.problems == []
    assert {k: now.get(k, 0) - was.get(k, 0) for k in {*now, *was} if now.get(k, 0) != was.get(k, 0)} == {
        "WCP-0255": -8, "WCP-1463": 8, "WCP-1631": -6, "WCP-0253": 6, "WCP-0217": -4, "WCP-0329": 4, "WCP-0308": 4}


@needs_app
def test_shared_sizes_come_from_the_rough_robot(built, tmp_path):
    """Roadmap step 5: moving the hinge in the rough robot's list moves it in the real one, and a size changed in only
    one of them is named. The arm's angles are the rough robot's too."""
    _, folder = built
    rough = a.rough()
    assert side_view.differs(folder / "arm.sc", rough, a.SHARED) == []
    for spot, angle in a.ANGLES.items():
        assert rough[f"{spot}_angle"] == pytest.approx(angle, abs=0.01), spot
    idea = a.idea()
    idea.dims["hinge_x"] = "-7.5 in"
    moved = {n: round(v, 3) for n, v in side_view.sizes(idea).items()}
    got = side_view.differs(folder / "arm.sc", moved, a.SHARED)
    assert [line.split(":")[0] for line in got] == ["hinge_x", "hinge_z"]     # the hinge's height follows the floor
    run(a.draw(moved), None, tmp_path / "moved.sc")
    assert side_view.differs(tmp_path / "moved.sc", moved, a.SHARED) == []
