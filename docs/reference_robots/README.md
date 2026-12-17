# Reference robots: blind runs against robots that won

A fixed set of strong robots, one per kind (fixed shooter, turret shooter, elevator + wrist, shooter + elevator),
used to check that a kickoff concept lands near a real winning design. After a library or flow change, re-run them.

**How a run goes.** A fresh agent (no memory of this folder) gets only the robot's **pitch**, in a student's words,
with no team name and no numbers, and the game id. It runs the concept flow (`skills/concept/SKILL.md`): brief with
defaults taken, `search` for an elevator or arm, concept file, lint. Then the concept is built in a new Part Studio of
the work document and `fly` or `capability` run on its lines, and `verdict` reads them against goals set
from the robot's facts (what it scored, held, its height). The **scorecard** compares the concept with the
robot's **facts** (from its binder; inches): ✅ near enough for a kickoff block, ⚠️ off but expressible, ❌ the
library can't draw it. Each ❌ is a library gap, each ⚠️ a doc or default to fix.

| File | Robot | Game | Kind |
|---|---|---|---|
| `254_2026.md` | 254 Overload | rebuilt_2026 | fixed full-width drum shooter, hood, big hopper |
| `4414_2026.md` | 4414 RIPCURRENT | rebuilt_2026 | turret shooter, rotor indexer, extending hopper |
| `254_2025.md` | 254 Undertow | reefscape_2025 | elevator + wrist, floor intake, funnel, deep climb |
| `254_2024.md` | 254 Vortex | crescendo_2024 | turret shooter, under-bumper intake, amp/trap elevator |
| `1678_exam.md` | 1678, 2022 to 2024 | three games | blind exam after the geometry cut: hood shooter, tipping elevator, shooter + amp elevator |

Still to add: a 2023 (Charged Up) arm robot, once that game has a pack; a pick-and-place arm without an elevator.

## What the runs found (2026-12-16)

All four went from pitch to lint in 2 to 3 minutes and built in Onshape. The concepts land near the real robots'
architecture and scale; the gaps are blocks the library doesn't have. Ranked by how many reference robots hit them:

| Gap | Robots | Effect |
|---|---|---|
| ~~Intake has no deploy joint in an elevator/arm concept~~ fixed: `d.joints` + `cxIntakeJoint` (254 2025 now scores L1-L3); still no slide or under-bumper block for a shooter concept | all four | drawn deployed or as a pivot; 254 2025 can't reach the reef (5 in short) and sticks 9.75 in out stowed |
| No capacity goal for a hopper ("as much as possible") | 254 2026, 4414 | 17-33 Fuel against 80-85+ |
| Shooter and elevator can't be in one concept | 254 2024 | amp/trap drawn as plain boxes, never checked |
| The search and the rig size one piece | 254 2025 | algae poses by hand, none score |
| Ring pieces drawn as balls | 254 2024 | hopper "holds -1"; intake rate nonsense |
| No rotor indexer, no extending hopper, no bumper-as-wall | 4414 | roller-floor hopper stands in |
| No pass target; no shoot-on-the-move check | 254 2026, 4414 | passing and moving shots unchecked |
| Turret place follows the shooter's feed point | 4414, 254 2024 | ring 4 in out the back unless the axle moves |

Two more found: a clean build (0 warnings) reads as a pass though the robot misses its job (`fly` / `capability`
say so, nothing compares them with the brief), and the search and `capability` disagreed on 254 2025's L4 (fixed: the search aimed the coral at the pipe's
tip, `capability` drops it on from above; both now use `fly.PEG_CLEAR_M`, and the concept scores L1-L4).

Doc fixes the runs asked for: list `search`'s target columns in `--help`; say to drop a target and re-run when every
family fails; a turret example (a `cxShooterSpec` made in the concept); the team frame in the shooter example.

Found 2026-12-16 with the shooter search: `fly` aimed a multi-lane shooter's lane 1 at the target, not the lanes'
middle, so every 3- and 4-lane shooter read worse than it is (254 2026's drum: robust nowhere, now 59 to 128 in).
Fixed in reach._releases.

**Kickoff is geometry from 2026-12-16.** Drag, shot scatter, the robust test, motion times, cycles and weight were
cut from the code (`docs/decisions.md`): guessed scatter swung a speaker shooter's range from 49 to 98 in while the design hadn't
changed. Results above that say "robust", "cycle" or "weight" are from before the cut; a re-run reports where the
gravity arcs go in. These robots stay a blind exam: never commit their results as tests or tune a constant to them.

