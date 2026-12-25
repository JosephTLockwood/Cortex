---
name: brief
description: Turn a one-line robot pitch into a written brief with numbered open questions, and ask them before anything is built. Use before every concept or detail.
model: opus
argument-hint: "<game id> <one-line pitch>"
---

# Brief

> **Where things are.** Docs, FeatureScript and tools are in the Cortex folder (`${CLAUDE_PLUGIN_ROOT}`, or the
> open folder when it is a Cortex checkout); paths like `docs/kickoff.md` are inside it. The person's work is in the
> open folder: `cortex.local.toml`, `games/`, `robots/`. Run a docs command
> `uv run python ...` as `./cx python ...` (no `./cx`: run `/cortex:setup`; in a Cortex checkout, `uv run` works as is).

Nothing is built until the user has answered or said "take the defaults". Read `cortex.local.toml`, the team pack
(`teams/<number>/`: standards, inventory, examples, `mode`) and `docs/brief_template.md`; `docs/brief_example.md` is a
filled one.

1. Run `./cx python -m cortex.concept brief --game <id>` so the rules, pieces, scoring and markers are in front of
   you. Check `examples.yaml` for a pinned Onshape example of something like the pitch and look at it.
2. Copy `docs/brief_template.md` to `games/<id>/briefs/<name>.md` (make the folder; `<name>` is the concept file's
   name). Fill "What I understood" from the pitch (`$ARGUMENTS`): **every piece's pickup and every piece's scoring**
   (if the pitch leaves one out, that is a question), poses, frame, motors (only the pack's), COTS or custom, the
   limits that bite.
3. Fill **Goals**: the targets and pickups, how many pieces it holds and the height (a trench, the start height); no times or weights (kickoff is geometry). Ask any
   you set beyond what the pitch says, with your default.
4. Fill **Decisions**, one row for each choice that would give a different robot, by `docs/choosing.md`: two or three options from
   the game and the pitch, each with its riskiest part. Don't look up or name other teams' robots. A row you can't settle is a question.
5. Write the numbered open questions, each with the default you would take and why.
6. **Ask them in chat and stop.** Wait for answers or "take the defaults". Stop on anything that changes what the
   robot does (what it picks up or scores, the mechanism, the team's rules); a size found by trying (beam length,
   pivot spot, travel) can wait, listed with what failed.
7. Write the answers into the brief. Briefs are git-ignored; they live with the game's pack.

Questions that come up later go back into the brief and are asked, never guessed. Next: `/cortex:concept`.
