"""Kraken X60 and Kraken X44 (team rule: no other motors), constants from CTRE's dyno data.

Source: CTR Electronics Motor Testing Lab, https://motors.ctr-electronics.com/dyno/dynometer-testing/
(table "Last Updated" 01/08/2024 for the X60, 09/26/2025 for the X44), raw data files
`assets/motor_data/data_<motor>.csv` (fetched 2026-12-01, SHA-256 below). Each CSV is a sweep at
12 V from stall (RPM 0: stall torque, stall current) to free speed (last row: torque 0, free
current). The constants are those two rows, unrounded. CTRE's table shows the same numbers
rounded (e.g. X60 374.4 A, 6065 RPM). Free current is not in CTRE's table; it is the CSV's
last row.

ReCalc (app/lib/models/Motor.ts L326-423 at its commit) uses the same CSV rows, cut to three
decimals and its free speeds truncated to whole RPM (`RECALC`); the differences are at most
0.65 RPM, 0.0003 A and 0.0005 N*m (tests check this). The tests that reproduce ReCalc's outputs
use ReCalc's constants; everything else uses CTRE's.

Motor model (ReCalc Motor.ts L141-183, MotorRules app/lib/rules.ts): resistance = V / stall
current, kV = free speed / (V - R * free current), kT = stall torque / (stall current - free
current). The simulations use WPILib's DCMotor instead (`cortex.calc.wpilib.DCMotor`), where
kT = stall torque / stall current, as ReCalc's simulations do.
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

# ReCalc's constants (app/lib/models/Motor.ts: X60 L326-339, X60 FOC L340-353, X44 L396-409,
# X44 FOC L410-423), for reproducing ReCalc's own outputs.
RECALC = {
    "Kraken X60": Motor(
        "Kraken X60", 6065, 7.157, 374.383, 2.83, source="ReCalc Motor.ts L326-339"
    ),
    "Kraken X60 FOC": Motor(
        "Kraken X60 FOC", 5784, 9.362, 476.098, 3.496, source="ReCalc Motor.ts L340-353"
    ),
    "Kraken X44": Motor(
        "Kraken X44", 7757, 4.113, 279.099, 3.156, source="ReCalc Motor.ts L396-409"
    ),
    "Kraken X44 FOC": Motor(
        "Kraken X44 FOC", 7367, 5.011, 329.188, 3.231, source="ReCalc Motor.ts L410-423"
    ),
}


def phoenix_gains(
    kv: float,
    ka: float,
    kg: float,
    per_mechanism_rotation: float,
    reduction: float,
    *,
    kp: float | None = None,
    kd: float | None = None,
    kd_name: str = "kD",
) -> dict:
    """Gains in Phoenix 6 units (CTRE works in rotations), from SI gains.

    `kv` / `ka` are V per unit/s and V per unit/s^2 of the mechanism (rad for an arm or wheel, m
    for a carriage); `per_mechanism_rotation` is how many of those units one mechanism rotation
    is (2 pi rad; pi x drum diameter for a carriage). "mechanism" is per mechanism rotation
    (Phoenix with SensorToMechanismRatio = `reduction`); "rotor" is per motor rotation (no
    ratio set). kG is volts in both. Feedback gains, when given, convert the same way: kP from
    V per unit of error to V per rotation, kD from V per unit/s to V per rot/s.
    """
    mech = {"kV": kv * per_mechanism_rotation, "kA": ka * per_mechanism_rotation, "kG": kg}
    for name, val in (("kP", kp), (kd_name, kd)):
        if val is not None:
            mech[name] = val * per_mechanism_rotation
    rotor = {k: (v if k == "kG" else v / reduction) for k, v in mech.items()}
    return {"mechanism": mech, "rotor": rotor}


def phoenix_lines(gains: dict, reduction: float) -> list[str]:
    def one(g):
        parts = [f"kV {g['kV']:.4f} V/(rot/s)", f"kA {g['kA']:.5f} V/(rot/s^2)"]
        if g["kG"]:
            parts.append(f"kG {g['kG']:.4f} V")
        if "kP" in g:  # a position loop's kP is per rotation, a velocity loop's per rot/s
            unit = "V/rot" if "kD" in g else "V/(rot/s)"
            parts.append(f"kP {g['kP']:.4g} {unit}")
        if "kD" in g:
            parts.append(f"kD {g['kD']:.4g} V/(rot/s)")
        return ", ".join(parts)

    return [
        f"  Phoenix 6, per rotor rotation: {one(gains['rotor'])}",
        f"  Phoenix 6, SensorToMechanismRatio {reduction:g}: {one(gains['mechanism'])}",
    ]


def motor(name: str, quantity: int = 1) -> Motor:
    """A Kraken by name ("Kraken X60", "Kraken X60 FOC", "Kraken X44", "Kraken X44 FOC")."""
    if isinstance(name, Motor):
        return name.times(quantity) if quantity != name.quantity else name
    if name not in MOTORS:
        raise CalcError(f"unknown motor {name!r}: the team uses {', '.join(MOTORS)} only")
    return MOTORS[name].times(quantity)
