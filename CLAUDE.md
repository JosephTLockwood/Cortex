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
uv run python -m cortex.concept capability --game reefscape_2025 a_cx.txt "b_cx.txt=Label"   # what each concept can do (text)
uv run python -m cortex.concept drawn --game reefscape_2025 a_cx.txt=concept.fs   # write the reached targets and pickups into a concept's .fs
uv run python -m cortex.concept games                    # list the game packs (* = active)
uv run python -m cortex.concept brief --game reefscape_2025   # rules, pieces, scoring and markers on one screen
uv run python -m cortex.concept fetch --game reefscape_2025   # download the manual at its pinned checksum (ask first; --all for every pack)
uv run python -m cortex.concept field --game reefscape_2025   # field STEP to mesh, check the markers (--all, --force)
```

## Where things are

- `featurescript/`:
  - The hardware helpers: `motors.fs` (`cxMotor`, its bench "Cortex motor test"), `fasteners.fs`
    (`cxFasteners`), `belts.fs` (`cxBelt`, a WCP HTD belt by FRCDesign's Robot belt, its `CX belt` line,
    "Cortex belt bench"), `frame_26x26.fs`. Their benches: `placer_test.fs`, `fastener_test.fs`, `test_bench.fs`.
  - Block CAD: `archetypes/archetypes.fs` (the blocks `cxFrame`, `cxIntake`, `cxHopper`, `cxShooter`; the
    hand-off check; "Cortex concept" and "Cortex archetype bench"). `cxConceptDefaults()` + `cxConceptBuild()`
    deleted on 2026-12-07 (they are in git and library C0.3); the turret returns as a yaw joint (`docs/plan.md`).
  - Worked examples of detail built with the helpers: `intake_otb.fs` (`cxIntakeDetail`, the over-the-bumper
    intake) and `shooter_detail.fs` (`cxShooterDetail`). They start from the block's numbers; nothing ties them
    to the block any more (`docs/decisions.md`, "Block CAD").
- **"Cortex Library"** (Onshape `8fa6f01de0a747cbdbdb4ad9`): the shared Feature Studios at versions C0.1 to C0.4
  to C0.5 "game-agnostic" `678985e5913d5f0517f3b304` (`docs/pins.md`); its workspace matches this branch at C0.5.
  Game concepts live in their own documents and import the library at a version: "Cortex - REEFSCAPE 2025"
  `docs/library_tabs.md`); the library holds no game tabs. The trench concept is still in "Cortex Concept Spike C0" (`7f6aaea9a5efda226b1ac1a4`, with
  older copies); no "Cortex - REBUILT 2026" yet. The old Feature Studios in "AI Design" export `axon...` names.
- `tools/`: `fs_serve.py` (localhost, read-only except `POST /cx`, which takes the page's `CX` lines into
  `.cache/cx/`), `onshape_page.js` (the page helper, `window.cx`; `cx.push(file, studio)` + a real ctrl+s +
  `cx.pushed(studio)` + `cx.run(feature, partStudio)` is a whole round: `docs/playbook.md`, "One round").
- `cortex/concept/`: game packs (`pack`, `quotes`, `brief`), the field STEP as a mesh with its markers (`field/`),
  pieces flown against it and the reach search (`flight/`), the concept read from its CX lines (`cx`), the
  `capability` (what each concept can do, text only; no HTML pages), `drawn` (the targets and pickups written into a
  concept's `.fs`, read by `archetypes.fs`), the rate budget on the `CX motor` lines and the Kraken curves (`rate/`).
  `games/<id>/`: the packs (manuals and field STEPs are git-ignored). Games are data: no game is named in
- `cortex/calc/`: the calculators; `licenses/`: ReCalc (MIT), WPILib (BSD), Eigen (MPL 2.0), FRCDesign (MIT).
  `mechanism_checklist.md` (run once when a mechanism is finished), `build_guide/` (how strong teams build),
  `research/` (2026-12-04 research notes).

## Where we are (2026-12-08)

**The plan is `docs/plan.md`** (agreed 2026-12-07): library in step (phase 1, done), elevator and arm blocks on a joint
dry run (4, now), then kickoff (2027-01-09), concepts and detail. Settled (`docs/decisions.md`, "Block CAD"):
- Block CAD stays, for comparing ideas fast; the hardware helpers do the detail; no contract between them.
- Moves are checked in the FeatureScript (`CX sweep`), no replay and no MuJoCo; Cortex Library imports its own studios by workspace and is versioned at
  milestones only; turret, spindexer and cross hopper blocks go (the turret returns as a yaw joint).
