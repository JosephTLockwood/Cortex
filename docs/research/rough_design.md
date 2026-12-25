# Getting a rough robot as good as possible before the final design (2026-12-25)

The question: a rough robot is drawn and nothing collides. What does it take to make it *good* before anyone draws bolts?
Seven topics were researched, one of them only to argue against the rest. What to do about it is in `docs/plan.md`.

Marks: **[M]** measured on this computer, **[S]** from a source (listed at the end), **[G]** our guess.

## What we need

| What we need | Have it? | Worth it? |
|---|---|---|
| **Goals and limits written down** for each idea, with room to spare | Partly: `keep` rules, and limits spread over notes | **Yes, first.** A search cheats on any limit it isn't told **[M]** |
| **A size table**: each size, its range, what stops it, how much room is left | No | **Yes.** It would have caught more of our past mistakes than any search |
| **A fast 2D check** of thousands of size sets, for positions and moves | Trial only | **Yes.** It agreed with SolidCraft on 15 of 15 whole robots **[M]** |
| **A small search** that moves several sizes together | No | **Yes, after the 2D check.** Changing one size at a time gets stuck on a lift |
| **The best few checked in 3D** | Yes, but slow, and no moves for the intakes | **Yes.** One setting makes the position check about 100 times faster |
| **Five quick sums**: weight and balance, holding, move time, tipping, roller speed | In pieces | **Yes, as one small function.** Raises a flag, never rejects |
| **Guesses sorted** into choose, test and measure, with a prototype card for each test | No: 72 notes that just say GUESS | **Yes.** Also mend the way a prototype's number gets back in: today it can't |
| **A rule for when to stop** | No | **Yes, one page** |
| **Other people trying the flow** | No | **Yes.** No tool replaces this |
| An optimiser inside SolidCraft | It has none: 1,209 commands searched **[M]** | We write our own small one |
| Our own physics simulator | SolidCraft has one | No |
| Big search methods, risk scores, error budgets | No | No |

## 1. The method

Our order is already good practice **[S 1-4]**: rules and field, 2D side view to scale, simple 3D, prototypes, real parts.
What is missing sits between "nothing collides" and "we pick this one":

1. **Goals with a direction** ("as little of the robot's middle as possible") and **hard limits**, field walls included.
2. **2D to scale, with the first sums beside it.** Try many sizes here. It's cheap.
3. **Simple 3D of the best three to five.** Check every position and every move.
4. **Ask what holds each number back.** Today this comes after the pick; it belongs before it.
5. **Prototype the riskiest guess**, starting around day 3 or 4, while the drawing goes on. Early tests go with projects that
   succeed, late ones with projects that don't. More hours alone don't help **[S 5]**.

**Stop when any of these is true:**

- every goal is met with room to spare, and 3D is clean;
- what holds it back is something only a prototype can answer;
- the next gain is smaller than our own guesses. Under 20 % is a tie **[G]**;
- half a day has gone into this one idea **[G]**.

## 2. Searching for sizes

- **Searching several sizes at once pays off.** One method (CMA-ES: it keeps trying sizes near the best ones so far) came
  within 2 % of the best known answer in 34 of 34 runs; the others managed 13 of 34, or none. It takes about 4,000 tries and a few seconds
  **[M]**. Rerun with new starting points: same result.
- **By hand gets you far on an easy robot.** On the low arm, 21 tries of one size at a time got 91 % of the gain **[M]**. On the
  lift it fails, because its sizes only work when they move together.
- **It will cheat.** With one limit left out, 15 of 40 winners used the gap **[M]**. So the limits must come from the drawing
  itself (every wall, wheel module and piece), not from a list someone remembers.
- **Room to spare is cheap, and must be asked for.** 1/8 in extra cost the arm 0.35 in of coast and the intake 0.16 in of folded height **[M]**.
  Without it, the best answer always sits right at a limit.
- **Show choices, not one winner.** Example, the lift robot **[M]**:

| Coral's nose from the branch, at most | 3 in | 4 in | 5 in | 6.5 in | 8 in |
|---|---|---|---|---|---|
| Lift travel needed | 63.1 in | 57.2 in | 56.3 in | 55.5 in | 55.1 in |
| All moves clear in SolidCraft? | no | just touches | **yes** | **yes** | **yes** |

Past 5 in there is little left to gain. That is what the team should see.

## 3. The fast 2D check

Our own Python, not SolidCraft. It reads **the same list of drawing commands** we send to SolidCraft, turns each part into a
side-view outline plus how far it runs left to right, and does the overlap sums itself. No formula is copied by hand.

**How far to trust it [M].** It made its predictions first, then SolidCraft graded them.

| | Same answer | Missed a real hit | False alarm |
|---|---|---|---|
| Positions: 27 robots, 101 positions | 101 | 0 | 0 |
| Moves: 20 robots, 151 moves, as first graded | 145 | 5 | 1 |
| Moves after a repair: 163, with the "coral left behind" moves added | 158 | 5 | 0 |
| **Whole robots**: 12 from the search (3 of them planted cheats) and 3 as drawn, after the repair | **15** | **0** | **0** |

- **The five misses** are parts that already overlap where the move starts. The position check caught all five. So positions
  and moves always run together.
- **The repair.** `lift_arm.py` gives its hinge as a plain number, and the trial lost track of it once sizes changed a lot. It put the
  arm 8 in too far back. The 27 graded robots only changed by up to 12 %, so they hid it. Lessons for the real one: **test
  with big changes**, refuse a hinge it can't trace, and stop writing hinges as plain numbers. (The rows "after a repair" are no
  longer a blind test.)
- **It caught** all three planted cheats, and the three "good" winners that SolidCraft failed.
- **Speed:** 10,000 size sets took 0.1 to 43 s for positions and 7 to 127 s for moves.
- **Gaps** agree within 0.04 in on the lift and the low arm. On the straight-through robot it reads up to 0.35 in too small, the safe way.
- **It can't read** parts tilted out of the side view, a turntable that turns while something else moves, or rounded and
  blended shapes. It must list what it couldn't read.

## 4. The 3D check

- **`side_view.overlaps` takes 19 to 36 s a position.** With `skip_within: "occurrence"` it takes about 0.01 to 0.13 s, with the same
  answer in all 6 comparisons. That leaves out hits inside one part, so add one `inspect.clearance` per robot **[M]**.
- **Many size sets in one SolidCraft run:** 0.4 to 1.2 s each for all positions. One impossible set stops the whole run, so
  filter first **[M]**.
- **Moves take 17 to 150 s a robot.** Finalists only.
- **The folding and sliding intakes have no moves check at all.** The biggest hole in 3D.
- **A small miss:** on two 2024 robots the ring goes under 0.04 in into the floor plate's lip on its way in. `moves.py` looks at meant
  touches only every 2 in and calls it clear **[M]**.

## 5. Physics

One function, one line per robot, each number as light / likely / heavy:

| Sum | Good to about | Flag when |
|---|---|---|
| Weight and balance | 30 to 40 % **[G]** | over the rules' weight, or the balance point leaves the wheels |
| Holding still | the weight's own error | the motor needs more than about half its current limit **[G]** |
| Move time, with the best gearing | 8 % of the full model **[M]** | slower than the lead's target |
| Tipping | the balance point's own error | the lift up tips at 0.54 to 0.67 g, down at 1.01 to 1.23 g **[M, on guessed weights]** |
| Wheel and roller speed | exact, before slip | slower than the robot drives |

- **The lift is the one that matters.** For one Kraken X60 and a 0.8 s target, 87 % of the likely range is too slow; two
  motors miss 2 %. At 1.0 s, one is enough about three times in four **[M, on guessed weights]**. So the target time decides the motor count.
- **Never weigh the drawn blocks.** They came out at 22.6 lb where the real parts weigh 12.3 lb **[M]**. List the real parts and add 40 % for hardware **[G]**.
- **Only a prototype can tell** where a shot lands, how a roller grips and how much squeeze is right. Keep the 20 % allowance for air.
- None of this was ever checked against a real mechanism. **Weigh and time one.**

## 6. Which guesses matter

- Of 72 GUESS notes, **57 are ours to choose** (17 of those should be tested), 10 need a tape measure, 3 are drawing allowances and 2 are how a piece behaves. Only 4 say "prototype".
- **Changing one guess at a time finds the most important one** in 33 of 36 cases **[M]**. No heavier method is needed. But two small errors together
  can still break a robot: hinge and shooter each 1 in off put the shooter 0.62 in into the rail **[M]**. A textbook warns of the same **[S 6]**.
- **Bumper thickness** moves the lift robot's spare travel from +1.73 to -2.65 in **[M]**. Measure ours.
- **A prototype's number can't get back in.** `docs/kickoff.md` says to mark the row "measured", but `pack.py` then only takes a measurement from
  the field CAD, so the check fails. And the shooter speed, 449 in/s, is typed in by hand in two places **[M]**.
- **How many tries?** 10 out of 10 only means somewhere between 72 and 100 %. Use 10 to explore, 20 or more to decide.

## 7. The case against tools

One helper argued only against building anything. What held up:

- Of 17 real mistakes in our rough robots, a list of limits and a 2D look would have caught 6, a person 5, today's 3D
  checks 4, a hand sum 1, a prototype 1, and a search none. **So the size table comes before the search, and people before both.**
- Its case against the 2D check and the search didn't hold: lifts can't be tuned by hand, the reader needs no copied formulas, and it
  passed the grading.
- **So every tool gets a "stop if" rule**, and it must beat the size table on robots it wasn't built with.

## Don't build

Our own physics simulator, an all-in-one score, heavier search methods (NSGA-II, Bayesian), statistics packages for guesses, a
separate linkage solver, tolerance budgets for the rough stage, or anything on top of the old `search.py`.

## Not known

- Nobody but Claude has used any of this.
- The 2D check was tried on robots that Claude drew. A new kind of robot will bring something it can't read.
- Two of the old SolidCraft traps weren't retested, and `lift_shooter`, `turntable` and `slide` weren't tried in one long 3D run.
- What the 2D check costs to build properly: about 600 to 900 lines **[G]**.

## Sources

1. Slocum, *FUNdaMENTALS of Design*, [topic 1](https://pergatory.mit.edu/resources/FUNdaMENTALs%20Book%20pdf/FUNdaMENTALs%20Topic%201.PDF) and [topic 2](https://pergatory.mit.edu/resources/FUNdaMENTALs%20Book%20pdf/FUNdaMENTALs%20Topic%202.PDF)
2. FRCDesign, [top-down design](https://frcdesign-org.pages.dev/learning-course/stage1/1D/top-down-design)
3. FIRST, [Prototyping 101](https://community.firstinspires.org/hubfs/web/program/frc/resources/prototyping-101.pdf) and [Design 101](https://www.firstinspires.org/hubfs/web/program/frc/resources/design-101.pdf)
4. Chief Delphi, [layout sketches](https://www.chiefdelphi.com/t/high-fidelity-layout-sketches/522449) and [CAD in robot design](https://www.chiefdelphi.com/t/cad-in-frc-robot-design/390145)
5. Camburn and others, 2017, [Design prototyping methods](https://www.cambridge.org/core/product/560B306A5E799AEE54D30E0D2C1B7063/core-reader)
6. Saltelli and others, [Why so many published sensitivity analyses are false](https://arxiv.org/abs/1711.11359)
7. Search: [Engineering Design Optimization](https://mdobook.github.io/html/gradfree/), [Bergstra and Bengio 2012](https://jmlr.org/papers/v13/bergstra12a.html), [CMA-ES](https://en.wikipedia.org/wiki/CMA-ES), [how searches cheat](https://ar5iv.labs.arxiv.org/html/1803.03453)
8. 2D overlap: [separating axes](https://personal.math.vt.edu/mrlugo/sat.html), [continuous collision](https://box2d.org/files/ErinCatto_ContinuousCollision_GDC2013.pdf)
9. Motors and battery: [CTRE's current limits](https://api.ctr-electronics.com/phoenix6/latest/cpp/_current_limits_configs_8hpp_source.html), [WPILib on batteries](https://frcdocs.wpilib.org/en/latest/docs/hardware/hardware-basics/robot-battery.html), [chain and planetary losses](https://www.machinedesign.com/motion-control/roller-chains-and-planetary-gearboxes-yield-accurate-efficient-motion-control)
