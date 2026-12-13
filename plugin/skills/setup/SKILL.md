---
name: setup
description: One-time Cortex setup for a new machine or team. Checks Git, uv, Chrome and the Claude in Chrome extension, writes cortex.local.toml (team number, Onshape work document), runs the tests. Use first, or when a session reports a missing setting.
model: haiku
argument-hint: "[team number]"
---

# Cortex setup

Do these in order; stop and say plainly what is missing. Each step is checked, not assumed.

1. **Tools.** Run `git --version` and `uv --version`. Missing: tell the user to run `setup.ps1` in the Cortex folder
   (PowerShell: `powershell -ExecutionPolicy Bypass -File setup.ps1`), then start a new session. Don't run winget
   yourself.
2. **Python environment.** `uv sync --extra concept`, then `uv run pytest` (a few minutes; run it in the background).
   Report the pass count. Failures: show the first failing test and stop.
3. **Settings.** If `cortex.local.toml` is missing, copy `cortex.example.toml` to it. Ask the team number (`$ARGUMENTS`
   if given) and write it. Check `teams/<number>/` exists; if not, copy `teams/5712/` and ask the user to fill it in
   (`docs/team_pack.md`). Never invent a team's motors, perimeter or part prefix.
4. **Onshape document.** If `[onshape] work_document` is empty, ask which document to build in (full URL,
   `.../documents/<id>/w/<workspace id>`; a new one is made in `docs/kickoff.md`, kickoff step 7) and write it. Never
   use a document named in `docs/` or the library.
5. **Browser.** Check the Claude in Chrome tools are present (load them with ToolSearch if deferred). Missing: ask the
   user to install the Claude in Chrome extension and FRCShaper (`SETUP.md`, step 2), keep FRCShaper on Imperial, and
   sign in to Onshape in Chrome. Never ask for or type a password.
6. **File server.** The SessionStart hook starts `tools/fs_serve.py` on port 8765. Check
   `http://127.0.0.1:8765/onshape_page.js` answers (`curl`); if not, run `uv run python tools/fs_serve.py` in the
   background.
7. **Game data.** `uv run python -m cortex.concept games` lists the packs. Field STEPs and manuals are git-ignored:
   if the active game lacks them, say so; downloads (`fetch`) need the user's OK first (name, URL, size).
8. **Library.** Open Cortex Library once in Chrome (`[onshape] library_document`, version in `docs/pins.md`) to prove
   the sign-in works. Don't edit it or make versions.

End with one short list: what is ready, what the user still has to do, and the next command (`/cortex:kickoff` or
`/cortex:concept`).
