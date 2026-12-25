"""cortex.calc.quick against sums done by hand, written out here. Motor numbers are CTRE's dyno
rows, typed in:
https://motors.ctr-electronics.com/dyno/dynometer-testing/ (read 2026-12-01)."""

import math

import pytest

from cortex.calc.quick import Case, Joint, Lump, Roller, Sum, line, move, stand, sums, through
from cortex.calc.source import CalcError

NEAR = 0.05  # what the plan asks


def same(x):
    return x, x, x


def ideal(eff=1.0, volts=12.0, ohms=0.0, rotor=0.0):
    return (Case(eff, volts, ohms, rotor),) * 3


def swing(joint, r, x=0.0, z=0.0):
    return lambda p: (
        x + r * math.cos(math.radians(p[joint])),
        z + r * math.sin(math.radians(p[joint])),
    )


def close(s: Sum, light, likely, heavy):
    assert (s.light, s.likely, s.heavy) == pytest.approx((light, likely, heavy), rel=NEAR)


def test_holding_an_arm():
    # Hardest when level: weight x distance. 9, 14, 20 lb at 11.5 in = 103.5, 161, 230 in-lb.
    # Through 84.4:1 with 92, 82, 70 % left: 103.5 / 8.8507 / (84.4 x 0.92) / 0.01912 = 7.9 A,
    # 161 / 8.8507 / (84.4 x 0.82) / 0.01912 = 13.7 A,
    # 230 / 8.8507 / (84.4 x 0.70) / 0.01912 = 23.0 A
    arm = Joint("arm", 0, 90, "Kraken X60", 1, 84.4, 60)
    held, _ = move([Lump("arm", (9, 14, 20), swing("arm", 11.5))], arm, {})
    close(held, 7.9, 13.7, 23.0)
    assert held.limit == 30 and held.flag == ""
    # At a 40 A limit half is 20 A: only the heavy one is past it. At 20 A half is 10 A: likely too
    for amps, flag in ((40, "if heavy"), (20, "likely"), (14, "even if light")):
        joint = Joint("arm", 0, 90, "Kraken X60", 1, 84.4, amps)
        assert move([Lump("arm", (9, 14, 20), swing("arm", 11.5))], joint, {})[0].flag == flag


def test_two_lumps_and_two_motors_hold():
    # A lift's second stage goes half as far, so it pulls with half its weight, and two held pieces
    # just add up: (16 + 8 / 2 + 2 x 1.5) lb x 0.75 in = 17.25 in-lb = 1.949 N m.
    # Two motors at 6:1, 82 %: 1.949 / (2 x 6 x 0.82) / 0.01912 = 10.36 A each
    lumps = [
        Lump("carriage", same(16), lambda p: (0, 10 + p["lift"])),
        Lump("stage", same(8), lambda p: (0, 20 + p["lift"] / 2)),
        Lump("piece", same(1.5), lambda p: (5, 12 + p["lift"])),
        Lump("another piece", same(1.5), lambda p: (9, 14 + p["lift"])),
    ]
    held, _ = move(lumps, Joint("lift", 0, 50, "Kraken X60", 2, 6, 60, radius=0.75), {})
    assert held.likely == pytest.approx(10.36, rel=NEAR)


def test_a_robot_hanging_from_its_winch():
    # The whole robot, 100 + 30 lb, on a 0.5 in drum: 65 in-lb = 7.344 N m.
    # Through 50:1, 82 %: 7.344 / (50 x 0.82) / 0.01912 = 9.37 A. Slow is fine: a target of its own
    lumps = [
        Lump("robot", same(100), lambda p: (0, 6 + p["climb"])),
        Lump("arm", same(30), lambda p: (4, 20 + p["climb"])),
    ]
    winch = Joint("climb", 0, 20, "Kraken X60", 1, 50, 60, radius=0.5, target=5)
    held, took = move(lumps, winch, {})
    assert held.likely == pytest.approx(9.37, rel=NEAR)
    # never quicker than an unloaded motor: 6065 rpm / 50 = 12.70 rad/s x 0.5 in = 6.35 in/s
    assert took.likely > 20 / 6.35 and took.flag == ""


def test_a_short_lift_held_back_by_its_current_limit():
    # 20 lb (9.072 kg, 88.96 N), 2 in (0.0508 m) up, 1 in drum, 10:1, 20 A, 80 % left.
    # Pull: 0.01912 x 20 x 10 x 0.8 / 0.0254 = 120.4 N; up at (120.4 - 88.96) / 9.072 = 3.47 m/s2.
    # Braking, rubbing and weight help: (0.01912 x 200 / 0.8 / 0.0254 + 88.96) / 9.072 = 30.5 m/s2.
    # Top speed: sqrt(2 x 0.0508 x 3.47 x 30.5 / (3.47 + 30.5)) = 0.563 m/s.
    # Time: 0.563 / 3.47 + 0.563 / 30.5 = 0.181 s
    lift = Joint("lift", 0, 2, "Kraken X60", 1, 10, 20, radius=1.0)
    _, took = move([Lump("it", same(20), lambda p: (0, p["lift"]))], lift, {}, ideal(eff=0.8))
    assert took.likely == pytest.approx(0.181, rel=NEAR)


def test_a_long_slide_held_back_by_its_top_speed():
    # Level, 20 lb, 1 in pinion radius, 5:1, no limits. Top speed 6065 rpm = 635.2 rad/s, and a
    # little more without the free current: 640 / 5 = 128 rad/s = 128 in/s. 60 in / 128 = 0.469 s.
    # A motor nears its top speed with time constant J R / (kt ke N2): J = 9.072 x 0.0254^2 =
    # 0.005853, R = 12 / 374.4 = 0.03205, ke = 12 / 640 = 0.01875:
    # 0.005853 x 0.03205 / (0.01912 x 0.01875 x 25) = 0.0209 s. Getting there costs one of those,
    # braking at stall torque half of one: 0.469 + 1.5 x 0.0209 = 0.500 s
    slide = Joint("slide", 0, 60, "Kraken X60", 1, 5, 374.4, radius=1.0, supply=1e6)
    lump = Lump("it", same(20), lambda p: (p["slide"], 5))
    _, took = move([lump], slide, {}, ideal())
    assert took.likely == pytest.approx(0.500, rel=NEAR)


@pytest.mark.parametrize(
    "lb, travel, eff, recalc", [(25, 60.7, 0.82, 1.341), (25, 50.3, 0.80, 1.117)]
)
def test_a_lift_against_recalc(lb, travel, eff, recalc):
    # Seconds from ReCalc's lift, which brakes and settles: `cortex.calc.linear` at the git tag
    # before-redesign, run 2026-12-25: X60, 9:1, 1.504 in spool, 60 A and 60 A, 12 V, 0.018 ohm
    lift = Joint("lift", 0, travel, "Kraken X60", 1, 9, 60, radius=0.752)
    lump = Lump("it", same(lb), lambda p: (0, p["lift"]))
    _, took = move([lump], lift, {}, ideal(eff, ohms=0.018, rotor=7e-5))
    assert took.likely == pytest.approx(recalc, rel=0.08)


def test_the_best_gearing_and_the_targets():
    lump = [Lump("it", (20, 25, 35), lambda p: (0, p["lift"]))]
    slow = Joint("lift", 0, 60, "Kraken X60", 1, 25, 60, radius=0.75)
    held, took = move(lump, slow, {})
    best = Joint("lift", 0, 60, "Kraken X60", 1, None, 60, radius=0.75)
    best_held, best_took = move(lump, best, {})
    assert took.limit == 1.0 and took.flag == "even if light"
    assert best_took.heavy < took.heavy and best_held.heavy <= best_held.limit
    assert "best gearing about" in took.note
    arm = Joint("arm", 0, 90, "Kraken X60", 1, 80, 60)
    assert move([Lump("arm", same(14), swing("arm", 11))], arm, {})[1].limit == 0.8


def test_too_heavy_to_lift_is_an_answer():
    lift = Joint("lift", 0, 20, "Kraken X60", 1, 1, 20, radius=1.0)
    found = move([Lump("it", same(100), lambda p: (0, p["lift"]))], lift, {})
    assert found[1].likely == math.inf and "never" in line("it", found)


def test_tipping_and_balance():
    # Frame 90, 100, 110 lb at x 0, z 5. Top 10, 20, 30 lb at x 4, z 50. Wheels at x -10 and 10.
    # Braking tips it when g x height = distance to the front wheels, both by weight:
    # likely (100 x 10 + 20 x 6) / (100 x 5 + 20 x 50) = 1120 / 1500 = 0.747 g
    # worst, light frame and heavy top: (900 + 180) / (450 + 1500) = 0.554 g
    # best, heavy frame and light top: (1100 + 60) / (550 + 500) = 1.105 g
    # Balance, ahead of the middle: 80 / 120 = 0.67, worst 120 / 120 = 1, best 40 / 120 = 0.33 in,
    # so 9.33, 9 and 9.67 in inside the front wheels
    lumps = [Lump("frame", (90, 100, 110), (0, 5)), Lump("top", (10, 20, 30), (4, 50))]
    inside, tips = stand(lumps, {"up": {}}, (-10, 10))
    close(tips, 1.105, 0.747, 0.554)
    close(inside, 9.67, 9.33, 9.0)
    assert tips.flag == "likely" and inside.flag == "" and tips.note == "up, forward, braking"
    # the worst pose counts, and a balance point past the wheels is flagged
    lumps[1] = Lump("top", (100, 200, 300), lambda p: (p["out"], 20))
    inside, tips = stand(lumps, {"in": {"out": 0}, "out": {"out": -20}}, (-10, 10))
    # likely: 200 x -20 / 300 = -13.3, so 3.3 in behind the back wheels; best, 110 and 100 lb:
    # -2000 / 210 = -9.5, still just inside
    assert inside.likely == pytest.approx(-3.33, rel=NEAR) and inside.light > 0 > tips.likely
    assert inside.flag == "likely" and inside.note == "out, back"


def test_through_follows_a_circle():
    turns = [0, 26, 52, 78, 104]
    real = swing("fold", 12, 6, 10)
    path = through("fold", turns, [real({"fold": t}) for t in turns])
    for t in (0, 13, 40, 97):
        assert path({"fold": t}) == pytest.approx(real({"fold": t}), abs=0.02)


def test_weight_rollers_and_the_line():
    # Weight without the battery: 90 + 10, 100 + 20, 110 + 30 lb.
    # X44, 7758 rpm, 2:1, 2 in roller: 7758 / 2 x pi x 2 / 12 / 60 = 33.85 ft/s empty,
    # and with 92, 80, 65 % of it left 31.1, 27.1, 22.0
    lumps = [
        Lump("frame", (90, 100, 110), (0, 5)),
        Lump("top", (10, 20, 30), (0, 20)),
        Lump("battery", same(13), (0, 4), ruled=False),
    ]
    roller = Roller("intake", "Kraken X44", 2, 2, needs=25)
    found = sums(lumps, [], {"rest": {}}, [roller], most=125)
    by = {s.what: s for s in found}
    close(by["weight"], 100, 120, 140)
    close(by["intake runs at"], 31.1, 27.1, 22.0)
    assert by["weight"].flag == by["intake runs at"].flag == "if heavy"
    text = line("robot", found)
    assert "weight 100/120/140 lb LOOK, if heavy (limit 125)" in text and "\n" not in text


def test_bad_input_says_what_is_wrong():
    with pytest.raises(CalcError, match="top: its weight must be light, likely, heavy"):
        sums([Lump("top", (30, 20, 10), (0, 5))], [], {"rest": {}}, most=125)
    with pytest.raises(CalcError, match="arm goes nowhere"):
        move([], Joint("arm", 5, 5, "Kraken X60", 1, 80, 60), {})
