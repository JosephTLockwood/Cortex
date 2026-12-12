# Kickoff runbook (written 2026-12-09)

The flow from "the game is announced" to "the team picked a robot and detail starts". Kickoff is expected on
Saturday 2027-01-09. Each step names the file or command that does it; the reasons are in `docs/decisions.md`
("Block CAD", "Capabilities, not requirements", "No HTML comparison page"). Geometry only: nobody writes a list of
what the robot must do before ideas are tried.

## Before kickoff (week of 2027-01-02)

1. `uv sync --extra concept`, `uv run pytest`, `uv run ruff check .` are green on branch `main`.
2. Chrome is signed in to Onshape (FRC Team 5712) and the Claude in Chrome extension is on. `uv run python
   tools/fs_serve.py` runs in its own terminal.
3. **Cortex Library** (`37cb9ebabbd2a1ca1883ba26`) is at the version in `docs/pins.md` (L1.1). Make a new version
   only at a milestone: before kickoff, and at the start of detail.
4. Pick the models (`README.md`, "Which model"): Opus to write a concept, Sonnet to push and drive Onshape, Haiku
   for read-only questions.

## Days 1 to 2: the game pack

1. Copy a pack folder (start from `games/reefscape_2025/`, the fullest) to `games/<game>_2027/`; add it to
   `games/registry.yaml` and set `active:` to it.
2. Download the manual and the field STEP: `python -m cortex.concept fetch --game <id>` (**ask the lead first**:
   name, URL, size). Field STEPs and manuals are git-ignored.
3. Fill `game.yaml`, `rules.yaml` (perimeter, height, extension), `scoring.yaml`, `pieces/`, `field/field.yaml`.
   Every number is **cited** (page + verbatim quote), **estimated** (low / nominal / high + an assumption row in
   `assumptions.md`) or **measured** off the field CAD.
4. `python -m cortex.concept validate --all --quotes`: no number without a source.
5. `python -m cortex.concept field --game <id>`: field STEP to mesh. Then a marker for each target, pickup and
   standing place: `python -m cortex.concept mark --game <id> NAME --use target --kind opening --piece P --seed x,y,z
   --entry x,y,z` (a rough point and direction in metres, field frame; it measures the real one off the mesh and saves
   it), and `field` again to check them all.
6. `python -m cortex.concept brief --game <id>`: one screen of rules, pieces, scoring and markers. Read it with the
   students.
7. Make "Cortex - GAME year" in Onshape (a new document; each game has its own, the library holds no game).
   Its Part Studios import the library at the pinned version.

## Days 2 to 5: ideas, groups, rough robots

1. Students fill out the survey; about 30 ideas.
2. Group them (same mechanism family: elevator + claw, pivot arm, shooter + hopper...). One concept per group.
3. Per group, from a one-line pitch: Claude writes `featurescript/concepts/<name>.fs` with `cxConceptDefaults()` +
   `cxConceptBuild()` (frame, intake, hopper, shooter, turret: a shooter robot), or `cxRigDefaults()` +
   `cxRigConceptBuild()` for an elevator or arm robot (`cxElevator`, `cxArm`, poses named by the concept; the
   defaults' l2..l4 poses are an example), or a rough custom block when none fits. A shooter concept sets the
   game's keys from the pack over `cxConceptDefaults()`: `target` (the marker, field frame, m), `piece`, `pieceKg`,
   `drag`, `heightMax`, `extMax`, `preload`, and its stand (`standX`, `standY`). Then it pushes it
   (`cx.push`, a real ctrl+s, `cx.pushed`, `cx.run`: `docs/playbook.md`, "One round"), and builds a Part Studio with
   a Pose dropdown. About 15 minutes each (`README.md`, "Try it"). New tabs only; never edit another concept's.
4. Record its CX lines in `tests/concept/data/<name>_cx.txt` (a checked run, "Run the checks (slow)" ticked).
5. `python -m cortex.concept capability --game <id> a_cx.txt "b_cx.txt=Label" ...`: what each concept can do, per
   target and pickup, front and back. `fly` / `rate` give reach and cycle times. Nothing is ranked or passed.
6. `python -m cortex.concept drawn ...` writes the reached targets into the concept so Onshape draws them.

## By day 7: compare and pick

- The team compares in Onshape: the Pose dropdown per concept (Stow, Intake, scoring poses, All), plus the
  `capability` table read aloud by Claude. No HTML page.
- If the poses are not enough: export the front-runners to simulation software and test there before the final CAD.
  The first step is FRCShaper's AdvantageScope export of a concept rigged as an assembly (`docs/capabilities.md`).
- The team picks one. Record it in `docs/decisions.md` with its concept file and Onshape link.
- **The prototype list**, the same day: every ESTIMATED row in the pack's `assumptions.md` the chosen concept leans
  on (its last column says how to measure it), plus each "to prototype" warning on the concept's `CX` lines
  (squeeze, grip, hood gap). Laser and print the prototypes; they run while detail starts.

## Week 1 onward: prototype numbers come back

- A measured number replaces its estimate where it lives: the pack's row turns **measured** (value, date, how)
  and `validate` stays green; a number only the detail uses goes in that `.fs` as a constant with a comment naming
  the test.
- Re-run the chosen concept with the measured numbers (its `CX` lines, `capability`). If a result changes what
  the robot can do, tell the lead before detail goes further.
- A result that surprises the CAD becomes a case in `featurescript/test_bench.fs`.

## Weeks 2 to 4: detail the chosen robot

- Start a new document for the robot; import the library at a new version (made at this milestone).
- Per subsystem, from the concept's numbers: our FeatureScript makes the custom parts and checks, `cxMotor`,
  `cxFasteners`, `cxBelt` and the placer do the hardware (`docs/capabilities.md` says which tool does each job);
  FRCShaper does belts, mates for what moves, and joining subsystems.
- `docs/mechanism_checklist.md` once per finished mechanism. Every surprise becomes a case in
  `featurescript/test_bench.fs` with its expected `CX` line.

## Ground rules that bite at kickoff

- No Onshape API calls; the browser only.
- Downloads need the lead's OK (name, source, size).
- Chrome in front while Claude drives it, or screenshots time out.
- Never give Claude a password; sign back in yourself.
- Don't edit documents other sessions are using; make a new Part Studio instead.
