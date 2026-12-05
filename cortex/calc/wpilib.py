"""The WPILib pieces ReCalc's simulations run on, ported from C++.

WPILib (https://github.com/wpilibsuite/allwpilib, BSD licence: `LICENSE-WPILIB.md` next to this
file) at commit `WPILIB_COMMIT`, the one ReCalc pins (`wpilib/wpilib.conf` L2). ReCalc compiles it
to WebAssembly with its own wrappers (`wpilib/patches/wpilibc/wasm/*.h`); this module is the part
of both that the arm, flywheel and elevator simulations use. Each function cites its file and
lines. SI units throughout (m, kg, rad, s, V, A, Ohm).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from cortex.calc.motors import Motor

WPILIB_COMMIT = "b9a95522852c2bb57a8699b1a2e4de260513477d"
_W = "wpimath/src/main/native/include/wpi/math"
_S = "wpilibc/src/main/native"


def cite(path: str, lines: str) -> str:
    anchor = lines.replace("-", "-L")
    return f"https://github.com/wpilibsuite/allwpilib/blob/{WPILIB_COMMIT}/{path}#L{anchor}"


@dataclass(frozen=True)
class DCMotor:
    """wpi::math::DCMotor (`{_W}/system/DCMotor.hpp` L63-76): numMotors multiplies the currents
    and torque; R = V / stall current, Kv = free speed / (V - R * free current),
    Kt = stall torque / stall current."""

    nominal_voltage: float
    stall_torque: float
    stall_current: float
    free_current: float
    free_speed: float  # rad/s
    R: float
    Kv: float
    Kt: float

    @classmethod
    def of(cls, nominal_v, stall_torque, stall_current, free_current, free_speed, n=1):
        st, sc, fc = stall_torque * n, stall_current * n, free_current * n
        r = nominal_v / sc
        return cls(nominal_v, st, sc, fc, free_speed, r, free_speed / (nominal_v - r * fc), st / sc)

    @classmethod
    def from_motor(cls, m: Motor) -> DCMotor:
        """ReCalc Motor.toWpilibMotor (app/lib/models/Motor.ts L287-316): rpm * pi / 30."""
        return cls.of(
            m.voltage,
            m.stall_torque,
            m.stall_current,
            m.free_current,
            m.free_speed_rpm * (math.pi / 30),
            m.quantity,
        )

    def current(self, velocity: float, voltage: float) -> float:
        """DCMotor.hpp L84-88."""
        return -1.0 / self.Kv / self.R * velocity + 1.0 / self.R * voltage


def sgn(x: float) -> float:
    """wpi::util::sgn: -1, 0 or 1."""
    return float((x > 0) - (x < 0))


# Dormand-Prince coefficients, NumericalIntegration.hpp L93-108
_A = (
    (1.0 / 5.0,),
    (3.0 / 40.0, 9.0 / 40.0),
    (44.0 / 45.0, -56.0 / 15.0, 32.0 / 9.0),
    (19372.0 / 6561.0, -25360.0 / 2187.0, 64448.0 / 6561.0, -212.0 / 729.0),
    (9017.0 / 3168.0, -355.0 / 33.0, 46732.0 / 5247.0, 49.0 / 176.0, -5103.0 / 18656.0),
    (35.0 / 384.0, 0.0, 500.0 / 1113.0, 125.0 / 192.0, -2187.0 / 6784.0, 11.0 / 84.0),
)
_B1 = (35.0 / 384.0, 0.0, 500.0 / 1113.0, 125.0 / 192.0, -2187.0 / 6784.0, 11.0 / 84.0, 0.0)
_B2 = (
    5179.0 / 57600.0,
    0.0,
    7571.0 / 16695.0,
    393.0 / 640.0,
    -92097.0 / 339200.0,
    187.0 / 2100.0,
    1.0 / 40.0,
)


def rkdp(f, x: tuple, u: float, dt: float, max_error: float = 1e-6) -> tuple:
    """Adaptive Dormand-Prince step of x' = f(x, u) over dt. NumericalIntegration.hpp L86-150."""
    n = len(x)

    def at(row, ks):
        return tuple(
            x[i] + h * sum(_A[row][j] * ks[j][i] for j in range(len(ks))) for i in range(n)
        )

    elapsed = 0.0
    h = dt
    while elapsed < dt:
        k1 = f(x, u)
        k2 = f(at(0, [k1]), u)
        k3 = f(at(1, [k1, k2]), u)
        k4 = f(at(2, [k1, k2, k3]), u)
        k5 = f(at(3, [k1, k2, k3, k4]), u)
        k6 = f(at(4, [k1, k2, k3, k4, k5]), u)
        new_x = at(5, [k1, k2, k3, k4, k5, k6])
        k7 = f(new_x, u)
        ks = (k1, k2, k3, k4, k5, k6, k7)
        err = math.sqrt(
            sum((h * sum((_B1[j] - _B2[j]) * ks[j][i] for j in range(7))) ** 2 for i in range(n))
        )
        if err <= max_error:
            x = new_x
            elapsed += h
        if err == 0.0:  # noqa: SIM108 (kept as WPILib writes it, L141-146)
            h = dt - elapsed
        else:
            h = min(0.9 * h * (max_error / err) ** 0.2, dt - elapsed)
    return x


def battery_voltage(nominal: float, resistance: float, current: float) -> float:
    """BatterySim::Calculate (`{_S}/include/wpi/simulation/BatterySim.hpp` L35-41)."""
    return max(0.0, nominal - current * resistance)


class SinglePoleIIR:
    """LinearFilter::SinglePoleIIR, Reset and Calculate (LinearFilter.hpp L136-140, L335-384)."""

    def __init__(self, time_constant: float, period: float, initial: float):
        self.gain = math.exp(-period / time_constant) if time_constant > 0 else 0.0
        self.last_in, self.last_out = initial, initial

    def __call__(self, x: float) -> float:
        out = 0.0 + x * (1.0 - self.gain)
        out -= self.last_out * (-self.gain)
        self.last_in, self.last_out = x, out
        return out


def clamp_voltage(v_applied, v_back_emf, r, stator_limit, supply_limit, v_supply) -> float:
    """ReCalc ClampVoltageForCurrentLimits (wpilib/patches/wpilibc/wasm/sim_util.h L25-47)."""
    min_a = v_back_emf - stator_limit * r
    max_a = v_back_emf + stator_limit * r
    sq = math.sqrt(max(0.0, (v_back_emf * v_back_emf) / 4.0 + supply_limit * r * v_supply))
    v_min = max(min_a, v_back_emf / 2.0 - sq)
    v_max = min(max_a, v_back_emf / 2.0 + sq)
    return min(max(max(v_min, min(v_applied, v_max)), -v_supply), v_supply)


def supply_current(stator: float, v_applied: float, v_supply: float) -> float:
    """ReCalc SupplyCurrentFromStator (sim_util.h L67-73)."""
    return 0.0 if v_supply <= 0.0 else stator * abs(v_applied) / v_supply


def decimate(states: list, decimation: int) -> list:
    """ReCalc DecimateToJsArray (sim_util.h L81-96): every `decimation`th state and the last."""
    n = len(states)
    return [
        s
        for i, s in enumerate(states)
        if i % decimation == 0 or (i == n - 1 and i > 0 and i % decimation != 0)
    ]
