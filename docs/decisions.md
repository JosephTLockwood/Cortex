# Decisions

What the team decided and still holds, with the reason. Read before designing anything. How a decision was
reached is in git history.

## Design principles

- **The standard chassis is the plain frame**: all four rails at one height, the bumper the same height all round.
  26 x 26 in is this season's default, not a rule: build blocks so they work at more than one frame size.
- **Build from common FRC mechanisms** (roller intake, flywheel, arm or pivot, elevator, belt or gear stage), not
  from one robot's odd features. A raised front is an option at most.
- **No game-piece behaviour gates.** Never build a check that predicts how a piece behaves (grip, carry, stall,
  squeeze) and never let one block a design: a false "won't work" costs more than it saves; prototypes settle
  behaviour. Piece checks are plain geometry the designer states (fits through an opening, hand-off points line
  up) and are **warnings**. Squeeze and grip numbers are "to prototype" items.
- **Conventions** (the build mentor's): folders, Part Studio / Assembly structure, part names, material 6061-T6,
  part numbers `<part_prefix>-<season>-<subsystem>-<nn>` (`cortex.local.toml`; 5712's is `5712`) (mirror-identical parts share one), description = stock and process.
- **We make our own parts, laser and 3D print first** (2026-12-11). Router, laser, CNC and 3D printers in house;
  laser-cut plates and printed parts take minutes, machined parts hours or days, so design for those two and
  machine only what must be. No outside fab, no fab-rule checks in code: the effort goes into the blocks, the
  detail and prototype numbers. The worked examples' descriptions still say "waterjet"; write the real process in
  new parts.
- **Gains in Phoenix 6 units first** (per rotor and per mechanism rotation), SI second. Sanity check: a Kraken's
  rotor kV is about 0.12 V/(rot/s). `cortex.calc` results expose `.phoenix`.
- **Gaps sized to stock**: every standoff, spacer stack and belt plane at a length WCP sells.
- **The Cortex Library is public** (2026-12-13), so other teams can import it; the repo stays private and is
  shared per person on GitHub. Nothing team-private goes in the library.
- **No discontinued parts** (2026-12-13). WCP's Discontinued Products pages list what it sells off and won't
  restock; those part numbers are in `cortex/calc/data/wcp_discontinued.json`, `cortex.calc.parts` leaves them out,
  and a test fails if a feature or doc picks one. Re-read the pages each season (before kickoff).
- **Work for speed and cost**: fresh sessions per job, read results as text, FeatureScript first. Cost is tool calls
  x context: the first hand-built intake took 864 calls and hit the usage limit.

## Block CAD

- **Block CAD is how ideas get compared.** A concept is a short FeatureScript that calls blocks
  (`featurescript/archetypes/archetypes.fs`), and every rebuild prints `CX` lines. The blocks answer architecture
  questions before anyone details: the shot (flight with drag at every hood setting, the stands that score
  robustly), the intake's sweep past the bumper, hand-off points lining up, height at each pose, extension, cycle
  rate on the Kraken curves, mass and centre of mass.
- **Blocks don't cover every mechanism.** When a game needs one we don't have, the concept gets a rough custom
  block, built then.
- **Our own blocks, not KrayonCAD.** KrayonCAD (FRCDesign) is Assemblies only and its Part Studios are in a document
  we can't open, so FeatureScript can't import or measure it; it has no piece entry/exit, mass or motors. Students
  can use it for a quick look; it's never the concept of record.
- **No contract between blocks and detail.** The chosen concept's numbers (positions, sizes, ratios, its `CX`
  lines) are the detail's starting point; after that the detail's own checks rule. `intake_otb.fs`,
  `shooter_detail.fs`, `elevator_detail.fs` and `arm_detail.fs` are worked examples of detail. A detailed robot is about a day of work (intake ~110 tool
  calls, frame ~35, shooter ~85), which is why ideas are compared as blocks.
- **Joints**: `cxElevator` (GreyT cascade by default) and `cxArm` (on the frame, a carriage or another arm's tip)
  share one joint helper; the turret is a yaw joint under the shooter (`d.turret`). Format and checks:
  `docs/cx_format.md`. Hoppers are described per game at kickoff.
- **Moves are checked in the FeatureScript** (`CX sweep`, one line per move: joints in range, link-to-link
  clearance, clearance to frame, bumpers and floor, height, extension; warnings only). No Python replay, no
  MuJoCo: contact physics predicts piece behaviour, which the principles keep out.
- **Bin width leaves room for side drives**: wall plate, 1 in belt gap, motor plate and an X60 each side
  (`SIDE_DRIVE`): 17.3 in on a 26 in frame.
- **Calibration**: the blocks' defaults (masses, lengths, ratios, margins) are ESTIMATED placeholders; no reference
  robot is kept.
- **Looks**: colours by subsystem, a buildable-looking mechanism drawn over the envelope (numbers stay the
  envelope's), the pack's targets drawn see-through (`drawn`). A Pose configuration switches poses; "All" shows
  stow and the scoring poses, fainter. A concept runs its sweeps and times only with "Run the checks (slow)" ticked,
  and its rig's mate connectors are made only when asked.

## Geometry, then a prototype

The tools say where the geometry is off and by how much: a tip short of a target, a piece arriving tilted or fast,
a hand-over with a gap. Whether a piece still settles (slides onto a peg, drops into a pocket) is an ESTIMATED
number (`PEG_TILT_MAX_DEG`, `TOSS_SPEED_MAX`, a concept's `dropTol`) to prototype, never a physics simulation. When
nothing scores, the reach table says which check the shots got furthest through.

## Capabilities, not requirements

The `capability` table (`python -m cortex.concept capability --game G FILE=Label...`) shows what each concept can
do: a column per pickup and scoring target the pack's markers name, front and back, stow height, motion times,
cycle, weight (arm and elevator concepts; a shooter concept's reach and range come from `fly`, its rates from
`rate`). No pass, fail or ranking: requirements written first would narrow the designs before they're tried.
- Back placing: what the last arm holds is a `CX hold` line, else read off a `CX exit` line with an `axis:`.
  Releasing short: the reach search flies the piece from where it's let go (`reach.search(top=)`).
- Pickups: an opening's piece falls in (at most 10 in, `PICKUP_DROP_M`), a floor or seated piece is reached within
  3 in (`PICKUP_TOL_M`); both ESTIMATED.
- Acceleration: `accel:` / `vel:` on `CX joint`, else the pack's `joint_accel_revolute` /
  `joint_accel_prismatic` (ESTIMATED). The table's cycles use the profiles; `fly` and `rate` keep motor-only times.

## No HTML comparison page

The Onshape Part Studios with their Pose configurations show what each concept can do, which is enough at kickoff;
`capability` stays as text for Claude. If more is needed, the next step is a simulation export (FRCShaper's
AdvantageScope export, `docs/capabilities.md`), not a richer page.

## Tools are game-neutral; no finished robots kept

No game is named in `cortex/concept` (a test checks it), and no finished robot design is kept in the repo, the
library or a game document, so nobody testing a game starts from a copy. Each game has its own Onshape document
that imports the library at a version (`docs/pins.md`).

## The chassis (this season)

- 26 x 26 in frame perimeter, SDS MK5n swerve, rails 2x1 on edge per SDS's MK5n guide, centre lines 0.5 in in from
  the outside, not joined at the corners (each module is a corner). SDS's guide is the authority on the frame
  interface; FRCDesignLib's model is checked against it.
- `featurescript/frame_detail.fs` makes the frame: rails with a mate connector per corner ("MK5n BL" ...), the
  belly pan, the bumpers. Insert the frame and its four MK5n into subsystem assemblies **as a sub-assembly**, never
  re-mate four modules (the Cortex Library's "Frame Assembly", `docs/pins.md`).
- MK5n layout: **B at back-left** (the team's convention; FRCShaper's swerve card picks A there). L plate **Below
  Frame** (FRCDesignLib's default): the rail sits between the module's top plate and its L plate, so the L plate
  is in the belly pan's layer.
- Measured on the pinned MK5n in Frame Assembly (2026-12-13): wheel bottom 3.75 in under the module origin (the rail
  top), so rails 1.75 in off the floor; wheel centre plane 2.625 in in from each frame edge; tread 4 x 2.25 in. The
  module (L plate, Krakens, its 2.5 in screws) reaches 6.7 in in from the frame edge: the pan's corners are cut 7 in.
  Onshape's interference check with all four modules: nothing touches the rails or pan.
- Kraken X44 next to an MK5n: check interference.

## Onshape document "AI Design" (5712's old test document)

`https://cad.onshape.com/documents/b7810ac0a473d14b25ba62ad/w/c24e7094cc094fe7886b12f3/e/<element>`. Its Feature
Studios export the old `axon...` names: no new work there. Its Assembly 1 (frame + four MK5n) is replaced by the
library's Frame Assembly. Its old Test Bench (Part Studio `dea88afd9d173a797e9ea998`, Assembly
`ee98643e3d6865110a77ba93`, cases 0-20 as `axonTestBench`) is frozen: its assembly's 49 mates sit on those parts, so a
push would break them. The bench now runs in the Cortex Library ("Test Cases" / "Test Bench", `docs/pins.md`). Don't
edit AI Design without asking; nothing uses it now, and it is deleted only with Joe's OK.
