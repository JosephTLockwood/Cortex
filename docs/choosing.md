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

What past robots leaned to is on a page of its own, [past_robots.md](past_robots.md). **Open it only when somebody asks, after our
own options are drawn.**

## Decide once, use everywhere

Not a choice each time. The same part in every mechanism means fewer spares and fewer mistakes:

- Rollers: 2 in tube in a sleeve on printed plugs, or 2 in soft wheels, on 1/2 in hex.
- Front mounts: SDS's corner blocks between the swerve plates, for whatever goes on the front.
- Gearboxes: a bought planetary when that does the job; our own gears between two plates where they make sense, no bigger
  than the job needs. Motors: Kraken X60 and X44.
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
