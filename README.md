# Cortex

FRC 5712's robot CAD flow. Rough robots are drawn in SolidCraft; the real robot's home is being decided (`docs/plan.md`).
What follows about Onshape is for real mechanisms there: code does everything that can be computed and everything that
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

Two speeds: many quick rough robots, then one built carefully, a mechanism at a time. The team decides at steps 5 and 7.
Commands like `/cortex:concept` are the Cortex plugin's skills (`skills/`); "Try it" below installs them.

| Step | You do | You see |
|---|---|---|
| 1. Set up, once (about 20 min) | Install the Claude app and SolidCraft 0.69.1, run the setup line, open the folder in the Code tab, `/cortex:setup` | A practice robot opens in SolidCraft |
| 2. Kickoff, day 1 | `/cortex:kickoff` with the game; approve the manual and field downloads | One screen of rules, pieces and scoring, every target and pickup marked on the field |
| 3. Ideas, days 1 to 3 | Students fill the survey; paste the ideas in; fix Claude's groups | Numbered groups, one rough robot each, plus one unlike the others |
| 4. Rough robots, about 10 min each | `/cortex:concept` with a one-line pitch; answer its questions or "take the defaults" | A robot in SolidCraft in every pickup and scoring position, its moves checked for collisions |
| 5. Compare | `/cortex:compare`; choose what to prototype first | One page: pictures, animations, facts, what each one needs prototyped |
| 6. Prototype, week 1 on | Build what touches the piece; tell Claude the measured numbers | The robot drawn again with real numbers |
| 7. Pick, about day 7 | The team picks after prototypes | The choice and its sizes, written down |
| 8. Real design, weeks 2 to 4 | One mechanism per session | Real parts, a parts list and laser files. Whether this is in SolidCraft or Onshape is decided about 2027-01-16 (`docs/plan.md`) |

Claude accounts are 18 and over: mentors run the sessions, students direct, prototype and CAD by hand. Cortex needs
the Code tab (Windows or Mac; not Chromebooks).

The rest of this page is for testing the kickoff flow (`docs/kickoff.md`). [SETUP.md](SETUP.md) is for building a real
mechanism in Onshape by hand.

Cortex turns a one-line robot idea into a rough robot in SolidCraft that shows where it picks up and scores, and whether it
hits itself on the way. It is rough on purpose: enough to compare ideas, not to build from. The robots kept here are practice
ones from past games, to copy the drawing method from.

## Try it (mentors, about 20 minutes the first time)

A student gives a one-line pitch; Claude writes a brief, asks what the pitch leaves open, draws a rough robot in SolidCraft
in every position, checks its moves, and says what it can and can't do.

Cortex is a Claude plugin: the tools, FeatureScript, game packs and docs come with it and update with it. Your own
work (settings, briefs, robots) goes in a folder of yours. You don't clone this repository.

### Once

1. **Account**: a Claude account (18 and over). No GitHub or Onshape account is needed for rough robots.
2. **Install** the **Claude desktop app** and **SolidCraft 0.69.1**, that version exactly, from
   [its release page](https://github.com/tangency-labs/solidcraft/releases/tag/v0.69.1) (Windows: `windows-x64.msi`; Mac:
   `macos-universal.dmg`, where our tools are untried). Say no when it offers an update. For the real design in Onshape you also
   need Chrome with the Claude in Chrome and FRCShaper extensions; `/cortex:setup` checks them. Never give Claude a password.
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
   with team 5712's settings, gets the Python tools ready and checks SolidCraft. It asks nothing it can take
   from the team pack. Change any setting
   later in `cortex.local.toml`.

Developing Cortex itself (Joe): clone the repository and open it in the Code tab; with a `cortex.local.toml` in it,
the checkout is its own work folder and `./cx` runs its own code, not the installed plugin's. Mentors get the
`release` branch, not `main`: work lands on `main`, and a release moves `release` up to it (`docs/commands.md`,
"Releasing").

### Each session

Open your work folder in the Code tab. A short line at the start says whether the file server is up and where your
work folder is; it starts the server for you. Then, for example:

| You type | What happens |
|---|---|
| `/cortex:kickoff <game>` | the game's rules, pieces, scoring and field markers on one screen; ideas grouped |
| `/cortex:brief <game> "<pitch>"` | Claude writes what it understood and asks its open questions; answer, or "take the defaults" |
| `/cortex:concept <game> "<pitch>"` | the rough robot in SolidCraft and what it can and can't do (asks the brief first if there is none) |
| `/cortex:compare <game>` | the robots side by side on one page |
| `/cortex:detail <mechanism>` | one mechanism with real parts, laser files and a parts list (the master sketch, `/cortex:master`, is planned) |
| `/cortex:checklist <mechanism>` | the once-per-mechanism check |

`/cortex:review` (check a student's CAD) is planned. Claude can also be asked in plain words; the skills just load the
right docs. A concept takes about 10 to 15 minutes.

**Which model** (pick it in the Code tab; tokens run out fast on a long build):

| Job | Model |
|---|---|
| The real robot design: layout sketches, mechanisms, real parts | Opus 5.6 |
| Building a concept from a pitch, debugging a check that fails | Opus 5.6 |
| Routine work with no design choices: pushing FeatureScript, clicking through Onshape, tidying, docs | Sonnet |
| Read-only questions ("what can this concept score?") | Haiku |

**Rules while testing**: make new tabs, don't edit the existing ones (Archetypes, the benches, other people's concepts); don't
make versions of Cortex Library or edit its tabs; don't push to GitHub.

**Tell us**: how long a concept took, where Claude got stuck, and whether the result matched the pitch.

Licences of the ported and called code are in `licenses/`.
