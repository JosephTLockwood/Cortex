# INFINITE RECHARGE 2020 assumptions and estimated values

Every number used for this game that is not cited from the game manual or the Layout and Marking Diagram is
listed here, marked ESTIMATED, with where it is used and how to replace it. Shared tooling assumptions are in
`docs/assumptions.md` at the repo root.

- **A-030..A-077, A-148, A-150, A-151**: robot-generic estimates carried over from `games/rapidreact_2022/assumptions.md`
  with the same IDs. They are not about the game.
- **A-160..A-177**: new for INFINITE RECHARGE, judgements made on 2026-11-14 during the blind kickoff run (step 6b).
  No POWER CELL, POWER PORT or GENERATOR SWITCH has been measured.

| ID | Value | Used in | Basis | Replace with |
|---|---|---|---|---|
| A-030 | Bumper depth 3.25 / 3.4 / 3.6 in. from the FRAME PERIMETER | `bumper_depth`, frame and reach | 3/4 in. plywood + 2.5 in. noodles + cloth (R24) | Measure the team's bumper |
| A-031 | Chassis mass 22 / 27 / 32 kg; 30-50 % scales with perimeter | `chassis_fixed_mass`, `chassis_perimeter_fraction` | Frame, bellypan, electronics, 4 swerve modules | Weigh the built chassis |
| A-032 | Chassis CG height 0.10 / 0.13 / 0.17 m | `chassis_cg_height` | Modules, bellypan and battery low | CAD mass properties |
| A-033 | Bumper mass 1.6 / 2.0 / 2.6 kg per m of perimeter | `bumper_mass_per_m` | Plywood + noodle bumper | Weigh a bumper set |
| A-034 | Battery mass 5.4 / 5.9 / 6.4 kg | `battery_mass` | Typical 12 V SLA | Weigh the team's batteries |
| A-035 | Motor current limit 40 / 60 / 80 A; speed fraction 0.7 / 0.8 / 0.9 | `motor_current_limit`, `mechanism_speed_fraction` | Usual FRC settings | Robot logs |
| A-036 | Wheel-carpet friction 0.9 / 1.1 / 1.3; acceleration cap 6 / 8 / 10 m/s² | `wheel_carpet_mu`, `drive_accel_cap` | Swerve tread; driver practice | Robot logs |
| A-037 | Path inefficiency 1.15 / 1.3 / 1.5 | `path_inefficiency`, cycle drive legs | Open carpet around a central SHIELD GENERATOR; TRENCH RUN a straight lane | Match video |
| A-048 | Intake-to-shooter handoff 0.1 / 0.2 / 0.4 s | `handoff_time` | A ball rolls through an indexer | Time the prototype |
| A-059 | RETIRED (step 7b: success rates and defence are no longer modelled) Defence and traffic cycle-time multiplier 1.0 / 1.15 / 1.35 | `defence_factor` | Typical qualification play; G10/G11 protected zones | Match video |
| A-060 | Air density 1.10 / 1.18 / 1.23 kg/m³ | `air_density`, shot model | Indoor arena | Not worth measuring |
| A-064 | Bumper bottom 2.0 / 2.25 / 2.5 in. above the floor | `bumper_bottom_height` | The BUMPER ZONE is floor to 7.5 in. (R18): no 7 in. POWER CELL passes under a bumper | The team's bumper drawing |
| A-070 | RETIRED (step 7b: success rates and defence are no longer modelled) Climb success 0.7 / 0.85 / 0.95 | `climb_success` | Carried over | Match video |
| A-073 | Missed-grab re-approach: back off 0.3 / 0.6 / 1.0 m, line up 0.2 / 0.4 / 0.8 s | `reapproach_distance`, `reapproach_align_time` | Carried over | Match video |
| A-148 | Bumper band height 4.5 / 5.0 / 5.5 in. | `bumper_height` | R24-A plywood 5 in. ± 0.5 in. | The team's bumper drawing |
| A-150 | Exit speed / flywheel surface speed 0.4 / 0.5 / 0.6 | `shot_exit_efficiency` | Foam ball squeezed between wheel and hood (as RAPID REACT) | Prototype shooter |
| A-151 | Shot scatter (1 sigma): pitch and yaw 1.0 / 2.0 / 3.5 deg, speed 2 / 3 / 5 % | `shot_*_error`, shot model | As RAPID REACT (a ball) | Prototype shooter, 30 shots |
| A-160 | POWER CELL mass 0.11 / 0.14 / 0.17 kg | `pieces.yaml mass`, loads | Not printed; 2.94 L foam sphere at 37-58 kg/m³ | Weigh one (Kickoff Kit tote) |
| A-161 | POWER CELL squeeze stiffness 3 / 6 / 12 lbf per in. | `pieces.yaml squeeze_stiffness` | Skinned low-density foam | Press one on a scale |
| A-162 | POWER CELL impact stiffness 2e4 / 4e4 / 8e4 s⁻² (MuJoCo solref gain) | `pieces.yaml impact_stiffness`, MuJoCo | Same order as the other packs' pieces | Drop test, film the bounce |
| A-163 | POWER CELL friction vs. wheels 0.8 / 1.0 / 1.3; vs. polycarbonate 0.3 / 0.5 / 0.7; vs. carpet 0.4 / 0.6 / 0.8 | `pieces.yaml friction_*` | Elastomer / plastic on a foam skin | Incline / pull test |
| A-164 | POWER CELL restitution 0.5 / 0.6 / 0.7 | `pieces.yaml restitution` | "Medium Bounce" foam (p.33); no bounce test printed | Drop test |
| A-165 | POWER CELL drag coefficient 0.45 / 0.5 / 0.6 | `pieces.yaml aero_drag`, `piece_drag_coefficient`, shot model | Smooth-skinned sphere below the drag crisis | Film shots, fit drag |
| A-167 | Per-POWER CELL pickup 0.3 / 0.5 / 0.9 s over the bumper; 0.4 / 0.7 / 1.2 s from a Chute | `pickup_time_over_bumper`, `pickup_time_station` (fallbacks) | No intake timed | Time the prototype intake |
| A-168 | POWER CELL intake rate 2 / 4 / 7 per s | `power_cell_intake_rate`, cycle | 7 in. ball every 0.25 s at ~1.8 m/s roller speed | Time the prototype intake on 5 loose balls and on a Chute feed |
| A-169 | Per-POWER CELL shot time 0.2 / 0.3 / 0.6 s (OUTER and INNER) | `outer_port_shot_time`, `inner_port_shot_time` (fallbacks) | Feed into a spun-up flywheel | Prototype shooter |
| A-170 | POWER CELL shot rate 3 / 5 / 8 per s | `outer_port_shot_rate`, `inner_port_shot_rate`, cycle | 5 balls in about 1 s from an indexer; excludes aiming and spin-up | Prototype shooter, film a 5-ball burst |
| A-171 | RETIRED (step 7b: success rates and defence are no longer modelled) OUTER PORT shot success 0.6 / 0.8 / 0.95 | `outer_port_shot_success` | 30 in. hexagon vs a 7 in. ball from 3-6 m | Shot trial, 30 shots |
| A-172 | RETIRED (step 7b: success rates and defence are no longer modelled) INNER PORT shot success 0.2 / 0.4 / 0.7 | `inner_port_shot_success` | 13 in. circle 29.25 in. behind the hexagon; needs a straight-on shot | Shot trial at several angles |
| A-173 | BOTTOM PORT dump 0.2 / 0.3 / 0.6 s per ball; 3 / 6 / 10 balls per s | `bottom_port_place_time`, `bottom_port_place_rate` | Bumpers against the POWER PORT, roll balls out | Prototype dump |
| A-174 | RETIRED (step 7b: success rates and defence are no longer modelled) BOTTOM PORT success 0.85 / 0.95 / 1.0 | `bottom_port_place_success` | 34 in. wide opening vs a 7 in. ball | Prototype dump |
| A-175 | POWER CELL shooter exit speed limit 10 / 13 / 16 m/s | `exit_speed_max`, shot model | Light foam ball; no shooter measured | Prototype shooter + slow-motion video |
| A-176 | CONTROL PANEL: ROTATION 3 / 5 / 8 s, POSITION 4 / 7 / 10 s | `rotation_control_time`, `position_control_time` | 3-5 revolutions at up to 60 rpm; hold a colour 5 s (p.32) | Time a prototype spinner on a CONTROL PANEL |
| A-177 | Climb 4 / 6 / 10 s (no climber in the archetype) | `climb_time` | Single-bar climb plus a BOUNDARY | Time the prototype climber |
