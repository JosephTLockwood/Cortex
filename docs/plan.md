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
- [ ] Named mate connectors from our FeatureScript at each `CX joint` (`arm.pivot` and the like) so the Revolute is
      picked from the tree, not the canvas.
- [ ] The rig concept has no bumper-gap input: the CU3 arm's floor pose reaches about 1.2 in into the bumper zone.
- [ ] Library L1.4: the elevator detail (`elevator_detail.fs`, "Elevator Detail" and "Elevator Bench" in the
      library workspace, not yet in a version); point `cxElevatorSpec`'s "Detail recipe" comment at it (it still
      says GreyT and #25H chain). Push `test_bench.fs` cases 25-26 to "AI Design" only with the lead's OK.
- [ ] An arm detail example like `elevator_detail.fs` (a pivot, its sector or belt reduction, hard stops; build
      guide AR1-AR6, PV1-PV3).
- [ ] Next time the library is opened: the headers of `motors.fs`, `fasteners.fs` and `intake_otb.fs` still name
      the deleted `fastener_test.fs` / `placer_test.fs` (comments only). Consider splitting the elevator / arm rig
      path (~1,800 lines of `archetypes.fs`) into its own Feature Studio, so a shooter concept doesn't carry it.

## Open question

- Should the sweep checks see the drawn mechanism (it reaches up to ~3 in past the block's box)? Decide if the dry
  run or kickoff shows a clash the boxes missed.

## Season

- [ ] Give the programmers an AdvantageScope model of the chosen robot once its assembly has mates for what moves;
      again after each big change.
