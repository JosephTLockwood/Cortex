---
name: kickoff
description: From the game announcement to a ready game pack and a numbered list of idea groups. Use on kickoff day, or when a new game needs its rules, field and target spots written down.
model: opus
argument-hint: "<game id or name>"
---

# Kickoff

> **Where things are.** `CORTEX` is the Cortex folder: `${CLAUDE_PLUGIN_ROOT}`, or the open folder when it is a copy of
> Cortex. `docs/`, `reis/` and `teams/` are inside it. The person's work is in the open folder: `cortex.local.toml`, `games/`,
> `robots/`. Run a tool as `./cx python ...`. Read `CORTEX/CLAUDE.md` first.
>
> **First time here?** If `cortex.local.toml` or `./cx` is missing, or the startup line says "setup needed", do
> `CORTEX/skills/setup/SKILL.md` now, before anything else, then carry on with what was asked. Don't send the person off to run it.

The game is `$ARGUMENTS` (empty: ask; `./cx python -m cortex.game games` lists the packs). Follow `docs/kickoff.md`.

1. **Game pack.** Copy the fullest pack and fill it from the manual. Every number is cited (page and exact words), estimated or measured.
   Say a download's name, address and size, and wait for a yes. `validate --all --quotes` has to pass.
2. **Targets and pickups.** One marker for each (`mark`), checked by `field`.
3. **Show the game** on one screen: `./cx python -m cortex.game brief --game <id>`. Read it with the students.
4. **Ideas**: the students', and ones from good robots of other years (`reis/frc-robot-rulebook/SKILL.md`, section 11), with the team's
   name. Number them in `games/<id>/ideas.md` and group them by how the
   piece moves. One sketch for each group, and one unlike all the others. Show the groups and let the user fix them.
5. **For the sketch tool**: this season's limits, the game piece and the field pieces, at real size, as `reis/robot-sketch/SKILL.md` says
   under "A new season". Put them in the work folder's copy of its `page/`, never in Cortex.

Next: `/cortex:sketch` for each group.
