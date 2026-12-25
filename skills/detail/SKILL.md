---
name: detail
description: Turn one mechanism of a rough robot into real parts (custom plates, shafts, bearings, motors, belts, bolts) with laser files and a parts list, in SolidCraft, or in Onshape as the fallback. One mechanism per session, after the concept is picked.
model: opus
argument-hint: "<mechanism: intake | shooter | elevator | arm | frame>"
---

# Detail (one mechanism per session)

> **Where things are.** Docs, FeatureScript and tools are in the Cortex folder (`${CLAUDE_PLUGIN_ROOT}`, or the
> open folder when it is a Cortex checkout); paths like `docs/kickoff.md` are inside it. The person's work is in the
> open folder: `cortex.local.toml`, `games/`, `featurescript/concepts/`, `tests/concept/data/`. Run a docs command
> `uv run python ...` as `./cx python ...` (no `./cx`: run `/cortex:setup`; in a Cortex checkout, `uv run` works as is).

## In SolidCraft (first choice)

Mechanism is `$ARGUMENTS` (ask if empty). Read `cortex.local.toml`, the team pack, and the top of `cortex/concept/kit.py`,
`start.py` and the example nearest to yours: `arm_drive.py` (an arm on a chain) or `bumper_intake.py` (a 4-bar with rollers).

0. **Rough robot checked?** No `games/<id>/briefs/<name>_check.md`: do `docs/rough_check.md` first and settle its "now" lines.
1. **Brief first** (`/cortex:brief`): what it must do, the open questions with the default you'd take. Rollers: pick from the
   game piece (`docs/build_guide/buy_print_make.md`); the squeeze is a number to prototype, so give it several hole positions.
2. **Start file**: `./cx python -m cortex.concept.start new --game <id> --idea <rough robot> --name <mechanism>` (`--parts` for
   some of its moving parts). It writes `robots/<mechanism>.py` with the rough robot's sizes, joints and positions. **Never type
   one of those sizes again**: use its name, so a change in the rough robot arrives at the next `make`.
   An intake: name its `ROLLERS` and `DRIVE` as `bumper_intake.py` does, so the check gives roller speed, pull and swing time.
3. **Numbers**: `cortex/calc` for ratios and centres; parts from the team's `inventory.yaml` first. A part the kit doesn't have
   yet: measure the maker's own file (say its name, source and size), never guess a width.
4. **Plates and joints** at the marked place, through the kit, so that holes, bolts and spacers come along. Drill before `own`.
   Give the file a `loads(k)`: the 5 to 10 parts that carry force, by `cortex/calc/strength.py`, at least twice as strong as needed. And
   a `wires(k)` with `k.wire` and `k.wire_loop` for each motor that moves. `bumper_intake.py` has both.
5. **Make and check**: `./cx python -m cortex.concept.start make <mechanism>`, then `real_check <mechanism> FILE.sc` after every
   change and `--full` before anything is cut. Fix the design, not the check. Then look at pictures of it in its end positions.
6. **Report** in inches: does it pass, weight, the tight spots, which sizes are guesses, what to prototype, and the folder with
   the `.sc` file, `laser/` and `parts.csv`. A mentor looks at it before metal is cut.

## In Onshape (the fallback)

Target speed: one mechanism per session on a master sketch, replacing its block (`docs/plan_onshape.md`, "Master sketch").
**The master sketch isn't built yet**, so today: detail from the concept's `CX` numbers, in a new work document
that imports the library at a version made for detail (`docs/kickoff_onshape.md`, "Weeks 2 to 4"). Say so to the user.

Mechanism is `$ARGUMENTS` (ask if empty). Read `cortex.local.toml`, the team pack, `docs/playbook.md`,
`docs/capabilities.md` (which tool does each job; don't hand-mate a job it gives a tool for) and
`docs/commands.md` (FeatureScript rules).

1. **Brief first** (`/cortex:brief`): what the mechanism must do, from the chosen concept; ask the open questions.
2. **Numbers first**: `cortex/calc` for ratios, centres, stock lengths; size every gap to stock. Parts from the
   team's `inventory.yaml` first, and say when you go outside it. Rows marked `status: new` are options to offer,
   not defaults.
   **Rollers: pick from the game piece** (`docs/build_guide/buy_print_make.md`, "Which roller for which piece"). A
   hard piece: compliant or flex wheels on 1/2 in hex. A soft piece: a smooth, firm tube roller with silicone on a
   dead axle. State the one you'd take and why, and ask before building. The squeeze and durometer are numbers to
   prototype: say so in the brief; never check or block on them.
3. **Start from the worked example**: `featurescript/intake_otb.fs`, `shooter_detail.fs`, `elevator_detail.fs` or
   `arm_detail.fs`. Motors through `cxMotor`, fasteners `cxFasteners`, belts `cxBelt`; shafts and spacers by
   FRCDesign's generators; bearings and motors from FRCDesignLib at the pins in `docs/pins.md`.
4. **Lint** (`./cx python tools/fs_lint.py <file>.fs`, no errors), then **push and read the `CX` lines** as text (`docs/playbook.md`, "One round"). Fix the code until they pass; nothing
   is deleted or suppressed to pass. Check the Parts list for part numbers.
5. **Assembly**: FRCShaper for belts, joining subsystems, the check; mates for what moves are ours, one per joint.
6. Done: `/cortex:checklist`, once. Every surprise becomes a case in `featurescript/test_bench.fs`.

Never edit the library's tabs or another session's document; a new Part Studio is the default. Pin imports.
