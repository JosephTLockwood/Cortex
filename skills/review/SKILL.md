---
name: review
description: (Planned) Check a student's hand-made CAD for a mechanism against the concept and the team's standards. Use when students CAD a mechanism themselves.
model: sonnet
disable-model-invocation: true
---

# Review (stub)

> **Where things are.** Docs and tools are in the Cortex folder (`${CLAUDE_PLUGIN_ROOT}`, or the open folder when
> it is a copy of Cortex); paths like `docs/kickoff.md` are inside it. The person's work is in the open folder:
> `cortex.local.toml`, `games/`, `robots/`. Run a docs command `uv run python ...` as `./cx python ...` (no `./cx`:
> run `/cortex:setup`; in a copy of Cortex, `uv run` works as is).

**Not built yet.** The aim: read a student's SolidCraft design, compare it with the chosen rough robot's sizes, the
team's `standards.md` and `docs/mechanism_checklist.md`, and list what differs, in inches, without changing their file.

What exists today:

- `docs/mechanism_checklist.md` (`/cortex:checklist`) is the review list for a finished mechanism.
- The automatic check (`cortex.concept.real_check`) only works on mechanisms made with the kit, not on a design a
  student drew by hand.
- `docs/rough_check.md` has three questions that fit any design: do real parts fit, does it do the job, what carries the
  load. What holds each size back is on the `dial` page (`docs/dial_in.md`).

So today: never edit the student's file (work on a copy), ask which file and which mechanism, run the checklist against
what you can measure, and say what you couldn't check. Don't write a review feature.
