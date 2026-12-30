# SolidCraft's own answers

What SolidCraft 0.69.1 said about our rough robots, saved so that `cortex/concept/sizes.py` and `flat.py` can be tested
without starting it. The robots are the ones in `games/` on 2026-12-25; no other team's robot is in here. These files are
answers, not settings: never change one to make a test pass. On 2026-12-29 SolidCraft 0.77.0 read every formula in
`formulas.json` the same way, and drew the robots in `drawings.json.gz` with the same sizes and overlaps as 0.69.1.

| File | What is in it |
| --- | --- |
| `drawings.json.gz` | Our robots as drawing commands, with their positions, moves and lists of what may touch. Saved, so that a later change to a robot file doesn't change the question. `again` is the same robot drawn at slightly different sizes. |
| `answers.json` | Per set of sizes: the bodies that overlap in each position (cubic inches) and in each move (from where to where, 0 to 1), and the smallest gap (in). `refused`: SolidCraft or the robot file wouldn't draw it. |
| `sizes.json` | Every size of a robot as SolidCraft worked it out, inches and degrees. |
| `formulas.json` | Odd formulas: what SolidCraft makes of each, and in which unit. |

These groups are in `answers.json`; `what` says which:

- **as drawn**, and **from a search**: the robots themselves, and sets a trial search picked. The three intakes "piece coming
  in" are the same intakes with moves, as step 7 of the plan left them.
- **changed at random by up to 12 %**: the trial's test sets.
- **changed at random by up to 30 %**: made for this check. Its answers were written down before SolidCraft was asked.

Two moves were asked twice, with the sizes the same. SolidCraft first looked at parts that are meant to touch only every
2 in and missed a ring that rubs 0.03 in deep on the floor plate; this check had named it. Looking every 1/4 in, as
`moves.py` does since step 7, SolidCraft finds it too. The second answer is the one saved here.
