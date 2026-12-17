# To do

The roadmap below is what we work on; the sections after it are the backlog and history.

The flow is `docs/kickoff.md`; reasons are in `docs/decisions.md`. Blocks aren't meant to cover every mechanism:
when a game needs one we don't have, the concept gets a rough custom block, built then.

## Roadmap to kickoff (2027-01-09), set 2026-12-17

**Building pieces, not blocks.** The library stops getting one block per mechanism. It keeps a handful of
pieces (a pivot, a slide, a link, a release point where a piece leaves at a speed, a held point per game piece)
plus the bought parts (frame and swerve, roller intake, hopper). Claude designs each mechanism on demand by putting
pieces together: an elevator on a pivot is pivot + slide + pivot + held points; a shooter out the back is a pivot +
a release point; a V intake is a link + a held point per piece. A mechanism no recipe covers gets a rough custom
block, as before.

**The rule:** work happens on a step of this graph, in order. Something new found mid-step goes under "Parked"
below, unless it blocks the step. A step is done when its "done when" is true and the tests pass; then mark it
`[x]` here. Changing the graph is a decision for the lead, written here first. The page that draws this graph
reads the table below; keep the ids.

```mermaid
flowchart LR
  A2[A2 FRCShaper Beta 10: our FeatureScripts in it] --> B1
  A1[A1 Merge branches] --> B1[B1 Release + held points on any joint]
  A1 --> B6[B6 Pack limits + telescope search]
  A3[A3 Library L1.7] --> C1
  B1 --> B2[B2 Intake + hopper as parts] --> B3[B3 Shooter recipes]
  B1 --> B4[B4 V intake]
  B5[B5 Ring volume]
  B3 --> C1[C1 Dry run]
  B4 --> C1
  B6 --> C1
  B5 --> C1
  B3 --> C2[C2 Re-run 1678 exam]
  C1 --> C3[C3 Library L1.8 + example]
  C2 --> C3
  C3 --> K((Kickoff Jan 9))
  K --> D1[D1 Delete the fixed robot]
```

| Id | Step | Needs | Done when | Status |
|---|---|---|---|---|
| A2 | **First.** FRCShaper Beta 10: try "link your own FeatureScripts" with the Cortex library (can students run our features from FRCShaper?); re-check the cards and buttons the page helper reads, nest DXF download, AdvantageScope export | | we know whether FRCShaper can run our features and how; `docs/capabilities.md` FRCShaper section says checked; the two human steps retried | [ ] |
| A1 | Merge into `main`: `claude/kickoff-cleanup` (all of 2026-12-16/17's work), `claude/musing-nobel-ee6a19` (four-bar intake research and geometry; it already holds `claude/buy-print-make-research`), `claude/elated-moore-cdd009` (the building-pieces plan, a doc) | lead's OK | `main` has them; tests and lint pass on `main` | [ ] |
| A3 | Release library version L1.7 (exam fixes, speed cap, roller shooter) | A1, lead's OK | the example concepts build on L1.7 with no new warnings | [ ] |
| B1 | Release points and held points on any pivot or slide (parts plan step 1) | A1 | a test concept prints exits from an arm tip and from a slide; reach and verdict read them; old recordings judge the same | [ ] |
| B2 | Intake and hopper as parts like the elevator (step 2); four-bar intake from the research | B1 | the shooter example rebuilt from parts prints the same handoff lines | [ ] |
| B3 | Shooter recipes from parts, hood a real pivot (step 3); a shooter on an elevator | B2 | the shooter example as a rig prints the template's exit lines; one elevator-mounted shooter builds | [ ] |
| B4 | V intake: held points per piece from any arm, mouth width in pickup | B1 | a cone and a cube held at different depths both pass pickup in `capability` | [ ] |
| B5 | Ring pieces' volume in the hopper (holds −1) | | a NOTE hopper prints a positive count | [ ] |
| B6 | Rig concepts take the pack's extension and start height; a telescope (tipping elevator) search family | A1 | `search --families telescope` returns keys; a new rig concept starts with the pack's limits | [ ] |
| C1 | Dry run: a Sonnet session designs a past game's robot from a pitch, unaided | B3, B4, B5, B6, A3 | it reaches a verdict with no help; what it hit is fixed or parked | [ ] |
| C2 | Re-run the 1678 exam against the parts library (a check, never a test) | B3 | the write-up's scorecards updated; nothing got worse | [ ] |
| C3 | Release L1.8; pin the whole-concept example | C1, C2 | students open the example on L1.8 | [ ] |
| D1 | After kickoff: parts plan steps 4 to 6 (one shooter search, verdict by exits, the fixed robot and both shooter blocks deleted, about 700 lines) | kickoff | `cxRobot` and the shooter blocks are gone; tests pass | [ ] |

### Parked (found mid-step; not done until it is put on the graph)

- Adjustable-hood shooter results print no keys of their own; the shooter search is slow at tall roofs.
- `--approach` is one value for every goal; target labels need the `grid_` prefix; the keys give one stand for
  targets found from different stands.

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
- [ ] ~~Consider splitting the elevator / arm rig path into its own Feature Studio~~: dropped, the roadmap makes the
      shooter a rig part (D1).

- [x] Old "AI Design" document sent to Onshape's trash (2026-12-14; restorable for 30 days).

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
- [ ] **Open question, decide before changing anything: buy, print or make, per mechanism.** COTS mode (kits only)
      doesn't fit: the team designs its own superstructure. The real problem it aimed at is Claude modelling what
      teams buy (rollers, hoppers, flywheels). Before touching `inventory.yaml`, `mode` or the blocks, find out per
      mechanism what strong teams actually use: WCP systems (e.g. stub rollers), printed parts with bought tube, or
      their own clever ones; then decide whether the pack keeps an inventory at all. "Copy the best, invent the rest."
- [ ] Ask the other team for a pack to try it on (their standards, a short inventory, one example assembly), and
      fix `docs/team_pack.md` where they get stuck.

## Open question

- Should the sweep checks see the drawn mechanism (it reaches up to ~3 in past the block's box)? Decide if the dry
  run or kickoff shows a clash the boxes missed.

## Season

- [ ] Give the programmers an AdvantageScope model of the chosen robot once its assembly has mates for what moves;
      again after each big change.
