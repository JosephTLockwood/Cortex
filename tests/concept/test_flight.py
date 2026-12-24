"""Flight and scoring reach (moved from Cerebellum). Fast tests fly pieces at fields made of boxes; every scoring
rule is fed a case that must fail. The reach search reads its exits from CX lines, as Onshape prints them."""
import numpy as np
import pytest
from cortex.concept import cx, pack
from cortex.concept.field import markers
from cortex.concept.flight import fly as fl
from cortex.concept.flight import reach

from test_field import boxes, plate_with_hole, post

REG = pack.registry()
TWO = [REG["reference"], "reefscape_2025"]
UP, DOWN = np.array([[0.0, 0, 1]]), np.array([[0.0, 0, -1]])


def floor(*more):
    """A field: a floor slab, plus any boxes."""
    return boxes(((-4, -4, -0.02), (4, 4, 0)), *more)


def spot(x=1.0, y=0.0, **more):
    return {"use": "pickup", "kind": "point", "piece": None, "position": np.array([x, y, 0.0]),
            "entry": np.array([0.0, 0.0, -1.0])} | more


def ball(d=0.15) -> fl.Piece:
    return fl.Piece("ball", "sphere", d / 2, np.zeros((1, 3)), d / 2, d, None)


def tube(d=0.1, length=0.3, bore=None) -> fl.Piece:
    z = np.linspace(d / 2 - length / 2, length / 2 - d / 2, int(np.ceil(2 * length / d)))
    body = np.column_stack([0 * z, 0 * z, z])
    return fl.Piece("tube", "cylinder", d / 2, body, length / 2, length, bore)


def hole(field, half=0.3):
    entry, _ = markers.measure(field, "opening", [0, 0, 0.99], [0, 0, -1])
    return {"kind": "opening", "use": "target", "piece": "ball"} | {k: np.array(v) for k, v in entry["value"].items()}


def one(field, pc, at, velocity, mark, axis=UP):
    out = fl.fly(field, pc, np.array([at], float), np.array([velocity], float), axis, mark)
    return int(out["code"][0]), fl.WHY[int(out["why"][0])]


@pytest.mark.parametrize("game", TWO)
def test_pieces_come_from_the_pack_as_chains_of_spheres(game):
    for name, p in pack.load(game, "pieces/pieces.yaml")["pieces"].items():
        pc = fl.piece(game, name)          # geometry only: no mass or drag needed
        dims = sorted(e.si for e in pack.entries(game)[0] if e.where.startswith(
            f"pieces/pieces.yaml:pieces.{name}.dimensions.") and isinstance(e.data.get("value"), (int, float))
            and "inner" not in e.where and "tolerance" not in e.where and "jig" not in e.where)
        assert pc.shape == p["shape"]
        assert 2 * pc.radius == pytest.approx(dims[0]) and 2 * pc.reach == pytest.approx(dims[-1], rel=0.2)
        gaps = np.linalg.norm(pc.body[:, None] - pc.body[None], axis=2) + np.eye(len(pc.body)) * 9
        assert len(pc.body) == 1 or gaps.min(1).max() <= 2 * pc.radius     # no gap a wall could slip through


def test_opening_clean_rim_blocked_backwards_and_outside():
    field = plate_with_hole(0.3)
    mark, pc = hole(field), ball()
    assert one(field, pc, [0, 0, 1.5], [0, 0, -1], mark) == (fl.CLEAN, "")
    assert one(field, pc, [0.25, 0, 1.5], [0, 0, -1], mark) == (fl.RIM, "")              # brushes the rim going in
    assert one(field, pc, [0.6, 0, 1.5], [0, 0, -1], mark)[0] == fl.BLOCKED              # lands on the plate
    assert one(field, pc, [0, 0, 0.5], [0, 0, 6], mark) == (fl.MISS, "from the wrong side")   # up through it
    lid = boxes(*[(s.min(0), s.max(0)) for s in field.V.reshape(4, 8, 3)], ((-1, -1, 1.2), (1, 1, 1.22)))
    assert one(lid, pc, [0, 0, 1.5], [0, 0, -1], mark)[0] == fl.BLOCKED                  # a lid over the hole
    assert one(None, pc, [0, 0, 1.5], [0, 0, -1], mark) == (fl.CLEAN, "")                # the first pass has no field
    skim = one(None, pc, [-3, 0, 1.02], [12, 0, 0], mark)                                # nearly parallel to the plate
    assert skim[0] == fl.MISS


def test_a_tube_cannot_pass_where_a_ball_of_its_width_could():
    field = boxes(((-1, -1, 0.98), (-0.1, 1, 1)), ((0.1, -1, 0.98), (1, 1, 1)))          # a slot 0.2 m wide along y
    mark = {"kind": "opening", "use": "target", "position": np.array([0, 0, 0.99]), "entry": DOWN[0],
            "outline": np.array([[-0.1, -1, 0.99], [0.1, -1, 0.99], [0.1, 1, 0.99], [-0.1, 1, 0.99]])}
    pc = tube(d=0.1, length=0.3)
    assert one(field, pc, [0, 0, 1.5], [0, 0, -1], mark, axis=UP)[0] == fl.CLEAN         # end on
    assert one(field, pc, [0, 0, 1.5], [0, 0, -1], mark, axis=np.array([[0.0, 1, 0]]))[0] == fl.CLEAN   # along the slot
    assert one(field, pc, [0, 0, 1.5], [0, 0, -1], mark, axis=np.array([[1.0, 0, 0]]))[0] == fl.RIM     # across it
    assert one(field, ball(0.1), [0, 0, 1.5], [0, 0, -1], mark)[0] == fl.CLEAN


def test_peg_needs_the_bore_lined_up_and_a_gentle_arrival():
    field = post()
    mark = {"kind": "peg", "use": "target", "position": np.array([0, 0, 1.0]), "entry": DOWN[0], "length": 0.35,
            "radius": 0.02}
    pc = tube(d=0.12, length=0.3, bore=0.1)
    assert one(field, pc, [0, 0, 1.3], [0, 0, -0.5], mark) == (fl.CLEAN, "")
    assert one(field, pc, [0.02, 0, 1.3], [0, 0, -0.5], mark) == (fl.CLEAN, "")          # inside the bore's slack
    assert one(field, pc, [0.08, 0, 1.3], [0, 0, -0.5], mark) == (fl.MISS, "not lined up with the peg")
    tilted = np.array([[np.sin(0.5), 0, np.cos(0.5)]])
    assert one(field, pc, [0, 0, 1.3], [0, 0, -0.5], mark, axis=tilted) == (fl.MISS, "not lined up with the peg")
    assert one(field, pc, [0, 0, 1.6], [0, 0, -5], mark) == (fl.MISS, "arriving too fast")
    # leaning 20 deg, more than a seated tube can (atan(2 x 0.03 / 0.3) = 11.3 deg), the tip need only enter the
    # bore, whose opening narrows to bore/2 x cos(tilt) = 0.047 across; past PEG_TILT_MAX_DEG it is not lined up
    lean = np.array([[np.sin(np.radians(20)), 0, np.cos(np.radians(20))]])
    x = 0.15 * np.sin(np.radians(20))                   # the centre back, so the leading end is over the tip
    assert one(field, pc, [x, 0, 1.3], [0, 0, -0.5], mark, axis=lean) == (fl.CLEAN, "")
    assert one(field, pc, [x - 0.025, 0, 1.3], [0, 0, -0.5], mark, axis=lean) == (fl.CLEAN, "")  # 0.045 <= 0.047
    assert one(field, pc, [x - 0.035, 0, 1.3], [0, 0, -0.5], mark, axis=lean) == (
        fl.MISS, "not lined up with the peg")
    steep = np.array([[np.sin(np.radians(fl.PEG_TILT_MAX_DEG + 2)), 0, np.cos(np.radians(fl.PEG_TILT_MAX_DEG + 2))]])
    assert one(field, pc, [x, 0, 1.3], [0, 0, -0.5], mark, axis=steep) == (fl.MISS, "not lined up with the peg")
    # a concept's drop tolerance (a hold's tilt_max_deg) widens the limit: 40 deg off, let go over the tip, settles
    q = np.radians(40)
    drop = np.array([[np.sin(q), 0, np.cos(q)]])
    over = [0.15 * np.sin(q), 0, 1.3 - 0.15 * (np.cos(np.radians(20)) - np.cos(q))]   # its end as high
    assert one(field, pc, over, [0, 0, -0.5], mark, axis=drop)[0] == fl.MISS
    assert one(field, pc, over, [0, 0, -0.5], mark | {"tilt_max": 45}, axis=drop) == (fl.CLEAN, "")
    assert one(field, pc, [0, 0, 0.3], [0, 0, 3], mark)[0] != fl.CLEAN                   # from the fixed end
    assert one(field, tube(d=0.12, length=0.3), [0, 0, 1.3], [0, 0, -0.5], mark) == (
        fl.MISS, "this piece has no bore for a peg")
    assert one(field, pc, [0.5, 0.5, 1.3], [0, 0, -0.5], mark)[0] == fl.BLOCKED          # misses it: lands on the floor


def test_point_needs_the_right_side_and_a_slow_landing():
    field, pc = floor(), ball()
    mark = spot(1.0, 0.0, use="target", kind="point")
    assert one(field, pc, [1, 0, 0.2], [0, 0, 0], mark) == (fl.CLEAN, "")
    assert one(field, pc, [1, 0, 0.2], [0, 0, -6], mark) == (fl.MISS, "arriving too fast")
    assert one(field, pc, [2, 0, 0.2], [0, 0, 0], mark)[0] == fl.BLOCKED                 # lands somewhere else
    up = mark | {"entry": UP[0]}
    assert one(field, pc, [1, 0, 0.2], [0, 0, 0], up) == (fl.MISS, "from the wrong side")


def test_a_flight_is_the_gravity_parabola():
    """No air: a 45 deg throw lands at v^2 / g, and passes over the parabola's top where it should."""
    pc = ball()
    far = {"kind": "point", "position": np.array([2 * 6 * 6 / fl.G, 0, 0.0]), "entry": DOWN[0]}
    out = fl.fly(None, pc, np.zeros((1, 3)), np.array([[6.0, 0, 6.0]]), UP, far)
    assert out["closest"][0] < 0.05
    top = {"kind": "point", "position": np.array([6 * 6 / fl.G, 0, 6 * 6 / (2 * fl.G)]), "entry": np.array([1.0, 0, 0])}
    # closest is taken at the time steps: within one step's travel (6 m/s x STEP_S) of the true apex
    assert fl.fly(None, pc, np.zeros((1, 3)), np.array([[6.0, 0, 6.0]]), UP, top)["closest"][0] < 6 * fl.STEP_S


def shooter_lines(hood_deg=(60,), z=0.6, speed=6.0, lanes=1, stand=(-3.0, 0.0), heading=0.0) -> str:
    """CX lines for a robot at `stand` facing `heading` with exits 0.2 m ahead of centre, `z` up, one set per hood
    angle (a `setting` each when there are several), lanes 0.15 m apart."""
    a = np.radians(heading)
    out = [f"CX concept stand:{stand[0]},{stand[1]} heading_deg:{heading}"]
    for h in hood_deg:
        t = np.radians(h)
        for k in range(lanes):
            lx, ly = 0.2, (k - (lanes - 1) / 2) * 0.15
            x, y = stand[0] + lx * np.cos(a) - ly * np.sin(a), stand[1] + lx * np.sin(a) + ly * np.cos(a)
            d = (np.cos(t) * np.cos(a), np.cos(t) * np.sin(a), np.sin(t))
            tag = f" setting:hood_{h}" if len(hood_deg) > 1 else ""
            out.append(f"CX exit lane:{k + 1} p:{x:.4f},{y:.4f},{z} d:{d[0]:.4f},{d[1]:.4f},{d[2]:.4f} "
                       f"speed:{speed}{tag}")
    return "\n".join(out)


def test_cx_lines_give_the_exits_in_both_frames():
    c = cx.parse("noise\n" + shooter_lines(lanes=2, stand=(1.0, 2.0), heading=90))
    ex = c.settings["nominal"]
    assert c.stand == (1.0, 2.0, 90.0) and ex.lanes == [1, 2] and ex.speed == 6.0
    assert ex.p[0] == pytest.approx([1.075, 2.2, 0.6], abs=1e-3)              # 0.2 ahead along +y, lane 1 to the right
    assert ex.local_p[0] == pytest.approx([0.2, -0.075, 0.6], abs=1e-3)       # in the robot's own frame
    assert ex.local_d[0] == pytest.approx([0.5, 0, np.sqrt(3) / 2], abs=1e-3)
    several = cx.parse(shooter_lines(hood_deg=(50, 70)))
    assert sorted(several.settings) == ["hood_50", "hood_70"]


@pytest.mark.parametrize("text, says", [("CX exit lane:1 p:0,0,1 d:1,0,0", "stand"),
                                         ("CX concept stand:0,0 heading_deg:0", "exit")])
def test_cx_without_a_stand_or_an_exit_is_refused(text, says):
    with pytest.raises(ValueError, match=says):
        cx.parse(text)


def goal():
    """A 0.6 m square hole in a plate 1 m up, entered from above, scored by a 0.15 m ball."""
    field = plate_with_hole(0.3)
    return field, hole(field) | {"piece": "ball"}


def test_reach_finds_where_a_concept_scores_from(monkeypatch):
    field, mark = goal()
    monkeypatch.setattr(reach, "piece", lambda game, name, root=None: ball())
    found = reach.search(cx.parse(shooter_lines(hood_deg=(60,))), field, mark, REG["reference"])
    assert found["clean"], "a 60 deg shot from 0.6 m up must score from somewhere"
    ok, line, top = reach.describe(found, "goal")
    assert "scores goal" in line and top is not None
    flat = reach.search(cx.parse(shooter_lines(hood_deg=(5,), z=0.3)), field, mark, REG["reference"])
    assert not flat["clean"]                                       # flat, under the plate: never in from above
    ok, line, top = reach.describe(flat, "goal")
    assert not ok and line.startswith("WARNING") and top is None


def test_more_exit_settings_score_from_no_fewer_places(monkeypatch):
    field, mark = goal()
    monkeypatch.setattr(reach, "piece", lambda game, name, root=None: ball())
    one_hood = reach.search(cx.parse(shooter_lines(hood_deg=(45,))), field, mark, REG["reference"])
    swept = reach.search(cx.parse(shooter_lines(hood_deg=(45, 60, 75))), field, mark, REG["reference"])
    places = lambda f: {h[0] for h in f["clean"]}  # noqa: E731
    assert places(one_hood) <= places(swept) and len(swept["settings"]) == 3


def test_a_top_speed_tries_no_release_faster(monkeypatch):
    field, mark = goal()
    monkeypatch.setattr(reach, "piece", lambda game, name, root=None: ball())
    lines = cx.parse(shooter_lines(hood_deg=(60,)))
    free = reach.search(lines, field, mark, REG["reference"])
    top = sorted(h[1] for h in free["clean"])[len(free["clean"]) // 2]
    capped = reach.search(lines, field, mark, REG["reference"], top=top)
    assert capped["clean"] and max(h[1] for h in capped["clean"]) <= top + 1e-9
    assert {h[:1] + h[1:2] for h in capped["clean"]} <= {h[:1] + h[1:2] for h in free["clean"]}


def test_the_speed_cap_is_the_packs_high_estimate_less_the_air_margin():
    assert reach.speed_cap("rebuilt_2026") == pytest.approx(12.0)      # estimates.yaml exit_speed_max high
    # C1F: no estimate means the documented 49 ft/s (docs/kickoff.md), not no cap (keys at 59 ft/s in C1)
    assert reach.speed_cap("crescendo_2024") == pytest.approx(reach.PLANNED_MAX)
    assert round(reach.PLANNED_MAX / 0.3048) == 49
    assert reach.has_cap("rebuilt_2026") and not reach.has_cap("crescendo_2024")
    doc = (__import__("pathlib").Path(__file__).parents[2] / "docs" / "kickoff_onshape.md").read_text(encoding="utf-8")
    assert "(none in the pack: 49 ft/s)" in doc
    assert reach.arc_top(12.0) == pytest.approx(12.0 / fl.AIR_MARGIN) and reach.arc_top(None) is None


DATA = __import__("pathlib").Path(__file__).parent / "data"


def test_the_archetype_concepts_lines_give_one_set_of_exits_per_allowed_hood_setting():
    # posted from Onshape (Cortex Concept Spike C0, Part Studio 2, 2026-12-05): "Cortex concept" at spike C0's stand
    c = cx.parse((DATA / "archetypes_concept_cx.txt").read_text(encoding="utf-8"))
    assert sorted(c.settings, key=lambda s: float(s[5:])) == ["hood_70", "hood_75", "hood_77", "hood_80", "hood_85",
                                                              "hood_86"]  # 50 to 65 make it taller than 30 in
    ex = c.settings["hood_77"]
    assert ex.p[0] == pytest.approx([-4.8896, 0, 0.672], abs=1e-4)            # spike C0's lane 1, same hood
    assert np.array(c.box) / 0.0254 == pytest.approx([-16.41, -16.25, 1, 16.25, 16.25, 29.5172], abs=1e-3)
    assert any(ln.startswith("CX handoff") and "WARNING" in ln for ln in c.lines)


def test_the_hopper_closes_the_handoff_gap_and_leaves_the_exits_alone():
    # posted from Onshape (Part Studio 2, Phase A part 1, 2026-12-05): "Cortex concept" with cxHopper between
    # the intake and the shooter, same stand and settings as the file above
    text = (DATA / "archetypes_hopper_cx.txt").read_text(encoding="utf-8")
    c, before = cx.parse(text), cx.parse((DATA / "archetypes_concept_cx.txt").read_text(encoding="utf-8"))
    handoffs = [ln for ln in c.lines if ln.startswith("CX handoff")]
    assert [ln.split()[2] for ln in handoffs] == ["intake.handoff_out->hopper.handoff_in",
                                                 "hopper.handoff_out->shooter.handoff_in"]
    assert all(ln.endswith(" OK") for ln in handoffs)                # was: 25.3 in apart, a WARNING
    assert "CX check hopper holds:24 preload:8 OK" in c.lines
    assert "CX bench archetypes cases_pass:19/19" in c.lines
    assert not any(ln.startswith("CX bench") and ln.endswith("FAIL") for ln in c.lines)
    assert c.box == pytest.approx(before.box)                         # the hopper fits inside the robot's box
    assert sorted(c.settings) == sorted(before.settings)
    for k, ex in c.settings.items():
        assert ex.p == pytest.approx(before.settings[k].p)


def test_the_robot_box_touches_a_wall_but_not_the_carpet():
    field = floor(((1.0, -2, 0), (1.2, 2, 1)))                      # a wall 1 m ahead
    c = cx.parse("CX concept stand:0,0 heading_deg:0\nCX exit lane:1 p:0,0,1 d:1,0,0 speed:5\n"
                 "CX footprint box_in:-16,-16,1,16,16,30")
    assert not reach.touches(field, c, (0.0, 0.0, 0.0))             # 0.4 m short of the wall, on the floor slab
    assert reach.touches(field, c, (0.7, 0.0, 0.0))                 # front face 0.1 m into it
    assert not reach.touches(None, c, (0.7, 0.0, 0.0))              # no field: nothing to touch


def test_a_point_target_lets_the_robot_touch_round_the_seated_piece_not_the_surface():
    # CU3 dry run (CHARGED UP, 2026-12): a cube marker on the carpet in front of a low wall scored only when the
    # marker was raised to the cube's centre. A point marker is the surface a piece sits on; what the claw may touch
    # is measured from the seated piece's centre, one radius back along the entry.
    field = floor(((1.0, -2, 0), (1.2, 2, 0.35)))                    # a 0.35 m step at the scoring spot
    c = cx.parse("CX concept stand:0,0 heading_deg:0\nCX exit lane:1 p:0,0,1 d:1,0,0 speed:5\n"
                 "CX footprint box_in:-16,-4,1,16,4,30")
    mark = spot(1.1, entry=np.array([0.0, 0.0, -1.0]), use="target")
    where = (0.614, 0.0, 0.0)                                        # the box's front face 0.02 m into the step
    assert reach.touches(field, c, where)
    assert reach.touches(field, c, where, None, mark, 0.35)           # round the surface: the step's top edge is out
    assert not reach.touches(field, c, where, None, mark, 0.35, 0.12)  # round a 0.12 m piece's centre: all inside


def test_reach_never_stands_the_robot_in_the_field(monkeypatch):
    field, mark = goal()
    monkeypatch.setattr(reach, "piece", lambda game, name, root=None: ball())
    # a robot 3 m square whose top is in the plate: from up to 1.5 m out it is always under the plate's edge (a box
    # is sampled on its faces, so one that swallowed the whole plate would not see it)
    big = shooter_lines(hood_deg=(60,)) + "\nCX footprint box_in:-60,-60,1,60,60,39"
    found = reach.search(cx.parse(big), field, mark, REG["reference"], at=[(0, d) for d in (0.6, 1.0, 1.5)])
    assert found["would"] and not found["stood"] and not found["clean"]
    ok, line, _ = reach.describe(found, "goal")
    assert not ok and "against the field" in line


@pytest.mark.slow
def test_cerebellums_best_stand_puts_our_bumpers_in_the_hub():
    # Cerebellum's big_shooter scored best from 49 in (stand -4.645, 0.2252, spike C0's); its base had no bumpers.
    # With the archetype frame's 3.25 in bumpers the robot's box overlaps the HUB's front panel there (2026-12-05).
    from cortex.concept import field
    mesh, _ = field.load("rebuilt_2026")
    c = cx.parse((DATA / "archetypes_concept_cx.txt").read_text(encoding="utf-8"))
    assert reach.touches(mesh, c, (-4.645, 0.2252, 0.0))
    assert not reach.touches(mesh, c, (-4.9, 0.2252, 0.0))      # 10 in further back: clear (the 59 in band edge)
