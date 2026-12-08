"""Pieces a second in, through and out of a concept, and a cycle's time: simple, honest budgets, one line per limit.

Moved from Cerebellum's rate/budget.py (2026-12-05, Phase A part 2) and reworked on what Cortex has:
- the motors are the concept's `CX motor` lines (each archetype's Kraken slots: kind, count, reduction, the
  roller or wheel it drives), and their figures are CTRE's dyno constants in `cortex.calc.motors` (team rule:
  Kraken X60 and X44 only; Cerebellum's robots had REV NEO figures as a stand-in, then WCP's published table);
- intake, hopper floor and feeder rates come from those motors' surface speeds, where Cerebellum only had the
  pack's per-lane estimates; the pack's estimate is still printed beside each and still binds where it is the
  real limit (taking pieces off the carpet while driving through them);
- shooter spin-up, the shot and recovery come from `cortex.calc.flywheel` (ReCalc's flywheel on WPILib's
  simulation, CTRE's curves), the wheel speed chosen so ReCalc's single-hooded shot leaves at the release speed;
- the hopper's capacity is the hopper archetype's own `holds:` (it uses the pack's packing method).
Driving is not simulated. Every number is the pack's (estimates, rules), a CX line's, cortex.calc's, or a named
ESTIMATED constant below with its basis.

CX lines read: `CX motor arch:<a> role:<r> kind:X60|X44 count:<n> reduction:<g> [out_d_in:<d>]` and
`CX arch <name> ...` (intake `width_in`, hopper `bin_in`, `lanes`, `holds`, spindexer `holds`, shooter `lanes`).
Stages: hopper floor (across the bin), hopper cross and spindexer drum (one at a time), hopper feeder or spindexer
lifter (one a lane)."""
import math
from dataclasses import dataclass
from itertools import combinations

import numpy as np

from cortex.calc import motors as calc_motors
from cortex.calc.flywheel import flywheel, shot
from cortex.concept import pack
from cortex.concept.cx import PAIR, Concept

IN, FT, LB = 0.0254, 0.3048, 0.45359237

SHOT_ENERGY_EFFICIENCY = (0.3, 0.4, 0.5)   # ESTIMATED share of the wheel's energy drop that ends up in the piece's
                                           # flight (Cerebellum's, unchanged); none measured
ROLLER_GRIP = (0.4, 0.5, 0.8)              # ESTIMATED piece speed / surface speed of the roller or belt moving it;
                                           # basis: a ball driven by a moving surface on one side and a fixed one
                                           # on the other rolls at half the surface speed (belts both sides: nearer
                                           # 1); none measured
FLYWHEEL_LB_PER_LANE = (0.5, 1.0, 1.5)     # ESTIMATED flywheel mass per piece-width of wheel; basis: none
DRIVE_SPEED = (3.0, 4.0, 5.0)              # ESTIMATED m/s top speed when the pack has none (Cerebellum's)
PICKUP_SECONDS = (0.4, 0.7, 1.2)           # ESTIMATED per piece when the pack has no intake rate (Cerebellum's)
MOTOR_LIMIT_A, SPEED_FRACTION = 60.0, 0.8  # ESTIMATED when the pack has no motor_current_limit /
                                           # mechanism_speed_fraction (Cerebellum's)
PATH_FACTOR, DRIVE_ACCEL = 1.3, 8.0        # ESTIMATED when the pack has no path_inefficiency / drive_accel_cap
PLACE_SECONDS = (0.4, 0.8, 1.4)            # ESTIMATED line up and let go when the pack has no place_time


@dataclass(frozen=True)
class Slot:
    """One Kraken slot of an archetype, from its `CX motor` line."""
    arch: str
    role: str
    kind: str
    count: int
    reduction: float
    out_d: float | None          # the roller or wheel it drives (m)

    @property
    def motor(self) -> calc_motors.Motor:
        return calc_motors.motor(f"Kraken {self.kind}", self.count)

    def surface(self, fraction: float) -> float:
        """Surface speed (m/s) of what it drives at `fraction` of free speed."""
        return self.motor.free_speed / self.reduction * (self.out_d or 0) / 2 * fraction

    def says(self) -> str:
        n = f"{self.count} x " if self.count > 1 else ""
        on = f" on {self.out_d / IN:g} in." if self.out_d else ""
        return f"{n}Kraken {self.kind} {self.reduction:g}:1{on}"


def slots(concept: Concept) -> dict[tuple[str, str], Slot]:
    """{(arch, role): Slot} from the concept's own `CX motor` lines (not the bench's)."""
    out = {}
    for line in concept.lines:
        # an archetype's slot line; a placed motor (motors.fs's `CX motor <name> X44 face_holes=...`) is not one
        if line.startswith("CX motor ") and " arch:" in line:
            f = dict(PAIR.findall(line))
            out[(f["arch"], f["role"])] = Slot(f["arch"], f["role"], f["kind"], int(f["count"]), float(f["reduction"]),
                                               float(f["out_d_in"]) * IN if "out_d_in" in f else None)
    return out


def arch(concept: Concept, name: str) -> dict:
    """The fields of the concept's `CX arch <name>` line ({} if it has none)."""
    for line in concept.lines:
        if line.startswith(f"CX arch {name} "):
            return dict(PAIR.findall(line))
    return {}


def power(m: calc_motors.Motor, limit_a: float, fraction: float) -> float:
    """Watts m.quantity motors put into a wheel running at `fraction` of free speed: torque is the smaller of what the
    current limit allows and what the motor has left at that speed (Cerebellum's formula)."""
    torque = min(m.stall_torque / m.stall_current * (limit_a - m.free_current), m.stall_torque * (1 - fraction))
    return m.quantity * torque * fraction * m.free_speed


def drive_seconds(metres: float, speed: float, accel: float) -> float:
    """Time to drive a straight line from rest to rest."""
    return 2 * np.sqrt(metres / accel) if metres < speed ** 2 / accel else metres / speed + speed / accel


def wheel_for(exit_speed: float, r_w: float, wheel_kg: float, ball_kg: float, r_b: float,
              cap: float) -> tuple[float, bool]:
    """The wheel speed (rad/s, at most `cap`) at which ReCalc's single-hooded shot (cortex.calc.flywheel.shot) leaves
    at `exit_speed`, and whether it is reachable."""
    def out(w):
        return shot("single-hooded", w, r_w, wheel_kg * r_w ** 2 / 2, ball_kg, r_b, 0.4 * ball_kg * r_b ** 2)[
            "exit_velocity"]
    if out(cap) < exit_speed:
        return cap, False
    lo, hi = 0.0, cap
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if out(mid) < exit_speed else (lo, mid)
    return hi, True


class Budget:
    """The rate budget of one concept in one game, for a target marker (its name picks the pack's shot estimates)
    and the piece it takes."""

    def __init__(self, concept: Concept, game: str, piece, target: str, root=pack.GAMES):
        self.concept, self.game, self.pc, self.target = concept, game, piece, target
        self.found = {e.where: e for e in pack.entries(game, root)[0]}
        self.slots = slots(concept)
        self.used = {}

    def est(self, keys, default=None):
        """The first of these estimates.yaml keys the pack has: (SI nominal, key). Else (default, None)."""
        for key in keys:
            e = self.found.get(f"estimates.yaml:estimates.{key}")
            if e:
                self.used[key] = e.data
                return e.si, key
        return default, None

    def _shot_rate_pack(self):
        words = self.target.split("_")
        return self.est([f"{w}_shot_rate" for w in words])

    def _place_time(self):
        """The pack's time to line up and let go at this target: the most specific `<words>_place_time` its name
        holds (its words in order, some left out), else `place_time`."""
        words = self.target.split("_")
        runs = sorted({"_".join(c) for k in range(1, len(words) + 1) for c in combinations(words, k)},
                      key=lambda w: -w.count("_"))
        return self.est([f"{w}_place_time" for w in runs] + ["place_time"])

    def placing(self, setting: str | None) -> dict | None:
        """A robot with joints placing at an exit setting: the move from its pickup pose (`intake` if it has one,
        else its first) to the setting's pose and back (cortex.concept.rig, every joint on its motor line), and the
        pack's place time. None for a robot with no joint or a setting that names no pose."""
        rig = self.concept.rig
        pose = rig.pose_of(setting) if rig is not None and setting else None
        if pose is None:
            return None
        pick = "intake" if "intake" in rig.poses else rig.poses[0]
        there, back = rig.move_seconds(pick, pose), rig.move_seconds(pose, pick)
        place, key = self._place_time()
        place = PLACE_SECONDS[1] if place is None else place
        return {"pick": pick, "pose": pose, "there": there, "back": back, "place": place, "key": key,
                "total": there["t_s"] + place + back["t_s"]}

    def numbers(self, speed: float, setting: str | None = None) -> dict:
        """Every rate at a release speed (m/s), and at an exit setting for a robot with joints: {lines: [(ok, text)],
        intake, floor, feed, power, firing, binding, holds, spin_up, recovery, place, ...}."""
        pc, out, lines = self.pc, {}, []
        amps = self.est(["motor_current_limit"], MOTOR_LIMIT_A)[0]
        fraction = self.est(["mechanism_speed_fraction"], SPEED_FRACTION)[0]
        grip, d = ROLLER_GRIP[1], pc.length
        moving = f"{fraction:.0%} of free speed, {grip:.0%} grip ESTIMATED"

        def across(width_in):
            return max(int(float(width_in) * IN // d), 1)

        # intake: what the roller can swallow, and what the pack says driving through loose pieces gives
        pack_in, key_in = self.est([f"{pc.name}_intake_rate"])
        if pack_in is None:
            each, key_in = self.est(["pickup_time_over_bumper"], PICKUP_SECONDS[1])
            pack_in = 1 / each
        roller = self.slots.get(("intake", "roller"))
        if roller and roller.out_d:
            n = across(arch(self.concept, "intake").get("width_in", d / IN))
            v = roller.surface(fraction) * grip
            out["roller"] = n * v / d
            out["intake"] = min(out["roller"], pack_in)
            lines.append((True, f"intake: {roller.says()} moves a {pc.name} at {v / FT:.1f} ft/s "
                                f"({moving}), {n} across "
                          f"the mouth = {out['roller']:.0f} a second; the pack's {key_in or 'ESTIMATED'} (taking them "
                          f"off the carpet) is {pack_in:.1f}: {out['intake']:.1f} a second"))
        else:
            out["intake"] = pack_in
            lines.append((True, f"intake: no roller motor line; the pack's {key_in or 'ESTIMATED'}: "
                                f"{pack_in:.1f} a second"))

        # through the storage: a hopper's floor belt across the bin; one at a time through a cross belt or a
        # spindexer's drum (pieces reach the column at the drum's speed one piece out from it)
        hop = arch(self.concept, "hopper") or arch(self.concept, "spindexer")
        limits = {}
        floor = self.slots.get(("hopper", "floor"))
        if floor and floor.out_d and "bin_in" in hop:
            n = across(hop["bin_in"].split("x")[1])
            v = floor.surface(fraction) * grip
            limits["hopper floor"] = n * v / d
            lines.append((True, f"hopper floor: {floor.says()} moves them at {v / FT:.1f} ft/s, {n} across the bin = "
                          f"{limits['hopper floor']:.1f} a second"))
        for key, what in ((("hopper", "cross"), "a cross belt"), (("spindexer", "drum"), "the drum")):
            stage = self.slots.get(key)
            if stage and stage.out_d:
                v = stage.surface(fraction) * grip
                name = " ".join(key)
                limits[name] = v / d
                lines.append((True, f"{name}: {stage.says()} moves them at {v / FT:.1f} ft/s, one at a time through "
                              f"{what} = {limits[name]:.1f} a second"))
        lanes = int(arch(self.concept, "shooter").get("lanes") or len(next(iter(self.concept.settings.values())).lanes))
        feeder = self.slots.get(("hopper", "feeder")) or self.slots.get(("spindexer", "lifter"))
        per_lane_pack, key_feed = self._shot_rate_pack()
        put = self.placing(setting) if not self.slots.get(("shooter", "flywheel")) else None
        if put:
            out["placing"] = put
            limits["place"] = 1 / put["total"]

            def leg(m):
                return f"{m['t_s']:.2f} s" + (f" ({m['slowest']} slowest)" if m["slowest"] else "")
            lines.append((True, f"place: {put['pick']} to {put['pose']} {leg(put['there'])}, the pack's "
                          f"{put['key'] or 'ESTIMATED'} {put['place']:.1f} s, back {leg(put['back'])} = "
                          f"{put['total']:.2f} s a {pc.name} (joints on their motor lines, cortex.calc)"))
        elif feeder and feeder.out_d:
            v = feeder.surface(fraction) * grip
            limits["feeder"] = lanes * v / d
            also = f" (the pack's {key_feed}: {per_lane_pack:.0f} a lane)" if key_feed else ""
            lines.append((True, f"feeder: {feeder.says()} lifts them at {v / FT:.1f} ft/s, one {pc.name} apart, "
                          f"{lanes} lane{'s' * (lanes > 1)} = {limits['feeder']:.1f} a second{also}"))
        else:
            per = per_lane_pack if per_lane_pack is not None else 1 / self.est(["shot_time"], 0.5)[0]
            limits["feed"] = lanes * per
            lines.append((True, f"feed: no feeder motor line; {lanes} lanes x {per:.1f} a second "
                          f"({'pack ' + key_feed if key_feed else 'ESTIMATED'}) = {limits['feed']:.1f} a second"))

        # the shooter: power at the wheel, and the wheel itself (spin-up, the shot, recovery) from cortex.calc
        wheel = self.slots.get(("shooter", "flywheel"))
        if wheel:
            watts = power(wheel.motor, amps, fraction)
            joules = 0.5 * pc.mass * speed ** 2 / SHOT_ENERGY_EFFICIENCY[1]
            limits["power"] = watts / joules
            lines.append((True, f"power: {wheel.count} x Kraken {wheel.kind} give {watts:.0f} W at the wheel "
                          f"({amps:.0f} A limit, {fraction:.0%} of free speed); a {pc.name} at {speed / FT:.1f} "
                          f"ft/s takes {joules:.0f} J "
                          f"({SHOT_ENERGY_EFFICIENCY[1]:.0%} efficient, ESTIMATED) = {limits['power']:.1f} a second"))
            if wheel.out_d:
                kg = FLYWHEEL_LB_PER_LANE[1] * lanes * LB
                cap = wheel.motor.free_speed / wheel.reduction
                w, ok = wheel_for(speed, wheel.out_d / 2, kg, pc.mass, d / 2, cap)
                rpm = w * 30 / math.pi
                f = flywheel(wheel.motor.name, f"{wheel.reduction:g}:1", f"{wheel.out_d / IN:g} in", f"{kg / LB:g} lb",
                             f"{rpm:.3f} rpm", quantity=wheel.count, ball=(f"{d / IN:g} in", f"{pc.mass / LB:g} lb"),
                             stator_limit=f"{amps:g} A")
                out |= {"spin_up": f.spin_up.seconds, "recovery": f.recovery.seconds if f.recovery else None,
                        "wheel_rpm": rpm, "exit": f.shot["exit_velocity"] if f.shot else None}
                eff = self.est(["shot_exit_efficiency"])
                ratio = speed / (w * wheel.out_d / 2)
                pack_ratio = f"; the pack's shot_exit_efficiency is {eff[0]:.0%}" if eff[1] else ""
                lines.append((ok, (f"shooter: {wheel.says()}, wheel {kg / LB:g} lb ESTIMATED: "
                                   f"{speed / FT:.1f} ft/s needs "
                                   f"{rpm:.0f} rpm (ReCalc's single-hooded shot, exit {ratio:.0%} of surface speed"
                                   f"{pack_ratio}); spin-up {f.spin_up.seconds:.2f} s; after each {pc.name} the wheel "
                                   f"drops to {f.shot['post_shot_omega'] * 30 / math.pi:.0f} rpm and is back in "
                                   f"{f.recovery.seconds:.3f} s") if ok else
                              f"WARNING shooter: {wheel.says()} cannot reach {speed / FT:.1f} ft/s (free speed "
                              f"{cap * 30 / math.pi:.0f} rpm)"))
        binding = min(limits, key=limits.get)
        firing = limits[binding]
        holds = int(hop["holds"]) if "holds" in hop else 1
        lines.append((True, f"hopper: holds {holds} {pc.name} ({'CX arch' if 'holds' in hop else 'no hopper'}); "
                      f"empties in {holds / firing:.1f} s"))
        lines.append((True, f"firing rate {firing:.1f} a second at {speed / FT:.1f} ft/s: {binding} is the limit"))
        return out | {"lines": lines, "firing": firing, "binding": binding, "holds": holds, "lanes": lanes} | {
            k: v for k, v in limits.items()}

    def cycle(self, n: dict, where, pickup: str, spot: dict) -> tuple[dict, str]:
        """One cycle: from the pickup marker drive to where the release stands, empty the hopper, drive back, fill
        it. Spin-up overlaps the drive. (The pickup is assumed reachable: no field check yet.)"""
        line = float(np.linalg.norm(np.asarray(spot["position"][:2]) - np.asarray(where[:2])))
        factor = self.est(["path_inefficiency"], PATH_FACTOR)[0]
        leg = drive_seconds(line * factor, self.est(["drive_speed_max"], DRIVE_SPEED[1])[0],
                            self.est(["drive_accel_cap"], DRIVE_ACCEL)[0])
        # the pack's own time for this kind of pickup (`pickup_time_<word>`, a word of the pickup marker's name) when
        # it has one: taking a piece at a station is not driving through loose ones
        each, key = self.est([f"pickup_time_{w}" for w in pickup.split("_")])
        pick = n["holds"] * each if key else n["holds"] / n["intake"]
        release = n["holds"] / n["firing"]
        late = max(0.0, n.get("spin_up", 0.0) - leg)
        total = 2 * leg + pick + release + late
        text = (f"from {pickup}: drive 2 x {leg:.1f} s ({line / IN:.0f} in. x {factor:g} path factor), pick "
                f"{n['holds']} in {pick:.1f} s{f' (the pack{chr(39)}s {key})' if key else ''}, "
                f"release in {release:.1f} s ({n['firing']:.1f} a second, {n['binding']} limits it)"
                f"{f', waits {late:.1f} s for the wheel' if late else ''} = {total:.1f} s")
        return {"pickup": pickup, "leg": leg, "pick_s": pick, "pick_key": key, "release_s": release, "late_s": late,
                "total": total, "pieces": n["holds"], "per_s": n["holds"] / total,
                "placing": n.get("placing")}, text
