# Cortex

FRC 5712's robot CAD flow in Onshape. Code does everything that can be computed and everything that
doesn't move; FRCShaper connects what moves. No API keys: Claude works through the Onshape page and its own sign-in.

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
and 7. Commands like `/cortex:concept` are the Cortex plugin's skills (`skills/`); "Try it" below installs them.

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

## Try it (mentors, about 20 minutes the first time)

A student gives a one-line pitch; Claude writes a brief, asks what the pitch leaves open, builds a rough concept in
Onshape with a Pose dropdown (stow, intake, each scoring pose, All), and says what it can and can't do. Claude drives
the Onshape page in Chrome; its REST calls go through the page's sign-in, which uses none of the API allowance.

Cortex is a Claude plugin: the tools, FeatureScript, game packs and docs come with it and update with it. Your own
work (settings, briefs, concept files) goes in a folder of yours. You don't clone this repository.

### Once

1. **Accounts**: Onshape in your team's workspace and a Claude account (18 and over). No GitHub account needed.
2. **Install**: Google Chrome, the **Claude desktop app**, and in Chrome the **Claude in Chrome** and **FRCShaper**
   extensions (FRCShaper on Imperial). Sign in to Onshape in Chrome yourself; never give Claude your password.
3. **Make a work folder**, for example `Documents\Cortex work`, and open it in the desktop app's **Code** tab.
4. **Add the plugin** (once the team's Claude organization pushes it to every seat, skip this): in a session type
   ```
   /plugin marketplace add JosephTLockwood/Cortex
   ```
   then
   ```
   /plugin install cortex@cortex
   ```
   (or the + button by the prompt box, Plugins). Turn on auto-update for the `cortex` marketplace (`/plugin`,
   Marketplaces) so fixes reach you. Start a new session so the skills load.
5. **`/cortex:setup`**: Claude installs Git and uv if they're missing (it asks first), makes the folder a work folder
   with team 5712's settings, gets the Python tools ready and checks Chrome and Onshape. It asks nothing it can take
   from the team pack; your Onshape work document is asked the first time a concept needs it. Change any setting
   later in `cortex.local.toml`.

Developing Cortex itself (Joe): clone the repository and open it in the Code tab; with a `cortex.local.toml` in it,
the checkout is its own work folder and `./cx` runs its own code, not the installed plugin's. Mentors get the
`release` branch, not `main`: work lands on `main`, and a release moves `release` up to it (`docs/commands.md`,
"Releasing").

### Each session

Open your work folder in the Code tab. A short line at the start says whether the file server is up and where your
work folder is; it starts the server for you. Keep Chrome in front while Claude works. Then, for example:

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
| The real robot design in Onshape: layout sketches, mechanisms, real parts | Opus 5.6 |
| Building a concept from a pitch, debugging a check that fails | Opus 5.6 |
| Routine work with no design choices: pushing FeatureScript, clicking through Onshape, tidying, docs | Sonnet |
| Read-only questions ("what can this concept score?") | Haiku |

**Rules while testing**: make new tabs, don't edit the existing ones (Archetypes, the benches, other people's concepts); don't
make versions of Cortex Library or edit its tabs; don't push to GitHub.

**Tell us**: how long a concept took, where Claude got stuck, and whether the result matched the pitch.

Licences of the ported and called code are in `licenses/`.
