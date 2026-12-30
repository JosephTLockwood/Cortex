---
name: setup
description: One-time Cortex setup on a new laptop. Installs what's missing (Git, uv, SolidCraft), makes the open folder a Cortex work folder with team 5712's defaults, and gets the Python tools ready. Use first, or when the startup line says this isn't a work folder.
model: haiku
argument-hint: "[team number, default 5712]"
---

# Cortex setup

The Cortex code is at `${CLAUDE_PLUGIN_ROOT}` (read only; the plugin replaces it on update). The folder open in this
session becomes the person's **work folder**: their settings and their robots. Defaults are team 5712's: don't ask
what the team pack already says (motors, frame, modules, rules). Ask nothing else unless a step needs it. Check each
step; say plainly what is missing.

1. **Git and uv** (uv runs the Python tools). Run `git --version` and `uv --version`.
   - Missing on Windows: say you'll install it with winget and ask once for both, then run
     `winget install --id Git.Git -e --accept-package-agreements --accept-source-agreements` and/or
     `winget install --id astral-sh.uv -e --accept-package-agreements --accept-source-agreements`. On a Mac:
     `brew install git uv`, or uv's installer page https://docs.astral.sh/uv/ (ask first).
   - After installing, the computer finds them only in new sessions: tell the user to start a new session in this
     folder and run `/cortex:setup` again.
2. **Work folder.** If the folder has no `cortex.local.toml`:
   `uv run --project "${CLAUDE_PLUGIN_ROOT}" python -m cortex.paths --init .` (add `--team N` only if the user named
   another team in `$ARGUMENTS`). It writes the settings, copies the game packs and a short CLAUDE.md. A team with no
   pack yet: copy `teams/5712/` from the Cortex folder to `teams/<N>/` here and fill it in (`docs/team_pack.md`).
   An existing folder: `--init .` again only adds what's missing; it never overwrites.
3. **Launcher.** Run the startup hook once: `bash "${CLAUDE_PLUGIN_ROOT}/hooks/session-start.sh"`. It writes `./cx`,
   a short command that runs Cortex's tools from this folder. From now on every docs command `uv run python ...` is
   run as `./cx python ...`. Then `./cx python -m cortex.concept games` (the first run installs the Python packages:
   a minute or two). Report the game packs listed.
4. **SolidCraft 0.77.0**, the same version on every computer. `solidcraft --version`. Missing, or another version: ask
   the user to download it from https://github.com/tangency-labs/solidcraft/releases/tag/v0.77.0 (Windows:
   `solidcraft-0.77.0-windows-x64.msi`; Mac: `solidcraft-0.77.0-macos-universal.dmg`) and to say no to its updates.
   On a Mac the tools are untried: set `SOLIDCRAFT_CLI` to its `solidcraft-cli` if it isn't found. Prove it draws:
   `./cx python -m cortex.concept.side_view build --game crescendo_2024 --idea low_arm`, then have the user open the
   file it names.
5. **Updates.** Tell the user once: to get Cortex updates automatically, turn on auto-update for the `cortex`
   marketplace (`/plugin`, Marketplaces); otherwise `/plugin marketplace update cortex`.

End with one short list: what is ready, what the user still has to do, and the next command (`/cortex:kickoff` or
`/cortex:concept`).
