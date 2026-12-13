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
and 7. Commands like `/cortex:concept` are the Cortex plugin's skills (`plugin/skills/`); "Try it" below installs them.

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

## Try it (mentors, about an hour the first time)

A student gives a one-line pitch; Claude writes a brief, asks what the pitch leaves open, builds a rough concept in
Onshape with a Pose dropdown (stow, intake, each scoring pose, All), and says what it can and can't do. Claude drives
the Onshape page in Chrome; there are no Onshape API calls.

### Once

1. **Accounts**: Onshape in your team's workspace, GitHub access to this repository, a Claude account (18 and over).
2. **Install**: Google Chrome, the **Claude desktop app** (Code tab), and in Chrome the **Claude in Chrome** and
   **FRCShaper** extensions (FRCShaper on Imperial).
3. **Get the code and run the setup script** (installs Git and uv if missing, the Python environment, your settings file):
   ```powershell
   git clone https://github.com/JosephTLockwood/Cortex.git
   ```
   ```powershell
   cd Cortex
   ```
   ```powershell
   powershell -ExecutionPolicy Bypass -File setup.ps1
   ```
   (No Git yet? Download this repository as a zip from GitHub and run the script from the unzipped folder.)
4. **Add the plugin**: open the `Cortex` folder in the Code tab, open a session, and type
   ```
   /plugin marketplace add ./
   ```
   then
   ```
   /plugin install cortex@cortex
   ```
   (or use the + button by the prompt box, Plugins). Start a new session so the skills load.
5. **`/cortex:setup`**: Claude checks the tools, asks your team number and your Onshape work document, runs the tests
   and checks the browser. Field data (git-ignored) comes from Joe or `fetch`, which asks before it downloads.
6. Sign in to Onshape in Chrome yourself and open Cortex Library once. Never give Claude your password.

### Each session

Open the `Cortex` folder in the Code tab. A short line at the start says whether the file server is up and your
settings are found; it starts the server for you. Keep Chrome in front while Claude works. Then, for example:

| You type | What happens |
|---|---|
| `/cortex:kickoff <game>` | the game's rules, pieces, scoring and field markers on one screen; ideas grouped |
| `/cortex:brief <game> "<pitch>"` | Claude writes what it understood and asks its open questions; answer, or "take the defaults" |
| `/cortex:concept <game> "<pitch>"` | the quick 3D block in Onshape, its numbers in inches (asks the brief first if there is none) |
| `/cortex:compare <game>` | the concepts' numbers side by side; the team picks |
| `/cortex:detail <mechanism>` | one mechanism with real parts (the master sketch, `/cortex:master`, is planned) |
| `/cortex:checklist <mechanism>` | the once-per-mechanism check |

`/cortex:review` (check a student's CAD) is planned. Claude can also be asked in plain words; the skills just load the
right docs. A concept takes about 10 to 15 minutes. If Onshape signs you out, sign back in and tell Claude.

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
