# Concept archetypes, first three (step 3 of `concept_plan.md`, 2026-12-05)

`featurescript/archetypes/archetypes.fs`, one Feature Studio, tested in the lead's document **"Cortex
Concept Spike C0"** (`https://cad.onshape.com/documents/7f6aaea9a5efda226b1ac1a4/w/e98e6fb0e183f7c453f19d18`):
Feature Studio 2 holds the file, Part Studio 2 holds "Cortex archetype bench" and "Cortex concept". The
spike's own tabs were not touched. API counter (personal) 1,256 / 2,500 before and after: **unchanged**.

## What is there

| Archetype | Envelope | Connectors | Poses | Kraken slots | Mass (ESTIMATED) |
|---|---|---|---|---|---|
| `cxFrame` | drive block, bumper ring (3.25 in, 1.5 to 6 in up), any size | `mount`, `front` | - | (MK5n: in the detail stage) | 55 lb + 14 lb bumpers |
| `cxIntake` | two arms, 2 in roller, two towers | `mount`, `pivot`, `mouth` (moves with the arm), `handoff_out` | `stow` 100 deg, `intake` -20 deg | roller X44 1.875:1 (36.1 ft/s surface at free speed), pivot X60 45:1 | 9 lb |
| `cxShooter` | 4 in flywheel `lanes` pieces wide, hood plate, side plates | `mount`, `pivot` (hood), `handoff_in`, `exit1..n` | hood per pose | 2 x X60 1:1 (105.9 ft/s surface) | 6 lb + 2.5 lb a lane |

Every archetype: materials whose density makes Onshape's mass properties read the estimate, a header comment
with its detail recipe, and `CX` lines (`arch`, `check`, `motor`, `conn`). "Cortex concept" (pose dropdown
Score / Intake / Stow, stand, frame size, lanes, hood range and step, intake angles, exit speed) adds
`handoff`, `mass` (total and centre of mass), `envelope` (start height and overhang stowed, extension
otherwise), `footprint` (the robot box with bumpers), `setting` (hood settings refused), the exits at every
allowed hood setting (`setting:hood_<deg>`), and the drawn shot arcs.

## Results

| Check | Result |
|---|---|
| Compile and build | 3 pushes to compile (`is` reserved, then clean); both features build |
| Bench ("Cortex archetype bench", 28 x 24 in frame, 3 lanes, stowed) | **13/13 PASS**: frame of any size, intake stowed inside and clear of the bumper on the way down (0.80 in), a short arm warns, hood settings, exit = spike C0's to 0.2 mm, hand-off near / far / reversed / at the limit, masses add up, stow hood, stow overhang |
| Concept at spike C0's stand, Score | exits at hood 77 = spike C0's exactly; FeatureScript's flight agrees with Python to 0.01 in; 80 lb (94 with bumpers), CG 7.3 in up |
| Hand-off check | `intake.handoff_out -> shooter.handoff_in` 25.3 in apart (22.5 back, 11.5 up), 45 deg turn: WARNING "something must carry the piece between them": the hopper / indexer archetype's job |
| Reach search over the hood settings | `scores red_hub: WARNING scores but not robustly: clean from 59.1 to 118.1 in. at 19.7 to 32.0 ft/s; best 59 in. at 22.1 ft/s, setting hood_77, speed window 2.5 ft/s`. Clean per setting: hood_70 78.7 to 196.9 in, hood_75 and 77 from 59.1, hood_80 59.1 to 98.4 |
| vs Cerebellum's big_shooter (clean 49.2 to 118.1 in at 18.0 to 27.1 ft/s, best 49 in at 20.5) | **Far edge the same (118.1 in), same verdict (clean, not robust).** Near edge 10 in further out: at 49 in our robot's **bumpers are in the HUB's front panel** (Cerebellum's base had no bumpers); slow test `test_cerebellums_best_stand_puts_our_bumpers_in_the_hub`. The higher top speed comes from flatter settings at long range; Cerebellum tried 25 hood values with its own height check, we try 6 |
| Live loop | `cx.watch(1500, 'Part Studio 2')` posted after the pose change; `fly --watch` re-flew in 25 s (reach included; 0.3 s without) |
| Cost | about 35 browser calls (one new Feature Studio, one Part Studio, 5 pushes, 3 inserts, 2 edits) |

## Surprises (cases in `test_bench.fs` 21-24 and the archetype bench)

1. **Stowing at the flattest hood made the robot 30.52 in tall.** The plate reaches back past the axle, so a
   flat hood lifts its far end highest. Stow now picks the setting with the lowest top (86 deg, 28.85 in).
2. **Hood 50 to 65 deg make the robot taller than 30 in**, so they print no exits (`CX setting ... WARNING`),
   as Cerebellum never offered a setting the robot may not take. Without that the search used them.
3. **big_shooter overhangs its frame stowed**: the piece's path round the back of the wheel (axle 8 in back)
   runs 3.41 in past a 26 in frame. Starting overhang is 0 (rules.yaml): a stow WARNING. Cerebellum never
   checked it. The fix is the concept's (axle further forward), not the archetype's.
4. **The reach search had lost Cerebellum's robot-touches-field check**: the first run scored from 31.5 in
   (bumper inside the HUB). Now `reach.touches` stands the `CX footprint` box on the field mesh; the box's
   bottom face first counted the carpet (floor skin raised to 0.035 m).
5. `fly` read `CX arch ...` lines as arcs (`startswith("CX arc")`); the arc comparison now matches the arc's
   own setting.
6. FeatureScript: `is` is reserved (`r.is` too); no string `indexOf`; a 45 deg turn read 45.000001 deg.
7. `cx.notices()` reads every studio in the panel: `cx.notices(studio)` / `cx.watch(ms, studio)`.

## Open

- Defaults and masses are ESTIMATED: calibrate on 1678 / 1690 / 3005 (`concept_plan.md`).
- The footprint is one box at the shown pose; the hood's height per setting is checked in FeatureScript, but
  the field-touch test uses the box at the shown pose for every setting.
- Rate budget on `cortex/calc`'s Kraken curves can now read the `CX motor` lines.
- Elevator, arm, turret, hopper / indexer archetypes; the piece sweep along the hand-offs.
