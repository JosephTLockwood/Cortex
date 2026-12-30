# Roadmap: SolidCraft only, and rough robots worth building (2026-12-25)

The lead asked for a full redesign: **SolidCraft only, everything Onshape goes, old code is replaced and not patched.** The second
aim is the weak step between "nothing collides" and "we pick this one". What we found out: `research/rough_design.md`. The plan
before this one, unchanged: `plan_2026-12-24.md`. Kickoff is **2027-01-09**.

## The goal

```mermaid
flowchart LR
  G[Game] --> I[Ideas from the game and the students] --> R[Rough robot] --> D[Dial it in] --> P[Pick and prototype] --> F[Final design in SolidCraft] --> B[Cut and build]
  P -. a measured number comes back .-> D
```

**Dial it in** becomes one command on any robot: `python -m cortex.concept.dial --game <id> --idea <name>`. In a few minutes it
gives one page:

1. each goal, met or not, and by how much;
2. each size: its range, what stops it, the room left;
3. three to five better sets of sizes, side by side, every one checked in 3D;
4. weight, tipping and motors, as ranges with flags;
5. what to prototype first.

It never picks for the team and never rejects an idea.

## Order

```mermaid
flowchart LR
  S0[0 Save] --> S1[1 Split the shared code]
  S1 --> S2[2 Remove Onshape code]
  S1 --> S3[3 Rewrite the pages]
  S1 --> S4[4 Fast 2D check]
  S1 --> S5[5 Quick sums]
  S1 --> S6[6 Goals, limits, guesses]
  S1 --> S7[7 Faster 3D, intake moves]
  S4 --> S8[8 Size table and search]
  S6 --> S8
  S5 --> S9[9 The dial command and page]
  S7 --> S8
  S8 --> S9
  S2 --> S9
  S3 --> S9
  S9 --> S10[10 Exam]
  S10 --> S12[12 A new person]
```

- **Steps 2 to 7 run at the same time**, one agent each. No two of them edit the same file.
- **Step 11 (measuring) can start any day.** Nothing waits for it.
- **From 2027-01-05 on: no new tools**, only fixes and practice. If time gets short, drop in this order: the search half of 8, then 5.
  Never drop 0, 1, 2, 3, 6 or 12.

## Before kickoff

Paths are inside `cortex/concept/` unless they start with a folder. "Tests" means `python -m pytest -q` is green.

| Step | What | Needs | Done when |
|---|---|---|---|
| [x] 0 | **Save everything** | the lead's go-ahead | See the card. Nothing before this step may change a file |
| [x] 1 | **Split out the shared code** | 0 | Nothing the SolidCraft flow uses imports `draft.py` or `shaper_trial.py`; tests |
| [x] 2 | **Remove the Onshape code** | 1 | The search in the card finds nothing; all ten rough robots still give the same drawing commands; tests |
| [x] 3 | **Rewrite the pages** for SolidCraft only | 1 | No page sends anyone to Onshape; every link and every command in them works |
| [x] 4 | **Fast 2D check** | 1 | Same answers as SolidCraft on the saved results: every position and whole robot, no real hit missed; tests |
| [x] 5 | **Quick sums** | 1 | Matches the hand sums in its tests within 5 %; one line for each of three robots |
| [x] 6 | **Goals, limits and guesses** written in each idea's file | 1 | All ten ideas have them, `validate` is green, and a prototype's number goes in and is used |
| [x] 7 | **Faster 3D check, and moves for the intakes** | 1 | Same hits as today, 10 times faster; both kinds of intake have their moves checked |
| [x] 8 | **Size table, then a small search** | 4, 6, 7 | See the card. It stays: about 20 % better than one size at a time (15 % counted strictly), all ten winners clear in SolidCraft |
| [x] 9 | **The `dial` command and its page** | 2, 3, 5, 8 | One command gives the five things above for three kinds of robot, in under 10 minutes each |
| [x] 10 | **Exam** on robots the tools weren't built with | 9 | See the card. Result: [dial_exam.md](research/dial_exam.md); the first of the lead's three ideas is done |
| [ ] 11 | **Measure our own robot** (a person) | nothing | Bumper thickness, swerve module height, and one real mechanism weighed and timed are in the settings, with a date |
| [ ] 12 | **A new person goes from setup to a dialled-in robot**, on their own computer | 10 | From the pages alone, with an idea of their own; every stumble is written down and fixed |
| [ ] 13 | **The lead looks** at the arm drive, the elevator, the three intakes and one `dial` page | 9 for the page | The lead has said what is wrong or missing, and would cut one intake or says why not |
| [ ] 13b | **Pocket a plate, and change a sprocket's size** (the lead, 2026-12-25). In its own window and branch | 10 | A real plate is pocketed, still passes `real_check` and says what it saves; the kit's chain follows another sprocket, or says no. Not done by 2027-01-04: it waits until after kickoff. **Pockets: done; the lead approved the settings on 2026-12-29, with the arm whole near its hinge and the tower whole round the gearbox plate's low post. A pocketed intake doesn't pass `real_check --full` yet: pockets lie behind the front modules and the wires' way. The sprocket: not started** |
| [x] 13c | **Our own gearbox, and a picture of its shafts** (the lead, 2026-12-29). In its own window and branch | 10 | See the card. Not done by 2027-01-04: it waits until after kickoff. If time is short, steps 12 and 13 matter more. **Built (branch `gearbox`, on top of `pockets`); the example is `two_stage.py`. Gear widths other than the 40T's are worked out from WCP's weights, not measured** |

### 0. Save everything

- **Owns:** git, and `.cache/`.
- Commit today's work on `solidcraft-intakes`. **Leave out `tests/concept/data/blind_*`**: results of a blind exam never become tests.
- Tag that commit `before-redesign`. Start the branch `redesign` from it. No push unless the lead says so.
- Some files aren't in git, so no commit saves them. **Move, don't delete:** the git-ignored files in `featurescript/concepts/`
  (25 on 2026-12-25) and the nine `blind_*` files go to `.cache/old_onshape/`.
- Copy the trial code to `.cache/rough_trial/`, before Windows clears it. From
  the scratch folder of that session: `t2_search`, `t3_geometry`, `t4_physics`, `t6_solidcraft`,
  `truth` and `mine` (about 21 MB). It's an example to learn from, not code to paste in. Already gone? The findings page is enough to start.
- **Done when:** `git status` is clean, the tag exists, and both `.cache` folders hold what they should.

### 1. Split out the shared code

- **Owns:** `draft.py`, new `launch.py`, `shaper_trial.py` (becomes `stock.py`), `sc_design.py`, `compare.py`; the import lines only in `side_view.py`,
  `moves.py`, `kit.py`, `real_check.py`, `belt_elevator.py`; `test_shaper_trial.py` (becomes `test_stock.py`), `test_kit.py`, `tests/test_rough_check.py`.
- `launch.py` gets `solidcraft()`, `GATE`, `QUIETLY` and `launch` from `draft.py`.
- **The limit of two SolidCraft runs only counts inside one program today.** Make it hold for the whole computer (a lock file), since many
  agents will run at once. An agent that dies must not hold its place forever.
- **Done when:** its "done when" above, and two programs started together never run more than two SolidCrafts.

### 2. Remove the Onshape code

- **Owns (delete):**
  - `featurescript/`, `tools/`
  - `search.py`, `draft.py`, `rig.py`, `cx.py`, `capability.py`, `verdict.py`, `drawn.py`, `shot.py`, `places.py`, `flight/reach.py`
  - in `cortex/calc/`: `arm`, `linear`, `flywheel`, `control`, `wpilib`, `quantities`, `fourbar`, `ingest`, `gears`, `ratio`. **Not before step 5
    has taken its reference numbers from them** (they are in the tag too)
  - their tests: `tests/test_{pins,fs_lint,onshape_rest,onshape_layout,cx_mismatch,fourbar,calc_physics}.py`,
    `tests/concept/test_{search,draft,rig,capability,verdict,drawn,shot,exits,recipes,joints,chain_build,geometry_invariants,looks}.py`,
    `tests/concept/data/`. In `test_game_limits.py` and `test_pieces.py`, keep any check of the packs.
- **Owns (change):** `__main__.py` (keep `games`, `brief`, `validate`, `fetch`, `field`, `mark`), `cortex/paths.py`, `cortex/team.py`,
  `cortex/calc/__init__.py`, `tests/test_{calc,belts,config,paths}.py`, `tests/concept/test_flight.py`, `hooks/`, `pyproject.toml`, `.gitignore`, `cortex.example.toml`,
  `.claude-plugin/`, `teams/5712/`.
- **Keep** `flight/fly.py`: it flies a piece from plain numbers and says whether it gets into an opening.
- Before deleting a file, check who imports it. If the list above is wrong, say so and keep the file.
- **Done when:** nothing in `cortex/`, `tests/`, `hooks/` or `teams/` mentions Onshape, FeatureScript or `CX ` lines (links to a source are fine), and the ten
  robots' drawing commands are the same as at the tag.

### 3. Rewrite the pages

- **Owns:** `README.md`, `CLAUDE.md`, `SETUP.md`, everything in `skills/`, everything in `docs/` except this file and `docs/research/rough_design.md`.
- **Delete:** `docs/{playbook,capabilities,plan_onshape,pins,kickoff_onshape,onshape_layout,rig_concept_example,shooter_concept_example,cx_format}.md`,
  `docs/research/{research-frcshaper,onshape_step_import}.md`, `docs/reference_robots/`, `skills/master`.
- **Rewrite:** `skills/{setup,detail,review,checklist}`, `docs/{mechanism_checklist,brief_example,commands,decisions,team_pack}.md`. The rest: take Onshape out.
- Leave history alone: `plan_2026-12-24.md`, `plan_trials.md` and the mechanism reports in `docs/research/` stay as they are.
- `CLAUDE.md` stays under 60 lines. Write for a student or mentor who isn't a CAD person.

### 4. Fast 2D check

- **Owns (new):** `sizes.py` (works out every size, for thousands of sets at once), `flat.py` (outlines, positions, moves), `tests/concept/test_sizes.py`,
  `tests/concept/test_flat.py`, `tests/concept/graded/` (SolidCraft's saved answers, a small copy from `.cache/rough_trial/`).
- Reads the drawing commands from `side_view.commands`. Never a second copy of a formula.
- **It says what it couldn't read**, by name, and never calls such a robot clear. A hinge given as a plain number that it can't trace is one of those.
- Positions and moves always run together. Meant touches and hits the team accepted (`lift_arm`'s two) are listed apart.
- **Test with big changes (30 %)**, not only small ones: the trial's worst fault only showed there.
- Test robots: `low_arm` (2024), `lift_arm` (2025), `over_bumper` (2026).
- **Stop if** it misses a real hit in the saved results after two tries at fixing it, or passes about 1,000 lines. Then step 8 filters with SolidCraft itself
  (0.4 to 1.2 s a set) and searches less.

### 5. Quick sums

- **Owns (new):** `cortex/calc/quick.py`, `tests/test_quick.py`.
- Weight and balance, holding, move time with the best gearing, tipping, roller speed. Each as light / likely / heavy, with a flag.
- Input is plain numbers: for each joint its motors, gearing and current; for each moving lump its weight range and where it sits. Never the
  weight of the drawn blocks.
- **Stop if** no flag ever changes on the ten robots: then a one-page table does the job.

### 6. Goals, limits and guesses

- **Owns:** everything in `games/`, new `goals.py` and `guesses.py`, `pack.py`, `brief.py`, `note_shapes.py`, `tests/concept/test_{goals,guesses,pack,note_robots}.py`.
- Each idea's file gets `goals` (a direction and what is good enough), `limits` (each with the room we want left) and `ranges` (low, likely, high).
- Every GUESS note becomes **CHOOSE**, **TEST** or **MEASURE**. `guesses.py` lists them, the most important first, and which robots share one.
- A test gets a card, `games/<id>/prototypes/<name>.md`: the question, what to build, how many tries, the result.
- `pack.py` accepts a prototype's number (date, tries, low / likely / high), and robots read shared numbers from the pack. Today 449 in/s is typed twice.
- `side_view.load` skips parts of the file it doesn't know, so the new parts need no change there. Need one anyway? Ask step 7's agent.
- `games/*/tests.yaml` (scoring jobs with a target and a pickup) loses its only reader in step 2: use it for the goals, or delete it.

### 7. Faster 3D check, and moves for the intakes

- **Owns:** `side_view.py`, `moves.py`, `over_bumper.py`, `slide_intake.py`, `lift_arm.py`, `lift_shooter.py`, `note_field.py`, `tests/concept/test_{side_view,moves,slide_intake}.py`, `tests/test_robot_files.py`.
- `overlaps`: use `skip_within: "occurrence"`, plus one `inspect.clearance` per robot for hits inside one part.
- Many size sets in one SolidCraft run. One impossible set must not stop the others.
- `moves()` and a field for the folding and the sliding intake, with the piece coming in.
- Look at meant touches closer than every 2 in: today a ring goes slightly into a floor plate unseen.
- Hinges written as plain numbers (`lift_arm.py`, `lift_shooter.py`, `note_field.py`) become sizes that follow. An impossible 4-bar says why, not "math domain error".

### 8. Size table, then a small search

- **Owns (new):** `tune.py`, `tests/concept/test_tune.py`.
- **First the table:** each size, its range, what stops it going further, the room left. This is worth having alone.
- **Then the search:** CMA-ES, at least three starts, limits taken from the 2D check and step 6. "Allowed" always beats "not allowed". It gives three to five sets
  that trade one goal against another, never one score. A size at the end of its range is pointed out.
- A winner only counts after SolidCraft has passed its positions and moves.
- **Stop if**, on the three test robots, it isn't at least 10 % better than working down the table by hand, or most of its winners fail in SolidCraft. Then keep the table only.
- **What happened (2026-12-25):** the first run failed (8.8 %) on a fault in the search itself, repaired on textbook sums, not on robots; the second passed. These three
  robots showed its faults, so step 10 is the fair test.

### 9. The dial command and its page

- **Owns (new):** `dial.py`, `tests/concept/test_dial.py`, `docs/dial_in.md`; and, once step 3 is done, `docs/kickoff.md`, `docs/rough_check.md`, `docs/choosing.md`,
  `docs/commands.md` and `skills/{concept,compare}`.
- `docs/dial_in.md` is one page with the stop rule: every goal met with room and 3D clean; or only a prototype can answer; or the next gain is under 20 %; or half a
  day is used.
- The question "what holds each number back?" moves from after the pick to before it.

### 10. Exam

- **Owns:** `docs/research/dial_exam.md`. Faults go back to the owner of the file.
- Robots the tools weren't built with: `turntable` (2024), `lift_shooter` (2025), `slide` (2026), **and new ideas from the lead** (2026-12-25), in
  this order:
  1. **Many coral at once.** The 2025 field with its limit of one coral lifted: a robot that holds as many as fit. This comes first because 2027 has one kind of
     scoring element and a holding limit above one ([FIRST, 2026-06-08](https://www.firstinspires.org/community-blog/2026-pre-orders-for-2027-scoring-elements)).
  2. **A coral and an algae held together**, 2025's real limit, and the deep climb.
  3. **Amp, speaker and trap**, 2024: the trap is scored while hanging on the chain.
- Nothing here has ever climbed or held more than one piece. If only the first idea gets done before 2027-01-05, that is enough.
- A fresh agent runs only the pages and commands. Another tries to break its best robot (`rough_check.md`).
- **Done when:** no hit slips past `dial` that SolidCraft finds, each robot meets its goals better than it was drawn or the page says what stops it, and everything
  that went wrong is fixed or written down.

### 13c. Our own gearbox, and a picture of its shafts

- **Why:** a bought planetary stays the first choice. Our own two-plate gearbox is fine where it makes sense, never a big one for a simple job. The idea
  of the picture comes from FRCShaper's stackup editor; our own code, never theirs.
- **Owns:** `kit.py`, `real_check.py`, new `stack_view.py`, their tests, `skills/detail`. Step 13b also changes `kit.py`: one after the other, not together.
- **A gearbox piece in the kit:** gear sizes and the order on each shaft go in; plate spacing, spacers and shaft lengths come out, for one stage or
  more. Moving a gear moves the one it meshes with.
- **Checks:** meshing gears line up along their shafts, and no gear hits another gear or shaft.
- **The picture:** one row per shaft with its gears, bearings and spacer lengths; loose gaps and clashes in red. To look at, not to drag: the
  person says "move the 60T over 1/4 in" and Claude makes it again. It also draws the shafts of mechanisms we already have.
- **Planetary first:** before drawing our own, `skills/detail` has Claude say why a planetary won't do and show both sizes side by side.
- **Done when:** a two-stage gearbox passes `real_check --full`; a gear moved 1/4 in takes its partner and the spacers along; a gear put out of line on
  purpose is caught; the pictures of that gearbox and of `bumper_intake`'s shafts are right; tests.

## After kickoff

Not started before the robot is picked, except 14, which can start when 1 to 3 are done.

| Step | What | Done when |
|---|---|---|
| [ ] 14 | **A whole robot**: frame, swerve, arm drive and intake, each in its own file with one owner. Check mechanisms only against each other (`skip_within: "component"`) | They clear each other through their moves; total weight and balance point are a range |
| [ ] 15 | **A student changes a real mechanism**, Claude refits the bolts | They do it without the lead, and what confused them is written down |
| [ ] 16 | **Motors and loads against a prototype**, on the picked robot | The measured value is inside the range, or the wrong input is found |
| [ ] 17 | **Strength, looked over by a mentor**: load lists for every real mechanism. Start with the arm drive's one-screw stops (about 213 ksi at 40 A) | Each part that carries load has its load, its margin and who checked it |
| [ ] 18 | **A button that refits the bolts** | Only if step 15 shows students keep waiting for Claude |

## What only the lead can decide

| Question | Default if you say nothing |
|---|---|
| Start, with a commit, a local tag and a new branch? | Waits for you |
| Push the tag to GitHub as a safety copy? | No push. The only copy is on this computer |
| The public Cortex Library on Onshape | Leave it alone: other teams may use it |
| How fast should the lift and the arm move? | 1.0 s for the lift (often one motor), 0.8 s for the arm. At 0.8 s the lift needs two |
| Who is the new person (12), the student (15), the mentor for strength (17)? | Ask again on 2027-01-02 |

**Settled:** decision D is SolidCraft, with no fallback (the lead, 2026-12-24).

## Rules

- **One owner per file.** Need a change in someone else's file? Ask its owner. The lead session merges, one step at a time, and runs all tests after each merge.
- **Each agent works in its own worktree** from `redesign`. Use the main folder's Python (`.venv\Scripts\python.exe`), run it from the worktree with
  `-m`, and check once that `cortex.__file__` is in the worktree. Install nothing.
- **At most two SolidCraft runs on the whole computer.** Until step 1 is merged, only one agent runs it.
- **Stay on SolidCraft 0.77.0** (from 0.69.1, 2026-12-29), the same on every computer; a new version comes out about every day. Before moving
  again: read its known problems, then run the tests and the same designs in both versions (`SOLIDCRAFT_CLI` picks one without installing it).
  0.77.0 gave the same sizes, clashes and volumes on 13 rough robots, and the same `real_check` on the three intakes.
- **Its known faults are mostly in fillets, chamfers, shells and surfaces**, which Cortex doesn't draw. Adding one by hand: check the volume after it.
  Measure a gap between whole parts, not two round faces: between faces it can read too large.
- **Test every tool on three kinds of robot from three games.** Nothing may name a game, a piece or a robot outside `games/` and the robot files.
- **Ideas come from the game and the students.** No other team's robot, for ideas or as a yardstick.
- **Geometry says whether it fits, physics whether the motor can do it, a prototype what the piece does.** A real
  measurement wins. Physics gives a range and a flag and never rejects.
- **Every number says where it came from:** measured, vendor or guessed.
- **Nothing rough goes into the final design**, only its sizes. Covers, wiring, stray holes and side hits wait for the final design.
- One file per mechanism: we found no way for two people to edit one design at once.
- Downloads and installs need the lead's OK.
- Something new found on the way goes under "Parked", unless it blocks the step. Changing the steps is the lead's decision.

## Where the old steps went

Older pages and code name the steps of `plan_2026-12-24.md`:

| Old step | Now |
|---|---|
| 1 the lead looks; 8 three intakes | 13 |
| 2, 3, 5, 6, 7, 8b | Were done |
| 4 a mentor tries it; 8c setup to rough robot | 12 |
| 9 whole robot | 14 |
| 10 a student changes one | 15 |
| D SolidCraft or Onshape | Settled: SolidCraft |
| 11 motors and loads | 5 for rough robots, 16 against a prototype |
| 12 strength | 17 |
| 13 button | 18 |
| 14 into Onshape | **Dropped**: the lead wants no Onshape |

And what was parked there:

| Parked | Now |
|---|---|
| `rough_check.md` never tried on a new idea | 10 |
| Load lists for the arm drive and elevator | 17 |
| Swerve module height is a guess | 11 |
| Kit part numbers in Onshape; removing its public library | Dropped; and see the lead's table |

## Parked

- **For the team:** the 2026 sliding intake's drive shaft is in the ball's way on the last 4 % of the way in (1.0 cu in). Move it, or use two short shafts.
- `lift_arm` as drawn has 0.16 in of spare travel (we want 0.5), and `turntable`'s held ring just touches its shooter rollers (we want 0.25 in).
- Goals' "good enough", rooms and ranges, and how far a soft piece may be squeezed (0.3 of its thickness), are guesses: the lead looks them over.
- The fast 2D check can't read turntables or outlines with an inward corner (`turntable`, `straight_through`); it says so and leaves them to SolidCraft.
- The moves check got finer but not faster: up to a few minutes a robot. Checking positions went from 2 to 80 s a robot to 0.3 to 2.6 s.
- A front roller that lifts, for a coral that comes end-on.
- `real_check.py` doesn't look for holes that just touch: they come in faulty.
- The elevator isn't on the kit, so its bolts don't follow. Only worth it if the team wants that elevator.
- The arm drive sits tight: 1/2 in further forward puts the ring into the floor, 1/4 in further back puts a chain nut into a swerve module.
- Laying parts out on a sheet for the laser: by hand.
- Exact models of chain, gears and motors: simple shapes are enough to check fit.
- Everything inside Claude's own sandbox, so it runs on a Chromebook. First question: does SolidCraft's command line run on Linux?
- The search picks any size, also a wheel nobody sells (2.09 in). Next: steps we can buy. Until then, round it and check again.
- `low_arm`: the intake roller is 0.09 in from the ring on its way in and the hinge tube 0.15 in; we want 0.25 in.
- The exam's second and third idea: a coral and an algae together with the deep climb, and amp, speaker and trap. Nothing has climbed yet.
- `dial` doesn't check how far off the middle a piece may come in. First question: can the 2D check try the piece a little to each side?
- The coral robot (`hoarder`) has ten known faults, listed in `research/dial_exam.md`. L1 isn't in the 2025 field file.
- A robot full of game pieces is slow: 25 minutes for its moves, ten to twenty for its size table.
- Moves with several kinds of piece: what is left at a target, and the field's `facts`, still assume one kind.
- Tight spots and guesses of the practice robots: `plan_trials.md`.
