---
name: detail
description: Turn one mechanism of a rough robot into real parts (custom plates, shafts, bearings, motors, belts, bolts) with laser files and a parts list, in SolidCraft. One mechanism per session, after the concept is picked.
model: opus
argument-hint: "<mechanism: intake | shooter | elevator | arm | frame>"
---

# Detail (one mechanism per session)

> **Where things are.** Docs and tools are in the Cortex folder (`${CLAUDE_PLUGIN_ROOT}`, or the open folder when
> it is a copy of Cortex); paths like `docs/kickoff.md` are inside it. The person's work is in the open folder:
> `cortex.local.toml`, `games/`, `robots/`. Run a docs command `uv run python ...` as `./cx python ...` (no `./cx`:
> run `/cortex:setup`; in a copy of Cortex, `uv run` works as is).

Mechanism is `$ARGUMENTS` (ask if empty). Read `cortex.local.toml`, the team pack, and the top of `cortex/concept/kit.py`
(the code that draws plates, joints and their bolts), `start.py`, and the example nearest to yours: `arm_drive.py` (an
arm on a chain) or `bumper_intake.py` (a 4-bar with rollers).

0. **Rough robot checked?** No `games/<id>/briefs/<name>_check.md`: do `docs/rough_check.md` first and settle its "now"
   lines.
1. **Brief first** (`/cortex:brief`): what it must do, the open questions with the default you'd take. Rollers: pick
   from the game piece (`docs/build_guide/buy_print_make.md`, "Which roller for which piece"); the squeeze is a number
   to prototype, so give it several hole positions.
2. **Start file**: `./cx python -m cortex.concept.start new --game <id> --idea <rough robot> --name <mechanism>`
   (`--parts` for only some of its moving parts). It writes `robots/<mechanism>.py` with the rough robot's sizes,
   joints and positions. **Never type one of those sizes again**: use its name, so a change in the rough robot arrives
   at the next `make`. An intake: name its `ROLLERS` and `DRIVE` as `bumper_intake.py` does, so the check gives roller
   speed, pull and swing time.
3. **Numbers**: `cortex/calc` for belt and chain centres; parts from the team's `inventory.yaml` first, and say when you
   go outside it. A part the kit doesn't have yet: measure the maker's own file (say its name, source and size, and get
   an OK before downloading), never guess a width.
4. **Plates and joints** at the marked place, through the kit, so that holes, bolts and spacers come along. Drill before
   `own`. Give the file a `loads(k)`: the 5 to 10 parts that carry force, by `cortex/calc/strength.py`, at least twice as
   strong as needed. And a `wires(k)` with `k.wire` and `k.wire_loop` for each motor that moves. `bumper_intake.py` has
   both.
   **Gears: a bought planetary first.** Our own gearbox (`k.gearbox`, example `two_stage.py`) only when a planetary won't
   do: say why, and show the person both sizes side by side before drawing it (`make` prints them). No bigger than the
   job needs. `why` in the file is that reason; without it the check fails.
5. **Make and check**: `./cx python -m cortex.concept.start make <mechanism>`, then
   `./cx python -m cortex.concept.real_check <mechanism> FILE.sc` after every change and with `--full` before anything
   is cut. Fix the design, not the check. Then look at pictures of it in its end positions, and at
   `shafts.html` beside the design: what is on each shaft, with what is wrong in red. Show it to the person; when they
   say "move the 60T over 1/4 in", change the stage's place in the file and make it again.
6. Done: `/cortex:checklist`, once.
7. **Report** in inches: does it pass, weight, the tight spots, which sizes are guesses, what to prototype, and the
   folder with the `.sc` file, `laser/` and `parts.csv`. A mentor looks at it before metal is cut.

The frame, swerve and bumpers are in the rough robot only to check against; a whole robot comes later
(`docs/plan.md`, step 14). Don't edit a design another session is using.
