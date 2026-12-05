# RAPID REACT 2022 assumptions and estimated values

Every number used for this game that is not cited from the game manual or measured in the official
field CAD is listed here, marked ESTIMATED, with where it is used and how to replace it. Shared tooling
assumptions are in `docs/assumptions.md` at the repo root (including the shared timing and rate
defaults A-128..A-131 this pack relies on).

- **A-030..A-077**: robot-generic estimates carried over from `games/crescendo_2024/assumptions.md` and
  `games/rebuilt_2026/assumptions.md` with the same IDs. They are not about the game; they are copied
  because the loader reads only the game's `estimates.yaml` (engine gap E-19).
- **A-140..A-153**: new for RAPID REACT, judgements made on 2026-11-14 during the kickoff dry run. No
  CARGO, HUB or HANGAR has been measured.

| ID | Value | Used in | Basis | Replace with |
|---|---|---|---|---|
| A-030 | Bumper depth 3.25 / 3.4 / 3.6 in. from the FRAME PERIMETER | `bumper_depth`, frame and reach | 3/4 in. plywood + 2.5 in. noodles + cloth (R408) | Measure the team's bumper |
| A-031 | Chassis mass 22 / 27 / 32 kg; 30-50 % scales with perimeter | `chassis_fixed_mass`, `chassis_perimeter_fraction` | Frame, bellypan, electronics, 4 swerve modules | Weigh the built chassis |
| A-032 | Chassis CG height 0.10 / 0.13 / 0.17 m | `chassis_cg_height` | Modules, bellypan and battery low | CAD mass properties |
| A-033 | Bumper mass 1.6 / 2.0 / 2.6 kg per m of perimeter | `bumper_mass_per_m`, R407 bumper weight | Plywood + noodle bumper, same construction rules as 2024 | Weigh a bumper set |
| A-034 | Battery mass 5.4 / 5.9 / 6.4 kg | `battery_mass` | Typical 12 V SLA | Weigh the team's batteries |
| A-035 | Motor current limit 40 / 60 / 80 A; speed fraction 0.7 / 0.8 / 0.9 | `motor_current_limit`, `mechanism_speed_fraction` | Usual FRC settings | Robot logs |
| A-036 | Wheel-carpet friction 0.9 / 1.1 / 1.3; acceleration cap 6 / 8 / 10 m/s² | `wheel_carpet_mu`, `drive_accel_cap` | Swerve tread; driver practice | Robot logs |
| A-037 | Path inefficiency 1.15 / 1.3 / 1.5 | `path_inefficiency`, cycle model drive legs | Open carpet around one central HUB (CRESCENDO values) | Match video, block match |
| A-048 | Intake-to-shooter handoff 0.1 / 0.2 / 0.4 s | `handoff_time` | A ball rolls through an indexer (as REBUILT) | Time the prototype |
| A-059 | RETIRED (step 7b: success rates and defence are no longer modelled) Defence and traffic cycle-time multiplier 1.0 / 1.15 / 1.35 | `defence_factor`, cycle model | Typical qualification play | Match video |
| A-060 | Air density 1.10 / 1.18 / 1.23 kg/m³ | `air_density`, shot model | Indoor arena | Not worth measuring |
| A-064 | Bumper bottom 2.0 / 2.25 / 2.5 in. above the floor | `bumper_bottom_height` | Carried over; the BUMPER ZONE is floor to 7.5 in. (R402), so no 9.5 in. CARGO passes under a bumper | The team's bumper drawing |
| A-073 | Missed-grab re-approach: back off 0.3 / 0.6 / 1.0 m, line up 0.2 / 0.4 / 0.8 s | `reapproach_distance`, `reapproach_align_time` | Carried over | Match video |
| A-077 | Gate: capture-zone rate at least 0.7 / 0.8 / 0.9 | `pickup_success_min`, gate | Judgement | Mentor |
| A-140 | CARGO diameter tolerance ± 0.25 in. | `pieces.yaml size_tolerance` | Manual: not made to any tight tolerance (p.38); CAD bodies 9.6 in. | Measure several CARGO |
| A-141 | CARGO squeeze stiffness 5 / 10 / 20 lbf per in. | `pieces.yaml squeeze_stiffness`, intake and shooter compression | Inflated ball at 3.5 psi (p.38); nothing measured | Press a CARGO 0.5 / 1 / 2 in. on a scale |
| A-142 | CARGO impact stiffness 2e4 / 4e4 / 8e4 s⁻² (MuJoCo solref gain) | `pieces.yaml impact_stiffness`, optional MuJoCo flight | Same order as the other packs' pieces | Drop test, film the bounce |
| A-143 | CARGO friction vs. wheels 0.7 / 0.9 / 1.2 | `pieces.yaml friction_vs_wheels` | Elastomer on felt | Incline / pull test |
| A-144 | CARGO friction vs. polycarbonate 0.3 / 0.45 / 0.6 | `pieces.yaml friction_vs_polycarb` | Felt on smooth plastic | Incline slide test |
| A-145 | CARGO friction vs. carpet 0.4 / 0.6 / 0.8 | `pieces.yaml friction_vs_carpet` | Felt on low-pile carpet; a ball mostly rolls | Pull test |
| A-146 | CARGO restitution 0.83 / 0.87 / 0.91 | `pieces.yaml restitution` | Computed from the manual's bounce test (3 ft. drop, 25-30 in. rebound, p.38) | Drop test on the HUB material |
| A-147 | CARGO drag coefficient 0.45 / 0.55 / 0.65 on its frontal disc | `pieces.yaml aero_drag`, `piece_drag_coefficient`, shot model | Fuzzy sphere below the drag crisis | Film shots at known speed and angle, fit drag |
| A-148 | Bumper band height 4.5 / 5.0 / 5.5 in. | `bumper_height` | R408-A plywood 5 in. ± 0.5 in. | The team's bumper drawing |
| A-149 | CARGO shooter exit speed limit 8 / 10 / 12 m/s | `exit_speed_max`, reach and shot model | No CARGO shooter measured (REBUILT ball value) | Prototype shooter + slow-motion video |
| A-150 | CARGO exit speed / flywheel surface speed 0.4 / 0.5 / 0.6 | `shot_exit_efficiency`, shot model | Ball squeezed between wheel and hood | Prototype shooter |
| A-151 | Shot scatter (1 sigma): pitch and yaw 1.0 / 2.0 / 3.5 deg, speed 2 / 3 / 5 % | `shot_angle_error`, `shot_yaw_error`, `shot_speed_error`, shot model | As REBUILT A-121 (a ball) | Prototype shooter, 30 shots |
| A-152 | The HANGAR (truss, 4 RUNGS, 2 LAUNCH PADS) is one field body, so a hang touching a lower RUNG than the target still counts | `scoring.yaml scored: *_rung`, climb task | FE-2022.step has the HANGAR as one unnamed instance (NAUO11, NAUO15); the climb judges "on the element, no other field body" | Split the RUNGS into their own bodies if the field converter gains a by-part split for static elements |
| A-153 | CARGO restitution on the HUB 0.3 / 0.5 / 0.7 | `pieces.yaml restitution_vs_HUB`, every HUB contact (shots, envelope) | The manual: a CARGO dropped into the UPPER HUB stays (p.25). Rigid panels at the carpet value (0.83) threw it back over the rim; 0.7 and under keep it | Film CARGO dropped and shot into a real HUB; fit the bounce off its panels |
