---
name: checklist
description: Run the mechanism checklist once on a finished mechanism (intent, completeness, assembly, records) and write down what is left open. Use when a mechanism is built, not during the build.
model: haiku
argument-hint: "<mechanism name>"
---

# Checklist

> **Where things are.** Docs, FeatureScript and tools are in the Cortex folder (`${CLAUDE_PLUGIN_ROOT}`, or the
> open folder when it is a Cortex checkout); paths like `docs/kickoff.md` are inside it. The person's work is in the
> open folder: `cortex.local.toml`, `games/`, `featurescript/concepts/`, `tests/concept/data/`. Run a docs command
> `uv run python ...` as `./cx python ...` (no `./cx`: run `/cortex:setup`; in a Cortex checkout, `uv run` works as is).

Once per finished mechanism, never during the build (the `CX` lines are the check then). The list is
`docs/mechanism_checklist.md`; read it, don't paraphrase it from memory.

1. Ask which mechanism (`$ARGUMENTS`) and where it lives (document, `.fs` file).
2. Copy the list into the mechanism's notes or the commit message; read the `CX` lines, the Parts list and the
   `.fs` file as text. Tick a line only with a number or a quote behind it.
3. Lines that need eyes (top and front views against the requirements) are for a person: say which, and don't tick
   them.
4. Write every open line and why. List the "TBD" part numbers.
5. A surprise becomes a case in `featurescript/test_bench.fs` with its expected `CX` line.

Read-only on Onshape. Report: ticked, open, needs a person.
