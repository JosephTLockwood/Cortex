---
name: setup
description: One-time Cortex setup on a new computer. Checks for Git, uv and Node, installs what is missing with the person's OK, and makes the open folder a Cortex work folder. The other commands do this by themselves the first time; use it alone to get a computer ready ahead of time.
model: haiku
argument-hint: "[team number, default 5712]"
---

# Cortex setup

Cortex is at `${CLAUDE_PLUGIN_ROOT}` (read only: an update replaces it). The open folder becomes the person's **work folder**. Team
5712's settings are the default, so don't ask what they already say. Check each step, and say plainly what is missing. No CAD program is
needed.

Came here from another command: say in one line that this computer or folder gets set up first, do only the steps that are missing, and go
straight back to what was asked.

1. **Three free programs.** `git --version`, `uv --version` (it runs our sums), `node --version` (18 or later: it runs the sketch and the
   3D tools). Say which are missing and ask once for all of them. Then:
   - Windows: `winget install --id Git.Git -e`, `winget install --id astral-sh.uv -e`, `winget install --id OpenJS.NodeJS.LTS -e`, each
     with `--accept-package-agreements --accept-source-agreements`. Mac: `brew install git uv node`.
   - The computer finds them only in new sessions: ask for a new session in this folder and the same command again. Give
     them that command to copy, with their own words in it.
2. **Work folder.** Name the open folder. If it is the home folder, Desktop, Documents or Downloads itself, or holds a different project,
   ask before using it, and suggest a new folder. No `cortex.local.toml` here: `uv run --project "${CLAUDE_PLUGIN_ROOT}" python -m cortex.paths --init .` (`--team N`
   only if `$ARGUMENTS` names another team). It never overwrites. A team without a pack: copy `teams/5712/` from Cortex to `teams/<N>/`
   here and fill it in (`docs/team_pack.md`).
3. **Launcher.** `bash "${CLAUDE_PLUGIN_ROOT}/hooks/session-start.sh"` writes `./cx`. Then `./cx python -m cortex.game games`; the first
   run installs the Python packages, a minute or two. Report the games it lists.
4. **Claude's artifacts.** Check that you have the tools to publish an artifact and that **3D Builds** is among the artifact types. If
   not, say so: the sums and the sketch still work (the sketch then opens as a file), the 3D step doesn't.
5. **Prove it.** `node "${CLAUDE_PLUGIN_ROOT}/reis/robot-sketch/tools/sketch.cjs" new robots/try.json --name Try --length 26 --width 26`,
   then `check` on that file.
6. **Updates.** Say once: turn on auto-update for the `cortex` marketplace (`/plugin`, Marketplaces).

End with what is ready, what the person still has to do, and the next command: `/cortex:kickoff`, or `/cortex:sketch` with an idea. If another command
started this, skip that and carry on with it.
