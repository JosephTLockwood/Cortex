# Arms and wrists

Ours: none yet. See also `pivots_hardstops.md` (PV1 to PV3) for pivots in general and
`elevators.md` for linear stages.

## 2025 numbers (and 2910's 2023 arm for the trend)

| | 2910 (2025) | 2910 (2023) | 6995 (2025) |
|---|---|---|---|
| Layout | pivot + telescoping arm (Stage 0 fixed, 1, 2) + wrist with the intake on it | pivot + 2-stage telescoping arm + roller wrist | elevator on a pivot + wrist/hand (a 2910-style hand remade) |
| Pivot bearing | 2.5 ID x 3.0 OD thin-section X-contact (McMaster 6656K12), x4 | same part | REV 21 in dead axle tube (21-2510) |
| Pivot shaft | 2.500 in dead axle (measured), centre 12.75 in above the assembly origin | 2.5 in (same bearing) | |
| Pivot drive | large pocketed #35 plate sprocket from a 9T #35 hub sprocket; 20DP steel gear stages from a 9T Kraken pinion (WCP-1007); chain tensioners of 1/2 in plate | modified 58T #35 sprocket (am-4798), #35 tensioner am-3914 | 48T #35 billet sprocket (REV-21-3723), 206L #25 chain, 14T SplineXS pinion (WCP-1013) into a 50T pocketed spur |
| Extension | #25 chain loops along the stages, stage-1 chain anchors and hard stops | HTD 15 mm belts (15T, 24T, 64T) | elevator (see `elevators.md`) |
| Reach (pivot to wrist) | 25.3 in stowed, 65.5 in at "L4 Scoring Forwards" (measured to a screw at the wrist hub, about +-0.5 in) | not measured | not measured |
| Wrist | 1/4 in plates, 1/2 in rounded hex wrist shaft, 38T hex sprocket | triangulated pocketed plates (Wrist Plates V3) | HandWrist V4 |
| Poses | configurations: Starting Config, Stowed, Coral Transit, Algae Transit, Coral Ground Intake, Coral Station Intake, L1 Scoring ... L4 Scoring Forwards | none | configurations (Ground Intake ...), master sketches, a "Clearance Zone" part, a "Robot on field" assembly |

2056 OP Robotics (2025 binder, `2056 B25 p.13`, read, not measured): a short ALGAE gripper arm on the
carriage, the other way to build it. Riveted 1/16 in formed sheet-metal arm (first 2x2x1/8 tube,
changed to save weight), pivoting on a 3/4 in tube in bronze bushings; Kraken X44 through 59:1 total,
using the motor's own encoder; a floating dead-axle pivot in slots with a jack screw tensions the #25
chain; the gripper's X44 (19.5:1, was an X60 at 11.5:1) sits back near the pivot and drives the 3 in
compliant wheels through a belt in the arm, to protect the motor and cut the pivot's moment; 3D
printed combined gears/pulleys with bearings pressed in, on 1/4 in dead axles.

## Rules

### AR1. Make the main pivot big and hollow: a 2.5 in dead axle in thin-section bearings
- Numbers: 2910 in 2023 and again in 2025 carries the arm on four 2.5 ID x 3.0 OD thin-section
  X-contact bearings (6656K12) on a 2.500 in dead axle (measured); the big bore lets the arm's chain
  and cables pass the joint. 6995 pivots its elevator on REV's 21 in dead axle tube.
- Agree: 2 of 2 teams with a long arm or a tilting elevator use a large dead tube axle. A short, light
  arm doesn't need it: 2056's gripper arm pivots on a 3/4 in tube in bronze bushings (2056 B25 p.13).
- Basis: inferred (CAD). Extends B4 (thin-section bearings, `bearings_shafts.md`) and PV3.
- Seasons: 2025 (2910 kept the 2023 design: a trend).

### AR2. Drive the pivot with a large sprocket last, a geared reduction first
- Numbers: 2910 2025: 9T Kraken pinion (WCP-1007), 20DP steel stages (REV 32/40/60T, WCP pocketed
  50/62/66T) then a 9T #35 hub sprocket into a large pocketed #35 plate sprocket; 2910 2023: modified
  58T #35; 6995: 14T pinion into a 50T spur, then a 48T #35 billet sprocket. All tensioned
  (2910's tensioner blocks are 1/2 in plate). 2056's light gripper arm: X44, 59:1 total, last stage
  #25 chain tensioned by sliding the dead-axle pivot in slots with a jack screw (2056 B25 p.13).
- Agree: 4 of 4 robots (3 teams) end in a chain stage; #35 on the heavy pivots, #25 on the light one.
- Basis: inferred, 2056 explained. Extends PV2 and P4 (`power_transmission.md`).
- Seasons: 2025.

### AR3. A telescoping arm is an elevator on a pivot: chain or belt rigged, with stops on each stage
- Numbers: 2910 2025 "Phantom Arm V2": Stage 0 (fixed to the pivot) + 2 moving stages, about 40 in
  of travel (25.3 to 65.5 in pivot to wrist, measured in two configurations), #25 chain loops
  (66L, 40L), Spartan-style chain tensioner, "Stage 1 Chain Anchor" and "Stage 1 Hard Stop" parts;
  the fixed stage's side plates are lattice-pocketed. 6995 does the same with a rope elevator
  tilted on a pivot (about 40 deg from horizontal in the Ground Intake configuration, estimated from
  the side view).
- Agree: 2 of 2 extending arms.
- Basis: inferred.
- Seasons: 2025.

### AR4. Wrist: 1/4 in side plates, 1/2 in rounded hex shaft, sprocket or belt from a motor on the arm
- Numbers: 2910 2025 wrist plates 0.250 sheet, wrist shaft 1/2 in rounded hex, 38T hex sprocket,
  1/2 in rounded hex super spacers; 2910 2023 triangulated, pocketed wrist plates with HTD belts.
- Agree: 2 of 2 (one team, two years).
- Basis: inferred. Agrees with PL1 (`plates.md`).
- Seasons: 2025.

### AR6. Keep the roller motor off the end of the arm: mount it near the pivot and belt out
- Numbers: 2056 puts the gripper's Kraken X44 (19.5:1) away from the wheels and runs a belt down the
  arm, "to protect the motor and reduce the moment" at the pivot; it also swapped an X60 for the X44
  and its 2x2x1/8 tube arm for 1/16 riveted sheet to save weight (2056 B25 p.13). 2910 2025 carries
  its X44/X60 on the wrist instead (a long arm with a big pivot, AR1).
- Agree: 1 of 2; the split follows arm length and pivot size.
- Basis: explained (2056).
- Seasons: 2025.

### AR5. Put the scoring poses in the CAD as configurations, and check them against the field
- Numbers: 2910 2025 configurations for every pose (Starting Config, Stowed, transits, intakes,
  L1 to L4 scoring) and a "Scoring Positions" assembly with REEF, CORAL STATION, BARGE and game pieces;
  6328 puts REEF, BARGE, ALGAE and the cage in the robot assembly; 6995 has configurations, master
  sketches, a "Clearance Zone" part and a "Robot on field" assembly.
- Agree: 3 of 3 native-Onshape 2025 robots.
- Basis: inferred. Our Pose configuration (`docs/playbook.md`) is the same practice.
- Seasons: 2025.
