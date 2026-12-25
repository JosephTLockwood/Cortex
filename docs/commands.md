# Commands, tool map and file map

Moved out of `CLAUDE.md` (2026-12-13) so the always-loaded file stays short. Skills point here for the jobs they do.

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

## Rules for FeatureScript work

- FeatureScript is source: keep each feature in `featurescript/*.fs`; push with `tools/fs_serve.py` +
  `cx.pushRest(file, studio)` (REST, committed in one call), or `cx.push(file, studio)`, a real `ctrl+s` and
  `cx.pushed(studio)` through the page.
- Print `CX` lines with `cxSay(context, line)` (archetypes.fs), not `println`: it also keeps them in the studio's
  `cxLines` variable, which `cx.runRest` and `cx.cxLines` read back in one REST call.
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
uv run python tools/fs_lint.py featurescript/<file>.fs   # FeatureScript traps and pins, before every push
uv run python -m cortex.concept search --game <id> --targets a,b --json --draft   # geometries that work, before a concept; --draft models each shape's best here and checks its moves
uv run python -m cortex.concept draft --file <name>_cx.txt   # a built rig's moves checked again (finds overlaps the library's sweep hides)
uv run python -m cortex.concept.side_view build --game <id> --idea <name>   # SolidCraft: games/<id>/<name>.yaml as a 2D side view driving a rough 3D robot (reefscape_2025: lift_shooter, lift_arm; side_view = the bare lift and arm of S1; crescendo_2024: straight_through, low_arm, turntable). A robot is one file and a game's field another: side_view.py says what each needs
uv run python -m cortex.concept.side_view change FILE.sc tilt="30 deg" --show l4   # or type it in SolidCraft (Parameters); both refuse what is out of reach
uv run python -m cortex.concept.side_view check FILE.sc      # the 3D against the sketch, and what overlaps, in every position
uv run python -m cortex.concept.side_view pictures FILE.sc   # your own robot and field files go in robots/ in the work folder
uv run python -m cortex.concept.moves check FILE.sc [--move "l3 to l4"]   # every move all the way: clear, or what hits what and where; a few minutes on a busy computer
uv run python -m cortex.concept.moves compare FILE.sc FILE.sc   # pictures, animations and a facts table of robots side by side, in .cache/moves/compare.html (or --out FOLDER). One SolidCraft command at a time: the two-process limit is per command
uv run python -m cortex.concept.start new --game <id> --idea <name> --name my_arm [--parts "Arm part"]   # a real mechanism from a rough robot: writes robots/my_arm.py with its sizes, joints and positions
uv run python -m cortex.concept.start make my_arm   # its design with bought parts, laser files and parts list, in .cache/real/my_arm/
uv run python -m cortex.concept.bumper_intake build --game <id> [--out FOLDER]   # the real 4-bar intake over the bumper (crescendo_2024, reefscape_2025, rebuilt_2026), in .cache/intake/<id>/
uv run python -m cortex.concept.real_check arm_drive FILE.sc [--full]   # a real mechanism: holes, bolts, chain, loose shafts, weight, strength, wires, collisions. Quick after each change, --full before cutting
uv run python -m cortex.concept shooter --game <id> --target hub --height 22 --lanes 2   # a shooter's axle and hood (--speed-max ft/s)
uv run python -m cortex.concept games                     # the game packs (* = active)
uv run python -m cortex.concept brief --game <id>         # rules, pieces, scoring and markers on one screen
uv run python -m cortex.concept validate --all --quotes   # every pack number cited, estimated or measured
uv run python -m cortex.concept fetch --game <id>         # download the manual (ask first)
uv run python -m cortex.concept field --game <id>         # field STEP to mesh, check the markers
uv run python -m cortex.concept mark --game <id> NAME --use target --kind opening --piece P --seed x,y,z --entry x,y,z
uv run python -m cortex.concept fly --game <id> --target <marker> --watch    # fly the page's CX lines (gravity arcs)
uv run python -m cortex.concept capability --game <id> a_cx.txt "b_cx.txt=Label"   # what each arm/elevator concept can do
uv run python -m cortex.concept drawn --game <id> a_cx.txt=concept.fs   # draw its reached targets (arm/elevator)
uv run python -m cortex.concept verdict --game <id> --brief games/<id>/briefs/<name>.md --file <name>_cx.txt   # met / missed against the brief's goals
```

## Where things are

- `featurescript/`: the helpers `motors.fs`, `fasteners.fs`, `belts.fs`; `archetypes/archetypes.fs` (the blocks, the
  joint helper and sweeps, `cxConceptDefaults()` + `cxConceptBuild()` for a shooter robot, `cxRigDefaults()` +
  `cxRigConceptBuild()` for an elevator or arm robot, the two benches); worked examples of detail `intake_otb.fs`,
  `shooter_detail.fs`, `elevator_detail.fs` and `arm_detail.fs` (a claw on the elevator's carriage); `frame_detail.fs`
  (the frame: rails, belly pan, bumpers; its four MK5n are placed in the library's "Frame Assembly"); a worked whole
  concept `example_lift_claw.fs` (REEFSCAPE, 7 of 7 goals; brief `example_lift_claw.md`; a REEFSCAPE answer key:
  not opened while designing REEFSCAPE);
  `test_bench.fs`; `heavy_studio.fs` (600 cubes: tests `cx.run` on a heavy studio); `concepts/` (a game's concept files).
- **"Cortex Library"** (Onshape `37cb9ebabbd2a1ca1883ba26`, 5712's; yours is `[onshape] library_document`): the shared
  Feature Studios, current version L1.9 (`docs/pins.md`); its workspace matches `featurescript/`. Game documents
  import it at a version.
- `tools/`: `fs_serve.py` (localhost, read-only except `POST /cx`, which saves the page's `CX` lines in
  `.cache/cx/`), `onshape_page.js` (the page helper, `window.cx`), `onshape_rest.js` (its REST layer: Onshape's API
  through the page's sign-in, writes only in `cx.work`), `onshape_layout.js` and `low_arm_layout.js` (a real design's variables
  and layout sketches from a dimension list: `docs/onshape_layout.md`).
- `cortex/concept/`: the rough robots (`side_view.py`, `moves.py`) and the real mechanisms. `kit.py` is the building kit: joints
  that bring their own holes and bolts. `start.py` begins a mechanism from any rough robot; `arm_drive.py` and
  `bumper_intake.py` (a 4-bar; its rough robots are `over_bumper.py`, and `slide_intake.py` to compare with) are the examples to copy; `belt_elevator.py` is older and places its
  parts itself. `real_check.py` checks a mechanism made with the kit; one that names
  its `ROLLERS` and `DRIVE` also gets roller speed, pull, swing time and what a push does (`cortex/calc/intake.py`).
- `games/<id>/`: the packs (manuals and field STEPs are git-ignored). `tests/concept/data/`: recorded `CX` lines.
- `docs/`: `kickoff.md`, `kickoff_onshape.md` (the old flow), `plan.md` (the roadmap), `plan_trials.md` and `plan_onshape.md` (old plans), `decisions.md`, `playbook.md`, `capabilities.md`, `pins.md`, `cx_format.md`,
  `rig_concept_example.md` (an elevator concept to copy), `mechanism_checklist.md` (once per finished mechanism),
  `build_guide/` (how strong teams build), `research/` (FRCShaper's catalogue).
  `licenses/`: ReCalc, WPILib, Eigen, FRCDesign.

## Releasing

Mentors install the plugin from the `release` branch (`.claude-plugin/marketplace.json`), so commits on `main` reach
nobody until a release. To release: `uv run pytest`, `uv run ruff check .` and `claude plugin validate .` pass on
`main`, then `git push origin main:release`. Mentors with auto-update get it at their next start; others run
`/plugin marketplace update cortex`. To undo a bad release, push the previous good commit:
`git push --force-with-lease origin <commit>:release` (the lead's OK first).
