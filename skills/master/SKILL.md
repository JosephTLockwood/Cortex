---
name: master
description: "(Planned) Draw the chosen robot's master sketch in Onshape: frame, bumpers, limits, pivots and swing circles, travel, motor and bearing points. Use after the team picks a concept and prototypes are measured."
model: opus
disable-model-invocation: true
---

# Master sketch (stub)

> **Where things are.** Docs, FeatureScript and tools are in the Cortex folder (`${CLAUDE_PLUGIN_ROOT}`, or the
> open folder when it is a Cortex checkout); paths like `docs/kickoff.md` are inside it. The person's work is in the
> open folder: `cortex.local.toml`, `games/`, `featurescript/concepts/`, `tests/concept/data/`. Run a docs command
> `uv run python ...` as `./cx python ...` (no `./cx`: run `/cortex:setup`; in a Cortex checkout, `uv run` works as is).

**Not built yet.** The workstream is "Master sketch" in `docs/plan_onshape.md`. When it exists, this skill will run a
FeatureScript feature that draws the chosen concept's skeleton from its `CX` numbers, with a Variable Studio the
team signs off together, so each detail feature derives from it and replaces one concept block at a time.

What exists today, so say it to the user and offer it:

- The chosen concept's numbers are in `tests/concept/data/<name>_cx.txt`; re-run it with the measured prototype
  numbers first (`docs/kickoff_onshape.md`, "Week 1 onward").
- `featurescript/frame_detail.fs` makes the frame, rails, belly pan and bumpers (its four MK5n are in the library's
  "Frame Assembly").
- Per-mechanism detail runs without a master sketch: `/cortex:detail`.

Don't improvise a sketch feature here. Ask whether to go to detail by hand, or wait.
