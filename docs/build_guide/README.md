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

## How the numbers were measured (2024)

Measured in the old project from the teams' STEP files (those tools and files are not in this repo): plate
and tube sizes from each part's box and faces, pulley centres from belt arcs, ratios checked against the belt
calculator (now `cortex.calc.belts.belt_for`), pocket webs to 0.5 mm (0.02 in), heights from the bottom of the
drive wheels.

Sources are cited as: CD thread post (`.../464838/97`), binder page (`2056 B p.4`), drawing page
(`2056 D p.46`), tech brief page (`2910 TB p.5`). The source notes were generated and are not in git.

## Adding a season

1. Copy `examples/teardown_2024.py` to `teardown_<year>.py`; set each robot's file, root, floor
   height, front and subsystem paths.
2. Read the sources into `designs/teardown_<year>/sources/<team>.md` with citations.
3. Run it, look at `summary.json`, `webs.json`, `walls.json` and the pictures.
4. In each area file, add the season's numbers to every rule's line (agree / differ), add new
   rules, and note a trend when the same rule moves across seasons.
