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
      the tree, re-pin a concept to L1.5 first.
- [ ] A differential wrist option for the arm detail (2056 printed theirs; `docs/build_guide/arms.md`).
- [ ] Consider splitting the elevator / arm rig path (~1,800 lines of `archetypes.fs`) into its own Feature Studio,
      so a shooter concept doesn't carry it (a new element id: every concept's import changes; do it at a version).

- [ ] Library L1.6: push `archetypes.fs` (the controller named SystemCore; the concept frame at the measured MK5n
      numbers: rails 1.75 in up, pan corners 7 in, 2.25 in wheels), `intake_otb.fs`, `shooter_detail.fs` and
      `test_bench.fs` (laser, not waterjet), then version and re-pin. Concepts pinned to L1.5 keep the old frame.
- [ ] Delete the old "AI Design" document: the library's Frame Assembly replaced its Assembly 1 and nothing else uses
      it (Joe's OK first).

## Open question

- Should the sweep checks see the drawn mechanism (it reaches up to ~3 in past the block's box)? Decide if the dry
  run or kickoff shows a clash the boxes missed.

## Season

- [ ] Give the programmers an AdvantageScope model of the chosen robot once its assembly has mates for what moves;
      again after each big change.
