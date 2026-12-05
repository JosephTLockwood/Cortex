# CHARGED UP 2023 assumptions and estimated values

Every number used for this game that is not cited from the game manual or measured from the field CAD
is listed here, marked ESTIMATED, with where it is used and how to replace it. Shared tooling
assumptions are in `docs/assumptions.md` at the repo root (A-001.., A-100..A-127).

- A-030..A-077: robot-generic estimates carried over unchanged from `games/crescendo_2024/assumptions.md`
  (same IDs, rows copied below). Their "Used in" columns still name that pack's old phases; several say
  NOTE or STAGE. They belong in shared tooling (gap list).
- A-200..A-217: CONE and CUBE physical properties (`pieces/pieces.yaml`).
- A-220..A-226: CHARGED UP cycle and placement estimates.

| ID | Value | Used in | Basis | Replace with |
|---|---|---|---|---|
| A-030 | Bumper depth for space claims: ESTIMATED 3.25 / 3.4 / 3.6 in. from the FRAME PERIMETER | Phase 2 generator (I-02) | ¾ in. backing (R408-A) + 2½ in. noodles (R408-C) + cloth; stacking shown only in Figure 8-6 (image) | Measure the team's 2024-style bumper |
| A-031 | Chassis mass: ESTIMATED 22 / 27 / 32 kg for a 28 x 28 in. frame; 30-50 % scales with perimeter | `brain/design_estimates.yaml`, Phase 2 | Frame, bellypan, electronics, 4 MK5n modules (2.676 kg each, vendor) | Weigh the built chassis |
| A-032 | Chassis CG height: ESTIMATED 0.10 / 0.13 / 0.17 m | Phase 2 tip margin | Modules, bellypan and battery low in the frame | CAD mass properties (Phase 4) |
| A-033 | Bumper mass: ESTIMATED 1.6 / 2.0 / 2.6 kg per m of perimeter | Phase 2 mass, R407 check | Plywood + noodles + cloth (R408) | Weigh a bumper set |
| A-034 | Battery mass: ESTIMATED 5.4 / 5.9 / 6.4 kg | Phase 2 acceleration and CG | Typical 12 V SLA | Weigh the team's batteries |
| A-035 | Motor current limit 40 / 60 / 80 A; speed fraction 0.7 / 0.8 / 0.9 of free speed | Phase 2 move and drive times | Usual FRC settings and battery sag | Robot logs |
| A-036 | Wheel-carpet friction 0.9 / 1.1 / 1.3; acceleration cap 6 / 8 / 10 m/s² | Phase 2 drive times | MK5n tread; driver practice | Robot logs |
| A-037 | Path inefficiency 1.15 / 1.3 / 1.5; detour around the STAGE 1.5 / 2.5 / 3.5 m | Phase 2 cycle times | Traffic and STAGE legs | Match sim (Phase 5) |
| A-047 | NOTE pickup time: under-bumper 0.25 / 0.4 / 0.7 s; over-bumper 0.4 / 0.7 / 1.1 s | Phase 2 cycle times | Drive-over vs deploy-and-retract | Phase 3 intake trials |
| A-048 | Intake-to-shooter handoff: 0.1 / 0.3 / 0.6 s | Phase 2 | Indexing roller; poses overlap the drive | Phase 3 trials |
| A-059 | RETIRED (step 7b: success rates and defence are no longer modelled) Defence and traffic cycle-time multiplier: 1.0 / 1.0 / 1.35 (nominal 1.15 -> 1.0 by the step 6 calibration vs TBA OPRs, docs/references/calibration.md) | Phase 2 | Typical qualification play | Match video of our team (not other robots) |
| A-068 | RETIRED (step 7b: success rates and defence are no longer modelled) Pickup success first time: 0.85 / 0.95 / 1.0 | `estimates.yaml pickup_success`, cycle model | Drive-over intakes rarely miss a still NOTE | Practice-field counts |
| A-073 | Missed-grab re-approach: back off 0.3 / 0.6 / 1.0 m and drive back in on the drivetrain's trapezoid, plus 0.2 / 0.4 / 0.8 s to line up again | `estimates.yaml reapproach_distance`, `reapproach_align_time`, cycle model (step 4a) | Judgement: a pushed NOTE needs a short back-off and a new line-up | Practice-field timing of a missed grab |
| A-077 | Gate: intake-grab trial rate at least 0.7 / 0.8 / 0.9 | `estimates.yaml pickup_success_min`, `frc/evaluate/gate.py` | Judgement: below 0.8 a robot spends a large share of its cycles re-approaching | Mentor |
| A-064 | Bumper bottom 1.0 / 1.5 / 2.0 in. above the floor | `estimates.yaml` bumper_bottom_height; concept loader (required) | No CHARGED UP piece fits under a bumper, so the bumpers sit low (CRESCENDO used 2.25 in. for an under-bumper NOTE intake) | Measure the team's bumpers |
| A-200 | CONE height tolerance: ESTIMATED -0.25 / 0 / +0.25 in. | `pieces/pieces.yaml` | Engineering estimate; manual p.36 prints ± ⅛ in. on the base only, no height tolerance | Measure several CONES with a height gauge |
| A-201 | CONE squeeze stiffness: ESTIMATED 10 / 25 / 50 lbf per in. of squeeze across the body | `pieces/pieces.yaml`, intake trials | Engineering estimate for a flexible rubber marker cone wall; no CONE measured | Squeeze a CONE 0.25 / 0.5 / 1 in. at mid-height on a scale or force gauge |
| A-202 | CONE friction vs. intake wheels: ESTIMATED 0.8 / 1.0 / 1.3 | `pieces/pieces.yaml`, intake trials | Engineering estimate, elastomer tread on rubber | Incline or pull test with the team's wheel material |
| A-203 | CONE friction vs. polycarbonate: ESTIMATED 0.4 / 0.6 / 0.8 | `pieces/pieces.yaml` | Engineering estimate, rubber on smooth plastic, dry | Incline slide test |
| A-204 | CONE friction vs. carpet: ESTIMATED 0.5 / 0.7 / 0.9 | `pieces/pieces.yaml`, floor intake | Engineering estimate, rubber feet/side on low-pile carpet | Pull test on a carpet sample, upright and on its side |
| A-205 | CONE restitution: ESTIMATED 0.1 / 0.2 / 0.35 | `pieces/pieces.yaml` | Engineering estimate, heavy floppy rubber cone, low bounce | Drop test from a known height |
| A-206 | CONE centre-of-mass height above the feet, upright: ESTIMATED 3.0 / 4.0 / 5.0 in. | `pieces/pieces.yaml`, tipping / placement | Engineering estimate: thin conical shell centroid ~h/3 (~4.3 in. of 12.8 in.), thick base lowers it | Balance a CONE on its side on a knife edge |
| A-210 | CUBE corner radius: ESTIMATED 1.0 / 1.5 / 2.5 in. | `pieces/pieces.yaml`, intake contact | Engineering estimate; manual p.37 says rounded corners, no radius printed | Measure a CUBE's corners with a radius gauge or photo |
| A-211 | CUBE squeeze stiffness: ESTIMATED 2 / 5 / 10 lbf per in. of face-to-face squeeze | `pieces/pieces.yaml`, intake trials | Engineering estimate for an inflated PVC fabric cube; varies with inflation | Squeeze a CUBE 0.5 / 1 / 2 in. on a bathroom scale at match inflation |
| A-212 | CUBE friction vs. intake wheels: ESTIMATED 0.6 / 0.8 / 1.0 | `pieces/pieces.yaml`, intake trials | Engineering estimate, elastomer tread on smooth PVC fabric | Incline or pull test with the team's wheel material |
| A-213 | CUBE friction vs. polycarbonate: ESTIMATED 0.25 / 0.4 / 0.55 | `pieces/pieces.yaml` | Engineering estimate, PVC fabric on smooth plastic, dry | Incline slide test |
| A-214 | CUBE friction vs. carpet: ESTIMATED 0.3 / 0.45 / 0.6 | `pieces/pieces.yaml`, floor intake | Engineering estimate, PVC fabric on low-pile carpet | Pull test on a carpet sample |
| A-215 | CUBE restitution: ESTIMATED 0.3 / 0.45 / 0.6 | `pieces/pieces.yaml` | Engineering estimate, light inflated bladder | Drop test from a known height |
| A-216 | CUBE drag coefficient on one face area: ESTIMATED 0.8 / 1.05 / 1.3 | `pieces/pieces.yaml`, shot/throw trajectories | Engineering estimate, bluff cube with rounded corners | Film throws at known speed, fit drag |
| A-217 | CUBE squeeze energy loss: ESTIMATED 0.05 / 0.15 / 0.3 of the squeeze energy | `pieces/pieces.yaml`, shooter | Engineering estimate, air bladder with fabric skin | Exit speed (slow-motion video) vs. wheel RPM |
| A-220 | Place time 0.8 / 1.3 / 2.0 s | `estimates.yaml` place_time; cycle model | Square up on the GRID, settle at the NODE, release, back off. Engineering estimate | Time placements in 2023 match video or on a practice GRID |
| A-221 | RETIRED (step 7b: success rates and defence are no longer modelled) Place success 0.8 / 0.9 / 0.97 | `estimates.yaml` place_success; cycle model | Share of placements that stay SCORED (Table 6-1). No placement trial exists (engine gap) | Count placements in match video; a MuJoCo placement trial |
| A-222 | Dock time 2.0 / 3.5 / 6.0 s | `estimates.yaml` dock_time; endgame | Line up, drive up the ramp, hold until the CHARGE STATION settles. Engineering estimate | Time on a CHARGE STATION mock-up |
| A-223 | RETIRED (step 7b: success rates and defence are no longer modelled) Dock success 0.6 / 0.85 / 0.95 | `estimates.yaml` dock_success; endgame | Attempts started in time that end DOCKED; no balance model. Engineering estimate | Match video; a balance trial |
| A-224 | Shelf pickup time 0.5 / 0.9 / 1.5 s | `estimates.yaml` pickup_time_over_bumper_shelf (not read: engine gap) | Take a piece off the DOUBLE SUBSTATION shelf | Time at a shelf mock-up |
| A-226 | NODE window 2 / 4 / 6 in. | `field/targets.yaml` opening_m.height (nominal added to the piece size); `estimates.yaml` node_window | Vertical window around a NODE's placement height in which a release still scores | Placement trial |
| A-227 | CONE let go with its lower end 0.5 / 1 / 2 in. above the CONE NODE pole top, lined up with the pole | `scoring.yaml` scored cone_node_mid/high `onto.release_in`: `poe archetype` puts the held CONE there | Engineering estimate; the manual prints no placement height | Placement trial on a real pole |
