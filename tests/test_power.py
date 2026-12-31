"""Battery, breaker and motor heat, against hand sums."""
import json
import math

import pytest

from cortex.calc import power
from cortex.calc.source import CalcError


def test_the_battery_by_hand():
    # 100 A through 0.025 ohm drops 2.5 V: 12.7 - 2.5 = 10.2 V, so 1020 W draw exactly 100 A
    assert power.battery(1020) == (pytest.approx(100), pytest.approx(10.2), True)
    assert not power.battery(1700)[2]                    # its most is 12.7^2 / (4 * 0.025) = 1613 W


def test_a_stalled_motor_only_makes_heat():
    # 40 A through 12 V / 374.38 A = 0.03205 ohm: 1.28 V, 51.3 W
    x = power.load({"what": "arm", "motor": "Kraken X60", "amps": 40, "rpm": 0})
    assert (x.needs, x.heat, x.watts) == (pytest.approx(1.282, abs=1e-3), pytest.approx(51.3, abs=0.05),
                                          pytest.approx(x.heat))


def test_torque_and_amps_agree():
    a = power.load({"motor": "Kraken X60", "amps": 40, "rpm": 3000})
    kt = 7.157265551 / (374.3825832 - 2.8343270852)
    b = power.load({"motor": "Kraken X60", "torque": (40 - 2.8343270852) * kt / power.LB_IN, "rpm": 3000})
    assert a.watts == pytest.approx(b.watts)


def test_the_breaker_goes_through_the_published_points():
    assert power.trips([(60, 240)]) == pytest.approx(10)
    assert power.trips([(60, 400)], power.LATE) == pytest.approx(10)
    assert power.trips([(600, 150)]) is None


def test_a_rest_cools_the_breaker():
    assert power.trips([(8, 240), (8, 240)]) == pytest.approx(10)
    assert power.trips([(8, 240), (60, 20), (8, 240)]) is None


def test_the_report_says_what_is_wrong(tmp_path, capsys):
    f = tmp_path / "m.json"
    drive = {"what": "drive", "motor": "Kraken X60", "count": 8, "amps": 80, "rpm": 3000}
    f.write_text(json.dumps({"phases": [{"name": "push", "seconds": 15, "loads": [drive]}]}))
    assert power.main([str(f)]) == 1
    assert "WRONG" in capsys.readouterr().out
    f.write_text(json.dumps({"phases": [{"name": "wait", "seconds": 5, "loads": [{"watts": 40}]}]}))
    assert power.main([str(f)]) == 0


def test_hold_time_is_a_range():
    low, high = power.load({"motor": "Kraken X44", "amps": 60, "rpm": 0}).holds()
    assert 0 < low < high < math.inf


@pytest.mark.parametrize("row", [{"motor": "Kraken X60", "rpm": 0}, {"motor": "NEO", "amps": 3, "rpm": 0},
                                 {"motor": "Kraken X60", "amps": -3, "rpm": 0}])
def test_bad_loads_are_refused(row):
    with pytest.raises(CalcError):
        power.load(row)
