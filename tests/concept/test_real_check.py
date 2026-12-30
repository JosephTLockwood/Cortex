"""Roadmap step 7: the mistakes made while building the arm drive and the elevator, put back in on purpose. Those of the
elevator are planted in the arm drive, at the joint that is most like it. Each has to be named by the check."""
import dataclasses

import pytest
from cortex.concept import arm_drive as a
from cortex.concept import kit, launch
from cortex.concept import real_check as c
from cortex.concept.sc_design import run

needs_app = pytest.mark.skipif(launch.solidcraft() is None, reason="SolidCraft is not installed")


@pytest.fixture(scope="module")
def sizes():
    return a.build().v


# ---------------------------------------------------------------------------------------- found without SolidCraft
def test_a_good_drive_has_nothing_to_fix(sizes):
    assert c.by_hand(a.build(sizes)) == []


def test_1_a_sprocket_hub_wider_than_we_thought(sizes, monkeypatch):
    monkeypatch.setattr(kit, "HUB", 0.25)                            # the layout was made for 0.375
    assert any("between the sprocket's hub and the bearing" in b for b in c.by_hand(a.build(sizes)))


def test_6_sprockets_too_close_for_the_chain(sizes):
    bad = c.by_hand(a.build({**sizes, "chain_centre": sizes["chain_centre"] - 0.011}))
    assert bad == ["Chain: the sprockets are 0.011 in too close together for 70 links"]


def test_7_two_screw_heads_in_the_same_room(sizes):
    k = a.build(sizes)
    k.numbers.clear()                                                # else the kit already refuses these two
    for x in ("tube_at - 0.25 in", "tube_at + 0.25 in"):
        k.bolt("Arm", a.world(x, "0 in"), (0, 1, 0), ["Arm plate left"], "extra", kit.IN_PLUG)
    assert sum("two screw heads 0.250 in apart" in b for b in c.by_hand(k)) == 4


def test_11_parts_left_from_before_a_change(sizes):
    k, new = a.build(sizes), a.build({**sizes, "arm_t": 0.1875})
    there = {i: (f"{p.family} {p.row}", c.place(k, p)) for i, p in enumerate(k.items)}
    made, missing, extra = c.match(k, there)
    assert len(made) == len(k.items) and not missing and not extra
    made, missing, extra = c.match(new, there)
    assert missing and extra and len(made) + len(missing) == len(new.items)


def test_a_part_that_is_no_sound_solid():
    short = {"kind": "short_edge", "severity": "note"}
    fine = {"body": "Motor belt", "errors": 0, "notes": 1, "findings": [short]}
    torn = {"body": "Arm plate left", "errors": 1, "notes": 1, "findings": [{"kind": "open_edge"}, short]}
    assert c.unsound({"complete": True, "bodies": [fine]}) == []
    assert c.unsound({"complete": True, "bodies": [fine, torn]}) == [
        "Arm plate left is not a sound solid (open edge): draw it another way"]
    assert len(c.unsound({"complete": False, "bodies": [fine]})) == 1


@pytest.mark.parametrize("what", ["1/2 hex spacer", "shaft collar", "retaining ring"])
def test_12_a_shaft_with_a_part_missing(sizes, what):
    k = a.build(sizes)
    k.items.remove(next(p for p in k.items if p.family == what))
    assert any("free room" in b or "no collar or ring" in b for b in c.by_hand(k))


def test_12_spacers_that_did_not_follow_a_wider_lane(sizes):
    k, old = a.build({**sizes, "lane": 0.6}), a.build(sizes)
    k.problems.clear()
    k.items = [p for p in k.items if "hex spacer" not in p.family] + [
        dataclasses.replace(p, at=c.place(old, p)) for p in old.items if "hex spacer" in p.family]
    assert sum("0.100 in of free room" in b for b in c.by_hand(k)) == 2


# --------------------------------------------------------------------------------------------- found in SolidCraft
@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("check")
    run(a.draw(), None, folder / "own.sc")
    a.fit(folder / "own.sc", folder / "arm.sc", folder / "lib")
    return folder


def planted(built, tmp_path, *change):
    run([*change], built / "arm.sc", tmp_path / "bad.sc")
    return c.check(a, tmp_path / "bad.sc").bad


@needs_app
def test_the_quick_check_passes_a_good_drive(built):
    r = c.check(a, built / "arm.sc")
    assert r.bad == [] and r.refit == 0
    assert r.notes[0].startswith("weight 14.0 lb")                   # 8.8 ours, 2.9 motor and gearbox, 2.3 the rest


@needs_app
def test_5_a_stop_so_low_that_the_ring_meets_the_floor(built, tmp_path):
    bad = planted(built, tmp_path, ("parameters.change", {"changes": {"stop_low": "10 deg"}}))
    assert any("Floor plate" in b and "Ring" in b for b in bad)


@needs_app
def test_4_a_bearing_that_turns_with_the_arm(built, tmp_path, monkeypatch):
    """Its hexagon would turn round the shaft that stands still."""
    build = a.build

    def wrong(values=None, sizes=None):
        k = build(values, sizes)
        k.items = [dataclasses.replace(p, group="Arm") if p.family == "1/2 hex bearing" and p.where == "hinge" else p
                   for p in k.items]
        return k
    monkeypatch.setattr(a, "build", wrong)
    a.fit(built / "own.sc", tmp_path / "bad.sc", built / "lib")
    bad = c.check(a, tmp_path / "bad.sc").bad
    assert any("1/2 hex bearing (hinge)" in b and "1/2 hex shaft" in b for b in bad)


@needs_app
def test_3_a_part_that_came_out_in_two_pieces(built, tmp_path, monkeypatch):
    whole = kit.family

    def broken(name):
        draw, rows = whole(name)
        return ([s for s in draw if s[1].get("diameter") != "0.468 in"] if name == "grooved hex shaft" else draw), rows
    monkeypatch.setattr(kit, "family", broken)
    a.fit(built / "own.sc", tmp_path / "bad.sc", tmp_path / "lib")
    assert any("grooved hex shaft (gearbox shaft) is in 2 pieces" in b for b in c.check(a, tmp_path / "bad.sc").bad)


@needs_app
def test_8_a_hole_nobody_drilled(built, tmp_path, monkeypatch):
    k = a.build()
    skip = next(i for i, (n, p) in enumerate(k.todo) if n == "solid.cylinder" and p.get("targets") == ["Ring plate"]
                and p["diameter"] == kit.TEN)
    run([s for i, s in enumerate(a.draw()) if i != skip], None, tmp_path / "own.sc")
    f = a.fit(tmp_path / "own.sc", tmp_path / "bad.sc", built / "lib")
    assert any("Ring plate: the 0.201 in hole" in b and "is gone" in b for b in f.problems)


@needs_app
def test_10_a_chain_drawn_a_hair_into_its_sprocket(built, tmp_path):
    """The band is open for the teeth to 2.24 in from the hinge; this rim, beside the sprocket, goes to 2.26."""
    grown = ("solid.cylinder", {"base": ["hinge_x", "inside + arm_t + ring_t", "hinge_z"], "axis": "Y",
                                "height": "0.118 in", "diameter": "4.52 in", "operation": "join",
                                "targets": ["Ring plate"]})
    bad = planted(built, tmp_path, grown)
    assert any("Chain" in b and "Ring plate" in b for b in bad)


@pytest.mark.slow
@needs_app
def test_2_and_9_a_hex_hole_turned_from_its_shaft_and_rail_holes_too_small(built, tmp_path, monkeypatch):
    """The hex hole is between parts that never move against each other, so only the full check sees it. 2 minutes."""
    hexagon = kit.hexagon
    monkeypatch.setattr(kit, "hexagon", lambda at, af: kit.round_at(at, af / 3 ** 0.5, range(0, 360, 60)))
    todo = a.draw()
    monkeypatch.setattr(kit, "hexagon", hexagon)
    for name, p in todo:
        if name == "solid.cylinder" and p.get("targets") == ["Side rail left"]:
            p["diameter"] = {"0.201 in": "0.15 in"}.get(p["diameter"], p["diameter"])
    run(todo, None, tmp_path / "own.sc")
    a.fit(tmp_path / "own.sc", tmp_path / "bad.sc", built / "lib")
    monkeypatch.setattr(a, "MOVES", [])
    bad = c.check(a, tmp_path / "bad.sc", full=True).bad
    assert any("Side rail left" in b and "button screw" in b for b in bad if b.startswith("on the lower stops"))
    hexes = [b for b in bad if "1/2 hex shaft" in b and "Hinge plate" in b]
    assert hexes and all(b.startswith("everything") for b in hexes)
