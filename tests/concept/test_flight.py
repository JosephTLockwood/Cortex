"""Flight and scoring (moved from Cerebellum). Fast tests fly pieces at fields made of boxes; every scoring rule is fed
a case that must fail."""
import numpy as np
import pytest
from cortex.concept import pack
from cortex.concept.field import markers
from cortex.concept.flight import fly as fl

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
