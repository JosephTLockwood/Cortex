# Decisions

What the team decided and still holds, with the reason. Read before designing anything. How a decision was
reached is in git history.

## Sketch and build in Claude artifacts (2026-12-31)

- **A moving 2D sketch first, then the whole robot in 3D**, both as Claude artifacts. It gave the lead's best results so far, against
  SolidCraft and Onshape. The trial was our 2024 low arm. No CAD program is needed; a STEP file goes to one at the end.
- **Reis Simpson's rules and tools are the base**, and we change them only for a reason ([rules.md](rules.md)).
- **Full 3D starts after the user's yes** to a sketch. Its pivots, lengths and positions are exact from then on.
- **Ideas are compared side by side.** Nothing is ranked; the team decides.

## What the tools may say

- **Geometry says whether it fits, physics whether a motor can do it, a prototype what the piece does.** A real
  measurement wins. Physics gives a range and a flag, and never rejects an idea by itself.
- **No predicting how a game piece behaves** (grip, carry, stall, squeeze), and no check that blocks a design over it:
  a false "won't work" costs more than it saves. Piece checks are plain geometry (fits through an opening, hand-off
  points line up). Squeeze and grip numbers are "to prototype".
- **Numbers that matter carry one word**: measured, datasheet, rule, calculated or guess.
- **Show what a robot can do, not a pass or fail** against requirements written first: those narrow the designs before
  they are tried.
- A drawing where nothing collides can still miss every goal. Check the goals in the brief one by one.

## Design principles

- **The standard chassis is the plain frame**: all four rails at one height, the bumper the same height all round.
  26 x 26 in is this season's default, not a rule: designs work at more than one frame size.
- **Build from common FRC mechanisms** (roller intake, flywheel, arm or pivot, elevator, belt or gear stage), not
  from one robot's odd features.
- **Buy the common parts, make our own structure.** A bought planetary is the first choice for a gearbox; our own
  two-plate one is fine where it makes sense, but never a big one for a simple job (the lead, 2026-12-29).
- **Team rules live in the team's folder** (`teams/<number>/`: rules in `standards.md`, parts in `inventory.yaml`).
  This page holds what is true for every team.
- **No fab-rule checks in code**: the effort goes into the real mechanisms and prototype numbers.
- **Gaps sized to stock**: every standoff, spacer stack and belt plane at a length the vendor sells (the team's
  inventory first).
- **No discontinued parts** (2026-12-13). WCP's Discontinued Products pages list what it sells off and won't
  restock; those part numbers are in `cortex/calc/data/wcp_discontinued.json`, the parts tables leave them out, and a
  test fails if a doc picks one. Re-read the pages each season (before kickoff).
- **Inches in reports.**
- **Good robots from past games are a source of ideas** (the lead, 2026-12-31; until then they were banned). Two or three that solved
  the same problem, and why it worked ([choosing.md](choosing.md)).
- **This is how the team designs, from 2026-12-31** (the lead): the Cortex plugin with Reis's tools inside it, kept with git subtree
  so his updates come in and our changes stay ([reis.md](reis.md)).
- **Tools are game-neutral**: no game is named in the code outside `games/` and the robot and field files.
- **The repo is public on GitHub** (found so on 2026-12-31; it was meant to be private). Nothing personal, no makers' CAD and no
  private links go in it.

## The chassis (this season)

- 26 x 26 in frame perimeter, SDS MK5n swerve, rails 2x1 on edge per SDS's MK5n guide, centre lines 0.5 in in from
  the outside, not joined at the corners (each module is a corner). SDS's guide is the authority on the frame.
- MK5n layout: **B at back-left** (the team's convention). L plate **below the frame**: the rail sits between the
  module's top plate and its L plate, so the L plate is in the belly pan's layer.
- Measured on a model of the MK5n (2026-12-13): wheel bottom 3.75 in under the module's top, so rails 1.75 in off the
  floor; wheel centre plane 2.625 in in from each frame edge; tread 4 x 2.25 in. The module (L plate, Krakens, its
  2.5 in screws) reaches 6.7 in in from the frame edge: the belly pan's corners are cut 7 in. The module height on our
  own robot is still to be measured.
- Kraken X44 next to an MK5n: check interference.
