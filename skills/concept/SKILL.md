---
name: concept
description: Quick rough 3D robot in SolidCraft from a pitch, about 10 minutes, with every pickup and scoring position and its moves checked for collisions. Use to try an idea at kickoff.
model: opus
argument-hint: "<game id> <one-line pitch>"
---

# Concept (quick speed)

> **Where things are.** Docs and tools are in the Cortex folder (`${CLAUDE_PLUGIN_ROOT}`, or the open folder when
> it is a copy of Cortex); paths like `docs/kickoff.md` are inside it. The person's work is in the open folder:
> `cortex.local.toml`, `games/`, `robots/`. Run a docs command `uv run python ...` as `./cx python ...` (no `./cx`:
> run `/cortex:setup`; in a copy of Cortex, `uv run` works as is).

A rough robot to compare ideas, not to build from. Read `cortex.local.toml`, the team pack, `docs/kickoff.md` ("Days 2 to 5")
and the start of `cortex/concept/side_view.py`.

1. **Brief first.** If `games/<id>/briefs/<name>.md` doesn't exist, run `/cortex:brief` and wait for the answers.
2. **SolidCraft there?** `solidcraft --version` says 0.77.0. Missing or another version: say so and stop (`/cortex:setup`).
3. **Field.** If no field file draws this game yet, write it first; every idea shares it.
4. **Draw.** Copy the nearest example (the table in `docs/kickoff.md`) to `games/<id>/<name>.yaml` and `robots/<name>.py` (in a
   copy of Cortex, `cortex/concept/<name>.py`). Every size in the `.yaml` says where it comes from; a size not known yet starts with who settles it: `CHOOSE:` (us), `TEST:` (a prototype) or `MEASURE:`.
   Every pickup and scoring place in the brief is a position. Holds more than one piece: start from `hoarder.py`. List in `PROTOTYPE` what the drawing can't settle.
5. **Build**: `./cx python -m cortex.concept.side_view build --game <id> --idea <name>`. The 3D must be within 0.01 in of the
   sketch in every position.
6. **Check**: `./cx python -m cortex.concept.side_view check FILE.sc`, then `./cx python -m cortex.concept.moves check FILE.sc` (a
   few minutes, 25 with many game pieces: in the background; it says how far it is). Fix the drawing, not the check. Check the moves again after any change of size.
7. **Look** at `./cx python -m cortex.concept.side_view pictures FILE.sc` yourself before showing it.
8. **Dial it in** (`docs/dial_in.md`): write its goals, limits, ranges and weights in the `.yaml` (copy the nearest robot's, ask the
   person what is good enough), then `./cx python -m cortex.concept.dial --game <id> --idea <name>` (about 10 minutes: in the
   background). Go through the page with them: they choose what to change. Run it again, and stop by the stop rule on that page.
9. **Report** in inches, first line first: does it reach every place in the brief and move without hitting itself or the field?
   Then what it can't do, the tight spots, which sizes are guesses, and what to prototype. Give the `.sc` file to open and say
   that `show` in Parameters picks the position. Ask any question that came up, with the default you took.
10. **Once the idea is picked**, before any real part: try to break it by `docs/rough_check.md`. Offer it; it wants a fresh session or
   helper that didn't draw the robot. Don't compare with other teams' robots, here or in any step above.

Never say an idea works because it is drawn: grip, squeeze and how a piece flies are for a prototype. Next: `/cortex:compare`.
