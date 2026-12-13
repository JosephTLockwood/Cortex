# To do

The flow is `docs/kickoff.md`; reasons are in `docs/decisions.md`. Blocks aren't meant to cover every mechanism:
when a game needs one we don't have, the concept gets a rough custom block, built then.

## Before kickoff (2027-01-09)

- [ ] **Dry run**: a Sonnet or Haiku session designs a robot for a game from a one-line pitch, following
      `docs/kickoff.md`. Fix the runbook and the playbook where it gets stuck; what it finds goes on this list.
- [ ] Nesting to DXF: the Cut studio, Shaper's Nest card and the Sheet layout feature work (`docs/playbook.md`), but
      the parts are not laid flat: Shaper's Nest window stays blank under automation. Next: Joe starts the nest from
      the FRCShaper popup, then export the DXF.
- [ ] AdvantageScope export: the rig works (Fix, Group, one Revolute at the pivot, CU3 dry run), but Shaper's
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
fewer high-level decisions from scratch. `cortex.local.toml` (done) picks the team; everything shared is committed.

- [ ] **`teams/<number>/`**, one folder per team, chosen by `[team] number` in `cortex.local.toml`:
      - `team.toml`: the shared half of today's settings (part prefix, motors, controller, frame, modules,
        fabrication, `mode`). `cortex.local.toml` keeps only what is personal (work document, which team).
      - `standards.md`: the team's design rules. 5712's move here from `docs/decisions.md` (conventions, gaps sized
        to stock, laser and print first); `decisions.md` keeps what holds for every team.
      - `inventory.yaml`: preferred parts by role (bearing, shaft, spacer, standoff, belt, pulley, sprocket, wheel,
        tube), each a vendor part number, with `on_hand` where the team knows it. 5712's starts from what the
        features use today (WCP-0783, WCP-0204, the belts in `belts.fs`...).
      - `examples.yaml`: the team's own Onshape assemblies to copy from (a WCP elevator bearing block, a tube
        intake), each pinned like `docs/pins.md` (document, version, element) with a one-line "use it for".
      A test checks every pack: it parses, no inventory part is in `wcp_discontinued.json`, every example is pinned.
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
- [ ] **A brief before any build**: between the pitch and the concept file (`docs/kickoff.md`, days 2 to 5, step 3),
      Claude writes `games/<id>/briefs/<concept>.md`: what it understood (each piece's pickup and scoring, the
      poses, mode, frame, motors, which blocks), and a numbered list of what the pitch leaves open, each with
      the default it would pick. It asks those in chat and builds only after the user answers or takes the
      defaults; anything ambiguous found later in the build goes back to the brief as a new question, not a
      silent guess. The dry run checks it asks rather than assumes.
- [ ] **Access for another team**: the repo is private (GitHub collaborators only) and the Cortex Library lives in
      5712's Onshape workspace (it needs a 5712 sign-in), so an outside team gets neither today. Options: make
      the repo public and the library a public Onshape document (its imports then work from any account), or
      share both with that team. Check nothing private is in either first (`games/` packs cite public manuals;
      `.cache/` and manuals are git-ignored). Joe decides.
- [ ] Ask the other team for a pack to try it on (their standards, a short inventory, one example assembly), and
      write `docs/team_pack.md` (how to make one) from what they hit.

## Open question

- Should the sweep checks see the drawn mechanism (it reaches up to ~3 in past the block's box)? Decide if the dry
  run or kickoff shows a clash the boxes missed.

## Season

- [ ] Give the programmers an AdvantageScope model of the chosen robot once its assembly has mates for what moves;
      again after each big change.
