# Hardware for gearboxes in SolidCraft: sources, tests and plan (2026-12-23)

**Recommendation: compare first, before kickoff (the lead, 2026-12-23).** The choosing and placing works on real plates, so
the next step is one real mechanism built twice to the same written spec: the low arm's drive in SolidCraft (T1 in
`docs/plan.md`), then in Onshape (T2), then side by side (T3, decided by 2027-01-04). The button for students (T4) is built
only if SolidCraft wins. Until then the 2027 robot stays in Onshape with FRCDesign's parts and FRCShaper.

**The team won't build two-plate gearboxes (the lead, 2026-12-23): probably a bought planetary, close to West Coast
Products' PlanetaryX.** So the tool can be smaller. It has to bolt one bought part to a plate, not choose gears and shafts.
The two-plate box below was the test piece; its bolts, spacers, bearings and checks carry over, its gears don't.

First look at the idea: `solidcraft_shaper.md`. The rules are ours, written from FRCShaper's public guides
(`research-frcshaper.md`), never from its code.

## What was tested
Every answer was worked out by hand first. The parts are drawn from published sizes and checked against four of WCP's own
models (approved by the lead, 2026-12-23; below). SolidCraft 0.69.1, driven by a script, not by hand in its window.

Tool: `cortex/concept/shaper_trial.py`. Tests: `tests/concept/test_shaper_trial.py` (27). Designs to open, on this computer
only: `.cache/shaper_plan/planetary_with_hardware.sc` and `gearbox_with_hardware.sc`.

### A PlanetaryX bolted to a plate
![PlanetaryX (purple) and Kraken X60 under a plate, top plate see-through](solidcraft_shaper_planetary.png)

The student says where it goes and its stages; the tool reads the rest from the plate. Sizes: WCP's
[General Specs](https://docs.wcproducts.com/welcome/gearboxes/planetaryx/overview-and-features/general-specs).

| Case | Worked out by hand | Got |
|---|---|---|
| 5:1 and 4:1 stages (20:1) on a 1/4 in plate, second plate 2 in away | 4 screws of 1/2 in, 1/4 in into it; Kraken 3.0 in behind the plate; output shaft 3.0625 in; 2 bearings; no clash | the same |
| A 3:1 stage added | only the motor moves, to 3.75 in | the same |
| Plates changed to 1/8 in | screws of 3/8 in; the bearing would go 1/8 in into the gearbox: bearings and shaft left out and named | the same |
| On the other plate, a bar behind the motor | the bar is in the Kraken by 0.125 cubic in: gearbox left out and named, the rest filled | the same |
| Holes that don't match its pattern; a 9:1 stage | left empty and named | the same |

**Still open on it:** WCP doesn't publish how deep its tapped holes are. Their guide puts 1-1/4 in screws through a tube, so
1/4 in is safe if that tube is 1 in deep; the tool never uses more. Its screws for the motor and stages come in the kit and
are not placed. WCP shows a rounded-hex bearing (WCP-0785) where this uses the plain hex one. Side mounting, tube mounting
and the add-on plate that puts the motor beside it were not tried.

### WCP's real models against the drawn ones
Kept in `.cache/shaper_parts/` on this computer, never in the repo: Kraken X60 (WCP-0940), bearing (0783), 3/8 in screw
(0252), 1 in spacer (0204).

| Part | Drawn before | The real model | Now |
|---|---|---|---|
| Screw head | 0.375 in wide | 0.361 in | corrected |
| Spacer, bearing | 0.375; 1.225 x 0.313 in | 0.374; 1.225 x 0.3125 in, bearing seat 1.124 in | corrected where it matters |
| Kraken: width, bump, 11 holes every 30 degrees | 2.37 in, 1.315 in out | the same | kept |
| Kraken: tapped holes | 0.250 in deep | **drilled 0.318 in deep**; WCP publishes 0.250 in of thread | corrected |
| Kraken: shaft | 1.2 in, a guess | **1.471 in** from the mounting face | corrected |
| Kraken: port opposite the bump | missing | sticks out to 1.279 in | added |

- **Motor bolts: 1/2 in for a 1/4 in plate, as WCP's table says.** They use all the thread and stop 0.07 in short of the
  bottom. The first rule here took 3/8 in, half the thread: too careful, now changed.
- **The longer shaft matters.** With the second plate 1 in away it goes through it. The tool names it and leaves the motor out.
- The real screws, spacers and bearings in the places the tool chose: no other overlap.
- **The real Kraken is too heavy to check.** It took 185 s to load and adds 9 MB to a design. Four of its six bodies could
  not be fully checked in 60 s each. Its holes are drawn without threads, so all four motor screws also show as clashes. A
  simple motor drawn to the real one's sizes is the better part for the library.

### The two-plate gearbox
![The two-plate test gearbox, top plate see-through](solidcraft_shaper_gearbox.png)

Two 8 x 4.5 in plates, four through bolts, a Kraken X60 with its four bolts, two 1/2 in hex shafts on bearings and a 12T
to 60T gear pair.

| Case | Worked out by hand | Got |
|---|---|---|
| 1/4 in plates, 2 in apart | 4 bolts of 3 in (2.797 in needed), 4 Nylocks, 4 spacers of 2 in, 4 motor bolts of 1/2 in, 4 bearings, 2 shafts of 2.625 in, hex spacers 1/4 + 1 + 1/4 in, 2 gears; no clash | the same |
| Run again on the filled design | nothing doubled or left behind | the same |
| Gap changed to 1.5 in | bolts 2-1/2, spacers 1-1/2, shafts 2.125 in | the same |
| Plates changed to 1/8 in | bolts 2-3/4, motor bolts 3/8, shafts 2.375 in; bearings stick 1/8 in out of the inside | the same, and it says so |
| One bolt hole moved in both plates | its bolt, nut and spacer move along | the same |
| Hole moved in one plate only | both lone holes named, "0.100 in off" | the same |
| Hole missing; hole of 0.257 in | that joint empty and named, the rest filled | the same |
| A bar through a spacer | 0.00588 cubic in; that joint empty and named | the same |
| Plates 3 in apart | 3.797 in needed; stock button heads jump from 3 to 4-3/4 in: all four empty and named | the same |
| Old bolts left in, plates changed to 1/2 in | bolt too short by 9.5 threads (7.5 short of the nut's top, and 2 must show) | the same |
| Plates 1 in apart | the motor's shaft is in the second plate by 0.00961 cubic in: motor left out and named | the same |
| Motor on the other plate | motor and bolts turned over, no clash | the same |
| Laser file of plate A | 4 lines, 11 circles, each place and size | the same |

Two deliberate breaks of the tool were caught too: old hardware not removed (SolidCraft refuses the second set), and the
small gear turned half a tooth (a clash is reported).

**Speed.** The full clash check took 118 to 123 s on 30 to 32 bodies. `inspect.clearance` took 7 to 9 s and found the same
planted clashes with the same volumes; the full one then looks only at the pairs it found (0.5 s). A whole run is about
8 s, or 13 to 26 s with the computer busy. Bigger designs were not timed.

### What failed or is still wrong
- **The earlier trial's bolts don't exist.** It assumed 1/8 in steps; its 2-7/8 and 3-7/8 in bolts are not sold.
- The full clash check is too slow to use on everything. Why is not known: comparing solids was 3 of its 118 s.
- **It can't see whether a tool reaches a bolt.** In the picture the big gear covers a motor bolt, so that bolt has to go in
  before the gear. The tool says nothing about it.
- **Nothing keeps the hex shafts from sliding out**, the planetary's output shaft included. They have no end screw, clip or
  collar. WCP puts a #10-32 screw through the planetary into its shaft; the tool doesn't add it.
- In the two-plate box the gears' part numbers are not chosen.
- The PlanetaryX, Nylock and hex spacers were not checked against a real model.
- Not tried: SolidCraft's window, a plugin, a belt, plates at an angle, tapped or countersunk holes,
  Kraken X44, more than two plates on a shaft, SolidCraft 0.70.

## Where the parts can come from
**Does FRCDesign have STEP files on GitHub? Yes, 73, but not the ones a gearbox needs.** They are copies of makers' files:
bearings, bushings, tube, nut strips and the like, with no Kraken, planetary, screws, nuts or spacers. Their full parts
library is only in Onshape. What helps us more is their tables of sizes and part numbers, which we may use and share.

"Share" means: may we put it in our repo? Missing or unclear terms count as no.

| Source | What it has | How current | Use | Share |
|---|---|---|---|---|
| **FRCDesign on GitHub**: [FRCDesignApp](https://github.com/frcdesign/FRCDesignApp) | Tables of sizes and part numbers (`fasteners.gen.json`, `bearings.gen.json`, `motorTables.ts`), and 73 STEP files copied from makers: bearings, bushings, tube, nut strips. No Kraken, screw, nut or spacer | Dec 2026 | Yes | **Tables: yes**, MIT, with the notice. STEP copies: no, they are still the makers' |
| [FRCDesignLib](https://frcdesign-org.pages.dev/resources/frcdesignlib) | The full library, inside Onshape only | live | In Onshape | **No licence found** |
| [WCP](https://wcproducts.com) | A STEP file and a drawing per part number, Kraken included | Files 2020 to 2024; PlanetaryX drawings 2026 | Reference | **No CAD licence found**; the [store terms](https://wcproducts.com/policies/terms-of-service) forbid copying without written permission. Ask them |
| [REV](https://www.revrobotics.com/ip-policy/) | A STEP file per part | live | Yes | **Yes, with conditions**: non-commercial, with credit, same licence (CC BY-NC-SA 4.0) |
| [CTRE](https://github.com/CrossTheRoadElec/Device-CADs) | CANivore, Pigeon, CANdle, Minion. **No Kraken** | Mar 2025 | Unclear | **No licence** |
| [McMaster](https://www.mcmaster.com/termsandconditions) | Nearly everything | live | By hand only | **Forbidden**, and so is automated access |
| [AndyMark](https://www.andymark.com/policies/terms-of-service) | Product CAD | live | Unclear | No: all rights reserved |
| [SDS](https://www.swervedrivespecialties.com/policies/terms-of-service), [ThriftyBot](https://www.thethriftybot.com/policies/terms-of-service) | Not looked at closely | | Unclear | Terms don't mention CAD |
| [Spectrum](https://github.com/Spectrum3847/Spectrum-CAD-Library) | 2,538 SolidWorks files | 2017 | Too old | No licence |
| [openscad-frc](https://github.com/minupla/openscad-frc) | Parts as OpenSCAD code | Dec 2026 | Look only | GPL: don't copy into ours |

**So: draw the simple parts ourselves from published sizes** (screws, nuts, spacers, bearings, shafts). Those files are
ours to share. Draw motors and planetaries simply too, with sizes read from the maker's model; the models themselves stay
on the team's own computers.

## The parts library
**One SolidCraft file per kind of part, drawn by a script from a text table, one row per part number.** Tested: the parts
list then gets the right number and count by itself, and a finished design keeps its parts without the library folder.

- **Stored:** the table is what we edit and review. Per row: part number, length, where the size came from, date read.
- **Mounting point:** each part's zero is the face it seats on, with z pointing out. A bolt's is under its head, a
  bearing's under its flange, a motor's its mounting face.
- **Cut to length:** shafts and odd spacers are marked `CUT` with their length.
- **Sizes checked:** volume and outer size of each row against hand figures; one part of each kind against the maker's
  model or a caliper, before anyone cuts metal from it.

| Other way | Why not first |
|---|---|
| Generators (`generator.*`, parts from an order code) | A good wrapper for the same files, with its own size checks. Add it when students browse for parts |
| Configurations alone, one big file | Hard to review, and one mistake touches every part |
| Copies instead of linked parts | A corrected size could not reach old designs. Linked parts have an Update Links command (not tried) |
| SolidCraft's own fasteners (`parts.insert`) | No #10-32 |

## The rules
| Rule | Number |
|---|---|
| Through bolt | shortest stock length that holds the plates, spacers and Nylock (0.234 in) and shows 2 threads (1/16 in) |
| Too long | more than 1/2 in past the nut: left empty and named |
| Motor bolt | longest that stays in the usable thread (0.250 in in a Kraken X60), at least 0.125 in (4 threads) |
| Spacers | the fewest stock lengths that add up exactly; otherwise one marked `CUT` |
| Bearing | flange outside, shaft flush with both flanges; behind a planetary, flange inside |
| Planetary screw | longest that goes 1/8 to 1/4 in into its tapped holes |
| Hole sizes | #10: 0.189 to 0.206; bearing: 1.1245 to 1.128; motor pilot: 0.749 to 0.785 in. Anything else is named, not guessed |
| Every run | all hardware is in one part, `Hardware`; it is deleted and made again |

To add: can a hex key reach, what stops the shaft from sliding, and which goes in first.

## How a student uses it without Claude
A SolidCraft plugin: a button in the Assemble tab, a list of what it placed and what it left empty, and Undo takes it all
back. [SolidCraft's plugin guide](https://github.com/tangency-labs/solidcraft/blob/main/docs/plugins.md) says a plugin can
run the commands this trial uses, add buttons and panels, and read a folder the user allows. **That is from the guide; it
was not tried.** Until then it is a command Claude or a mentor runs.

## What to build, in order
Each step stops the next one if it fails.

| Step | Build | Must prove |
|---|---|---|
| T1 | The low arm's hinge, plates, bought planetary, chain and bolts in SolidCraft, from `arm_drive_spec.md` | Real part numbers, parts list, laser files, no collisions, changes carry through |
| T2 | The same in Onshape with FRCDesign's parts and FRCShaper | The same spec, met the same way |
| T3 | Side by side, and a student makes the same change in both | Which is quicker, which makes fewer mistakes, which a student can use. **The lead decides; if Onshape wins, stop here** |
| T4a | A button that puts one bolt in one hole | It works in SolidCraft's window, reads our library folder, and one Undo removes it. **If not, stop** |
| T4b | Through bolts, Nylocks and spacers | The answers of the tests here; a student who hasn't seen it fills a pair of plates and understands what was left empty |
| T4c | Mount a planetary: PlanetaryX with Kraken X60 or X44, by its face, side or on a tube | The tests here, plus hex key reach and the screw that holds the output shaft |

Checked against WCP's own models already: Kraken X60, bearing, screw, spacer. Still to measure: the PlanetaryX's tapped holes
and output face, a Nylock, the Kraken X44.

**Dropped:** gear pairs and two-plate gearboxes, unless the team changes its mind.

Left out: laser nesting, a pop-up card at the cursor, several people in one design.

## Main risks
- **SolidCraft changes fast.** 0.70 came out on 2026-12-23, and plugins are still version 0. Keep to one version
  for a season, and run the tests before moving.
- **A wrong size in the table is wrong in every robot.** Hence the source per row, and measuring the parts above.
- **A student puts their own part inside `Hardware`**, and the next run deletes it. The tool must refuse, or move it out;
  today it does neither.
- **There may be little left for it to do.** With bought gearboxes, FRCShaper in Onshape already covers this job.
  T3 decides that.
- **Two libraries to look after**, with FRCDesign's doing the same job in Onshape, kept up by others.
- **Large assemblies** may be slow; time one of 200 parts in T4b.

## Questions for a mentor
1. **How deep are the PlanetaryX's tapped holes?** Measure one, or ask WCP.
2. **Gaps that need a bolt over 3 in:** socket heads (sold at 3-1/2 and 4 in) or threaded standoffs?

## Worth giving back to SolidCraft
Nothing was posted. #10-32 screws for its fastener list ([issue 10316](https://github.com/tangency-labs/solidcraft/issues/10316)
asks for inch threads from 1/4 in up), and a report that `inspect.interference` spends most of its time outside the
comparing. Our FRC tables fit better in our own library than in theirs.
