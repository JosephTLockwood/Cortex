# Cortex

An FRC robot CAD flow, written for Hemlock Gray Matter (FRC 5712). **The robot is designed in Onshape**, driven
through the browser with no API calls.

**First, read `cortex.local.toml`** (personal settings; git-ignored): `[team] number` picks the team pack, and
`[onshape] work_document` is the document to build in. If the file is missing, copy `cortex.example.toml` to it and
ask the user's team number. If `work_document` is empty, ask which document to work in and write the URL there
before touching Onshape (a new one: `docs/kickoff.md`, before kickoff step 7). **Never fall back to a document named
in `docs/`, this file or a team pack, and never build in an example or the library**: those are to read.

**Then read the team pack, `teams/<number>/`**: `team.toml` (robot facts, part prefix, library version, design
mode), `standards.md` (the team's rules), `inventory.yaml` (parts to use first; say when you go outside it) and
`examples.yaml` (pinned Onshape examples to look at before designing something like them). Where this file or
`docs/` say 5712, Kraken, MK5n or 26 x 26 in, the pack's values win. No pack for the team: copy `teams/5712/` and
ask (`docs/team_pack.md`).

Before any Onshape work read `docs/kickoff.md` (game announcement to detail and prototypes), `docs/decisions.md`
(what holds and why) and `docs/playbook.md` (driving the page); `docs/capabilities.md` says which tool does each job.
`SETUP.md` is the same flow by hand. The to-do list is `docs/plan.md`.

## Who does what

- **Our FeatureScript** (`featurescript/`, one feature per subsystem): custom parts with their properties, every
  number that can be computed (stack-ups, centres, gaps sized to stock), checks on `CX ...` lines
  (`docs/cx_format.md`), named mate connectors, and everything that doesn't move:
  - shafts and hex spacers by FRCDesign's Robot shaft / Robot spacer, then our code sets the WCP part number;
  - bearings and motors by Onshape's instantiator from FRCDesignLib Part Studios at the pins in `docs/pins.md`;
    motors through `cxMotor` (`motors.fs`), which turns the motor so a face hole sits behind every bolt;
  - fasteners for our holes through `cxFasteners` (`fasteners.fs`), lengths from the grip;
  - belts through `cxBelt` (`belts.fs`).
- **FRCShaper** (Chrome extension): belts on library pulleys, joining subsystems, the assembly check, nesting
  plates, the AdvantageScope export. Mates for what moves (arms, elevators) are ours: one per joint.
- **Onshape built-ins**: assembly, Fix/Group, interference, the import dialog (it writes the microversion).
- **`cortex/calc`** (Python): ratios, belt/chain/gear centres, motor curves, gains (ReCalc and WPILib ports).
- **`cortex/concept`** (Python): game packs, the field as a mesh with its markers, pieces flown against it, what each
  concept can do, read from its `CX` lines.

## Team facts

In the team pack (`teams/<number>/team.toml` and `standards.md`): motors (only those), controller, frame perimeter,
swerve modules, fabrication, part-number prefix, design mode. 5712's (`teams/5712/`): Kraken X60 and X44 only,
SystemCore, 26 x 26 in, SDS MK5n, laser and 3D print first.
- Inches in reports. Gains in Phoenix 6 units (per rotation) first, SI second.

## Ground rules

- **Ask, don't guess.** Before a concept or detail, write the brief (`docs/brief_template.md`) and ask its open
  questions; anything ambiguous found mid-build is asked too, with the default you'd take.

- **No Onshape API calls**, and never call REST with the page's sign-in.
- **Downloads need the user's OK**: name, source URL and size first.
- FeatureScript is source: keep each feature in `featurescript/*.fs`; push with `tools/fs_serve.py` +
  `cx.push(file, studio)`, commit with a real `ctrl+s` (a script can't commit), check with `cx.pushed(studio)`.
- Pin every library import to a version and list it in `docs/pins.md` (a test checks).
- **Every surprise becomes a case** in `featurescript/test_bench.fs` with its expected `CX` line.
- Read results as text (`cx.notices()`, the Parts list); screenshots only for 3D picks, at scale 0.5. Chrome must be
  in front or screenshots time out.
- Don't edit documents other sessions are using without asking; when in doubt, make a new Part Studio.
- Games are data: no game is named in `cortex/concept` (a test checks), and no finished robot design is kept.
- `.cache/` (git-ignored) holds reference sources: FRCDesign's FeatureScripts (MIT), ReCalc, CTRE's dyno CSVs. Read
  FRCDesign's *published* UI files for their inputs: the cache is newer.

## Commands

```powershell
uv sync --extra concept   # once
uv run pytest             # fast tests (-m slow: real field STEPs)
uv run ruff check .
uv run python tools/fs_serve.py   # serve featurescript/ and tools/ to the Onshape page
uv run python -m cortex.concept games                     # the game packs (* = active)
uv run python -m cortex.concept brief --game <id>         # rules, pieces, scoring and markers on one screen
uv run python -m cortex.concept validate --all --quotes   # every pack number cited, estimated or measured
uv run python -m cortex.concept fetch --game <id>         # download the manual (ask first)
uv run python -m cortex.concept field --game <id>         # field STEP to mesh, check the markers
uv run python -m cortex.concept mark --game <id> NAME --use target --kind opening --piece P --seed x,y,z --entry x,y,z
uv run python -m cortex.concept fly --game <id> --target <marker> --watch    # fly the page's CX lines
uv run python -m cortex.concept rate --game <id> --target <marker> --watch   # rates and cycle times
uv run python -m cortex.concept capability --game <id> a_cx.txt "b_cx.txt=Label"   # what each arm/elevator concept can do
uv run python -m cortex.concept drawn --game <id> a_cx.txt=concept.fs   # draw its reached targets (arm/elevator)
```

## Where things are

- `featurescript/`: the helpers `motors.fs`, `fasteners.fs`, `belts.fs`; `archetypes/archetypes.fs` (the blocks, the
  joint helper and sweeps, `cxConceptDefaults()` + `cxConceptBuild()` for a shooter robot, `cxRigDefaults()` +
  `cxRigConceptBuild()` for an elevator or arm robot, the two benches); worked examples of detail `intake_otb.fs`,
  `shooter_detail.fs`, `elevator_detail.fs` and `arm_detail.fs` (a claw on the elevator's carriage); `frame_detail.fs` (the frame: rails, belly pan, bumpers; its four MK5n
  are placed in the library's "Frame Assembly"); `test_bench.fs`; `concepts/` (a game's concept files).
- **"Cortex Library"** (Onshape `37cb9ebabbd2a1ca1883ba26`, 5712's; yours is `[onshape] library_document`): the shared Feature Studios, current version L1.6
  (`docs/pins.md`); its workspace matches `featurescript/`. Game documents import it at a version.
- `tools/`: `fs_serve.py` (localhost, read-only except `POST /cx`, which saves the page's `CX` lines in
  `.cache/cx/`), `onshape_page.js` (the page helper, `window.cx`).
- `games/<id>/`: the packs (manuals and field STEPs are git-ignored). `tests/concept/data/`: recorded `CX` lines.
- `docs/`: `kickoff.md`, `plan.md`, `decisions.md`, `playbook.md`, `capabilities.md`, `pins.md`, `cx_format.md`,
  `rig_concept_example.md` (an elevator concept to copy), `mechanism_checklist.md` (once per finished mechanism),
  `build_guide/` (how strong teams build), `research/` (FRCShaper's catalogue).
  `licenses/`: ReCalc, WPILib, Eigen, FRCDesign.
