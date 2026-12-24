# The old kickoff flow: rough robots in Onshape

**Not the flow any more** (2026-12-23): rough robots are drawn in SolidCraft, `kickoff.md`. Kept because the FeatureScript
library's keys and the `search`, `shooter`, `fly`, `capability` and `verdict` commands are explained here, until the lead
decides about the library (`plan.md`, D). Never put one of its rough blocks in a real design.

The flow from "the game is announced" to "the team picked a robot and detail starts". Kickoff is expected on
Saturday 2027-01-09. Each step names the file or command that does it; the reasons are in `docs/decisions.md`
("Block CAD", "Capabilities, not requirements", "No HTML comparison page"). Geometry only: nobody writes a list of
what the robot must do before ideas are tried.

## Before kickoff (week of 2027-01-02)

1. `uv sync --extra concept`, `uv run pytest`, `uv run ruff check .` are green on branch `main`.
2. `cortex.local.toml` exists with your team number and work document (copy `cortex.example.toml`), and your team
   has a pack in `teams/<number>/` (`docs/team_pack.md`). Chrome is signed in to Onshape (the pack's `workspace`) and the Claude in Chrome extension is on. `uv run python
   tools/fs_serve.py` runs in its own terminal.
3. **Cortex Library** (`37cb9ebabbd2a1ca1883ba26`, public; the pack's `library_version`) is at the version in `docs/pins.md` (L1.9). Make a new version
   only at a milestone: before kickoff, and at the start of detail.
4. Pick the models (`README.md`, "Which model"): Opus 5.6 to write a concept and for the real design, Sonnet for routine Onshape work, Haiku
   for read-only questions.

## Days 1 to 2: the game pack

A pack that already has its field STEP and manual starts at step 5; one that also has its markers (`field` lists
them) starts at step 6.

1. Copy a pack folder (start from `games/reefscape_2025/`, the fullest) to `games/<game>_2027/`; add it to
   `games/registry.yaml` and set `active:` to it.
2. Download the manual and the field STEP: `python -m cortex.concept fetch --game <id>` (**ask the lead first**:
   name, URL, size). Field STEPs and manuals are git-ignored.
3. Fill `game.yaml`, `rules.yaml` (perimeter, height, extension), `scoring.yaml`, `pieces/`, `field/field.yaml`.
   Every number is **cited** (page + verbatim quote), **estimated** (low / nominal / high + an assumption row in
   `assumptions.md`) or **measured** off the field CAD.
4. `python -m cortex.concept validate --all --quotes`: no number without a source.
5. `python -m cortex.concept field --game <id>`: field STEP to mesh. If the field CAD is not Z-up, say how its axes
   map in `field/field.yaml` first (`frame: cad_axes: [x, -z, y]` for a Y-up CAD), or every height is wrong. Then a
   marker for **every target and every pickup**: `fly`, `capability` and `drawn` read them. `python -m cortex.concept mark --game <id> NAME --use target --kind opening --piece P --seed x,y,z
   --entry x,y,z` (metres, field frame): the seed is a point in the open air of the opening at about rim height, the
   entry the way the piece goes in (`0,0,-1` for a hole you drop into); it measures the real one off the mesh and
   saves it in the pack's `field/markers.yaml` (commit it with the pack). `field` again checks them all.
   A `--kind point` marker (a floor spot, a shelf) is **the surface the piece sits on**, never the piece's centre:
   the tools put the centre one radius above it. Seed it where the whole piece rests (on a shelf, a little in from
   the lip), not at the edge.
6. `python -m cortex.concept brief --game <id>`: one screen of rules, pieces, scoring and markers. Read it with the
   students.
7. Make "Cortex - GAME year" in Onshape (Create > Document, in the team's workspace; each game has its own, the
   library holds no game; a test run is "Dry run GAME n"). Put its URL in `cortex.local.toml` as `work_document`,
   cut after the workspace id (`.../documents/<id>/w/<workspace id>`, no `/e/...`). It opens with an empty "Part
   Studio 1": rename it to the first concept's name rather than making another.
   Nothing to import by hand: each concept file's own `export import(...)` line pins the library version.

## Days 2 to 5: ideas, groups, rough robots

1. Students fill out the survey; about 30 ideas. Write them in `games/<id>/ideas.md`, numbered.
2. Group them (same mechanism family: elevator + claw, pivot arm, shooter + hopper...), in the same file: each group,
   its idea numbers, and the concept file it becomes. One concept per group.
3. **Brief first.** Per group, from a one-line pitch, Claude copies `docs/brief_template.md` to
   `games/<id>/briefs/<name>.md` (`<name>` = the concept file's name; make the folder if it isn't there;
   `docs/brief_example.md` is a filled one): what it understood (every piece's pickup and scoring, poses, frame, motors, COTS or
   custom) and numbered open questions, each with its default. It asks them in chat and waits for answers or
   "take the defaults". Questions that come up later go back into the brief and are asked, never guessed. **Stop and wait** when the
   answer changes what the robot does (what it picks up or scores, the mechanism, the team's rules); **keep going**
   on a size found by trying (a beam length, a pivot spot, travel), listing it as a question with what failed, and
   ask it in the report. Check a default against the library's (`cxRigDefaults()`, `cxConceptDefaults()`) and its
   words (`stages` below) before asking it.
   **A shooter's search**: `uv run python -m cortex.concept shooter --game <id> --target hub --height 22 --lanes 2`
   sweeps the axle height (every 2 in up to where the hood fits under `--height`, the lowest roof) and the hood
   angle (every 2 deg) and flies the outer lanes with `fly`'s own reach search: what it ranks is what `fly` will say.
   Each shot is a gravity arc (no air): it prints the best fixed hoods (of those going in from at least half the
   most distances, the flattest first, by the top of the highest arc it scores with, its `apex`; then the rest by
   most distances it goes in from and the widest run of speeds that go in, which is how much of the opening the arc
   has to spare; a lob 20 ft up flies long through air the search doesn't model), the best hood ranges
   (most distances) and the keys (`axleZ`, `hood`, `hoodMin`, `hoodMax`, `hoodStep`, `speed`: the arc's fastest plus
   20 % for air). `--kind rollers` sweeps a top and bottom roller box instead (the usual NOTE shooter): the axle is its
   pivot, the hood its angle from 20 to 160 deg (past 90 out the back), `--reach` its pivot to nip. No release needs more than the top exit speed, air margin in: `--speed-max` (ft/s), else the high
   end of the pack's `exit_speed_max` (none in the pack: 49 ft/s); the brief's `exit_speed_ft_s` is the same
   limit for `verdict` (left out: the same default), and `fly` uses the pack's (or 49 ft/s). Without a cap the search
   preferred steep hoods that need a very fast release (found by a blind exam). `--axle-x`, `--wheel` set the axle's place along the robot and the wheel. Lanes side by side shoot
   in parallel, aimed by their middle (as a driver aims).
   **Search the geometry before building** (an elevator, arm or telescope concept): `uv run python -m
   cortex.concept search --game <id> --targets reef_l2,reef_l3,reef_l4` (the capability table's column labels, or
   marker names; default every target of the main piece; add a pickup column to have its pose solved too, named
   `intake`; a floor pickup is driven at straight out from the field's centre unless `--approach` sets the way in). It sweeps chains of pieces in the robot's side plane, frame out, up to three moving joints: `P` an
   arm, `S-F` an elevator with a fixed effector, `S-P` an elevator with an arm, `P-P` an arm with a wrist, `P-S-F`
   and `P-S-P` a pivot with a telescope (and a fixed effector or a wrist), `S-P-P` an elevator with an arm and a
   wrist, `P-P-P` an arm with an elbow and a wrist (`--families S-P,P-S-P`, default all; `arm`, `elevator`,
   `elevator_arm` still work). It sweeps pivot places, link and tube lengths, travel, an elevator's tilt (15 deg back
   to 15 deg forward, every 5; `--tilts 20,25` or `--tilts -20,0` sweeps others, `--tilts 0` keeps it upright) and the way the piece is held, with the robot standing as close as the field lets its
   bumpers come. It keeps the geometries that reach every target with the piece's way in, stow under
   the starting height inside the perimeter, clear the bumpers by `bumperGap` and stay inside the extension limit,
   each shape's best few by the smallest margin (inches). The build sweeps every move with the joints together (it
   can't move one joint after another), so the search checks each move that way too (stow to each pose, each pose to
   the next and back): one that comes into the bumper gap, goes below the floor or past the extension limit warns
   `order the moves`, and such a geometry is listed after those that need no order. Across shapes it ranks the
   simplest that works first: shapes whose moves need no order, then the fewest moving joints with at least
   `MIN_MARGIN` (1 in) of margin, then margin; the richer shapes follow with what
   their extra joints add (`S-P-P ...: a wrist adds 2.6 in of margin`). Extra joints nearly always buy margin, so the
   brief's goals decide whether that margin is worth a motor, not the ranking. About a minute and a half with the
   field mesh, all shapes. For the first in the ranking (the best) it prints
   the keys to set over `cxRigDefaults()` (poses, the game's limits `startMax`, `extMax` and `heightMax` from its
   pack's `rules.yaml`, `targets`, `targetDeg`, stand, `elevator`, `arms` with `values`, a telescope as an elevator
   spec in `arms`, `pieceDeg`, `exitPoses`): copy them into the concept file below, then add
   the plates, rollers and hand-offs. **Draft it first**: `--draft` (about 3 s a shape) models each shape's best on this computer from the same
   keys, with no Onshape, and checks its moves link against link by the library's rules, which the search doesn't: a
   `WARNING` names the two links and the step. Don't build a shape whose draft warns; take the next in the ranking, or
   order its poses differently. The checks need nothing installed; with SolidCraft (a separate CAD app) each pose also gets a
   picture and a model in `.cache/draft/`. A draft doesn't check the held piece, the field or anything you add by hand:
   the Onshape build and `verdict` do. A shape with no result says which check stops it and by how much (`no size gets past the stand ... misses by 18.4 in`; a fixed
   effector against two ways in says a wrist would): write that into the brief, it is the answer to "why not a
   single arm". The search is geometry only: whether the piece settles is still `capability`'s, after the build.
   The search has no four-bar: an arm with a wrist (`P-P`) reaches what one would. When a result's wrist keeps
   about one angle to the world at every goal, its line says a parallelogram four-bar could replace the wrist motor;
   that is a detail choice (`cortex/calc/fourbar.py`, `docs/build_guide/four_bar.md`), drawn at the concept stage as
   the arm and wrist the keys give. Keep one concept outside the search's shapes (from pieces, or a rough custom block if they can't
   make it); the search does not cover it.
   Then Claude writes `featurescript/concepts/<name>.fs` with `cxConceptDefaults()` +
   `cxConceptBuild()` (frame, intake, hopper, shooter, turret: a shooter robot), or `cxRigDefaults()` +
   `cxRigConceptBuild()` for an elevator or arm robot (`cxElevator`, `cxArm`, poses named by the concept; the
   defaults' l2..l4 poses are an example). A mechanism the library has no recipe for is put together from pieces
   (pivots, slides, links, held points); a rough custom block only when they can't make it. A shooter concept starts from
   `docs/shooter_concept_example.md` and sets these over `cxConceptDefaults()`:

   | Key | What | Unit |
   |---|---|---|
   | `target` | the target marker's `position` from `field/markers.yaml` | `vector(x, y, z)`, plain metres |
   | `piece` | the piece's diameter (the pack's `pieces/`) | length |
   | `heightMax`, `extMax`, `preload` | the lowest roof at any pose and hood setting (the starting height, or a trench the robot drives under), extension past the frame, preload | length, length, count |
   | `standX`, `standY`, `heading` | where it shoots from, field frame: a rough place in the scoring zone (`fly` then says the range it scores from) | length, angle |
   | `lanes`, `hood`, `hoodMin`, `hoodMax`, `speed` | the shooter: pieces side by side, hood angles, the piece's exit speed | count, angle, m/s |
   | `hopperWall`, `axleZ`, `turret`, `stowDeg`, `intakeDeg` | hopper wall height, flywheel axle height, a `cxTurretSpec(...)` or none, intake angles | length, -, angle |
   | `wheelR`, `axleX` | flywheel radius (default 2 in), axle fore/aft from the frame centre (default -8 in) | length |
   | `hopperWidth`, `intakeReach`, `intakeRollerD`, `intakeWidth` | hopper width (default: frame less the floor motors), intake arm reach, roller diameter, width | length |
   | `shooter`, `rollerReach`, `pieceThick` | `"hood"` (a flywheel under a hood, default) or `"rollers"`: a top and bottom roller box pivoting at `axleX`, `axleZ`, its angle `hood` (past 90 deg it fires out the back), `wheelR` the rollers' radius, `rollerReach` pivot to nip (default 7 in), `pieceThick` what the rollers squeeze (a ring's thickness: it goes through flat); the shooter search's `--kind rollers` sizes it and prints them | string, length, length |
   | `hopperFull`, `hopperExtend` | the bin across the frame inside its rails with walls to `heightMax` (floor motor under it); how far the bin slides out with the intake (inside `extMax`; `rate` carries what it holds out) | bool, length |

   An elevator or arm concept starts from `docs/rig_concept_example.md` and sets these over `cxRigDefaults()` (robot frame, inches and degrees; build it with
   `cxRigConceptBuild(context, id, d, "<letter>: <one line>")`):

   | Key | What |
   |---|---|
   | `poses`, `shown` | the pose names the concept uses (pickups, places, stow); the one drawn, or `"all"` for every pose at once. Name the pickup pose `intake`: `capability` times moves from it (else from the first pose) |
   | `view` | `!definition.checks`: the feature's "Run the checks" box, **default true** (off: drawn only, no sweeps) |
   | `startMax`, `extMax`, `heightMax` | the game's limits, from its pack's `rules.yaml` (`starting_height_max`, `extension_max`, `height_max`, or `undefined` when it has none); the search's keys print them. **Set them**: FeatureScript can't read the rules, `cxRigDefaults()` has the library's 42 / 18 in (REEFSCAPE's), and `verdict` refuses a concept whose start height is not the game's |
   | `standX`, `standY`, `heading` | where it stands to place, field frame (the target marker's stand) |
   | `targets`, `targetDeg` | per place pose: where the piece should be (robot frame) and its angle (0 level, 90 straight down) |
   | `targetTol`, `targetDegTol` | how far off counts as there (3 in, `PIECE_DEG_TOL`) |
   | `dropTol` | per pose, deg: a piece let go off-angle that gravity settles onto the target (shot high, dropped on). Widens that pose's angle check and prints `tilt_max_deg` on its hold, which `capability` flies with. ESTIMATED: prototype it |
   | `elevator` | `cxElevatorSpec(...)`: `base`, `travel`, `stages`, `ratio`, `values` (pose to inches); `undefined` for none. `stages` counts the fixed mast's moving parts with the carriage: `stages: 2` is a fixed mast, one moving stage and the carriage (the Elevator Bench); two moving stages is `stages: 3`. Travel is capped by the tubes: at 42 in start height (tubes about 37 in) it is about 45 in before `carriage_room_in` warns, so the highest place pose sizes the elevator |
   | `arms` | `cxArmSpec(name, parent, parentJoint, pivot)` each, the last one holding the piece: `length`, `range` (every pose value must sit inside it: `cxArmSpec` defaults to -60..120, `cxRigDefaults()`' arm to -60..140), `values` (pose to deg: 0 forward, 90 up), effector box `effLen`/`effW`/`effH`, `lb`/`effLb`, `kind`/`ratio` |
   | `pieceDeg`, `exitPoses` | on the last arm: the piece's way out, turned from the beam, and the place poses. They make its holds, one per way the piece leaves (`holds` to set them by hand). **Required**: `cxRigDefaults()`' claw has none, and with no holds `capability` reaches nothing. A long piece has two ends: when the beam points up, the hold flips the piece 180 deg (beam 71.7 deg with `pieceDeg` 18.3 puts it straight down) |
   | `plates` | sheet parts a laser cuts, at any angle: `[{ "name", "joint" ("robot", or the joint it rides: "elevator.lift", "arm.pivot"), "origin", "xDir", "normal" (unit), "outline" ([[x, y], ...] in, in the plate's plane), "thick" (in), "material" ("polycarb", "aluminum", "plywood"), "lb" (leave out: from its area) }]`. Funnel floors and walls, side plates, cradles. Each prints a `plate` line with its flat size. No holes or bends at concept |
   | `rollers` | `[{ "name", "joint", "a", "b" (the axle's ends), "dia" (in), "lb" }]`. `cxRollerStack(name, joint, origin, fwd, up, width, [[x, z, dia], ...], margin, thick, material)` gives two side plates round a set of rollers, so a grabber reads as one connected part: `.plates` and `.rollers` |
   | `joints` | a concept's own joints, for an intake that deploys: `[cxIntakeJoint("pivot" or "slide", origin, { pose : deg or in })]` gives `intake.pivot` (about the robot's y, + lifts the front up) or `intake.slide` (+ out the front); name it as the `joint` of the intake's plates and rollers. Stow it inside the frame at every pose but the pickup, or the robot can't get close to a target and sticks out at the start (a reference run: 5 in short of the reef, 9.75 in out, until the intake stowed) |
   | `extras` | rough boxes, upright only: `[{ "name", "joint", "c1", "c2" (corners at home), "lb" }]`, for a block not yet thought about |
   | `startPose` | the pose it starts the match in, where the start height and overhang are checked (default "stow", else the first pose) |
   | `placeSpeed`, `releaseGap` | on the last arm: how fast the piece leaves (m/s) and how far short of the target it lets go. A piece let go high falls and speeds up: the reach table says so when it arrives too fast |
   | `handoffs` | the piece path: `[{ "name", "from" : { "joint", "p", "z" }, "to" : {...}, "pose", "gap" (length), "deg" }]`, one per hand-over (pickup to funnel, funnel to effector) at the pose it happens. `p` is where the piece leaves or enters, `z` the way it moves. Prints `handoff <name> pose:<pose> ... OK` or `WARNING` |
   | `drawn` | `d.drawn = DRAWN;`, added once `drawn` has written its `DRAWN` block into the file (before that, leave it out) |

   The Pose enum's default is the first pose (one pose at a time reads clearly); its last entry is "All poses"
   (every pose at once, for a comparison shot). After the first build, give the Part Studio a Pose configuration
   (`docs/playbook.md`, "A Pose configuration"): the Configurations box at its top left then flips the poses.

   Then it pushes it
   (`cx.push`, a real ctrl+s, `cx.pushed`, `cx.run`: `docs/playbook.md`, "One round"), and builds a Part Studio with
   a Pose dropdown. About 15 minutes each (`README.md`, "Try it"). New tabs only; never edit another concept's.
   A trap worth knowing: reaching a high place pose clear of the bumper wants the pivot forward, and the start
   overhang wants it back; a longer beam usually fixes both. The search finds that before the first push; after a
   build, `capability`'s "the robot or the field is in the way" says how far short it is (`it clears 20 in further
   back, so it is 20 in short`): lengthen the beam or move the pivot by that much.
   **One Part Studio per concept**, named after its concept ("A lift + arm", "B long arm"); its Feature Studio is
   "A lift + arm code". A re-run is a push and a commit: the same Part Studio rebuilds (reload the page if its
   feature still shows the old one). Don't make a studio per run; delete any you made.
4. Record its CX lines: `cx.run` posts them to `.cache/cx/latest.txt` (with a Pose configuration it can hold one
   set per configuration: keep only the set of the configuration shown); copy that to
   `tests/concept/data/<name>_cx.txt`. An elevator or arm concept ticks "Run the checks" first (without it the moves
   aren't swept); a shooter concept always runs every check. Read the lines yourself too: `back_past_frame_in` is how
   far a mechanism sticks out of the frame at that pose, and `check hopper holds:N` compares with the preload only, so
   check the game's limit on pieces controlled by hand.
5. Compare, all from the CX files (`--file tests/concept/data/<name>_cx.txt`). Nothing is ranked or passed.
   - Shooter concepts: `fly --game <id> --target <marker> --file ...` says whether it scores, the range of distances
     it goes in from as a gravity arc, and the exit speed to plan at its best distance and for its farthest (the arc's plus 20 % for air).
   - Elevator and arm concepts: `capability --game <id> tests/concept/data/a_cx.txt "tests/concept/data/b_cx.txt=Label"
     ...`: what each can do, per target and pickup, front and back ("-": not reached). Then `drawn --game <id>
     a_cx.txt=concept.fs` writes the reached targets into the concept so Onshape draws them. Both read arm and
     elevator holds only: for a shooter concept every cell is "-".
     `capability` takes about 2 minutes for three concepts: run it in the background.

## By day 7: compare and pick

- The team compares in Onshape: the Pose dropdown per concept (Stow, Intake, scoring poses, All), plus the
  `fly` results (shooters) or the `capability` table (arms and elevators) read aloud by Claude. No HTML page.
- If the poses are not enough: export the front-runners to simulation software and test there before the final CAD.
  The first step is FRCShaper's AdvantageScope export of a concept rigged as an assembly (`docs/capabilities.md`).
- The team picks one. Record it in `docs/decisions.md` with its concept file and Onshape link.
- **The prototype list**, the same day: every ESTIMATED row in the pack's `assumptions.md` the chosen concept leans
  on (its last column says how to measure it), plus each "to prototype" warning on the concept's `CX` lines
  (squeeze, grip, hood gap). Laser and print the prototypes; they run while detail starts.

## Week 1 onward: prototype numbers come back

- A measured number replaces its estimate where it lives: the pack's row turns **measured** (value, date, how)
  and `validate` stays green; a number only the detail uses goes in that `.fs` as a constant with a comment naming
  the test.
- Re-run the chosen concept with the measured numbers (its `CX` lines, `capability`). If a result changes what
  the robot can do, tell the lead before detail goes further.
- A result that surprises the CAD becomes a case in `featurescript/test_bench.fs`.

## Weeks 2 to 4: detail the chosen robot

- Start a new document for the robot; import the library at a new version (made at this milestone).
- Per subsystem, from the concept's numbers: our FeatureScript makes the custom parts and checks, `cxMotor`,
  `cxFasteners`, `cxBelt` and the placer do the hardware (`docs/capabilities.md` says which tool does each job);
  FRCShaper does belts, mates for what moves, and joining subsystems.
- `docs/mechanism_checklist.md` once per finished mechanism. Every surprise becomes a case in
  `featurescript/test_bench.fs` with its expected `CX` line.

## Ground rules that bite at kickoff

- The browser only: REST only through the page's sign-in (free), never API keys or OAuth.
- Downloads need the lead's OK (name, source, size).
- Chrome in front while Claude drives it, or screenshots time out.
- Never give Claude a password; sign back in yourself.
- Don't edit documents other sessions are using; make a new Part Studio instead.
