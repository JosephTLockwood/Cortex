---
name: compare
description: Put the rough robots side by side on one page (pictures, animations, facts, what to prototype) so the team can choose what to build first. Use after two or more concepts exist.
model: haiku
argument-hint: "<game id> [concept names]"
---

# Compare

> **Where things are.** Docs, FeatureScript and tools are in the Cortex folder (`${CLAUDE_PLUGIN_ROOT}`, or the
> open folder when it is a Cortex checkout); paths like `docs/kickoff.md` are inside it. The person's work is in the
> open folder: `cortex.local.toml`, `games/`, `robots/`. Run a docs command
> `uv run python ...` as `./cx python ...` (no `./cx`: run `/cortex:setup`; in a Cortex checkout, `uv run` works as is).

1. The robots are the names in `$ARGUMENTS`, else every `.sc` file in `.cache/side_view/`. Ask if one belongs to another game.
2. `./cx python -m cortex.concept.moves compare A.sc B.sc ...` (several minutes: in the background). It checks every move again and
   writes `.cache/moves/compare.html`; open it for the user.
3. Say in a few lines, in inches: what each reaches, how tall it is, what hits, what it can't do. **Nothing is ranked**; the team
   decides. Guesses are called guesses.
4. If two are close, go through `docs/choosing.md` with them ("The way to decide"): differences under about 20 % are a tie.
5. Read out the prototype lists together: what several robots need comes first.
6. When the team picks, after prototypes: record it in `docs/decisions.md`, in the person's own folder.
