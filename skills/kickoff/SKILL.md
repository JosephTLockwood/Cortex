---
name: kickoff
description: Game announcement to a ready game pack and a numbered list of idea groups. Use on kickoff day, or when a new game needs its manual, field and markers.
model: sonnet
argument-hint: "<game id or name>"
---

# Kickoff

> **Where things are.** Docs and tools are in the Cortex folder (`${CLAUDE_PLUGIN_ROOT}`, or the open folder when
> it is a copy of Cortex); paths like `docs/kickoff.md` are inside it. The person's work is in the open folder:
> `cortex.local.toml`, `games/`, `robots/`. Run a docs command `uv run python ...` as `./cx python ...` (no `./cx`:
> run `/cortex:setup`; in a copy of Cortex, `uv run` works as is).

Read `cortex.local.toml` and the team pack first (`CLAUDE.md`). Then follow `docs/kickoff.md`, "Days 1 to 2" and
"Days 2 to 5"; don't restate it here. The game is `$ARGUMENTS` (ask if empty; `./cx python -m cortex.concept games`
lists the packs).

1. **Pack.** Start from the fullest existing pack. A pack with its field STEP and manual skips ahead; one with
   markers skips again (`docs/kickoff.md`, first paragraph of "Days 1 to 2").
2. **Downloads need the user's OK.** Before `fetch`, say the file name, source URL and size, and wait for yes.
3. **Numbers are cited, estimated or measured.** `validate --all --quotes` must pass. A marker for every target and
   every pickup (`mark`, then `field` to check).
4. **Show the game** on one screen: `./cx python -m cortex.concept brief --game <id>`, with the team pack's
   rules and parts. Read it out with the students.
5. **Ideas.** Students fill the survey. When they paste the ideas, number them in `games/<id>/ideas.md`, group them by
   mechanism family, one concept per group, and keep one that is unlike all the others. Show the groups and let the
   user fix them. No requirement lists: geometry first.
6. **Next.** For each group, `/cortex:brief`, then `/cortex:concept`.

Geometry only: will it reach and fit. How a piece behaves is for a prototype.
