# Old roadmap: the SolidCraft trials (2026-12-21 to 2026-12-23)

**Nothing is worked from this page.** The roadmap is `plan.md`. This one is kept for what the trials found, mostly under
"Parked": traps, sizes still to measure, and open questions about the practice robots.

Rough ideas are designed in SolidCraft. The real robot is designed in Onshape. Nothing rough goes into the real
design. Kickoff is 2027-01-09. The old plan is `plan_onshape.md`; nothing is worked from it.

## The goal

From "here's the game" to "here's what we should prototype" in a day or two after kickoff. Each idea gives: a rough robot
everyone can look at; a clear answer on whether it fits, reaches and moves without hitting itself; a short list of what to
prototype; and starting dimensions for the real design. The team picks its robot after prototypes, not from the CAD alone.

## The flow we are building

1. **Goals**: heights, reach and size limits from the game.
2. **2D side view**: each idea as lines and joints, every pickup and scoring position in one sketch. A top view when
   width matters.
3. **Rough 3D**: simple shapes driven by that sketch; every move checked for collisions.
4. **Physics on the best few**: motor size, move time, loads, tipping.
5. **Prototype**: anything about how a game piece behaves.
6. **Real design in Onshape**, from the chosen dimensions.

## When physics, geometry and the real robot disagree

They answer different questions. Geometry: does it fit and reach? Physics: can the motor do it, how fast, and how
hard does it pull? A real test: what actually happens?

- **A real measurement wins**, once the test itself is checked (right part, right units, repeated).
- **Physics can't overrule geometry.** Both use the same model, so a collision or a missed reach stays a problem
  whatever the simulation says. If the two put a part in different places, the model is wrong: stop and fix it.
- **Geometry can't overrule physics either.** "It reaches" does not mean "the motor can lift it".
- **Physics never rejects an idea by itself.** It raises a flag and a person decides.
- **Physics gives a range, not one number.** Run it with light and heavy guesses for weight and friction:
  - works at both ends: go on;
  - works at one end only: prototype or measure before relying on it;
  - fails at both ends: check it by hand, then change the design or choose to test it anyway.
- **Every input says where it came from**: measured, vendor or guessed.
- **When a real test disagrees**, write down predicted and measured, find the wrong input, and correct that. No hidden
  correction factor. If the cause can't be found, stop using physics for that kind of question.
- **Not simulated here**: bending, backlash, joint friction, battery sag, game pieces touching things.

## Steps

Work goes in this order, one step at a time. A step is done when its "done when" is true; mark it `[x]`. Something new
found on the way goes under "Parked" unless it blocks the step. Changing the steps is the lead's decision.

| Step | What we test | Needs | Done when |
|---|---|---|---|
| [x] S1 | **2D drives 3D.** One lift and arm from a past game, as a side view that drives a 3D model | none | Ten dimension changes, one after another, each put the 3D tip within 0.01 in of the sketch; an impossible reach is refused with a clear message |
| [x] S2 | **A full rough robot.** Add frame, bumpers, intake, game piece and field target | S1 | The lead opens it in SolidCraft, recognises the robot, and changes one dimension without help |
| [x] S3 | **Moves and collisions.** Every pickup and scoring move, with pictures and a short animation | S2 | Collisions planted on purpose are all found, clean moves raise none, and the lead can compare two ideas from the pictures |
| [x] S8 | **Dry run.** A past game with a different piece, three very different ideas, goals through comparison (shape and movement only) | S3 | The three can be compared on screen, and what each one needs prototyped is listed; swerve modules are drawn and every move is checked again; the time and tokens each idea took are written down; what was slow or confusing is fixed or parked |
| [x] S6 | **Into Onshape.** A rough robot's dimensions start a real design; the low arm from S8 is the practice example, not a chosen robot | S8 | A real Onshape sketch is made from the dimension list, with no SolidCraft shape and no rough library part in it |
| [ ] T1 | **Real arm drive in SolidCraft.** The low arm's hinge, side plates, a bought planetary with a Kraken, and its bolts, from the same dimension list as S6 | S6, the hardware trial (`research/solidcraft_shaper_plan.md`) | The mechanism is there with real part numbers, a parts list and laser files; nothing collides in any arm position; changing arm length, hinge position and a plate updates everything; what it can't do is listed |
| [ ] T2 | **The same drive in Onshape**, from the S6 layout, with FRCDesign's parts and FRCShaper | S6, T1's written spec | The same mechanism to the same spec, with a parts list and laser files |
| [ ] T3 | **Compare and decide.** Time, mistakes, how a change goes, and a student making the same change in both | T1, T2 | The two are side by side on one page, a student has tried both, and the lead decides where the 2027 robot is built |
| [ ] T4 | **A button for students** in SolidCraft's window: fill bolt holes, one Undo takes it back | only if T3 picks SolidCraft | A student who hasn't seen it uses it without Claude |
| [ ] S7 | **Kickoff steps, then a mentor trial.** Write the flow as simple instructions; a mentor follows them on their own computer | S6 | A mentor who hasn't used it installs SolidCraft, opens a concept and takes one idea of their own to a rough robot, from the instructions alone; the version everyone uses is written down |
| [ ] S9 | **Clean up.** Rewrite the skills, docs and setup for this flow, and remove the rough Onshape library | S7, S8, the lead's OK on the exact list | Nothing in Cortex offers a rough part to a real design, and the tests pass |
| [ ] S4 | **Physics on one mechanism**, kept short; only if there is time before kickoff. Holding load, move time, motor size, tipping, as ranges | S8 | Results match hand calculations within 5 %, and light and heavy guesses give a sensible range |
| [ ] S5 | **Physics against a real mechanism.** Weigh and time one the team already has | S4, a mechanism to measure | The prediction is written down before the test; the measurements fall inside the range, or the wrong input is found |
| [ ] K | **Kickoff**, 2027-01-09 | S9 | |

- **Order changed 2026-12-22 (the lead):** S8 came right after S3, to try the flow on a new game. No robot has to be
  picked from it: the past games only test the flow. Then S6, S7 and S9; S4 only if there is time. The numbers stayed
  the same.
- **T1 to T4 added 2026-12-23 (the lead):** try the new stack for real parts before kickoff and compare it with S6. The 2027 robot
  stays in Onshape unless T3 says otherwise, decided by 2027-01-04. S7 doesn't wait for them.
- **S5 is not needed for kickoff.** Until it is done, every physics result is labelled "not checked against a real robot".
- **Decision day is 2027-01-04.** If S8 hasn't passed by then, the lead decides whether kickoff uses the old flow.
  S9 waits for S8 so that the choice stays open.
- **S9 needs care**: the online library is public, so other teams may be using it. Check before removing anything there.

## Already known (tested 2026-12-21, SolidCraft 0.69.1)

- A sketch solved both arm angles from two target heights and refused an arm that was too short.
- **Trap:** a joint angle read from a sketch stays one change behind, with no warning. `joint.solve` after every
  change fixes it; a rebuild does not. S1 must do this every time and check the result.
- On one simple arm, holding torque and free fall matched hand calculations. `motion.load_case` and
  `assembly.stability` also ran.
- `motion.simulate` ignores joint friction and has no contact between parts. No stress analysis was found.
- Kept from the old work: `cortex/concept/draft.py` already builds joints, checks moves and takes pictures in SolidCraft.

## Parked

- (S1, solved in S2) A joint that reads a sketch's measured value stays one change behind, and a joint at its limit just
  stops without a word. Now the joints read formulas of the dimensions (no `joint.solve` needed), and rules saved in the
  design refuse a target out of reach and say why. Both were measured with plain parameter changes on the command line,
  and the lead saw both in the window (2026-12-22): `tilt` to 20 deg moved the 3D, `travel` to 50 in was refused. The sketch still solves the positions a second way as the check.
- (S2) **The lead's robot has no arm** (2026-12-22): an elevator with one fixed roller above and one below the coral, no
  motors but the elevator's and the shooter's, loaded from a tray at the back. So S2 built the first of the "unusual
  ideas" below early; the S1 lift and arm still builds beside it. A robot is one file (`lift_arm.py`,
  `lift_shooter.py`), the field another (`reef_shapes.py`), the numbers `games/reefscape_2025/<idea>.yaml`.
- (S2) **L4 needs a prototype.** The coral leaves at 35 degrees and the L4 branch is vertical. Gravity bends the path of
  a thrown coral but doesn't by itself turn it: the turn has to come from tipping off the roller, touching the branch,
  or the two rollers running at different speeds. The model only aims it 3 in above the tip (a guess).
- (S2) With the shooter inside the frame, the coral's nose is 7.5 in from the L2 and L3 tips when let go. `shooter_x`
  trades that gap against sticking out of the frame at the start (R102).
- (S2) Not drawn: motors, swerve modules (wheels only), L1, the coral station. The rollers just touch the coral, with no
  squeeze. The elevator's middle stage has 8 in of overlap left at full travel, not checked for strength.
- (S2) Several guesses are marked GUESS in each dimension's comment in SolidCraft. `reef_face` needs a check against the
  field CAD: the manual doesn't say how the REEF's 65.5 in is measured.
- (S1) A bare number is taken as mm, so `side_view.py` asks for a unit. SolidCraft's agent tools (MCP) can't open files
  in this folder unless it is allowed (`--allow-path`).
- (S1) The lift and arm's tip still goes to the branch's highest point, with no room for a coral. The shooter has it.
- **Unusual ideas to try in S8** (the lead, 2026-12-22): an elevator with a fixed end effector that shoots coral; a robot
  that never places coral but shoots it so it flips in the air onto the branch. Geometry can draw the release point, the
  flight arc and the coral's turn on the way; whether it stays on is for a prototype. The first is drawn already (S2).
- (S3) **The arm robot can't just come down after scoring.** With a coral left on L2 or L3, lowering the lift straight
  down puts the claw's top roller into it. It has to back away, or lift the arm, first. The shooter comes down clear.
  Backing away isn't modelled: the robot stands still with its bumpers on the reef in every move.
- (S3) The arm robot loads from the same kind of back tray (the lead, 2026-12-22). Its claw has no joint, so the arm's
  angle sets the coral's: 35 degrees down at L2 and L3, about 80 at L4. For L4 the lift goes up first, then the arm comes
  down. Its tray's floor ends 37.9 in up at the back, just above the CORAL STATION opening's bottom edge (37.5 in).
- (S3) Loaded, the arm robot's coral sticks 3.4 in past the frame: it can't start a match like that (R102).
- (S3) S1's idea of the arm's tip on the branch left no room for a coral. With the coral's nose 1 in from the tip when
  let go, it hits the branch above on the way up; 3 in clears it by 0.7 in. All these sizes are guesses.
- (S3) **Trap:** a construction plane or a face picked for a joint lands in the wrong place if the part has already been
  moved by another joint. Make such joints first.
- (S3) SolidCraft measured 0.0009 in between two cylinders that just touch, and sometimes can't work out how much two
  solids share (it still gives the distance). `moves.py` allows for both.
- (S3) At most two SolidCraft processes run at once, at low priority (`draft.GATE`). The computer froze once with eight
  running, but the lead had a lot of other programs open too (2026-12-22), so the cause isn't known. Two is a precaution.
- (S3) **At the start of S8**, take the coral and reef out of `moves.py` and `compare.py`, so a game piece and a field
  plug in (the lead agreed, 2026-12-22). Do it on a past game with a different piece, such as 2024's ring.
- (S8, solved) `moves.py` and `compare.py` name no game now: a robot file says which field file it belongs to, and that
  one has the piece, the places, the views and the facts. The two REEFSCAPE robots gave the same answers before and after.
- (S8) **What each 2024 idea took**, from its first line to its last move checked, with the shared tools ready:

  | Idea | Time | Tokens written / newly read |
  |---|---|---|
  | Straight through | 12 min | 25,000 / 39,000 |
  | Low arm (the lead's) | 7 min | 11,000 / 15,000 |
  | Turntable | 16 min, about 11 of them waiting for the check | 15,000 / 137,000 |
  | Shared tools and the 2024 field, once | 16 min | 76,000 / 107,000 |

  Straight through also took a later fix (its way in), not in its row. Read off the session's own record. The time to agree on the ideas and work out their first sizes is not in the rows.
  A long session also rereads itself at every step: 2 to 4 million tokens an idea, at a much lower price. The
  turntable's new reading is so high mostly because the session was summarized and loaded again in the middle of it.
- (S8, fixed) Reading an idea file took 10 s, because the whole game pack was read again for every number. Now 0.4 s.
- (S8) **Moves have to be checked again after any size changes.** Raising robot 1's shooter broke a move that had been
  clear, and only the comparison, which checks everything, showed it. The cause was the path as drawn, not the robot.
- (S8) **Open for the lead, with the default taken** (2026-12-22):
  - "Probably can't score speaker" about the straight-through robot was read as the AMP. If SPEAKER was meant, its
    shooter goes away.
  - Defaults the lead agreed to: no climbing, no TRAP, one ring preloaded, no passing across the field.
  - The turntable robot shoots back out of the end it was loaded from, turning in between. A pass-through would be longer.
  - Every angle assumes the robot stands squarely at its target; the podium shot assumes it turned to face the SPEAKER.
- (S8) **A full turn of a turntable takes 1 to 3 minutes to check**, everything else 5 to 70 s: the path is long and
  every piece has to be looked at along it. Slower when the computer is busy.
- (S8) **A stiff ring needs room to turn.** Bending it from the floor up to the speaker in robot 1 took a 13 in bend and a
  shooter 16 in up. In the first try its back end went through the floor plate, in the second its middle through a
  roller. The real ring is soft foam, so a prototype may allow a tighter bend.
- (S8) The straight-through robot could reach the AMP with a deflector that pops out (the lead's idea, 2026-12-22). Not
  drawn. It would also be the first step from that robot to the low arm.
- (S8) Tight spots in the low arm and straight-through robots: the floor plate sits 3/8 in off the carpet, and the back
  frame rail is raised to let the ring in (see the S8 check lines).
- (S8) The turntable robot can't pick up from the floor, and nothing is drawn for how wires get past the turntable.
- (S8) **Trap:** SolidCraft can't measure a ring (torus) exactly touching a cylinder. Rollers are drawn 0.05 in off it.
- (S8) **Trap:** with several loose parts on each other, make the outermost part's joint first (see `Design.loose`).
- (S8 check, 2026-12-22, fixed) **The swerve modules were missing, and two 2024 robots didn't fit between them.** All five
  robots now have four MK5n blocks, 6.7 in in from each frame edge (measured, `docs/decisions.md`), and a belly pan with
  its corners cut 7 in. The frame has its own length and width.

  | Robot | Narrowest frame that clears | Drawn | Perimeter (limit 120) | Lowest / driving height |
  |---|---|---|---|---|
  | Low arm | 29.6 in wide: the hinge posts are 16.2 in over them | 26 x 30 in | 112 in | 3/8 in / 7.5 in |
  | Straight through | 27.9 in wide: the feed roller is 14.5 in, the ring 14 | 26 x 28 in | 108 in | 3/8 in / 18.6 in |
  | Turntable, both REEFSCAPE robots | fit as they are | 26 x 26 in | 104 in | 1.5 in / turntable 15.2 in |

  Every move of the five was checked again: the same results as before, all clear but the arm robot's known two (lowering
  with a coral left on L2 or L3). Moving the low arm's hinge forward to get to 29 in puts its tip into the front rail.
- (S8 check) **Still a guess: the module's height**, drawn 1.5 to 6.17 in up. 6.17 in is from a community spreadsheet, not
  SDS; measure ours. The block fills the whole corner, so it can raise a false alarm. It can also miss a hit above or
  below it, if the real module is taller or its motors hang lower than 1.5 in.
- (S8 check) **Open: the raised back rail has no joint to the back modules.** A module bolts to both rails at 1.75 to 3.75 in
  up; the raised one is at 4 to 6 in, drawn only between the modules. Suggested, not drawn: a short piece of rail at normal
  height at each back corner, long enough for the module's two bolts and hidden behind the module, so the opening stays as
  wide; then the raised rail on posts from those, as 1690 did (`docs/build_guide/frame.md`, F1). It needs a look at the
  real module, and at whether the open back is stiff enough.
- (S8 check) **Bumper backing (R410):** the raised rail is behind the middle of the back bumper (2.5 to 7.5 in up). The
  stretch from its end to the corner is 6.7 in, under the 8 in allowed. The last 1/2 in at each end has only the module
  behind it, as on our normal frame. That counts only if the module's outer face is within 1/4 in of the board: check it
  on the real one.
- (S8 check) **Ring under the bumper: 0.36 in (low arm) and 0.31 in (straight through), was 0.06.** The floor plate starts
  further forward, so the ring stays flat for longer. Most possible is 0.50 in: a flat 2 in ring under a 5 in bumper whose
  top is at R402's 7.5 in. Going on to 0.45 in puts the low arm's lower roller within 1/3 in of the carpet and the hinge
  tube into the ring's way. R408 also allows a 4.5 in board: with the bumper bottom at 3 in that would add 1/2 in and pass
  the 0.75 in other robots left. Not drawn, and the noodles would have to be small ones: the lead's choice.
- (S8 check, 2026-12-22) **The amp needs a prototype.** When the low arm's rollers let go, the ring's front is 6.9 in from
  the pocket's back and its back edge 7.6 in below the pocket; on the turntable robot 3.9 and 3.3 in. It has to keep rising
  and tip in. The page says so too.
- (S8, 2026-12-22) **For the next steps:** the comparison page has a "What to prototype" list per robot (`PROTOTYPE` in
  each robot file). S6 starts from `games/crescendo_2024/low_arm_dimensions.md`: name, value and where each comes from. A
  test fails if it stops matching the design. Most of the arm's sizes are guesses; the raised back rail's joint has none.
- (S6, 2026-12-23) **The low arm's layout is in Onshape**, in the Part Studio `S6 low arm layout`: 71 variables and two ordinary
  sketches, no part, no library. How to repeat it, what was slow and the traps: `docs/onshape_layout.md`. The file is
  `tools/low_arm_layout.js`; a test keeps it the same as the dimension list.
- (S6) **Onshape's REST has a limit after all**: free of the yearly allowance, but reading and changing features stopped for about 24 hours
  after a few hundred calls (until about 2026-12-24, 01:00). Working by hand is not affected. On kickoff weekend it matters:
  count calls, and don't run test loops there.
- (S6) The ring is drawn in the side view as its middle line and its two round ends; its outline would read better. Not added: the limit
  came first.
- (S6) The hinge posts' thickness (0.5 in) and length (1.5 in) came from the rough drawing; the dimension list doesn't have them.
- (2026-12-23) **FRCShaper's features in SolidCraft:** the core worked in a small trial; feature list and next piece in
  `docs/research/solidcraft_shaper.md`. The real robot stays in Onshape unless the lead decides otherwise.
- MuJoCo export runs, but the file hasn't been opened in MuJoCo.
- The browser and Mac versions are untried; S7 covers whichever the mentors use.
- (2026-12-23) **Hardware button in SolidCraft:** tested on plates and on a bought WCP PlanetaryX, which is what the
  team would use (no two-plate gearboxes). Sources, licences, build order: `docs/research/solidcraft_shaper_plan.md`.
  Compared first (T1 to T3); the button is T4, only if SolidCraft wins.
