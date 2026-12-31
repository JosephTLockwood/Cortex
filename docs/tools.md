# The tools, and when to use each

Type `./cx python -m ...` in a work folder; in a copy of Cortex, `uv run --extra concept python -m ...` works too.

## The game (`cortex/game`)

| Command | What it does |
|---|---|
| `cortex.game games` | the game packs |
| `cortex.game brief --game ID` | rules, pieces, scoring and target spots on one screen |
| `cortex.game validate --all --quotes` | finds any number without a source, and any quote that isn't in the manual |
| `cortex.game fetch --game ID` | the manual (a download: ask first) |
| `cortex.game field --game ID`, `cortex.game mark ...` | reads the official field file; measures a target or pickup on it |

`cortex/game/fly.py`: the way a piece flies from a point at an angle and speed (no drag, no spin: allow 20 % more speed).

## The sums (`cortex/calc`)

| Question | Where |
|---|---|
| Does the battery sag, does the breaker trip, does a motor overheat? | `cortex.calc.power match.json` (its top says how to write the file) |
| Which material, how thick, how heavy? | `cortex.calc.materials`, `cortex.calc.materials plate --moment 200 --wide 2` |
| Is this part strong enough? | `strength.py`: shafts, tubes, hubs, screws, gear teeth, chain. At least twice as strong as needed |
| Which gear ratio, how fast, will it hold, does the robot tip? | `quick.py`, `motors.py` |
| Belt or chain length and centre distance | `belts.py`, `chains.py` |
| Our own gearbox: which gears, collars and spacers | `gears.py` |
| Which screw, spacer or bearing | `hardware.py`, `parts.py` |
| Roller speed and pull, a slide that sticks | `intake.py` |
| How long a wire over a joint has to be | `wires.py` |
| Windows in a plate to make it lighter | `cortex.calc.pockets plate.json` (it knows no loads: a person looks it over) |

The ones without a command are Python functions: import them, and show the sum with the numbers that went in.

**What no sum here covers**: a crash, thousands of hits, a joint that works loose, how a piece grips. Those are for a prototype and a mentor.

## The drawing tools (`reis/`, by Reis Simpson, MIT)

| Folder | For |
|---|---|
| `robot-sketch` | the moving 2D sketch (needs Node) |
| `frc-parts` | makers' CAD for 1,181 of 1,442 parts, with mounting points |
| `robot-workflow` | the order of work, a drivetrain in two commands, the belly pan, "is it finished?" |
| `robot-wiring` | power and CAN wires |
| `cad-viewer` | a fast viewer page for a heavy robot (untried by us) |
| `frc-robot-rulebook`, `cad-design-style`, `printed-part-threads` | how to design, look and thread things |

His rules are our base; our few changes are in [rules.md](rules.md). What we changed in the copy, and how to get his updates: [reis.md](reis.md).
