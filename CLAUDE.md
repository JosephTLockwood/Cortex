# Cortex

Hemlock Gray Matter's (FRC 5712) robot CAD flow. **The robot is designed in Onshape**, driven through
the browser with no API calls (decided 2026-12-05; this replaces the old Axon/SolidCraft project).

Read `docs/decisions.md` (design principles, the chassis, the "AI Design" document map, past
decisions) and `docs/playbook.md` before any Onshape work, and `docs/capabilities.md` for which tool
does each job. `SETUP.md` is the same flow for people doing it by hand.

## Who does what

- **Our FeatureScript** (`featurescript/`, one feature per subsystem): custom parts with their
  properties, every number that can be computed (stack-ups, centres, gaps sized to stock), checks
  printed on `CX ...` lines, named mate connectors, and **the placer**: everything that doesn't move.
  - Shafts and hex spacers: FRCDesign's Robot shaft / Robot spacer called from our code, then our
    code sets the WCP part number.
  - Bearings, motors (and pulleys, gears when FRCDesignLib has them): Onshape's instantiator
    places FRCDesignLib Part Studios at the pins in `docs/pins.md`; their part numbers come along.
    Motors through `cxMotor` (`motors.fs`, Feature Studio "Motors"): X44 or X60 is one word, and it
    turns the motor so a face hole sits behind every bolt.
  - Fasteners for our holes (bolts, Nylocks, flat heads in countersinks): the feature that makes
    a hole calls `cxFasteners` (`fasteners.fs`, Feature Studio "Fasteners") with the joint; it
    places FRCDesignLib's "Fasteners" Screw / Nut by the instantiator, lengths from the grip, and
    prints the checks ("Fastener decision" in `docs/capabilities.md`).
- **FRCShaper** (Chrome extension): belts, mates for what moves, joining subsystems, its checks.
- **Onshape built-ins**: assembly, Fix/Group, interference, the import dialog (it writes the
  microversion for a pinned library import).
- **`cortex/calc`** (Python): ratios, belt/chain/gear centres, motor curves, gains (ReCalc and
  WPILib ports). The FeatureScript copies its numbers in.

## Team facts

- Motors: **Kraken X60 and Kraken X44 only.**
- This season's chassis: **26 x 26 in frame perimeter**, **SDS MK5n** modules, rails 2x1 on edge,
  not joined at the corners.
- Inches in reports and at the user-facing level.
- Report gains in Phoenix 6 units (per rotation) first, SI second.

## Ground rules

- **No Onshape API calls**, and never call REST with the page's sign-in. The personal budget is
  half spent; the team allocation (2,500) is unused. Driving the page uses no API, so there's no
  counter to track (2026-12-05).
- **Downloads need the user's OK**: name, source URL and size first.
- FeatureScript is source: keep each feature in `featurescript/*.fs`, push it with
  `tools/fs_serve.py` + `cx.push(file, studio)`, commit with a real `ctrl+s` in the focused editor (or a real click
  on Commit: a script can't commit), then check with `cx.pushed(studio)`.
- Pin every library import to a version (the import dialog: "Other documents", paste the version
  URL). Add new pins to `docs/pins.md`.
- **Every surprise becomes a case** in `featurescript/test_bench.fs` with its expected `CX` line.
- Read results as text (`cx.notices()`, the Parts list), screenshots only for 3D picks, at scale 0.5.
  Chrome must be in front or screenshots time out.
- Don't edit documents other sessions are using without asking; when in doubt, make a new Part
  Studio.
- `.cache/` (git-ignored) holds reference sources: FRCDesign's FeatureScripts (MIT), ReCalc, CTRE's
  dyno CSVs. Read FRCDesign's *published* UI files for their inputs: the cache is newer.

## Commands

```powershell
uv sync --extra concept   # once: the concept checks' dependencies (CAD kernel, mesh queries, PDF)
uv run pytest      # the calculators' and the concept checks' fast tests (-m slow: real field STEPs)
uv run ruff check .
uv run python tools/fs_serve.py   # serve featurescript/ and tools/ to the Onshape page
uv run python -m cortex.concept fly --game rebuilt_2026 --target red_hub --watch   # fly the page's CX lines
uv run python -m cortex.concept rate --game rebuilt_2026 --target red_hub --watch  # rates and cycle times only
uv run python -m cortex.concept validate --all --quotes   # every pack number cited, estimated or measured
uv run python -m cortex.concept report --game rebuilt_2026 --target red_hub a_cx.txt "b_cx.txt=Label"  # comparison page, .cache/report/
```

## Where things are

- `featurescript/`: `fasteners.fs` (the shared fastener placer, `cxFasteners`), `motors.fs` (the
  shared motor placer, `cxMotor`, and its bench "Cortex motor test" in Part Studio "Motor Test"), `placer_test.fs`
  (the placer bench: generators + instantiator), `fastener_test.fs` (the fastener bench: bolts,
  nuts, standoffs at our holes), `intake_low_shooter.fs` (places its X44, spacers and fasteners),
  `frame_26x26.fs`, `test_bench.fs`, small tests (`box_tube`, `gearbox_test`, `frcdesign_shaft_test`).
  `archetypes/archetypes.fs`: the concept archetypes (`cxFrame`, `cxIntake`, `cxHopper`, `cxShooter`, and Phase B 2b's `cxTurret`, `cxSpindexer`, `cxCrossHopper`), the
  hand-off check, "Cortex concept" and "Cortex archetype bench" (Feature Studio 2 / Part Studio 2 of "Cortex
  Concept Spike C0"). `cxConceptDefaults()` + `cxConceptBuild()` make a concept file short:
  `concepts/turrets.fs` (Phase B part 2b: turret + spindexer, corner turret; Feature Studio 4 / Part Studios 4, 5).
  `intake_otb.fs` (Phase B part 3: the detailed over-the-bumper intake, `cxIntakeDetail`, same connectors as
  `cxIntake`; Feature Studio 5, alone in Part Studio 6, in the trench concept in Part Studio 7, Assembly 3). Spike C0
  also holds copies of `motors.fs` and `fasteners.fs` (Feature Studios 6, 7): "AI Design" has no version to import
  from (`docs/pins.md`). **Those Spike C0 copies (Feature Studios 2, 5, 6, 7) are superseded** by "Cortex Library".
  `belts.fs` (Phase C part 0): `cxBelt`, a WCP HTD belt between two mate connectors by FRCDesign's Robot belt, its
  `CX belt` line, and "Cortex belt bench".
- **"Cortex Library"** (Onshape `8fa6f01de0a747cbdbdb4ad9`, Phase C part 0): the shared FeatureScript as Feature
  Studios "Archetypes", "Motors", "Fasteners", "Belts", "Intake OTB", with an Onshape version per release (C0.1,
  C0.2, C0.3: the archetype looks, Phase C part 1). Concepts and robots in other documents import it at a version; the lines are in `docs/pins.md`.
  The old Feature Studios in "AI Design" still hold the earlier export names (`axon...`).
- `tools/`: `fs_serve.py` (localhost, read-only except `POST /cx`, which takes the page's `CX` lines into
  `.cache/cx/`), `onshape_page.js` (the page helper, `window.cx`; `cx.watch()` posts `CX` lines after each
  rebuild; `cx.push(file, studio)` + a real ctrl+s + `cx.pushed(studio)` + `cx.run(feature, partStudio)` is a
  whole round in one browser call: `docs/playbook.md`, "One round").
- `docs/`: `playbook.md`, `capabilities.md`, `pins.md`, `mechanism_checklist.md` (run once when a
  mechanism is finished, not while building), `build_guide/` (how strong teams build),
  `research/` (2026-12-04 research notes), `krayoncad.md` (KrayonCAD explored: not used, 2026-12-05),
  `phase_a_results.md`, `phase_b_results.md`, `phase_c_results.md`, `prompts/phase_c.md` (the Phase C plan).
- `cortex/concept/` (moved from Cerebellum, 2026-12-05): game packs (`pack`, `quotes`, `brief`), the
  field STEP as a mesh with its markers (`field/`), pieces flown against it and the reach search
  (`flight/`), the concept read from its CX lines (`cx`), the comparison page (`report`, Phase B part 2), the rate budget and the game's tests on the
  `CX motor` lines and `cortex/calc`'s Kraken curves (`rate/`, Phase A part 2). `games/<id>/`: the packs (YAML and Markdown;
  manuals and field STEPs are git-ignored, copied from Cerebellum or fetched at their checksum).
  (2026, measured from their STEPs in Downloads) are CX lines in `tests/concept/data/ref_*_cx.txt`, checked by
- `cortex/calc/`: the calculators; `licenses/`: ReCalc (MIT), WPILib (BSD), Eigen (MPL 2.0),
  FRCDesign (MIT).

## Roadmap (2026-12-05)

1. Fasteners by code (bolts, nuts, standoffs where our holes are), bench-tested like the placer:
   done 2026-12-05 (Route A passes). `fasteners.fs` is the shared placer; the intake uses it
   (7/7 joints PASS), and the Intake Rebuild assembly now takes them (FRCShaper's copies deleted,
   mates solve, nothing against the MK5n). Still open: the 2 in flat head's part number.
2. A new square chassis with an over-the-bumper intake, built end to end this way.
3. Concept to CAD in Onshape: block layout (look at KrayonCAD) to detail in one document,
   replacing the Cerebellum concept tool. Proposal: `docs/concept_plan.md` (archetypes, the official
   field, Cerebellum's packs / flight / rate moved over, the live `CX` loop).
