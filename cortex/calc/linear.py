"""Linear mechanism calculator (elevator, telescope, inclined slide) on a spool or pulley.

Port of ReCalc's linear mechanism (app/lib/math/linear.ts, the motor rules in app/lib/rules.ts,
app/lib/math/linear.worker.ts, and wpilib/patches/wpilibc/wasm/{feedforward_gains,
feedback_gains, elevator_sim}.h) at the commit in `cortex.calc.source`, on the WPILib pieces in
`cortex.calc.wpilib` and `cortex.calc.control`.

The travel simulation is closed loop, as ReCalc's: every control period a Kalman filter reads
the (delayed) encoder, a trapezoid profile advances, and an LQR plus plant-inversion feedforward
(plus kG) sets the voltage, which the current limits and battery then clamp; the carriage
(WPILib ElevatorSim with ReCalc's incline and efficiency) is integrated at 0.1 ms. The profile's
speed and acceleration are ReCalc's guesses from the motor, limits and load unless given.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from cortex.calc import control as ctl
from cortex.calc import quantities as q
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

GRAVITY = 9.80665  # Measurement.GRAVITY (app/lib/models/Measurement.ts L281-283), sign dropped
MIN_GRAVITY_SHARE = 1e-9  # linear.ts L11
# linear.ts L7-10
ACCEL_GUESS_FACTOR, VELO_GUESS_FACTOR, PROFILE_TRACKING_MARGIN, GUESS_FLOOR = 0.8, 0.9, 2.0, 0.1
# elevator_sim.h L33-35; linear.worker.ts L14-16; linear.tsx L111
GOAL_TOLERANCE_M, GOAL_HOLD_S = 0.0127, 0.1
SIM_TIMESTEP_S, SIM_DECIMATION, SIM_MAX_SECONDS, FILTER_TC_S = 0.0001, 10, 3.0, 0.1


def carriage_spool_diameter(spool_diameter: float, cascade: bool) -> float:
    """linear.ts L13-18: a two-stage cascade moves the carriage twice as far per turn."""
    return spool_diameter * 2 if cascade else spool_diameter


def motor_torque_at_current(m: Motor, current: float) -> float:
    """Per-motor torque the rules give for a fixed current (app/lib/rules.ts L102-301).

    For a state with current and voltage given, the rules apply "Limit current" (current is
    its own limit, so unchanged), then "Current -> torque": kT * (current - free current), not
    below zero; "Limit torque" (min with limit * kT) never binds. Voltage only changes the rpm.
    """
    return max(0.0, m.kt * (current - m.free_current))


def stall_load(
    m: Motor,
    current_limit: float,
    spool_diameter: float,
    reduction: float,
    efficiency: float,
    stator_voltage: float,
) -> float:
    """Load (kg) the mechanism holds vertically at stall. linear.ts L20-46.

    The current is the limit, or V / R if that is lower; `efficiency` is a fraction here
    (ReCalc passes percent and divides by 100).
    """
    if spool_diameter == 0:
        return 0.0
    current = min(current_limit, stator_voltage / m.resistance)
    torque = motor_torque_at_current(m, current) * m.quantity
    return torque * reduction * efficiency / (spool_diameter / 2) / GRAVITY


def inclined_stall_load(vertical: float, angle: float) -> float | None:
    """linear.ts L48-56: the load held on an incline; None when horizontal (gravity holds none)."""
    share = abs(math.sin(angle))
    return None if share < MIN_GRAVITY_SHARE else vertical / share


def linear_position_plant(m: DCMotor, load: float, spool_radius: float, gearing: float):
    """(A[1][1], B[1][0]) of Models::LinearPositionFromPhysicalConstants (Models.hpp L129-153)."""
    a11 = -(gearing**2) * m.Kt / (m.R * spool_radius**2 * load * m.Kv)
    b10 = gearing * m.Kt / (m.R * spool_radius * load)
    return a11, b10


def linear_feedforward(
    m: DCMotor, gearing: float, load: float, spool_radius: float, efficiency: float, angle: float
) -> dict:
    """ComputeLinearFeedforwardGainsCore (feedforward_gains.h L80-97): V per m/s, m/s^2, V."""
    if gearing <= 0 or spool_radius <= 0 or efficiency <= 0 or load <= 0:
        return {"kV": 0.0, "kA": 0.0, "kG": 0.0}
    a11, b10 = linear_position_plant(m, load, spool_radius, gearing)
    ka = (1.0 / b10) / efficiency
    return {"kV": -a11 / b10, "kA": ka, "kG": ka * GRAVITY * math.sin(angle)}


def _controller_plant(m: DCMotor, load, spool_radius, gearing, efficiency):
    """ReCalc's controller plant: the ideal plant with efficiency on the dynamics row
    (feedback_gains.h L92-101, elevator_sim.h L243-252)."""
    a11, b10 = linear_position_plant(m, load, spool_radius, gearing)
    return [[0.0, 1.0], [0.0, a11 * efficiency]], [[0.0], [b10 * efficiency]]


def linear_feedback(
    m: DCMotor, gearing, load, spool_radius, efficiency, q_position, q_velocity, r_volts, dt, delay
) -> dict:
    """ComputeElevatorFeedbackGainsCore (feedback_gains.h L83-113): kP V/m, kD V*s/m."""
    if dt <= 0 or q_position <= 0 or q_velocity <= 0 or r_volts <= 0:
        return {"kP": 0.0, "kD": 0.0}
    a, b = _controller_plant(m, load, spool_radius, gearing, efficiency)
    k = ctl.feedback_gains(a, b, [q_position, q_velocity], r_volts, dt, delay)
    return {"kP": k[0][0], "kD": k[0][1]}


def guessed_limits(
    m: Motor,
    reduction: float,
    load: float,
    spool_diameter: float,
    stator_limit: float,
    supply_limit: float,
    supply_voltage: float,
    angle: float,
    efficiency: float,
    r_volts: float = 12.0,
    travel: float | None = None,
) -> tuple[float, float]:
    """ReCalc calculateGuessedLimits (linear.ts L58-200): profile (max m/s, max m/s^2).

    Per-motor `stator_limit` / `supply_limit`; `efficiency` a fraction. A max-acceleration guess
    from the current the limits allow at stall, a max-speed guess from the back-EMF left after
    holding the load, then (with `travel`) powerFeasibleProfile's search (L202-291) for the
    fastest profile the supply can follow.
    """
    if 0 in (spool_diameter, reduction, load, efficiency, m.quantity):
        return 0.0, 0.0
    g, r, n = reduction, spool_diameter / 2, m.quantity
    r_motor = m.voltage / m.stall_current
    r_eq = r_motor / n
    kt, kv = m.kt, m.kv
    i_free = m.free_current * n
    control_v = min(r_volts, supply_voltage)
    power = supply_voltage * supply_limit * n
    i_from_supply = math.sqrt(max(0.0, power / r_eq))
    i_stator = stator_limit * n
    i_from_voltage = control_v / r_motor * n
    i_accel = min(min(i_stator, i_from_supply), i_from_voltage)
    f_gravity = load * GRAVITY * math.sin(angle)
    f_max = max(0.0, i_accel - i_free) * kt * g * efficiency / r
    a_guess = max(GUESS_FLOOR, (f_max - f_gravity) / load * ACCEL_GUESS_FACTOR)
    i_gravity = f_gravity / (kt * g * efficiency / r) + i_free
    v_drop = i_gravity * r_eq
    v_emf = min(
        min(max(0.0, supply_voltage - v_drop), max(0.0, power / max(0.01, i_gravity) - v_drop)),
        max(0.0, r_volts - v_drop),
    )
    v_guess = max(GUESS_FLOOR, v_emf * kv * r / g * VELO_GUESS_FACTOR)
    if travel is None:
        return v_guess, a_guess
    best = _power_feasible(
        travel,
        v_guess,
        a_guess,
        load,
        f_gravity,
        r_eq,
        i_stator,
        i_free,
        power,
        control_v,
        kt * g * efficiency / r,
        kv * r / g,
    )
    if best is None:
        return v_guess, a_guess
    if best[0] < GUESS_FLOOR:
        return GUESS_FLOOR, GUESS_FLOOR
    return best


def _power_feasible(
    dist,
    v_guess,
    a_guess,
    mass,
    f_gravity,
    r_eq,
    i_stator,
    i_free,
    power,
    control_v,
    force_per_amp,
    mps_per_volt,
):
    """powerFeasibleProfile (linear.ts L218-291)."""
    if not math.isfinite(dist) or dist <= 0:
        return None

    def accel_at(v):
        emf = v / mps_per_volt
        supply_amps = (-emf + math.sqrt(emf * emf + 4 * r_eq * power)) / (2 * r_eq)
        volt_amps = max(0.0, control_v - emf) / r_eq
        amps = min(i_stator, supply_amps, volt_amps)
        return (max(0.0, amps - i_free) * force_per_amp - f_gravity) / mass

    def peak(cruise, a):
        return min(cruise, math.sqrt(a * dist))

    if a_guess <= PROFILE_TRACKING_MARGIN * accel_at(peak(v_guess, a_guess)):
        return None
    best = None
    for step in range(1, 401):
        cruise = step / 400 * v_guess
        a = min(a_guess, PROFILE_TRACKING_MARGIN * accel_at(peak(cruise, a_guess)))
        if a <= GUESS_FLOOR:
            continue
        if cruise * cruise / a >= dist:
            v, t = math.sqrt(a * dist), 2 * math.sqrt(dist / a)
        else:
            v, t = cruise, cruise / a + dist / cruise
        if best is None or t < best[2]:
            best = (v, a, t)
    return None if best is None else (best[0], best[1])


def simulate_elevator(
    m: DCMotor,
    gearing,
    load,
    spool_radius,
    travel,
    stator_limit,
    supply_limit,
    battery_resistance,
    battery_voltage_v,
    angle,
    efficiency,
    max_velocity,
    max_acceleration,
    q_position=0.02,
    q_velocity=0.4,
    r_volts=12.0,
    sensor_delay=0.001,
    control_period=0.001,
    kf_position_sd=2 * 0.0254,
    kf_velocity_sd=40 * 0.0254,
    kf_encoder_sd=0.001 * 0.0254,
    sim_timestep=SIM_TIMESTEP_S,
    decimation=SIM_DECIMATION,
    max_sim_seconds=SIM_MAX_SECONDS,
    filter_time_constant=FILTER_TC_S,
) -> list[dict]:
    """ReCalc SimulateElevatorImpl (elevator_sim.h L184-441) with AngledElevatorSim (L62-110).

    Limits are totals. Returns ReCalc's rows (positions in m), [] for degenerate inputs.
    """
    if (
        max_velocity <= 0
        or max_acceleration <= 0
        or gearing <= 0
        or spool_radius <= 0
        or efficiency <= 0
        or decimation <= 0
        or control_period <= 0
    ):
        return []
    control_steps = max(1, round(control_period / sim_timestep))
    control_dt = control_steps * sim_timestep
    delay_steps = max(0, round(sensor_delay / sim_timestep))
    a11, b10 = linear_position_plant(m, load, spool_radius, gearing)
    sin_a = math.sin(angle)

    def f(x, u):  # elevator_sim.h L82-93
        return (x[1], (a11 * x[1] + b10 * u) * efficiency - GRAVITY * sin_a)

    k_g = (1.0 / b10 / efficiency) * GRAVITY * sin_a
    pa, pb = _controller_plant(m, load, spool_radius, gearing, efficiency)
    c = [[1.0, 0.0]]
    observer = ctl.KalmanFilter(
        pa, pb, c, [kf_position_sd, kf_velocity_sd], [kf_encoder_sd], control_dt
    )
    k = ctl.latency_compensate(
        ctl.lqr(pa, pb, [q_position, q_velocity], [r_volts], control_dt),
        pa,
        pb,
        control_dt,
        sensor_delay,
    )
    ff = ctl.PlantInversionFeedforward(pa, pb, control_dt)
    profile = ctl.TrapezoidProfile(max_velocity, max_acceleration)
    state = ctl.ProfileState(0.0, 0.0)
    goal = ctl.ProfileState(travel, 0.0)
    profile.calculate(0.0, state, goal)
    total_profile = profile.duration()
    kv_sim = -(1.0 / b10) * a11  # ElevatorSim::GetCurrentDraw (ElevatorSim.cpp L85-100)

    x = (0.0, 0.0)
    v_in = battery_voltage_v
    filt = SinglePoleIIR(filter_time_constant, sim_timestep, battery_voltage_v)
    states: list[dict] = []
    t = energy = 0.0
    in_band, band_at, band_index, step = False, 0.0, 0, 0
    reference = [[0.0], [0.0]]
    u = 0.0
    volts = 0.0
    while t < max_sim_seconds and (t < total_profile or not in_band or t - band_at < GOAL_HOLD_S):
        if step % control_steps == 0:
            delayed = (
                states[len(states) - 1 - delay_steps]["positionMeters"]
                if len(states) > delay_steps
                else 0.0
            )
            observer.correct(u, delayed)
            state = profile.calculate(control_dt, state, goal)
            next_ref = [[state.position], [state.velocity]]
            lqr_u = ctl.mul(k, ctl.sub(reference, observer.x))[0][0]
            u = min(max(lqr_u + ff.calculate(reference, next_ref), -r_volts), r_volts)
            observer.predict(u, control_dt)
            reference = next_ref
            volts = u + k_g
        step += 1
        vs = v_in
        v = clamp_voltage(
            volts, x[1] / spool_radius * gearing / m.Kv, m.R, stator_limit, supply_limit, vs
        )
        nx = rkdp(f, x, v, sim_timestep)
        if nx[0] <= 0.0:  # lower limit at 0; the upper limit is infinite (elevator_sim.h L211-222)
            nx = (0.0, 0.0)
        x = nx
        t += sim_timestep
        stator = m.current(x[1] * kv_sim * m.Kv, v) * sgn(v)
        supply = supply_current(stator, v, vs)
        energy += supply * vs * sim_timestep
        filtered = filt(battery_voltage(battery_voltage_v, battery_resistance, supply))
        states.append(
            {
                "positionMeters": x[0],
                "velocityMetersPerSecond": x[1],
                "statorCurrentDrawAmps": stator,
                "supplyCurrentDrawAmps": supply,
                "timeSeconds": t,
                "batteryVoltageVolts": filtered,
                "motorAppliedVoltageVolts": v,
                "motorRpm": x[1] / spool_radius * gearing * 60.0 / (2.0 * math.pi),
                "energyJoules": energy,
                "success": True,
                "timeToGoalSeconds": 0.0,
            }
        )
        now = abs(x[0] - travel) <= GOAL_TOLERANCE_M
        if now and not in_band:
            band_at, band_index = t, len(states) - 1
        in_band = now
        v_in = filtered
    success = bool(states) and in_band
    if states:
        states[-1]["success"] = success
        ttg = states[band_index]["timeSeconds"] if success else states[-1]["timeSeconds"]
        for s in states:
            s["timeToGoalSeconds"] = ttg
    # AverageCurrentsOverDecimationWindows (elevator_sim.h L134-153)
    stator_sum = supply_sum = 0.0
    count = 0
    for i, s in enumerate(states):
        stator_sum += s["statorCurrentDrawAmps"]
        supply_sum += s["supplyCurrentDrawAmps"]
        count += 1
        if i % decimation == 0 or i == len(states) - 1:
            s["statorCurrentDrawAmps"] = stator_sum / count
            s["supplyCurrentDrawAmps"] = supply_sum / count
            stator_sum = supply_sum = 0.0
            count = 0
    return decimate(states, decimation)


# --- API -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Travel:
    seconds: float  # time to enter the goal band (0.5 in), or the timeout
    reached: bool
    end_error_m: float  # travel - final position (ReCalc's End Error)
    max_velocity: float  # profile limits used, m/s and m/s^2
    max_acceleration: float
    rows: list[dict]


@dataclass(frozen=True)
class LinearResult:
    motor: Motor
    reduction: float
    carriage_spool_mm: float
    stall_load_kg: float | None  # held at the given angle; None when horizontal
    kV: float  # V per m/s of the carriage
    kA: float  # V per m/s^2
    kG: float  # V to hold the load
    kP: float  # V per m of carriage error
    kD: float  # V per m/s
    free_speed_mps: float  # carriage speed at motor free speed
    travel: Travel | None = None
    source: str = cite("app/lib/math/linear.ts", "13-291")

    @property
    def stall_load_lb(self) -> float | None:
        return None if self.stall_load_kg is None else self.stall_load_kg / q.LB

    @property
    def phoenix(self) -> dict:
        """kV, kA, kG, kP, kD in CTRE's units: {"rotor": ..., "mechanism": ...}.

        The mechanism is the drum: one rotation moves the carriage pi x the carriage spool
        diameter (twice the drum's for a cascade). kP is V per rotation of error, kD V per rot/s.
        """
        per_rot = math.pi * self.carriage_spool_mm / 1000
        g = phoenix_gains(
            self.kV, self.kA, self.kG, per_rot, self.reduction, kp=self.kP, kd=self.kD
        )
        return g

    def report(self) -> str:
        held = "n/a (horizontal)" if self.stall_load_lb is None else f"{self.stall_load_lb:.2f} lb"
        lines = [
            f"Linear, {self.motor.quantity} x {self.motor.name}, {self.reduction:g}:1, "
            f"carriage spool {self.carriage_spool_mm / 25.4:.3f} in",
            f"  stall load {held}, carriage free speed {self.free_speed_mps / 0.3048:.2f} ft/s",
        ]
        if self.travel:
            tr = self.travel
            lines.append(
                f"  travel {tr.seconds:.3f} s{'' if tr.reached else ' (did not settle)'}, "
                f"end error {tr.end_error_m / 0.0254:+.3f} in, profile "
                f"{tr.max_velocity / 0.0254:.1f} in/s, {tr.max_acceleration / 0.0254:.0f} in/s^2"
            )
        lines += phoenix_lines(self.phoenix, self.reduction)
        lines.append(
            f"  (SI at the carriage: kV {self.kV:.4f} V*s/m, kA {self.kA:.5f} V*s^2/m, "
            f"kP {self.kP:.3f} V/m, kD {self.kD:.4f} V*s/m)"
        )
        return "\n".join(lines)


def linear(
    motor: str | Motor,
    reduction: str,
    spool_diameter: str,
    load: str,
    *,
    quantity: int = 1,
    angle: str = "90 deg",
    cascade: bool = False,
    travel: str | None = "60 in",
    stator_limit: str = "80 A",
    supply_limit: str = "60 A",
    efficiency: str = "100 %",
    supply_voltage: str = "12 V",
    battery_resistance: str = "0.015 Ohm",
    max_velocity: str | None = None,
    max_acceleration: str | None = None,
    q_position: str = "0.02 m",
    q_velocity: str = "0.4 m/s",
    r_volts: str = "12 V",
    control_period: str = "1 ms",
    sensor_delay: str = "1 ms",
) -> LinearResult:
    """A carriage lifted by `quantity` Krakens through `reduction` onto a spool or pulley.

    `angle` is from horizontal (90 deg is an elevator). Defaults are ReCalc's Linear page
    defaults (app/routes/linear.tsx L135-170): current limits per motor; the stall load uses the
    stator limit and the supply voltage (L357-367); the profile's max velocity ("2 m/s") and
    acceleration ("10 m/s^2") are ReCalc's guesses unless given; `travel=None` skips the
    simulation. LQR tolerances q_position / q_velocity / r_volts, the control period and the
    sensor delay are ReCalc's (the delay must be a whole number of periods).
    """
    mot = get_motor(motor, quantity) if isinstance(motor, str) else motor.times(quantity)
    g = read_ratio(reduction, "reduction")
    if not isinstance(cascade, bool):
        raise CalcError(f"cascade must be True or False, got {cascade!r}")
    spool = carriage_spool_diameter(positive_mm(spool_diameter, "spool_diameter"), cascade)
    mass = q.mass(load, "load")
    ang = q.angle(angle, "angle")
    eff = q.percent(efficiency)
    stator = q.current(stator_limit, "stator_limit")
    supply = q.current(supply_limit, "supply_limit")
    vs = q.voltage(supply_voltage, "supply_voltage")
    rb = q.resistance(battery_resistance, "battery_resistance")
    qp = positive_mm(q_position, "q_position") / 1000
    qv = q.velocity(q_velocity, "q_velocity")
    rv = q.voltage(r_volts, "r_volts")
    period = q.positive(control_period, "time", "control_period")
    delay = q.positive(sensor_delay, "time", "sensor_delay", allow_zero=True)
    held = inclined_stall_load(stall_load(mot, stator, spool / 1000, g, eff, vs), ang)
    dc = DCMotor.from_motor(mot)
    radius = spool / 2000
    ff = linear_feedforward(dc, g, mass, radius, eff, ang)
    fb = linear_feedback(dc, g, mass, radius, eff, qp, qv, rv, period, delay)
    tr = None
    if travel is not None:
        dist = positive_mm(travel, "travel") / 1000
        v_max, a_max = guessed_limits(
            mot, g, mass, spool / 1000, stator, supply, vs, ang, eff, rv, dist
        )
        if max_velocity is not None:
            v_max = q.velocity(max_velocity, "max_velocity")
        if max_acceleration is not None:
            a_max = q.positive(max_acceleration, "acceleration", "max_acceleration")
        rows = simulate_elevator(
            dc,
            g,
            mass,
            radius,
            dist,
            stator * mot.quantity,
            supply * mot.quantity,
            rb,
            vs,
            ang,
            eff,
            v_max,
            a_max,
            qp,
            qv,
            rv,
            delay,
            period,
        )
        if rows:
            tr = Travel(
                rows[-1]["timeToGoalSeconds"],
                rows[-1]["success"],
                dist - rows[-1]["positionMeters"],
                v_max,
                a_max,
                rows,
            )
    return LinearResult(
        mot,
        g,
        spool,
        held,
        ff["kV"],
        ff["kA"],
        ff["kG"],
        fb["kP"],
        fb["kD"],
        mot.free_speed / g * spool / 2000,
        tr,
    )
