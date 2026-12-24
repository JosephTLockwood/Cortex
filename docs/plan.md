# Roadmap: the robot in SolidCraft, rough to real (2026-12-23)

Written at the lead's request on 2026-12-23, who said to start on it. Later that day the lead put **rough to real in
SolidCraft first** and moved everything about Onshape to the end. Kickoff is 2027-01-09. The plan before this one, with everything the trials
found, is `plan_trials.md`.

## The goal

One robot goes from idea to parts we can cut, in SolidCraft: rough shapes first, then the real mechanisms at the same
sizes. Onshape is where the finished robot can go at the end, and the fallback if SolidCraft lets us down.

```mermaid
flowchart LR
  G[Game] --> R[Rough robots] --> P[Prototype] --> C[Pick one] --> M[Real mechanisms, one file each] --> W[Whole robot] --> X[Cut and build]
  W -.-> O[Onshape copy]
  C -. fallback: sizes only .-> F[Real design in Onshape]
```

## Where we are

| Part of the flow | Works? | What we know |
|---|---|---|
| Rough robot from an idea | **Yes** | Five robots in two games, 7 to 16 minutes each, every move checked for collisions |
| Real mechanism | **Yes, by Claude only** | Arm drive, elevator and three over-the-bumper intakes, with real part numbers and laser files |
| Rough sizes carry into the real one | **Yes** | `start.py` writes a start file from any rough robot: sizes, joints and positions. Tried on eight |
| The next mechanism is quicker | **Partly** | The second and third intake only needed another head. The first one also needed new kit joints (belts, gears, short shafts), which are there now |
| A person changes a real mechanism | **Mostly** (arm drive) | Plates, holes and all 122 bought parts follow a moved hinge by themselves. Only a part that needs another length waits for Claude. The elevator isn't on the kit: there, no bolts follow |
| Whole robot in one file | **Looks possible** | Both mechanisms in one file, 568 bodies: put together in seconds, checked against each other in about 35 s. Checking everything against everything ran past 3 minutes |
| Weight and strength | **Weight only** | The arm drive weighs 14 lb, likely 12 to 16. Loads are still hand sums on guesses |
| Into Onshape | **Shapes yes, editing no** | Both mechanisms arrive complete and in place (145 and 423 bodies). Sizes, joints, materials and the part number field are lost: `research/onshape_step_import.md` |
| Someone else can use it | **No** | No person has looked at either mechanism in SolidCraft's window, and no mentor has followed the new kickoff pages |

## Steps

One at a time, in this order. A step is done when its "done when" is true; mark it `[x]`. Something new found on the way goes
under "Parked" unless it blocks the step. Changing the steps is the lead's decision.

### Before kickoff: other people can use it

| Step | What | Done when |
|---|---|---|
| [ ] 1 | **The lead looks.** Open the arm drive and the elevator, change one size in each while Claude refits the bolts | The lead has said what is wrong or missing, and Claude's changes show in the lead's open window |
| [x] 2 | **The way out.** Both mechanisms into Onshape as STEP files | Part count, names, part numbers and positions are compared, and what gets lost is written down |
| [x] 3 | **Kickoff instructions.** Rewrite the setup, kickoff, brief, concept and compare pages for SolidCraft | Nothing in them builds a rough robot in Onshape, and the tests pass |
| [ ] 4 | **A mentor tries it** on their own computer | From the instructions alone, one idea of theirs becomes a rough robot. Runs whenever a mentor is free; later steps don't wait |

### Before the team picks its robot (about 2027-01-16): rough to real

| Step | What | Done when |
|---|---|---|
| [x] 5 | **One list of sizes** for the rough robot and the real one (arm drive) | Moving the hinge in the list moves it in both, and a size that disagrees is named |
| [x] 6 | **A building kit.** Ready-made joints that bring their own holes and bolts: tube to plate, gearbox on plate, bearings on a shaft, plate to plate, chain, belt | The arm drive built again from the kit has the same parts list and laser files, from less than half the code |
| [x] 7 | **One check command.** Quick after each change, full before cutting. Adds what a collision check misses: chain and belt lengths, loose shafts, weight | The 12 mistakes of the two builds, put back in on purpose, are all caught; the quick check takes about a minute |
| [ ] 8 | **Three 4-bar intakes we could cut and try**, over the bumper: 2024 note, 2025 coral, 2026 fuel. Each starts as a rough robot | Parts list, laser files, several hole positions for the squeeze, and the lead would cut one. **Built and checked 2026-12-23, waits for the lead:** `research/four_bar_solidcraft.md` |
| [x] 8b | **A start file**: any rough robot in, the real mechanism's sizes out | Claude starts a real mechanism from a rough robot it hasn't seen without anyone typing a size twice |
| [ ] 8c | **From setup to a rough robot without a hitch**, for a new person | A fresh work folder gets to a checked rough robot from the pages alone; every stumble is written down and fixed |
| [ ] 9 | **A whole robot**: frame, swerve, arm drive and intake, each in its own file with one owner | Mechanisms are checked against each other through their moves; total weight and balance point are given as a range |
| [ ] 10 | **A student changes a real mechanism**, with Claude refitting the bolts | They do it without help from the lead, and what confused them is written down |
| [ ] D | **The lead decides, about 2027-01-16**: real robot in SolidCraft or Onshape | See below |

### Once there is a real robot to design

| Step | What | Done when |
|---|---|---|
| [ ] 11 | **Motors and loads as ranges**, on the picked robot, then compared with a prototype | Matches hand sums within 5 %; the measured value is inside the range, or the wrong input is found |
| [ ] 12 | **Strength**: hand checks for the few parts that carry the load, reviewed by a mentor | Each has its load, its margin and who checked it |
| [ ] 13 | **A button that refits the bolts** in SolidCraft's window | Only if step 10 shows students keep waiting for Claude |
| [ ] 14 | **The finished robot into Onshape**, if the team wants it there. Lowest priority (the lead, 2026-12-23) | Every part is there with its name and number |

## Decision D

**SolidCraft if steps 2, 9 and 10 passed. Otherwise the real robot is designed in Onshape** from the size list, which already
works (`onshape_layout.md`), and the rough robots stay in SolidCraft either way.

**Moving to Onshape is one way.** A STEP file carries shapes, not how they were made: sizes can't be changed there the way
they can in SolidCraft. So the finished robot moves once, at the end, or the team redraws what it wants to keep editing.

## Rules

- **Stay on SolidCraft 0.69.1.** 0.70.0 (2026-12-23) lists problems that can give a wrong part without a warning, and it
  refuses some large older designs. Move only when a fix is needed and all our tests pass on the new version.
- **One file per mechanism, one owner per file.** We found no way for two people to edit one design at once.
- **At most two SolidCraft checks at a time** on one computer.
- **Geometry says whether it fits, physics whether the motor can do it, a prototype what the game piece does.** A real
  measurement wins. Physics gives a range and raises a flag; it never rejects an idea by itself. Every number says where it
  came from: measured, vendor or guessed.
- **Nothing rough goes into the real design**, only its sizes.

## Dropped or changed from the old plan

| Old step | Now |
|---|---|
| T2, T3: the same drive drawn in Onshape, side by side | Dropped. Step 2 tests the way out, step 10 tests a student, D decides |
| T4: a button for students | Step 13, only if needed |
| S7: kickoff steps, mentor trial | Steps 3 and 4 |
| S9: clean up, remove the rough Onshape library | The pages are step 3. Removing the public library waits for D and the lead's OK on the exact list: other teams may use it |
| S4, S5: physics | Step 11, once there is a real robot to run it on |

## Parked

- (8c) A first pass on this computer, from an empty folder (2026-12-23): setup, an example built and checked, a copied robot, a
  start file and a real intake all worked by the pages' own commands. Two faults of the new start file were found and fixed. Still to
  do: someone who doesn't know Cortex, with a new idea of their own.
- (8b) `start.py` was tried on eight rough robots: every joint within 0.001 in and 0.002 degrees of the rough one in every
  position. One (a lift's arm) got plates, a tube and an axle, and passed the full check.
- (8) **Compared with strong teams** (2026-12-23, `research/intake_comparison.md`): links, weight, gearing and roller speed match
  theirs. **Version 2 is built and passes the full check**: 21.25 in covered (was 17), a strong front bar, tube rollers, on SDS's corner blocks.
  Still open: the front roller that can lift, for a coral that comes end-on.
- (8) **Fold or slide** (`research/slide_or_fold.md`): a tie for the motor. Slide when the hopper should grow or the ceiling is low. Drawn
  rough only; a real one waits for the game.
- **Choosing between good options** has its own page now, `choosing.md`, and a table in the brief. Ideas from another team's Claude-made
  robot are in it. From there, still to add: wires (9), load and margin per part (12).
- (8) Roller speed, pull, swing time and what a hit does are in `real_check` now.
- (8) `real_check` full: about 2 minutes. New in it: belts, gears, walls too thin to cut, reach, height, and what holding it up takes.

- **Everything inside Claude Desktop, or Claude's own sandbox**, so it runs on a Chromebook (the lead's idea, 2026-12-23,
  not a high priority). First question: does SolidCraft's command line run on Linux?

- (2) Holes that just touch come in faulty (two stand-in rails, fixed). `real_check.py` could look for them.
  Part numbers arrive only inside the names: fill the field by hand or with a small script if the team keeps parts there.
- (6) The elevator still places its own parts, so its bolts don't follow and the new check can't read it. Moving it to the kit is
  only worth it if the team wants to use that elevator.
- (7) `real_check.py`: quick about 5 s, full about 3 minutes. The elevator's mistakes were planted in the arm drive, at the joint most
  like them. It checks chain length; belt length comes with the first belt made by the kit.
- (1) The arm drive sits tight: the hinge 1/2 in further forward puts the ring into the floor, 1/4 in further back puts a chain nut
  into a swerve module. The quick check names both. 1/4 in higher is clear.
- (3) A person's own robot files couldn't be used at all: they were only looked for inside Cortex, which the plugin keeps
  read-only. Now they go in `robots/` in the work folder. A copied robot was built and checked from a new work folder on this
  computer; a mentor's own computer is step 4.
- (5) The arm drive takes 24 sizes from the rough low arm (`arm_drive.SHARED`), and `side_view.differs` names any that no longer
  agree. The elevator has no rough robot behind it, so it has nothing to share yet.
- (9) For the whole robot, check mechanisms only against each other (`skip_within: "component"`), each one alone in its own file.
- Turning the arm drive's chain, gears and motors into exact models: simple shapes are enough to check fit.
- Laying parts out on a sheet for the laser: done by hand or in Onshape.
- What the trials found about the practice robots (tight spots, guesses, sizes to measure): `plan_trials.md`.
