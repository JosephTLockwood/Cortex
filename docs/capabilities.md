# Which tool does each job

**Rule: never hand-mate with offsets when a row below says a one-shot tool does it.** Hand mates are for the rows
marked "none" only, and then onto a named mate connector picked from the tree.

Tested: **yes** = done on the test bench (`featurescript/test_bench.fs`; cases 0-20 built by hand in "AI Design"'s Test Bench assembly) and checked; **no** = from the
docs only; **part** = some of it tested. FRCShaper's full catalogue: `docs/research/research-frcshaper.md`.

## The map, by task

| Task | Tool and trigger | Result | Traps | Tested |
|---|---|---|---|---|
| Fill a whole assembly of plates in one go | FRCShaper `shift+A` (no selection), or the Assembly check's "Auto-assemble". Plan card: untick rows, **Flip** per motor, Options (Between plates: Spacers / Standoffs / Nothing). Enter or Assemble | Bearings (one seed + Replicate), hex shafts cut to gap + 1/4 in with #10-32 end screws, motors, bolts with spacers, rivets; folders by kind | **Fix** the frame and plates first. The plan re-lists rivets and bolts it already placed: untick them on a second run. Skips anything that would collide: a motor it leaves out goes in by `A` search. Never adds stub rollers | **yes** |
| Bearing in a hole | Click the 1.125 in (1/2 hex) or 0.875 in (3/8 hex) hole edge on the face the flange goes on | Flanged bearing, flange on that face; two #10 holes beside it add a retainer | Our features place their own bearings (`docs/pins.md`): only for holes the code didn't fill | yes |
| Shaft through two bearings | Click the **bore** of each bearing on one axis (hide the near plate: hidden parts' bores stay clickable) | "1/2 Hex shaft between 2 edges", Past bearings pill (Flush .. 2 in), end screws | Clicking the flange's outer edge gives only "2 x hex spacer": zoom and click inside the bore (`cx.measure()` reads 0.541 for a bore, 1.225 for a flange) | **yes** |
| Gear / pulley / sprocket on a shaft | Click a **bearing face or hex spacer face** on the shaft (not the shaft body): "Add motion part (1/2 in hex)". `shift+left/right` moves between pills, `left/right` changes one: Kind, Teeth (read the card: steps are uneven), Style, Offset (**Spacers On** fills it with hex spacers) | Part + spacers, Fastened; gears turned into mesh with any gear they touch | The card remembers the last Kind/Teeth/Offset. Clicking the shaft body gives no card | **yes** |
| Pinion on a motor | Click the motor's **spline shaft** | "Add motion part: Pinion pulley 16T 9 mm, Offset 0" | Moving the pulley later leaves its spacers behind: delete them | **yes** |
| Belt between two pulleys | Our generated pulleys: `cxBelt` (`belts.fs`). Library pulleys: select both **in the canvas** (first, then shift-click) | "50T belt, 16T to 30T": nearest tooth count, warns if > 0.010 in off | No card for pulleys made by Robot pulley in our Part Studio; selecting in the tree gives no card | **yes** |
| Chain between two sprockets | Select two sprockets of one chain size | Even link count, warns if > 0.020 in off | | no |
| Kraken on a plate | Our features: `cxMotor` (`motors.fs`), which turns it so a face hole sits behind every bolt. FRCShaper: `shift+A` plan's Motors row (**Flip** puts the body outboard), or select the pilot edge (0.770), `A`, "kraken x44", Enter | Motor + 4 button-head bolts, mated | Mate motors to our named connector ("MC ... face") so the code's turn carries through | **part** |
| Kraken + planetary | Motors on a 2 in circle get "<motor> + planetary": Gearbox (MAXPlanetary, PlanetaryX), stage ratios | Gearbox on the plate, motor on the gearbox | | no |
| Fill a hex shaft gap with stock spacers | Size the gap to stock in the FeatureScript (`fillGap`); in an assembly, two edges on one shaft: "Fill the gap with hex spacers"; bare shaft: "Fill the shaft" | Stock WCP spacers | Only along a shaft that exists | FS: **yes** |
| Bolts for our holes | `cxFasteners` (`fasteners.fs`), called by the feature that makes the hole ("Fastener decision" below) | Bolt, Nylock, spacer, lengths from the grip, `CX fastener` lines | FRCShaper's bolts end half a thread past the Nylock; ours keep 2 threads | **yes** |
| Rivets, plate on 2x1 tube | `shift+A` (plates lying on a tube), or the plate hole then the inside edge of the tube wall | 3/16 in blind rivets, grip from the stack | | **yes** |
| Dead-axle stub roller | Two #10 holes on one axis >= 4.5 in apart, card line "Stub roller: 2 hubs + 3 in tube" (key 3) | WCP hubs + 1.25 in round tube, concentric | Never placed by `shift+A` | **yes** |
| Powered roller tube (2 in) | none in FRCShaper: the tube (and hubs) in the FeatureScript with a named mate connector, Fastened to the plate's connector, no offset | | | yes |
| Swerve modules | Insert the frame sub-assembly (the Cortex Library's "Frame Assembly": frame + four MK5n). New frame: FRCShaper's swerve card (click the two corner rails, **stopping short of the corner**, holes matching the module) | Swerve card: maker, type (**SDS MK5n**), side A/B | Pick side B at back-left (team convention). Silent when the rails meet, or on a 2 in stub rail: copy a placed module, "Add mate connector to instance origin", Fastened to the frame's corner connector, rotate 90 deg a click until inside | **yes** |
| Elevator bearing block | `A` part search "bearing block": WCP, REV, TTB, SDS | Inserted at the cursor; **mated only if a circular edge was selected first** | Otherwise unmated: Fastened to a named connector | part |
| Any library part | `A` (nothing selected), type "1/2 hex bearing", "10-32 x 1.5" | Library part at the cursor | Unmated unless an edge is selected | no |
| Several identical parts | Onshape **Replicate** (seed + one mate onto every matching hole); FRCShaper "Add selected edges to Replicate"; Linear/Circular pattern (direction can be a mate connector) | | Replicate copies can't change length on their own | yes |
| Mate to a FeatureScript part | Part-owned connector made by `opMateConnector` (owner = the part): expand the part in the tree | Listed as "Mate connector" (our name is **not** shown), pickable into a Fastened mate | Give each part few connectors, or several look alike | **yes** |
| Mate to a library part with no connector | Right-click the instance, "Add mate connector to instance origin" | Explicit connector at its origin, pickable in the tree | Offset follows the **first** connector's Z | yes |
| Moving joints (arm, wrist, elevator, turret) | none: one Revolute / Slider mate per joint, between named connectors picked from the tree. FRCShaper only adds turning mates for gear trains ("Make the gears turn", experimental) | | | no |
| Check the whole assembly | FRCShaper `shift+L`: broken mates, loose bolts, parts in twice, gears out of mesh, belts off, misaligned holes, not finished | Text in the shadow DOM (`cx.shaper()`) | "Not finished" keeps counting parts already placed: read the notes, not the summary | yes |
| Exact clash check without mates | FeatureScript: instantiate the library Part Studio (`newInstantiator`), then `evCollision` | Derived copies in our Part Studio | Copies are not library instances (FRCShaper won't recognise them) | yes |
| Nest plates for the laser | FRCShaper **Nest on sheets**: in a Part Studio, `shift+M` (or click flat parts of one thickness), pick the sheet and spacing, Enter applies, Esc closes | The layout is applied in the Part Studio (it seems to move the parts); export the sheet with Onshape's DXF export | Only offered in a Part Studio with **under 10 features and no Origin Cube**. So: a **"Cut" Part Studio that Derives the plates**, one per thickness and material, never the studio our feature builds | no |
| Robot model for AdvantageScope | Assembly, FRCShaper toolbar popup, "Export to...", AdvantageScope | A .zip (or "Save to assets folder"); robot code logs one Pose3d per moving part, in the order the export's `FRCShaper.md` lists them | **It moves parts on the assembly's own mates; it makes none** (row "Moving joints"). Merge what doesn't move into the part above it. It's a download: name, size and the lead's OK first | no |

## FRCShaper (Chrome extension, FRC 7415)

- Runs only in the user's Chrome, through the page (no API calls): drive it with Claude in Chrome, not the app's
  built-in browser.
- **Settings to check once per browser:** Units **Imperial** (the default; metric swaps the COTS it inserts and is
  "still in development"; don't press "mm" in the popup). The master sketch is picked in the toolbar popup, which
  Claude can't open: the user does it.
- Interaction: select, a card offers lines; `Tab`/arrows pick a line, `left/right` change a pill,
  `shift+left/right` move between pills, `1-9` run a line, `Enter` inserts and mates, `Esc` closes. `ctrl+z` right
  after undoes the whole run.
- Keys: `shift+A` auto-assembler, `shift+L` assembly check, `shift+O` tidy (Part Studios and assemblies, Beta 10;
  was `shift+F`), `shift+B` calculator, `A` part search, `shift+K` quick settings, `shift+M` nest (Part Studio).
- **Beta 10 (2026-12-17 release notes):** smaller popups, combined buttons and one-time hints (they may cover a card
  the first time: close them), a quick setup page on first install. Nest: download the layout as DXF, default
  sheets, small parts in big parts' holes. Typed offset for wheels and motion parts; one custom spacer instead of a
  COTS stack; the auto-assembler uses tapped holes round bearings for retention and detects mirrored and patterned
  parts; AdvantageScope and Blender export fixed for some parts.
- **"Linked FeatureScripts" (Beta 10; checked 2026-12-17, A2): a swap, not a plug-in.** FRCShaper's settings page
  (Claude can't open it: `chrome-extension://` pages are blocked; the user does) lists seven fixed slots: Robot
  shaft, Robot spacer, Robot frame, Robot nut strip, FTC Shaft, Origin Cube, Sheet layout. Each tool fills its
  feature's dialog **by input name**; a slot can point at another version or fork of that feature only if it takes
  the same inputs under the same names. **Our features can't become FRCShaper cards**, and none of ours matches a
  slot. Leave every slot on FRCShaper's version: shaft and spacer already point at "Alex's FeatureScripts"
  (`9cffa92db8b62219498f89af`), the same FRCDesign features the placer calls. Sheet layout is linked at a version
  (`c45956bd159c37926df1355b/v/51ed42a35492b49f2485b3d5`): when it lands in a Part Studio, list that pin rather
  than call it unpinned. For students to run **our** features from a menu, use Onshape's own feature toolbar
  ("Add custom features", the Cortex Library at its current version), not FRCShaper.
- `shift+K` quick settings (Beta 10): Cards on/off, Standards (FRC / FTC, in / mm), Theme, Accent, "Open FRCShaper"
  (opens the extension's window, which Claude can't see).
- Cards render in **two shadow roots**: `#frcshaper-host` (assembly check, per-click cards) and
  `#frcshaper-worker-host` (the auto-assembler plan). Read both (`cx.card()`); click its buttons with real clicks at
  their positions (`cx.shaperButtons(re)`); `cx.click` doesn't trigger them. Re-checked on Beta 10 (2026-12-17):
  both read the quick settings box and the Nest window's title bar, and the click points land. The Nest window
  (`shift+M` with parts selected) still shows only its title bar under automation: its body isn't in the page.
- **No card appears while Isolate is on**: hide parts instead.
- When FRCShaper needs a FeatureScript it adds it to the document: that's an import we didn't pin. After a run in a
  Part Studio, check the feature list and pin or remove it.
- Don't use its auto-organize in our Part Studios (it could move features `cx.run` relies on).
- No cards in view-only documents or old versions: work in a workspace.
- A bug: report it with the fewest steps at github.com/Degomboless/FRCShaper/issues (the code is closed source).
  Release notes come by Discord; the user pastes them. Check each against this section and the map.

## FRCDesign FeatureScripts (MIT, cached in `.cache/featurescripts/`)

The cache is newer than what is published: read the **published** UI file for the inputs. Every feature is callable
as a function if you pass **every** precondition key (no defaults, no editing logic) and import std at **2960.0**
in a file that imports theirs (or namespace the import).

| Feature | Makes | Callable from our code |
|---|---|---|
| Robot shaft | COTS or custom hex / spline shaft, ends | **yes** (the placer) |
| Robot spacer | hex / round / spline spacer (printed, no part number) | **yes** (the placer) |
| Robot pulley | printable flangeless pulley, centred on its connector: not the COTS part | yes (Manual mode); COTS pulleys come in by the instantiator |
| Robot belt (`frcBeltCalculator`) | belt round 2+ pulleys | **yes**: `cxBelt` calls it in Simple mode from two mate connectors on the belt's mid-plane |
| Robot spline profile | spline bores/bosses with fit | yes |
| Robot lighten | pockets a face | possible (face + sketch edges) |
| Robot chain / sprocket | chain, sprocket | yes, unreleased |

Useful symbols: `getOuterDiameter`, `getInnerDiameter`, `fitClearance`, `HexSize`, `frcShaftTable` (stock lengths and
part numbers of shafts), `beltTable`, `opPointTransform`. **No spacer stock table exists**: WCP spacer lengths come
from ours (below). Import lines: `docs/pins.md`.

## Onshape built-ins

- **Fix** before any mate (select a range in the tree, right-click, Fix; a mixed fixed/unfixed selection hides the
  Fix item). The first part of a whole-Part-Studio insert is **not** fixed.
- **Group** makes a rigid set; **Replicate** copies a seed and its mate onto every matching hole; **Linear/Circular
  pattern** and **Mirror** take a mate connector as the axis.
- **Sub-assembly**: rigid by default, no Fix item; unmated it stays where dropped, but a mate to it moves it. Place it
  clear of other parts.
- **Configurations / Replace instances**: swap a spacer length or a gear size in place.
- **Interference**: no clearance option; it reports overlap volume and lists touching faces, so read it against
  the Part Studio's `evCollision` check. **Filter** `:mate :errors` in the tree lists broken mates.
- **Mate offsets** follow the **first** connector's Z; Flip primary axis turns 180 deg, reorient secondary 90 deg a
  click.
- Standard content can't be reached from a feature (no import route): fasteners come from FRCDesignLib.

## Our tools

- `cortex/calc`: belt and chain centres (`belts.belt_for`, `chains.chain_for`), gear centres (`gears.gear_mesh`),
  ratios; WCP gears, pulleys, sprockets, belts, planetaries in `cortex/calc/data/wcp.json`.
- `featurescript/test_bench.fs`: the bench, with `fillGap` (fewest stock spacers for a gap, end play <= 1/32 in).
- `tools/fs_serve.py` + `tools/onshape_page.js` (`docs/playbook.md`).

### WCP stock lengths (wcproducts.com, 2026-12-04)

| Item | Lengths (in) | SKUs |
|---|---|---|
| 1/2 in hex spacer (plastic, 3/4 in OD) | 1/32, 1/16, 1/8, 1/4, 1/2, 1, 2 | WCP-0786..0792 |
| 8 mm SplineXS spacer (5/8 in OD) | 1/16, 1/8, 1/4 | WCP-1403, 1404, 1405 |
| #10 round spacer (0.196 in ID, 3/8 in OD, aluminium) | 1/8, 1/4, 3/8, 7/16, 1/2, 5/8, 3/4, 1, 1-1/8, 1-1/4, 1-3/8, 1-1/2, 1-3/4, 1-7/8, 2, 2-1/4, 2-1/2, 2-3/4, 3 | WCP-0307 .. 0209 (1 in: WCP-0204) |
| #10-32 threaded standoff | 3/8 hex: 2, 3, 4, 5, 6, 7, 8; 1/2 OD: 2-1/2, 3-1/2, 4, 4-1/2 | WCP-0230, 0312..0317; 0599, 0575, 0506, 0573 |
| X44 / X60 aluminium motor spacers | 1/4, 1/2 | WCP-2082/2083, 1465/1462 |

No 1 in standoff exists: a 1 in gap takes a 1 in round spacer (WCP-0204) on a through bolt + Nylock.

## Placer decision

Everything that doesn't move is placed by our feature, in the Part Studio, by code:
- **Shafts and hex spacers**: FRCDesign's Robot shaft / Robot spacer at the stack-up offsets, then `setProperty`
  of the WCP part number (the generators set only name, material and appearance).
- **Bearings, motors, COTS pulleys and gears**: Onshape's instantiator places FRCDesignLib Part Studios at the pins
  in `docs/pins.md`, placed by `toWorld(coordSystem(...))` from the part frames listed there. Their name, part number,
  vendor and description come along. Configurations: key = the input's FeatureScript ID, value
  `<NS>::<ID>_conf.<option id>`; checkboxes are booleans.
- They're derived copies inside our Part Studio's instance, not library instances: rigid in an assembly (fine for
  parts that don't move) and FRCShaper won't recognise them.
- A feature can't read properties back (`getProperty` fails during regeneration): read them in the Parts list.
- FRCShaper stays for belts on library pulleys, mates for what moves and joining subsystems.

## Fastener decision

For every hole our FeatureScript makes, the same feature calls `Fasteners::cxFasteners(context, id, joints, targets)`
(`featurescript/fasteners.fs`, Feature Studio "Fasteners") once. A joint is the seat point on the hole's axis, the
axis (head into the stack), the head (button or flat), the grip, and for a motor face the tapped body. It places
FRCDesignLib's Nylocks, measures them and any tapped hole (a ray down the axis: no hole, no bolt), picks stock
lengths with **2 threads past the nut**, places the screws, and prints `CX fastener <joint> ...` plus a
`summary ... PASS|FAIL` line.
- Example: a 1.5 in standoff grip + Nylock 0.2344 in needs 1.797 in: a **1-7/8 in** button head (4.5 threads
  showing). An X44 face bolt through a 1/4 in plate: **3/8 in** button head, 1/8 in into the 0.25 in holes.
- Tapped joints need a **blind** hole, and the tapped body's label must equal the joint's `tappedLabel`.
- **Flat heads**: WCP sells no #10-32 flat head; McMaster's comes through with part number "null": our code writes a
  marked "TBD" placeholder until a person looks it up. A #10 countersink must be at least **0.421 in** (the head is
  0.411 in).
- Motors: `Motors::cxMotor` (`motors.fs`) places an X44 or X60 with its face on the plate and turns it until a face
  hole is behind every bolt (`NO_FIT` if none does). `motorPlateHoles(origin, axis, xRef, ["X44", "X60"])` cuts a
  plate for both: X44 bolts at 0/90/180/270 deg on 1.375 in, X60 at 45/135/225/315 deg on 2.0 in. A plate cut for
  both must clear the X60's 1.35 in housing radius.
