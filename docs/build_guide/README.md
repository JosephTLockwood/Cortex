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
| Elevators: stages, tube, roller blocks, rigging | [elevators.md](elevators.md) |
| Arms and wrists: pivot bearing and drive, telescoping arms, poses | [arms.md](arms.md) |
| Intakes, including two different game pieces | [intakes.md](intakes.md) |
| Electronics and wiring | [electronics.md](electronics.md) |
| Serviceability | [serviceability.md](serviceability.md) |
| Unusual and clever | [clever.md](clever.md) |

## Seasons read

| Season | Game | Robots (CAD measured) | Binder or thread only | Report |
|---|---|---|---|---|
| 2024 | Crescendo (NOTE: 14 in OD, 2 in thick ring) | 1690 Orbit, 2910 Jack in the Bot, 3005 RoboChargers | 2056 OP Robotics, 254 Cheesy Poofs | `designs/teardown_2024/` (generated) and the published 2024 report page |
| 2025 | Reefscape (CORAL: 4.5 in OD PVC pipe, 11.875 in long; ALGAE: 16.25 in ball; `games/reefscape_2025/pieces/pieces.yaml`) | 1690 Orbit, 2910 Jack in the Bot, 6328 Mechanical Advantage (two versions, "25O" and "25D"), 6995 NOMAD; 2910's 2023 arm and wrist (Charged Up, cone + cube) for the trend | 254's 2910/1323 clone (CD 504530/126, pictures); 2056 OP Robotics 2025 technical binder, intake, straightenator, cradle, gripper arm and elevator pages (`2056 B25 p.7` to `p.15`) | this README and `elevators.md`, `arms.md`, `intakes.md` |

The 2910 STEP file is named `11 - 2024 Robot.step`, but the robot is 2910's.

### What 2025 robots do differently from the 2024 intake meta

2024 was one piece (the NOTE) taken under the bumper into a low, fixed, full-width roller intake
(F1, F5). 2025 had two very different pieces and scoring from the floor to about 6 ft, so:
- the intake moved **onto the scorer**: 2910 puts it on the wrist at the end of a telescoping arm
  and reaches the floor by pose; 6995 tilts its whole elevator down. 1690, 6328 and 2056 kept a
  separate ground intake, but it now **deploys** and hands off through stages to an end effector
  (2056: intake, straightenator, cradle, gripper, a beam break at each), instead of feeding a shooter
  straight from under the bumper (IN4, IN6, IN7);
- each piece gets **its own rollers on one end effector** (coral drive, V-rollers and an algae roller
  on 2910's wrist; compliant stacks on both sides of 1690's), chosen by pose rather than by a second
  mechanism (IN1);
- **compliant wheels and soft rollers** replaced the 2024 polycarbonate-tube rollers (IN3);
- the poses themselves are **configurations in the CAD**, checked against field elements (AR5).

### How the 2025 numbers were measured

In Claude in Chrome on the teams' public Onshape documents, view only: Onshape's Measure tool
(edge, vertex and face picks; values read from the dialog as text), the instance tree and its name
filter, configurations, and the bill of materials where a team fills in names and stock (2910 does;
6328's template leaves them blank). No downloads, no API. A number marked "name" was read from a part
name; "estimated" says how. Working notes: the side-session notes folder (`build_guide_2025_notes.md`).
Source documents: 1690 "1690-25-0000 Post" (SolidWorks import, no mates), 2910 "11 - 2025 Robot Top
Level Assembly", 6328 "6328-25O-0000" and "6328-25D-0000", 6995 "0. NOMAD 2025 - MAIN", 2910 "FRC
2910, 2023 Top Level Robot". 2056's numbers are read from its 2025 technical binder
(`.cache/binders/2056_2025/`, git-ignored, downloaded with the lead's OK), not measured; cited
`2056 B25 p.N`.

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

Sources are cited as: CD thread post (`.../464838/97`), binder page (`2056 B p.4`; the 2025 binder is `2056 B25 p.15`), drawing page
(`2056 D p.46`), tech brief page (`2910 TB p.5`). The source notes were generated and are not in git.

## Adding a season

1. Copy `examples/teardown_2024.py` to `teardown_<year>.py`; set each robot's file, root, floor
   height, front and subsystem paths.
2. Read the sources into `designs/teardown_<year>/sources/<team>.md` with citations.
3. Run it, look at `summary.json`, `webs.json`, `walls.json` and the pictures.
4. In each area file, add the season's numbers to every rule's line (agree / differ), add new
   rules, and note a trend when the same rule moves across seasons.
