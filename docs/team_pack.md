# Team packs

A team pack is a folder, `teams/<number>/`, with what a team shares: its robot facts, its design rules, the parts it
uses and its worked examples. Claude reads it before designing (`CLAUDE.md`), so it decides less from scratch and
designs the way the team builds. Packs are committed, so teams can share and copy them. What is personal (which team
you are on, the document you are building in) stays in your `cortex.local.toml`.

## Make one

1. Copy `teams/5712/` to `teams/<your number>/` and set `[team] number` in your `cortex.local.toml` to it.
2. **`team.toml`**: team name and part-number prefix, the Onshape workspace you sign in to, the Cortex Library
   version to import (`docs/pins.md`; the library is public), robot facts (motors, controller, frame, modules,
   fabrication) and `[design] mode`: `custom` (bespoke plates and printed parts) or `cots` (tube and COTS mechanisms
   only; not built yet, `docs/plan_onshape.md`).
3. **`standards.md`**: your rules, each with its reason, so Claude can judge a case it doesn't cover. Start from
   5712's and change what differs: fasteners, bearings and shafts, materials, how you make parts, CAD conventions.
4. **`inventory.yaml`**: preferred parts by role (`bearings`, `standoffs`, `belts`, `pulleys`, `wheels`, `tube`...),
   each `{part: <vendor part number>, what: <description>}`, with `lengths`, `note` and `on_hand: true/false` where
   they help. Only list what you'd want a design to reach for first; Claude says when it has to go outside the list.
5. **`examples.yaml`**: your own Onshape assemblies to copy from (a bearing block, an elevator stage, a tube intake):
   `name`, `use_for` (one line: when to look at it), `document`, `version` (make a version in Onshape and use its
   id, so the example can't move), `element`. A document with no version yet may give `workspace` instead. The
   document must be readable by whoever uses the pack: public, or shared with them.
6. `uv run pytest tests/test_config.py`: checks every pack (all files there, ids well formed, no discontinued part).

## How Claude uses it

- The brief (`docs/brief_template.md`) restates the pack's mode, motors and frame, and asks before going against a
  standard.
- Parts come from `inventory.yaml` first; gaps are sized to its stock lengths.
- Before designing a mechanism, it opens the closest example in `examples.yaml`.
- Custom part numbers use the pack's `part_prefix`. (The FeatureScript worked examples still write `5712-27-...`
  themselves; reading the pack from FeatureScript is on `docs/plan_onshape.md`.)
