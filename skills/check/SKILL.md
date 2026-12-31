---
name: check
description: Check a built 3D robot or mechanism, or a student's CAD file, for clashes, strength, motors, battery, weight, rules, service and safety, and list what fails. Changes nothing. Use after a build or a round of changes, and before release.
model: opus
argument-hint: "<robot or mechanism>"
---

# Check

> **Where things are.** `CORTEX` is the Cortex folder: `${CLAUDE_PLUGIN_ROOT}`, or the open folder when it is a copy of
> Cortex. `docs/`, `reis/` and `teams/` are inside it. The person's work is in the open folder: `cortex.local.toml`, `games/`,
> `robots/`. Run a tool as `./cx python ...`. Read `CORTEX/CLAUDE.md` first.
>
> **First time here?** If `cortex.local.toml` or `./cx` is missing, or the startup line says "setup needed", do
> `CORTEX/skills/setup/SKILL.md` now, before anything else, then carry on with what was asked. Don't send the person off to run it.

Look for the design in `robots/` here and among the person's artifacts, nowhere else on the computer. Not there: ask which one.

Each line gets **pass, fail or not checked**, with the number behind it. "Not checked" is an honest answer; a pass without a number is
not. Change nothing in the design meanwhile: report, and let the user choose what to fix.

1. **Reis's checks**: section 9 of `reis/frc-robot-rulebook/SKILL.md`, the ten in `reis/cad-design-style/SKILL.md`, and
   `reis/robot-workflow/tools/finished.py` for a whole robot (his file layout only).
2. **Ours on top** (`docs/tools.md`):
   - Every pickup and scoring place in the brief is reached, with the real-size piece in it.
   - The 5 to 10 parts that carry load are at least twice as strong as needed, and the worst one has had a stress test.
   - Battery, main breaker and motor heat over a whole match: `./cx python -m cortex.calc.power`.
   - The battery is beside the power hub and comes out by itself. The weight is given without it.
   - Pinch points, chains, spinning wheels, springs and arms that can fall: each named, with what is meant to keep hands away, and a way to
     hold a raised arm while someone works under it.
   - Every guess is listed, and which of them a prototype has settled.
3. **A student's own CAD**: work on a copy of their STEP file (3D Builds can import it). It comes without joints, so motion is "not
   checked" unless you measure the pivots. Say what differs from the sketch and the rules in inches, kindly, most important first.

Best done in a session that didn't build it: the one that drew it sees what it meant to draw. Start slow checks at the same time, not one
after another. Report first what would stop the robot working, then what would break, then the rest, then what only a person can check.
