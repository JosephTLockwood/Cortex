# CRESCENDO 2024 assumptions and estimated values

Every number used for this game that is not cited from the game manual or a measured test is
listed here, marked ESTIMATED, with where it is used and how to replace it. Shared tooling
assumptions are in `docs/assumptions.md` at the repo root. Carried over from the earlier pack
(commit 59356d2); "Used in" names that pack's files and phases.

| ID | Value | Used in | Basis | Replace with |
|---|---|---|---|---|
| A-010 | NOTE size tolerance: ESTIMATED ± 0.25 in. on ID, OD and thickness | `pieces/pieces.yaml`, Phase 3 trials | Manual p.34 gives nominal sizes only (mass has a tolerance, geometry does not) | Measure several team NOTES with calipers / tape |
| A-011 | NOTE squeeze stiffness: ESTIMATED 5 / 10 / 20 lbf per in. of tube-section squeeze | `pieces/pieces.yaml`, Phase 3 intake and shooter trials | Soft foam tube, 2 in. section; no NOTE measured | Press a NOTE 0.25 / 0.5 / 0.75 in. on a bathroom scale or force gauge |
| A-012 | NOTE friction vs. intake / shooter wheels: ESTIMATED 0.7 / 0.9 / 1.2 | `pieces/pieces.yaml`, Phase 3 | Elastomer tread on foam | Incline or pull test with the team's wheel material |
| A-013 | NOTE friction vs. polycarbonate: ESTIMATED 0.3 / 0.45 / 0.6 | `pieces/pieces.yaml`, Phase 3 | Foam on smooth plastic, dry | Incline slide test |
| A-014 | NOTE friction vs. carpet: ESTIMATED 0.4 / 0.6 / 0.8 | `pieces/pieces.yaml`, Phase 3 floor intake | Foam on low-pile carpet | Pull test on a carpet sample |
| A-015 | NOTE restitution: ESTIMATED 0.2 / 0.35 / 0.5 | `pieces/pieces.yaml`, Phase 3, Phase 5 | Soft foam, low bounce | Drop test from a known height |
| A-016 | NOTE drag coefficient on the ring's frontal area: ESTIMATED 0.8 / 1.1 / 1.4 | `pieces/pieces.yaml`, Phase 3 shooter trajectories | A 14 in. ring at shot speed is not a point mass | Film shots at known speed and angle, fit drag |
| A-017 | NOTE squeeze energy loss: ESTIMATED 0.1 / 0.25 / 0.4 of the squeeze energy | `pieces/pieces.yaml`, Phase 3 shooter | Foam hysteresis | Exit speed (slow-motion video) vs. wheel RPM |
| A-030 | Bumper depth for space claims: ESTIMATED 3.25 / 3.4 / 3.6 in. from the FRAME PERIMETER | Phase 2 generator (I-02) | ¾ in. backing (R408-A) + 2½ in. noodles (R408-C) + cloth; stacking shown only in Figure 8-6 (image) | Measure the team's 2024-style bumper |
| A-031 | Chassis mass: ESTIMATED 22 / 27 / 32 kg for a 28 x 28 in. frame; 30-50 % scales with perimeter | `brain/design_estimates.yaml`, Phase 2 | Frame, bellypan, electronics, 4 MK5n modules (2.676 kg each, vendor) | Weigh the built chassis |
| A-032 | Chassis CG height: ESTIMATED 0.10 / 0.13 / 0.17 m | Phase 2 tip margin | Modules, bellypan and battery low in the frame | CAD mass properties (Phase 4) |
| A-033 | Bumper mass: ESTIMATED 1.6 / 2.0 / 2.6 kg per m of perimeter | Phase 2 mass, R407 check | Plywood + noodles + cloth (R408) | Weigh a bumper set |
| A-034 | Battery mass: ESTIMATED 5.4 / 5.9 / 6.4 kg | Phase 2 acceleration and CG | Typical 12 V SLA | Weigh the team's batteries |
| A-035 | Motor current limit 40 / 60 / 80 A; speed fraction 0.7 / 0.8 / 0.9 of free speed | Phase 2 move and drive times | Usual FRC settings and battery sag | Robot logs |
| A-036 | Wheel-carpet friction 0.9 / 1.1 / 1.3; acceleration cap 6 / 8 / 10 m/s² | Phase 2 drive times | MK5n tread; driver practice | Robot logs |
| A-037 | Path inefficiency 1.15 / 1.3 / 1.5; detour around the STAGE 1.5 / 2.5 / 3.5 m | Phase 2 cycle times | Traffic and STAGE legs | Match sim (Phase 5) |
| A-038 | Margin under the STAGE: 0.5 / 1 / 1.5 in. below the 27.83 in. clearance | Phase 2 hard filter | Carpet bumps, tolerances | Drive under a STAGE mock-up |
| A-047 | NOTE pickup time: under-bumper 0.25 / 0.4 / 0.7 s; over-bumper 0.4 / 0.7 / 1.1 s | Phase 2 cycle times | Drive-over vs deploy-and-retract | Phase 3 intake trials |
| A-048 | Intake-to-shooter handoff: 0.1 / 0.3 / 0.6 s | Phase 2 | Indexing roller; poses overlap the drive | Phase 3 trials |
| A-049 | Shot time once in position: 0.3 / 0.5 / 0.9 s | Phase 2 | Settle, aim, fire with flywheels spinning | Driver practice |
| A-050 | AMP time: by shooter 0.6 / 1.0 / 1.6 s; by a separate mechanism 0.8 / 1.2 / 1.8 s | Phase 2 | Align and score | Phase 3 trials |
| A-051 | RETIRED (step 7b: success rates and defence are no longer modelled) AMP success: by the shooter with the drive-in shot 0.8 / 0.93 / 0.96 (trials 95.5%; a tilted lob alone best 70%); by a placer 0.85 / 0.93 / 0.98 (trials 100% in sim) | Phase 2 ranking | `reports/phase3/` | Physical AMP mock-up test |
| A-052 | Climb 3 / 5 / 8 s; TRAP placement 2 / 3.5 / 6 s | Phase 2 endgame | Align, hook, lift; place while hanging | Phase 3 trials |
| A-054 | Max NOTE exit speed: 10.0 / 11.5 / 13.0 m/s (Phase 3 shooter trials; Phase 2 had guessed 14 / 17 / 20) | Basis of A-074 only (the shot model's speed cap is the flywheels x A-074; the separate `exit_speed_max` estimate was removed in step 4a) | `reports/phase3/shooter/` | Shooter bench test |
| A-055 | Shot scatter (1 sigma): angle 1.0 / 2.4 / 3.5 deg; speed 2 / 3 / 5 % (Phase 3 shooter trials; Phase 2 had guessed 1 deg, 2 %) | Shot range | `reports/phase3/shooter/` | Shooter bench test |
| A-058 | Usable AMPLIFIED time for our own shots: 10 / 13 / 13 s | Phase 2 points | 10 s + 3 s sensor grace (p.47) | Match sim |
| A-059 | RETIRED (step 7b: success rates and defence are no longer modelled) Defence and traffic cycle-time multiplier: 1.0 / 1.0 / 1.35 (nominal 1.15 -> 1.0 by the step 6 calibration vs TBA OPRs, docs/references/calibration.md) | Phase 2 | Typical qualification play | Match video of our team (not other robots) |
| A-060 | Air density: 1.10 / 1.18 / 1.23 kg/m³ | Phase 2 shot model | Indoor arena | Not worth measuring |
| A-063 | NOTE impact contact gain for MuJoCo: 20,000 / 40,000 / 80,000 s^-2 (MuJoCo's negative solref is an acceleration gain, scaled by the contact's effective mass: for the 0.235 kg NOTE about 4,700 / 9,400 / 18,800 N/m; first recorded as N/m by mistake, corrected 2026-11-12) | `pieces/pieces.yaml`, Phase 3 AMP trials (`brain/pieces.py`) | A-011's slow-squeeze value let the ring sink > 1 in. into plates; impacts give a few mm. AMP trial controls (upright drop scores, flat NOTE rejected) check the behaviour | Drop a NOTE onto a plate and film the bounce height and contact time |
| A-064 | Clearance kept between the NOTE and the bottom of the bumpers: 1/4 in. (bumper bottom 2.25 in.) | `brain/mechanisms/shooter_layout.py`, under-bumper intake | Design choice; carpet bumps | Phase 4 CAD / build |
| A-068 | RETIRED (step 7b: success rates and defence are no longer modelled) Pickup success first time: 0.85 / 0.95 / 1.0 | `estimates.yaml pickup_success`, cycle model | Drive-over intakes rarely miss a still NOTE | Practice-field counts |
| A-069 | RETIRED (step 7b: success rates and defence are no longer modelled) SPEAKER shot success from a fixed spot: 0.8 / 0.92 / 0.98 | `estimates.yaml shot_success`, cycle model | SUBWOOFER shots by good teams; shot scatter A-055 | Shot trials (speed 3 of tool 3) or practice counts |
| A-070 | RETIRED (step 7b: success rates and defence are no longer modelled) Climb success (started in time, ends ONSTAGE): 0.7 / 0.9 / 0.98 | `estimates.yaml climb_success`, cycle model endgame | Typical climbers | Practice counts |
| A-073 | Missed-grab re-approach: back off 0.3 / 0.6 / 1.0 m and drive back in on the drivetrain's trapezoid, plus 0.2 / 0.4 / 0.8 s to line up again | `estimates.yaml reapproach_distance`, `reapproach_align_time`, cycle model (step 4a) | Judgement: a pushed NOTE needs a short back-off and a new line-up | Practice-field timing of a missed grab |
| A-074 | NOTE exit speed = 0.50 / 0.57 / 0.645 x flywheel surface speed | `estimates.yaml shot_exit_efficiency`, `frc/concept/shot.py` (the flywheel speed limit: reach check and shot trial) | Phase 3 shooter trials (A-054): 10.0 / 11.4 / 12.9 m/s exit at 20 m/s surface | Shooter bench test (exit speed vs wheel speed) |
| A-075 | Shot heading scatter 1.0 / 2.4 / 3.5 deg (1 sigma), equal to the measured pitch scatter A-055 | `estimates.yaml shot_yaw_error`, shot trial seeds | No yaw measured; same wheels, same NOTE | Shooter bench test (impact spread across) |
| A-076 | Flying NOTE drag coefficient 0.8 / 1.0 / 1.2 on the area it shows the air (face x abs cos + edge x abs sin of its angle to the flight); no lift, no spin | `estimates.yaml piece_drag_coefficient`, shot trial flight | Blunt-body range; no NOTE measured. A NOTE launched flat flies close to edge-on | Video of shots (range vs exit speed) |
| A-645 | NOTE bending stiffness: ESTIMATED 0.1 / 0.3 / 1.0 lbf per in. of edge drop, half the NOTE held flat and a weight hung from the far edge | `pieces/pieces.yaml` `bending_stiffness`: the bendable ring (`cerebellum/sim/pieces.py`), every NOTE run | A foam ring held by one side droops under its own 8.3 oz; no NOTE measured | Clamp half a NOTE flat on a table edge, hang 1, 2 and 4 oz from the far edge, measure the extra drop |
| A-646 | How far a robot's frame may be from a test's standing place: ESTIMATED 3 / 6 / 12 in. | `tests.yaml` `within`: where a robot may stand when it runs a test (`cerebellum/rate/tests.py`) | A bumper is about 3.5 in. thick; the rest is how far off the mark a driver stops. None measured | Measure where drivers stop against the subwoofer and the podium in practice |
