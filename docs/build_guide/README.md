# Build guide: how strong teams build, season by season

What the best robots we can open have in common, measured from their CAD and read from their own
words, so our FeatureScripts, checks and part choices start from proven practice instead of
our guesses. One file per checklist area; each season adds to the same files.

| Area | File |
|---|---|
| Frame, rail height, joints, belly pan, bumpers, the game piece's way in | [frame.md](frame.md) |
| Motor mounting | [motor_mounting.md](motor_mounting.md) |
| Bearings and shafts | [bearings_shafts.md](bearings_shafts.md) |
| Power transmission (belts, chain, gears, ratios) | [power_transmission.md](power_transmission.md) |
| Plates: thickness by job, material, pocketing, bends | [plates.md](plates.md) |
| Fastening | [fastening.md](fastening.md) |
| Pivots, slides and hard stops | [pivots_hardstops.md](pivots_hardstops.md) |
| Electronics and wiring | [electronics.md](electronics.md) |
| Serviceability | [serviceability.md](serviceability.md) |
| Unusual and clever | [clever.md](clever.md) |

## Seasons read

| Season | Game | Robots (CAD measured) | Binder or thread only | Report |
|---|---|---|---|---|
| 2024 | Crescendo (NOTE: 14 in OD, 2 in thick ring) | 1690 Orbit, 2910 Jack in the Bot, 3005 RoboChargers | 2056 OP Robotics, 254 Cheesy Poofs | `designs/teardown_2024/` (generated) and the published 2024 report page |

The 2910 STEP file is named `11 - 2024 Robot.step`, but the robot is 2910's.

## How a rule is written

```
### F1. Short imperative rule
- Numbers: the measured values, in inches, per team (and ours).
- Agree: k of n teams; the ones that differ, and how.
- Basis: explained (the team said why, with the post or page) or inferred (we measured it; the
  team never said why).
- Seasons: 2024. Later seasons add themselves here: agree, differ, or a trend.
```

Rule ids (F1, M2, ...) never change once written, so later seasons can refer to them. A rule that
a later season contradicts is kept, marked **contradicted (2025)**, with the new evidence.

## How the numbers were measured (2024, with the old Axon project's tools)

- The teams' STEP files are read without a CAD kernel by `axon/stepinfo.py`: the assembly tree,
  every placement, each part's own box (exact for plates and tubes), circular edges (belt arcs
  give pulley centres), and planar faces with their loops (pocket webs). `axon/teardown.py`
  classifies parts by name (fastener, bearing, motor, ...) and sorts plates by stock thickness
  and tubes by section. `examples/teardown_2024.py` drives it.
- Heights are from the floor = the bottom of the drive wheels in each file.
- Ratios are checked with `axon.calc`: each belt's two arc centres give the centre distance, and
  `axon.calc.belts.belt_for` gives the pulley pair that a belt of that tooth count puts there.
- Pocket webs: the smallest distance from each pocket to the next pocket or the plate's outline,
  on the plate's broad face, to 0.5 mm (0.02 in). Round holes are not pockets.
- Tube walls: the offset between a tube's outer and inner planar faces.
- Pictures are SolidCraft 0.53.0 snapshots of light copies of the files (fasteners and wiring
  left out; slow vendor models drawn as boxes, see `designs/teardown_2024/*/step/*.standins.json`).

Sources are cited as: CD thread post (`.../464838/97`), binder page (`2056 B p.4`), drawing page
(`2056 D p.46`), tech brief page (`2910 TB p.5`). The source notes with every citation are in
`designs/teardown_2024/sources/` (generated, not in git).

## Adding a season

1. Copy `examples/teardown_2024.py` to `teardown_<year>.py`; set each robot's file, root, floor
   height, front and subsystem paths.
2. Read the sources into `designs/teardown_<year>/sources/<team>.md` with citations.
3. Run it, look at `summary.json`, `webs.json`, `walls.json` and the pictures.
4. In each area file, add the season's numbers to every rule's line (agree / differ), add new
   rules, and note a trend when the same rule moves across seasons.
