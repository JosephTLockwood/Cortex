"""Intake calculator: roller ratio for a surface speed, and what the roller can push.

Port of ReCalc app/lib/math/intake.ts at the commit in `cortex.calc.source`. ReCalc's rule of
thumb (intake.ts L5-20): the roller surface should run at twice the drivetrain's top speed, so
the recommended reduction is roller radius x motor free speed / (2 x drivetrain speed).
"""

from __future__ import annotations

from dataclasses import dataclass

from cortex.calc import quantities as q
from cortex.calc.linear import motor_torque_at_current
from cortex.calc.motors import MOTORS, Motor
from cortex.calc.motors import motor as get_motor
from cortex.calc.source import CalcError, cite, positive_mm
from cortex.calc.source import ratio as read_ratio


def recommended_reduction(m: Motor, drivetrain_speed: float, roller_diameter: float) -> float:
    """intake.ts L5-20 (SI: m/s, m); 1 when the drivetrain speed is zero."""
    target = drivetrain_speed * 2
    if target == 0:
        return 1.0
    return roller_diameter / 2 * m.free_speed / target


def surface_speed(m: Motor, reduction: float, roller_diameter: float) -> float:
    """Roller surface speed at motor free speed, m/s. intake.ts L61-74."""
    return 0.0 if reduction == 0 else m.free_speed / reduction * roller_diameter / 2


def stall_torque(m: Motor, reduction: float, stator_limit: float) -> float:
    """Roller torque at the stator limit (or stall), N*m. intake.ts L42-51."""
    current = min(stator_limit, m.stall_current)
    return motor_torque_at_current(m, current) * m.quantity * reduction


# --- API -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class IntakeOption:
    motor: str
    reduction: float  # recommended for this motor
    stall_torque_nm: float  # at the roller, through that reduction


@dataclass(frozen=True)
class IntakeResult:
    motor: Motor
    reduction: float
    surface_speed_mps: float  # at free speed through `reduction`
    stall_torque_nm: float  # at the roller
    recommended: list[IntakeOption]  # every team motor, the same quantity
    source: str = cite("app/lib/math/intake.ts", "5-74")

    def report(self) -> str:
        lines = [
            f"Intake, {self.motor.quantity} x {self.motor.name}, {self.reduction:g}:1: surface "
            f"{self.surface_speed_mps / 0.3048:.2f} ft/s, "
            f"stall torque {self.stall_torque_nm:.2f} N*m"
        ]
        lines += [
            f"  {o.motor}: recommended {o.reduction:.3f}:1, "
            f"stall torque {o.stall_torque_nm:.2f} N*m"
            for o in self.recommended
        ]
        return "\n".join(lines)


def intake(
    motor: str | Motor,
    reduction: str,
    roller_diameter: str,
    drivetrain_speed: str,
    *,
    quantity: int = 1,
    stator_limit: str = "30 A",
) -> IntakeResult:
    """A roller on `quantity` Krakens through `reduction`; recommendations for every team motor.

    Defaults are ReCalc's Intake page defaults (app/routes/intake.tsx L66-72). As ReCalc
    (intake.ts L22-59), the recommendations use the selected motor's quantity; ReCalc lists every
    FRC motor, Cortex only the team's Krakens.
    """
    mot = get_motor(motor, quantity) if isinstance(motor, str) else motor.times(quantity)
    g = read_ratio(reduction, "reduction")
    d = positive_mm(roller_diameter, "roller_diameter") / 1000
    v = q.velocity(drivetrain_speed, "drivetrain_speed", allow_zero=True)
    limit = q.current(stator_limit, "stator_limit")
    if limit <= mot.free_current:
        raise CalcError(
            f"stator_limit {stator_limit!r} is at or below the free current "
            f"({mot.free_current:.2f} A): the roller would make no torque"
        )
    options = []
    for other in MOTORS.values():
        o = other.times(mot.quantity)
        r = recommended_reduction(o, v, d)
        options.append(IntakeOption(o.name, r, stall_torque(o, r, limit)))
    return IntakeResult(mot, g, surface_speed(mot, g, d), stall_torque(mot, g, limit), options)
