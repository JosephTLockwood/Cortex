# Onshape capability map: which one-shot tool does each job

Written 2026-12-04 from a read-only catalogue (FRCShaper's guides and Chief Delphi thread,
FRCDesign's FeatureScripts, Onshape's help) and a test bench run in "AI Design" (Part Studio and
Assembly "Test Bench", 0 API calls). Full catalogues, with sources:
`docs/research/research-frcshaper.md`, `research-featurescripts.md`,
`research-onshape-builtins.md`.

**Rule: never hand-mate with offsets when a row below says a one-shot tool does it.** Hand mates are
for the rows marked "none" only, and then onto a named mate connector picked from the tree.

Tested: **yes** = done on the bench on 2026-12-04 and checked; **no** = from the docs only;
**part** = some of it tested.

## The map, by task

| Task | Tool and trigger | Result | Traps | Tested |
|---|---|---|---|---|
| Fill a whole assembly of plates in one go | FRCShaper `shift+A` (no selection), or the Assembly check's "Auto-assemble" button. Plan card: untick rows, **Flip** per motor, Options (Between plates: Spacers / Standoffs / Nothing). Enter or the Assemble button | Bearings (one seed + Replicate), hex shafts cut to gap + 1/4 in with #10-32 end screws, motors, bolts with spacers, rivets; folders by kind | Plan re-lists rivets and bolts it already placed: untick them on a second run. Skips anything that would collide (it skipped both gear-case shafts and the X44 whose body would sit in a 1.5 in gap). Standoff bolts came in with **no nuts** ("Loose bolts" x5); the check's Redo made duplicates (undone). Never adds stub rollers | **yes** |
| Bearing in a hole | Click the 1.125 in (1/2 hex) or 0.875 in (3/8 hex) hole edge on the face the flange goes on | Flanged bearing, flange on that face; two #10 holes beside it add a retainer | Hole tolerance setting accepts a press-fit 1.127 in | yes (via `shift+A`) |
| Shaft through two bearings | Click the **bore** of each bearing on one axis (hide the near plate: hidden parts' bores stay clickable) | "1/2 Hex shaft between 2 edges", Past bearings pill (Flush .. 2 in), end screws | Clicking the flange's outer edge instead of the bore gives only "2 x hex spacer": zoom and click inside the bore. Measure readout (bottom right) shows `Diameter 0.541` for a bore, `1.225` for a flange | **yes** (gear case, 2 shafts) |
| Bearings + shaft from two empty holes | Click two empty 1.125 in holes on one axis | Two bearings + shaft | | no |
| Gear / pulley / sprocket on a shaft | Click a **bearing face or hex spacer face** on the shaft (not the shaft body): card "Add motion part (1/2 in hex)". `shift+left/right` moves between pills, `left/right` changes one: Kind (20 DP, 10 DP gear, 9/15 mm HTD pulley, #25/#35 sprocket), Teeth (steps of 1-2: read the card), Style, Offset (1/16 in steps then 1/8; **Spacers On** fills the offset with hex spacers) | Part + spacers, Fastened; gears turned into mesh with any gear they touch | The card remembers the last Kind/Teeth/Offset. Clicking the shaft body gives no card | **yes** (48T and 18T 20 DP, 1/2 in offset, meshed; 30T HTD) |
| Pinion pulley/gear on a motor | Click the motor's **spline shaft** | "Add motion part: Pinion pulley 16T 9 mm, Offset 0" | | **yes** (X44 16T SplineXS) |
| Belt between two pulleys | Select both pulleys **in the canvas** (first, then shift-click) | "50T belt, 16T to 30T": nearest tooth count, warns if > 0.010 in off | Selecting in the tree gives no card | **yes** (matches cortex.calc 50T, 2.6207 in) |
| Chain between two sprockets | Select two sprockets of one chain size | Even link count, warns if > 0.020 in off | | no |
| Kraken on a plate | Motor holes: pilot + 4 x #10 on 2 in (X60) or 1.375 in (X44). Through `shift+A`: plan Motors row, **Flip** to put the body outboard | Motor + 4 button-head bolts, mated | **The per-click motor card (pilot edge, then a bolt hole) did not appear** on the belt plate; the plan card placed it. A motor body that would hit anything is left out (the X60 when the frame sat on it) | **part** (X44 x2, X60 via plan) |
| Kraken + planetary | Motors on a 2 in circle get "<motor> + planetary": Gearbox (MAXPlanetary, PlanetaryX), Stage 1/2/3 ratios | Gearbox on the plate, motor on the gearbox | | no |
| Fill a hex shaft gap with stock spacers | Two edges on one shaft (bearing face, gear face): "Fill the gap with hex spacers" (stock lengths, nearest 1/32 under); bare shaft: "Fill the shaft" | Stock WCP spacers | Only along a shaft that exists. Size the gap to stock in the FeatureScript first (`test_bench.fs` `fillGap`) | no (FeatureScript side: **yes**) |
| Standoffs / bolt row between plates | Two facing #10 holes: "Bolts + standoff", "Spacer between 2 edges", bolt + spacer + Nylock; select many head holes then the far face for a row (Replicate) | | `shift+A` chose a 1 in PLA spacer and no nut. Try the plan's Options = Standoffs, or the per-click "Bolts + standoff" | part (bug found) |
| Rivets, plate on 2x1 tube | `shift+A` (plates lying on a tube), or the plate hole then the inside edge of the tube wall | 3/16 in blind rivets, grip from the stack | | **yes** (4 rivets, 0.187 grip) |
| Dead-axle stub roller | Two #10 holes on one axis >= 4.5 in apart, card line "Stub roller: 2 hubs + 3 in tube" (key 3) | WCP hubs + 1.25 in round tube, concentric | Never placed by `shift+A` | **yes** (5 in gap, end-on concentric) |
| Powered roller tube (2 in) | none in FRCShaper: make the tube (and hubs) in the FeatureScript with a named mate connector, Fastened to the plate's connector with no offset | | | yes (intake run) |
| Swerve module at a corner | Click the two corner rails (rails at right angles, **stopping short of the corner**, holes matching the module) | Swerve card: Maker, Type (**SDS MK5n** listed: X60 drive, X44 steer, wheel, corner blocks, L plate, side A/B from the corner) | Silent when the rails meet or have no matching holes, likely also on the raised front | **yes** (MK5n, 10 mates, on rail tops) |
| Elevator bearing block | `A` part search "bearing block": 12 hits (WCP, REV, TTB, SDS) | Inserted at the cursor; **mated only if a circular edge was selected first** | Otherwise unmated: Fastened to a named connector | part (search only) |
| Any library part | `A` (nothing selected), type "1/2 hex bearing", "10-32 x 1.5" | Library part at the cursor | Unmated unless an edge is selected | no |
| Several identical parts | Onshape **Replicate** (seed + one mate onto every matching hole); FRCShaper "Add selected edges to Replicate"; Linear/Circular pattern (direction can be a mate connector) | | Replicate copies can't change length on their own | yes (FRCShaper used Replicate) |
| Frame + modules | Insert **Assembly 1** as a sub-assembly | Frame and 4 MK5n as one instance | Its menu has **no Fix**: it stays put while unmated, but a mate to it moves it. Place it clear of other parts (it blocked the X60 here) | **yes** |
| Mate to a FeatureScript part | Part-owned connector made by `opMateConnector` (owner = the part): expand the part in the tree | Listed as "Mate connector" (our name is **not** shown) and **pickable from the tree** into a Fastened mate ("Mate connector of Bench Corner Rail X") | Give each part few connectors, or several look alike | **yes** |
| Mate to a library part with no connector | Right-click the instance, "Add mate connector to instance origin" | Explicit connector at its origin, pickable in the tree | Offset follows the **first** connector's Z | yes (frame run) |
| Check the whole assembly | FRCShaper `shift+L`: broken mates, loose bolts, parts in twice, gears out of mesh, belts off, misaligned holes, not finished, tree | Text in the shadow DOM (`cx.shaper()`) | "Not finished" keeps counting parts already placed (rivets, frame bearings) | yes |
| Exact clash check without mates | FeatureScript: import a library Part Studio and `addInstance` it by transform (`newInstantiator`), then `evCollision` | Derived copies in our Part Studio | Copies are not library instances (FRCShaper won't recognise them); one import per Part Studio at a pinned version | no |

## Tools in detail

### FRCShaper (beta, FRC 7415)

- Prior art for a code "placer" (looked 2026-12-04): no published FeatureScript places COTS in a
  Part Studio. FRCDesign is building **Auto Assembly** in FRCDesignApp (MIT, github.com/frcdesign/
  FRCDesignApp, PRs #43/#70, Nov 2026): a feature declares the library part that goes where it cut
  (`core/autoAssembly.fs`: `declarePart`, a mate connector with attribute `frcAutoAssembly`, kinds
  MOTOR, GEARBOX, BEARING, BUSHING, BEARING_HAT, SCREW) and the app inserts and mates it in an
  assembly. Not released yet; shaft hardware, spacers, pulleys and gears not declared yet; the app
  uses OAuth REST calls (its README cites the 2,500-call limit: check whether App Store use counts).
  Onshape's instantiator (`newInstantiator`/`addInstance`/`instantiate`) places Part Studio data
  by code with no API calls. If we build a placer, shape its declarations like FRCDesign's.
- Version: latest published **0.321.2** (Chrome Web Store, 2026-12-03; Firefox 2026-12-04). The
  installed version shows only in the extension popup, which Claude in Chrome can't open: the user
  read **v0.321.2** installed (2026-12-04), so the bench results and bugs are on the latest release.
  Release notes are on its Discord only.
- Runs only in the user's Chrome, through the page: **0 API calls** (counter 1,256 before and after
  this run).
- Interaction: select, a card offers lines; `Tab`/arrows pick a line, `left/right` change a pill,
  `shift+left/right` move between pills, `1-9` run a line, `Enter` inserts and mates, `Esc` closes.
  `ctrl+z` right after undoes the whole run (a Redo took two `ctrl+z`).
- Keys: `shift+A` auto-assembler, `shift+L` assembly check, `shift+F` tidy tree, `shift+B`
  calculator, `A` part search, `shift+K` quick settings.
- Cards render in **two shadow roots**: `#frcshaper-host` (assembly check, per-click cards) and
  `#frcshaper-worker-host` (the auto-assembler plan). Read both (`cx.card()`); click its buttons
  with real clicks at their positions (`cx.shaperButtons(re)`).
- Known bugs (thread and bench): X44 auto-placed on a thin plate got a Revolute and a Cylindrical
  (overdefined, 11-15); standoff bolts with no nuts (bench); the plan re-lists placed rivets and
  bolts (bench); tidy tree filed "drivetrain" under fasteners (fix promised); `shift+F` failing on
  some browsers.
- Full catalogue: `docs/research/research-frcshaper.md`.

### FRCDesign FeatureScripts (MIT, cached in `.cache/featurescripts/frcdesignapp-3f68be7/`)

The snapshot has 60 `.fs` files (82 files in all) and is newer than what is published. Every
feature is callable as a function if you pass **every** precondition key (no defaults, no editing
logic) and import std at **2960.0**.

| Feature | Makes | Callable from our code |
|---|---|---|
| Robot shaft | COTS or custom hex / spline shaft, ends | **yes, tested** (`frcdesign_shaft_test.fs`) |
| Robot spacer | hex / round / spline spacer (printed, no part number) | yes (pass `holeDiameter` etc.) |
| Robot pulley | printable pulley / idler | yes (Manual mode) |
| Robot belt (`frcBeltCalculator`) | belt round 2+ pulleys, centre from tooth count | yes: `cxBelt` (`belts.fs`) calls it in Simple mode from two mate connectors on the belt's mid-plane; the published version also needs `isCustomBeltWidth : false` |
| Robot spline profile | spline bores/bosses with fit | yes |
| Robot lighten | pockets a face | possible (face + sketch edges) |
| Quick rib | rib sketches | UI-only (manipulators) |
| Robot chain / sprocket | chain, sprocket | yes, but unreleased |

Useful library symbols: `getOuterDiameter`, `getInnerDiameter`, `fitClearance`, `HexSize`,
`frcShaftTable` (stock lengths and part numbers of shafts), `beltTable`, `opPointTransform`
(instantiate a Part Studio at many connectors), `autoAssembly.fs` (`declarePart`: a connector that
tells FRCDesignApp which library part to insert there). **No spacer stock table exists**: WCP spacer
lengths come from our own table. Import lines: copy each wrapper tab's line in "Alex's
FeatureScripts" (`9cffa92db8b62219498f89af`); only Robot shaft v3.0.1's is recorded. Other FRC
FeatureScripts (Belt & Chain Gen, Origin Cube, MKCad, gear generators): reference only, see
`research-featurescripts.md` section 5; the cached Belt & Chain Gen and Origin Cube have no licence.

### Onshape built-ins

- **Fix** before any mate (select a range in the tree, right-click, Fix; a mixed fixed/unfixed
  selection hides the Fix item). The first part of a whole-Part-Studio insert was **not** fixed.
- **Group** makes a rigid set; **Replicate** copies a seed and its mate onto every matching hole;
  **Linear/Circular pattern** and **Mirror** take a mate connector as the axis.
- **Sub-assembly**: rigid by default; Fix does not reach into a parent; there was no Fix item for it.
- **Configurations / Replace instances**: swap a spacer length or a gear size in place.
- **Standard content**: select holes, then Insert; auto-size from a hole edge.
- **Interference**: no clearance option; it reports overlap volume. **Filter** `:mate :errors`
  in the tree lists broken mates.
- **Mate offsets** follow the **first** connector's Z; Flip primary axis turns 180 deg, reorient
  secondary 90 deg a click.

### Our tools

- `cortex/calc`: belt and chain centres (`belts.belt_for`, `chains.chain_for`), gear centres
  (`gears.gear_mesh`), ratios; WCP gears, pulleys, sprockets, belts, planetaries in
  `cortex/calc/data/wcp.json` (no spacers, no hub widths).
- `featurescript/test_bench.fs`: the bench, with `fillGap` (fewest stock spacers for a gap, 1/64 in
  steps, end play <= 1/32 in) printing `CX bench ...` lines; it flags gaps no stock fits (0.19,
  0.719, 1.719 in).
- `tools/fs_serve.py` (localhost, read-only) + `tools/onshape_page.js` (`cx.tree()`, `row()`,
  `shaper()`, `card()`, `dialog()`, `mates()`, `notices()`, `measure()`).

## Bench results (2026-12-04)

Document "AI Design": Feature Studio 6 = `featurescript/test_bench.fs`, Part Studio "Test Bench"
(`e/dea88afd9d173a797e9ea998`), Assembly "Test Bench" (`e/ee98643e3d6865110a77ba93`). The FS
printed `CX bench parts=25 clashes=0 volume_in3=75.1315` and one line per case.

| Case | Trigger used | What went in, mated? | Calls / min | Failed |
|---|---|---|---|---|
| all | `shift+A` once | 16 bearings, 6 shafts, X44 (single plate), 5 bolts, 4 rivets; 19 instances, 20 mates | ~10 / 2 | gear shafts skipped, belt-plate X44 skipped, X60 blocked by the frame, bolts without nuts |
| standoff | check's Redo on a loose bolt | duplicates, still loose | 6 / 2 | undone (2 x `ctrl+z`) |
| gear 18T:48T | 2 x two-bores shaft card, 2 x motion part | 2 shafts, 2 gears + 1/2 in spacers, meshed; check clean | ~28 / 6 (learning the pills) | first pick hit the flange edge |
| stub roller | two #10 holes, key 3 | 2 hubs + tube, concentric | ~8 / 2 | |
| belt 16T:30T | plan Motors (Flip) + spline click + bearing face + two pulleys | X44, X60, 16T, 30T, 50T belt; check clean | ~30 / 6 | per-click motor card never appeared |
| MK5n corner | two rails | MK5n (X60/X44, side B), 10 mates | ~8 / 2 | |
| MC question | Fastened, connector from the tree | accepted | ~6 / 1 | name not shown |
| elevator | `A` "bearing block" | 12 hits, not inserted | 2 / 1 | |
| frame | Insert Assembly 1 | sub-assembly, no Fix item | ~10 / 3 (incl. moving it) | first drop landed on cases 0-5 |
| not run | chain, roller (30T + spacer fill), pivot sprocket, X60 + planetary card, standoff Options, FeatureScript import of library parts | | | over the session budget |

Answers:
- **Part-owned FS mate connector pickable?** Yes, from the tree (expand the part), as "Mate
  connector of <part>"; the name set by `setProperty` is not displayed.
- **Frame as a sub-assembly, fixed?** It goes in whole; there is no Fix for it; unmated it stays
  where dropped.
- **FS stack-up from stock lengths?** Yes (`fillGap` in the bench); `wcp.json` has no spacer
  lengths, so the stock list is a constant in the FS.

### WCP stock lengths, confirmed (wcproducts.com, read 2026-12-04, no downloads)

| Item | WCP lengths (in) | SKUs | Page | The guess |
|---|---|---|---|---|
| 1/2 in hex spacer (plastic, 3/4 in OD) | 1/32, 1/16, 1/8, 1/4, 1/2, 1, 2 | WCP-0786..0792 | wcproducts.com/products/wcp-0786 (+ store product list) | **wrong**: had 3/8, 3/4, 1-1/2 (not sold) and lacked 1/32, 1/16. With 1/32 the "odd 0.19" gap now fits (1/8 + 1/32 + 1/32) |
| 8 mm SplineXS spacer (5/8 in OD) | 1/16, 1/8, 1/4 | WCP-1403, 1404, 1405 | wcproducts.com/products/wcp-1405 | not listed before; 3/16 = 1/8 + 1/16 |
| #10 round spacer (0.196 in ID, 3/8 in OD, aluminium) | 1/8, 1/4, 3/8, 7/16, 1/2, 5/8, 3/4, 1, 1-1/8, 1-1/4, 1-3/8, 1-1/2, 1-3/4, 1-7/8, 2, 2-1/4, 2-1/2, 2-3/4, 3 | WCP-0307 .. 0209 (1 in: WCP-0204) | wcproducts.com/products/aluminum-spacers | not listed before |
| #10-32 threaded standoff | 3/8 hex: 2, 3, 4, 5, 6, 7, 8; 1/2 OD: 2-1/2, 3-1/2, 4, 4-1/2 | WCP-0230, 0312..0317; 0599, 0575, 0506, 0573 | wcproducts.com/products/aluminum-standoffs | **wrong**: the plan's "three 1 in standoffs" don't exist at WCP. The 1 in belt gap takes a 1 in round spacer (WCP-0204) on a through bolt + Nylock, which is FRCShaper's "Bolt + spacer + Nylock" line |

Also on WCP: X44 / X60 aluminium motor spacers 1/4, 1/2 in (WCP-2082/2083, 1465/1462).
- **FS import of library parts by code?** Possible by std's instantiator (research); not tested.

**Add every surprise as a bench case** (one case per mistake found): a
plate pair in `test_bench.fs` that reproduces it, with the expected stack on its CX line.

## Timed rebuild of the intake (2026-12-04, Assembly "Intake Rebuild" in AI Design)

Phase 1 (FeatureScript) reached its checkpoint; Phase 2
stopped at step 5 under the run rules (the step's card did not appear after two picks, and the
remaining steps could not fit in 150 calls / 20 min). API counter 1,256 / 2,500 before and after.

| # | Step | Budget | Calls | Min | Result |
|---|---|---|---|---|---|
| 0 | setup (counter, server, helper, `cx.k`) | 6 / 1 | 6 | 1 | ok |
| 1 | commit FS, CX line | 8 / 1 | 9 | 2 | ok (the toolbar Commit click did not commit; editor `ctrl+s` did) |
| 2 | new assembly, PS 4 whole, Fix | 12 / 2 | 12 | 1.5 | ok, 14 instances, all fixed |
| 3 | 4 x MK5n | 30 / 3 | 39 | 6 | back two by swerve card; front two by fallback (copy, origin connector, Fastened, rotate) |
| 4 | `shift+A` | 20 / 2 | 22 + 23 | 1.5 + 3.5 | 2 bearings, shaft, 3 belt-gap bolts, 8 rivets; one stack failed; **no X44 in the plan**: X44 by `A` search on the pilot edge (+23 calls) |
| 5 | 30T on the left bearing face | 10 / 1 | 13 | 1.5 | stopped: no card while Isolate was on; it appeared after Isolate closed |
| 6-9 | 16T, belt, end spacer, checks | 44 / 5 | - | - | not run |
| | **Phase 2** | **130 / 15** | **~132** | **14.5** | steps 0-4 done |

Checks at the stop: CX `bolt_lines=13/13 clashes=0`, gaps all stock, belt planes 5.8438 / 5.8438;
`shift+L` 2 warnings (1 loose bolt, 1 loose nut), "Not finished" (counts placed parts); interference
(standard content on) 83 rows: real = PLA belt-gap spacer through the intake X44 (x2), button-head
bolt in the motor plate; the rest nominal (threads, shaft end screws, hex shaft in the printed hubs)
or inside the MK5n (Kraken X44/X60 steer and drive motors, turret, frame bolts).

New rows for the map:

| Task | Tool and trigger | Result | Traps | Tested |
|---|---|---|---|---|
| Motor the auto-assembler leaves out | Select the pilot edge (`cx.measure()` reads 0.770), `A`, "kraken x44", Enter | Kraken X44, mated on the pilot, body on the far side from the picked face | The plan skipped the X44 with no note; the per-click card (pilot + bolt hole) again absent. Check that the selection is the pilot, not a bolt hole (a click on a selected edge deselects it) | **yes** |
| Swerve module at a raised-front corner | none: the card is silent on stub + side rail (bench case 17). Copy a placed module (select row, ctrl+c, click canvas, ctrl+v: in the tree paste does nothing), "Add mate connector to instance origin", Fastened to the frame's corner connector, rotate 90 deg a click until inside | Module in place, 1 mate | The card picked Side A at back-left; team convention is B there (Assembly 1). `Escape` does not clear a tree selection: use the menu's "Clear selection" | yes |
| Any FRCShaper card | | | **No card appears while Isolate is on**; it appears once Isolate is closed. Hide parts instead | **yes** |
| Belt-gap bolts | `shift+A`, Options Between plates = Spacers | bolt + 1 in PLA spacer + Nylock (nuts present this time) | A countersunk hole in the row breaks it (bench case 15) | yes |

## FRCShaper bugs to report

Each with the fewest steps found to show it (v0.321.2, 2026-12-04).

1. **Auto-assembler: countersunk hole in a spacer row.** Two 1/4 in plates 1 in apart, three #10
   (0.201 in) holes through both, one countersunk 82 deg on one plate's outer face. Fix both,
   `shift+A`, Options Between plates = Spacers, Assemble. Error "The 0.196" ID Custom PLA Spacer came
   out the wrong way round"; the run stops part-way: `shift+L` shows a loose #10-32 x 1-3/4 in button
   head (a Replicate copy, in the countersunk hole) and a loose Nylock; interference shows the spacer
   outside the gap. Expected: a flat head in the countersunk hole, the spacer in the gap.
2. **Auto-assembler: Kraken X44 left out with no note.** Plate A with an X44 pattern (0.77 in pilot,
   4 x 0.201 in on 1.375 in), plate B 1 in away on A's other side with a 0.75 in clearance hole on
   the motor axis; nothing on A's free face. Fix, `shift+A`: the plan has no Motors row and none of
   the notes mentions the motor. Expected: Motors row (Flip) or a note why not.
3. **Per-click motor card never appears.** Same plate A: click the pilot edge (measure 0.770), then
   shift-click a bolt-circle hole edge: no card. (Also in the bench.)
4. **Cards silent while Isolate is on.** Isolate one bearing, click its face: no card; close Isolate
   with the face still selected: the "Add motion part" card appears.
5. **Swerve card silent on a corner with a short front rail.** Side rail + a 2 in stub rail at the
   corner (rails not joined, SDS hole pattern), optionally a beam above the stub: no card. A plain
   corner gets the card.
6. **Swerve card Side pill vs SDS convention.** At the back-left corner the card chose Side A; the
   next corner showed the last value (B). Worth asking how it picks A/B.
7. **Kraken X44 mated 30 deg off its bolts.** In Intake Rebuild, FRCShaper mated the X44 (Fastened
   14, "X44 Mounting Mate") to an unnamed connector on the motor plate with no turn. The plate's
   bolts sit at 0/90/180/270 deg, the X44's 11 face holes are 30 deg apart with none on its local +x,
   so every bolt missed a hole. We fixed it with a 30 deg offset on the mate (2026-12-05). Someone
   else saw it too ("30° off", CD thread, `docs/research/research-frcshaper.md` row 11-15,
   unanswered). Expected: the motor turned so its holes meet the plate's bolts, or a warning.
8. Known from the bench, seen again: "Not finished" keeps counting parts already placed; the check's
   Redo on a loose bolt makes duplicates (not used this run).
9. **No belt card for pulleys made by FRCDesign's Robot pulley generator in our Part Studio**
   (Phase B part 3, 2026-12-06; may be by design). Part Studio 6 of "Cortex Concept Spike C0" (the
   detailed intake: a 16T and a 30T HTD from Robot pulley v1.1.1, 2.6207 in apart, same plane)
   inserted whole into Assembly 3, all fixed, everything but the two pulleys hidden; click the 16T,
   shift-click the 30T in the canvas: no card (Onshape shows "Parallel dist 0.563 in"). In Intake
   Rebuild, library pulleys inserted from FRCDesignLib got "50T belt, 16T to 30T". Expected: the same
   card, or a note that it only knows inserted library pulleys. Until then the belt is a
   `cortex/calc` number on the `CX` line and not modelled.
   **Worked around (Phase C part 0):** `cxBelt` (`belts.fs`) models the belt from code with FRCDesign's
   Robot belt, so the card isn't needed for our generated pulleys.

### Reported: issue 290 (2026-12-06), answered and closed

Sent as six items with a repro document ("Bug 1" ... "Bug 6" assemblies,
`cad.onshape.com/documents/72f68162e08af369cf05fefa`), synced to
[Degomboless/FRCShaper#290](https://github.com/Degomboless/FRCShaper/issues/290). Fixes in their PR 292,
released as **0.329.1**. **Not out yet (2026-12-07)**; the maintainer checked the fixes only on the doc's
geometry offline, not in Onshape. The code is closed source: issues are the only way to contribute.

| Ours | Theirs | Decision | Status |
|---|---|---|---|
| 1 (countersunk hole in a spacer row; bench 15) | Bug 1 | **Fixed**: a #10 countersink was recognised only at exactly 0.411 in; now any 0.39-0.43 in (a range per imperial size). Our 0.400 hole gets a flat head. Our 0.421 (`intake_low_shooter.fs`) is in range | re-test in 0.329.1 |
| (bench 20: 1-3/4 in on a 1.5 in grip + Nylock, half a thread past) | Concern 2 | **By design**: their bolt reaches just past the Nylock. Ours (`cxFasteners`) keeps 2 threads margin (1-7/8 in); bolts we place are ours, so nothing changes | closed |
| 8 (Redo on a loose bolt makes duplicates) | Bug 3 | **Fixed**: the check couldn't see hidden parts, so hidden Nylocks read as missing and Redo added a second nut. A hidden nut on the bolt's line now counts. **Open on their side**: why the Nylocks were hidden after the stopped `shift+A`; they want the clicks if we see it again | re-test; report repro if it recurs |
| 5 (swerve card silent on side rail + 2 in stub; bench 17) | Concern 4 | **By design**: a 1x2x2 in stub is too short to count as a tube, and the module's bolt holes sit 2-6 in out from the corner, so there is nothing on the stub to bolt to. Our route stays: copy a module + Fastened to the corner connector | closed |
| 7 (X44 mated 30 deg off its bolts) | Concern 5 | **Fixed**: a motor clicked onto a plate now turns so every other hole on the plate's circle lands on a motor hole (keeps the wire tab clear); the preview shows the turn. `cxMotor` already does this for motors we place | re-test in 0.329.1 |
| (new) two 1.5 in plates read as "tubes side by side (an elevator's stages)", nothing placed | Bug 6 | **Fixed**: any gap >= 1/4 in was taken as a tube's hollow; now it needs a thin wall on both sides. Their offline run puts 5 bolts on the doc | re-test in 0.329.1 |

Not in issue 290, still unreported: 2 (X44 left out of the plan with no note), 3 (no per-click motor card),
4 (cards silent under Isolate), 6 (Side A/B pill), 9 (no belt card on generated pulleys).

**When 0.329.1 is out:** open the repro doc, run each assembly tab as in the issue (click empty canvas
first, ctrl+z between tests), then bench cases 15 and 18, and reply on the issue with what still looks off.

### Beta 8 release notes (read 2026-12-08, not yet tested)

Beta 8 is out on Chrome and Firefox. Its version number isn't in the notes: check that the installed
one is 0.329.1 or later before re-testing. How it lines up with our list:

| Ours | Beta 8 note | To do |
|---|---|---|
| 1 (countersunk hole in a spacer row; bench 15) | "Fixed autoassembler countersunk bolts" | re-test bench 15 and the repro doc's Bug 1 |
| 8 (Redo makes a second Nylock) | "Redo no longer adds a second nut when nuts are hidden" | re-test; if Nylocks end up hidden after a stopped `shift+A` again, send the clicks (still open on their side) |
| Bug 6 (two 1.5 in plates read as tubes) | probably "Some plates on tubes that were left out of autoassembly are no longer left out" | re-test the repro doc's Bug 6 |
| 7 (X44 30 deg off its bolts) | not in the notes (issue 290 says fixed) | re-test; our motors are placed by `cxMotor` anyway |
| 2, 3, 4, 6, 9 | nothing | still unreported; 9 is worked around by `cxBelt` |

New in Beta 8 that touches our flow:
- **Bolt + spacer into a tapped hole; spacers can end at a tapped hole; custom spacers for odd gaps.**
  May cover joints we now hand to `cxFasteners`. Not a reason to move them: our bolts keep their
  2-thread margin and their `CX fastener` lines. Worth a bench case if a tapped-hole joint comes up.
- **Flip a bearing flange to the other side of a plate.** Our bearings come from the placer, so only
  for bearings FRCShaper places.
- **Auto organize within Part Studios** and folder-sorting rules: check that it is off, or that it
  leaves the feature list `cx.push`/`cx.run` rely on alone, before using it in our studios.
- **No cards or auto-assembler prompts in view-only documents or old versions.** A pinned library
  version or a shared view-only doc gets no cards; work in a workspace.
- **Clicking a tube face no longer plans the whole assembly; planning that gets slow stops in the
  background; Origin Cube runs in the background.** Should help with the hidden-window time-outs
  (`docs/playbook.md`); Chrome still has to be in front for screenshots.
- Trackpad gestures (off by default), leaderboards (private by default), WakaTime/Hackatime import,
  dashboard and guide changes: nothing for us.

## Placer decision (bench test, 2026-12-05)

Test: `featurescript/placer_test.fs` = Feature Studio 7 in "AI Design", used in Part Studio 5
(`e/39b7b9f72959e44d788394eb`; the rename to "Placer Test" did not take). It builds the intake's
left side plate (numbers copied from `intake_low_shooter.fs`, not imported) and calls FRCDesign's
generators at connectors on the roller axis. API counter **1,256 / 2,500 before and after**.

Imports, from the wrappers in "Alex's FeatureScripts" (Robot pulley sits in its "Belts" folder),
each **namespaced** because they bring three std versions (2960, 2615, 2384); namespacing compiled
with our std 3132, and our std's queries and lengths pass their preconditions:
- Robot shaft v3.0.1 `00dd11dabe44da2db458f898/48772b4e7edf451f48ee2031/b1351a2be9415e873eb0b5a8` @ `6fde858300af0c352e3c04f4`
- Robot spacer v0.4.0 `00dd11dabe44da2db458f898/7a9ea83c213dbac23f1b3651/18825381b1e4a193b5448a79` @ `15d0ef12158c58ca43e46a89`
- Robot pulley v1.1.1 `00dd11dabe44da2db458f898/7a861538f7c1a0fb91068b76/6ee1babe7f56dc1439271f45` @ `ec2d8e8f66f35503a8487821`

The published inputs differ from the cached snapshot (spacer: `endBound` is
`SMExtrudeBoundingType`, no `fit`; pulley: `locations`, `beltType` `BeltType.HTD` +
`htdBeltWidth` `HtdBeltWidth._9_MM`, no `pulleyKind`). Read the published UI file, not the cache.

**Route A (generators), result:**

```
CX placer A spacer_1/4 y=6.125..6.375 axis_off=0 expect=6.125..6.375 err=0
CX placer A pulley_30T y=5.9203..6.3297 axis_off=0 expect=5.5625..6.125 err=0.3578
CX placer A spacer_1/8 y=-6.375..-6.25 axis_off=0 expect=-6.375..-6.25 err=0
CX placer A shaft y=4.75..6.75 axis_off=0 expect=4.75..6.75 err=0
CX placer summary bodies=5 placed=4 worst_err_in=0 collisions=0 []
```

- Spacers and shaft: exact (0.0000 in) at the computed offsets, coaxial; 0 API calls.
- Names (Parts list): "0.25 in. Hex Spacer", "0.125 in. Hex Spacer", "30T HTD Pulley",
  "2 in. Rounded Hex Shaft". Sensible. No part number, vendor or description: the generators set
  only name, material (spacer: Onyx, printed) and appearance. Our feature owns the bodies, so it
  can `setProperty` the WCP part number after each call. A feature can't read properties back:
  `getProperty` fails with "Cannot get properties during feature regeneration"; read them in the
  Parts list or the Properties dialog.
- **The pulley is not the COTS part**: Robot pulley makes a printable, flangeless 30T, 0.409 in
  wide, **centred** on its connector (WCP-0565 is 0.5625 in and sits face-down on the spacer). It
  overlapped the 1/4 in spacer by 0.2 in. A centre offset is easy; the wrong part is not.
- evCollision with the plate: none, not even the spacer's face contact at y 6.375 (abutting faces
  are not reported).
- Rebuild time: about **3.0 s** for Routes A and B together, from ticking Route B to the parts
  appearing (timed in the page, the first run with the imports fetched).

**Route B (instantiator): passes.** Imports made with the Feature Studio's import dialog
("Other documents", paste the version URL): it accepts a pinned version URL and writes the
microversion. Both landed exactly at the team's pins (`docs/pins.md`):
- `Bearing::import(path : "836cd26e60025118646fa104/012dfd9839386d9ff4af51d2/9fe8615fbcd734feb310f8f1", version : "0eacb182c42f76b9e916c0f1")`
- `X44::import(path : "15710549e439233462c28b22/d30a4e26d86f871b72651e91/a34a21b2bfa0e199c0b98c91", version : "6adf3538bca1b04a38578014")`

```
CX placer B bearing bodies=1 all=2
CX placer B bearing y=6.375..6.6875 axis_off=0 expect=6.375..6.6875 err=0
CX placer B bearing cyl r=0.5625 axis_y=1 off=0
CX placer B x44 bodies=1 all=13
CX placer B x44 y=2.1875..6.5958
CX placer B x44 cyl r=0.375 axis_y=1 off=0          (the pilot, on the motor axis)
CX placer summary bodies=7 placed=6 worst_err_in=0 collisions=8 [ABUT_NO_CLASS x 8]
```
- Placed by `toWorld(coordSystem(...))` from the catalog's part frames: the bearing's flange on the
  plate's outboard face, the X44's face on "MC X44 face" (y 5.125) with its shaft through the side
  plate's 0.75 in hole. Contact with the plate: abutting faces only, no interference.
- **Properties carry over in full** (Properties dialog): bearing "1/2" Hex Bore Bearing (1.125" OD,
  0.313" WD, Shielded, Flanged)", part number **WCP-0783**, vendor West Coast Products, description
  "FR8ZZ-HexHD", material Alloy Steel; X44 "Kraken X44 Brushless Motor", **WCP-0941**, West Coast
  Products, mass 0.75 lb. The part numbers match our catalog.
- The X44 brings its 12 library mate connectors with it (13 bodies, 1 solid).
- **Configuration syntax** (Onshape's imports doc): key = the input's FeatureScript ID, list value
  = `<NS>::<ID>_conf.<option id>`, e.g. `Bearing::List_RoqEXBA4BSMIR1_conf._0_375__ID_x_1_125__OD_x_0_375__WD`
  (the option id, mislabelled as in the catalog note, gives the 1/2 in hex 0.313 in bearing);
  checkboxes are booleans (`"Simplified_Model" : true`). `List_x` without `_conf`, or the input's
  label, is "not found".
- What is lost: these are derived copies in our Part Studio, not library instances, so FRCShaper
  won't recognise them, and an assembly gets them inside our Part Studio's instance (rigid; fine
  for parts that never move).

**Verdict: A + B: bearings and motors by code too.** The placer is one feature per subsystem:
- shafts and hex spacers by Robot shaft / Robot spacer, at the stack-up offsets, then
  `setProperty` of the WCP part number;
- COTS with a library Part Studio (tested: bearing, X44; next: WCP pulleys and gears, if
  FRCDesignLib has them as configured Part Studios) by the instantiator at the team's pinned
  versions, with their part numbers;
- not Robot pulley (it makes a printable pulley): pulleys come in by Route B.
FRCShaper stays for what moves (mates between subsystems) and for belts.

**Option 4, our own Onshape app as the insertion half** (FRCDesign's declaration format:
`declarePart` connectors with the `frcAutoAssembly` attribute). It is metered REST: only public
App Store apps are exempt, and the team allocation of 2,500 is unused. Estimate from Onshape's API
docs, no calls made: 1-2 calls per run to read the declarations (the Part Studio's mate
connectors and attributes), then for each part 1 call to insert the instance
(`POST /assemblies/.../instances`) and 1 to add its Fastened mate (`POST /assemblies/.../features`),
plus 1 call to read back the new instance ids per batch. That is **about 2-3 calls per
placement**, so 50-70 for a 25-part subsystem: about 40 subsystem runs on the team's 2,500.

## Fastener decision (bench test, 2026-12-05)

Test: `featurescript/fastener_test.fs` = Feature Studio 8 in "AI Design", used in Part Studio
"Fastener Test" (`e/78ef09a75fd062d1a4f1ee1c`). It builds the intake's motor plate and left side
plate (numbers copied from `intake_low_shooter.fs`, not imported), the three 1 in belt-gap spacers,
and places every fastener for their holes: 4 X44 face bolts, and for each standoff a through bolt
and a Nylock (the countersunk one a flat head). API counter **1,256 / 2,500 before and after**.

**Route A (FRCDesignLib's fastener Part Studios, instantiator): passes**, with one property gap.
- Source: FRCDesignLib's **"Fasteners"** document, V124 (pins in `docs/pins.md`): the generated
  **Screw** and **Nut** Part Studios (one configured feature each: vendor, size, head, finish,
  length; size, type). The configuration and option ids are FRCDesign's own names (`vendor`,
  `WCP`, `NO_10_32`, `BUTTON`, `IN_1_875`), so a wrong one is a compile error that names it.
  FRCShaper's bolts come from "FRCDesignLib Test Library" (a test branch): not used.
- Two instantiators: nuts and the X44 first (their sizes are measured: Nylock 0.2344 in high, X44
  holes 0.25 in deep), then the screws with lengths from the grip.

```
CX fastener x44 face_holes_found=15 [0deg hole_off=0 depth=0.25] [90deg ...=0.25] [180deg ...] [270deg ...]
CX fastener grip standoff=1.5 nylock_h=0.2344 need=1.7969 button=1.875 flat=2 | x44 face: plate=0.25 hole_depth=0.25 button=0.375 engage=0.125 (4 threads)
CX fastener standoff1_button L=1.875 axis_off=0 tip_err=0 head_above_seat=0.102 head_d=0.375 showing_threads=4.5 LEN_OK clash=[] nominal=[ nut1 ]
CX fastener standoff2_flat L=2 axis_off=0 tip_err=0 head_above_seat=0 head_d=0.411 showing_threads=8.5 LEN_OK clash=[] nominal=[ nut2 ]
CX fastener x44_1_button L=0.375 axis_off=0 tip_err=0 engage=0.125 bottom_clear=0.125 LEN_OK clash=[] nominal=[ x44 ]   (x 4)
CX fastener nut1 h=0.2344 axis_off=0 face_err=0 y=4.8906..5.125 clash=[] nominal=[ standoff1_button ]   (x 3)
CX fastener summary holes=7/7 fasteners=10 worst_err_in=0 lengths_ok=7/7 clashes=0 outboard_y=7.125 (MK5n at 6.75)
```

| Check | Result |
|---|---|
| Every hole gets the right fastener | **7/7**: button heads in the plain holes, the flat head in the countersunk one (counted from the geometry: one screw coaxial per hole) |
| Landed within 0.001 in | **0.0000 in** worst: axis offset, shank tip (length + seat) and nut face, all exact |
| Lengths stock and fit the grip | **7/7**. Standoffs: grip 1/4 + 1 + 1/4 in + Nylock 0.2344 + 2 threads = 1.797 in, so **1-7/8 in** button head (WCP) with 4.5 threads showing, **2 in** flat head (8.5). X44 face: **3/8 in** button head, 1/8 in (4 threads) into the X44's 0.25 in holes, 1/8 in short of the bottom; 1/2 in would bottom |
| Properties carry over (Properties dialog) | Button heads: "#10-32 x 3/8 in Button Head Screw" **WCP-0252**, "#10-32 x 1-7/8 in Button Head Screw" **WCP-2240**, vendor WCP, steel, WCP link as description. Nylock: "#10-32 Nylock Nut" **90631A411**, McMaster-Carr. **Flat head: part number "null"** (McMaster, black and zinc plated, 2 in) and description `mcmaster.com/null/`: a gap in FRCDesignLib V124 |
| Clashes | **0** after the countersink fix; contacts left are nominal (thread in its own nut, thread in the X44's tapped hole) |
| API calls | **0** (1,256 before and after) |

What the test found (each is a case in `test_bench.fs`, 18-20):
- **The X44's face has 11 holes, not 12**: 30 deg apart on the 1.375 in circle, none on its local
  +x. Placed as the placer test placed it, the intake's 0 deg bolt had nothing to go into (off by
  0.0777 in). Turned 30 deg about its axis, all four land. The placer must choose the motor's turn
  from its holes, and check it (`x44 face_holes ... hole_off=0`).
- **The intake's countersink (0.40 in) is too small** for FRCDesignLib's #10 82 deg flat head
  (0.411 in, the theoretical sharp diameter ANSI gives): the head overlapped the motor plate.
  0.421 in clears it. `intake_low_shooter.fs` now has 0.421 and turns "MC X44 face" 30 deg
  (Part Studio 4: `x44_turn_deg 30 csk_d_in 0.421 bolt_lines 13/13 clashes 0`, 2026-12-05).
  The Intake Rebuild assembly didn't follow: FRCShaper had fastened the X44's Mounting Mate to an
  unnamed connector on the motor plate (Fastened 14), not to "MC X44 face". That mate now has a
  30 deg rotation about Z, and all four bolt positions show an X44 hole. Mate motors to the named
  connector so the code's turn carries through.
- **Swap done (2026-12-05)**: Intake Rebuild now takes Part Studio 4's X44, 3 WCP-0204 spacers,
  2 x 1-7/8 in button heads, the 2 in flat head, 4 x 3/8 in face bolts and 3 Nylocks. They were
  inserted from the Insert dialog (a click places each at its Part Studio position) and Fixed. The
  dialog rows answer a JS click: a script that clicks each row inserted all 14, checking
  "Inserted" each time. FRCShaper's X44, bolts, Nylocks, PLA spacers and its fastener Replicate 2
  were deleted, and their mates went with them (20 mates down to 13: rollers, bearing, shaft,
  rivets, shaft-end screw). No mate errors. In the tree, ctrl+click opens the context menu
  instead of adding to the selection: use shift+click ranges.
- **Interference after the swap** (all 41 instances, not top level only): 80 pairs.
  - 64 are inside the MK5n modules (their own motors, screws, turret). None involves an intake part,
    so the flat head's nut and shank at y 7.125 clear the module.
  - The other 16 are our hardware: each thread in its own Nylock or the X44's tapped holes, heads,
    nuts and spacer ends on the plates, and two bolts in their spacer bores (flat head in
    spacer 2, 1-7/8 in in spacer 3).
  - Onshape's assembly check lists faces that touch. Part Studio 4's `evCollision` check (ABUT
    excluded) counts 0 clashes for the same parts, so read the assembly list against it.
- **WCP sells no #10-32 flat head**: vendor WCP + head FLAT fails ("Invalid enum option"); the flat
  head is McMaster's.
- **FRCShaper's standoff bolt is short**: it chose #10-32 x 1-3/4 in for the same stack (Intake
  Rebuild), 0.016 in (half a thread) past the Nylock. Ours is 1-7/8 in.
- The flat head's 2 in shank and its Nylock stick out on the side plate's outboard face to y 7.125
  (nut to 6.86); the MK5n starts at |y| 6.75 somewhere along the side. At this standoff (x 10.6,
  z 4.2) the Intake Rebuild's top view shows the front-left module's edge about 0.7 in further out
  (read off the screen, 2026-12-05). Interference after the swap confirms it clears (no intake
  part against the MK5n).
- Our feature **can set properties on instantiated parts** (it owns the derived bodies): it wrote a
  marked placeholder ("TBD: McMaster #10-32 x 2 in flat head (FRCDesignLib has none)") into the flat
  head's part number, shown in the Properties dialog. It can't tell whether the library had one
  (`getProperty` is refused during regeneration), so a fill is per configuration, by hand.
- Standoffs: WCP-0204 round spacers have no FRCDesignLib Part Studio found here; the test makes them
  as our own bodies with WCP's name, part number and vendor.

**Route B (Onshape Standard content): no route from a feature.** The Feature Studio's import dialog
offers only "Current document" and "Other documents" (no Standard content tab), and a search of
public documents for "Standard Content" lists only users' own documents and copies, not Onshape's
library. Standard content is inserted in assemblies only (`research-onshape-builtins.md` section 6).
Nothing to place, so nothing to measure.

**Verdict: fasteners by code, Route A.** For every hole our FeatureScript makes, the same feature
places the bolt, nut and spacer from FRCDesignLib's Fasteners document at V124, with lengths from
the grip and the checks above on `CX fastener` lines. FRCShaper is not needed for them (it stays for
belts and what moves). Fill the flat head's part number in our code once a person has looked it up.

**The shared placer (2026-12-05): `featurescript/fasteners.fs`, Feature Studio "Fasteners".** A
feature imports it and calls `Fasteners::cxFasteners(context, id, joints, targets)` once. A joint is
the seat point on the hole's axis, the axis (head into the stack), the head (button or flat), the
grip, and for a motor face the tapped body. It places the Nylocks, measures them and any tapped
hole (a ray down the axis; no hole on the axis, no bolt), picks stock lengths, places the screws,
and prints `CX fastener <joint> ...` plus a `summary ... PASS|FAIL` line. First user, the intake
(Part Studio 4), which now places its X44 (turned 30 deg) and the WCP-0204 spacers too:
`CX fastener summary joints=7 placed=7 lengths_ok=7/7 worst_err_in=0 clashes=0 PASS`; standoffs
1-7/8 in button (4.5 threads showing), the countersunk one 2 in flat (8.5), X44 face 3/8 in button
(engage 0.125, 0.125 short of the bottom). `CX intake hardware ... hw_clash=[] reach_y_in=7.125`.

**The shared motor placer (2026-12-05): `featurescript/motors.fs`, Feature Studio "Motors".**
`Motors::cxMotor` places an X44 or X60 (pinned) with its face on the plate and turns it about its
axis until a face hole is behind every bolt, trying each turn that puts a hole on the first bolt
and keeping the smallest; it reports `NO_FIT` if none does. Bench ("Cortex motor test", Part Studio
"Motor Test"), bolts at 0/90/180/270 deg: `x44 face_holes=14 turn_deg=30 bolts_on_holes=4/4 OK`,
`x60 face_holes=13 turn_deg=-30 bolts_on_holes=4/4 OK`. The X60's face is the X44's layout on a
2.0 in circle: 11 holes, 30 deg apart, none on its local +x (the extra "holes" found are other
thread-sized cylinders inside 0.76 in, not on either bolt circle). The intake now places its X44
this way (`CX motor intake X44 ... 4/4 OK`).

**Swappable motor mounts (2026-12-05).** `motorPlateHoles(origin, axis, xRef, ["X44", "X60"])` gives
a plate one 0.77 in pilot plus both bolt sets: the X44's at 0/90/180/270 deg on 1.375 in, the X60's
at 45/135/225/315 deg on 2.0 in. `motorBolts(..., kind)` gives the fitted motor's bolts, and
`cxMotor` turns it onto them. Bench (Part Studio "Motor Test", two 3.5 in plates cut for both): X44
`turn_deg=30 4/4 OK housing_r_in=0.9739`, X60 `turn_deg=15 4/4 OK housing_r_in=1.3479`,
`min_web_in=0.202` (pilot to the X44 holes), no motor-plate clash, `fit=2/2`. A design that wants
the swap clears its other parts by the X60's 1.35 in, not the X44's. The intake keeps X44-only
holes: its countersunk standoff is 1.05 in from the motor axis, inside the X60's housing.
