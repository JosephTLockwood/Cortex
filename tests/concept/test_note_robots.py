"""The 2024 practice robots of roadmap S8: the shared tools with another game's piece and field, the shots against a
flight worked out here step by step, and a plate planted in a robot's way that the check has to find."""
import math

import pytest
from cortex.concept import goals, launch, moves, note_field, side_view
from cortex.concept.sc_design import MM, inches, run

GAME = "crescendo_2024"
FOLDER = side_view.pack.GAMES / GAME
IDEAS = ("straight_through", "low_arm", "turntable")
needs_solidcraft = pytest.mark.skipif(launch.solidcraft() is None, reason="SolidCraft is not installed")
BUMPERS = 13 + 0.086 / 0.0254                                   # the front of the bumpers
WALL = {"base": BUMPERS + 36.125,                               # the ALLIANCE WALL, from the middle of the robot
        # turned to face the opening from against the podium: straight to its middle, then half its depth
        "podium": math.hypot(126.7 - BUMPERS - 9, 56.8) + 9}
SPEED = side_view.pack.find(GAME, "estimates.yaml:estimates.note_exit_speed").spread[1]      # in/s


def idea(name):
    return side_view.load(FOLDER / f"{name}.yaml", GAME)


def flown(x, z, angle, to_x):
    """How high a thing let go at (x, z) is when it gets to `to_x`: small steps of time, no formula."""
    vx, vz, dt = SPEED * math.cos(angle), SPEED * math.sin(angle), 1e-5
    while x < to_x:
        x, z, vz = x + vx * dt, z + vz * dt - 386.09 * dt * dt / 2, vz - 386.09 * dt
    return z


@pytest.fixture(scope="module", params=IDEAS)
def robot(request, tmp_path_factory):
    path = tmp_path_factory.mktemp("note") / f"{request.param}.sc"
    return path, side_view.build(path, idea(request.param))


@needs_solidcraft
def test_each_shot_drawn_goes_through_the_middle_of_the_opening(robot):
    """From where the 3D ring is, not from the angles the robot file works out."""
    path, found = robot
    d = moves.read(path).dims
    shots = [s for s in found if s.name in WALL]
    assert shots
    for s in shots:
        assert s.miss < 0.001
        (x0, z0), (x1, z1) = s.model
        a = math.atan2(z1 - z0, x1 - x0)
        nose = d[f"{s.name}_out_x"], d[f"{s.name}_out_z"]
        # where it is let go lies on the line of the ring as drawn
        assert abs((nose[0] - x0) * math.sin(a) - (nose[1] - z0) * math.cos(a)) < 0.001
        assert flown(*nose, a, WALL[s.name] - 9) == pytest.approx((78 + 82.875) / 2, abs=0.05)


@needs_solidcraft
def test_nothing_overlaps_in_any_position(robot):
    assert {s: o for s, o in side_view.overlaps(robot[0]).items() if o} == {}


@needs_solidcraft
def test_the_ring_gets_in_without_hitting_anything_and_only_ever_goes_forward(robot):
    r = moves.read(robot[0])
    assert moves.check(r, "ring in")[0].hits == []
    if r.name == "straight_through":                            # its joint is in the robot's own frame
        way = moves.numbers(r, [m for m in r.moves if m.name == "ring in"])[0]
        assert all(a["Ring:0"] < b["Ring:0"] for a, b in zip(way, way[1:]))


def test_each_robot_says_what_to_prototype_and_what_the_test_should_answer():
    for name in IDEAS:
        tests = side_view.robot_file(name).PROTOTYPE
        assert 3 <= len(tests) <= 5, name
        assert all(what and "?" in asks for what, asks in tests), name


@needs_solidcraft
def test_only_the_place_the_robot_is_at_stands_there(robot):
    r = moves.read(robot[0])
    assert r.piece == "Ring" and "Coral" not in str(r.parts)
    for s, parts in r.fields.items():
        assert {p for p, bodies in parts.items() if bodies} == ({note_field.STANDS[s]} if s != "hold" else set())


def test_the_ideas_share_the_frame_the_ring_and_the_field():
    ideas = [idea(n) for n in IDEAS]
    common = side_view.yaml_file(FOLDER / "ring_robots.yaml")["dims"]
    for i in ideas:
        assert all(i.dims[n] == ideas[0].dims[n] for n in common if n != "frame_width")
        # every size says where it comes from, except the targets, which are formulas of the others
        assert {n for n in i.dims if n not in i.notes and n.split("_")[0] not in i.spots} == set()


def test_the_ends_of_a_ring_are_read_off_its_solid():
    a = math.radians(30)
    torus = {"center": [10 * MM, 0, 20 * MM], "axis": [-math.sin(a), 0, math.cos(a)], "major": 6 * MM, "minor": MM}
    back, front = note_field.ring_ends({"faces": [{"torus": torus}]})
    assert front == pytest.approx((10 + 7 * math.cos(a), 20 + 7 * math.sin(a)))
    assert back == pytest.approx((10 - 7 * math.cos(a), 20 - 7 * math.sin(a)))


@needs_solidcraft
def test_the_low_arms_dimension_list_matches_its_design():
    """games/crescendo_2024/low_arm_dimensions.md, which roadmap S6 draws from."""
    text = (FOLDER / "low_arm_dimensions.md").read_text(encoding="utf-8")
    rows = [[c.strip() for c in line.split("|")[1:-1]] for line in text.splitlines() if line.startswith("| ")]
    listed = {r[0].strip("`"): r for r in rows if r[0].startswith("`")}
    i = idea("low_arm")
    made = [(c, p) for c, p in side_view.commands(i) if c == "parameters.add"]
    got = inches(run([*made, ("parameters.list", {"filter": "user"})])[-1])
    for name, (_, _, value, source, _) in listed.items():
        assert float(value.split()[0]) == pytest.approx(got[name], abs=0.0006), name
        if name in i.notes:                                     # a guess is called one in both places
            unsure = goals.mark(i.notes[name]) or "GUESS" in i.notes[name]      # GUESS: one of the pack's estimates
            assert (source == "Guess") == bool(unsure), name
    assert {"hinge_x", "hinge_z", "frame_width", *(f"{s}_angle" for s in i.spots)} <= set(listed)


# --- the swerve modules: 6.7 in in from each edge of the frame, whatever its size
MODULES = {f"Module {end} {side}" for end in ("front", "back") for side in ("left", "right")}


def on_frame(name, width, path):
    i = idea(name)
    i.dims["frame_width"] = f"{width} in"
    run(side_view.commands(i), save=path)
    return path


@needs_solidcraft
def test_the_modules_are_drawn_as_far_in_as_they_were_measured_and_the_frame_is_legal(robot):
    r = moves.read(robot[0])
    assert set(r.parts["Robot"]) >= MODULES
    got = run([("occurrence.properties", {"occurrence": "Robot:1"})], robot[0])[0]
    box = {b["name"]: b["bbox"] for b in got["bodies"]}
    half = r.dims["frame_length"] / 2, r.dims["frame_width"] / 2
    for n in MODULES:
        for axis, h in enumerate(half):
            near = min(abs(box[n]["min"][axis]), abs(box[n]["max"][axis])) / MM
            assert near == pytest.approx(h - 6.7, abs=0.001), n
    assert r.dims["frame_length"] == 26 and 4 * sum(half) <= 120        # R104


@needs_solidcraft
@pytest.mark.parametrize("name", ["low_arm", "straight_through"])
def test_on_a_26_in_frame_the_ring_and_the_robots_own_parts_are_found_in_the_modules(name, tmp_path):
    """By hand: 26 - 2 x 6.7 = 12.6 in between the modules, and the ring is 14 in."""
    path = on_frame(name, 26, tmp_path / "narrow.sc")
    still = {frozenset((a, b)) for pairs in side_view.overlaps(path).values() for a, b, _ in pairs}
    assert any(p & MODULES and not p <= MODULES for p in still)
    met = {h.a if h.b == "Ring" else h.b for h in moves.check(moves.read(path), "ring in")[0].hits
           if "Ring" in (h.a, h.b)}
    assert {"Module back left", "Module back right"} <= met


@needs_solidcraft
def test_the_low_arms_hinge_posts_need_a_frame_wider_than_29_6_in(tmp_path):
    """By hand: the posts are 16.2 in over them, and 16.2 + 2 x 6.7 = 29.6."""
    def met(width):
        found = side_view.overlaps(on_frame("low_arm", width, tmp_path / f"{width}.sc"))["hold"]
        return {n for a, b, _ in found for n in (a, b)}
    assert met(29.5) == {"Module back left", "Module back right", "Hinge post left", "Hinge post right"}
    assert met(29.7) == set()


# --- a thin plate planted over the arm robot, in the way only partway from driving to the amp
PLATE = 11.452                                                  # its underside, inches up; x from 5 to 9 in


def met_at(off):
    """The arm's angle at which a shooter roller, 16.5 in along the arm and `off` from its line, reaches the plate from
    below: the roller's middle goes round the hinge, and is then its radius under the plate."""
    ramp = math.radians(11)
    hinge = 0.5 + (-8 + 4) * math.tan(ramp) + 1.05 / math.cos(ramp) + 2.3 / math.cos(ramp)
    return math.degrees(math.asin((PLATE - 1.25 - hinge) / math.hypot(16.5, off)) - math.atan2(off, 16.5))


@needs_solidcraft
def test_a_plate_planted_in_the_arms_way_is_found_where_a_hand_calculation_puts_it(tmp_path):
    path = tmp_path / "planted.sc"
    todo = side_view.commands(idea("low_arm"))
    todo += [("solid.box", {"corner": ["5 in", "-1 in", f"{PLATE} in"], "length": "4 in", "width": "2 in",
                            "height": "0.03 in", "operation": "new", "body_name": "Plate", "name": "Plate"}),
             ("component.create", {"name": "Planted", "parent": "root", "activate": False}),
             ("component.move_bodies", {"bodies": ["Plate"], "component": "Planted"})]
    run(todo, save=path)
    r = moves.read(path)
    ends = side_view.overlaps(path)
    assert ends["hold"] == ends["amp"] == []                    # looking at the positions alone doesn't show it
    found = moves.check(r, "hold to amp")[0]
    hits = {h.a if h.b == "Plate" else h.b: h for h in found.hits}
    # the ring's line is 2.3 in under the hinge; the rollers' middles are 2.3 in either side of it
    by_hand = {"Shooter roller top": met_at(-2.3 + 2.3), "Shooter roller bottom": met_at(-2.3 - 2.3)}
    assert set(hits) == set(by_hand)
    for name, angle in by_hand.items():
        assert hits[name].where["Arm:2"] == pytest.approx(angle, abs=0.5), name     # 0.5 deg is 0.14 in there
        assert 0 < hits[name].start < hits[name].end < 1
    assert found.clear_empty is False                           # the robot itself hits it, ring or no ring
