# To do

The flow is `docs/kickoff.md`; reasons are in `docs/decisions.md`. Blocks aren't meant to cover every mechanism:
when a game needs one we don't have, the concept gets a rough custom block, built then.

## Rollout and flow (review of 2026-12-13; the flow is in `README.md`, "How designing goes")

Decided: Cortex ships as a Claude plugin for the desktop app's Code tab; two speeds, `/concept` (quick 3D block, about
10 min) and `/detail` (one mechanism per session on a master sketch, replacing its block); 2D is Claude's geometry
search in Python, not a drawing for people; no Onshape API, the FeatureScript MCP included; buy commodity parts (WCP
rollers, MK5n, a WCP in-tube elevator), design the superstructure; nesting and the AdvantageScope export are human
steps. Open: seats and the 18+ account rule (school), a shared comparison page, how much detail students CAD by hand.
Each workstream below is its own session on its own branch, merged when done.

- [x] **Plugin** (2026-12-13; not yet tried in the desktop app; since 2026-12-14 the repo root is the plugin and
      mentors work in a work folder of their own, `cortex/paths.py`, no clone, `/cortex:setup` installs Git and uv
      with team 5712's defaults): `.claude-plugin/` marketplace + plugin in this repo; skills `setup`, `kickoff`, `brief`, `concept`,
      `compare`, `master`, `detail`, `review`, `checklist`, each loading only the docs it needs; CLAUDE.md cut to about
      30 lines; SessionStart hook (start `fs_serve`, check `cortex.local.toml` and uv); committed
      `.claude/settings.json` allowlist (`uv run`, git read commands, browser tools); `README.md` becomes the guide for
      people (flow, setup, how to ask), separate from Claude's instructions.
- [x] **Geometry search**: `python -m cortex.concept search` (`cortex/concept/search.py`) sweeps arm, elevator,
      elevator + arm and four-bar geometries in the side plane against the pack's markers (field slices along each
      approach), rules, frame and bumper; returns the ones that reach every target, stow under the start height and
      clear the bumper, ranked by margin, as `cxRigDefaults()` keys; `docs/kickoff.md` step 3 runs it before
      building. `capability` says how far short ("in the way" with a distance). Next: the `/concept` skill reads
      `--json`; a telescope (arm + slide) family; pickups other than openings and floor points; a four-bar block.
- [x] **FeatureScript checker** (`tools/fs_lint.py`): a local lint for the playbook's known traps (`box`/`size`/`is` as names, `==` binding
      tighter than `~`, enums not exported, missing inputs to FRCDesign calls) run before each push.
- [ ] **Master sketch**: a feature that draws the chosen concept's skeleton from its CX numbers (frame, bumpers, limits,
      pivots and swing circles, travel, motor and bearing points) with a Variable Studio; detail features derive it and
      replace one block at a time; a plate helper (circles round bearing points joined by tangents).
- [ ] **Intake blocks**: today only a single-pivot over-the-bumper roller (`cxIntake`, `intake_otb.fs`). Add a
      deploying four-bar and a linear slide-out intake (block, sweep checks, detail example), and a WCP in-tube elevator
      as the default elevator block.

## Before kickoff (2027-01-09)

- [ ] **Dry run**: a Sonnet or Haiku session designs a robot for a game from a one-line pitch, following
      `docs/kickoff.md`. Fix the runbook and the playbook where it gets stuck; what it finds goes on this list.
      Check it writes the brief and asks before building (`docs/brief_template.md`), and asks again mid-build.
- [ ] Tool fixes from dry run 4 (`docs/kickoff.md` has the workarounds):
      - ~~`capability`'s "the robot or the field is in the way" should say how far short~~ (done with the geometry
        search: it says how far the robot must back off to clear);
      - `cx.run` should post only the shown configuration's lines, and should never add a second copy of the
        feature on a re-run (seen once, after adding `d.drawn = DRAWN`);
      - `capability`'s weight should say it leaves out bumpers and battery (62.7 lb there, 75.75 lb on `CX mass`), and
        its slowest move that it is profiled (1.02 s there, 0.32 s motor-only on `CX move`).
- [ ] Pin a version of "Dry run REEFSCAPE 4" (L1.6, 0 warnings; make it public first) and add it to `teams/5712/examples.yaml` as the
      whole-concept example; CU3 was dropped from the list (no version, older library, over the extension limit).
- [ ] (Human step now, 2026-12-13 review) Nesting to DXF: the Cut studio, Shaper's Nest card and the Sheet layout feature work (`docs/playbook.md`), but
      the parts are not laid flat: Shaper's Nest window stays blank under automation. Next: Joe starts the nest from
      the FRCShaper popup, then export the DXF.
- [ ] (Human step now, 2026-12-13 review) AdvantageScope export: the rig works (Fix, Group, one Revolute at the pivot, CU3 dry run), but Shaper's
      "Export to..." fails with "no part's triangles could be read", even on a one-plate assembly. Report it to the
      FRCShaper authors with that repro; then check the model loads in AdvantageScope and the arm moves from a
      logged pose.
- [ ] Try L1.4's joint connectors in the AdvantageScope rig: Revolute from "arm.pivot parent" / "arm.pivot child" in
      the tree, re-pin a concept to L1.6 first.
- [ ] A differential wrist option for the arm detail (2056 printed theirs; `docs/build_guide/arms.md`).
- [ ] Consider splitting the elevator / arm rig path (~1,800 lines of `archetypes.fs`) into its own Feature Studio,
      so a shooter concept doesn't carry it (a new element id: every concept's import changes; do it at a version).

- [ ] Delete the old "AI Design" document: the library's Frame Assembly replaced its Assembly 1 and nothing else uses
      it (Joe's OK first).

## Team packs (feedback from another team, 2026-12-13)

Goal: a team other than 5712 gets its own standards, parts and examples without editing our docs, and Claude makes
fewer high-level decisions from scratch. Done: `cortex.local.toml` picks the team, `teams/5712/` is the first pack
(`cortex/team.py` reads and checks it; `docs/team_pack.md`).

- [ ] **Python reads the pack**: `cortex.calc` picks pulleys, sprockets, belts and spacers from the inventory first
      and says when it has to go outside it; `brief` prints the team's standards and examples with the game.
- [ ] **FeatureScript reads the pack**: it can't open files, so `tools/team_fs.py` writes `featurescript/team.fs`
      (part prefix, the inventory's part numbers by role, mode) from the pack, and the features import it instead
      of the numbers written in them today (the `5712-27-...` part numbers in the detail files, the WCP map in
      `belts.fs`, `WCP-0204`...).
      Pushed to the library like any other studio, so a library version is per team or takes the team as an input:
      decide which when building it.
- [ ] **COTS and custom modes** (`mode` in `team.toml`, overridable per concept):
      - `cots`: tube construction and COTS mechanisms only. Needs blocks that place vendor assemblies (a WCP or
        Thrifty elevator kit, a COTS swerve-mounted intake...) imported at a pinned version, plus the team's
        `examples.yaml`; custom plates only where a kit says so. Claude composes, it doesn't invent.
      - `custom`: today's flow (our blocks, laser and printed parts), free to design bespoke parts.
      The concept tools report which mode a concept was built in; `capability` can compare one of each.
- [ ] Ask the other team for a pack to try it on (their standards, a short inventory, one example assembly), and
      fix `docs/team_pack.md` where they get stuck.

## Open question

- Should the sweep checks see the drawn mechanism (it reaches up to ~3 in past the block's box)? Decide if the dry
  run or kickoff shows a clash the boxes missed.

## Season

- [ ] Give the programmers an AdvantageScope model of the chosen robot once its assembly has mates for what moves;
      again after each big change.
