# Old Onshape plan (replaced 2026-12-21 by `plan.md`)

Kept for its history and backlog. Do not start work from this file.

The roadmap below is what we work on; the sections after it are the backlog and history.

The flow is `docs/kickoff.md`; reasons are in `docs/decisions.md`. The library gives building pieces, not a block
per mechanism: Claude puts a mechanism together from them when a game needs it (below, and `docs/decisions.md`).

## Roadmap to kickoff (2027-01-09), set 2026-12-17

**Building pieces, not blocks.** The library stops getting one block per mechanism. It keeps a handful of
pieces (a pivot, a slide, a link, a release point where a piece leaves at a speed, a held point per game piece)
plus the bought parts (frame and swerve, roller intake, hopper). Claude designs each mechanism on demand by putting
pieces together: an elevator on a pivot is pivot + slide + pivot + held points; a shooter out the back is a pivot +
a release point; a V intake is a link + a held point per piece. A mechanism no recipe covers gets a rough custom
block, as before.

**The rule:** work happens on a step of this graph, in order. Something new found mid-step goes under "Parked"
below, unless it blocks the step. A step is done when its "done when" is true and the tests pass; then mark it
`[x]` here. Changing the graph is a decision for the lead, written here first. The page that draws this graph
reads the table below; keep the ids.

```mermaid
flowchart LR
  A2[A2 FRCShaper Beta 10: our FeatureScripts in it] --> B1
  A1[A1 Merge branches] --> B1[B1 Release + held points on any joint]
  A1 --> B6[B6 Game limits in rig concepts]
  A1 --> B7[B7 Search chains of pieces]
  B7 --> B8[B8 Simplest shape first + elevator tilt] --> C1
  A3[A3 Library L1.7] --> C1
  B1 --> B2[B2 Intake + hopper as pieces] --> B3[B3 Shooter from pieces]
  B3 --> C1[C1 Dry run]
  B6 --> C1
  C1 --> C1F[C1F Dry-run fixes] --> C1R[C1R Dry run again] --> C1G[C1G Honest verdicts + move order] --> C3[C3 Library L1.8 + example]
  C3 --> C1S[C1S Dry run on Sonnet] --> K((Kickoff Jan 9))
  C3 --> Q1[Q1 Local draft] --> C1S
  R1[R1 REST from the page] --> K
  K --> D1[D1 Delete the fixed robot]
```

| Id | Step | Needs | Done when | Status |
|---|---|---|---|---|
| A2 | **First.** FRCShaper Beta 10: try "link your own FeatureScripts" with the Cortex library (can students run our features from FRCShaper?); re-check the cards and buttons the page helper reads, nest DXF download, AdvantageScope export | | we know whether FRCShaper can run our features and how; `docs/capabilities.md` FRCShaper section says checked; the two human steps retried | [~] 2026-12-17: linked FeatureScripts is a swap of seven fixed slots, not a way to add ours (capabilities.md); card helpers checked on Beta 10; the two human steps still to retry (Joe) |
| A1 | Merge into `main`: `claude/kickoff-cleanup` (all of 2026-12-16/17's work), `claude/musing-nobel-ee6a19` (four-bar intake research and geometry; it already holds `claude/buy-print-make-research`), `claude/elated-moore-cdd009` (the building-pieces plan, a doc) | lead's OK | `main` has them; tests and lint pass on `main` | [x] 2026-12-17: 273 tests pass |
| A3 | Release library version L1.7 (exam fixes, speed cap, roller shooter) | A1, lead's OK | the example concepts build on L1.7 with no new warnings | [x] 2026-12-18: L1.7 `aa67a59afe101b7633efe022` (`docs/pins.md`): Archetypes pushed from main (the library's was L1.6's, unedited), the detail studios' moved imports read back; Bench C1 34/34, Joint Bench 41/41, Belt Bench 6/6, the example benches no new warning (Shooter Bench's squeeze warning was at L1.6), Test and Frame Bench output identical to L1.6; the team pack's `library_version` and examples at L1.7 |
| B1 | Release points and held points on any pivot or slide (pieces plan step 1) | A2, A1 | a test concept prints exits from an arm tip and from a slide; reach and verdict read them; old recordings judge the same | [x] 2026-12-17: `cxExit`, `cxHoldOn`, `d.exits`, `d.holds`, aim settings `<exit>_<pose>@<v>`; Joint Bench 40/40; the test concept `b1_exits` (reef elevator + arm, its tip a `cxExit`, a back slide with an aimed 2-lane exit) recorded as `tests/concept/data/b1_exits_cx.txt`: its arm exits equal the old tip lines, reach flies its aim settings, verdict judges it; 282 tests pass |
| B2 | Intake and hopper as pieces like the elevator (step 2) | B1 | the shooter example rebuilt from pieces prints the same handoff lines | [x] 2026-12-17: `cxIntake` returns joints (`intake.pivot`), links and a mouth hold; `cxHopper` fixed links; `cxRigConceptBuild` takes `d.intake`, `d.hopper` (+ `meet`); the template keys moved into `cxIntakeKeys`/`cxHopperKeys`/`cxShooterKeys`. The shooter example's keys as pieces (`b2_pieces_cx.txt`) print the template's (`b2_template_cx.txt`) hopper, hand-off and hopper-count lines exactly; archetype bench 30/30 (4 new `pieces_*` cases); 287 tests pass |
| B3 | The shooter from pieces, the hood a real pivot (step 3) | B2 | the shooter example built from pieces prints the template's exit lines; as a check of the pieces (not a new block), Claude composes a shooter on an elevator and it builds | [x] 2026-12-17: `cxHoodShooter` (hood a real revolute `<name>.hood`), `cxRollerBox`, `cxTurretOn`, `d.recipes`; the shooter example as a rig (`b3_rig_cx.txt`) prints the template's (`b3_template_cx.txt`) 40 exits, 0 in and 1e-6 deg apart, and the same verdict; a roller box on an elevator's carriage (`b3_elevator_cx.txt`) builds and verdict reads it; archetype bench 34/34 (4 `recipe_*` cases), joint bench 40/40; exit lanes now turn with their link (a turret); then a roller's link box fixed (it was padded along its axle by its radius since 2026-12-12, so the example's flywheel read 1.88 in past the frame's sides): joint bench 41/41 (`rig_roller_box`), `b3_rig_rollerfix_cx.txt` |
| B6 | A bug, not a mechanism: rig concepts start with the game's extension and start height, not the library's 18 and 42 in | A1 | a new rig concept prints the pack's limits | [x] 2026-12-17: `search.keys` takes the game's `Rules` and prints `d.startMax`, `d.extMax` and (when the game has one) `d.heightMax` from its `rules.yaml`; the elevator's `tubeLen` now follows the game's start height too (`keys` built its chain on the library's `Rules()`, so a 30 in game got 42 in tubes); the rig and shooter examples set the three with where they come from, kickoff's key table says so; `cxRigDefaults()`' 42 / 18 in fallbacks kept. The search's best on Charged Up's cube nodes (P, an arm), built from its keys as printed (`b6_limits_cx.txt`): `CX limits height_max_in:78 extension_max_in:48 start_height_max_in:54`, 0 warnings, `verdict`'s `mismatch` takes it as Charged Up's and refuses it as REEFSCAPE's (`test_game_limits.py`); keys for REBUILT print 30 / 12 / 30 (`test_search.py`) |
| B7 | The geometry search (`cortex/concept/search.py`) searches chains of pivots and slides (up to three joints) instead of four families written in code (arm, elevator, elevator + arm, four-bar); results named by what they are ("an elevator with a wrist"). Runs alongside B1 to B3 in its own session (different files). If not ready by the dry run, kickoff keeps the current search | A1 | `search` finds an elevator on a pivot with no family for it; it matches the current search's results on its tests; a search takes a few minutes; then the four family classes are deleted | [x] 2026-12-17: `Chain` (shapes P, S-F, S-P, P-P, P-S-F, P-S-P, S-P-P, P-P-P; design below); P-S-P (a pivot with a telescope and a wrist) places on L2-L4 at margin 2.4 in; S-P, S-F and P give the old families' results number for number (S-P's best 1.8 in, the same sizes, motion and joint values; P's failure message differs, see below); the four-bar dropped (lead), P-P covers its L2/L3 case at 6.0 in. The reef search takes 61 s, against 16 s before (the mesh slices 11 s of both); `Arm`, `Elevator`, `FixedElevator`, `FourBar`, `FAMILIES` deleted; kickoff and `/concept` use it |
| B8 | The geometry search ranks by the simplest shape that clears a minimum margin (fewest joints first, then margin; the minimum about 1 in, a constant), and still lists the richer shapes with what their extra joint buys ("a wrist adds 3.3 in of margin"); and it sweeps a frame slide's tilt (`elevator.tilt`, a few degrees back and forward), so an elevator with a fixed effector gets a fair try. Python only (`search.py`). Why (lead, 2026-12-17): extra joints always buy margin, so ranking by margin alone favours the most complex robot; the search should offer the simplest one that works, and the brief's goals decide when it needs more (a fixed shooter only wins if it meets them) | B7 | on the reef test, the best is the fewest-joint shape that clears the minimum (S-P today, or S-F if tilt lets it pass), with S-P-P listed with its extra margin; tilt changes no result of the old shapes' tests at tilt 0; a plain search still takes a few minutes | [x] 2026-12-18: `ranked` (fewest moving joints among those at `MIN_MARGIN` = 1 in or more, then margin, then motion; the rest after by margin) and `adds` ("a wrist adds 3.3 in of margin"); `lines` prints the ranking, `--json` gives `rank`, `moving_joints`, `adds`; the best's keys follow the ranking. `TILTS` (-10 to 10 deg, every 5) on a slide on the frame (`Chain(tilts=)`, `search(tilts=)`; tilt 0 alone adds no grid key, so the old tests give B7's numbers). Reef test slices at tilt 0: S-P 1.8 in first, S-P-P 5.1 in second, "a wrist adds 3.3 in". The plain reef search with tilt: S-P leans 5 deg forward for 3.0 in (from 1.8) and ranks first; S-P-P (10 deg forward, 5.6 in) second, "a wrist adds 2.6 in"; P-P-P 3.1 in, P-S-P 2.4 in. S-F does not pass at any tilt: leaning 2.5 deg forward or more clears L4's stand (1.4 in short upright), but its effector, straight down for L4, then sticks out past the perimeter at stow (0.6 in at 10 deg), and one fixed angle cannot meet L4's -90 and L2/L3's -35 deg. Reef search 49 s before, 79 s after (S-P-P 8.5 s to 38 s, its grid 5 times larger) |
| C1 | Dry run: a Sonnet session designs a past game's robot from a pitch, unaided | B3, B6, B7, B8, A3 | it reaches a verdict with no help; what it hit is fixed or parked | [~] 2026-12-18 (Opus, REEFSCAPE, 5 groups from 30 drafted ideas, C dropped by the team): A lift + arm 5 of 7 (coral L2-L4 + station + processor; algae off the reef missed), B lean lift 3 of 3 (L2, L3, station; needed a 25 deg tilt the CLI can't sweep), D tele arm 3 of 4 (floor missed), E algae shooter 2 of 2 (net 138-236 in); all parked below. Still to do: a Sonnet run |
| C1F | Dry-run fixes (lead, 2026-12-18, from C1's Parked): (1) the geometry search takes `--tilts` (deg, comma separated) and its default grid widens to about -15..15 deg only (a team asks for more); (2) the shooter search's speed cap and `docs/kickoff.md` agree (no pack `exit_speed_max`: the documented 49 ft/s, or the docs say there is none); (3) a floor pickup marker searches without `--approach`; (4) a hopper holds 0 of a piece wider than its bin, and the brief template's `height_in` is only the lowest in-match roof (not the start height); (5) `brief --game` gives a piece's marker centre, not its touch point (REEFSCAPE's high algae 51.7 in, not 47 in); (6) the page helper refuses to add a feature to a Part Studio that already has it (or reports the duplicate) | C1 | each of the six has a test or a re-run line showing it; tests and lint pass | [x] 2026-12-18: (1) `search --tilts 20,25` (deg, comma separated; `0` keeps a lift upright) and `TILTS` -15 to 15 every 5: on the recorded slices S-F on L2+L3 passes at 25 deg forward, margin 1.0 in, as C1's scratch script found; tilt 0 tests give B7's numbers. Reef search 78-80 s before, 92 s after (S-P-P 37 s to 57 s); best still S-P 2.9 in at 5 deg, S-P-P 5.6 in now at 15 deg. (2) No pack `exit_speed_max` plans 49 ft/s (`reach.PLANNED_MAX`, 15 m/s) in `shooter`, `fly` and `verdict`; CLI help, `verdict.py` and `kickoff.md` say the same; REEFSCAPE's net keys now 12 m/s (C1: 18). (3) A pickup point on the floor with no way in is driven at straight out from the field's centre (`search.floor_approach`): the open side in every game, so the wall behind the piece is past it; `--targets reef_l2,floor_coral` runs with no `--approach` (0 deg) and finds what C1 found at 180 (0.2 in short). (4) `cxHopperHolds` holds 0 in a bin shorter or narrower than the piece (taller is allowed: it sits proud); bench case `hopper_piece_wider` (bin 0, was 6 by volume); Archetype Bench 35/35 in the work document ("C1F archetypes", "C1F bench", `c1f_archetype_bench_cx.txt`, every other line as B3's); the template's `height_in` is the lowest in-match roof, left out when there is none. (5) `brief` shows a point marker at the piece's centre with where it touches (high algae "centre 51.7 in. (touches at 46.5 in.)"). (6) `cx.run` scrolls the whole feature list (`featureRows`), waits up to 20 s for its `Parts (n)` row, reads a feature already there, and adds nothing when the list hasn't loaded, holds two copies, or a studio it didn't make has parts and no row of the feature; a copy that gets in anyway is a WARNING (`c1f_page_helper_cx.txt`: created, re-run read at the same 105 parts, a joint bench refused). 316 tests |
| C1R | Dry run again: a Sonnet session designs a past game's robot from a pitch, unaided, on the C1F fixes | C1F | it reaches a verdict with no help; what it hit is fixed or parked | [~] 2026-12-18 (Opus again, not Sonnet; REEFSCAPE, 31 drafted ideas, 5 groups, the team took every brief's defaults, then went to bed: mid-build questions took their defaults and are in the briefs). Verdicts with no help: A lift + claw (S-P, 5 deg lean) 6 of 7 (low algae 11 in off, sized by hand); B lean box (S-F at 25 deg, back funnel) 3 of 3, 4 warnings; C pivot arm (P-P-P; floor missed in every shape, station taken) 4 of 4, 3 warnings (moves not ordered); D algae shooter 2 of 2 (net 138-226 in; holds "3" of a ball that doesn't fit); E trough chute (outside the search: plates, an intake joint, holds, an exit) 3 of 3, 6 warnings. Work document tabs "C1R A..E"; briefs `games/reefscape_2025/briefs/c1r_*.md`, ideas `ideas_c1r.md`, lines `tests/concept/data/c1r_*_cx.txt`. 19 places it needed something the docs or tools didn't give: "Found in C1R" below. About 35 min from kickoff to verdicts, the team's answers aside; the reef search with the station 7.3 min (four searches at once). Still to do: a Sonnet run |
| C1G | C1R's fixes that change what a team decides (lead, 2026-12-18; the rest of "Found in C1R" waits for after kickoff): (1) `verdict` counts no goal as met in a pose whose build warns of a collision (links into each other, the frame, a bumper or the floor) or past a limit, nor a place more than about 1 in short; the headline says so, not a footnote ("and 4 build warnings"); (2) a pickup goal is met only by a pose at that pickup (B and C took the station from their L2 scoring pose); (3) a chain whose moves collide unless its joints move in order either carries that order into the concept (the sweeps move joints in that order) or ranks below shapes that need none (C: an arm with an elbow and a wrist went 7.9 in below the floor moving all at once); (4) the shooter search prefers the flatter of two shots that score (D's pick left at 82 deg and rose about 19 ft); (5) `--tilts` takes a negative first value (`--tilts -15,0` fails today; only `--tilts=-15,0` works) | C1R | each has a test; C1R's recordings re-judged: B, C and E no longer meet the goals their collisions touch, A and D unchanged | [x] 2026-12-18. (1) `verdict.faults` reads the sweep and envelope warnings (collisions and limits; handoffs and 0 in slivers not) into poses: a sweep's first step is the pose it leaves, its last the pose it reaches, a step between them both ends; a goal reached only there misses with the warning in its line, and the headline says "N lost to a collision or a limit in the build"; a place more than 1.5 in short misses. (2) `capability.table` takes no pickup from a pose named for a target column. (3) The search knows no order (only that moving together collides) and the rig's sweeps move every joint together, so no FeatureScript: `path_warnings` checks every move the build sweeps (stow to each pose, each to the next and back) for the bumper gap, the floor and the extension limit; a geometry that must order its moves comes after those that needn't, in its shape and across shapes (S-P-P's best on the reef went 5.1 to 4.5 in for it). (4) `shot.fixed`: of the hoods scoring from at least half the most distances, the lowest apex first (D's cells: 74 deg from 118-236 in, apex 20 ft, over 82 deg, 28.5 ft). (5) `--tilts -15,0` (and `--approach`, `--axle-x`, `--hood-range`) parse. Re-judged: A 6 of 7, B 1 of 3, C 1 of 4, D 2 of 2, E 0 of 3 (`test_c1r_judged_again_...`). 328 tests. "Found in C1G" below |
| C3 | Release L1.8; pin the whole-concept example | C1G | students open the example on L1.8 | [x] 2026-12-18: L1.8 `5da385b4c4fa3cffbfd6b978` released (`docs/pins.md`; benches as at L1.7, Bench C1 35/35, Joint Bench 41/41); the whole-concept example still to build and pin. "Found in C3" below. 2026-12-18 (branch c3-example): `cx.run`'s heavy-studio duplicate fixed; the example built: `featurescript/example_lift_claw.fs` (C1R A, the algae held 7.75 in ahead of the claw's tip, not centred on it; L1.8), brief `featurescript/example_lift_claw.md`, work document "C3 example" (65 parts, 105 CX lines, 0 warnings), verdict 7 of 7 (`tests/concept/data/c3_example_cx.txt`). Not put in a public document or `teams/5712/examples.yaml` (lead, 2026-12-18): mentors may test the flow on 2025, and a pinned REEFSCAPE answer would be copied, not designed. It stays in the repo, marked a REEFSCAPE answer key (the .fs, its brief, `rig_concept_example.md`, `commands.md`), and its brief moved out of `games/reefscape_2025/` so a copied pack doesn't carry it. A public example waits for one on a game nobody tests with |
| Q1 | Local draft (lead, 2026-12-21): a search result becomes a posed block model on this computer, its moves checked for collisions, before anything goes to Onshape. Python makes the joints and boxes the library would and sweeps them by its rules; SolidCraft (0.69.1, a separate app) draws it. Onshape stays the home of concepts worth keeping. Doesn't hold up kickoff: not ready, the flow stays as it is | C3 | a search result becomes a posed, collision-checked model without Onshape; redrafting the five C1R concepts finds the collisions Onshape found, and no false ones | [x] 2026-12-21: `search --draft` and `draft --file` (`cortex/concept/draft.py`). The checks are Python alone and repeat all 86 sweeps of the 19 recorded rigs within 0.003 in. C1R A, B, C and E: every collision Onshape found and no false one; D is a fixed shooter with no joints, so there was nothing to compare. One more in C that Onshape's sweep missed (Parked). Joints and boxes made from a search's sizes match the Onshape builds of S-P, S-P-P, P-S-P, P-P-P and S-F; P, P-P and P-S-F have no build to compare. SolidCraft 0.69.1 (optional) draws each pose; its corners match the rig's. REEFSCAPE's L2 to L4 search drafted: S-P, S-P-P and P-S-P clean, P-P-P folds its wrist 1.5 in into its own arm |
| C1S | Dry run on Sonnet: C1R again in a session started on Sonnet (not switched mid-session: the switch didn't take in C1R), unaided, on L1.8 | C3, Q1 | it reaches a verdict with no help; what it hit is fixed or parked | [ ] |
| R1 | REST from the page (lead, 2026-12-20): a page-helper layer (`tools/onshape_page.js` or a sibling) that calls Onshape's REST API with the page's sign-in: evaluate FeatureScript and return its result, read features, parts, mass properties and bounding boxes, change a feature's parameters; `cx.run` reads `CX` lines through it instead of the notices panel where it can. Never keys or OAuth; writes only in `work_document` | | a concept's `CX` lines and a FeatureScript evaluation come back as text in one call each; a run of a test concept takes fewer tool calls than through the page (count both); the personal API counter unchanged after it | [x] 2026-12-21: `tools/onshape_rest.js` (`cx.pushRest`, `cx.runRest`, `cx.cxLines`, `cx.evalFs`, `cx.setParams`, `cx.features`/`parts`/`box`/`mass`; POSTs carry the page's XSRF header; writes refused outside `cx.work`); `cxSay` in archetypes.fs prints a CX line and keeps it in the studio's `cxLines` variable (every concept and bench line; eval sees std only, so this is how the lines come back). Work document: "R1 archetypes" (archetypes.fs pushed by REST, 285k chars, 3.2 s, committed, no ctrl+s), "R1 joint bench" (`runRest`: 41/41, 197 lines, the same as `b3_joint_bench_rollerfix_cx.txt`, 30 s, one call), "R1 joint bench page" (the page round: `cx.push`, ctrl+s, `cx.pushed`, then `cx.run` three times, 45 s: 6 calls against REST's 2), "R1 concept 2" (a default `cxConcept`: 62 parts, 72 lines, 99.5 lb; `setParams` width 24 in, pose STOW rebuilt in 2.6 s). "R1 concept" holds a copy added with no inputs (ERROR): REST fills no defaults, so `runRest` now takes them from the feature spec. Personal API counter 1,256 / 2,500 before and after about 60 calls. L1.9 released 2026-12-21 with `cxSay` (`docs/pins.md`): concepts importing it get `cxLines`; older ones are read from the notices panel. Found in the release: `cx.notices(studio)` can return another studio's lines from the panel (the library's "Arm Bench" read the Belt Bench's), parked | 
| D1 | After kickoff: pieces plan steps 4 to 6 (one shooter search, verdict by exits, the fixed robot and both shooter blocks deleted, about 700 lines) | kickoff | `cxRobot` and the shooter blocks are gone; tests pass | [ ] |

Cut 2026-12-17 (the lead: with pieces, Claude builds mechanisms when a game needs them, so the plan builds no
mechanism ahead): B4 V intake, the four-bar intake block, the telescope search family; B5 ring volume and C2 the exam
re-run wait for a game or a reason. Ids are not reused.

### Parked (found mid-step; not done until it is put on the graph)

- The library's sweep hides collisions (`cxSweepMove`, `cxReach`): once a clearance is 0 or less it skips every pair
  whose boxes overlap, so it prints a move's first contact, not its deepest, and a touch at exactly 0 passes a later
  overlap as OK. Seen in C1R C (intake to reef_l2, wrist 0.75 in into the arm) and `b3_rig` (intake to score, 0.5 in).
  Fix: skip a pair only when its boxes' gap is over 0 too; needs a library release. Until then `draft --file` finds
  them. Found in Q1.
- `cx.notices(studio)` can return another studio's lines (L1.9 release, 2026-12-21: in the library, "Arm Bench" read
  the Belt Bench's); REST's `cx.cxLines` doesn't, for studios on L1.9. Found in R1.
- `fs_lint` misses a variable declared twice in one scope (Onshape: "Variable ts already declared"); found in B1.
- Exit settings are not checked against the height and extension limits (pieces plan: such a setting prints no exit).
- The arm's own tip code (`tips` in `cxRigRobot`, the arm branch of `cxRigHolds`) is still there beside `cxExit`;
  it goes when every concept prints its tip through `cxExit` (the pieces plan's step 1 deletion, moved to D1).
- A concept with a shot exit is judged wholly by arcs; its place exits are capped at their own speed
  (`reach.PLACE_SPEED_MAX`), but a miss's "closest" line can still name a faster release. Step 5 (D1) fixes both.

- Found in B2: in our shooter example (docs/shooter_concept_example.md) the stowed intake's X44 passes 0.5 in into the
  hopper's left wall (the rig's sweep shows it; the template never swept the intake against the hopper). Its feeder,
  met to the shooter's entry, also sticks 0.84 in past the frame's back stowed in the rig (the template recording is
  at SCORE, where its shooter already reaches 2.47 in back). The example's numbers, not the pieces.
- The intake's mouth hold has `speed:0`, and `capability.target` would also try it as a place (it scores nothing).
  Checked in B3: a concept with a `kind:shot` exit is judged by its arcs, so the table never tries it and the verdict
  is right (`test_recipes.py`). It would matter in a rig concept with an intake and only place exits.
- Found in B3: rig concepts copied `startMax = heightMax` (B2's `b2_pieces` too), so `verdict` refuses them for a
  game whose start height differs (`mismatch`); `b3_rig` sets the game's 30 in. B6 makes the pack's limits the default. Done in B6
  (the search's keys and the examples set them). The archetype bench's `pieces_*` case keeps `pbD.startMax =
  d.heightMax`: it mirrors the template (`cxConceptDefaults()`), whose stowed check reads `heightMax` as the start height.
- Found in B6: `verdict`'s `mismatch` compares the start height and extension only, not `height_max`: a concept
  with the wrong in-match height is judged against its own. The template (`cxConceptDefaults()`) has one `heightMax`
  for both the start height and the lowest roof (REBUILT's 30 in; the shooter example sets the 22 in trench), so a
  template concept's start height check is the roof's.
- Found in B3: `b3_elevator` (the library's default 37 in elevator) stands 42 in stowed against the game's 30 in start
  height: the test concept's numbers, not the pieces.

- Ring pieces counted as balls in the hopper (holds −1): fix when a game has rings.
- Adjustable-hood shooter results print no keys of their own; the shooter search is slow at tall roofs.
- `--approach` is one value for every goal; target labels need the `grid_` prefix; the keys give one stand for
  targets found from different stands.
- Found in B7: the new shapes' keys (a telescope as an elevator spec in `d.arms`, a wrist on a telescope's carriage,
  a 2 in arm stub under a telescope) have not been built in Onshape yet; the first concept that uses one is the check.
  S-P-P, the reef's best (an elevator with an arm and a wrist, 5.1 in), was built from the search's keys as printed
  (2026-12-17, `b7_spp_check_cx.txt`): 0 warnings, the wrist folded at L3 clears its arm (least link clearance
  1.8 in), places within 0.012 in, verdict 4 of 4. Its pieces arrive about 10 deg flatter than the pegs want (within
  the tolerance): the search's 15 deg `pd` steps.
- Found in B7: links are not checked against each other (a wrist can fold through its own arm, a telescope's
  carriage through the pivot below it); the old families never needed it. Done by Q1's `search --draft`.
- Found in B7: a pivot on a pivot stows from a 15 deg grid (the first pivot 5 deg). P-P reaches L2-L4 with 12 sizes,
  but none of them stows; a finer stow might find one.
- Found in B7: a slide on the frame can tilt (`elevator.tilt`, drawn and printed as `e.tilt`), but no grid sweeps it. Done in B8.
- Found in B8: a tilted elevator's keys were built in Onshape (2026-12-18, `b8_sp_tilt_cx.txt`): it leans forward as
  the search means. Two fixes in `keys`: the arm's offset on the carriage is turned with the tilt (unturned, every
  place was 0.66 in off), and a leaning mast's base is raised by what its corner dips (sin t + 1 - cos t, 0.09 in at
  5 deg; the search uses the same base). Rebuilt: 0 warnings, places within 0.01 in, verdict 4 of 4. The reef's S-P
  best is now 2.9 in.
- Found in B8: the best S-P and S-P-P both lean as far forward as the grid goes or near it (5 and 10 deg); the
  margin they gain is mostly the stow overhang and extension, and a steeper lean is untested. A finer or wider tilt
  grid (and whether the mast lean suits the team's elevator kit) is a detail choice; the grid stops at 10 deg.
- Found in B8: S-F reaches L4 leaning forward but its stowed effector sticks out 0.6 in at 10 deg; a fixed effector
  that folds for the start (or a wider tilt) is not a shape the search has.

Found in C1 (dry run, REEFSCAPE, 2026-12-18; Opus, not Sonnet; work document's tabs "C1 A..E"; briefs
`games/reefscape_2025/briefs/c1_*.md`; lines `tests/concept/data/c1_*_cx.txt`). Blocking none of the five builds:
- **Tilt grid too narrow for a fixed box** (follows B8's): S-F on L2+L3 fails at -10..10 deg (+5 in past the perimeter
  stowed) and passes only at 25 deg forward (margin 1.0 in; 15 deg +3.2 in, 20 deg +1.0 in). Found only by calling
  `search(tilts=...)` from a scratch script: the CLI has no `--tilts`. Concept B was built from those keys.
- **A drop tolerance the search suggests but can't take**: S-F's failure says "a wrist ... or a drop tolerance", but no
  option sets one. With L4 at any angle (scratch: the goal's `deg` cleared) no 2-stage S-F reaches L4's height at
  all; the search doesn't sweep elevator stages, so "a 3-stage lift for L4" is untested.
- **A second piece on one mechanism has no tool**: the search sizes one piece; A's algae (the team's "same elevator,
  clever with wheel locations") was sized by hand and missed both reef pickups twice (processor met).
  `capability`'s "nearest algae_high: 21 in off, +3 in" doesn't say which way to move. `brief --game` prints a staged
  algae marker's touch point (47 in), not its `centre` (51.7 in): the first hand guess was low because of it.
- **Floor pickup**: `search --targets ...,floor_coral` errors "entered straight down with no marker of its piece near
  it: give --approach" (a kickoff team won't know the value; 180 worked). P-S-P with the floor: none, 0.2 in short.
  The L2-L4 best's pivot swings 80-125 deg only, so D misses the floor by 29 in as built.
- **Shooter search speed cap**: `docs/kickoff.md` says no pack `exit_speed_max` means up to 49 ft/s, but `shooter`
  printed "no top exit speed" and keys at 18 m/s (59 ft/s); `--speed-max 49` gave 14.7 m/s. Docs or code is wrong.
  Then `fly` says the built lane MISSES "as it stands" at the 138 in stand: the keys' speed is the farthest shot's.
- **Hopper holds by volume for a big ball**: E's 8 in bin held 0 algae (16.1 in long, 16.25 in ball); the full-width
  bin "holds 3 (by volume)" with the same 16.1 in length. A sphere wider than a bin side should hold 0.
- **Brief template `height_in`** says "(a trench or the start height)": written as 42 in, `verdict` checks it at every
  pose and A "missed" at 75 in. REEFSCAPE has no in-match limit; the line should only be the lowest roof.
- **`cx.run` doubled a feature on a re-run** ("reused ... Parts (130)", no warning), the next run hit the stale
  dialog; deleting the copy fixed it. The helper could compare the part count with the last run.
- **B's pickup**: `verdict` credits `coral_station` at B's `reef_l2` pose (the fixed box at L2 height) and D's too;
  the funnel and its hand-off weren't drawn, so the station cell is the box, not the funnel the pitch had.
- **Search vs build at stow**: B's search result (stow margin 4.3 in) builds with "a link passes 0 in into the frame"
  (0.0003 in) on three sweeps: the build's frame check and the search's disagree by a sliver at zero.
- Not done in C1: the Pose configurations (the feature's Pose dropdown is there), `drawn`, and a Sonnet run.

Found in C1F (2026-12-18). Blocking nothing:
- S-P-P's best moved to 15 deg forward, the grid's new edge (as B8's did at 10): the margin keeps buying lean. Whether
  the team's elevator kit leans that far is a detail choice; the default grid stops at 15 (`--tilts` for more).
- The floor approach doesn't change the floor result (P-S-P and P-P are 0.2 in short at 0 deg as at 180): what misses
  is the reach to 2.3 in, not the way in.
- `cx.run`'s "the feature list hasn't loaded" refusal was not seen live (the bench studio loaded in time); its other
  refusal and the re-run read were. Two copies with the very same name would read as one row (Onshape numbers them).

Found in C1R (dry run again, REEFSCAPE, 2026-12-18; Opus). Each: what was missing, where, how it got past. Blocking none:
- **Ideas file**: kickoff writes `games/<id>/ideas.md`, which held C1's; no rule for a second run. Wrote `ideas_c1r.md`.
- **Goal labels**: the brief template says "column labels" but nothing lists them (`reef_algae_high`, `processor`);
  worked out from `capability._label` / `SIDE_WORDS`. `brief --game` could print each marker's label.
- **Low algae touch point** reads above its centre ("centre 35.8 in. (touches at 37.1 in.)"; the C1F (5) line).
- **No floor algae marker**: D's floor intake has nothing to be checked against; `verdict`'s pickup is arms only.
- **No climb**: idea 12 (cage) has no marker or step.
- **`--tilts -15,...`** fails ("expected one argument": argparse reads it as an option); `--tilts=-15,...` works.
  The docs' example has only positive leans.
- **A funnel pickup**: S-F with `coral_station` fails (3.0 in, the field), and the search can't be told "a fixed
  funnel takes this pickup"; dropped from `--targets` by judgement. Crediting the funnel needs `d.holds` with
  `cxHoldOn("robot", ...)`, found in `archetypes.fs` (kickoff's key table names holds only on the last arm). The
  funnel then passes 3.5 in into the carriage it feeds (links and plates are checked against each other; a real
  carriage is open there).
- **Floor coral still 0.2 in short in every shape** (C1F parked it): C's brief fell back to the station.
- **A second piece by hand**: A's algae poses worked from the `hold` line's pivot; "nearest algae_low: 16 in off,
  -0 in" says how far, not which way (C1 parked it); one try took it to 11 in. Left as a miss.
- **"Order the moves"**: P-P-P's search warns its stow-to-intake must be ordered; the rig has no key for it, so the
  build sweeps the joints together (7.9 in below the floor, 25 in past the frame). The wrist's effector passes
  0.8 in into its arm at stow (B7's parked link check).
- **Full hopper counts a ball that doesn't fit**: D's 8 in bin (16.09 in long) holds 0 of the 16.25 in algae (C1F
  (4) works), but `hopperFull`'s bin, also 16.09 in long, "holds 3 (by volume)", and `verdict` meets `holds: 1` with it.
- **The shooter's keys still MISS as built** ("lane 1: MISS ... 14.70 m/s as it stands" beside "goes in from 137.8
  to 226.4 in"): C1 parked it, C1F didn't take it; `verdict` meets the net anyway.
- **`cx.run` refused its own studio twice on a re-run** ("Parts (65) and no ... row: nothing added") while the row
  ("C1R A lift + claw 1") was there; a second call a few seconds later read it. C1F's refusal fires on a slow list.
- **Station cells at the wrong pose**: B's and C's station pickups are credited at their `reef_l2` pose (C1 parked
  it for B), not the pose that took it.
- **`verdict` meets a place "9 in short"** (E lets go 9 in above the trough): no limit on how short counts.
- **A goal changed mid-build** (C: floor to station) must be written into the brief before `verdict`, or it judges
  the old goal (it did: 3 of 4). The flow says ask; with the team away, the skills don't say what to do.
- **Pictures**: the user wanted images; the playbook's side view lands under the icon strip (robot at the field
  position) and scroll-zoom barely moves it; screenshots were cropped instead. "All poses" showed the stow claw only.
- Not done (as in C1): the Pose configurations, `drawn`.

Found in C1G (2026-12-18). Blocking nothing:
- **B's carriage and funnel floor** pass 3.5 in into each other at every pose (C1R: a real carriage is open there).
  That now costs B its station and L3; a link check that knows an open carriage would give them back.
- **One reason a line**: E's L1 says its collision, not that it also lets go 9 in short; that shows once the
  collision is gone.
- **The 0 in sliver** (the search and the build disagree at zero, B7) is skipped by `verdict`, not fixed in the build.
- **A move that collides counts against both its poses**; the robot might get there another way (the rig's order of
  moves, `cxMoves`, is fixed). Carrying an order into the concept needs a staged sweep in `cxRigSweep` (FeatureScript)
  and a search that finds the order: after kickoff.
- **The search's extension excludes the held piece**; whether the build's includes it was not checked.
- **The shooter's "also scores"** is half the most distances (ESTIMATED), and the apex is taken from the axle, not the
  exit. D was not rebuilt at the new pick (its verdict judges the 82 deg build, as asked).
- **C's station** misses from `intake` (10 in off, 5 in low) apart from its collisions: C's brief changed floor to
  station mid-build and the poses were never solved for the station.

Found in C3 (2026-12-18). Blocking the next library release, not kickoff:
- `cx.run` still adds a second copy of a feature in a heavy studio (C1F's fix 6 doesn't hold): Onshape draws "Parts (768)" while the feature list still reads "Features (0)", so `featureRows` takes the list as loaded, finds no row and inserts. During the L1.8 release it added a third copy to the library's Bench C1, Joint Bench and Intake Detail; each was deleted by hand and is back to L1.7's features and parts. Fix: wait for "Features (n)" with n > 0 (or the row count to settle), not the Parts row. Until then, read a library bench's notices instead of `cx.run`. **Fixed 2026-12-18 (branch c3-example)**: `featureRows` is loaded on the header's "Features (n)", n > 0, with n rows drawn, and `cx.run` wants the same rows twice; on a 600-part studio a cold switch read "Features (0)/Parts (0)" then "Features (0)/Parts (600)" before "Features (5)", and four runs left one copy (`tests/concept/data/c3_page_helper_cx.txt`). Still read library benches' notices rather than `cx.run` there (the library is not touched from sessions).

### B7 design: the search over chains of pieces (2026-12-17, before building)

Baseline (main, 2026-12-17): the reef search (`--targets reef_l4,reef_l3,reef_l2`) takes 16 s wall time, about 11 s of
it slicing the mesh; the four families take 4.8 s together (arm 27540 sizes, none; elevator 8000, none; elevator_arm 6480,
best margin 1.8 in; fourbar 32400, none, "a wrist" hint).

**A chain** is a serial list of joints in the side plane, from the frame to the held piece, with up to three
moving joints. A joint is `{kind, sizes, range}` and hangs on the moving end of the joint before it (the first one
on the frame):
- `pivot`: a revolute about the robot's y axis. Its sizes are where it sits on its parent (on the frame: `px, pz`; on a
  carriage: `dx, dz` from the connector; on a pivot: at that link's tip) and its link length; its range is
  [-90, 270) deg. Its link is drawn as the arm's beam (`beam_links`).
- `slide`: a prismatic joint. Its sizes are its base (on the frame: `bx`; on a pivot: how far along the link),
  its axis (the angle from its parent's link, or from vertical on the frame) and its tube length (on the frame:
  as tall as the starting height allows, as today); its range is 0 to the travel its tubes take (today's
  `Elevator.travel` rule). Drawn as the mast and carriage.
- `fixed`: an effector bolted on at a set angle (one size, not a joint): the old fixed elevator is `slide + fixed`.

The end of the chain is the effector (`EFF_LEN, EFF_H`) and the piece, turned `pd` from the last link. A shape is
written like `S-P` (slide, then pivot). Each shape is named by what it is: `P` an arm, `S-F` an elevator with a fixed
effector, `S-P` an elevator with an arm, `P-P` an arm with a wrist, `P-S-F` a pivot with a telescope and a fixed
effector, `P-S-P` a pivot with a telescope and a wrist, `S-P-P` an elevator with an arm and a wrist, `P-P-P` an arm
with an elbow and a wrist. `--families` takes these codes and keeps the old names as aliases: arm=`P`,
elevator=`S-F`, elevator_arm=`S-P`. The default runs all eight shapes. No slide sits straight on a slide (that is
just one longer slide).

**No four-bar** (lead, 2026-12-17): an arm with a wrist (`P-P`) reaches everything a four-bar does. A four-bar's
advantages (one motor, a fixed effector angle) are detail choices, not concept geometry, and four-bar intakes are
designed in detail (`cortex/calc/fourbar.py` stays). So `FourBar` goes with no replacement. A pivot on a pivot
whose link holds within 5 deg of one angle to the world across the goal poses gets the note "a parallelogram
four-bar could replace the wrist motor".

**Sizes on a grid, without the grid exploding.** The four old shapes keep their old grids exactly, so their results
can be compared number for number. New shapes get a grid per joint, built one joint at a time from the frame out:
after each joint is added, a combination is dropped if, with the links still to come at their longest, its effector
cannot reach every goal's held point. That means reaching the goal's height and reaching ahead of where the field
stops the bumpers (`stand_min`). This bound is cheap and needs no field. The new shapes' grids are a few thousand
combinations each (coarser steps than the old one-joint grids).

**Joint values per goal.** A goal fixes the held end's height, and its way in when it has one; the robot's stand
(x) is free, as today. The angles are worked in absolute terms (each link's angle against the floor), because then
the way in depends only on the last link and the height is a sum of `L sin(angle)` and `s sin(axis)` terms:
- the last revolute is set by the way in: the goal's angle minus `pd`, from either end of the beam, every 2.5 deg
  within DEG_TOL, as `Elevator.thetas` does today. With no way in, it is tried every 5 deg;
- one joint is solved for the height in closed form: a slide when the chain has one (linear in its travel), else
  the first pivot (`asin`, both roots). It is solved to the middle of the goal's band, as elevator_arm does today. A
  lone pivot sets both the height and the way, so it is still swept every degree, as the old arm was;
- whatever is left is sampled: the third joint's redundant degree of freedom, every 5 deg or 1 in over its range.
  This is the "small numeric solve" for three joints. A 1-D sweep with the other two in closed form is simpler and
  vectorises better than Newton, and the ranking picks the best of it.

When a goal has more than 500k tries, the ones whose tip falls short of `stand_min + u_lo` are dropped before
forward kinematics (from the tip alone). Only what survives is built into links. Below that, everything is evaluated,
as today, so the old shapes give the old messages.

**What carries over unchanged:** `Goal`, `Profile` and the slices, `body`, `field_clearance`, `evaluate`,
`stow_eval`, `run`'s goal order (goals with a way in first, each one cutting the live sizes), the stow search, the
margins, ranking (smallest margin to MARGIN_CAP, then least motion), `path_warnings`, `lines` and `as_json`. The
chain replaces the `Family` interface (`grid`, `fk`, `candidates`, `stow`, `motion_between`) and nothing else. `fixed_way`
(and so the "a wrist" hint) is true when no joint turns the last link.

**Keys.** A slide on the frame becomes `d.elevator` (`tilt` from its axis). A pivot becomes a `cxArmSpec` in `d.arms`,
on `frame.mount`, `<slide>.carriage` or `<pivot>.tip`. A slide on a pivot becomes a telescope: an elevator spec in
`d.arms` with `parentJoint` set to the pivot's joint and `tilt` from its axis. A fixed effector is an arm with `effLen
= length`, as today. The held piece stays on the last arm's `pieceDeg` and `exitPoses`, as today (lead, 2026-12-17:
not B1's `cxExit` yet). Joints are named from the chain (`elevator`, `arm`, `telescope`, `elbow`, `wrist`,
`effector`), so the joint lines read like today's.

**Built (2026-12-17).** As above, with two cheap cuts added for time: past 500k tries at a goal, the tip is checked
before the links; past 1000 stow tries per size, the joints and tip are checked against the start height and overhang
before the links. Neither changes a result; the old shapes are below both thresholds. Each shape's time on the reef
(L2-L4): P 0.0 s, S-F 0.0 s, S-P 0.6 s, P-P 0.3 s, P-S-F 0.0 s, P-S-P 11 s, S-P-P 11 s, P-P-P 26 s. The reach bound
drops arms too short for L4 before L2 is tried, so on the tests' goals P now fails at L2's extension limit, not
at L3's stand. Both
messages still say how far it misses.

**Order of work.** First `Chain`, behind the old families, with the old shapes giving the old tests' numbers.
Then the new shapes, and a test that P-S-P (an elevator on a pivot) finds a result on the reef slices with no class
of its own. Then time it, switch `__main__`, kickoff and the skill over, and delete `Arm`, `Elevator`, `FixedElevator`,
`FourBar` and `FAMILIES`.

## Rollout and flow (review of 2026-12-13; the flow is in `README.md`, "How designing goes")

Decided: Cortex ships as a Claude plugin for the desktop app's Code tab; two speeds, `/concept` (quick 3D block, about
10 min) and `/detail` (one mechanism per session on a master sketch, replacing its block); 2D is Claude's geometry
search in Python, not a drawing for people; no Onshape API, the FeatureScript MCP included; buy commodity parts (WCP
rollers, MK5n, a WCP in-tube elevator), design the superstructure; nesting and the AdvantageScope export are human
steps. Open: seats and the 18+ account rule (school), a shared comparison page, how much detail students CAD by hand.
Each workstream below is its own session on its own branch, merged when done.

- [x] **Plugin** (2026-12-13; not yet tried in the desktop app; since 2026-12-14 the repo root is the plugin and
      mentors work in a work folder of their own, `cortex/paths.py`, no clone, `/cortex:setup` installs Git and uv
      with team 5712's defaults): `.claude-plugin/` marketplace + plugin in this repo; skills `setup`, `kickoff`, `brief`, `concept`,
      `compare`, `master`, `detail`, `review`, `checklist`, each loading only the docs it needs; CLAUDE.md cut to about
      30 lines; SessionStart hook (start `fs_serve`, check `cortex.local.toml` and uv); committed
      `.claude/settings.json` allowlist (`uv run`, git read commands, browser tools); `README.md` becomes the guide for
      people (flow, setup, how to ask), separate from Claude's instructions.
- [x] **Geometry search**: `python -m cortex.concept search` (`cortex/concept/search.py`) sweeps arm, elevator,
      elevator + arm and four-bar geometries in the side plane against the pack's markers (field slices along each
      approach), rules, frame and bumper; returns the ones that reach every target, stow under the start height and
      clear the bumper, ranked by margin, as `cxRigDefaults()` keys; `docs/kickoff.md` step 3 runs it before
      building. `capability` says how far short ("in the way" with a distance). Next: the `/concept` skill reads
      `--json`; pickups other than openings and floor points; the families become chains of pieces (roadmap B7).
- [x] **FeatureScript checker** (`tools/fs_lint.py`): a local lint for the playbook's known traps (`box`/`size`/`is` as names, `==` binding
      tighter than `~`, enums not exported, missing inputs to FRCDesign calls) run before each push.
- [ ] **Master sketch**: a feature that draws the chosen concept's skeleton from its CX numbers (frame, bumpers, limits,
      pivots and swing circles, travel, motor and bearing points) with a Variable Studio; detail features derive it and
      replace one block at a time; a plate helper (circles round bearing points joined by tangents).
- [ ] ~~**Intake blocks**~~: dropped 2026-12-17. A four-bar or slide-out intake is put together from pieces when a
      game needs one (roadmap B2); `docs/build_guide/four_bar.md` and `cortex/calc/fourbar.py` stay as reference.

## Before kickoff (2027-01-09)

- [ ] **Dry run**: a Sonnet or Haiku session designs a robot for a game from a one-line pitch, following
      `docs/kickoff.md`. Fix the runbook and the playbook where it gets stuck; what it finds goes on this list.
      Check it writes the brief and asks before building (`docs/brief_template.md`), and asks again mid-build.
- [ ] Tool fixes from dry run 4 (`docs/kickoff.md` has the workarounds):
      - ~~`capability`'s "the robot or the field is in the way" should say how far short~~ (done with the geometry
        search: it says how far the robot must back off to clear);
      - `cx.run` should post only the shown configuration's lines, and should never add a second copy of the
        feature on a re-run (seen once, after adding `d.drawn = DRAWN`);
- [ ] Pin a version of "Dry run REEFSCAPE 4" (L1.6, 0 warnings; make it public first) and add it to `teams/5712/examples.yaml` as the
      whole-concept example; CU3 was dropped from the list (no version, older library, over the extension limit).
- [ ] (Human step now, 2026-12-13 review) Nesting to DXF: the Cut studio, Shaper's Nest card and the Sheet layout feature work (`docs/playbook.md`), but
      the parts are not laid flat: Shaper's Nest window stays blank under automation. Next: Joe starts the nest from
      the FRCShaper popup, then export the DXF.
- [ ] (Human step now, 2026-12-13 review) AdvantageScope export: the rig works (Fix, Group, one Revolute at the pivot, CU3 dry run), but Shaper's
      "Export to..." fails with "no part's triangles could be read", even on a one-plate assembly. Report it to the
      FRCShaper authors with that repro; then check the model loads in AdvantageScope and the arm moves from a
      logged pose.
- [ ] Try L1.4's joint connectors in the AdvantageScope rig: Revolute from "arm.pivot parent" / "arm.pivot child" in
      the tree, re-pin a concept to L1.6 first.
- [ ] ~~A differential wrist option for the arm detail~~: dropped 2026-12-17, a choice made from
      `docs/build_guide/arms.md` when a game needs one, not built ahead.
- [ ] ~~Consider splitting the elevator / arm rig path into its own Feature Studio~~: dropped, the roadmap makes the
      shooter a rig part (D1).

- [x] Old "AI Design" document sent to Onshape's trash (2026-12-14; restorable for 30 days).

## Team packs (feedback from another team, 2026-12-13)

Goal: a team other than 5712 gets its own standards, parts and examples without editing our docs, and Claude makes
fewer high-level decisions from scratch. Done: `cortex.local.toml` picks the team, `teams/5712/` is the first pack
(`cortex/team.py` reads and checks it; `docs/team_pack.md`).

- [ ] **Python reads the pack**: `cortex.calc` picks pulleys, sprockets, belts and spacers from the inventory first
      and says when it has to go outside it; `brief` prints the team's standards and examples with the game.
- [ ] **FeatureScript reads the pack**: it can't open files, so `tools/team_fs.py` writes `featurescript/team.fs`
      (part prefix, the inventory's part numbers by role, mode) from the pack, and the features import it instead
      of the numbers written in them today (the `5712-27-...` part numbers in the detail files, the WCP map in
      `belts.fs`, `WCP-0204`...).
      Pushed to the library like any other studio, so a library version is per team or takes the team as an input:
      decide which when building it.
- [x] **Buy, print or make, per mechanism** (decided 2026-12-15, `docs/build_guide/buy_print_make.md`): strong teams
      make the mechanisms and buy what turns. The pack keeps an inventory by role, each row `status: proven` or `new`,
      plus a `print:` list; detail inserts bought parts and picks rollers from the game piece. Still to do: check the
      26 `checked: false` part numbers and prices, count `on_hand` in the shop, and have concept blocks name their
      roller pattern from the inventory.
- [ ] Ask the other team for a pack to try it on (their standards, a short inventory, one example assembly), and
      fix `docs/team_pack.md` where they get stuck.

## Shooters from rig primitives (plan, 2026-12-17; not started)

Why: a blind exam (2026-12-17; its results are kept out of the repo so it can be re-run blind) missed on library
gaps, not geometry. The shooter
side (`cxConcept` → `cxRobot`) is one fixed robot: frame + `cxIntake` + `cxHopper` + one `cxShooter`, and each
variation has needed new library code (the hood, `cxRollerShooter`, and still no shooter on an elevator). The rig
side (`cxRigConceptBuild` → `cxRigRobot`) already composes: joints (`cxJoint`, `d.joints`), links, plates and
rollers on any joint (`d.plates`, `d.rollers`, `cxRollerStack`), boxes (`d.extras`), hand-offs (`d.handoffs`), holds
per piece (`cxHold`). The exam built a tipping elevator from a hinge, a telescope and a wrist with no new block.
Goal: build shooters the same way. Primitives: **joint, link, exit, hold**, plus the bought parts as rig blocks:
**frame and bumpers, roller intake, hopper**. Then a shooter on an elevator, a pivoting roller box, a turret and an
out-the-back shot are compositions, not blocks. The tests must never use the reference robots' numbers.

What is already there (read 2026-12-17 on `claude/kickoff-cleanup`):
- `cortex.concept.cx` reads `CX exit lane p d speed setting [axis]` with no idea which block printed it, and the rig
  already prints its arm tips as exits (`setting:<arch>_<pose>`). `reach.rig_points` maps a setting back to a pose
  through `Rig.pose_of` and stands the link boxes at that pose. So `fly`'s reach search can already read exits from
  any link. What's missing is the FeatureScript side and a way to name a setting between poses (a hood angle).
- `capability.held` already takes a hold on **any** joint (`joint:`, `rig.place`) and one hold per piece. The limit
  is in FeatureScript: `cxHoldLinesDrop` prints `joint:<arm>.pivot`, `at` from the arm's pivot and `dir` in the
  arm's plane, and only for the **last arm** (`cxRigRobot`, the place-tips block).
- `verdict` judges a concept with a `CX arch shooter` line by its arcs (`__main__.assess`), and anything else with
  joints by the capability table. Shooter pickups come out "not measured".

### 1. The exit primitive: what it prints

`cxExit(name, joint, at, dir, speed, lanes, pitch, poses, aim)`: `at` and `dir` are on the link that `joint` moves
(home frame, robot coordinates, as for `d.plates`). `lanes` exits lie side by side, `pitch` apart, square to `dir`
and to the joint axis. `speed` is the top exit speed (m/s). `poses` are where it releases. `aim` is optional, as
`{ joint, values }`: a joint swept through settings inside a pose, such as a hood plate or a roller box's angle.
It prints:
- `CX exit lane:<k> p:<x,y,z m> d:<dx,dy,dz> speed:<m/s> setting:<name>_<pose>` (field frame, as now), one line per
  lane and pose. With `aim`, one line per lane and aim value: `setting:<name>_<pose>@<v>` (`<v>` in the aim joint's
  unit). A setting that breaks a limit (height, extension, a link clash at that value) prints no exit, the rule the
  hood settings follow today (`cxRobotTail`: "a setting taller than the limit gets no exits").
- `CX hold arch:<name> joint:<joint> at_in dir length_in:0 ends:front speed poses kind:shot|place`: the same thing in
  the home frame, so the capability table and `verdict` see it as they see an arm's hold. `kind:shot` when
  `speed` is above a toss (the pack's speed cap applies). `kind:place` for an arm's tip.
- `CX arch exit name:<name> joint:<joint> lanes:<n> aim:<joint>|none`: the marker `verdict` keys on in place of
  `CX arch shooter` (both are read, so old recordings still judge the same).
- `CX arc` lines for the shown setting only (the drawn arcs `test_cx_mismatch` compares).

Python changes: `Rig.pose_of` strips `@<v>`. `reach.rig_points` takes the pose's values with the aim joint set to
`<v>`, and its cache key gains the value. That is all `reach` needs; `cx.parse` is unchanged.
A turret is a revolute joint about z. Until `reach` reads the turret from the joint, the exit prints the
`CX arch turret axis_in yaw_deg travel_deg` line when its chain contains a joint flagged `aim:"yaw"`.

### 2. Does `cxHold` per piece draw a V intake?

As data, yes: two `cxHold` entries with `piece:cone` and `piece:cube` at different `at` depths are two lines, and
`capability.held` and `pickup` measure each piece's reach on its own. In FeatureScript, no. Three things are missing:
- **Holds on any joint.** `cxHoldLinesDrop` must take `{ joint, origin }` in place of the arm spec. Then
  `d.holds = [cxHold(...) with joint]` works at the concept level: on an intake's `d.joints` pivot, or on a
  telescope that ends a chain with no arm after it (today its holds print from the last arm, which is the wrong
  link). `dir` becomes a full vector, not an angle in the arm's plane.
- **The V itself** is two angled `d.plates` on the intake's joint. It already draws, but nothing ties it to the
  holds. That's fine for a concept, but `docs/rig_concept_example.md` should show it.
- **Side tolerance.** `capability.pickup` moves the robot only along the approach (`STAND_STEPS_M`). A V's point
  is that it takes a piece off centre, so a hold should carry `mouth_in` (its capture width), and pickup should
  pass when the piece is within half of it to the side. Small, and geometry only.
The drawn pieces (`drawPiece` from the holds) need a check that two holds on one joint draw two pieces.

### 3. Moving over without breaking the tests

The 263 Python tests read recorded CX lines (`tests/concept/data/*_cx.txt`) and the lines `shot.lines()` writes.
None of them build FeatureScript. So the rule is: **the readers keep reading every line they read today, and no
recording is re-recorded over**. New recordings go in new files.
Steps, each its own session and branch, the tests green at the end of each:

1. **Exit and hold on any joint** (FeatureScript `cxExit`, generalised `cxHoldLinesDrop`, `d.exits`, `d.holds`;
   Python `pose_of`/`rig_points` for `@<v>`). Arm tips are printed through `cxExit` (same lines, so the rig
   recordings still match). Done: a bench case in `cxJointBench` and a synthetic test (a made-up exit on a
   made-up pivot, flown by `reach`). *Deletes:* the arm-only tip code in `cxRigRobot` (the `tips` block that
   prints `CX exit`) and the arm-only branch of `cxRigHolds`.
2. **Bought parts as rig blocks**: `cxIntake` returns joints + links + a hold at its mouth (like `cxElevator`);
   `cxHopper` returns fixed links, its `holds` count line and a hand-off connector; `cxFrame` is already shared.
   `cxRigConceptBuild` takes `d.intake` and `d.hopper`. Done: a rig concept with intake + hopper prints the same
   `hopper_capacity` and hand-off lines as the shooter template for the same keys. *Deletes:* nothing yet.
3. **Shooter recipes, not blocks**: FeatureScript helpers that return `{ joints, rollers, plates, exits }` for the
   rig. `cxRollerBox(name, parentJoint, pivot, deg, reach, wheelR, piece, lanes)` is a pivot joint + `cxRollerStack`
   + an exit `reach + 3 in` out, aimed by its own pivot. `cxHoodShooter(...)` is a flywheel roller (fixed or on a
   joint) + a hood plate on a revolute joint about the axle + an exit 3 in out and `0.4 piece + wheelR - 2 in` up,
   aimed by the hood joint. A turret is `cxJoint` about z under either one. The elevator shooter is `cxElevator`
   with a roller box on its carriage joint. Out the back is a roller box past 90 deg, or a hood shooter on a
   180 deg yaw. Done: a bench case each, and the shooter example (`docs/shooter_concept_example.md`) rebuilt as a
   rig, its `CX exit` lines within 0.01 in and 0.1 deg of the template's (old lines against new lines, our own
   example, no reference robot).
4. **`shot.py` on the recipe**: `exit_at` becomes one offset `(u, n)` from a pivot at an angle (hood: `(3, up)`;
   rollers: `(reach + 3, 0)`). The `kind` branches go, and the old names stay as thin wrappers until `test_shot.py`
   is moved over. The axle-height sweep is already an elevator's travel search: add `--on-elevator` to report
   the carriage heights (poses) as well as one fixed height. `keys()` prints rig keys (`d.exits`, `d.joints`)
   next to the old `cxConceptDefaults` keys for one release, then only rig keys. *Deletes:* the duplicate box
   geometry (`roller_corners`, `hood_top` re-implemented from the recipe's link boxes).
5. **`verdict` on exits**: judge every `kind:shot` exit by its arcs (`assess`) and everything else by the
   capability table, in one concept. Shooter pickups then get measured through the intake's hold. Done:
   `test_verdict` passes on the old recordings, plus a new synthetic rig shooter recording.
6. **`cxConcept` becomes a wrapper**: `cxShooterAsRig(d)` turns the old keys into a rig `d` and calls
   `cxRigConceptBuild`, so students' "Cortex concept" feature and pinned concepts keep their keys for one library
   version (pinned documents keep the old version anyway, `docs/pins.md`). Done: the shooter example's lines match
   step 3's. *Deletes (next library version):* `cxRobot`, `cxRobotTail`, `cxRobotConns`, `cxShooterAtPose`,
   `cxShooter`, `cxRollerShooter`, `cxShooterSpec`, `cxHoodSettings`, `hoodTop`, `rollerTop`, `cxShooterExits`,
   `cxShooterConn`, the `cxTurret*` path, the shooter keys of `cxConceptDefaults`/`robotInputs`, and verdict's
   `CX arch shooter` branch once no live concept prints it. That is roughly 700 lines of `archetypes.fs`. The
   item "split the elevator / arm rig path into its own Feature Studio" (above) no longer applies: the rig becomes
   the only path.

### Risks

- **Speed.** Aim values multiply the reach search's settings (poses × values), and the shooter search already
  takes about 15 min at a 52 in roof. Aim values are not poses: no sweeps run between them, only the envelope
  check, and `rig_points` caches per value.
- **Onshape rebuild time.** The rig sweeps every move between poses. A hood shooter's settings must not become
  poses, or the rebuild grows 9×.
- **FeatureScript has no local tests.** Every step needs the benches rebuilt in Onshape through the browser, and
  that's where the time goes. `fs_lint` catches only the known traps.
- **Kickoff is 2027-01-09.** Steps 1 to 3 are additive and safe. Steps 4 to 6 change what students type, so don't
  ship them in the week before kickoff.
- **Two ways to build one shooter** for a while (template and rig). The docs must say which one is current. The
  wrapper in step 6 keeps that short.
- **Turret.** `reach` aims a turret from `CX arch turret`. Reading it off a joint is a later change; step 3 keeps
  printing the line.
- **Not fixed by this:** rings counted as balls in the hopper (holds −1) and the other flow gaps in the exam
  write-up. Those are separate items.

Open questions for the user before step 1: keep the "Cortex concept" feature's inputs for students, or have every
concept written as a rig `d` map (step 6 assumes keep, for one version); the setting name `<exit>_<pose>@<v>`;
whether the hood shooter's hood should be a real joint (it is the aim joint above) or stay a list of settings.

## Open question

- Should the sweep checks see the drawn mechanism (it reaches up to ~3 in past the block's box)? Decide if the dry
  run or kickoff shows a clash the boxes missed.

## Season

- [ ] Give the programmers an AdvantageScope model of the chosen robot once its assembly has mates for what moves;
      again after each big change.
