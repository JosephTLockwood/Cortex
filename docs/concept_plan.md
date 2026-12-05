# Concept to CAD: folding Cerebellum into Cortex (proposal, 2026-12-05)

Status: **proposal, every decision below is the lead's to overturn.** Roadmap item 3 in `CLAUDE.md`.
Spike C0 (step 1) ran 2026-12-05 and passed: `spike/c0/RESULTS.md`.
Source read for this: Cerebellum's `CLAUDE.md`, `docs/plan.md`, `docs/morning.md`, `docs/r6_results.md`,
its starters, and this repo's `decisions.md`, `capabilities.md`, `playbook.md`.

## The idea in one paragraph

One Onshape document per concept, standing on the **official field** (FIRST models it in Onshape). A concept
is a **short FeatureScript** that calls **archetypes** (intake, shooter, elevator, arm, turret, hopper), the
way a Cerebellum `robot.py` called starters, but the result is real Onshape geometry students can open, and
every archetype carries the named connectors its detailed version will keep. FeatureScript does everything
geometric (fit, clearance, hand-off path, the drawn shot arc) and prints `CX` lines. Python, moved over from
Cerebellum, does the numbers Onshape can't (flight sweeps with drag, rate budget, cycles, the write-up). When
a concept wins, its blocks are replaced one at a time by detailed subsystems (placer, fasteners, FRCShaper)
that keep the same connector names, so the same checks keep running from block to finished robot.

## What moves, what changes, what goes

| Cerebellum | In Cortex | Change |
|---|---|---|
| Game packs (`games/<id>/`: rules, pieces, scoring, estimates, `tests.yaml`), `pack.py`, `quotes.py`, `poe validate` | `games/`, `cortex/concept/pack.py`, `quotes.py` | **Move as is.** Still cited / ESTIMATED / measured, still "games are data", still two packs per shared change |
| `flight/fly.py`, `flight/reach.py` | `cortex/concept/flight/` | Move, then fix R6 weakness 2: find band edges by **bisection**, not grid steps, so "is 54 in robust?" has an answer |
| `rate/budget.py`, `rate/tests.py` | `cortex/concept/rate/` | Move, and use **`cortex/calc`'s Kraken curves from CTRE's dyno CSVs** (Cerebellum fell back to NEO figures because the Kraken page couldn't be fetched) |
| `field/mesh.py`, `pieces.py` | `cortex/concept/field/` | Move. Python still needs the field mesh for the flight sweeps; the pinned STEP per game stays |
| `field/markers.py`, `poe mark` (markers measured on the mesh) | **Mate connectors on the field in Onshape** | Clicked once at kickoff on the official field, named like today's markers, printed by a FeatureScript and checked against the manual by Python |
| `robot/kit.py`, `starters/`, build123d | **Archetype FeatureScripts** (below) | Rewritten in FeatureScript; same idea (short script, one call per mechanism) |
| `robot/drawing.py` (SVG, DXF, STEP) | Onshape drawings | Dropped |
| `checks/robot.py` fit, travel, self-clearance; `checks/onfield.py` field clearance | FeatureScript: `evBox3d`, `evCollision`, `evDistance` against the derived field | Rewritten; prints `CX` lines; still warnings, never gates |
| MuJoCo replay, own canvas viewer, React site (`web/`) | Onshape itself + one HTML write-up | Dropped for now. The 3D view is Onshape; the replay becomes the drawn shot arcs and a pose configuration |
| `poe watch` | `fs_serve.py` receives the `CX` lines (below) | Same feel: change a number, see the result |
| Design and kickoff skills, design card | Rewritten for the new flow | Keep their token discipline (Cerebellum's blind runs took 9 to 12 tool calls) |

Roughly half of Cerebellum's 3.8k lines move; the half that goes is the half Onshape replaces.

## Archetypes, done better

In Cerebellum a starter was a box with a joint. Here an archetype is a contract between the concept stage and
the detail stage. Each one is a FeatureScript feature in `featurescript/archetypes/` with:

1. **Envelope geometry** (blocks, rollers as cylinders, flywheels as discs) sized by a few parameters, so it reads
   as the mechanism at a glance (KrayonCAD's look; use KrayonCAD itself where it can be driven, see the spike).
2. **Named connectors**, the same set in the block and in the detail version:
   `mount` (where it bolts to its parent), `mouth` (where a piece enters), `exit` (where it leaves, with its
   direction), `handoff_in` / `handoff_out`, and `pivot` / `slide` axes with their travel.
3. **Poses as a parameter**: `stow`, `intake`, `score_<target>` move its links. One Part Studio configuration
   (`pose`) switches the whole robot, so a student flips between poses with a dropdown, and every check runs at
   every pose.
4. **Mass and centre of mass**, from a per-archetype table calibrated on real robots (below), with materials on
   every body so Onshape's mass properties work. This closes Cerebellum's open question 7 (no weight, no tipping).
5. **Motor slots, Kraken X60 / X44 only**, with the reduction, so the rate budget reads a real motor and the
   detail stage knows what to place.
6. **A detail recipe**: which bench route builds the real thing (placer pins, fastener rules, FRCShaper cards),
   written in the archetype's header comment. This is the "rough KrayonCAD to real mechanism" path.
7. **A `CX` report**: envelope, mass, connector positions at each pose.

First archetypes, from `decisions.md`'s "common FRC mechanisms": swerve frame (this season's 26 x 26 MK5n
frame as the default, any size allowed), over-the-bumper roller intake, flywheel shooter (fixed or hooded),
elevator (stages from travel), arm / pivot, turret, hopper / indexer. A raised front is an option, not a base.

**Calibrate on real robots.** `Downloads` already holds top teams' released CAD (1678 2025 and 2026, 1690
2025 and 2026, 3005 2024), and `docs/build_guide/` says how strong teams build. Import them (our own files,
no download) into a reference document and read their intakes, shooters and elevators for: sizes, masses,
reductions, where they put motors. Each archetype's defaults and its mass table cite the robot they came from,
the same way packs cite the manual. Bonus: drop a reference robot on the field next to a concept for scale.

## What the new stack lets us do that Cerebellum couldn't

| Cerebellum gap (from `docs/morning.md`, `docs/r6_results.md`) | Now |
|---|---|
| Nothing inside the robot was checked (weakness 3) | `handoff_out` of one archetype must meet `handoff_in` of the next (distance and direction, `CX` line). Sweep the piece's envelope along mouth → hand-offs → exit and `evCollision` it with the robot: geometry only, a warning |
| Couldn't say "scores from the podium / anywhere in our zone" (weakness 1) | Zones are regions on the field document's floor; the robust scoring band is drawn on the floor as a region; the overlap is visible and printed |
| Driving under the stage / trench checked by hand (weakness 8) | The robot envelope against the real field element in Onshape, at the driving pose |
| No robot weight, no tipping (open question 7) | Mass properties from archetype tables, later from real parts; CG height at the tallest pose against the wheelbase |
| Rates were pack estimates with a robot's name (weakness 5) | Rates from the archetype's motor, reduction and flywheel (Kraken dyno curves in `cortex/calc`); the estimate is only the piece's behaviour |
| The robots were boxes (weakness 9) | Blocks become real subsystems in the same document, connectors unchanged |
| Students couldn't touch the design except through numbers in a script | It's Onshape: the team's normal tool. Configuration inputs act as sliders; Onshape branches hold rival concepts; Onshape's version compare shows what changed |
| The shot existed only in a replay page | **Draw the shot arc in the Part Studio**: FeatureScript integrates the nominal flight (same drag model, checked against Python on the bench) and draws it as a 3D curve, with the envelope arcs for the error cases. `evRaycast` against the derived field says where it hits |
| Field markers measured by code from a rough point, agreement within 1 in | Mate connectors on the official geometry, then checked against the manual by Python as today |

What stays true: no contact physics, a place is a short toss, margins are warnings, every check prints one
line, no rule values from memory, the held-out game (DEEP SPACE 2019) is run blind.

## The live loop (no API calls)

FeatureScript can't talk to the network. The page can:

1. Every archetype and the concept feature print `CX` lines on each rebuild.
2. `onshape_page.js` watches the notices panel and **posts the lines to `fs_serve.py` on 127.0.0.1** after each
   rebuild (a new `POST /cx` endpoint; `fs_serve` is read-only today, so this is a decision to make).
3. A Python watcher parses them, runs flight, reach, rate and the game's tests, and rewrites the write-up page,
   which reloads itself (Cerebellum's `watch`, about 3 s).

Claude reads the same lines as text; no screenshots for numbers. Limits: it runs on rebuilds only (a mate
dragged in an Assembly doesn't run FeatureScript, so poses are parameters), and the Onshape tab must be open.

## The flow through a season

1. **Before kickoff:** archetypes built and bench-tested on REBUILT 2026 (full pack already) and REEFSCAPE.
2. **Kickoff day:** pin the official field document; derive its scoring elements into a field Part Studio; click
   the markers; write the pack from the manual (Cerebellum's kickoff skill, rewritten). Field STEP pinned for
   the Python mesh.
3. **Concepts (days 1 to 3):** each pitch is a concept Part Studio from one short FeatureScript (target: under
   30 tool calls a concept). Rival concepts in Onshape branches. The write-up compares them on the same tests.
4. **Pick one, then detail:** swap archetype blocks for detailed subsystems one at a time; checks keep running;
   placer and fasteners do the hardware; FRCShaper mates what moves.
5. **During the season:** the same document is the robot; the checks are its regression tests.

## Risks, and what the spike must answer

| Risk | Spike check |
|---|---|
| Browser-driven Onshape is slow (the first intake: 864 tool calls) | A concept is one FeatureScript pushed with `cx.ace`, not clicks. Count calls for a whole concept |
| The official field is heavy; deriving it may be slow or hit FeatureScript time limits | Derive only scoring elements and the perimeter; time the rebuild |
| The Onshape field frame and the STEP frame differ | One marker measured both ways must agree within 0.1 in |
| KrayonCAD is assemblies; our instantiator places Part Studios | Can an archetype instantiate KrayonCAD's Part Studios? If not, KrayonCAD is a visual reference and our blocks carry the look |
| FeatureScript flight disagrees with Python | Bench case in `test_bench.fs`: same shot, landing point within 0.5 in |
| Posting from the page to localhost | Works from the Onshape tab (fetch to 127.0.0.1 already works for `fs_serve`) |

## Order of work

1. **Spike (one timed session):** a new document; pinned REBUILT field (scoring elements only); one swerve frame
   archetype and one flywheel shooter archetype; a concept FeatureScript calling both; `CX` lines posted to
   `fs_serve`; Cerebellum's `fly` run on them; the shot arc drawn. Compare with Cerebellum's `big_shooter`
   numbers. Record tool calls, minutes, and the API counter before and after (should not move).
2. **Move the engine** (done 2026-12-05; the rate budget followed in Phase A part 2 on `cortex/calc`'s
   Kraken curves and the concept's `CX motor` lines, `cortex/concept/rate/`; the reach search reads exit
   settings from CX lines; band edges by bisection still to do):
   packs, quotes, flight, rate, field mesh, their tests, and the no-game-names test into
   `cortex/concept/`. No build123d, no MuJoCo, no web.
3. **Archetypes:** intake, shooter, elevator, arm, turret, hopper, each with connectors, poses, mass, motors, a
   bench case, and defaults cited from a reference robot. **First three done 2026-12-05**
   (`docs/archetypes_results.md`): frame, over-the-bumper intake, hooded shooter in
   `featurescript/archetypes/archetypes.fs`, with the concept feature, the hand-off check (pulled forward from
   step 4) and a 13-case bench; the reach search tries every hood setting and stands the robot's box on the
   field. **Hopper / indexer done 2026-12-05** (Phase A part 1, `docs/phase_a_results.md`): `cxHopper`, the
   concept goes intake -> hopper -> shooter with both hand-offs OK, holds 24 FUEL, bench 19/19. KrayonCAD
   was explored and not used (`docs/krayoncad.md`). **Calibrated on 1678 and 1690 2026-12-05** (Phase A part 3):
   the shooter axle (18.8 in), flywheel drive, hopper floor, and the feeder's lean and placement are measured; the
   masses stay ESTIMATED (the STEPs carry none). Both robots score robustly after three reach fixes. Next: elevator,
   arm, turret.
4. **Inside-the-robot checks:** hand-off connectors and the piece sweep.
5. **Write-up and comparison page** from the posted `CX` lines and Python results.
6. **Dry runs:** a REBUILT concept from one sentence, then the held-out DEEP SPACE run, blind.
7. **Block to detail:** the season chassis + over-the-bumper intake (roadmap item 2) as the first archetype
   swapped for its detailed version.

Kickoff 2027 is early January: steps 1 to 3 are the ones that must land before it.
