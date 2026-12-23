# Decisions

What the team decided and still holds, with the reason. Read before designing anything. How a decision was
reached is in git history.

## Concepts move to SolidCraft (2026-12-21)

These win over anything older in this file that says otherwise. The old Onshape concept flow stays usable until
`docs/plan.md` step S9.

- **Rough concepts in SolidCraft, the real robot in Onshape.** No rough part or library goes into a real design.
- **Start in 2D.** A side view people can see and edit drives the rough 3D model.
- **Physics is back, for mechanisms only**: motor size, move time, loads, tipping. It gives ranges and flags, and never
  rejects an idea by itself. What to do when it disagrees with geometry or a real test is in `docs/plan.md`.
- **Still no predicting how a game piece behaves.** Prototype it.
- **Ideas are compared with pictures and short animations**, not Onshape's Pose dropdown.
- **Unchanged**: no finished robots kept as starting points, the team's hardware, bought common parts.

## Design principles

- **The standard chassis is the plain frame**: all four rails at one height, the bumper the same height all round.
  26 x 26 in is this season's default, not a rule: build blocks so they work at more than one frame size.
- **Build from common FRC mechanisms** (roller intake, flywheel, arm or pivot, elevator, belt or gear stage), not
  from one robot's odd features. A raised front is an option at most.
- **No game-piece behaviour gates.** Never build a check that predicts how a piece behaves (grip, carry, stall,
  squeeze) and never let one block a design: a false "won't work" costs more than it saves; prototypes settle
  behaviour. Piece checks are plain geometry the designer states (fits through an opening, hand-off points line
  up) and are **warnings**. Squeeze and grip numbers are "to prototype" items.
- **Team rules live in the team's pack** (2026-12-13): `teams/<number>/standards.md` (5712's: Krakens only, laser and
  print first, #10-32 and 1/2 in hex, part-number conventions, Phoenix 6 gains), parts in `inventory.yaml`, worked
  examples in `examples.yaml`. This file holds what is true for every team.
- **No fab-rule checks in code**: the effort goes into the blocks, the detail and prototype numbers. The worked
  examples' descriptions still say "waterjet"; write the team's real process in new parts.
- **Gains are reported in Phoenix 6 units and SI** (`cortex.calc` results expose `.phoenix`).
- **Gaps sized to stock**: every standoff, spacer stack and belt plane at a length the vendor sells (the team's
  inventory first).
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
  questions before anyone details: the shot (a gravity arc at every hood setting, the stands it goes in from), the
  intake's sweep past the bumper, hand-off points lining up, height at each pose, extension, what a hopper holds.
- **Kickoff is geometry, not physics (2026-12-16).** A piece flies a gravity arc (no air); nothing guesses drag,
  shot scatter, motion profiles, cycle times or weight. Guessed scatter swung a speaker's range from 49 to 98 in,
  while drag moved a needed exit speed by under 20 %: so a shooter's exit speed is the arc's speed plus 20 %
  (`AIR_MARGIN`), and the rest waits for measured pieces and real mechanisms (detail design, `cortex.calc`). The
  physics code was deleted, not switched off, so it can't creep back in by accident.
- **Building pieces, not a block per mechanism (2026-12-17).** The library keeps a handful of pieces: a pivot, a
  slide, a link, a release point (a piece leaves at a speed along a direction), a held point per game piece, plus
  the bought parts (frame and swerve, roller intake, hopper). Claude puts each mechanism together from them when a
  game needs it: an elevator on a pivot is pivot + slide + pivot + held points, a shooter out the back a pivot + a
  release point, a V intake a link + a held point per piece. No mechanism is built ahead of a game. A rough custom
  block only when the pieces can't make it. Why: every new game had meant new library code (the exam's gaps: a
  shooter on an elevator, a roller shooter, a V intake), a catalogue that never ends. The shooter template and the
  search's four families became chains of pivots and slides (B7, 2026-12-17); the shooter template moves over
  after kickoff (`docs/plan_onshape.md`, D1).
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
do: a column per pickup and scoring target the pack's markers name, front and back, and stow height (arm and
elevator concepts; a shooter concept's reach and range come from `fly`). No pass, fail or ranking: requirements written first would narrow the designs before they're tried.
- Back placing: what the last arm holds is a `CX hold` line, else read off a `CX exit` line with an `axis:`.
  Releasing short: the reach search flies the piece from where it's let go (`reach.search(top=)`).
- Pickups: an opening's piece falls in (at most 10 in, `PICKUP_DROP_M`), a floor or seated piece is reached within
  3 in (`PICKUP_TOL_M`); both ESTIMATED.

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

## Onshape REST through the page's sign-in (2026-12-20)

- **Allowed; API keys and OAuth are not.** The ban (2026-12-13) was for the quota: API-key calls used 1,256 of the
  personal 2,500 a year, and running out would stop design. Onshape counts only key, private-OAuth and Authorize'd
  Explorer calls; the browser session's don't. Tested: five GETs from an Onshape tab, the counter didn't move. So
  REST runs from the page (reads, FeatureScript evaluation, feature edits), writes only in the work document.

## Onshape document "AI Design" (5712's old test document)

Sent to Onshape's trash on 2026-12-14 (restorable for 30 days from the Trash list). Nothing used it: the
library's Frame Assembly replaced its Assembly 1 and the Test Bench runs in the Cortex Library.
