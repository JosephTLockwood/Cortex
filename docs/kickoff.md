# Kickoff runbook (SolidCraft flow, 2026-12-23)

From "the game is announced" to "the team picked a robot". Kickoff is expected on Saturday 2027-01-09. Rough robots are
drawn in SolidCraft; nothing here needs Onshape. The old Onshape way is `kickoff_onshape.md`.

## Before kickoff (week of 2027-01-02)

1. The tests and `uv run ruff check .` are green on branch `main` (`docs/commands.md`; the SolidCraft ones take several
   minutes).
2. `cortex.local.toml` exists with your team number, and your team has a pack in `teams/<number>/` (`docs/team_pack.md`).
3. **SolidCraft 0.69.1** is installed on every computer that opens a design, the same version everywhere:
   `solidcraft --version`. Say no to its updates (`docs/plan.md`, Rules).
4. Pick the models (`README.md`, "Which model").

## Days 1 to 2: the game pack

A pack that already has its field STEP and manual starts at step 5; one that also has its markers (`field` lists
them) starts at step 6.

1. Copy a pack folder (start from `games/reefscape_2025/`, the fullest) to `games/<game>_2027/`; add it to
   `games/registry.yaml` and set `active:` to it.
2. Download the manual and the field STEP: `python -m cortex.concept fetch --game <id>` (**ask the lead first**:
   name, URL, size). Field STEPs and manuals are git-ignored.
3. Fill `game.yaml`, `rules.yaml` (perimeter, height, extension), `scoring.yaml`, `pieces/`, `field/field.yaml`.
   Every number is **cited** (page + verbatim quote), **estimated** (low / nominal / high + an assumption row in
   `assumptions.md`) or **measured** off the field CAD.
4. `python -m cortex.concept validate --all --quotes`: no number without a source.
5. `python -m cortex.concept field --game <id>`: field STEP to mesh. If the field CAD is not Z-up, say how its axes
   map in `field/field.yaml` first (`frame: cad_axes: [x, -z, y]` for a Y-up CAD), or every height is wrong. Then a
   marker for **every target and every pickup**: `fly`, `capability` and `drawn` read them. `python -m cortex.concept mark --game <id> NAME --use target --kind opening --piece P --seed x,y,z
   --entry x,y,z` (metres, field frame): the seed is a point in the open air of the opening at about rim height, the
   entry the way the piece goes in (`0,0,-1` for a hole you drop into); it measures the real one off the mesh and
   saves it in the pack's `field/markers.yaml` (commit it with the pack). `field` again checks them all.
   A `--kind point` marker (a floor spot, a shelf) is **the surface the piece sits on**, never the piece's centre:
   the tools put the centre one radius above it. Seed it where the whole piece rests (on a shelf, a little in from
   the lip), not at the edge.
6. `python -m cortex.concept brief --game <id>`: one screen of rules, pieces, scoring and markers. Read it with the
   students.

## Days 2 to 5: ideas, groups, rough robots

1. Students fill out the survey; about 30 ideas. Write them in `games/<id>/ideas.md`, numbered.
2. Group them by mechanism (elevator + claw, pivot arm, shooter + hopper...), in the same file: each group, its idea
   numbers, and the rough robot it becomes. One rough robot per group, and one that is unlike all the others. Ideas come from
   the game and the students: Claude brings in no other team's robot (`choosing.md`).
3. **Brief first** (`/cortex:brief`). Copy `docs/brief_template.md` to `games/<id>/briefs/<name>.md`: what was understood,
   and numbered questions, each with its default. Ask, and wait for answers or "take the defaults". Later questions go back
   into the brief and are asked, never guessed. **Stop and wait** when the answer changes what the robot does; **keep going**
   on a size found by trying, and list it in the report.
4. **The field, once per game**: a field file with the game piece, the targets and the views, and the sizes all ideas share.
   Took about 16 minutes for 2024.
5. **Draw the idea** (about 10 minutes each):
   - `games/<id>/<name>.yaml`: its sizes, each with where it comes from (game, measured, team, or `GUESS: ...`), and its
     positions: every pickup and every scoring place in the brief.
   - `<name>.py`: the side view, the shapes and the moves. **In a work folder it goes in `robots/`** (so does the field
     file); in a Cortex checkout, in `cortex/concept/`. Copy the nearest example and change it; the start of
     `cortex/concept/side_view.py` says what each part of the file is for.

   | Start from | When the robot |
   |---|---|
   | `low_arm.py`, `low_arm.yaml` (2024) | takes the piece off the floor into an arm |
   | `straight_through.py` (2024) | takes it in one end and shoots it out |
   | `turntable.py` (2024) | turns something on the frame |
   | `lift_arm.py`, `lift_shooter.py` (2025) | has an elevator, with an arm or fixed rollers |
   | `over_bumper.py`, `over_bumper.yaml` (2024, 2025, 2026) | reaches over its bumper with a folding 4-bar. Only `side_view check` works on it, not `moves` |
   | `note_field.py`, `ring_robots.yaml` (2024) | needs a new field and shared sizes |

   Then build it. It prints how far the 3D is from the sketch in every position, and where the file is:
   `uv run python -m cortex.concept.side_view build --game <id> --idea <name>`
6. **Check it.** Overlaps in each position, then every move all the way (up to a few minutes, so run it in the background):
   `uv run python -m cortex.concept.side_view check FILE.sc`
   `uv run python -m cortex.concept.moves check FILE.sc`
   Fix the drawing until only touches that are meant to happen are left. **Check the moves again after any change of size.**
7. **Look at it.** Open the `.sc` file in SolidCraft. `show` in Parameters picks the position. Sizes can be typed there or with
   `uv run python -m cortex.concept.side_view change FILE.sc tilt="30 deg" --show <position>`; both refuse a target out of
   reach and say why.

Stuck on starting sizes for an elevator or arm? `uv run python -m cortex.concept search --game <id> --targets <targets>`
tries many on this computer and lists those that reach (`kickoff_onshape.md` explains its words). Use its numbers as a
start, not its Onshape keys.

## By day 7: compare and pick

- `uv run python -m cortex.concept.moves compare A.sc B.sc ...` makes one page, `.cache/moves/compare.html`: pictures,
  animations, a table of facts, and what each robot needs prototyped. Nothing is ranked.
- **The prototype list**, the same day: each robot's `PROTOTYPE` list, plus every ESTIMATED row it leans on in the pack's
  `assumptions.md`. Build those first.
- **How to choose** between two good ones: `choosing.md`. A near tie in numbers is a tie.
- The team picks after prototypes, not from the drawing alone. Record it in `docs/decisions.md`.
- **Then try to break the picked one**, before any real part is drawn: `rough_check.md`, about an hour, by someone who didn't draw it.

## Week 1 onward: prototype numbers come back

- A measured number replaces its guess where it lives: the pack's row turns **measured** (value, date, how) and `validate`
  stays green, or the note in the idea's `.yaml` says so.
- Build the robot again with it and check every move. If that changes what the robot can do, tell the lead before the real
  design goes further.

## After the pick: the real design

Where it is drawn is decision D in `docs/plan.md`, expected about 2027-01-16. In SolidCraft: `/cortex:detail` starts from
the picked robot's sizes, one mechanism at a time (a whole robot is step 14 there). In Onshape: `docs/onshape_layout.md` carries the sizes over, then `/cortex:detail`.

## Ground rules that bite at kickoff

- Downloads need the lead's OK (name, source, size).
- At most two SolidCraft checks at once on one computer.
- A rough shape never goes into the real design, only its sizes.
- If Onshape is used: the browser only, never API keys or OAuth, and Claude never gets a password.
