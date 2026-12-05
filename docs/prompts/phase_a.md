# Phase A prompt: KrayonCAD first, then make a REBUILT concept complete and realistic

Paste everything below the line into a new session in `C:\Users\joeoj\Downloads\Cortex`.

---

You are continuing the concept-to-CAD work in Cortex (FRC 5712). Read `CLAUDE.md`, `docs/concept_plan.md`,
`docs/archetypes_results.md`, `docs/decisions.md`, `docs/playbook.md` and `docs/capabilities.md` first.
`main` is at 5450a6b: the concept engine (`cortex/concept/`) and three archetypes (`cxFrame`, `cxIntake`,
`cxShooter` in `featurescript/archetypes/archetypes.fs`) are in place. Bench 13/13. Reach on REBUILT is clean
from 59.1 to 118.1 in. The hand-off check warns about a 25.3 in gap between the intake and the shooter.

Onshape: drive it with Claude in Chrome. The lead signs in; never enter credentials. The test document is
"Cortex Concept Spike C0" in the lead's own documents
(`https://cad.onshape.com/documents/7f6aaea9a5efda226b1ac1a4/w/e98e6fb0e183f7c453f19d18`). Feature Studio 2
holds the archetypes and Part Studio 2 holds the bench and concept. Leave the spike's own tabs alone; make new
tabs for new work. No Onshape API or REST calls. Driving the page burns no API, so there is no counter to track.

Phase A has four parts, in this order. **Stop after part 0** and give the lead the recommendation. Go on only
after their OK, because the answer decides how the archetypes get built.

## Part 0: KrayonCAD, explored properly (decision gate)

The lead's idea was that right after the game comes out, KrayonCAD is what we'd use to rough out robots.
We've never actually tried it: the spike skipped it, and our own blocks became the rough robot. Find out
what it really is before we commit further to our own blocks.

1. **What it is.** Find out:
   - who publishes it and under what license;
   - which mechanisms it has (intake, hopper, shooter, elevator, arm, turret, drive);
   - how it's built: assemblies, Part Studios, configurations, and what each configuration input does;
   - where it lives. Use public pages only: its Onshape documents and FRCDesign's site and repos. Read pages
     as text.
2. **Insert one through FRCDesignApp.** The lead says FRCDesignApp can insert a KrayonCAD assembly. Try it in
   a new Assembly tab of the test document, with a shooter or intake. If FRCDesignApp asks to be installed or
   granted access, **stop and ask the lead**. Pin the version you use and add it to `docs/pins.md`.
3. **Probe what our pipeline needs.** Answer each one:
   - Can its sizes be set from inputs, and which ones?
   - Does it have mate connectors where a game piece enters and leaves, and where it mounts?
   - Does it have mass or materials?
   - Can our FeatureScript use it? Try the instantiator on its Part Studios, or deriving it.
   - Can its geometry be measured so we can print `CX` lines (exit point and direction, envelope, hand-off
     points)? The reach search and hand-off check need those.
   - Does it stay sensible when we change the robot's pose?
4. **Compare it with our archetypes**, on the same small concept (frame, intake, shooter). Cover:
   - tool calls and minutes to a rough robot;
   - how it reads to students;
   - which numbers students can change;
   - which checks still run (reach, hand-off, height, overhang, mass);
   - the path from rough to detailed.
5. **Recommend one of these** in `docs/krayoncad.md`, with the evidence (what you clicked and what each
   probe returned):
   - **(a) KrayonCAD is the archetype body**, and our FeatureScript wraps it to add connectors and `CX` lines;
   - **(b) hybrid:** KrayonCAD for the layout students see, our blocks underneath for the checks;
   - **(c) our blocks**, with KrayonCAD as a visual reference.

   Recommend whichever it really is. The lead is fine with our blocks if they're better, but wants that
   decided on evidence. Then stop and ask.

## Part 1: hopper / indexer archetype

Build it on the approach the lead approved. It follows the contract in `concept_plan.md`:
- an envelope;
- connectors: `mount`, `handoff_in`, `handoff_out`;
- poses where they apply;
- mass and materials;
- Kraken X60 / X44 slots only, with the reduction;
- a detail recipe in its header comment;
- `CX` lines.

Add it to "Cortex concept" so the default REBUILT concept goes intake → hopper → shooter, and the hand-off
check passes in both places, or prints an honest warning. Add bench cases: near, far, reversed, capacity
(pieces held). Every surprise becomes a case in `featurescript/test_bench.fs` with its expected `CX` line.

## Part 2: rate budget on the Kraken curves

1. Move Cerebellum's `rate/budget.py` and `rate/tests.py` (`C:\Users\joeoj\Downloads\Cerebellum`) into
   `cortex/concept/rate/`.
2. Replace its NEO fallback with `cortex/calc`'s Kraken X60 / X44 curves from CTRE's dyno CSVs (in `.cache/`).
3. Read the motors and reductions from the `CX motor` lines.
4. Report intake rate, how long the hopper takes to feed, shooter spin-up and recovery, and cycle time.
   Hook it into `python -m cortex.concept fly` (or a `rate` command).
5. Write tests. Where the motor figures match, check the result against Cerebellum's numbers, and say what
   changed now that real Kraken curves are used.

## Part 3: calibrate and validate on real REBUILT robots

Measure two REBUILT robots in `C:\Users\joeoj\Downloads`: `1678-26c-0000.step` and `1690-26-Top Level.step`
(also `.x_t`).
- These are local files; do not download anything.
- Measure them locally first with OCP, which is in the concept extra. Measure:
  - each robot's intake, hopper and shooter size, and where each one sits;
  - its flywheel size and hood angle;
  - its motor count and placement;
  - its mass, if the parts carry it.
- Import into Onshape only for a side-by-side view, and only if it's cheap.

Then:
1. **Calibrate.** Set each archetype's defaults and masses from these robots. Cite the robot and part, the
   same way the packs cite the manual. Drop the "ESTIMATED" label wherever a value is now measured.
2. **Validate.** Rebuild each robot as a concept and run reach and rate on it. A proven robot should come out
   as scoring robustly from where it really shot. If the tool calls 1678 or 1690 bad, the tool is wrong: find
   out why and make it a case.

## Done when

- The results are written up in `docs/phase_a_results.md`, including:
  - the KrayonCAD decision;
  - bench results;
  - the REBUILT verdict before and after calibration;
  - the 1678 and 1690 checks;
  - surprises;
  - tool calls and minutes.
- `uv run ruff check .` and `uv run pytest` pass, and every bench case passes.
- The step 3 status in `docs/concept_plan.md` is updated, and so is `CLAUDE.md`'s "Where things are".
- The work is committed on a new branch, `phase-a`. Don't merge it and don't push it.

Ground rules (from `CLAUDE.md`):
- Downloads need the lead's OK: name, URL and size first.
- Pin every library import.
- Read results as text (`cx.notices(studio)`); take screenshots only for 3D picks, at scale 0.5.
- Ask before granting any app permission or accepting any terms.
