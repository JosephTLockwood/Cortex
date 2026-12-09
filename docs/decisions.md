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
- **Calibration**: the blocks' defaults are ESTIMATED placeholders; no reference robot is kept in the repo.
- **The replay comes back kinematic, not physics** (2026-12-07). Cerebellum's replay was kinematic: joints
  pose to pose, pieces on their computed flights, clearance checks on the way. MuJoCo only ran in two
  throwaway spikes, and contact physics predicts how a piece behaves, which the principles keep out of the
  checks. Cortex ports the kinematic replay on `CX joint` lines (`docs/cx_format.md`).
- **Elevator and arm blocks on one joint helper** (2026-12-07): `cxElevator` (GreyT cascade by default),
  `cxArm` (on the frame, a carriage or another arm's tip); checks in `docs/cx_format.md`.
- **Turret, spindexer and cross hopper blocks are deleted** (2026-12-07, the lead): each tied the turret or
  the hopper to one design. The turret returns as a yaw joint under the shooter; hoppers are described per
  game at kickoff. They stay in git and in library version C0.3.
- **"Cortex Library"** (Onshape `8fa6f01de0a747cbdbdb4ad9`) holds the shared Feature Studios at versions
  C0.1 to C0.4. Decided 2026-12-07: lean is pushed over it and the stale elements deleted; inside the library,
  studios import each other **by workspace** (each commit had rewritten the others' versioned imports); the
  library is versioned at milestones only, and concept and robot documents pin those.
- **Phase 1 done: library C0.4 "lean"** (2026-12-07). Lean's six Feature Studios pushed; the staged robot, the
  trench detail and two empty tabs deleted (the lead); archetype bench 26/26; a two-lane concept rebuilt from
  C0.4 with every `CX` line as recorded except the three the side-drive bin width moves (hopper bin 17.3 in,
  holds 17, the CG). "By workspace" can't mean no
  version: an import without one doesn't parse, so the element-only path keeps the workspace microversion
  and Onshape moves it on commit. Cost: about 75 tool calls and 35 minutes of work, plus two waits for the
  lead's answers on what to delete.
- **Phase 2 done: joints, elevator and arm blocks, the turret back** (2026-12-07). The `CX joint` / `CX link` format
  is fixed in `docs/cx_format.md` (committed first, for phase 3): joints in chain order, home = every value 0, product of
  exponentials, followers by table (cascade and continuous rigging), boxes in the joint's frame. `archetypes.fs`:
  the joint helper (`cxJoint`, `cxFollower`, rigs, sweeps in 2.5 deg / 0.5 in steps), `cxElevator` (GreyT cascade by
  default), `cxArm` (on the frame, a carriage or an arm's tip), `cxRigRobot` / `cxRigConceptBuild` (poses are a list
  of names; the CxPose concepts are unchanged), the turret as a yaw joint under the shooter (`d.turret`). Joint bench
  21/21 with hand-worked answers; the archetype bench's lines unchanged (26/26); a generic elevator-and-arm concept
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
  frame, bumpers and floor, height and extension; warnings only (format in `docs/cx_format.md`). Phase 3 shrinks to an
  optional HTML replay; no Cerebellum clearance port. Joint bench 26/26; an elevator-and-arm concept: 5 moves, no warning, its
  least link gap 1.85 in (arm beam to the elevator's motors, stow to intake). Rebuild after a library commit, timed
  from opening the studio to its lines: Joint Bench about 14 s, an elevator-and-arm concept about 16 s (wall clock, Onshape's
  sync included). Cost: about 35 tool calls, 4 Onshape rounds.
- **Phase 3 dropped** (2026-12-08, the lead): the sweep checks are in the FeatureScript and `fly` already does the
  field; an HTML replay would only show, and Onshape's assembly (Animate, saved positions) is enough for that.
  Checking that `fly` / `rate` / `report` read the `CX joint` / `CX link` / `CX sweep` lines moved into phase 4,
  which starts now (2026-12-08) instead of Jan 4.
- **Game-neutral tools, no recorded robots** (2026-12-09, the lead). The REEFSCAPE dry run (2026-12-08) built five
  concepts to test the blocks, the sweep checks, `fly` / `rate` and the capability table. They are removed (files,
  records, Onshape tabs and git history) so nobody testing 2025 can copy a finished robot. What it settled stays:
  - **Capabilities, not requirements.** The table shows what each concept can do (a column per pickup and scoring
    target the pack's markers name, front and back, stow height, motion times, cycle, weight) with no pass, fail or
    ranking: requirements written first would narrow the designs before they are tried.
  - **`python -m cortex.concept capability --game G FILE=Label...`** (`cortex/concept/capability.py`). Back placing:
    what the last arm holds is a `CX hold` line (where, which way it leaves, length, whether it passes through,
    exit speed, poses), else read back off a `CX exit` line with an `axis:`. Releasing short: the reach search flies
    the piece from where it is let go at up to the hold's exit speed (`reach.search(top=)`); `releaseGap` on the arm
    judges the target against the piece's path. Pickups: an opening's piece falls in (at most 10 in, `PICKUP_DROP_M`,
    ESTIMATED), a floor or seated piece is reached within 3 in (`PICKUP_TOL_M`, ESTIMATED). Seated-piece markers
    carry a `centre`; the check takes their radius.
  - **Acceleration limits**: `accel:` / `vel:` on `CX joint`, else the pack's `joint_accel_revolute` 600 deg/s^2 /
    `joint_accel_prismatic` 400 in/s^2 (A-057, ESTIMATED). A move takes the longer of the motor's time and the
    trapezoid's; `fly` and `rate` keep the motor-only times; the table's cycles use the profiles.
  - **The joint format, sweeps and `fly` reading joint lines** are `docs/cx_format.md`. The held piece's axis matters:
    without it, a claw's direction never lines a piece up with a peg, and `fly` rightly says so.
  - **Looks**: colours by subsystem, parts named for people, a buildable-looking mechanism drawn over the envelope
    after its mass is taken (numbers stay the envelope's); the pack's targets are drawn see-through (`drawn`, a
    generated `DRAWN` table in each concept file). A Pose configuration (a list input driving the feature's enum)
    switches poses; "All" shows the stowed robot and the scoring poses, fainter. A concept feature runs its sweeps
    and times only with "Run the checks (slow)" ticked, and its rig's mate connectors are made only when asked.
  - **Library tidy**: Archetypes P4 / P5 / P6, Joint Bench P4 / P5 / P6 and the old concept tabs are deleted.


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
