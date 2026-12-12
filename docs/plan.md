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
- [ ] Push `test_bench.fs` cases 25-26 (the stage-gap Nylock, names set late) to "AI Design" only with the lead's
      OK.
- [ ] Try L1.4's joint connectors in the AdvantageScope rig: Revolute from "arm.pivot parent" / "arm.pivot child" in
      the tree, re-pin a concept to L1.4 first.
- [ ] Push `test_bench.fs` cases 27-28 (the X44 shaft past its pulley, the claw through the centre-line belt) with
      the same OK.
- [ ] Bring the rig concept's numbers to the arm detail: arm ratio 51.2 (the drive line is 2.81 % off), claw width
      6.5 in (the size line warns against 9.75), elevator payload 16 lb (claw + mount). Then cut library L1.5 with
      Arm Detail and the belt-in-tube elevator.
- [ ] A differential wrist option for the arm detail (2056 printed theirs; `docs/build_guide/arms.md`).
- [ ] Consider splitting the elevator / arm rig path (~1,800 lines of `archetypes.fs`) into its own Feature Studio,
      so a shooter concept doesn't carry it (a new element id: every concept's import changes; do it at a version).

## Open question

- Should the sweep checks see the drawn mechanism (it reaches up to ~3 in past the block's box)? Decide if the dry
  run or kickoff shows a clash the boxes missed.

## Season

- [ ] Give the programmers an AdvantageScope model of the chosen robot once its assembly has mates for what moves;
      again after each big change.
