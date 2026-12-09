# Testing Cortex (December 2026)

Thanks for trying this before kickoff. Cortex turns a one-line robot idea into a rough robot in Onshape, then shows
what each idea can do side by side: where it scores, from which side, how tall it stows, how long a cycle takes.
It is rough on purpose ("Crayola CAD"): enough to compare ideas, not to build from.

There are two ways to test. Most people only need the first.

## 1. Look (anyone on the team, about 10 minutes)

You need an Onshape account in **FRC Team 5712** (ask Joe if you can't open the link below).

1. Open **Cortex - REEFSCAPE 2025**: https://cad.onshape.com/documents/8548ffd5eb335576f91b3f07 (the shared code
   is in **Cortex Library**, https://cad.onshape.com/documents/8fa6f01de0a747cbdbdb4ad9, which holds no game).
   bottom):

   | Tab | The idea |
   |---|---|

3. **Switch poses**: use the **Pose** dropdown at the top left, above the feature list: Stow, Intake, L2,
   checks (slow)" box is for building, not looking: leave it off.
4. **The comparison page**: Joe sends the page (`reefscape_2025_kickoff.html`); open it in any browser. It
   shows what each robot can do (where it scores, front or back, which pieces) and a cycle-time bar for each, with
   an "Open in Onshape" button to its Part Studio. It doesn't rank them: that's for you to judge.

**Tell us** (message Joe, or write it down at the next meeting):
- Could you tell what each robot is from the picture? Which parts confused you?
- Does anything look wrong: floating parts, a mechanism that couldn't be built, a pose that hits something?
- On the comparison page, could you pick out which robot does the most, without help?
- What would you want to see that isn't there?

## 2. Build (mentors, with Claude Code, about an hour the first time)

This is how ideas get built at kickoff: a student gives a one-line pitch, Claude writes the concept, builds it in
Onshape and adds it to the page. Claude drives the Onshape page in Chrome; there are no Onshape API calls.

### Once

1. **Accounts**: Onshape in FRC Team 5712, GitHub access to this repository, and a Claude account with Claude Code.
2. **Install**: Git, Google Chrome, the **Claude desktop app** (Code tab) and the **Claude in Chrome** extension.
3. **Get the code** (branch `lean`):
   ```powershell
   git clone https://github.com/JosephTLockwood/Cortex.git
   ```
   ```powershell
   cd Cortex; git checkout lean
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
   and `manual`. Ask Joe for them, or skip: the comparison page works from the recorded concepts without them.
6. Sign in to Onshape in Chrome and open Cortex Library and Cortex - REEFSCAPE 2025 once.

### Each session

1. Start the file server and leave it running:
   ```powershell
   uv run python tools/fs_serve.py
   ```
2. Open the `Cortex` folder in the Claude desktop app's Code tab and ask, for example:

   > Build a REEFSCAPE concept from this pitch: "a single-stage elevator with a pivoting claw and a floor intake".
   > Follow docs/playbook.md, put it in Cortex - REEFSCAPE 2025 as new tabs, and add it to the kickoff page.

   Claude reads `CLAUDE.md` and the docs, writes `featurescript/concepts/<name>.fs`, builds it in Onshape, records
   its lines in `tests/concept/data/`, and rebuilds the comparison page. A concept takes about 15 minutes.
3. Keep Chrome in front while it works. If Onshape signs you out, sign back in and tell Claude; never give it your
   password.

To rebuild the comparison page from the five recorded concepts (about 2.5 minutes; it writes
`.cache/report/reefscape_2025_kickoff.html`):
```powershell
```

**Which model** (pick it in the Code tab; tokens run out fast on a long build):

| Job | Model |
|---|---|
| Building a concept from a pitch, debugging a check that fails | Opus |
| Pushing FeatureScript, driving Onshape, tidying, docs, the comparison page | Sonnet |

make versions of Cortex Library or edit its tabs; don't push to GitHub.

**Tell us**: how long a concept took, where Claude got stuck, and whether the result matched the pitch.
