# Decisions and where things stand

Decisions made with the user in the old Axon project (2026-12-02 to 12-05) that still hold. Read
before designing anything.

## Design principles

- **The standard chassis is the plain frame**: all four rails at one height, the bumper the same
  height all round. 26 x 26 in is this season's default, not a rule: build blocks so they work at
  more than one frame size. (2026-12-03)
- **Build from common FRC mechanisms** (roller intake, flywheel, arm or pivot, elevator, belt or
  gear stage), not from one robot's odd features. low_shooter (below) is an unusual design: its
  raised front and pivoting hooded shooter must not shape reusable code; a raised front is an
  option at most. (2026-12-03)
- **No game-piece behaviour gates.** Never build a check that predicts how a piece behaves (grip,
  carry, stall, squeeze) and never let one block a design: a false "won't work" costs more than it
  saves; prototypes settle behaviour. Piece checks are plain geometry the designer states (fits
  through an opening, hand-off points line up) and are **warnings**. Squeeze and grip numbers are
  "to prototype" items.
- **Conventions** (the team's build mentor wants them): folders, Part Studio / Assembly structure,
  part names, material 6061-T6, part numbers `5712-<season>-<subsystem>-<nn>` (mirror-identical
  parts share one), description = stock and process.
- **Gains in Phoenix 6 units first** (per rotor and per mechanism rotation), SI second. Sanity
  check: a Kraken's rotor kV is about 0.12 V/(rot/s). `cortex.calc` results expose `.phoenix`.
- **Gaps sized to stock**: every standoff, spacer stack and belt plane at a length WCP sells.
- **Work for speed and cost**: phases in fresh sessions, read results as text, FeatureScript
  first. The first intake in Onshape took 65 min but 864 tool calls and 352 images and hit the
  5-hour usage limit (2026-12-04).

## Block CAD (2026-12-05 to 12-07)

The plans and phase write-ups of this period were removed on 2026-12-07 (branch `lean`; they are in git
history on `phase-c`). What was decided and measured:

- **Block CAD stays: it's how ideas get compared.** A concept is a short FeatureScript that calls blocks
  (`featurescript/archetypes/archetypes.fs`), and every rebuild prints `CX` lines. The blocks answer
  architecture questions before anyone CADs:
  - the shot: flight with drag at every hood setting, with a search for the stands that score robustly;
  - the intake's sweep past the bumper;
  - hand-off points lining up;
  - height at each pose, extension, the TRENCH;
  - cycle rate on the Kraken curves, mass and centre of mass.
  One sentence to a verdict took 51 tool calls and 8 minutes (2026-12-06).
- **Our own blocks, not KrayonCAD** (2026-12-05). KrayonCAD (FRCDesign) is Assemblies only, and its Part
  Studios are in a document we can't open, so FeatureScript can't import or measure it. It has no piece
  entry/exit connectors, no mass, no motors. Students can still use it for a quick look; it is never the
  concept of record. Revisit if its Part Studios are ever published. Pin in `docs/pins.md`.
- **No contract between blocks and detail** (2026-12-07). A detailed subsystem no longer has to keep its
  block's connectors, and the robot isn't rebuilt block by block. The chosen concept's numbers (positions,
  sizes, ratios, its `CX` lines) are the detail's starting point; after that the detail's own checks rule.
  The staged robot (`robot_detail.fs`), the build hooks and the generic block were removed. The detailed
  intake (`intake_otb.fs`) and shooter (`shooter_detail.fs`) stay as worked examples.
- **What detail costs**, measured: a detailed intake about 110 tool calls and 55 minutes; the frame about
  35; the shooter about 85 plus fixes. The first hand-built intake took 864 calls (2026-12-04). A whole
  robot is about a day; that's why ideas are compared as blocks.
- **Squeeze and grip stay "to prototype"** (design principles, above). A hood-squeeze fix to the shooter
  block was reverted on 2026-12-07; the shooter detail's squeeze line is a warning only.
- **Bin width leaves room for side drives** (2026-12-07): wall plate, 1 in belt gap, motor plate and an
  X60 each side (`SIDE_DRIVE`): 17.3 in on a 26 in frame. Found by the shooter and hopper detail.
- **The replay comes back kinematic, not physics** (2026-12-07). Cerebellum's replay was kinematic: joints
  pose to pose, pieces on their computed flights, clearance checks on the way. MuJoCo only ran in two
  throwaway spikes, and contact physics predicts how a piece behaves, which the principles keep out of the
  checks. Cortex ports the kinematic replay on `CX joint` lines (`docs/plan.md`, phase 3).
- **Elevator and arm blocks on one joint helper** (2026-12-07): `cxElevator` (GreyT cascade by default),
  `cxArm` (on the frame, a carriage or another arm's tip); checks in `docs/plan.md`, phase 2.
- **Turret, spindexer and cross hopper blocks are deleted** (2026-12-07, the lead): each tied the turret or
  the hopper to one design. The turret returns as a yaw joint under the shooter; hoppers are described per
  game at kickoff. They stay in git and in library version C0.3.
- **"Cortex Library"** (Onshape `8fa6f01de0a747cbdbdb4ad9`) holds the shared Feature Studios at versions
  C0.1 to C0.4. Decided 2026-12-07: lean is pushed over it and the stale elements deleted; inside the library,
  studios import each other **by workspace** (each commit had rewritten the others' versioned imports); the
  library is versioned at milestones only, and concept and robot documents pin those.
- **Phase 1 done: library C0.4 "lean"** (2026-12-07). Lean's six Feature Studios pushed; the staged robot, the
  C0.4 with every `CX` line as recorded except the three the side-drive bin width moves (hopper bin 17.3 in,
  version: an import without one doesn't parse, so the element-only path keeps the workspace microversion
  and Onshape moves it on commit. Cost: about 75 tool calls and 35 minutes of work, plus two waits for the
  lead's answers on what to delete.
- **Phase 2 done: joints, elevator and arm blocks, the turret back** (2026-12-07). The `CX joint` / `CX link` format
  is fixed in `docs/plan.md` (committed first, for phase 3): joints in chain order, home = every value 0, product of
  exponentials, followers by table (cascade and continuous rigging), boxes in the joint's frame. `archetypes.fs`:
  the joint helper (`cxJoint`, `cxFollower`, rigs, sweeps in 2.5 deg / 0.5 in steps), `cxElevator` (GreyT cascade by
  default), `cxArm` (on the frame, a carriage or an arm's tip), `cxRigRobot` / `cxRigConceptBuild` (poses are a list
  of names; the CxPose concepts are unchanged), the turret as a yaw joint under the shooter (`d.turret`). Joint bench
  21/21 with hand-worked answers; the archetype bench's lines unchanged (26/26); `concepts/reef_elevator_arm.fs`
  rebuilds in the library's workspace with every check at every pose and no warning, its tips on the REEFSCAPE
  branches within 0.01 in. The elevator's move time (no controller, 80 A stator) is within 5 % of ReCalc's
  closed-loop simulation (0.328 against 0.346 s, a test). The page helper now posts the notices raw: it blanked the
  `=` of `value:stow=0`. **Not calibrated**: no real robot was downloaded (it needs the lead's OK). ESTIMATED and to
  calibrate: the elevator's stage, carriage and base masses, tube length, 6 in minimum overlap; the arm's and wrist's
  masses, lengths, ratios (SS 20:1 x 12T:36T, 24:1); the 2x margins; the turret's 3 lb and 100:1. Cost: about 70 tool
  calls and 75 minutes, 6 Onshape rounds (one parse error: `==` binds tighter than `~`).
- **Sweep checks in FeatureScript, not Python** (2026-12-07, the lead). The joint helper sweeps every move
  (consecutive poses and back to the first, at most 24 steps) and prints one `CX sweep` line per move: joints in
  range, least link-to-link clearance (parent/child and an elevator's own nested parts skipped), clearance to the
  frame, bumpers and floor, height and extension; warnings only (format in `docs/plan.md`). Phase 3 shrinks to an
  optional HTML replay; no Cerebellum clearance port. Joint bench 26/26; the reef concept: 5 moves, no warning, its
  least link gap 1.85 in (arm beam to the elevator's motors, stow to intake). Rebuild after a library commit, timed
  from opening the studio to its lines: Joint Bench about 14 s, Reef Concept about 16 s (wall clock, Onshape's
  sync included). Cost: about 35 tool calls, 4 Onshape rounds.
  cascade, 2 X60 at 7.75:1) and a claw on its carriage, no wrist; measured from its public STEP (downloaded with the
  through a ramp), so none was modelled: the lead's call whether to add one. Rebuilds with no warning, tips on the
  targets within 0.001 in; the bench fixture keeps the phase 2 rig (`cxRigFixture`). Re-run the same day: the
- **No floor intake on the reef concept** (2026-12-08, the lead): it is a test of the mechanism blocks, not a robot
  that has to play REEFSCAPE. A floor intake, when a game needs one, is an arm block mounted low.
- **Phase 3 dropped** (2026-12-08, the lead): the sweep checks are in the FeatureScript and `fly` already does the
  field; an HTML replay would only show, and Onshape's assembly (Animate, saved positions) is enough for that.
  Checking that `fly` / `rate` / `report` read the `CX joint` / `CX link` / `CX sweep` lines moved into phase 4,
  which starts now (2026-12-08) instead of Jan 4.
- **Phase 4: the REEFSCAPE dry run** (2026-12-08). Step 1, the Python reads the joint lines: `cortex/concept/rig.py`
  puts the chain back together from `CX joint` / `CX link` (product of exponentials, followers), reads `CX sweep` and
  `CX move`, and times each joint again from its `CX motor` line with `cortex.calc` (ReCalc's linear and arm
  simulations: within 25 % of the block's bang-bang `CX move` on each move's slowest joint). `fly` judges a placing
  robot's stand on its link boxes at the setting's pose (the one `CX footprint` box held the whole robot at L4, arm
  down to the floor, so every stand "touched" the reef); bumpers may touch the field and a claw may touch the peg it
  places on. `rate`: a placing robot's release is its joints' move from `intake` to the pose and back plus the pack's
  `<words>_place_time`; a test's pickup takes the pack's `pickup_time_<word>` (the station's). The report page has
  Joints columns (sweeps OK, least link gap, slowest move) and a section per joint robot: every move's sweep and gap,
  its time on the motor lines beside the block's, each joint's longest move, each placing tip's reach to the tests.
  "FUEL" on the page is now the piece's name. The `reefscape_2025` pack already had what `fly` and `rate` need (the
  branch and trough targets, the station pickups, the four tests, place and pickup times): nothing added. No concept
  has an L1 pose, so every test l1 says "cannot".
- **Surprise: the reef concept never put a coral on a branch** (phase 4). Its exits carried the claw's direction,
  not the coral's, and `fly` found nothing lined up. The arm now takes `pieceDeg` (the held piece's axis, turned from
  the beam) and prints `axis:` on its exits; the exit point is the piece's leading end, so `fly` starts its centre
  half a piece back and stands the robot on that end; `CX check place` prints the piece's angle against
  `targetDeg` (`targetDegTol`, ESTIMATED). Bench case `place_piece_axis` (joint bench 27/27, every other line as
  recorded). Python: `tests/concept/test_rig.py`. Not in `featurescript/test_bench.fs`: that file still holds
  another session's uncommitted changes.
- **Phase 4 verdicts** (2026-12-08; the lead approved the pitches; built in Cortex Library's workspace as new tabs, no
  edits to existing ones, no version: "Archetypes P4" `4b19158b30fe7768cc6613e0` holds this branch's archetypes,
  page `report --game reefscape_2025 --target red_reef_f1_a_l4` on the three.
    cycle from the station 5.7 / 5.9 / 6.1 s (L2 / L3 / L4); slowest move 0.37 s (the lift, L4 to stow). One fixed
    coral angle (26.25 deg off the claw) is 8 deg off both branch slopes: inside the coral's 11.2 deg slack, but
    that is all the margin there is. Prototype the coral's angle in the claw first.
  - **B, 3-stage continuous elevator, shoulder and wrist: the best placer, the slowest lift.** Places on every
    branch exactly on its slope (the wrist sets the angle); no warning; least gap 1.76 in (carriage to the wrist's
    effector, intake to L2); 81 in tall at L4. Continuous rigging on 62 in of travel makes the lift 0.66 s, so
    L4 cycles in 6.7 s against A's 6.1; L2 is 0.2 s quicker than A. Worth it only if the claw's 8 deg proves too
    tight; a cascade lift would recover the time.
    day: C scores L2 to L4, see "C's rejection was the check's fault" below). The longest arm
    that stows inside 42 in and the frame (36 in, 38 in up at the back) reaches every branch, but two joints can't
    also set the coral's angle: 11 to 12 deg off on each, so it scores only L3. Its shoulder motor sticks 1.35 in out
    joint on an arm, which the blocks don't have (`cxElevator` mounts on the robot only).
  - **Cost**: about 105 tool calls and 40 minutes from the first read to the page (step 1, the Python: about 55
    calls and 25 minutes; step 2, three concepts from approval to verdicts: about 50 calls and 15 minutes, 4
    Onshape rounds, one tab-rename race to fix by hand). The goal was a verdict per concept in a day.
  - **C's rejection was the check's fault (2026-12-08).** The peg rule took atan(2 slack / length), 11.2 deg for
    CORAL, as the angle a piece must arrive within; that is how far a coral *seated* on a branch can lean. Now the
    peg's tip must enter the leaning bore's opening (bore/2 x cos tilt) and the lean must be within 25 deg
    (`PEG_TILT_MAX_DEG`, ESTIMATED, the arrival limit: no trial yet); the FeatureScript's place check uses the same
    25 (`PIECE_DEG_TOL`). Re-flown, C scores L2, L3 and L4; A and B are unchanged.
  - **The telescope (2026-12-08):** a `cxElevator` spec with `parentJoint` set to an arm's joint, put in the rig
    robot's `arms` after that arm. Its base and tilt are home-frame (tilt 90 lies along an arm at 0); its hold takes
    the whole load ("along:worst"); what rides out on it counts in the arm's torque and swing time where it is.
    `rig.py` times an arm with a slide on it at the slide's farther end ("its slide out"). Bench: `tele_joint`,
    `tele_place`, `tele_arm_torque`, `place_tol_arrival`, `tele_rig` (a whole rig robot; its lines are
    `tests/concept/data/telescope_rig_cx.txt`), 32/32 in "Joint Bench P5b". Known gap: Python times that robot's
    swing up 0.38 s against Onshape's 0.45 s, and back down 0.28 s against 0.41 s (about 10% on the reef concept).
    Cost: about 120 tool calls; two compile errors in the bench cases hid the new studio from the features menu,
    so the bench silently ran the old studio's copy until its notices were read.
    telescoping stage and a wrist, L2 to L4, loading from the coral station"), no real robot looked at.
    cascade along it (32 in tubes, 72 in travel, 2 X60 7:1); a 12 in wrist on the carriage (X44 30:1), coral along
    the effector. The wrist sets the coral's angle, so every place is on its slope (35 / 35 / 90 deg, tips within
    0.0004 in) and the station pose too. Stows 40.9 in tall inside the frame; 89 in tall at L4. Built first time
    with no warning (least gap 0.59 in, arm rails to the wrist beam). Cycles from the station 5.3 / 5.5 / 6.2 s
    (L2 / L3 / L4): quickest on L2 and L3 of the four, 0.1 s behind A on L4 (the 72 in stroke, 0.40 s each way).
    Gap found: a telescope's base rails and lift motors ride on the arm's joint but are not in the arm's torque
    (only slide-carried links and the arm's own beam are): E puts the rails' 4 lb in the arm's beam instead.
    Cost: about 45 tool calls, 15 minutes, 1 Onshape iteration (plus one tab-rename race fixed by hand).
  - **C, corrected verdict (2026-12-08): keep as the fast, light option.** Under the arrival rule it scores L2, L3
    and L4 robustly at 5.4 / 5.6 / 6.0 s from the station, tied with D for the quickest L4 of A to E; 66 lb. What still counts
    against it: the shoulder's motor sticks 1.35 in out the back stowed (its 38 in tower: no telescope, so the pivot
    sits high), and its coral is 11 to 12 deg off each branch, inside the 25 deg now allowed but untried.
    short), 8.5 in out of the frame stowed and about 0.3 in of overlap between the wrist's box and the inner stage
    as it stands; the reach search scores them from 1 to 3 in closer: L2 robust, L3 clean only, L4 robust; cycles
    5.6 / 5.5 / 6.0 s. Back placing (the coral's other end, pass-through) has poses but no check: the block has one
    tip.
    E's the blind session's; masses and the CX checks are our blocks' estimates for both.

    |---|---|---|
    | Shoulder pivot | 10.25 behind, 13.25 up | 8.5 behind, 11 up |
    | Shoulder swing used | 0 (stow) to 107 deg; scores at 38 to 70.5 forward, 100 to 107 back | 60 to 72.3 deg, forward only |
    | Shoulder drive | 3 X60, 120.8:1 | 2 X60, 100:1 |
    | Telescope | 2-stage cascade, 0 to 40.5 in, 30 in tubes (ESTIMATED) | 3-stage cascade, 0 to 72 in, 32 in tubes |
    | Wrist pivot, retracted | 26.4 along the arm, 5.4 below | 6 along, 2.5 below |
    | Wrist | 1 motor, 55.7:1, 225 deg | X44, 30:1, 190 deg |
    | Coral off the branch (L2 / L3 / L4) | 11 / 6 / 20.5 deg | 0 / 0 / 0 |
    | Tip at the peg | ejects from 3.8 to 5.2 in short | on it (0.0004 in) |
    | Stand | L2 tip 23.9 in ahead of its centre (6 in off the REEF base) | bumper on the REEF base |
    | Height at L4 | 78.6 (84.2 at L4 back) | 89.1 |
    | Stowed | 17.1 tall (8.5 out of the frame in our fit) | 40.9 tall, inside |
    | Arm hold margin / slide hold margin | 12.9 / 18.7 | 8.6 / 6.7 |
    | Scores (our tools) | L2, L4 robust from 1 to 3 in closer; L3 clean only | L2, L3, L4 robust |
    | Cycle from the station (L2 / L3 / L4) | 5.6 / 5.5 / 6.0 s | 5.3 / 5.5 / 6.2 s |
    | Also does | L2 to L4 back, L1, ground coral, algae (REEF, ground, NET, PROCESSOR), climbs on the arm | nothing else |

    **Why E diverged:** it was asked for coral on L2 to L4 from the station and nothing else, and our checks reward
    exactly that: the tip on the peg within 3 in and the coral within 25 deg, bumper on the REEF, cycles from the
    station. Nothing in the pitch or the tools scores placing over the back (no turn saved), a ground intake, algae,
    long, near-vertical stroke with the shoulder as a tilt and the wrist setting the angle exactly. The pivot came out
    the 42 in start height, which made E take 3 stages to stow its 72 in stroke.
    **Which scores better here:** E, robustly on every branch and quicker on L2; D is 0.2 s quicker on L4 (its 40.5
    in stroke). That says more about our tools than the robots: they don't model letting go of a coral short of the
    intake's exit speed, back placing (a second tip), and tests for algae and a ground intake. Rate's bang-bang moves
    against our 0.30.
  - **Fixed from E's gap:** the arm's torque and swing time now count what is fixed on the arm's own joint but is not
    the arm's own part (a telescope's base rails, its lift motors): `ridesOnArm`, bench case `tele_base_on_arm`
    (33/33, `tests/concept/data/joint_bench_p5_cx.txt`). E's recorded lines predate it (E put the rails' 4 lb in its
    beam, so its numbers barely move). The Python rig already counted them.
  - **Cost of D and the comparison:** about 75 tool calls, 1 Onshape iteration for D, 1 for the bench (one more
    tab-rename race, fixed by hand).

  target, front or back, stow height, motion times, cycle, weight), with no pass, fail or ranking. A requirements list
  they are tried. The team reads the table and decides. Plan: `docs/plan.md`, "Phase 4b".
- **Phase 4b part 1: the capability table** (2026-12-08). `python -m cortex.concept capability --game G FILE=Label...`
  (`cortex/concept/capability.py`) prints, per concept, what it can do: a column per target and pickup the pack's
  markers name (grouped across faces and alliances), each from the robot's front and back, then stow height, the
  slowest move, a cycle per pack test, weight. Nothing passes, fails or ranks. The checks:
  - *Back placing*: what the last arm holds is a `CX hold` line (Archetypes P6, `cxHold`): where, which way it
    leaves, its length, whether it passes through (`ends:both`), its exit speed, its poses. Each pose's piece goes to
    the reach search by its leading end and, passing through, by its other end; the side is where that end is.
    Records from before (A to C, E) have their holds read back off their `CX exit` lines with an `axis:`.
  - *Releasing short*: the reach search flies the piece from wherever it is let go at up to the hold's exit speed
    (`reach.search(top=)`), and the cell says how far short. In the FeatureScript, `releaseGap` on the arm judges
    the target against the piece's path up to that far ahead of the tip (`cxReleaseOff`): D's place checks went
    from 3.8 / 5.2 / 4.6 in off (warnings) to passing 2.7 / 2.7 / 0.9 in from the target after 2.6 / 4.4 / 4.6 in.
  - *Pickups*: the end a piece comes in by, with the whole robot (bumpers too) clear of the field: an opening's
    piece falls into it (no more than 10 in below the opening or out from it, `PICKUP_DROP_M`, ESTIMATED); a floor
    or seated piece is reached within 3 in (`PICKUP_TOL_M`, ESTIMATED). New pack markers `reef_algae_high_pos_x` /
    `reef_algae_low_pos_x`: the field CAD's staged ALGAE (GE-25501) on the red REEF, with a `centre` (a seated
    piece: the marker check takes its radius instead of an approach). No marker for ALGAE on a CORAL mark yet.
  - *Acceleration limits*: `accel:` / `vel:` on `CX joint` (the arm and elevator specs' `accel`, `vel`), else the
    takes the longer of the motor's time and the trapezoid's. `fly` and `rate` keep the motor-only times; the
    table's cycles use the profiles.
    ArmPoseConstants.java, read in the browser) and its caps; new tabs "Archetypes P6" (bench "Joint Bench P6",
    E keep their records.
  - **What the table says** (REEFSCAPE): D does L2 to L4 front (L3 clean only) and back (by the coral's other end),
    the PROCESSOR, the NET (from 28 in out), ground coral, algae off the REEF from the front, and station loading.
    A, B, C and E do only L2 to L4 from the front, loading from the station. Cycles under the profiles: D 6.0 / 5.9 / 6.5 s
    (L2 / L3 / L4), E 6.6 / 6.6 / 7.3, A 7.4 / 7.4 / 6.9, B 6.7 / 6.7 / 7.0, C 6.2 / 6.4 / 7.3. Nobody does L1: no
  - Found on the way: A, B and C reach the station's chute only at their L2 pose, not at their `intake` pose (15 in
    or more off it); D's ground-coral and PROCESSOR poses put the wrist's 8 x 6 in box (an estimate) 0.6 and 0.15
    in into the bumper; D misses algae from the back (by 2 and 16 in): the algae's place in its intake is an estimate.
  - Cost: about 90 tool calls and 40 minutes (09:25 to 10:05): 2 Onshape rounds (the bench, D) and one tab-rename
    race fixed by hand. CLAUDE.md's command list doesn't name `capability` yet (left for the lead).
- **Phase 4b part 2: the kickoff page** (2026-12-08). `python -m cortex.concept kickoff --game G FILE=Label...`
  (`cortex/concept/kickoff.py`) writes `.cache/report/<game>_kickoff.html`, one file with no script, server or
  download (about 200 KB for five concepts; about 2.5 min, nearly all of it part 1's table and cycles; `--no-cycles`).
  - *The table*: a row per thing the game lets a robot do, grouped by piece, a column per concept; a cell is a mark
    (filled: works with aiming error; hollow: exact aim only) with front / back, the pose, how far short it lets go
    and the move from its pickup pose. A "can't" is a grey dash; no colour says better or worse. Then stowed height,
    weight, slowest move and each pack test's cycle.
  - *A card per concept*: a side view per pose (stow, the pickups, the scoring poses, the rest) from the `CX link`
    boxes through the rig, the piece it holds, the floor and the frame perimeter; where the pose does something, the
    field mesh is cut by the robot's mid-plane where part 1's search stood it (joined into polylines, simplified to
    0.3 in) and the target drawn in orange. A bar per test's cycle: drive, pick up, move, place, the pack's pickup and
    place times hatched as estimates (`budget.cycle` now returns its `placing` split). Stowed height, weight, slowest
    move, a sentence of what it does, and its Onshape tab (a `CX onshape url:` line, else `docs/pins.md`'s row).
  - The game's words are data: `words:` in the pack's `game.yaml` (a column or piece left out is upper-cased).
  - Found on the way: D's PROCESSOR "from the back" is an ALGAE thrown 39 in from its `algae_l2b` pose (exact aim
    only); A's `intake` pose does nothing (its station pickup is at `l2`, as part 1 found). Both shown as measured.
  - Cost: about 60 tool calls and 75 minutes, including a usage-limit pause; no Onshape round. The browser pane
    could not show a local file, so the side views were checked by redrawing the SVGs with matplotlib. CLAUDE.md's
    command list still lacks `capability` and `kickoff`: the edit was refused here too (left for the lead).
- **Phase 4b part 3: looks** (2026-12-08). Drawing only: checks and CX numbers unchanged (A's record gains its `CX hold`
  line, A and D their `CX look` legend).
  - Colours by subsystem (frame and drive dark grey, tubes aluminium, arm and wrist orange, motors black, bumpers in
    the alliance colour, pieces from the pack's `looks:`), parts named for people ("arm stage 2 left").
  - "Looks buildable" (the lead, after seeing A): a stage is two tubes and crossbars with bearing blocks between
    stages, a carriage frame, a chain line and a gearbox at the mast's base; an arm is a shaft through brackets, a
    gearbox block with its motor at the pivot and the tube to the effector; an effector is rollers between plates.
    The looks replace the envelope after its mass is taken, so the numbers stay the envelope's.
  - Targets drawn see-through from the pack (`python -m cortex.concept drawn`, a generated `DRAWN` table in each
    features; about 40 s a switch on D) with "All": see-through copies of the moving links per pose. "All" is still
    busy on D (15 poses); a single pose reads well.
  - The concepts import the original "Archetypes" studio again (microversion `e260a2c7203b99fd0066b493`); a commit of
    Archetypes rewrites the same-document imports' microversion.
    the original Archetypes: 36/36, same lines as P6.
  - Cost: about 4 hours over two sessions with a stop in between, about 15 Onshape rounds (several for FeatureScript
    errors: `fSphere`, ids deleted with the envelope).
- **Finish for testers** (2026-12-08, `docs/plan.md` steps 1 to 6).
    Two looks failed and are fixed: B's wrist is all effector (a zero-length tube box), and C's arm floated (an arm
    on the frame now stands on a tower). A look that fails now leaves its box and prints `CX drawn look_error`.
  - View mode: a concept feature runs the moves' sweeps and times only with "Run the checks (slow)" ticked (off by
    default); a switch takes a few seconds instead of about 40. The CX records are the checked runs, unchanged.
    The rig's mate connectors are made only when asked (`d.connectors`), so students see none.
  - "All" shows the stowed robot and the scoring poses (the last arm's exit poses) only, fainter: readable on A.
  - The kickoff page lost its side views (Onshape shows the robot); "Open in Onshape" goes to each concept's Part
    Studio (`docs/pins.md` rows now name them). 27 KB for five concepts.
    which tabs a Feature Studio feeds: only the retired ones). Archetype bench 26/26 (Bench C1), joint bench 36/36.
  - Cost: about 2 hours, about 12 Onshape rounds (three Archetypes pushes), most of it the configuration tables.

## No HTML comparison page (2026-12-09, the lead)

The `report` and `kickoff` HTML pages go. The Onshape Part Studios with their Pose configurations show what each
concept can do, which is enough to compare ideas at kickoff. The `capability` text command stays for Claude to
answer "what can it do". If more is needed later, the next step is exporting concepts to simulation software and
testing there before the final CAD, not a richer page. The library also holds no game now: REEFSCAPE concepts live in
"Cortex - REEFSCAPE 2025", and each game gets its own document importing the library at a version.

## The chassis (this season)

- 26 x 26 in frame perimeter, SDS MK5n swerve, rails 2x1 on edge per SDS's MK5n guide, centre
  lines 0.5 in in from the outside, not joined at the corners (each module is a corner). SDS's
  guide is the authority on the frame interface (rails, holes, chamfers); FRCDesignLib's model is
  checked against it.
- Built in Onshape ("AI Design", Assembly 1): the frame with four MK5n, no rail interference, from
  `featurescript/frame_26x26.fs` (2026-12-03). Insert it into subsystem assemblies **as a
  sub-assembly**, never re-mate four modules.
- MK5n placed by FRCShaper's swerve card; the team's convention is **layout B at back-left**
  (the card picked A there).
- Kraken X44 next to an MK5n: check interference (the intake rebuild had X44-vs-MK5n rows to
  triage).

## Onshape document "AI Design" (team workspace)

`https://cad.onshape.com/documents/b7810ac0a473d14b25ba62ad/w/c24e7094cc094fe7886b12f3/e/<element>`

| Element | What | Id |
|---|---|---|
| Assembly 1 | 26 x 26 frame + four MK5n (use as the frame sub-assembly) | |
| Assembly 2 | FRCShaper test gearbox, X60 14T:60T | |
| Assembly 3 | low_shooter intake from COTS. **Fastened 19 (30T pulley) is broken** since an outline change | |
| Feature Studio 5 / Part Studio 4 | `intake_low_shooter.fs` and its parts | `526a1dcd1ce8c3497f677534` / `7b92f16c20e7ff1c9754828d` |
| Feature Studio 6 / Test Bench | `test_bench.fs`, Part Studio and Assembly "Test Bench" | `870696b9398ef57228bb53f9` / `dea88afd9d173a797e9ea998` / `ee98643e3d6865110a77ba93` |
| Intake Rebuild | the timed rebuild (stopped at the pulley step) | `691cf0e283a150538232672d` |
| Feature Studio 7 / Part Studio 5 | `placer_test.fs` (Routes A + B) | `2118b4a777de33d3b53f3ee9` / `39b7b9f72959e44d788394eb` |

These Feature Studios still export the old `axon...` names: put new work in new Feature Studios.
Don't edit Assemblies 1-3, Intake Rebuild or the Test Bench without asking.

## low_shooter (2024-style NOTE robot, paused)

The concept the old project carried through stages 1-4. Kept here because its numbers are measured
and its decisions were agreed; it is **not** the template for new robots.

- **Intake** (built in Onshape, `intake_low_shooter.fs`, removed from the repo 2026-12-07: git history): 2 in polycarb roller at x 10.75, z 1.0
  (h 2.75 above the rail bottoms), WCP 1/2 in hex flanged bearings in two 1/4 in side plates hung
  from the raised front beam on 1-1/2 x 1 x 1/8 angles. Drive: X44, 16T SplineXS : 30T, 50T HTD
  9 mm belt, 1.875:1, centre 2.621 in, motor 20 deg back from above the roller, belt in a 1 in gap
  between the left side plate and a motor plate on three standoffs. Shaft stack: 1/4 in hex
  spacer, 30T, tube, 1/8 in spacer, 1/32 in end play.
- **Direct-feed shooter** (2026-12-02, replaces the indexer and the back shooter): no indexer; a
  head beside the intake swings down to load (25 deg), scores the AMP over the front and the
  SPEAKER over the back (upper stop 120 deg). A magazine roller on its own X44 holds the NOTE while
  the flywheels spin up. Split flywheels (left and right halves on their own X44s, on a dead 1/2 in
  axle) for spin. Pivot at (1.74, 4.44) in; towers on the belly pan; pivot X60 24:1 (12T:72T,
  18T:72T) in the left pocket (a PlanetaryX doesn't fit); stop lever on the right.
- Measured hand-off: when the intake roller lets go of a NOTE, its leading edge is at x -3.15,
  h 3.2, pitched about 10 deg; it must be drawn back until its leading edge is behind about
  x -4.5 before the head swings up. The NOTE squeezes 0.84 in under the magazine roller while it
  straddles the floor edge: accepted ("foam bends").
- Superseded, don't re-propose without the reason: the back-rail hooded shooter (25-72 deg, X60 +
  PlanetaryX 16:1 + 18T:76T sector) and the straight-through indexer (pan cut-out, 30 deg ramp,
  fires over the back). A rigid NOTE can't reach the concept's original pivot height, and a storing
  back shooter overhangs about 12 in.

2026-12-09 strip: done (72ed197 + this commit), pages removed.
