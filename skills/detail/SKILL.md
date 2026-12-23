---
name: detail
description: Replace one concept block with real parts (custom plates, shafts, bearings, motors, belts, bolts) in Onshape, one mechanism per session. Use after the concept is picked.
model: opus
argument-hint: "<mechanism: intake | shooter | elevator | arm | frame>"
---

# Detail (one mechanism per session)

> **Where things are.** Docs, FeatureScript and tools are in the Cortex folder (`${CLAUDE_PLUGIN_ROOT}`, or the
> open folder when it is a Cortex checkout); paths like `docs/kickoff.md` are inside it. The person's work is in the
> open folder: `cortex.local.toml`, `games/`, `featurescript/concepts/`, `tests/concept/data/`. Run a docs command
> `uv run python ...` as `./cx python ...` (no `./cx`: run `/cortex:setup`; in a Cortex checkout, `uv run` works as is).

Target speed: one mechanism per session on a master sketch, replacing its block (`docs/plan_onshape.md`, "Master sketch").
**The master sketch isn't built yet**, so today: detail from the concept's `CX` numbers, in a new work document
that imports the library at a version made for detail (`docs/kickoff.md`, "Weeks 2 to 4"). Say so to the user.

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
