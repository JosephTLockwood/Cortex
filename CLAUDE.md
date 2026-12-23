# Cortex

An FRC robot CAD flow for Hemlock Gray Matter (FRC 5712). **The robot is designed in Onshape**, driven through the
browser (Claude in Chrome) with FeatureScript from `featurescript/` and Python tools run with `uv`.
People read `README.md`; this file is for you.

**Code and work are two folders.** This folder (the plugin, or a checkout) holds docs, FeatureScript and tools;
paths in the docs are inside it. The person's work folder (the session's folder, the one with `cortex.local.toml`)
holds settings, `games/`, `featurescript/concepts/` and `tests/concept/data/`; `cortex/paths.py` finds it. Run a
docs command `uv run python ...` from the work folder as `./cx python ...` (the startup hook writes `./cx`).

**First, read `cortex.local.toml`** (personal, git-ignored): `[team] number` picks the team pack `teams/<number>/`,
`[onshape] work_document` is the document to build in. Missing: copy `cortex.example.toml` and ask the team number
(`/cortex:setup`). `work_document` empty: ask which document, write its URL there before touching Onshape. **Never
fall back to a document named in `docs/`, this file or a team pack, and never build in an example or the library.**
The pack's `team.toml`, `standards.md`, `inventory.yaml` and `examples.yaml` win over any 5712 number in `docs/`.

**The flow is changing (2026-12-21):** rough concepts are moving to SolidCraft; the real robot stays in Onshape. Work
follows the steps in `docs/plan.md`. The concept skills and `docs/kickoff.md` still describe the old Onshape flow until
step S9. Never put a rough Cortex Library block in a real design.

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
`concept` (quick 3D block), `compare` (side by side), `master` (skeleton sketch, planned), `detail` (one mechanism),
`review` (check a student's CAD, planned), `checklist` (finished mechanism). Each loads only the docs it needs.
Not using the skills: `docs/kickoff.md` is the flow, `docs/playbook.md` drives the page, `docs/capabilities.md` says
which tool does each job, `docs/commands.md` has the commands, file map and FeatureScript rules, `docs/plan.md` the
to-do list.
