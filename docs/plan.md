# To do

The flow is `docs/kickoff.md`; reasons are in `docs/decisions.md`. Blocks aren't meant to cover every mechanism:
when a game needs one we don't have, the concept gets a rough custom block, built then.

## Before kickoff (2027-01-09)

- [ ] **Dry run**: a Sonnet or Haiku session designs a robot for a game from a one-line pitch, following
      `docs/kickoff.md`. Fix the runbook and the playbook where it gets stuck; what it finds goes on this list.
- [ ] Try Part Nesting on a few plates in a "Cut" Part Studio of derived plates; write the steps into
      `docs/playbook.md`.
- [ ] Try the AdvantageScope export on one concept rigged as an assembly (rig connectors + one Revolute / Slider
      mate per `CX joint`); check the model loads in AdvantageScope and a part moves from a logged pose. Write the
      steps into `docs/playbook.md`.
- [ ] **Game constants in `archetypes.fs`**: the shooter concept still aims at REBUILT's hub (`HUB`), flies its
      ball (`BALL`, drag), and uses its height and extension limits (`HEIGHT_MAX`, `EXT_MAX`), preload and stand. Move
      them into `cxConceptDefaults()` so a concept file sets them from the game pack; push, run Bench C1 (26/26) and
      the Joint Bench (36/36), version the library L1.1.
- [ ] While the library is open for that: drop the dead code and history comments in `archetypes.fs` (`cxArmTime`,
      the unused reach pass in `cxRigRobot`, stale doc references; ~130 lines) and in the library files' headers.
      Consider splitting the elevator / arm rig path (~1,800 lines) into its own Feature Studio, so a shooter concept
      doesn't carry it.

## Open question

- Should the sweep checks see the drawn mechanism (it reaches up to ~3 in past the block's box)? Decide if the dry
  run or kickoff shows a clash the boxes missed.

## Season

- [ ] Give the programmers an AdvantageScope model of the chosen robot once its assembly has mates for what moves;
      again after each big change.
