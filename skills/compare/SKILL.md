---
name: compare
description: Put the quick concepts side by side from their recorded CX lines (fly, rate, capability) and read the numbers aloud so the team can pick. Use after two or more concepts exist.
model: haiku
argument-hint: "<game id> [concept names]"
---

# Compare

> **Where things are.** Docs, FeatureScript and tools are in the Cortex folder (`${CLAUDE_PLUGIN_ROOT}`, or the
> open folder when it is a Cortex checkout); paths like `docs/kickoff.md` are inside it. The person's work is in the
> open folder: `cortex.local.toml`, `games/`, `featurescript/concepts/`, `tests/concept/data/`. Run a docs command
> `uv run python ...` as `./cx python ...` (no `./cx`: run `/cortex:setup`; in a Cortex checkout, `uv run` works as is).

Read-only: it works from `tests/concept/data/<name>_cx.txt`, never from Onshape, so nothing here edits a document.
Commands and flags: `docs/commands.md`; the method is `docs/kickoff.md`, "Compare, all from the CX files" and "By day 7".

1. List the concepts (`$ARGUMENTS`, else every `*_cx.txt`) and the game's markers (`field --game <id>`).
2. Shooters: `fly --game <id> --target <marker> --file <cx>` and `rate ... --file <cx>`. Arms and elevators:
   `capability --game <id> a_cx.txt "b_cx.txt=Label" ...` (slow: run it in the background). For a shooter every
   `capability` cell is "-".
3. One table, inches: per concept, what it reaches (front and back), range, stow height, weight (say `capability`
   leaves out bumpers and battery), cycle time, warnings. **Nothing is ranked or passed**; the team decides.
4. Point at the Pose dropdown in each Part Studio for the visual comparison. No HTML page.
5. When the team picks: record it in `docs/decisions.md` with the concept file and Onshape link, and write the
   prototype list (every ESTIMATED row in the pack's `assumptions.md` it leans on, plus the "to prototype"
   warnings on its `CX` lines).

Estimated numbers are labelled estimated. Next: prototype, then `/cortex:master`.
