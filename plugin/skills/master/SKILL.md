---
name: master
description: (Planned) Draw the chosen robot's master sketch in Onshape: frame, bumpers, limits, pivots and swing circles, travel, motor and bearing points. Use after the team picks a concept and prototypes are measured.
model: sonnet
disable-model-invocation: true
---

# Master sketch (stub)

**Not built yet.** The workstream is "Master sketch" in `docs/plan.md`. When it exists, this skill will run a
FeatureScript feature that draws the chosen concept's skeleton from its `CX` numbers, with a Variable Studio the
team signs off together, so each detail feature derives from it and replaces one concept block at a time.

What exists today, so say it to the user and offer it:

- The chosen concept's numbers are in `tests/concept/data/<name>_cx.txt`; re-run it with the measured prototype
  numbers first (`docs/kickoff.md`, "Week 1 onward").
- `featurescript/frame_detail.fs` makes the frame, rails, belly pan and bumpers (its four MK5n are in the library's
  "Frame Assembly").
- Per-mechanism detail runs without a master sketch: `/cortex:detail`.

Don't improvise a sketch feature here. Ask whether to go to detail by hand, or wait.
