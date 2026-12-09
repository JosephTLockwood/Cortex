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

Start with [SETUP.md](SETUP.md) for the by-hand flow. The rest of this page is for testing the kickoff flow
(`docs/kickoff.md`).

Cortex turns a one-line robot idea into a rough robot in Onshape, with a
Pose dropdown that shows what it can do: where it scores, from which side, how tall it stows.
It is rough on purpose ("Crayola CAD"): enough to compare ideas, not to build from.

There are two ways to test. Most people only need the first.

## Try it: look (anyone on the team, about 10 minutes)

You need an Onshape account in **FRC Team 5712** (ask Joe if you can't open the link below).

1. Open **Cortex - REEFSCAPE 2025**: https://cad.onshape.com/documents/8548ffd5eb335576f91b3f07 (the shared code
   is in **Cortex Library**, https://cad.onshape.com/documents/8fa6f01de0a747cbdbdb4ad9, which holds no game).
   bottom):

   | Tab | The idea |
   |---|---|

3. **Switch poses**: use the **Pose** dropdown at the top left, above the feature list: Stow, Intake, L2,
   checks (slow)" box is for building, not looking: leave it off.

**Tell us** (message Joe, or write it down at the next meeting):
- Could you tell what each robot is from the picture? Which parts confused you?
- Does anything look wrong: floating parts, a mechanism that couldn't be built, a pose that hits something?
- From the poses alone, could you tell what each robot can do (which levels, front or back, which pieces)?
- What would you want to see that isn't there?

## Try it: build (mentors, with Claude Code, about an hour the first time)

This is how ideas get built at kickoff: a student gives a one-line pitch, Claude writes the concept, builds it in
Onshape with its poses. Claude drives the Onshape page in Chrome; there are no Onshape API calls.

### Once

1. **Accounts**: Onshape in FRC Team 5712, GitHub access to this repository, and a Claude account with Claude Code.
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
5. **Field data** (git-ignored, so not in the clone): the REEFSCAPE field files live in `games/reefscape_2025/field`
   and `manual`. Ask Joe for them, or skip them for a first try.
6. Sign in to Onshape in Chrome and open Cortex Library and Cortex - REEFSCAPE 2025 once.

### Each session

1. Start the file server and leave it running:
   ```powershell
   uv run python tools/fs_serve.py
   ```
2. Open the `Cortex` folder in the Claude desktop app's Code tab and ask, for example:

   > Build a REEFSCAPE concept from this pitch: "a single-stage elevator with a pivoting claw and a floor intake".
   > Follow docs/playbook.md, put it in Cortex - REEFSCAPE 2025 as new tabs.

   Claude reads `CLAUDE.md` and the docs, writes `featurescript/concepts/<name>.fs`, builds it in Onshape, records
   its lines in `tests/concept/data/`, and tells you what it can do (`capability`). A concept takes about 15 minutes.
3. Keep Chrome in front while it works. If Onshape signs you out, sign back in and tell Claude; never give it your
   password.

**Which model** (pick it in the Code tab; tokens run out fast on a long build):

| Job | Model |
|---|---|
| Building a concept from a pitch, debugging a check that fails | Opus |
| Pushing FeatureScript, driving Onshape, tidying, docs | Sonnet |

make versions of Cortex Library or edit its tabs; don't push to GitHub.

**Tell us**: how long a concept took, where Claude got stuck, and whether the result matched the pitch.

Licences of the ported and called code are in `licenses/`.
