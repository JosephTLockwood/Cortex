---
name: review
description: (Planned) Check a student's hand-made CAD for a mechanism against the concept and the team's standards. Use when students CAD a mechanism themselves.
model: sonnet
disable-model-invocation: true
---

# Review (stub)

> **Where things are.** Docs, FeatureScript and tools are in the Cortex folder (`${CLAUDE_PLUGIN_ROOT}`, or the
> open folder when it is a Cortex checkout); paths like `docs/kickoff.md` are inside it. The person's work is in the
> open folder: `cortex.local.toml`, `games/`, `featurescript/concepts/`, `tests/concept/data/`. Run a docs command
> `uv run python ...` as `./cx python ...` (no `./cx`: run `/cortex:setup`; in a Cortex checkout, `uv run` works as is).

**Not built yet.** The aim: read a student's part studio or assembly in Onshape as text, compare it with the chosen
concept's numbers, the team's `standards.md` and `docs/mechanism_checklist.md`, and list what differs, in inches,
without changing their document.

What exists today:

- `docs/mechanism_checklist.md` (`/cortex:checklist`) is the review list for a finished mechanism.
- `docs/playbook.md` says how to read a page as text (Parts list, notices); screenshots only for 3D picks.
- Onshape's own interference and FRCShaper's assembly check (`shift+L`) are the automatic checks.

So today: read only, never edit a student's document, ask which document and which mechanism, run the checklist
against what you can read as text, and say what you couldn't check. Don't write a review feature.
