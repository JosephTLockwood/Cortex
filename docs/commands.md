# Commands and file map

Skills (`/cortex:concept` and so on) run these for you. Use them directly when developing Cortex.

In a copy of Cortex, commands start `uv run python`. In a work folder (made by `/cortex:setup`) they start
`./cx python` instead. `<id>` is a game pack such as `reefscape_2025`; `<name>` is an idea or mechanism.

## Once, and testing

```
uv sync --extra concept    # once: installs the Python packages
uv run pytest              # quick tests; "uv run pytest -m slow" converts real field files
uv run ruff check .        # code style
```

## The game pack

```
uv run python -m cortex.concept games                     # the game packs (* = the active one)
uv run python -m cortex.concept brief --game <id>         # rules, pieces, scoring and markers on one screen
uv run python -m cortex.concept validate --all --quotes   # every pack number has a source
uv run python -m cortex.concept fetch --game <id>         # download the manual (ask the lead first)
uv run python -m cortex.concept field --game <id>         # field STEP to the shape the tools read; check the markers
uv run python -m cortex.concept mark --game <id> NAME --use target --kind opening --piece P --seed x,y,z --entry x,y,z
```

## Rough robots

```
uv run python -m cortex.concept.side_view build --game <id> --idea <name>   # games/<id>/<name>.yaml as a 3D robot
uv run python -m cortex.concept.side_view change FILE.sc tilt="30 deg" --show l4   # or type it in SolidCraft
uv run python -m cortex.concept.side_view check FILE.sc       # 3D against the side view, and what overlaps
uv run python -m cortex.concept.side_view pictures FILE.sc    # a picture of each position
uv run python -m cortex.concept.moves check FILE.sc           # every move all the way: clear, or what hits what
uv run python -m cortex.concept.moves check FILE.sc --move "l3 to l4"       # one move
uv run python -m cortex.concept.dial --game <id> --idea <name>   # one page: how good, what stops it, better sizes (10 min)
uv run python -m cortex.concept.dial --game <id> --idea <name> --no-search   # the same without looking for better sizes
uv run python -m cortex.concept.goals --game <id>             # goals, limits and ranges, from the formulas only (seconds)
uv run python -m cortex.concept.guesses --game <id>           # what to test and measure, for all the game's robots
uv run python -m cortex.concept.moves compare A.sc B.sc       # one page side by side, in .cache/moves/compare.html
```

`dial` writes `.cache/dial/<id>_<name>/page.html` and the sets of sizes that count as `set_A.sc`, ... beside it
([dial_in.md](dial_in.md)). `tune` is its size table and search alone.

`build` puts the file in `.cache/side_view/` unless you give `--out`. A move check takes a few minutes (25 for a robot with twelve game pieces) on a busy
computer. Cortex runs at most two SolidCrafts at once; another command waits for its turn.

## Real mechanisms

```
uv run python -m cortex.concept.start new --game <id> --idea <rough robot> --name my_arm   # writes robots/my_arm.py
uv run python -m cortex.concept.start make my_arm            # design, laser files, parts list in .cache/real/my_arm/
uv run python -m cortex.concept.real_check my_arm FILE.sc    # after each change
uv run python -m cortex.concept.real_check my_arm FILE.sc --full     # before anything is cut
uv run python -m cortex.concept.bumper_intake build --game <id>      # the 4-bar intake over the bumper
uv run python -m cortex.concept.stack_view my_arm [FILE.sc]  # what is on each shaft, in .cache/stacks/my_arm.html
```

`make` also writes that picture beside the design, as `shafts.html`. Our own gearbox between two plates is `k.gearbox` in
`kit.py`, with `two_stage.py` as its example; the gears it knows, and how it finds the room between the plates, are in
`gears.py`. Both gears of a stage have one place along the shafts, so they always move together. A bought planetary is
the first choice, and the file has to say why it won't do.

```
uv run python -m cortex.concept.start make arm_drive --pockets          # a copy with windows cut in its plates, to save weight
uv run python -m cortex.concept.start make arm_drive --pockets rib=0.25in apart=2in      # with other settings
uv run python -m cortex.concept.start make arm_drive --again FILE.sc    # after a changed size: the pockets cut again
uv run python -m cortex.concept.bumper_intake build --game <id> --pockets                # the intake's towers
```

Pockets go in the plates whose file calls `k.pocket(...)`, and only in a copy made with `--pockets`. The copy goes in a
folder of its own (`arm_drive_pockets/`). The settings are sizes in the design (`pocket_rib` and so on; `POCKETS` in
`kit.py` says what each is). Material stays round every hole and under everything that lies on the plate; name anything
else in `keep`. The pockets don't follow a changed size by themselves: `real_check` then says to cut them again.
**It knows nothing of loads: a person looks every pocketed plate over before it is cut.**

`start new --parts "Arm part"` takes only some of the rough robot's moving parts. `real_check` takes the mechanism's
file name (`arm_drive`, `bumper_intake` or your own in `robots/`). The intake is written to `.cache/intake/<id>/`.

## Work folder

```
uv run python -m cortex.paths                  # where the code and your work are
uv run python -m cortex.paths --init FOLDER    # make FOLDER a work folder (--team N for another team)
uv run python -m cortex.paths --sync           # copy new game pack files from the plugin; keeps yours
```

## Where things are

- `games/<id>/`: the game packs: rules, pieces, scoring, field, and each idea's sizes (`<name>.yaml`). Manuals and
  field files are not in git.
- `teams/<number>/`: your team's motors, frame, rules and preferred parts ([team_pack.md](team_pack.md)).
- `cortex/concept/`:
  - rough robots: `side_view.py` (builds and checks them), `moves.py` (moves), `compare.py`, `dial.py` (joins the next
    ones into one page), `goals.py` (goals, limits, ranges), `sizes.py` and `flat.py` (the fast 2D check), `tune.py` (size table
    and search), `weights.py` (each idea's weights and motors), `guesses.py` (what to test first), one file per robot
    (`low_arm.py`, `lift_arm.py`, ...) and one per field (`note_field.py`, `reef_shapes.py`), `robot_shapes.py`
    (the frame and other shared shapes);
  - real mechanisms: `kit.py` (joints that bring their own holes and bolts), `pockets.py` (windows in a
    plate, plain geometry), `stock.py` (part sizes), `start.py`,
    `real_check.py`, and the examples `arm_drive.py` and `bumper_intake.py`. `belt_elevator.py` is older and places
    its parts itself;
  - game data: `pack.py`, `brief.py`, `quotes.py`, `field/`; `flight/fly.py` says whether a thrown piece gets into
    an opening (code only, no command).
- `cortex/calc/`: belt, chain and motor sums, wire slack, strength, and `quick.py` (weight, tipping, holding, move times).
- `docs/`: [kickoff.md](kickoff.md), [dial_in.md](dial_in.md), [choosing.md](choosing.md), [past_robots.md](past_robots.md) (only when asked), [rough_check.md](rough_check.md),
  [mechanism_checklist.md](mechanism_checklist.md), [decisions.md](decisions.md), [plan.md](plan.md) (the to-do list),
  [build_guide/](build_guide/README.md) (how strong teams build), `research/` (reports). `licenses/`: licences of ReCalc and
  FRCDesign, whose work we ported or use.

Games are data: no game is named in the code outside `games/` and the robot and field files, and no finished robot
design is kept.

## Releasing

Mentors install the plugin from the `release` branch (`.claude-plugin/marketplace.json`), so work on `main` reaches
nobody until a release. To release: `uv run pytest`, `uv run ruff check .` and `claude plugin validate .` pass on
`main`, then `git push origin main:release`. Mentors with auto-update get it at their next start; others run
`/plugin marketplace update cortex`. To undo a bad release, push the previous good commit:
`git push --force-with-lease origin <commit>:release` (ask the lead first).
