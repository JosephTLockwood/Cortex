# Dial it in: from "nothing collides" to "good enough to pick"

A rough robot that fits is not yet a good one. One command looks at it from every side we can and writes one page:

```
uv run python -m cortex.concept.dial --game <id> --idea <name>
```

(`./cx python ...` in a work folder.) It takes about ten minutes; a robot with many bodies or game pieces takes up to an hour,
and wants `--minutes 60`. Let it run and open the page it names,
`.cache/dial/<id>_<name>/page.html`. The page fills up as it goes. It **never picks and never rejects**: you do.

## Read the page from the top

| Part | What to do with it |
|---|---|
| The blue box | What is wrong, and the next step by the stop rule below |
| 1. As drawn | Hits come first: fix those in the drawing. Then the goals that aren't met |
| 2. Each size | **What holds each number back?** It says what stops a size and how much room is left. "The end of its range": is that range real, or did we just copy it? |
| 3. Sets of sizes | Up to five, each clear in SolidCraft, in every position and on every move. Talk over what each one gives up. "Only if a fact turns out right": go and measure that fact |
| 4. Weight, motors | Three numbers: light / likely / heavy. LOOK means "work this out better", not "throw it away" |
| 5. Test first | The top one can change the most. Start building it now; drawing goes on beside it |
| Not looked at | Nobody knows whether these are fine. Read it every time |

## Going round

1. Change **one thing**: put a hit right, or write one set's sizes into the robot's file, `games/<id>/<name>.yaml`.
2. Run it again. `--no-search` leaves out part 3 and is much quicker while you are still fixing hits.
3. Write down in one line what you changed and what it did.

## When to stop

Stop as soon as **one** of these is true:

- every goal is met with room to spare, and SolidCraft finds no hit in any position or on any move;
- what holds it back is something only a prototype can answer: build that;
- the next step gains less than 20 % of what is good enough. Our guesses are no better than that;
- half a day has gone into this one idea.

Then put it beside the others (`/cortex:compare`).

## What the page needs from you

A new robot has none of these yet. The page still draws it and checks positions and moves, says what is missing, and leaves
the rest out. All of it goes in the idea's file; copy the nearest robot's and change it.

| Part of the file | What it is | How to write it |
|---|---|---|
| `goals` | what makes it good, and what is good enough | the top of [goals.py](../cortex/concept/goals.py) |
| `limits` | what it must not break, with the room we want left | the same |
| `ranges` | how far each size may go, and why | the same |
| `weights` | what it weighs and what moves it. All guesses, until you weigh something | the top of [weights.py](../cortex/concept/weights.py) |
| cards in `prototypes/` | one for each size marked `TEST` | copy one from `games/crescendo_2024/prototypes/` |

Sizes are read from top to bottom: one may only use sizes written above it. A held piece that wheels grip is drawn just touching
them: grip drawn in is a hit in the positions, and then no set of sizes can count. Its real grip is for the prototype.

**A forgotten limit is the dangerous one.** The search uses every gap it isn't told about. If a set of sizes looks silly, ask
which limit is missing and write it down. The ones people forget are about the game piece: how far off the middle it may come in, what
stops it, and what holds it when no wheel turns. The page checks a piece that arrives perfectly.

`uv run python -m cortex.concept validate --all` finds spelling mistakes in goals, limits and ranges. A mistake in `weights` is
named on the page.
