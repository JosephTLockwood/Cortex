<!-- A filled brief from Sonnet's dry run 4 (REEFSCAPE pack, library L1.6, 2026-12-13), kept as an example of the
step (`docs/kickoff.md`, step 3), from when rough robots were built in Onshape: copy how it asks, not its FeatureScript names. The concept it describes isn't kept; its Part Studio is "A lift + claw" in the
Onshape document "Dry run REEFSCAPE 4". Questions 10 and 11 show a mid-build question raised and answered. -->

# Brief: A lift + claw (2-stage elevator, pivoting coral claw)

Concept file: `featurescript/concepts/reefscape4_lift_claw.fs`. Work document: "Dry run REEFSCAPE 4" (cortex.local.toml).

## Pitch

"A 2-stage elevator with a pivoting claw that takes coral from the coral station and scores it on L2 to L4."

## What I understood

- **Robot type**: elevator + arm (the claw is the last arm, on the elevator carriage); `cxRigDefaults()` +
  `cxRigConceptBuild()`, `cxElevator` (2 stages) and one `cxArm` for the claw. No intake, funnel or shooter block.
- **Every piece, picked up**: coral only, from the coral station chute: `coral_station_*` openings, 41 in up, the piece
  arrives level (station opening 37.5 to 44.5 in). The claw takes it straight out of the opening at a `station` pose,
  from the front of the robot. No floor pickup, no algae.
- **Every piece, scored**: coral on the reef pegs (`_l2` 31 in up, `_l3` 47 in up, both entered 35 deg down; `_l4`
  72 in up, entered straight down), placed by the claw at the robot's front, standing at the reef. Not L1 (trough),
  not algae (processor, net), not cage climb: the pitch doesn't mention them.
- **Poses**: `stow`, `station`, `l2`, `l3`, `l4`, plus "All poses".
- **Frame and drive**: 26 x 26 in, SDS MK5n (team pack).
- **Motors**: Kraken X60 on the elevator, Kraken X44 on the claw pivot and rollers (team pack allows only these).
- **Build style**: custom (laser plates and printed parts), the team pack's design mode.
- **Limits that bite** (game pack): starting height 42 in max, extension 18 in past the frame, hold 1 coral, 4.5 in
  diameter x 11.875 in long.

## Open questions

1. How does the claw hold the coral? Default: end-on, along the claw's beam (rollers on two side plates), so the
   beam's angle is the coral's angle and it can slide onto a peg. (Alternative: gripped across its side; changes
   what L4 "straight down" means.)
2. Which way does the coral point at the reef pegs? Default: the coral enters the peg on its hollow end, as the
   markers say (35 deg down at L2 and L3, straight down at L4). The claw tilts to 35 deg at L2/L3 and tips to 90 deg
   at L4.
3. Does "pivoting" mean one pivot, horizontal across the robot, near the carriage top? Default: yes, one revolute
   about a left-right axis, about 8 in forward of the elevator, range about -10 to 100 deg (built with the library's -60..140: L2/L3 need -53 and stow is 137).
4. Does the claw take the coral from the station facing forward or backward? Default: front (reef scoring is also front,
   so no robot turn between pickup and place).
5. Does the robot start with a preloaded coral in the claw at stow? Default: yes (1 coral, the game's hold limit).
6. Elevator: "2-stage" means a cascade with two moving stages plus the carriage (2x1 tube, belt-in-tube rigging, like
   the Elevator Bench example). Default: that; travel sized from the L4 pose, at most 42 in stowed height.
7. Elevator position: centred on the frame, upright, claw forward of it. Default: yes, centred, not tilted.
8. Not covered (L1 trough, floor coral, algae, climb): leave out. Default: leave out.
9. Gear and belt reductions, and any gains: from `cortex.calc`, sized so the claw and elevator reach each pose
   quickly. Default: yes, ESTIMATED and marked as such.

10. (raised during the build) "2-stage": the library's `stages: 2` is a fixed mast, ONE moving stage and the carriage (the
    Elevator Bench's "2-stage"), not the two moving stages question 6 described. Default: build `stages: 2` as the
    library names it (tubes 37 in so it starts at 42 in). Say if you meant three (two moving stages).
11. (raised during the build) The claw's beam, pivot to the coral's leading end, is not set by questions 1 to 9. Default:
    17 in with the pivot at x 11 in, 8 in ahead of the mast (stowed claw stays inside the frame: start overhang 0), found by trying:
    14 in with the pivot 6 in further forward overhangs the frame 4.3 in stowed, 14 in with the pivot at 9.5 in x cannot reach L4
    clear of the bumper, 18 in runs the carriage 1.25 in off its stage at L3. Elevator travel 45 in.

## Answers

Defaults, 1 to 9 (user said "take the defaults", 2026-12-13). 10 and 11 came up during the build: user answered "keep what you built" (2026-12-13): stages: 2 (one moving stage), 17 in beam, pivot at x 11 in, travel 45 in.
