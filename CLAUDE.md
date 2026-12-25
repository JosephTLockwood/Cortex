# Cortex

An FRC robot CAD flow for Hemlock Gray Matter (FRC 5712), **in SolidCraft only**. Rough robots are drawn by Python
(`cortex/concept/side_view.py`, run with `uv`); real mechanisms are drawn with the kit (`cortex/concept/kit.py`).
People read `README.md`; this file is for you. The lead is not a CAD person: plain words in pages and messages.

**Code and work are two folders.** This folder (the plugin, or a checkout) holds the docs and tools; paths in the docs
are inside it. The person's work folder (the session's folder, the one with `cortex.local.toml`) holds settings,
`games/` and `robots/` (its rough robots' and mechanisms' files); `cortex/paths.py` finds it. Run a docs command
`uv run python ...` from the work folder as `./cx python ...` (the startup hook writes `./cx`).

**First, read `cortex.local.toml`** (personal, git-ignored): `[team] number` picks the team pack `teams/<number>/`.
Missing: copy `cortex.example.toml` and ask the team number (`/cortex:setup`). The pack's `team.toml`, `standards.md`
and `inventory.yaml` win over any 5712 number in `docs/`.

**Work follows the steps in `docs/plan.md`**, in order.

## Rules that always hold

- **Ask, don't guess.** Write the brief (`docs/brief_template.md`) and ask its open questions before a concept or a
  detail; ask anything ambiguous found mid-build too, with the default you'd take.
- **Nothing rough goes into a real design**, from a rough robot or anywhere else: only its sizes go over.
- **At most two SolidCraft runs at once** on one computer. Cortex's commands keep to that; don't start more another way.
- **Stay on SolidCraft 0.69.1.**
- **Every number says where it came from**: measured, vendor or guessed. Geometry says whether it fits, physics whether
  a motor can do it, a prototype what the game piece does.
- **Ideas come from the game and the students**, never another team's robot (`docs/choosing.md`).
- **Downloads need the user's OK**: name, source URL and size first. Never ask for or type a password.
- Inches in reports. Don't edit a design another session is using.

## Skills (plugin `cortex`, in `skills/`)

`/cortex:setup` once; then `kickoff` (game to field and ideas), `brief` (understand a pitch, ask questions), `concept`
(rough robot), `compare` (side by side), `detail` (one mechanism with real parts), `checklist` (finished mechanism),
`review` (check a student's CAD, planned). Each loads only the docs it needs.

Without the skills: `docs/kickoff.md` is the flow, `docs/rough_check.md` tries to break a picked robot,
`docs/commands.md` has the commands and file map, `docs/plan.md` the to-do list.
