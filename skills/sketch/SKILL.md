---
name: sketch
description: Turn a one-line robot idea into a to-scale, moving 2D sketch in a Claude artifact, with every pickup and scoring position checked. Use for every new robot or mechanism idea, before any 3D, and to change a sketch.
model: opus
argument-hint: "<game id> <one-line idea>"
---

# Sketch

> **Where things are.** `CORTEX` is the Cortex folder: `${CLAUDE_PLUGIN_ROOT}`, or the open folder when it is a copy of
> Cortex. `docs/`, `reis/` and `teams/` are inside it. The person's work is in the open folder: `cortex.local.toml`, `games/`,
> `robots/`. Run a tool as `./cx python ...`. Read `CORTEX/CLAUDE.md` first.
>
> **First time here?** If `cortex.local.toml` or `./cx` is missing, or the startup line says "setup needed", do
> `CORTEX/skills/setup/SKILL.md` now, before anything else, then carry on with what was asked. Don't send the person off to run it.

Pivots, lengths and packing are settled here, where a change takes seconds. **Nothing is built in 3D before the user says yes to a sketch.**

1. **Understand it.** `./cx python -m cortex.game brief --game <id>`, the team pack, and `docs/brief_template.md`. Write
   `games/<id>/briefs/<name>.md`: every piece's pickup and every piece's scoring, the positions, the goals, and numbered questions with
   the default you'd take. **Ask them and stop**, until they answer or say "take the defaults". Never fill a gap in silence.
2. **Work it out.** Follow the game piece from where it comes in to where it leaves: what holds it, what moves it, what drives that.
   Then look at two or three good robots that solved the same problem, as `reis/frc-robot-rulebook/SKILL.md` section 11 says: what each did,
   why it worked, and whether it suits our shop. Name the team an idea came from. **Designing for a past game: nothing from robots of that year**
   (`docs/rules.md`).
   The sums, when a choice hangs on one: `docs/tools.md`.
3. **Draw it** with `reis/robot-sketch/SKILL.md`: side, front and top; each joint and its travel; a position for every line of the brief;
   the piece in each; the field element; the season's limits; the battery beside the power hub. Files go in `robots/<name>/`.
4. **Check it.** `sketch.cjs check` until no FIX line is left, and every joint through its whole travel. Then look at a picture of each
   position yourself.
5. **Show it and stop.** One page holds all of the user's sketches: look for theirs before you publish a new one. Say in inches what it
   reaches, how much room is left at the tightest spot, one other way to do it, and which numbers are guesses. They can drag it, type a
   size, or write on it; answer notes as the sketch skill says.
6. **Several ideas**: same width, rollers and motors, or you compare the drawing and not the idea. Rank nothing; the team picks one or
   two (`docs/choosing.md`).
7. **Prototype list**: for each guess that could sink the idea, what to build, how many tries, and where the number goes
   (`games/<id>/prototypes/`). Wood, laser-cut, this week. A measured number goes back into the sketch, marked measured.

Next, after their yes: `/cortex:build`.
