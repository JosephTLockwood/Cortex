"""Arm calculator: a single-jointed arm driven by Krakens through a reduction.

Port of ReCalc's arm (app/lib/math/arm.worker.ts, app/routes/arm.tsx) and the WPILib simulation
under it (ReCalc wpilib/patches/wpilibc/wasm/arm_sim.h, WPILib SingleJointedArmSim) at the
commits in `cortex.calc.source` and `cortex.calc.wpilib`.

The arm is a point load at the arm length (ReCalc arm.tsx L158-160: J = load * length^2). The
simulation drives the arm at full stator voltage from one end of its travel to the other, under
stator and supply current limits and battery sag, with gravity, and reports the time it takes.
Feedforward gains: kV, kA, kG (ReCalc feedforward_gains.h L114-132).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from cortex.calc import quantities as q
from cortex.calc.control import feedback_gains
from cortex.calc.motors import Motor, phoenix_gains, phoenix_lines
from cortex.calc.motors import motor as get_motor
from cortex.calc.source import CalcError, cite, positive_mm
from cortex.calc.source import ratio as read_ratio
from cortex.calc.wpilib import (
    DCMotor,
    SinglePoleIIR,
    battery_voltage,
    clamp_voltage,
    decimate,
    rkdp,
    sgn,
    supply_current,
)

G_ARM = 9.80665  # arm_sim.h L21
TIMEOUT_S = 3.0  # arm.worker.ts L18


def angular_position_plant(m: DCMotor, j: float, gearing: float) -> tuple[float, float]:
    """(A[1][1], B[1][0]) of Models::AngularPositionFromPhysicalConstants (Models.hpp L206-224)."""
    return (-(gearing**2) * m.Kt / (m.Kv * m.R * j), gearing * m.Kt / (m.R * j))


def simulate_arm(
    m: DCMotor,
    gearing: float,
    j: float,
    arm_length: float,
    min_angle: float,
    max_angle: float,
    starting_angle: float,
    stator_limit: float,
    supply_limit: float,
    stator_voltage: float,
    battery_resistance: float,
    battery_voltage_v: float,
    efficiency: float,
    going_up: bool,
    sim_timestep: float = 0.001,
    decimation: int = 10,
    max_sim_seconds: float = TIMEOUT_S,
    filter_time_constant: float = 0.1,
) -> list[dict]:
    """ReCalc SimulateArmImpl (arm_sim.h L143-294) with EfficiencyArmSim (L45-97).

    `stator_limit` / `supply_limit` are totals (per motor x quantity), as ReCalc passes them.
    Returns ReCalc's decimated state rows (dicts with its keys), [] for degenerate inputs.
    """
    if (
        decimation <= 0
        or sim_timestep <= 0
        or max_sim_seconds <= 0
        or gearing <= 0
        or j <= 0
        or efficiency <= 0
        or battery_voltage_v <= 0
        or max_angle <= min_angle
    ):
        return []
    a11, b10 = angular_position_plant(m, j, gearing)

    def f(x, u):  # arm_sim.h L66-81
        xdot1 = (a11 * x[1] + b10 * u) * efficiency
        if arm_length > 0.0:
            xdot1 += -G_ARM / arm_length * math.cos(x[0])
        return (x[1], xdot1)

    x = (min(max(starting_angle, min_angle), max_angle), 0.0)  # SingleJointedArmSim.cpp L47-51
    v_in = battery_voltage_v
    filt = SinglePoleIIR(filter_time_constant, sim_timestep, battery_voltage_v)

    def at_goal():
        return x[0] >= max_angle if going_up else x[0] <= min_angle

    states: list[dict] = []
    t = energy = 0.0
    while not at_goal():
        v = stator_voltage if going_up else -stator_voltage
        v_back = x[1] * gearing / m.Kv if m.Kv > 0 else 0.0
        vs = v_in
        v = clamp_voltage(v, v_back, m.R, stator_limit, supply_limit, vs)
        # SetInputVoltage's ClampInput(battery voltage) is a no-op: v is already within +-vs.
        nx = rkdp(f, x, v, sim_timestep)
        if nx[0] <= min_angle:  # arm_sim.h L83-88
            nx = (min_angle, 0.0)
        elif nx[0] >= max_angle:
            nx = (max_angle, 0.0)
        x = nx
        t += sim_timestep
        stator = m.current(x[1] * gearing, v) * sgn(v)  # SingleJointedArmSim.cpp L79-85
        supply = supply_current(stator, v, vs)
        energy += supply * vs * sim_timestep
        filtered = filt(battery_voltage(battery_voltage_v, battery_resistance, supply))
        if not at_goal():
            states.append(
                {
                    "angleRadians": x[0],
                    "angularVelocityRadPerSec": x[1],
                    "statorCurrentDrawAmps": stator,
                    "supplyCurrentDrawAmps": supply,
                    "timeSeconds": t,
                    "batteryVoltageVolts": filtered,
                    "motorAppliedVoltageVolts": v,
                    "motorRpm": abs(x[1] * gearing) * 60.0 / (2.0 * math.pi),
                    "energyJoules": energy,
                    "success": True,
                }
            )
        v_in = filtered
        if t > max_sim_seconds:
            if states:
                states[-1]["success"] = False
            break
    return decimate(states, decimation)


def arm_feedforward(
    m: DCMotor, gearing: float, j: float, efficiency: float, com_mass: float, com_length: float
) -> dict:
    """ReCalc ComputeAngularFeedforwardGainsCore (feedforward_gains.h L114-132): V*s/rad etc."""
    if gearing <= 0 or j <= 0 or efficiency <= 0:
        return {"kV": 0.0, "kA": 0.0, "kG": 0.0}
    a11, b10 = angular_position_plant(m, j, gearing)
    ka = (1.0 / b10) / efficiency
    return {"kV": -a11 / b10, "kA": ka, "kG": ka * 9.80665 * com_length * com_mass / j}


def arm_feedback(
    m: DCMotor, gearing, j, efficiency, q_position, q_velocity, r_volts, dt, delay
) -> dict:
    """ReCalc ComputeArmFeedbackGainsCore (feedback_gains.h L119-150): kP V/rad, kD V*s/rad."""
    if dt <= 0 or q_position <= 0 or q_velocity <= 0 or r_volts <= 0:
        return {"kP": 0.0, "kD": 0.0}
    a11, b10 = angular_position_plant(m, j, gearing)
    a = [[0.0, 1.0], [0.0, a11 * efficiency]]
    b = [[0.0], [b10 * efficiency]]
    k = feedback_gains(a, b, [q_position, q_velocity], r_volts, dt, delay)
    return {"kP": k[0][0], "kD": k[0][1]}


# --- API -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ArmMove:
    seconds: float  # to reach the end of travel (or the timeout)
    reached: bool
    peak_stator_a: float  # total over the motors, from the decimated rows
    peak_supply_a: float
    energy_j: float
    rows: list[dict]


@dataclass(frozen=True)
class ArmResult:
    motor: Motor
    reduction: float
    moment_of_inertia: float  # kg*m^2 at the arm
    up: ArmMove
    down: ArmMove
    kV: float  # V per rad/s at the arm
    kA: float  # V per rad/s^2
    kG: float  # V to hold the arm level
    kP: float  # V per rad of error (LQR with latency compensation)
    kD: float  # V per rad/s
    source: str = cite("app/lib/math/arm.worker.ts", "20-171")

    @property
    def phoenix(self) -> dict:
        """Gains in CTRE's units: {"rotor": ..., "mechanism": ...} (motors.phoenix_gains)."""
        return phoenix_gains(
            self.kV, self.kA, self.kG, 2 * math.pi, self.reduction, kp=self.kP, kd=self.kD
        )

    def report(self) -> str:
        def mv(name, mv):
            ok = "" if mv.reached else f" (did not reach the end in {TIMEOUT_S:.0f} s)"
            return (
                f"  {name}: {mv.seconds:.3f} s{ok}, peak stator {mv.peak_stator_a:.1f} A, "
                f"peak supply {mv.peak_supply_a:.1f} A"
            )

        return "\n".join(
            [
                f"Arm, {self.motor.quantity} x {self.motor.name}, {self.reduction:g}:1, "
                f"J {self.moment_of_inertia:.4f} kg*m^2",
                mv("up", self.up),
                mv("down", self.down),
                *phoenix_lines(self.phoenix, self.reduction),
                f"  (SI at the arm: kV {self.kV:.4f} V*s/rad, kA {self.kA:.5f} V*s^2/rad, "
                f"kP {self.kP:.3f} V/rad, kD {self.kD:.4f} V*s/rad)",
            ]
        )


def _move(rows) -> ArmMove:
    if not rows:
        return ArmMove(0.0, True, 0.0, 0.0, 0.0, [])
    return ArmMove(
        rows[-1]["timeSeconds"],
        rows[-1]["success"],
        max(abs(r["statorCurrentDrawAmps"]) for r in rows),
        max(abs(r["supplyCurrentDrawAmps"]) for r in rows),
        rows[-1]["energyJoules"],
        rows,
    )


def arm(
    motor: str | Motor,
    reduction: str,
    arm_length: str,
    load: str,
    *,
    quantity: int = 1,
    min_angle: str = "0 deg",
    max_angle: str = "90 deg",
    stator_limit: str = "80 A",
    supply_limit: str = "60 A",
    efficiency: str = "100 %",
    supply_voltage: str = "12 V",
    stator_voltage: str = "12 V",
    battery_resistance: str = "0.015 Ohm",
    q_position: str = "2 deg",
    q_velocity: str = "40 deg/s",
    r_volts: str = "12 V",
    control_period: str = "1 ms",
    sensor_delay: str = "1 ms",
) -> ArmResult:
    """An arm moved by `quantity` Krakens through `reduction` ("100:1"), load at `arm_length`.

    Defaults are ReCalc's Arm page defaults (app/routes/arm.tsx L85-98). Current limits are per
    motor. Angles are from horizontal; the arm moves between `min_angle` and `max_angle`.
    kP/kD come from an LQR with tolerances `q_position`, `q_velocity`, `r_volts` at
    `control_period`, compensated for `sensor_delay` (a whole number of periods), as ReCalc
    (arm.tsx L99-103).
    """
    mot = get_motor(motor, quantity) if isinstance(motor, str) else motor.times(quantity)
    g = read_ratio(reduction, "reduction")
    length = positive_mm(arm_length, "arm_length") / 1000
    mass = q.mass(load, "load")
    lo, hi = q.angle(min_angle, "min_angle"), q.angle(max_angle, "max_angle")
    if hi <= lo:
        raise CalcError(f"max_angle {max_angle!r} must be more than min_angle {min_angle!r}")
    stator = q.current(stator_limit, "stator_limit") * mot.quantity
    supply = q.current(supply_limit, "supply_limit") * mot.quantity
    eff = q.percent(efficiency)
    vs, vst = (
        q.voltage(supply_voltage, "supply_voltage"),
        q.voltage(stator_voltage, "stator_voltage"),
    )
    rb = q.resistance(battery_resistance, "battery_resistance")
    j = mass * length * length
    dc = DCMotor.from_motor(mot)
    common = (dc, g, j, length, lo, hi)
    up = simulate_arm(*common, lo, stator, supply, vst, rb, vs, eff, True)
    down = simulate_arm(*common, hi, stator, supply, vst, rb, vs, eff, False)
    ff = arm_feedforward(dc, g, j, eff, mass, length)
    fb = arm_feedback(
        dc,
        g,
        j,
        eff,
        q.angle(q_position, "q_position"),
        q.positive(q_velocity, "angular_speed", "q_velocity"),
        q.voltage(r_volts, "r_volts"),
        q.positive(control_period, "time", "control_period"),
        q.positive(sensor_delay, "time", "sensor_delay", allow_zero=True),
    )
    return ArmResult(
        mot, g, j, _move(up), _move(down), ff["kV"], ff["kA"], ff["kG"], fb["kP"], fb["kD"]
    )


__all__ = ["arm", "arm_feedforward", "simulate_arm"]
