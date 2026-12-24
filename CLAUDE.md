# Cortex

An FRC robot CAD flow for Hemlock Gray Matter (FRC 5712). **Rough robots are drawn in SolidCraft** by Python
(`cortex/concept/side_view.py`, run with `uv`). **Real mechanisms** are being built there too; where the 2027 robot is
built is decision D in `docs/plan.md`. Until then Onshape stays ready as the fallback, driven through the browser
(Claude in Chrome) with FeatureScript from `featurescript/`. People read `README.md`; this file is for you.

**Code and work are two folders.** This folder (the plugin, or a checkout) holds docs, FeatureScript and tools;
paths in the docs are inside it. The person's work folder (the session's folder, the one with `cortex.local.toml`)
holds settings, `games/`, `robots/` (its rough robots' drawing files), `featurescript/concepts/` and
`tests/concept/data/`; `cortex/paths.py` finds it. Run a
docs command `uv run python ...` from the work folder as `./cx python ...` (the startup hook writes `./cx`).

**First, read `cortex.local.toml`** (personal, git-ignored): `[team] number` picks the team pack `teams/<number>/`,
`[onshape] work_document` is the document to build in. Missing: copy `cortex.example.toml` and ask the team number
(`/cortex:setup`). `work_document` empty: ask which document, write its URL there before touching Onshape. **Never
fall back to a document named in `docs/`, this file or a team pack, and never build in an example or the library.**
The pack's `team.toml`, `standards.md`, `inventory.yaml` and `examples.yaml` win over any 5712 number in `docs/`.

**Work follows the steps in `docs/plan.md`** (new 2026-12-23), in order. Never put a rough shape, from SolidCraft or the
Cortex Library, in a real design: only its sizes go over. At most two SolidCraft processes at once.

## Rules that always hold

- **Onshape REST only through the page's own sign-in** (2026-12-20): `fetch('/api/v17/...')` from an Onshape tab
  costs no API allowance (tested: 5 calls, the counter didn't move). Never API keys, OAuth apps or the API Explorer's
  Authorize (those count). Read anything of ours; write only in `work_document`; never sweep public documents.
  Never ask for or type a password.
- **Ask, don't guess.** Write the brief (`docs/brief_template.md`) and ask its open questions before a concept or a
  detail; ask anything ambiguous found mid-build too, with the default you'd take.
- **Downloads need the user's OK**: name, source URL and size first.
- Inches in reports. Don't edit documents other sessions use; when in doubt, make a new Part Studio.

## Skills (plugin `cortex`, in `skills/`)

`/cortex:setup` once; then `kickoff` (game to field and ideas), `brief` (understand a pitch, ask questions),
`concept` (rough robot in SolidCraft), `compare` (side by side), `master` (skeleton sketch, planned), `detail` (one
mechanism with real parts: SolidCraft, or Onshape as the fallback),
`review` (check a student's CAD, planned), `checklist` (finished mechanism). Each loads only the docs it needs.
Not using the skills: `docs/kickoff.md` is the flow, `docs/kickoff_onshape.md` the old one, `docs/playbook.md` drives Onshape's page, `docs/capabilities.md` says
which tool does each job, `docs/commands.md` has the commands, file map and FeatureScript rules, `docs/plan.md` the
to-do list.
