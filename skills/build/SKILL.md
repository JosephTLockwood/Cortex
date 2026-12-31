---
name: build
description: Build an approved sketch as a full 3D robot or mechanism in a 3D Builds artifact, with the makers' own parts, that the user can open, move and take apart. Use after the user has said yes to a sketch, and for each round of corrections.
model: opus
argument-hint: "<sketch name> [mechanism]"
---

# Build

> **Where things are.** `CORTEX` is the Cortex folder: `${CLAUDE_PLUGIN_ROOT}`, or the open folder when it is a copy of
> Cortex. `docs/`, `reis/` and `teams/` are inside it. The person's work is in the open folder: `cortex.local.toml`, `games/`,
> `robots/`. Run a tool as `./cx python ...`. Read `CORTEX/CLAUDE.md` first.
>
> **First time here?** If `cortex.local.toml` or `./cx` is missing, or the startup line says "setup needed", do
> `CORTEX/skills/setup/SKILL.md` now, before anything else, then carry on with what was asked. Don't send the person off to run it.

No approved sketch: `/cortex:sketch` first. Its pivots, lengths and positions are exact here.

1. **Read** `reis/robot-workflow`, `reis/frc-robot-rulebook` and `reis/cad-design-style`, each its `SKILL.md`: they are the rules. Then
   `docs/rules.md` for our few changes, and the team pack. For wires `reis/robot-wiring`, for screws into prints `reis/printed-part-threads`.
2. **Open a 3D Builds artifact** (the artifact type of that name) and follow that type's own instructions on files, saving and who does
   the work. The same robot keeps the same artifact.
3. **Bought parts are the makers' own files**, never redrawn: `python CORTEX/reis/frc-parts/frcparts.py`. **Ask before it downloads**: say
   which parts, from which sites and how big, as far as the site tells. Keep them in the work folder, out of git. A part with no file
   goes in as a plain box named STAND-IN, and is named in your report.
4. **One mechanism at a time**, the one that decides the robot first. All shared numbers in one layout file. Alone it has to move through
   its whole travel before it is merged.
5. **Sums while you draw**, not after: ratios and belts, the parts that carry load (twice as strong as needed), the battery and motor heat
   (`docs/tools.md`). Lighten plates with `python -m cortex.calc.pockets`, but never by a load, bearing or motor.
6. **The whole robot**: electronics, the battery beside the power hub, belly pan, wires, bumpers.
   **Spend the slow checks well.** A plain build takes seconds and already lists overlaps, so use that while you work. The exact clash check
   (`no_collisions()`) and the stress tests take a minute or more each: once for each round, at the end, only for what changed.
7. **Look at pictures** from above, below and the side before you show anything. Does each part look like what it is? Is it held by something?
8. **Show it.** What it does, what is still a guess, what failed or wasn't checked, and the one choice that would change it most.
9. **Rounds.** Fix each correction everywhere it occurs, and write it in the design log, `design-log/design-log.md`: what was wrong and the rule it gives.

Never say it is safe or ready to cut. Next: `/cortex:check`.
