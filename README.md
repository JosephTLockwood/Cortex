# Cortex

FRC 5712's robot CAD flow in Onshape. Code does everything that can be computed and everything that
doesn't move; FRCShaper connects what moves. No Onshape API calls.

- **`featurescript/`**: our features. Each makes a subsystem's custom parts, places its COTS
  (shafts and spacers from FRCDesign's generators, bearings and motors from FRCDesignLib by
  Onshape's instantiator, with their part numbers), and prints its checks on `CX ...` lines.
- **`docs/`**: `kickoff.md` (the flow from game to chosen robot), `playbook.md` (how a subsystem is built), `capabilities.md` (which tool does each
  job, with the bench results and the placer decision), `pins.md` (library parts at fixed
  versions), `build_guide/` (what strong teams do).
- **`cortex/calc/`**: ratio, belt, chain and gear centre calculators and motor/mechanism gains
  (ports of ReCalc and WPILib), in Python.
- **`tools/`**: a local server and a page helper so Claude can paste code into Onshape and read
  results as text.

## How designing goes

Two speeds: many quick concepts, then one robot built carefully, a mechanism at a time. The team decides at steps 5
and 7. Commands like `/concept` are the planned Cortex plugin skills (`docs/plan.md`, "Rollout and flow"); until
they exist, ask in words as in "Try it" below.

```
1 Set up ─▶ 2 Kickoff ─▶ 3 Ideas ─▶ 4 Quick concepts
                                          │
8 Detail, build ◀─ 7 Master sketch ◀─ 6 Prototype ◀─ 5 Pick
```

| Step | You do | You see |
|---|---|---|
| 1. Set up, once (about 20 min) | Install the Claude app, Chrome and its two extensions, run the setup line, open the folder in the Code tab, `/cortex:setup` | Claude asks your team number and work document, runs the tests, opens Onshape |
| 2. Kickoff, day 1 | `/kickoff` with the game; approve the manual and field downloads | One screen of rules, pieces, scoring, every target and pickup marked on the field |
| 3. Ideas, days 1 to 3 | Students fill the survey; paste the ideas in; fix Claude's groups | Numbered groups, one concept each, plus one outside the library |
| 4. Quick concepts, about 10 min each | `/concept` with a one-line pitch; answer its questions or "take the defaults" | A Part Studio with a Pose dropdown and what it reaches, stow height, cycle time; Python searched the geometry first |
| 5. Pick, about day 7 | The team flips poses in Onshape and compares; choose one | Every concept's numbers side by side |
| 6. Prototype, week 1 on | Build what touches the piece; tell Claude the measured numbers | The concept re-run with real numbers, warned if what it can do changed |
| 7. Master sketch, week 2 | `/master`; review and sign it off as a team | The robot's skeleton: frame, bumpers, limits, pivots and swing circles, travel, motor and bearing points |
| 8. Detail and build, weeks 2 to 4 | `/detail intake`, one mechanism per session, or students CAD it and `/review`; export plate DXFs, nest, cut | Each block replaced by real parts with motors, bearings and bolts, the rest of the robot still whole |

Claude accounts are 18 and over: mentors run the sessions, students direct, prototype and CAD by hand. Cortex needs
the Code tab (Windows or Mac; not Chromebooks).

Start with [SETUP.md](SETUP.md) for the by-hand flow. The rest of this page is for testing the kickoff flow
(`docs/kickoff.md`).

Cortex turns a one-line robot idea into a rough robot in Onshape, with a
Pose dropdown that shows what it can do: where it scores, from which side, how tall it stows.
It is rough on purpose ("Crayola CAD"): enough to compare ideas, not to build from.

No finished robots are kept in this repo or in the game document, so nobody testing a game starts from a copy of
someone else's design. Everything you test, you build.

## Try it (mentors, with Claude Code, about an hour the first time)

This is how ideas get built at kickoff: a student gives a one-line pitch, Claude writes the concept, builds it in
Onshape with a Pose dropdown (stow, intake, each scoring pose, All). Claude drives the Onshape page in Chrome; there are no Onshape API calls.

### Once

1. **Accounts**: Onshape in your team's workspace, GitHub access to this repository, and a Claude account with Claude Code.
2. **Install**: Git, Google Chrome, the **Claude desktop app** (Code tab) and the **Claude in Chrome** extension.
3. **Get the code**:
   ```powershell
   git clone https://github.com/JosephTLockwood/Cortex.git
   ```
   ```powershell
   cd Cortex
   ```
4. **Python**: install uv (https://docs.astral.sh/uv/), then in the `Cortex` folder:
   ```powershell
   uv sync --extra concept
   ```
   ```powershell
   uv run pytest
   ```
   The tests should all pass (a few minutes).
5. **Field data** (git-ignored, so not in the clone): each game's field files live in `games/<game>/field` and
   `manual`. Ask Joe for them, or run `uv run python -m cortex.concept fetch --game <game>` (it asks before it
   downloads). `uv run python -m cortex.concept games` lists the packs.
6. Sign in to Onshape in Chrome and open Cortex Library (`docs/pins.md`) once.

### Each session

1. Start the file server and leave it running:
   ```powershell
   uv run python tools/fs_serve.py
   ```
2. Open the `Cortex` folder in the Claude desktop app's Code tab and ask, for example (swap in your game and pitch):

   > Build a concept for the `<game>` pack from this pitch: "<one line: what it scores, how it picks up>".
   > Read CLAUDE.md, docs/kickoff.md and docs/playbook.md first, and run `brief --game <game>`.
   > Make a new Onshape document that imports Cortex Library at its current version (docs/pins.md); don't edit the library.
   > Build it, post its CX lines, run `fly` and `rate` (and `capability` for an arm or elevator), and tell me what it can and can't do, in inches.

   For a first look, ask for three different concepts and a pick between them with the numbers.

   Claude reads `CLAUDE.md` and the docs, writes a short brief and asks you what the pitch leaves open (answer, or
   say "take the defaults"), then writes `featurescript/concepts/<name>.fs`, builds it in Onshape, records
   its lines in `tests/concept/data/`, and tells you what it can do (`fly`, `rate`, `capability`). A concept takes about 15 minutes.
3. Keep Chrome in front while it works. If Onshape signs you out, sign back in and tell Claude; never give it your
   password.

**Which model** (pick it in the Code tab; tokens run out fast on a long build):

| Job | Model |
|---|---|
| Building a concept from a pitch, debugging a check that fails | Opus |
| Pushing FeatureScript, driving Onshape, tidying, docs | Sonnet |
| Read-only questions ("what can this concept score?") | Haiku |

**Rules while testing**: make new tabs, don't edit the existing ones (Archetypes, the benches, other people's concepts); don't
make versions of Cortex Library or edit its tabs; don't push to GitHub.

**Tell us**: how long a concept took, where Claude got stuck, and whether the result matched the pitch.

Licences of the ported and called code are in `licenses/`.
