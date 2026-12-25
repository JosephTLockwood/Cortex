# Kickoff: from the game to a picked robot

What to do from "the game is announced" to "the team picked a robot". Kickoff is expected on Saturday 2027-01-09.

A **rough robot** is a simple 3D drawing in SolidCraft (our CAD program): blocks and links that show whether an idea
reaches, fits and moves without hitting itself. It compares ideas. It is not for building from.

Commands below are for a copy of Cortex itself. In a work folder (what `/cortex:setup` makes) type `./cx python`
where they say `uv run python`. Claude does this for you when you use the `/cortex:` commands.

## Before kickoff (week of 2027-01-02)

1. `/cortex:setup` has been run on every computer that will draw. It checks **SolidCraft 0.69.1**, the same version
   everywhere (`solidcraft --version`). Say no to its updates.
2. Your settings file, `cortex.local.toml`, has your team number, and your team has a folder `teams/<number>/`
   ([team_pack.md](team_pack.md)).
3. Developing Cortex itself: the tests and `uv run ruff check .` are green on branch `main`
   ([commands.md](commands.md)).
4. Pick the models (`README.md`, "Which model").

## Days 1 to 2: the game pack

The **game pack** is a folder, `games/<id>/`, with the game's rules, pieces, scoring and field as data.
A pack that already has its field STEP (the field's 3D file) and manual starts at step 5; one that also has its
markers (the spots robots score at and pick up from) starts at step 6.

1. Copy a pack folder (start from `games/reefscape_2025/`, the fullest) to `games/<game>_2027/`; add it to
   `games/registry.yaml` and set `active:` to it. In its `game.yaml`, put the manual's web address and checksum.
2. Get the two files. **Ask the lead before any download** (file name, web address, size). Neither goes into git.
   - The manual: `uv run python -m cortex.concept fetch --game <id>`.
   - The official field STEP from FIRST: put it in `games/<id>/field/official/`, named `FE-<year>.step`.
3. Fill `game.yaml`, `rules.yaml` (frame perimeter, height, how far out a robot may reach), `scoring.yaml`, `pieces/`
   and `field/field.yaml`. Every number is **cited** (manual page and the exact words), **estimated** (low / likely /
   high, with a line in `assumptions.md`) or **measured** off the field's 3D file.
4. `uv run python -m cortex.concept validate --all --quotes`: finds any number without a source.
5. `uv run python -m cortex.concept field --game <id>`: turns the field STEP into the shape the tools read.
   - If the file's "up" is not Z, say so in `field/field.yaml` first (`frame: cad_axes: [x, -z, y]` for a file
     with Y up), or every height is wrong.
   - Then make a marker for **every target and every pickup**:

     ```
     uv run python -m cortex.concept mark --game <id> NAME --use target --kind opening --piece P --seed x,y,z --entry x,y,z
     ```

     `--seed` is a rough point in metres (for an opening: in the open air, about rim height). `--entry` is the way the
     piece goes in (`0,0,-1` for a hole you drop into). The tool measures the real spot off the field and saves it in
     `field/markers.yaml` (commit it with the pack). Run `field` again to check them all.
   - A `--kind point` marker (a spot on the floor, a shelf) is **the surface the piece sits on**, never the piece's
     middle. Put the seed where the whole piece rests, a little in from a shelf's edge.
6. `uv run python -m cortex.concept brief --game <id>`: one screen of rules, pieces, scoring and markers. Read it
   with the students.

## Days 2 to 5: ideas, groups, rough robots

1. Students fill out the survey; about 30 ideas. Write them in `games/<id>/ideas.md`, numbered.
2. Group them by mechanism (elevator + claw, pivot arm, shooter + hopper...), in the same file: each group, its idea
   numbers, and the rough robot it becomes. One rough robot per group, and one that is unlike all the others. Ideas
   come from the game and the students: Claude brings in no other team's robot ([choosing.md](choosing.md)).
3. **Brief first** (`/cortex:brief`): a short page of what was understood and numbered questions, each with the answer
   Claude would take. Answer, or say "take the defaults". Later questions go back into the brief and are asked, never
   guessed. **Stop and wait** when the answer changes what the robot does; **keep going** on a size found by trying,
   and list it in the report.
4. **The field, once per game**: a field file with the game piece, the targets and the camera views, and the sizes all
   ideas share. Took about 16 minutes for 2024.
5. **Draw the idea** (about 10 minutes each; `/cortex:concept` does steps 5 to 7):
   - `games/<id>/<name>.yaml`: its sizes, each with where it comes from (game, measured, team; `CHOOSE`, `TEST` or `MEASURE` if not known yet), and
     its positions: every pickup and every scoring place in the brief.
   - `<name>.py`: the side view, the shapes and the moves. **In a work folder it goes in `robots/`** (so does the field
     file); in a copy of Cortex, in `cortex/concept/`. Copy the nearest example and change it; the start of
     `cortex/concept/side_view.py` says what each part of the file is for.

   | Start from | When the robot |
   |---|---|
   | `low_arm.py`, `low_arm.yaml` (2024) | takes the piece off the floor into an arm |
   | `straight_through.py` (2024) | takes it in one end and shoots it out |
   | `turntable.py` (2024) | turns something on the frame |
   | `lift_arm.py`, `lift_shooter.py` (2025) | has an elevator, with an arm or fixed rollers |
   | `over_bumper.py`, `over_bumper.yaml` (2024, 2025, 2026) | reaches over its bumper with a folding 4-bar (two links that fold a roller out) |
   | `slide_intake.py`, `slide.yaml` (2026) | reaches over its bumper on sliding rails |
   | `hoarder.py`, `hoarder.yaml` (2025, practice with one rule lifted) | holds many pieces, stacked on a lift |
   | `note_field.py`, `ring_robots.yaml` (2024) | needs a new field and shared sizes |

   Then build it. It prints how far the 3D is from the side view in every position, and where the file is:

   ```
   uv run python -m cortex.concept.side_view build --game <id> --idea <name>
   ```
6. **Check it.** What overlaps in each position, then every move all the way (up to a few minutes, so run it in the
   background):

   ```
   uv run python -m cortex.concept.side_view check FILE.sc
   uv run python -m cortex.concept.moves check FILE.sc
   ```

   Fix the drawing until only touches that are meant to happen are left. **Check the moves again after any change of
   size.**
7. **Look at it.** Open the `.sc` file in SolidCraft. `show` in Parameters picks the position. Sizes can be typed there
   or with the command below; both refuse a target out of reach and say why.

   ```
   uv run python -m cortex.concept.side_view change FILE.sc tilt="30 deg" --show <position>
   ```

## Days 4 to 6: dial it in

A robot that fits is not yet a good one. Do this for each idea worth keeping, **before** anyone compares or picks:

```
uv run python -m cortex.concept.dial --game <id> --idea <name>
```

About ten minutes (up to an hour for a robot full of game pieces) for one page: which goals are met, what holds each size back, a few better sets of sizes that SolidCraft
has checked, weight and motors, and what to prototype first. Change the robot, run it again, and stop by the stop rule.
How to read it, when to stop, and how to write a new robot's goals, limits, ranges and weights:
[dial_in.md](dial_in.md). Start building the first prototype on its list now, while the drawing goes on.

## By day 7: compare and pick

- One page with pictures, animations, a table of facts and what each robot needs prototyped. Nothing is ranked.

  ```
  uv run python -m cortex.concept.moves compare A.sc B.sc
  ```

  It writes `.cache/moves/compare.html`.
- **The prototype list**, the same day: part 5 of each robot's `dial` page. What several robots need comes first.
  `uv run python -m cortex.concept.guesses --game <id>` lists them for all robots together.
- **How to choose** between two good ones: [choosing.md](choosing.md). A near tie in numbers is a tie.
- The team picks after prototypes, not from the drawing alone. Record it in `docs/decisions.md`.
- **Then try to break the picked one**, before any real part is drawn: [rough_check.md](rough_check.md), about an hour,
  by someone who didn't draw it.

## Week 1 onward: prototype numbers come back

- A measured number replaces its guess where it lives: the pack's row turns **measured** (value, date, how) and
  `validate` stays green, or the note in the idea's `.yaml` says so.
- Run `dial` again with it. If that changes what the robot can do, tell the lead before the
  real design goes further.

## After the pick: the real design

The real design is drawn in SolidCraft too: `/cortex:detail`, from the picked robot's sizes, one mechanism at a time.

## Ground rules that bite at kickoff

- Downloads need the lead's OK (name, source, size).
- Cortex runs at most two SolidCraft checks at once on one computer; a third waits its turn.
- A rough shape never goes into the real design, only its sizes.
