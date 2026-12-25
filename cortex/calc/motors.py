"""Kraken X60 and Kraken X44 (team rule: no other motors), constants from CTRE's dyno data.

Source: CTR Electronics Motor Testing Lab, https://motors.ctr-electronics.com/dyno/dynometer-testing/
(table "Last Updated" 01/08/2024 for the X60, 09/26/2025 for the X44), raw data files
`assets/motor_data/data_<motor>.csv` (fetched 2026-12-01, SHA-256 below). Each CSV is a sweep at
12 V from stall (RPM 0: stall torque, stall current) to free speed (last row: torque 0, free
current). The constants are those two rows, unrounded. CTRE's table shows the same numbers
rounded (e.g. X60 374.4 A, 6065 RPM). Free current is not in CTRE's table; it is the CSV's
last row.

Motor model (ReCalc Motor.ts L141-183, MotorRules app/lib/rules.ts): resistance = V / stall
current, kV = free speed / (V - R * free current), kT = stall torque / (stall current - free
current).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

from cortex.calc.source import CalcError

# CTRE's dyno page: https://motors.ctr-electronics.com/dyno/dynometer-testing/
CTRE_CSV = "https://motors.ctr-electronics.com/assets/motor_data/data_{}.csv"
NOMINAL_V = 12.0


@dataclass(frozen=True)
class Motor:
    name: str
    free_speed_rpm: float
    stall_torque: float  # N*m
    stall_current: float  # A
    free_current: float  # A
    quantity: int = 1
    voltage: float = NOMINAL_V
    source: str = ""

    # ReCalc Motor.ts L161-183 (per motor, quantity not applied)
    @property
    def resistance(self) -> float:
        return self.voltage / self.stall_current

    @property
    def free_speed(self) -> float:
        """rad/s"""
        return self.free_speed_rpm * math.pi / 30

    @property
    def kv(self) -> float:
        """rad/s per V (ReCalc kV)"""
        return self.free_speed / (self.voltage - self.resistance * self.free_current)

    @property
    def kt(self) -> float:
        """N*m per A above free current (ReCalc kT)"""
        return self.stall_torque / (self.stall_current - self.free_current)

    def times(self, quantity: int) -> Motor:
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
            raise CalcError(
                f"motor quantity must be a whole number of at least 1, got {quantity!r}"
            )
        return replace(self, quantity=quantity)


def _ctre(name, stall_torque, stall_current, free_rpm, free_current, sha256) -> Motor:
    url = CTRE_CSV.format(name.replace(" ", "%20"))
    return Motor(
        name,
        free_rpm,
        stall_torque,
        stall_current,
        free_current,
        source=f"{url} (SHA-256 {sha256}): first row (stall) and last row (free)",
    )


# CTRE raw dyno CSVs: stall row "0,0.0,0.0,<torque>,<current>",
# free row "<rpm>,0.0,0.0,0.0,<current>"
MOTORS = {
    m.name: m
    for m in (
        _ctre(
            "Kraken X60",
            7.157265551,
            374.3825832,
            6065.328680453382,
            2.8343270852023466,
            "d8684856a0cbbeeb28e2292d0cbb379363beeec58fa709b39a34774777b8e77e",
        ),
        _ctre(
            "Kraken X60 FOC",
            9.361526464,
            476.0982479,
            5784.648111182809,
            3.4958424205207166,
            "88b6d3b50c70dd140d82e968e4dd00eab20be0db9ec81e0702d58234a665dc1e",
        ),
        _ctre(
            "Kraken X44",
            4.113357107,
            279.0986925,
            7757.6047386285445,
            3.156052589044805,
            "980381798705b95802333d2cb86e01b4099c805bb554c85f685a8e00937c6ceb",
        ),
        _ctre(
            "Kraken X44 FOC",
            5.011141122,
            329.1879392,
            7367.553144197232,
            3.2314624715135096,
            "5d0aa4e0166a2b7796a0ce38771431c66d8701496af8ea36c5742afb565d2989",
        ),
    )
}

def motor(name: str, quantity: int = 1) -> Motor:
    """A Kraken by name ("Kraken X60", "Kraken X60 FOC", "Kraken X44", "Kraken X44 FOC")."""
    if isinstance(name, Motor):
        return name.times(quantity) if quantity != name.quantity else name
    if name not in MOTORS:
        raise CalcError(f"unknown motor {name!r}: the team uses {', '.join(MOTORS)} only")
    return MOTORS[name].times(quantity)
