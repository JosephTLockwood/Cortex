"""The folding 4-bar intake over the bumper: the rough one and the real one, for every pack that has one."""
import math

import pytest
from cortex.concept import bumper_intake as b
from cortex.concept import kit, launch, pack, real_check, start
from cortex.concept.sc_design import run

pytestmark = pytest.mark.skipif(launch.solidcraft() is None, reason="SolidCraft is not installed")
GAMES = sorted(f.parent.name for f in pack.GAMES.glob(f"*/{b.ROUGH}.yaml"))


@pytest.fixture(scope="module")
def sizes():
    return {g: b.rough(g) for g in GAMES}


def test_there_are_three_of_them():
    assert len(GAMES) == 3


def test_the_chain_and_the_belts_by_hand():
    """82 pitches round 54 and 16 teeth: 82 = 2C + 35 + (38 / 2 pi)^2 / C gives C = 22.694 pitches of 1/4 in.
    A belt round two pulleys of 24: (teeth - 24) / 2 x 5 mm."""
    assert pytest.approx(22.694 / 4, abs=0.005) == b.CENTRE
    for apart, teeth in b.BELT.items():
        assert apart == pytest.approx((teeth - 24) / 2 * 5 / 25.4, abs=1e-4)


@pytest.mark.parametrize("game", GAMES)
@pytest.mark.parametrize("squeeze", [-1, 0, 1])
def test_nothing_to_fix_by_hand_in_any_hole_position(sizes, game, squeeze):
    v = b.build(sizes=sizes[game]).v
    assert [x for x in real_check.by_hand(b.build({**v, "squeeze": squeeze})) if " in between the holes" not in x] == []


@pytest.mark.parametrize("game", GAMES)
def test_the_links_stay_as_long_as_they_are(sizes, game, monkeypatch):
    """At every turn the head's second pivot, found from the crank and the head, is a rocker's length from the rocker's
    own pivot, along the rocker. It starts where the rough robot has it."""
    def at(x, z, long, way):
        return x + long * math.cos(math.radians(way)), z + long * math.sin(math.radians(way))

    for share in (0, 0.3, 0.6, 1):
        monkeypatch.setitem(b.DIMS, "turn", (f"{share * sizes[game]['up_turn']} deg", ""))
        v = b.build(sizes=sizes[game]).v
        one = at(v["crank_x"], v["crank_z"], v["crank_len"], v["crank"])
        two = at(*one, v["coupler_len"], v["coupler"])
        assert two == pytest.approx(at(v["rocker_x"], v["rocker_z"], v["rocker_len"], v["rocker"]), abs=1e-6)
        if not share:
            assert (*one, *two) == pytest.approx((v["a_x"], v["a_z"], v["b_x"], v["b_z"]), abs=1e-6)
            assert v["elbow"] == pytest.approx(-v["tilt"] - v["crank_down"])


def test_planted_mistakes_are_named(sizes):
    v = b.build(sizes=sizes[GAMES[0]]).v
    for change, words in (({"gear_centre": 1.78}, "gears want 1.800"), ({"belt_reach": v["belt_reach"] + 0.05}, "belt"),
                          ({"chain_centre": v["chain_centre"] - 0.03}, "too close together")):
        assert any(words in x for x in real_check.by_hand(b.build({**v, **change}))), change


@pytest.mark.parametrize("game", GAMES)
def test_every_part_the_motor_loads_is_twice_as_strong_as_needed(sizes, game):
    k = b.build(sizes=sizes[game])
    loads = b.loads(k)
    assert [str(x) for x in loads if x.weak and not x.guess] == []
    r = real_check.Report()
    real_check.strong(r, k, b)
    assert r.bad == [] and sum(n.startswith("LOOK, maybe too weak") for n in r.notes) == sum(x.weak for x in loads)


def test_the_push_on_the_lower_stop_by_hand(sizes):
    """What the motor puts in comes out: a small turn of the crank times its torque is the same turn of the rocker times
    the stop's push and arm, on two sides."""
    k = b.build(sizes=sizes[GAMES[-1]])
    push = float(b.loads(k)[0].why.split(", ")[1].split(" lb")[0])
    torque = b.intake.torque(*b.DRIVE, b.LOAD_AMPS)
    assert push == pytest.approx(torque / 2 / 1.106 / 0.95, rel=0.01)       # 1.106: worked out apart from this code


def test_a_part_too_weak_is_named(sizes, monkeypatch):
    k, r = b.build(sizes=sizes[GAMES[-1]]), real_check.Report()
    monkeypatch.setattr(b, "LOAD_AMPS", 200)
    real_check.strong(r, k, b)
    assert any(x.startswith("too weak: crank's pivot") for x in r.bad)


@pytest.mark.parametrize("game", GAMES)
def test_the_roller_motors_wires_have_room_all_the_way(sizes, game, monkeypatch):
    k, r = b.build(sizes=sizes[game]), real_check.Report()
    real_check.wired(r, k, b)
    assert r.bad == [] and len(r.notes) == 2
    monkeypatch.setattr(b, "WIRE_ROOM", 3.0)
    real_check.wired(r, k, b)
    assert len(r.bad) == 2


@pytest.fixture(scope="module")
def made(sizes, tmp_path_factory):
    out = tmp_path_factory.mktemp("intake")
    return out, start.make(b, "bumper_intake", out, out / "lib", sizes[GAMES[-1]])


def test_the_real_one_is_built_and_checked(made):
    out, k = made
    assert k.problems == []
    r = real_check.check(b, out / "bumper_intake.sc")
    assert r.bad == [] and r.refit == 0
    assert len(list((out / "laser").glob("*.dxf"))) == len({k.numbers[n] for n in k.flat if n in k.numbers})
    files = {n: out / "laser" / f"{k.numbers[n]}.dxf" for n in k.flat}
    assert kit.misread(k, files) == []
    swapped = {"Crank left": files["Rocker left"]}                           # another part's file is noticed
    assert len(kit.misread(k, swapped)) == 2
    assert "cut to, in" in (out / "parts.csv").read_text(encoding="utf-8").splitlines()[0]


def test_holding_it_up_agrees_with_a_sum_by_hand(made):
    """Its weight rises by the pull times the turn: the hardest pull is never less than the whole rise over the whole
    turn, and never more than all its weight 20 in out."""
    out, k = made
    design = out / "bumper_intake.sc"
    ends = run([c for t in ("0 deg", "up_turn") for c in (("parameters.change", {"changes": {"turn": t}}),
                                                           ("assembly.mass_properties", {}))], design)[1::2]
    parts, *_ = real_check.match(k, real_check.standing(run([("component.list", {})], design)[0]))
    low, high = (real_check.scale(k, parts, got) for got in ends)
    assert low[0] == pytest.approx(high[0])                                  # turning it doesn't change its weight
    r = real_check.Report()
    real_check.effort(r, k, parts, b, design, 6)
    assert "of it moves" in r.notes[0]
    said = float(r.notes[1].split("at most ")[1].split(" in-lb")[0])
    assert abs(high[2][2] - low[2][2]) / math.radians(k.num("up_turn")) <= said < high[0] * 20


def test_too_far_and_too_high_are_named(made, monkeypatch):
    out, k = made
    r = real_check.Report()
    real_check.reaches(r, k, b, out / "bumper_intake.sc", 6)
    assert r.bad == [] and "a push from the front folds it" in r.notes[1]
    monkeypatch.setattr(b, "LIMITS", ("frame_front + 6 in", "15 in", "frame_front - 1 in"))
    real_check.reaches(r, k, b, out / "bumper_intake.sc", 6)
    assert len(r.bad) == 3 and "when folded" in r.bad[2]
