# Choosing between good options

For any mechanism: intake, lift, arm, shooter, climber. There is rarely a best one, so the question is **which fits this game, this
robot and our shop**. This page is how to decide.

**Ideas come from the students and from good robots of other games.** Reis's rulebook says where to look (section 11): 1678, 2910, then that
season's top 25. For each job find two or three that solved the same problem, say what each did, why it worked and what they changed
during the season, and check it against our shop. Name the team. Then:

- **Take the reason, not the shape.** Their game, frame and machines were not ours.
- **An idea nobody has run counts the same.** It loses on facts, never on being new.
- **The one limit**: designing for a past game, don't draw from robots of that year ([rules.md](rules.md)).

What we have read ourselves is in [past_robots.md](past_robots.md) and the [build guide](build_guide/README.md).

## The way to decide

1. **Say what the choice has to do**, from the game and the brief, as things you can check: which pieces, how many at once, how
   high, how low the robot must stay. Not "a good intake".
2. **Two or three options, never one**, and at least one that is unlike the others. Get them by asking how the piece could move there
   at all: rolled, dragged, scooped, dropped, thrown, carried. Then what could move it, and from where. Say for each what has to be
   true for it to work.
3. **Knock out what doesn't fit**: outside the rules' limits, no room next to the other mechanisms, parts we can't make or buy.
   A sketch (`/cortex:sketch`) shows whether it fits. Then try a few sizes on each: a good idea with first-guess sizes loses to a worse
   one that was tuned.
4. **Compare what is left on the same job**: same width, same rollers, same motor. Otherwise you compare how well they were drawn.
   Numbers that differ by less than about 20 % are a tie: our weights and frictions are no better than that.
5. **On a tie, take the one that** (in this order) has fewer moving parts, breaks in a way we can fix between two matches, leaves
   more room for the next mechanism, we know how to build. "We always do it like this" isn't on the list.
6. **Write it down in one line** (the table below), with what would change our mind.
7. **Test first what we know least.** Every option names its riskiest part and gets that prototyped, a familiar one too.
8. **Try to break the picked one** before full 3D: do real motors, bearings and bolts fit in it, does it do every job in the brief, and
   what carries the load?

The lead approves the sketch before any full 3D starts. Going back is cheap until then and expensive after.

## The decision table

It goes in the brief (`docs/brief_template.md`), one row for each choice that would give a different robot.

| Decision | Our options | Riskiest part of each | Picked | Why | What would change it |
|---|---|---|---|---|---|
| Getting the intake over the bumper | folds on links; slides on rails | folds: the pivots in a hit. Slides: sticking when pushed off-centre | folds | tie on speed and strength; the hopper doesn't have to grow | the game wants a hopper that grows |

## Decide once, use everywhere

Not a choice each time. The same part in every mechanism means fewer spares and fewer mistakes:

- Rollers: 2 in tube in a sleeve on printed plugs, or 2 in soft wheels, on 1/2 in hex.
- Front mounts: SDS's corner blocks between the swerve plates, for whatever goes on the front.
- Gearboxes: a bought planetary when that does the job; our own gears between two plates where they make sense, no bigger
  than the job needs. Motors: Kraken X60 and X44.
- **Belts: 18 teeth or more on the motor, or a 15 mm belt, wherever a jam can stall it.** 12 teeth with a 9 mm belt is outside the belt
  maker's tables° and carries about 6 in-lb; a Kraken X44 gives 4.9 at 40 A and 10 at 80 A. So with 12 teeth: limit it to 40 A.

## Where this came from

The table, the approval after a first model and the test-first list were compared with the
[BeforeCore 2027 robot](https://github.com/edanliahovetsky/opus-5-6-beforecore-2027-robot) (read 2026-12-23), a robot Claude designed for a
made-up game; it was drawn, never built. Nothing was copied. The marked ° rows are its reading of teams' binders, which we haven't checked.
