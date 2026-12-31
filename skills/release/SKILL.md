---
name: release
description: Turn a checked mechanism into what the shop needs, in order. STEP file, cut files, print files, parts list and build steps, after a mentor has signed off. Use when the team is ready to cut, print and order.
model: opus
argument-hint: "<mechanism>"
---

# Release

> **Where things are.** `CORTEX` is the Cortex folder: `${CLAUDE_PLUGIN_ROOT}`, or the open folder when it is a copy of
> Cortex. `docs/`, `reis/` and `teams/` are inside it. The person's work is in the open folder: `cortex.local.toml`, `games/`,
> `robots/`. Run a tool as `./cx python ...`. Read `CORTEX/CLAUDE.md` first.
>
> **First time here?** If `cortex.local.toml` or `./cx` is missing, or the startup line says "setup needed", do
> `CORTEX/skills/setup/SKILL.md` now, before anything else, then carry on with what was asked. Don't send the person off to run it.

The rulebook's section 10 (`reis/frc-robot-rulebook/SKILL.md`) is the base. In this order:

1. **Sign-off.** `/cortex:check` was run on this version and every "fail" is fixed or accepted by name. **Ask which mentor looked at it**,
   and write name and date in the design log. No mentor, no files marked for cutting.
2. **One piece first.** Cut the part everything else hangs on, in wood on the laser, and try the real motor, bearing and tube on it. Fix the
   model, then cut metal.
3. **Files**, from 3D Builds, one mechanism at a time: DXF for each plate (material, thickness and count in its name), STL or 3MF for each
   print (material, which way up, count), and STEP of the whole. Open the STEP in the CAD program the team uses, and measure one hole and
   the overall size there. Don't send a file you haven't opened.
4. **Parts list**: maker's number, count, link, and what is on hand (the team's `inventory.yaml` first). Never guess a number.
5. **Build steps**, on the bench first, then onto the robot; and how to take out each motor.
6. **First power-up**: wheels off the ground, low current limits, one mechanism at a time, a hand on the main breaker.
7. **Measure the real one.** Weigh it and measure what was a guess; the numbers go back into the pack and the sketch as measured.

Say with every file that someone qualified should check it before it is made.
