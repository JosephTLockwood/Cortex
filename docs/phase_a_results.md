# Phase A results (in progress, branch `phase-a`)

Prompt: `docs/prompts/phase_a.md`. Parts 0, 1 and 2 done 2026-12-05; part 3 (calibrate on 1678 / 1690)
to come.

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
