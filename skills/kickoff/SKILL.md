---
name: kickoff
description: Game announcement to a ready game pack and a numbered list of idea groups. Use on kickoff day, or when a new game needs its manual, field, markers and Onshape document.
model: sonnet
argument-hint: "<game id or name>"
---

# Kickoff

> **Where things are.** Docs, FeatureScript and tools are in the Cortex folder (`${CLAUDE_PLUGIN_ROOT}`, or the
> open folder when it is a Cortex checkout); paths like `docs/kickoff.md` are inside it. The person's work is in the
> open folder: `cortex.local.toml`, `games/`, `featurescript/concepts/`, `tests/concept/data/`. Run a docs command
> `uv run python ...` as `./cx python ...` (no `./cx`: run `/cortex:setup`; in a Cortex checkout, `uv run` works as is).

Read `cortex.local.toml` and the team pack first (`CLAUDE.md`). Then follow `docs/kickoff.md`, "Days 1 to 2" and
"Days 2 to 5"; don't restate it here. The game is `$ARGUMENTS` (ask if empty; `./cx python -m cortex.concept games`
lists the packs).

1. **Pack.** Start from the fullest existing pack. A pack with its field STEP and manual skips ahead; one with
   markers skips again (`docs/kickoff.md`, first paragraph of "Days 1 to 2").
2. **Downloads need the user's OK.** Before `fetch`, say the file name, source URL and size, and wait for yes.
3. **Numbers are cited, estimated or measured.** `validate --all --quotes` must pass. A marker for every target and
   every pickup (`mark`, then `field` to check).
4. **Show the game** on one screen: `./cx python -m cortex.concept brief --game <id>`, with the team pack's
   standards and examples. Read it out with the students.
5. **Work document** (kickoff step 7): the user makes it in Onshape; you write its URL into `cortex.local.toml`.
6. **Ideas.** Students fill the survey. When they paste the ideas, number them in `games/<id>/ideas.md`, group them by
   mechanism family, one concept per group, and keep one concept outside the library. Show the groups and let the
   user fix them. No requirement lists: geometry first.
7. **Next.** For each group, `/cortex:brief`, then `/cortex:concept`.

Geometry only. No finished robot design is kept; nothing here builds in Onshape.
