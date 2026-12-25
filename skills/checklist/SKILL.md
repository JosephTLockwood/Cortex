---
name: checklist
description: Run the mechanism checklist once on a finished mechanism (intent, completeness, motion, records) and write down what is left open. Use when a mechanism is built, not during the build.
model: haiku
argument-hint: "<mechanism name>"
---

# Checklist

> **Where things are.** Docs and tools are in the Cortex folder (`${CLAUDE_PLUGIN_ROOT}`, or the open folder when
> it is a copy of Cortex); paths like `docs/kickoff.md` are inside it. The person's work is in the open folder:
> `cortex.local.toml`, `games/`, `robots/`. Run a docs command `uv run python ...` as `./cx python ...` (no `./cx`:
> run `/cortex:setup`; in a copy of Cortex, `uv run` works as is).

Once per finished mechanism, never during the build (`real_check` is the check then). The list is
`docs/mechanism_checklist.md`; read it, don't paraphrase it from memory.

1. Ask which mechanism (`$ARGUMENTS`) and where its files are (`robots/<mechanism>.py` and, by default,
   `.cache/real/<mechanism>/`).
2. Run `./cx python -m cortex.concept.real_check <mechanism> FILE.sc --full`.
3. Copy the list into the mechanism's notes or the commit message. Read the check's output, `parts.csv` and the
   mechanism file. Tick a line only with a number or a quote behind it.
4. Lines that need eyes (top and front views against the requirements, a mentor's look) are for a person: say which,
   and don't tick them.
5. Write every open line and why. List the missing part numbers.

Change nothing in the design while doing this. Report: ticked, open, needs a person.
