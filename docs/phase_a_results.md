# Phase A results (in progress, branch `phase-a`)

Prompt: `docs/prompts/phase_a.md`. Parts 0 to 3 done 2026-12-05.

**REBUILT verdict** (red_hub, the 26 x 26 concept; three lanes from part 3 on, the lead's call):

| | Before (parts 1-2) | After calibration and the reach fixes (part 3) |
|---|---|---|
| Reach | clean only, 59 to 118 in, best 59 in at 22.1 ft/s (hood_77), 4 lanes | **robust 59 to 98 in with 3 lanes** (best 59 in at 21.3 ft/s, hood_75), clean to 236 in. With 4 lanes it was not robust: the outer two, 8.9 in off centre, miss |
| Height at Score | 29.52 in | 25.32 in |
| Firing | 20.6 a second (hopper floor X44 8:1) | 43.0 a second (floor X60 3:1, 1678's) |
| Cycle from the depot | 8.6 s | 7.8 s (23 FUEL; 8.0 s with 4 lanes) |
| 1678 / 1690 | not checked | both robust (1678 59 to 69 in; 1690 59 to 128 in with its hood turning) |

## Part 0: KrayonCAD decision

**(c) our blocks, KrayonCAD as a visual reference**, approved by the lead 2026-12-05. Evidence in
`docs/krayoncad.md`: KrayonCAD V108 is Assemblies only, and its Part Studios are in a document we can't open.
FeatureScript can't import or measure it. It has a "Mounting" connector but none where a piece enters or
leaves, and it has no materials. About 60 browser calls and 30 min, mostly spent finding the library
document among teams' copies of the same name.

## Part 1: hopper / indexer archetype (`cxHopper`, `featurescript/archetypes/archetypes.fs`)

A bin on the deck, open at the front where the intake's `handoff_out` feeds it. A floor belt (X44 8:1,
2 in rollers, 8.5 ft/s free) carries pieces back to a feeder leaning 20 deg back (X60 3:1, 17.6 ft/s
free), which lifts them, one per lane, into the shooter's `handoff_in`. Connectors: `mount`, `handoff_in`,
`feeder`, `handoff_out`. 8 lb ESTIMATED. Capacity uses the pack's own method (`estimates.yaml`
fuel_per_trip): bin volume x 0.6 / one FUEL, plus whole FUEL standing in each feeder lane. It is checked
against the preload (`rules.yaml` fuel_preload_max, 8). "Cortex concept" gained a "Hopper wall height"
input (default 10 in).

| Check | Result |
|---|---|
| Push | One push, compiled clean (the first Commit click didn't register: see surprises) |
| Bench ("Cortex archetype bench") | **19/19 PASS** (13 before + 6): `hopper_in_near` 0 in 0 deg OK, `hopper_out_near` 0.9365 in 25 deg OK, `hopper_far` (4 in feeder) 8.0077 in WARNING, `hopper_reversed` (turned round) 24 in and 180 deg WARNING, `hopper_capacity` 23 = bin 17 + feeder 6, `hopper_below_preload` 3 < 8 WARNING. `mass_table` now 99.5 lb (+8) |
| Concept hand-offs (26 x 26, 4 lanes, Score) | `intake.handoff_out->hopper.handoff_in` 0 in, 0 deg OK; `hopper.handoff_out->shooter.handoff_in` 0.07 in, 25 deg OK. Before: intake -> shooter 25.3 in apart, WARNING |
| Holds | 24 FUEL (bin 14.8 x 20.4 x 10 in: 16; feeder 4 lanes x 2: 8) >= preload 8 OK. The pack's estimate for a REBUILT hopper is 20 / 40 / 60 |
| Mass | 88 lb, 102 with bumpers (was 80 / 94); CG 7.6 in up |
| Envelope | Unchanged: height 29.52 in at Score, overhang 3.41 in at the back (the shooter's, not the hopper's). The hopper's top is 20.65 in |
| Reach (`fly`, REBUILT red_hub) | Unchanged: clean from 59.1 to 118.1 in, best 59 in at 22.1 ft/s, hood_77; FeatureScript's flight agrees to 0.01 in |
| Python | `test_the_hopper_closes_the_handoff_gap_and_leaves_the_exits_alone` on the posted lines (`tests/concept/data/archetypes_hopper_cx.txt`); 180 passed, ruff clean |
| Cost | About 15 browser calls for part 1 (push, commit, read, post), no 3D picks |

**Honest notes**

- The intake -> hopper hand-off is 0 by construction: both defaults put the point 2 in behind the frame
  front. The check still catches a change to either one (the `hopper_reversed` case).
- The feeder top was sized to the default shooter (axle 8 in back, 23 in up). On a 28 in frame it lands
  0.94 in off, and a different axle would warn. That is intended: the shooter's axle isn't a concept input yet.
- Not checked: the stowed intake's X44 slot sits inside the bin's volume (about x 9.8..11.8, z 11.9..13.9 in),
  so the real capacity is a little lower. There is no self-clearance check between archetypes yet.

**Surprises** (page-helper traps, not FeatureScript behaviour, so they're in `docs/playbook.md` rather than
`test_bench.fs`)

1. `cx.commit()` reported "clicked Commit" but the tab kept its `*` (uncommitted). Clicking Commit again
   committed. Check the tab name for `*` after a commit.
2. With the notices panel closed, `cx.notices()` returns nothing and `cx.post` sends 0 lines (the server
   answers 400). Open the panel before reading or posting.

## Part 2: rate budget on the Kraken curves (`cortex/concept/rate/`)

Cerebellum's `rate/budget.py` and `rate/tests.py` moved over. What they read changed:

- **Motors** come from the concept's `CX motor` lines (arch, role, kind, count, reduction, roller or wheel
  diameter), not from a robot file. Their figures are CTRE's dyno constants in `cortex.calc.motors`
  (X60: 6065 rpm, 7.157 N*m, 374 A, 2.8 A free; X44: 7758 rpm, 4.113 N*m, 279 A). Anything but a Kraken X60 or X44
  is refused (`CalcError`). No NEO figures anywhere: the team runs Krakens only.
- **Rates are motor-derived.** Intake = roller surface speed x grip x lanes, capped by the pack's
  `{piece}_intake_rate` (taking a piece off the carpet). Hopper floor and feeder = belt speed / one piece x lanes.
  Power = Cerebellum's formula (60 A limit, 80% of free speed, 40% shot efficiency, ESTIMATED).
- **Shooter** spin-up and recovery come from `cortex.calc.flywheel` (ReCalc's port, single-hooded shot); the
  wheel speed is found by bisection so the exit speed is the one the reach search picked.
- **Cycle** = 2 x drive leg (Cerebellum's trapezoid, 1.4 path factor) + pick up the hopper's holds at the
  intake rate + release at the firing rate (the slowest limit), plus any wait for the wheel.
- Run as `python -m cortex.concept rate` (rates and the game's tests only) or as part of `fly`.

**On the hopper concept** (`tests/concept/data/archetypes_hopper_cx.txt`, 26 x 26, 4 lanes, red_hub):

| Line | Result |
|---|---|
| Intake | X44 1.875:1 on 2 in: 117 a second at the roller; the pack's 6.0 a second off the carpet binds |
| Hopper floor | X44 8:1: 3.4 ft/s, 3 across = **20.6 a second, the limit** |
| Feeder | X60 3:1: 7.1 ft/s, 4 lanes = 57.3 a second |
| Power | 2 x X60: 1111 W, 85.9 a second at 22.1 ft/s |
| Shooter | 2760 rpm (exit 46% of surface speed; the pack says 50%), spin-up 0.30 s, recovery 0.024 s |
| Hopper | holds 24, empties in 1.2 s |
| hub_from_depot | 8.6 s (2 x 1.7 s drive, 137 in; pick 4.0 s; release 1.2 s), clean only |
| hub_from_neutral | 9.6 s (2 x 2.2 s, 195 in), clean only |
| Python | `tests/concept/test_rate.py` (9 tests); 189 passed, ruff clean |

**Against Cerebellum's `big_shooter`** (its report.json, Kraken X60 from WCP's published table):

- Same inputs, same answers: `power()` with WCP's figures (6000 rpm, 7.09 N*m, 366 A, 2 A) gives its
  2259 W and 203.8 a second for 4 x X60 at 20.5 ft/s; `drive_seconds` gives its 1.7 s leg for 130 in. Both are tests.
- **CTRE's dyno curve gives 1.7% less power** (4 x X60: 2221 W, not 2259): less torque per amp under the 60 A limit.
- **The firing rate is now the robot's, not the pack's.** Cerebellum fed at the pack's 10 a lane (40 a second);
  ours is 20.6 a second, set by the hopper floor's 8:1 X44. A 4:1 floor would roughly double it, which is the
  kind of trade the budget is for.
- **Cycles are about 1 s longer** (depot 8.6 s vs 7.5 s; neutral 9.6 s vs 8.2 s): our stand is 59 in, not 49
  (our bumpers hit the HUB at 49 in), the pick is 24 pieces at 6.0 a second (Cerebellum: 22 in 3.7 s), and the
  release is 1.2 s, not 0.6 s, because of the floor.

**Honest notes**

- The grip (50%), shot efficiency (40%), flywheel mass (1 lb a lane) and drive speed (4 m/s) are ESTIMATED,
  carried over from Cerebellum. Part 3 should calibrate the flywheel and floor numbers on 1678 / 1690.
- The cycle is still "fill to holds, drive, empty": no shooting on the move and no partial loads.
- Tests with a `place` are listed but not run (no pack marks one).

## Part 3: calibrate and validate on 1678 and 1690

Measured locally with OCP (no downloads, no Onshape import): `1678-26c-0000.step` (82 MB, 893 solids, read in
32 s) and `1690-26-Top Level.step` (127 MB, 1203 solids, 49 s). For each: every solid's box, volume and centre;
side sections through each shooter; a section along 1690's turret shot plane; and cylinder axes read from the
B-rep. The scripts were throwaway (in the scratchpad). The robots as CX lines are `tests/concept/data/ref_1678_cx.txt`
and `ref_1690_cx.txt`. **Neither STEP carries a mass or a material**, so every mass stays ESTIMATED.

**What they are**

| | 1678 (2026c) | 1690 (2026) |
|---|---|---|
| Frame / bumpers | 27.8 x 27.5 in / 32.4 x 32.6 | 29 x 25 in / 36 x 31.7 |
| Height | **21.9 in** (fits under the 22.25 in TRENCH) | 29.75 in (climber); turret top 26.1 |
| Intake | single roller, stowed in this CAD | slide, roller 9.5 in past the frame, 6.4 in up (ours: 8.9 / 5.6, unchanged) |
| Hopper | bin 27.1 x 15.3 x 13.6 in over a roller floor (1300: X60 12T:36T = 3:1, 2 in flex wheels, continuous across 19.6 in); about 37 FUEL by the pack's method | sloped floor of 1.3 in rollers, then a cross belt to one lane and a vertical chute; about 35 FUEL |
| Feed | a U-shaped ball tunnel into the drum; its hood-roller column leans 6.5 deg | vertical chute into the turret |
| Shooter | full-width drum, 3.63 in, 22.2 in wide, axle 18.77 in up and 2.6 in inside the back; **4 X60, 18T:24T belts = 1.333:1**; a fixed, powered hood-roller column (X44 8T:48T, then 15T and a 140T belt). Fires **backwards at 72.6 deg** from 20.1 in up (the pinch between the drum and the top hood roller), 3 lanes | turret (8 in bearing, 10 in ring), 3.95 in flywheel, axle 18.27 in up; **2 X60, 28T:42T = 1.5:1**; the hood turns on the flywheel axle (annular side plates r 5.96 to 7.8 in, X44 + VersaPlanetary + 12T pinion), with powered 2 in hood rollers. **46.5 deg as modelled** (the CAD has a FUEL in the shooter), 21.4 in up, 1 lane |
| Motors | 20: drive 4 X60 + 4 X44 (MK5n), shooter 7 X60 + 1 X44, intake 3 X60, floor 1 X60, climber 1 X60 | 18: drive 4 X60 + 4 X44, intake X60 + X44, hopper and feed 2 X60 + 3 X44, turret 3 X60 + 1 X44, climber 1 X60 |

**Validation: the tool called both proven robots bad, and it was wrong in three ways.** Each is now a case in
`tests/concept/test_reference_robots.py`.

1. *Scatter tried at the box corners.* Speed (3%) and pitch (2 deg) errors are independent 1-sigma scatter, but
   `reach.robust` tried both together at (+-1, +-1) sigma, which is 1.41 sigma out. It now uses the 1-sigma
   ellipse (each error alone, and both at 0.707). 1678 went from not robust to robust from 59 to 69 in.
2. *Drag treated as shot-to-shot scatter.* The pack's drag (Cd 0.4 to 0.6) is a model uncertainty, but one
   release speed had to work at both ends. A team tunes its speeds on real FUEL, so now each drag needs *some*
   robust speed of its own. At long range they differ: 1690 at 4.5 m needs 7.75 m/s at Cd 0.4 and 8.0 at 0.6.
3. *A coarse long-range grid.* Beyond 2 m only 0.5 m and then 1 m steps were tried; now every 0.25 m out to 6 m.

There was also one measurement surprise: **at the one hood angle the CAD shows (46.5 deg), 1690 only goes in from
5 m and is never robust.** Its hood turns on the flywheel axle, so I gave it settings of 46.5 to 76.5 deg about
the axle. With those it is robust from 59 to 128 in (best at 76.5 deg). The range isn't in the CAD: I inferred it.

| Robot | Before the fixes | After |
|---|---|---|
| 1678 (fixed 72.6 deg, 3 lanes) | clean 59 to 98 in, not robust | **robust 59 to 69 in**, clean to 187 in; cycle from the depot 10.7 s (37 FUEL at the pack's 6 a second pickup) |
| 1690 (hood turned 46.5 to 76.5) | (46.5 only) clean 197 to 236 in, not robust | **robust 59 to 128 in**; cycle 12.9 s (one lane at the pack's 10 a second) |

A note on 1678 and distance (the lead asked, 2026-12-05): its hood doesn't move. It changes distance with the
drum's and the powered hood rollers' speed, which the search sweeps. What isn't modelled is the spin those powered
rollers set (the flight has no Magnus lift). That is the likely reason a fixed steep shot looks tighter here than
it does for a team that shoots from almost anywhere.

**Calibrated** (`featurescript/archetypes/archetypes.fs`, cited in the specs):

| Default | Was | Now | From |
|---|---|---|---|
| Shooter axle height | 23 in | **18.8 in** | 1678 drum 18.77, 1690 flywheel 18.27 |
| Wheel | 4 in ESTIMATED | 4 in | 1690 3.95 (1678 3.63) |
| Flywheel drive | 2 X60 1:1 ESTIMATED | **3 or more lanes: 4 X60 1.333:1; fewer: 2 X60 1.5:1** | 1678 18T:24T; 1690 28T:42T |
| Hopper floor | X44 8:1 | **X60 3:1 on 2 in** | 1678 Roller Floor |
| Feeder lean | 20 deg | **6 deg** | 1678 tunnel 6.5, 1690 vertical |
| Feeder length and foot | 12.25 in, 5.75 in from the back | **placed to meet the shooter's handoff_in** (`cxHopperMeet`) | - |
| Hood defaults (new instances) | 77, 50..86 | 73, 45..86 | 1678 72.6, 1690 46.5 |

Still ESTIMATED: every mass; the axle 8 in behind centre (both robots lay out differently: 1678 feeds its drum from
the front and fires back, 1690 is a turret); the feeder X60 3:1; the exit point 3 in along the hood. The concept
instance in Part Studio 2 keeps its own hood inputs (77, 50..86).

| Check | Result |
|---|---|
| Push | One push, compiled clean. The first two Commits (scripted clicks) left the tab with its `*`; a real click committed (playbook) |
| Bench | **19/19 PASS** after updating five expectations to the new values, which I had calculated by hand first: the exit 4.2 in lower (`exit_vs_spike`), the feeder meeting the shooter (0 in, 39 deg), `hopper_far` 3.3817 in, capacity 22 = bin 19 + feeder 3, the low hopper 2 |
| Concept | hand-offs 0 in / 0 deg and 0 in / 39 deg, both OK; height 25.32 in at Score; 88 lb (102 with bumpers); posted as `tests/concept/data/archetypes_calibrated_cx.txt` |
| Python | 193 passed (4 new), 7 slow passed (3 new, on the real field), ruff clean |
| Cost | about 25 browser calls (two pushes, commits, reading the bench, posting) and roughly 2 hours, most of it spent reading the two shooters |

**Lanes (the lead chose 3, 2026-12-05).** The four-lane concept was not robust because its outer lanes sit 8.9 in
off centre. `LANE_BOUNDS` now defaults to 3 and the concept instance in Part Studio 2 is set to 3. Pushed and
committed in Onshape (one real click on Commit); bench 19/19; hand-offs unchanged (0 in / 0 deg, 0 in / 39 deg);
height 25.32 in. The shooter is 18.23 in wide (was 24.14), lanes 5.9 in apart, still 4 X60 1.333:1; the hopper holds
23 (feeder 3); 85.5 lb (99.5 with bumpers). Flown: **robust from 59 to 98 in** at 20.5 to 24.6 ft/s, best 59 in at
21.3 ft/s (hood_75), clean to 236 in; firing 43 a second (the floor limits it); depot cycle 7.8 s, neutral 8.9 s.
`archetypes_calibrated_cx.txt` is now the three-lane concept; the four-lane one is kept as
`archetypes_calibrated_4lane_cx.txt` for the outer-lane test.
