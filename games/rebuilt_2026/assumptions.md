# REBUILT 2026 assumptions and estimated values

Every number used for this game that is not cited from the game manual or measured in the official
field CAD is listed here, marked ESTIMATED, with where it is used and how to replace it. Shared tooling
assumptions are in `docs/assumptions.md` at the repo root.

- **A-030..A-077**: robot-generic estimates carried over from `games/crescendo_2024/assumptions.md`
  with the same IDs (values unchanged unless the row says so). They are not about the game; they are
  copied because the loader reads only the game's `estimates.yaml` (gap G-10).
- **A-110..A-127**: new for REBUILT. No FUEL, HUB or TOWER has been measured; every one of these is
  a judgement made on 2026-11-13 while building the pack.

| ID | Value | Used in | Basis | Replace with |
|---|---|---|---|---|
| A-030 | Bumper depth: ESTIMATED 3.25 / 3.4 / 3.6 in. from the ROBOT PERIMETER | `estimates.yaml bumper_depth`, concept frame and reach | Backing + at least 2.25 in. padding (R402-A) + cloth, within R403's 4.0 in. (carried over) | Measure the team's 2026 bumper |
| A-031 | Chassis mass 22 / 27 / 32 kg; 30-50 % scales with perimeter | `chassis_fixed_mass`, `chassis_perimeter_fraction` | Frame, bellypan, electronics, 4 MK5n modules (carried over) | Weigh the built chassis |
| A-032 | Chassis CG height 0.10 / 0.13 / 0.17 m | `chassis_cg_height` | Modules, bellypan and battery low (carried over) | CAD mass properties |
| A-033 | Bumper mass 1.6 / 2.0 / 2.6 kg per m of perimeter | `bumper_mass_per_m`, R408 with-bumpers weight | 2024 plywood + noodle bumper (carried over); 2026 foam-block bumpers are probably lighter | Weigh a 2026 bumper set |
| A-034 | Battery mass 5.4 / 5.9 / 6.4 kg | `battery_mass` | Typical 12 V SLA (carried over) | Weigh the team's batteries |
| A-035 | Motor current limit 40 / 60 / 80 A; speed fraction 0.7 / 0.8 / 0.9 | `motor_current_limit`, `mechanism_speed_fraction` | Usual FRC settings (carried over) | Robot logs |
| A-036 | Wheel-carpet friction 0.9 / 1.1 / 1.3; acceleration cap 6 / 8 / 10 m/s² | `wheel_carpet_mu`, `drive_accel_cap` | MK5n tread; driver practice (carried over) | Robot logs |
| A-037 | Path inefficiency 1.2 / 1.4 / 1.7 (CHANGED from 1.15 / 1.3 / 1.5) | `path_inefficiency`, cycle model drive legs | Every ALLIANCE ZONE to NEUTRAL ZONE trip crosses a BUMP or goes under a TRENCH; loose FUEL on the carpet | Match video, block match |
| A-048 | Intake-to-shooter handoff 0.1 / 0.2 / 0.4 s (CHANGED from 0.1 / 0.3 / 0.6) | `handoff_time` | A ball rolls through an indexer | Time the prototype |
| A-059 | RETIRED (step 7b: success rates and defence are no longer modelled) Defence and traffic cycle-time multiplier 1.0 / 1.15 / 1.35 | `defence_factor`, cycle model | Typical qualification play (carried over) | Match video |
| A-060 | Air density 1.10 / 1.18 / 1.23 kg/m³ | `air_density`, shot trial | Indoor arena (carried over) | Not worth measuring |
| A-068 | RETIRED (step 7b: success rates and defence are no longer modelled) Pickup success first time 0.85 / 0.95 / 1.0 | `pickup_success`, cycle model | Written for a NOTE (carried over) | Intake trial with FUEL, practice counts |
| A-070 | RETIRED (step 7b: success rates and defence are no longer modelled) Climb success 0.7 / 0.9 / 0.98 | `climb_success` | Typical climbers (carried over) | Practice counts |
| A-073 | Missed-grab re-approach: back off 0.3 / 0.6 / 1.0 m, line up 0.2 / 0.4 / 0.8 s | `reapproach_distance`, `reapproach_align_time` | Carried over; with loose FUEL everywhere a robot rarely backs off for one ball | Match video |
| A-077 | Gate: intake-grab trial rate at least 0.7 / 0.8 / 0.9 | `pickup_success_min`, gate | Judgement (carried over) | Mentor |
| A-110 | FUEL diameter tolerance ± 0.15 in. | `pieces.yaml size_tolerance` | Manual gives the nominal 5.91 in. only; FUEL wears (p.33). The CAD FUEL bodies measure 0.157-0.159 m (6.2-6.3 in.), larger than the manual's 5.91 in. | Measure several FUEL with calipers |
| A-111 | FUEL squeeze stiffness 10 / 20 / 40 lbf per in. | `pieces.yaml squeeze_stiffness`, intake and shooter compression | "High density foam ball"; nothing measured | Press a FUEL 0.25 / 0.5 / 1 in. on a scale |
| A-112 | FUEL impact stiffness 2e4 / 4e4 / 8e4 s⁻² (MuJoCo solref gain) | `pieces.yaml impact_stiffness`, shot trial bounces | Same order as the NOTE (A-063) for want of a measurement | Drop test, film the bounce |
| A-113 | FUEL friction vs. wheels 0.7 / 0.9 / 1.2 | `pieces.yaml friction_vs_wheels` | As A-012 (NOTE) | Incline / pull test |
| A-114 | FUEL friction vs. polycarbonate 0.3 / 0.45 / 0.6 | `pieces.yaml friction_vs_polycarb` | As A-013 | Incline slide test |
| A-115 | FUEL friction vs. carpet 0.4 / 0.6 / 0.8 | `pieces.yaml friction_vs_carpet` | As A-014; a ball mostly rolls | Pull test |
| A-116 | FUEL restitution 0.3 / 0.45 / 0.6 | `pieces.yaml restitution`, shot trial | High-density foam ball, bouncier than a NOTE | Drop test from a known height |
| A-117 | FUEL drag coefficient 0.4 / 0.5 / 0.6 on its frontal disc | `pieces.yaml aero_drag`, `estimates.yaml piece_drag_coefficient`, shot trial | Sphere below the drag crisis | Film shots at known speed and angle, fit drag |
| A-118 | Bumper bottom 2.0 / 2.25 / 2.5 in. above the floor; band height 4.5 / 5.0 / 5.5 in. | `bumper_bottom_height`, `bumper_height` | R405: padding and backing must fill 2.5-5.75 in.; R402: at least 4.5 in. tall | The team's bumper drawing |
| A-120 | FUEL shooter exit speed limit 8 / 10 / 12 m/s | `exit_speed_max`, reach check | No FUEL shooter measured | Prototype shooter + slow-motion video |
| A-121 | Shot scatter (1 sigma): pitch and yaw 1.0 / 2.0 / 3.5 deg, speed 2 / 3 / 5 % | `shot_angle_error`, `shot_yaw_error`, `shot_speed_error`, shot trial | Low end of the NOTE range (A-055); a ball is rounder | Prototype shooter, 30 shots |
| A-122 | FUEL exit speed / flywheel surface speed 0.4 / 0.5 / 0.6 | `shot_exit_efficiency`, shot trial | Ball squeezed between wheel and hood | Prototype shooter |
| A-124 | Pickup time per FUEL, over-bumper rollers: 0.3 / 0.5 / 0.9 s | `pickup_time_over_bumper`, cycle model | Driving through loose FUEL with the intake down; the cycle model takes ONE piece per trip (G-01) | Time the prototype intake |
| A-125 | HUB shot time per FUEL: 0.15 / 0.3 / 0.6 s | `hub_shot_time`, cycle model | Feed into spun-up flywheels; robots fire several per second | Prototype shooter |
| A-126 | RETIRED (step 7b: success rates and defence are no longer modelled) HUB shot success from the ALLIANCE ZONE: 0.6 / 0.8 / 0.95 | `hub_shot_success`, cycle model until a shot trial replaces it | Big opening, but the funnel rim and net bounce FUEL out | Shot trial; prototype counts |
| A-127 | LEVEL 1 climb time 3 / 5 / 8 s | `climb_time` | As CRESCENDO A-052 | Practice counts |
| A-129 | FUEL intake rate 3 / 6 / 12 per s | `fuel_intake_rate`: a trip's pickup = carry / rate (step 6a) | Roller mouth geometry, not timed | Time the prototype intake through a FUEL pile |
| A-130 | HUB shot rate 4 / 10 / 20 per s | `hub_shot_rate`: a trip's shots = carry / rate | Indexer belt speed / FUEL spacing, not timed | Time the prototype shooter emptying the hopper |
| A-128 | FUEL per trip (hopper) 20 / 40 / 60 | `fuel_per_trip`: pieces per trip in the game analysis (an archetype's `carry:` wins) | Hopper volume under the TRENCH / FUEL volume x 0.6 packing (step 6a) | The prototype hopper's count |
