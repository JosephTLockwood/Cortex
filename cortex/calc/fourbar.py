"""Deploying four-bar intake geometry: link positions through travel, the roller's path and angle,
how far it reaches past the frame perimeter, and the static torque at the drive link.

Not a ReCalc port: this is plain planar kinematics and virtual work, written for Cortex, so its
tests check closed-form cases (a parallelogram stays level, a hand-computed holding torque, ...)
rather than ReCalc's numbers. `docs/build_guide/four_bar.md` says what strong teams build.

Frame: the side view of the robot, x forward (the frame front is `frame_front`), z up, origin on
the carpet under the frame centre, as the FeatureScript blocks. Angles are from +x towards +z.

The four links (names as in a textbook four-bar):
    ground   fixed to the frame, from the crank pivot O2 to the rocker pivot O4
    crank    O2 -> A, length `crank`; the deploy drive turns it (its angle is the input)
    coupler  A -> B, length `coupler`; carries the roller at (u, v) in its own frame
    rocker   O4 -> B, length `rocker`
Closing the loop gives two mirror-image solutions; `branch` +1 takes the one on the left of the
directed line A -> O4, -1 the other. A deploying intake stays on one branch the whole way.

Static torque: with the links held still, the drive must give tau = dU/d(theta), U = sum m g z_cg
over the links' centres of gravity (virtual work: the pins are frictionless and the hard stops
carry nothing). A positive tau lifts (the drive turns the crank towards +theta against gravity).
Dynamic loads (a hit, the roller's inertia, a piece in the roller) are not modelled.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

from cortex.calc import quantities as q
from cortex.calc.motors import Motor
from cortex.calc.motors import motor as get_motor
from cortex.calc.source import CalcError, positive_mm
from cortex.calc.source import mm as read_mm
from cortex.calc.source import ratio as read_ratio
from cortex.units import inches

G = 9.80665  # m/s^2
LBF_IN = 0.45359237 * 9.80665 * 0.0254  # N*m in one lbf*in


@dataclass(frozen=True)
class Pose:
    """One position of the linkage (lengths mm, angles rad)."""

    crank_angle: float
    A: tuple[float, float]
    B: tuple[float, float]
    coupler_angle: float
    rocker_angle: float
    roller: tuple[float, float]  # the roller's centre
    transmission: float  # angle between coupler and rocker, 0..pi/2 (90 deg is best)


@dataclass(frozen=True)
class FourBarResult:
    crank_pivot: tuple[float, float]
    rocker_pivot: tuple[float, float]
    crank: float
    coupler: float
    rocker: float
    roller_uv: tuple[float, float]
    roller_radius: float
    frame_front: float
    branch: int
    poses: list[Pose]
    holding: list[float]  # N*m at the crank, per pose; positive = the drive must lift
    reduction: float
    efficiency: float
    motor: Motor
    stator_limit: float  # A, per motor
    notes: list[str] = field(default_factory=list)

    # --- the ends of travel ---------------------------------------------------------------
    @property
    def stowed(self) -> Pose:
        return self.poses[0]

    @property
    def deployed(self) -> Pose:
        return self.poses[-1]

    # --- reach past the frame ---------------------------------------------------------------
    def roller_front(self, p: Pose) -> float:
        """x of the roller's front surface (mm)."""
        return p.roller[0] + self.roller_radius

    def extension_mm(self, p: Pose) -> float:
        """How far the roller's front is past the frame perimeter (negative: inside)."""
        return self.roller_front(p) - self.frame_front

    @property
    def stow_extension_mm(self) -> float:
        return self.extension_mm(self.stowed)

    @property
    def deployed_extension_mm(self) -> float:
        return self.extension_mm(self.deployed)

    @property
    def max_extension_mm(self) -> float:
        """The most the roller is ever past the perimeter, over the whole travel."""
        return max(self.extension_mm(p) for p in self.poses)

    @property
    def lowest_roller_mm(self) -> float:
        """z of the roller's underside at its lowest, over the travel."""
        return min(p.roller[1] for p in self.poses) - self.roller_radius

    # --- the roller's path and angle --------------------------------------------------------
    @property
    def roller_path(self) -> list[tuple[float, float]]:
        return [p.roller for p in self.poses]

    @property
    def coupler_turn_deg(self) -> float:
        """How far the coupler (and so the roller's ramp or plates) turns from stow to deploy."""
        return math.degrees(self.deployed.coupler_angle - self.stowed.coupler_angle)

    @property
    def min_transmission_deg(self) -> float:
        return math.degrees(min(p.transmission for p in self.poses))

    # --- torque at the drive link -----------------------------------------------------------
    @property
    def peak_holding_nm(self) -> float:
        """The biggest |torque| the drive link needs to hold the linkage still, over the travel."""
        return max(abs(t) for t in self.holding)

    @property
    def peak_holding_at_deg(self) -> float:
        i = max(range(len(self.holding)), key=lambda k: abs(self.holding[k]))
        return math.degrees(self.poses[i].crank_angle)

    @property
    def available_nm(self) -> float:
        """Torque at the crank with the motor at its stator-current limit (kT x current)."""
        per_motor = self.motor.kt * (self.stator_limit - self.motor.free_current)
        return per_motor * self.motor.quantity * self.reduction * self.efficiency

    @property
    def margin(self) -> float:
        """available / peak holding: 1 holds exactly at the current limit, 2 has half to spare."""
        return math.inf if self.peak_holding_nm == 0 else self.available_nm / self.peak_holding_nm

    @property
    def holding_current_a(self) -> float:
        """Stator current per motor to hold the worst pose (above the free current, as kT)."""
        per_motor = self.peak_holding_nm / (self.reduction * self.efficiency * self.motor.quantity)
        return per_motor / self.motor.kt + self.motor.free_current

    def report(self) -> str:
        i = inches
        s, d = self.stowed, self.deployed
        ground = i(math.dist(self.crank_pivot, self.rocker_pivot))
        lines = [
            f"Four-bar intake: crank {i(self.crank):.2f} in, coupler {i(self.coupler):.2f} in, "
            f"rocker {i(self.rocker):.2f} in, ground {ground:.2f} in; crank pivot at "
            f"x {i(self.crank_pivot[0]):.2f}, z {i(self.crank_pivot[1]):.2f} in",
            f"  travel: crank {math.degrees(s.crank_angle):.1f} to "
            f"{math.degrees(d.crank_angle):.1f} deg ({len(self.poses)} poses); coupler turns "
            f"{self.coupler_turn_deg:+.1f} deg; least transmission angle "
            f"{self.min_transmission_deg:.1f} deg",
            f"  roller: stowed x {i(s.roller[0]):.2f}, z {i(s.roller[1]):.2f} in; deployed "
            f"x {i(d.roller[0]):.2f}, z {i(d.roller[1]):.2f} in; lowest underside "
            f"{i(self.lowest_roller_mm):.2f} in",
            f"  past the frame (front at x {i(self.frame_front):.2f} in): stowed "
            f"{i(self.stow_extension_mm):+.2f} in, deployed "
            f"{i(self.deployed_extension_mm):+.2f} in, "
            f"most over the travel {i(self.max_extension_mm):+.2f} in",
            f"  drive: {self.motor.quantity} x {self.motor.name} through {self.reduction:g}:1 at "
            f"{self.efficiency * 100:.0f} % and {self.stator_limit:g} A stator: "
            f"{self.available_nm:.1f} N*m at the crank",
            f"  hold: worst {self.peak_holding_nm:.2f} N*m "
            f"({self.peak_holding_nm / LBF_IN:.1f} lb*in) at crank "
            f"{self.peak_holding_at_deg:.1f} deg; margin {self.margin:.1f}x; "
            f"about {self.holding_current_a:.1f} A per motor to hold it",
        ]
        lines.extend(f"  note: {n}" for n in self.notes)
        return "\n".join(lines)


# --- the kinematics --------------------------------------------------------------------------


def _circle_hit(p0, r0, p1, r1, branch):
    """The intersection of two circles left (+1) or right (-1) of the line p0 -> p1, or None."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    d = math.hypot(dx, dz)
    if d == 0 or d > r0 + r1 or d < abs(r0 - r1):
        return None
    a = (r0 * r0 - r1 * r1 + d * d) / (2 * d)
    h = math.sqrt(max(r0 * r0 - a * a, 0.0))
    mx, mz = p0[0] + a * dx / d, p0[1] + a * dz / d
    # left of the direction p0 -> p1 is (-dz, dx)
    return (mx - branch * h * dz / d, mz + branch * h * dx / d)


def solve_pose(
    crank_pivot: tuple[float, float],
    rocker_pivot: tuple[float, float],
    crank: float,
    coupler: float,
    rocker: float,
    roller_uv: tuple[float, float],
    theta: float,
    branch: int = 1,
) -> Pose:
    """Close the loop at crank angle `theta` (rad), lengths in any one unit.

    Raises CalcError if the links can't close there."""
    A = (crank_pivot[0] + crank * math.cos(theta), crank_pivot[1] + crank * math.sin(theta))
    # the branch is defined by the side of the line A -> O4 the coupler joint B lies on
    B = _circle_hit(A, coupler, rocker_pivot, rocker, branch)
    if B is None:
        raise CalcError(
            f"the links do not close at crank angle {math.degrees(theta):.1f} deg: the coupler and "
            "rocker can't both reach (the linkage locks up there); lengthen or shorten a link, or "
            "end the travel before it"
        )
    cang = math.atan2(B[1] - A[1], B[0] - A[0])
    u, v = roller_uv
    roller = (
        A[0] + u * math.cos(cang) - v * math.sin(cang),
        A[1] + u * math.sin(cang) + v * math.cos(cang),
    )
    rang = math.atan2(B[1] - rocker_pivot[1], B[0] - rocker_pivot[0])
    # angle between the coupler and the rocker at B (the force-transmission angle), folded to 0..90
    mu = abs(math.atan2(math.sin(cang - rang), math.cos(cang - rang)))
    mu = min(mu, math.pi - mu)
    return Pose(theta, A, B, cang, rang, roller, mu)


def fourbar(
    *,
    crank: str,
    coupler: str,
    rocker: str,
    ground: tuple[str, str],
    crank_pivot: tuple[str, str],
    stow_angle: str,
    deploy_angle: str,
    roller_at: tuple[str, str] = ("0 in", "0 in"),
    roller_diameter: str = "2 in",
    frame_front: str = "13 in",
    crank_mass: str = "0.5 lb",
    coupler_mass: str = "1 lb",
    rocker_mass: str = "0.5 lb",
    roller_mass: str = "2 lb",
    motor: str | Motor = "Kraken X44",
    reduction: str = "90:1",
    quantity: int = 1,
    stator_limit: str = "80 A",
    efficiency: str = "85 %",
    branch: int = 1,
    steps: int = 36,
) -> FourBarResult:
    """A four-bar intake: lengths as strings ("9 in"), `ground` the vector from the crank pivot
    to the rocker pivot (x forward, z up), `roller_at` the roller centre in the coupler's frame
    (u along A -> B, v to its left). Sweeps the crank from `stow_angle` to `deploy_angle`.

    Masses are the links' own (centre of gravity at the middle) and the roller assembly's (roller,
    its motor, its belts), carried at `roller_at` on the coupler. The default stator limit is
    ReCalc's arm default (cortex.calc.arm), not a team's number; 5712 sets its own. The default
    efficiency of 85 % is a placeholder for a chain and a planetary, not a measurement.
    """
    a = positive_mm(crank, "crank")
    b = positive_mm(coupler, "coupler")
    c = positive_mm(rocker, "rocker")
    gx, gz = read_mm(ground[0], "ground x"), read_mm(ground[1], "ground z")
    if math.hypot(gx, gz) == 0:
        raise CalcError("ground has no length: the two frame pivots can't be the same point")
    o2 = (read_mm(crank_pivot[0], "crank_pivot x"), read_mm(crank_pivot[1], "crank_pivot z"))
    o4 = (o2[0] + gx, o2[1] + gz)
    uv = (read_mm(roller_at[0], "roller_at u"), read_mm(roller_at[1], "roller_at v"))
    rr = positive_mm(roller_diameter, "roller_diameter") / 2
    front = read_mm(frame_front, "frame_front")
    th0, th1 = q.angle(stow_angle, "stow_angle"), q.angle(deploy_angle, "deploy_angle")
    if th0 == th1:
        raise CalcError("stow_angle and deploy_angle are the same: there is no travel")
    if branch not in (1, -1):
        raise CalcError(f"branch must be 1 or -1, got {branch!r}")
    if isinstance(steps, bool) or not isinstance(steps, int) or steps < 2:
        raise CalcError(f"steps must be a whole number of at least 2, got {steps!r}")
    masses = {
        "crank": q.mass(crank_mass, "crank_mass", allow_zero=True),
        "coupler": q.mass(coupler_mass, "coupler_mass", allow_zero=True),
        "rocker": q.mass(rocker_mass, "rocker_mass", allow_zero=True),
        "roller": q.mass(roller_mass, "roller_mass", allow_zero=True),
    }
    mot = get_motor(motor, quantity) if isinstance(motor, str) else motor.times(quantity)
    g_ratio = read_ratio(reduction, "reduction")
    eff = q.percent(efficiency)
    if not 0 < eff <= 1:
        raise CalcError(f"efficiency must be more than 0 and at most 100 %, got {efficiency!r}")
    lim = q.current(stator_limit, "stator_limit")

    def pose_at(t):
        return solve_pose(o2, o4, a, b, c, uv, t, branch)

    thetas = [th0 + (th1 - th0) * k / (steps - 1) for k in range(steps)]
    poses = [pose_at(t) for t in thetas]

    def potential(p: Pose) -> float:
        """sum m g z (J, z in m) of the links' centres of gravity."""
        z_crank = (o2[1] + p.A[1]) / 2
        z_cpl = (p.A[1] + p.B[1]) / 2
        z_rock = (o4[1] + p.B[1]) / 2
        z_rol = p.roller[1]
        return (
            G
            * (
                masses["crank"] * z_crank
                + masses["coupler"] * z_cpl
                + masses["rocker"] * z_rock
                + masses["roller"] * z_rol
            )
            / 1000
        )

    # tau = dU/dtheta, central difference; at the ends step inwards where the links can't close
    eps = 1e-5
    holding = []
    for t, p in zip(thetas, poses, strict=True):
        try:
            hi, lo = pose_at(t + eps), pose_at(t - eps)
            holding.append((potential(hi) - potential(lo)) / (2 * eps))
        except CalcError:
            try:
                holding.append((potential(pose_at(t + eps)) - potential(p)) / eps)
            except CalcError:
                holding.append((potential(p) - potential(pose_at(t - eps))) / eps)

    res = FourBarResult(
        o2, o4, a, b, c, uv, rr, front, branch, poses, holding, g_ratio, eff, mot, lim
    )
    notes = []
    if res.min_transmission_deg < 30:
        notes.append(
            f"the transmission angle drops to {res.min_transmission_deg:.0f} deg: the links "
            "bind there (textbook rule of thumb: keep it above about 30-40 deg), so the drive "
            "fights the geometry near that pose"
        )
    return replace(res, notes=notes)
