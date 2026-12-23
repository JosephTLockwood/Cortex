# Belt-in-tube elevator in SolidCraft: results (2026-12-23)

Built from [the spec](elevator_spec.md) by `cortex/concept/belt_elevator.py` in SolidCraft 0.69.1. **Practice only: nobody builds
this robot.** The lead asked for it after the arm drive; it is not one of the steps in `docs/plan.md`.

![Down and up](elevator_down_up.png)

The same thing with the back plates and the left tubes hidden, to show the belt:

![The belt's path](elevator_belt_path.png)

## Finished means (the spec's list)
| | |
|---|---|
| 1. Bolts | **Yes.** 168 screws, all stock lengths; the script checks that every screw hole in our parts has one |
| 2. No collisions | **Yes**, at 206 heights, 1/2 in apart: the stage with the carriage at both ends, the carriage with the stage at both ends. That covers every mix, because each gap depends on one of the two heights or on their sum |
| 3. Parts list and laser files | **Yes.** 290 bought parts and 28 of ours, counted by hand too; four laser files, hole places checked by hand |
| 4. Three changes | **Yes.** 13 instead of 10 between the carriage uprights; 45 tall instead of 41.5 (travel grows by 7); 3/8 gear plates. Each clean, each put back exactly |
| Opens in the window | **Yes**, checked by its title and state; nobody has looked at it there yet |

**Tightest gaps, moving:** 0.010 from the hard stops' hooks to the next tube, 0.013 from the carriage's rollers to the block on top of
the stage at full height, 0.031 from those rollers to the stage's stops. All three are set by WCP's own parts. The belt runs 0.05 from
the tubes on both sides, so it may brush them if a tube bows.

## Time
| | |
|---|---|
| Start, end | 02:58 to 03:56, after about half an hour of reading WCP's pages and measuring its files |
| Head start | the arm drive's code and screw tables, and the plan for the belt's path |
| Built from nothing | 28 s; a change and its hardware 12 to 23 s |
| Collision check | 150 s for everything at one height; 7 s a height for only what moves against each other |

## Corrections: 6
1. **WCP's plug holes are 1/4 apart and a button head is 0.36 wide**, so only every other hole can have a screw. Found by the
   collision check. The only real design mistake.
2. The belt tightener needs the middle hole of the carriage's top block (WCP-1810) drilled through. Found by the collision check.
3. Two hole sizes in the drawn chassis rail were mixed up. Found by the collision check.
4. The drawn belt cut 0.001 into its pulleys. Found by the collision check.
5. After a change, old belt sketches stayed behind and stopped the refit. Found by the first change.
6. The shaft spacers didn't follow a thicker gear plate. Found by thinking the change through before running it.

## Learned
- **Use the maker's own file where there is one.** SolidCraft read WCP's blocks in 1 to 3 seconds each, and it checks them as fast as
  simple shapes. That is better than redrawing them, and showed why WCP sells two spacer lengths: where two sets of rollers share a tube, only the
  short ones clear the stops.
- Checking only parts that move against each other (`skip_within: "component"`) made a height 20 times faster. The arm's swing should use it too.
- Placing hardware from a list, then checking it against the holes, was simpler here than reading the holes first.

## Not checked, or not real yet
- **Strength.** Loads are hand sums on guessed weights. The four uprights need knee braces before anyone trusts 50 in of travel.
- The printed belt clamps: the grooves for the teeth aren't drawn, and nobody has pulled on one. A slipping clamp drops the carriage.
- That WCP-1445 slices fit between the halves of WCP-1444. Their files look made for it; hold them in hand first.
- WCP-2113 and WCP-2072 were on back order on WCP's site on 2026-12-23.
- The belt is a smooth band and the gears are plain discs. No cable chain, sensor or arm.

## Files
Design and laser files: `.cache/elevator/final/` (not in git; `draw`, `fit` and `lasers` make them again). Tests:
`tests/concept/test_belt_elevator.py`, 11, about 5 minutes.

Downloaded, all from `https://wcproducts.info/files/frc/`, kept in `.cache/elevator_parts/`, nothing run from them. Under `cad/`:
WCP-2113.zip (578,460 bytes), WCP-1810.zip (514,733), WCP-2072.zip (520,334), WCP-2169.STEP (115,623), WCP-2114.STEP (247,909),
WCP-1472.STEP (37,494), WCP-2069.step (408,584), WCP-1444.STEP (5,243,001), WCP-1445.STEP (5,953,756), WCP-0992.step (1,988,296),
WCP-0188.step (2,349,741), WCP-0711.step (2,207,380), WCP-0326.step (85,172). Under `drawings/`: Web-WCP-2113.pdf (63,312),
Web-WCP-1810.pdf (99,540), Web-WCP-2169.pdf (46,268), Web-WCP-0598.PDF (53,123).
