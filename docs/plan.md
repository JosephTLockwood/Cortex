# To do

Two jobs: **compare robot ideas fast in block CAD**, then **detail the chosen robot with the hardware helpers**
(`cxMotor`, `cxFasteners`, `cxBelt`). The flow is `docs/kickoff.md`; the `CX` line format is `docs/cx_format.md`;
reasons are in `docs/decisions.md`.

## Before kickoff (2027-01-09)

- [ ] Dry run: a Sonnet or Haiku session designs a robot for a game from a one-line pitch; fix `docs/kickoff.md`
      and `docs/playbook.md` where it got stuck.
- [ ] Fixed-guide block (funnel, ramp, chute: a fixed link the piece passes through).
- [ ] Decide whether the sweep checks should see the looks (they reach up to ~3 in past the link envelopes).
- [ ] Re-test FRCShaper 0.329.1 / Beta 8 on bench cases 15 and 18 (`docs/capabilities.md`).
- [ ] Fix what the testers find (from the README's "Tell us" questions).

## Kickoff week (2027-01-09 to 16)

- [ ] Days 1-2: game pack and field markers.
- [ ] Days 2-5: students' survey, about 30 ideas grouped, each group built roughly from a pitch.
- [ ] By day 7: the team picks one from the Onshape poses.

## Weeks 2 to 4

- [ ] Detail the chosen robot with the helpers from the concept's numbers; `docs/mechanism_checklist.md` once per
      mechanism.

## Season

- [ ] Revisions from prototypes and testing; a new case in `test_bench.fs` per surprise.

## Later, only if needed

- [ ] If the poses are not enough: export the chosen concepts to simulation software before the final CAD.

Not planned: MuJoCo contact physics, a block-to-detail contract, a staged robot build, KrayonCAD.
