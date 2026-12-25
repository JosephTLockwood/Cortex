# Choosing between good options

For any mechanism: intake, lift, arm, shooter, climber. There is rarely a best one, so the question is **which fits this game, this
robot and our shop**. This page is how to decide.

**Ideas come from the game and from the students, not from old robots** (the lead, 2026-12-23). If we start from what others built, we
get copies of it, and we practise copying instead of designing for a game nobody has seen. So:

- **Claude offers no past robot while ideas are being made**, and doesn't look one up. Somebody asks for one: fine, but after our
  own ideas are drawn.
- **Never one from the game being practised**, asked or not: that is the answer sheet.
- An idea nobody has run counts the same as any other. It loses on facts, never on being new.

## The way to decide

1. **Say what the choice has to do**, from the game and the brief, as things you can check: which pieces, how many at once, how
   high, how low the robot must stay. Not "a good intake".
2. **Two or three options, never one**, and at least one that is unlike the others. Get them by asking how the piece could move there
   at all: rolled, dragged, scooped, dropped, thrown, carried. Then what could move it, and from where. Say for each what has to be
   true for it to work.
3. **Knock out what doesn't fit**: outside the rules' limits, no room next to the other mechanisms, parts we can't make or buy.
   A rough robot (`/cortex:concept`) shows whether it fits.
   **Then dial each one in** ([dial_in.md](dial_in.md)): a good idea with first-guess sizes loses to a worse one that was tuned.
4. **Compare what is left on the same job**: same width, same rollers, same motor. Otherwise you compare how well they were drawn.
   Numbers that differ by less than about 20 % are a tie: our weights and frictions are no better than that.
5. **On a tie, take the one that** (in this order) has fewer moving parts, breaks in a way we can fix between two matches, leaves
   more room for the next mechanism, we know how to build. "We always do it like this" isn't on the list.
6. **Write it down in one line** (the table below), with what would change our mind.
7. **Test first what we know least.** Every option names its riskiest part and gets that prototyped, a familiar one too.
8. **Try to break the picked one** before real parts: [rough_check.md](rough_check.md).

The lead approves the rough robot before any real design starts. Going back is cheap until then and expensive after.

## The decision table

It goes in the brief (`docs/brief_template.md`), one row for each choice that would give a different robot.

| Decision | Our options | Riskiest part of each | Picked | Why | What would change it |
|---|---|---|---|---|---|
| Getting the intake over the bumper | folds on links; slides on rails | folds: the pivots in a hit. Slides: sticking when pushed off-centre | folds | tie on speed and strength; the hopper doesn't have to grow | the game wants a hopper that grows |

## What past robots say

**Only when somebody asks, after our own options are drawn.** It is here to check a worry ("does a slide stick?"), not to pick from.
Leans, not rules. "Ran" means we read it in that team's binder, CAD or post; where, is in the build guide's pages. Rows marked ° were
read by another team's project (below), not by us.

### Intake

| Choice | Lean | Because |
|---|---|---|
| Under the bumper, or over it | Under when the piece is flat and the rules allow a gap (2024: 254, 1690, 2910, 2056). Over for tall or many pieces | Nothing moves, so nothing breaks. Over the bumper reaches wider and into corners |
| Over it: fold, slide or a plain pivot | **Pivot** if its swing has room. **Fold** (4-bar) if not. **Slide** if the hopper should grow with it | 5414 tried a 4-bar and kept the pivot, and another team went back to one once there was room. The numbers: [slide_or_fold.md](research/slide_or_fold.md) |
| Rollers | Firm smooth tube for a soft piece, soft wheels for a hard one | A tube grips over its whole length; wheels give way. Both ran on soft fuel in 2026: tubes on 254, 2056 and 4414, wheels on 955 and 1690 |
| On the scorer, or separate | Separate if the piece is picked up while something else is happening. On the scorer if one place is enough | Separate needs a hand-off, and each hand-off can drop it (2056 watches every one with a sensor) |

### Getting high

| Choice | Lean | Because |
|---|---|---|
| Elevator, arm, or both | **Elevator** for several heights at the same distance. **Arm** for one or two heights, or for passing over the robot. **Both** only when neither reaches alone | An arm is fewer parts but swings through the robot. 254 (2025) found that moving both at once was slower than driving in |
| Elevator: continuous or cascade | **Continuous**, belt or rope | 4 of the 5 strong 2025 elevators we could read. A cascade's stages all move at once, so its first belt carries double |
| Pivoting arm that also gets longer | Only for a reach the frame can't give otherwise | 2910 (2025) ran one: 25 to 65 in. It is an elevator and an arm at once to build and to tune |

### Shooter

| Choice | Lean | Because |
|---|---|---|
| Wide drum or single wheel | **Drum** when several pieces leave side by side. **Wheels** when one leaves at a time | 2026: 254, 2910°, 6328° and 581° drums; 4414, 2056° and 359° wheels |
| Turret or aim with the robot | **Aim with the robot** unless it must shoot while driving somewhere else | Both worked in 2026: 4414 won the Championship with one, 254 dropped its own in January. A turret is one more thing to wire and to break |
| Fixed or moving hood | **Fixed** if every shot is from one or two places. **Moving** otherwise | 254, 4414, 581° and 2056° all moved it in 2026, geared 77 to 141 turns to 1 |
| Heavier wheel | Yes, when the shot has to repeat; 254, 4414, 2910°, 6328° and 581° added weight | It drops less speed per shot, and takes longer to spin up |

### Climber

Not studied enough to lean. Look at that year's kind of climb first, and ask what it costs the other mechanisms in room and weight.

## Decide once, use everywhere

Not a choice each time. The same part in every mechanism means fewer spares and fewer mistakes:

- Rollers: 2 in tube in a sleeve on printed plugs, or 2 in soft wheels, on 1/2 in hex.
- Front mounts: SDS's corner blocks between the swerve plates, for whatever goes on the front.
- Gearboxes: bought planetary ones. Motors: Kraken X60 and X44.
- Joints from the kit (`cortex/concept/kit.py`, the code that draws real parts): they bring their own holes,
  bolts and checks.
- **Belts: 18 teeth or more on the motor, or a 15 mm belt, wherever a jam can stall it.** 12 teeth with a 9 mm belt is outside the belt
  maker's tables° and carries about 6 in-lb; a Kraken X44 gives 4.9 at 40 A and 10 at 80 A. So with 12 teeth: limit it to 40 A.

## Where this came from

The table idea, the approval after a rough model and the test-first list were compared with the
[BeforeCore 2027 robot](https://github.com/edanliahovetsky/opus-5-6-beforecore-2027-robot) (read 2026-12-23), a whole robot designed by
Claude for a made-up game. It was drawn, never built, so it proves how to organize the work, not that the robot works. It shows no
licence, so nothing was copied from it. What the marked ° rows say is its reading of the teams' binders; we haven't checked it.

| It does | We |
|---|---|
| A real team behind every choice, in one table | **Took the table, not the teams**: that copies old robots (the lead, 2026-12-23) |
| Tries to break the rough model against real parts first | Now ours too, without comparing to other teams: `rough_check.md` |
| Rough model, approval, then detail | Already the same |
| One file with every size of the whole robot | Have it per mechanism; the whole robot is step 14 in `plan.md` |
| A list of what to test first | Already the same (`PROTOTYPE`) |
| Load and margin for each part that carries something | The intakes have it (`loads`), and we ask for twice the load. Others: when they are next worked on |
| Looks for wires, and for holes with no bolt in them | We find holes no joint asked for. The intakes keep room for the wires that move (`wires`) |
| Checks each design against its own rules, again after every change | Already the same (`real_check`), and through the whole motion |
