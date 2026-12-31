# Kickoff: from the game to a picked robot

What to do in the first week. Kickoff is expected on Saturday 2027-01-09. Commands are written for a copy of Cortex; in a work folder type
`./cx python` where they say `uv run python`. Claude does all this when you use the `/cortex:` commands.

## Before kickoff

1. `/cortex:setup` has been run on every computer that will be used, and one sketch was made there.
2. `cortex.local.toml` has your team number, and your team has a folder `teams/<number>/` ([team_pack.md](team_pack.md)).

## Days 1 to 2: the game pack

The **game pack** is a folder, `games/<id>/`, with the game's rules, pieces, scoring and field as data.
A pack that already has its field STEP (the field's 3D file) and manual starts at step 5; one that also has its
markers (the spots robots score at and pick up from) starts at step 6.

1. Copy a pack folder (start from `games/reefscape_2025/`, the fullest) to `games/<game>_2027/`; add it to
   `games/registry.yaml` and set `active:` to it. In its `game.yaml`, put the manual's web address and checksum.
2. Get the two files. **Ask the lead before any download** (file name, web address, size). Neither goes into git.
   - The manual: `uv run python -m cortex.game fetch --game <id>`.
   - The official field STEP from FIRST: put it in `games/<id>/field/official/`, named `FE-<year>.step`.
3. Fill `game.yaml`, `rules.yaml` (frame perimeter, height, how far out a robot may reach), `scoring.yaml`, `pieces/`
   and `field/field.yaml`. Every number is **cited** (manual page and the exact words), **estimated** (low / likely /
   high, with a line in `assumptions.md`) or **measured** off the field's 3D file.
4. `uv run python -m cortex.game validate --all --quotes`: finds any number without a source.
5. `uv run python -m cortex.game field --game <id>`: turns the field STEP into the shape the tools read.
   - If the file's "up" is not Z, say so in `field/field.yaml` first (`frame: cad_axes: [x, -z, y]` for a file
     with Y up), or every height is wrong.
   - Then make a marker for **every target and every pickup**:

     ```
     uv run python -m cortex.game mark --game <id> NAME --use target --kind opening --piece P --seed x,y,z --entry x,y,z
     ```

     `--seed` is a rough point in metres (for an opening: in the open air, about rim height). `--entry` is the way the
     piece goes in (`0,0,-1` for a hole you drop into). The tool measures the real spot off the field and saves it in
     `field/markers.yaml` (commit it with the pack). Run `field` again to check them all.
   - A `--kind point` marker (a spot on the floor, a shelf) is **the surface the piece sits on**, never the piece's
     middle. Put the seed where the whole piece rests, a little in from a shelf's edge.
6. `uv run python -m cortex.game brief --game <id>`: one screen of rules, pieces, scoring and markers. Read it
   with the students.

## Days 2 to 5: ideas and sketches

1. Students write down their ideas, about 30. Claude adds what good robots of
   past games did with a piece like this one. All go in `games/<id>/ideas.md`, numbered, and are grouped by how the piece moves.
2. The game piece, the field pieces and the season's limits go into the sketch tool, once (`reis/robot-sketch/SKILL.md`, "A new season").
3. One sketch for each group, 3 to 5 in all, and one unlike all the others (`/cortex:sketch`). Claude asks its questions first; answer, or
   say "take the defaults".
4. Try a few sizes on each before you compare: drag it, type a size, look at the tightest spot.
5. Start the first prototype now: what several sketches need comes first. Wood on the laser is quick.

## By day 7: pick

1. Look at the sketches side by side, on the same width, rollers and motors. How to choose: [choosing.md](choosing.md).
2. The team picks one or two after prototypes, not from the drawing alone. Write it in `games/<id>/ideas.md`, with what would change it.
3. Try to break the picked one: do real motors and bearings fit, does it do every job, what carries the load?

## After that

`/cortex:build`, one mechanism at a time, then `/cortex:check`, your corrections, and `/cortex:release` once a mentor has signed. A number a
prototype measured replaces its guess in the pack (value, date, how) and in the sketch.
