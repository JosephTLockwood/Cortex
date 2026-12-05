> Research notes from 2026-12-04, written in the old Axon project: file paths and "Axon" refer to it.
> The findings still hold; `docs/capabilities.md` has the current decisions.

# FRCDesign FeatureScripts: a catalogue for calling them from our own FeatureScript

Researched 2026-12-04. Read-only. Sources:
- Local source (MIT, (c) 2026 FRCDesign.org): `C:\Users\joeoj\Downloads\Axon\.cache\featurescripts\frcdesignapp-3f68be7\featurescripts\` (60 `.fs` files, plus `.md` write-ups, `.ts` table sources and icons).
- Our working call: `C:\Users\joeoj\Downloads\Axon\featurescript\frcdesign_shaft_test.fs`; `docs/onshape-browser.md`, section "Calling FRCDesign's features from our code".
- https://frcdesign.org/resources/featurescripts/ (fetched 2026-12-04), https://cad.onshape.com/FsDoc/imports.html, Onshape forum threads on the instantiator (8074, 17171).
- Belt & Chain Gen and Origin Cube (`.cache\featurescripts\onshape\`, no licence): read only to describe them. No code copied.

## 0. Caveats that apply to everything below

1. **The snapshot does not match what's published.** `robotShaft.md` lists changes "Since v3.0.0", and `robotSplineProfile.md` lists changes "Since v1.1.0" (in this snapshot, Fit replaces Offset profile). Robot chain, Robot sprocket, Robot lighten and Quick rib are marked "Unreleased". The snapshot imports modules that aren't in it: `bearingTables.gen.fs`, Robot frame, Robot nut strip, Robot bearing, Robot bushing, Robot bearing hat, Robot grid, Robot tensioner and FRCDesignApp's Auto Assembly docs. **Before calling a feature, read the precondition in the published backend at the version you import.** Open the backend link from the wrapper tab and use ACE `getValue()`, as `onshape-browser.md` describes.
2. **How to import** (from `onshape-browser.md`, tested with Robot shaft):
   - Each feature in "Alex's FeatureScripts" (`9cffa92db8b62219498f89af`) is a one-line wrapper. It `export import`s the real source from "Alex's FeatureScript Backend" (`00dd11dabe44da2db458f898`). Copy the **wrapper's** import line. The version string differs per tab.
   - Robot shaft v3.0.1: `import(path : "00dd11dabe44da2db458f898/48772b4e7edf451f48ee2031/b1351a2be9415e873eb0b5a8", version : "6fde858300af0c352e3c04f4");`
   - Import `onshape/std/common.fs` at **`2960.0`** in the same file. Every module here is `FeatureScript 2960` and re-exports std 2960, so a second std version gives duplicate declarations.
3. **Calling from code: the general rule.** Every `defineFeature` is a callable function `(context, id, definition)`. Calling it skips three things:
   - **Editing Logic**: it fills table-driven values, sets selection types and computes hidden flags.
   - **"Default" annotations**: there are no defaults, so pass every key the precondition reaches, including keys inside `if` branches the body reads anyway. Example: Robot shaft reads `secondDirectionBound` even when `hasSecondDirection` is false.
   - **Manipulators.**

   Selections take Queries. Make a mate connector owned by a helper body, pass `qCreatedBy(id + "mc", EntityType.BODY)`, then delete the helpers. So "callable" below means: callable once you pass every input explicitly and copy by hand whatever the Editing Logic would have set.
4. **The website gives no versions or import lines.** frcdesign.org lists document links only. Every FRCDesign feature links to the same "Alex's FeatureScripts" workspace URL: `https://cad.onshape.com/documents/9cffa92db8b62219498f89af/w/06b332ccabc9d2e0aa0abf88/e/2e6e4b559832eeff8391e933`. Take the import line from the wrapper tab inside that document.

---

## 1. Exported features (`defineFeature` with "Feature Type Name")

Import/version: "Alex's" means the wrapper tab in `9cffa92db8b62219498f89af`. Copy its import line; only Robot shaft's (above) is recorded so far.

| File | Feature (symbol) | Makes | Key inputs (precondition keys, enums) | Callable from code? | Import / version |
|---|---|---|---|---|---|
| `released/shaft/robotShaft.fs` | **Robot shaft** (`robotShaft`) | A COTS or custom hex / rounded hex / Hex Lite / UltraHex / MAXSpline / SplineXL / SplineXS shaft, extruded from a point. Optional end work: tapped or clearance holes, retaining ring or e-clip grooves, captive ends, mirror. | `program` (`Program.FRC/FTC`); `shaftSource` (`ShaftSource.COTS/CUSTOM`); hidden flags `presetShaft`, `factoryGrooved`, `factoryEnd`. COTS: `frcShaft` is a `LookupTablePath` into `frcShaftTable`, e.g. `{"vendor":"WCP","type":"Rounded hex","size":"1/2 in."}`. Custom: `shaftType` (`ShaftType`), `hexType` (`HexType`), `hexSize` (`HexSize`) or `splineType` (`SplineType`). `location` (Query). `endBound` (`StockBoundingType`), `depth`, `oppositeDirection`, `startOffset`, `symmetric`, `hasSecondDirection`, `secondDirectionBound`, `secondDirectionOppositeDirection`, `mirrorShaft`, `modifyFirstEnd`, `modifySecondEnd`, `symmetricEnds`, plus the first/second end keys (`firstEndOperation` `EndOperation`, `firstEndTappedHolePath`, ...) when the ends are modified. | **Yes, tested** (custom 1/2 in rounded hex). COTS should work as well: the body calls `withShaft()`, which fills the profile from the table. Pass `presetShaft`/`factoryGrooved`/`factoryEnd` as false for plain stock (the Editing Logic computes them from the table entry). | Alex's, v3.0.1, line above |
| `released/spacer/robotSpacer.fs` | **Robot spacer** (`robotSpacer`; the body is also exported as `doRobotSpacer`) | Hex (1/2, 3/8, custom), round (#8/#10/1/4 clearance) or spline spacers, extruded from a point | `unitSystem` (`UnitSystem`), `location`, `spacerType` (`SpacerType.HEX/ROUND/SPLINE`), `hexSize` (spacer's own `HexSize._1_2_IN/_3_8_IN/CUSTOM`, a different enum from the shaft's) + `hexWidth`; round: `clearanceHolePath` + `holeDiameter`; spline: `splineType`; `snapOn`; `fit` + `fitClearance` (`Fit`); `customWall` + wall keys (`wallType.fs`); new-extrude keys (`endBound`, `depth`, `oppositeDirection`, `symmetric`, `hasSecondDirection`, ...) | **Yes.** For a round spacer, pass `holeDiameter` yourself (the Editing Logic copies it from `clearanceHoleTable`). | Alex's, wrapper tab |
| `released/belt/robotPulley.fs` | **Robot pulley** (`robotPulley`) | A printable timing pulley or idler with flanges, bore, engraved tooth count and mate connectors | `unitSystem`, `creationMethod` (`CreationMethod.MANUAL/BELT`). MANUAL: `location`, `pulleyKind` (`PulleyKind`), `beltPath`/belt type keys, `pulleyTeeth` or `idlerDiameter`, start offset. BELT: `beltSelections` (belt faces or mate connectors from Robot belt). `addFlanges`, `flangeSize` (`FlangeSize`), `addBore`, `boreType` (`BoreType`), `hexWidth`/`boreDiameter`/`splineType`, `entranceChamfer`, `addText`, `twoBelts`, profile offset keys, `addMateConnectors`, point-manipulator `index` | **Yes, MANUAL.** BELT works too when the belt is made in the same feature (its mate connectors carry `robotBeltPulleyFace`). | Alex's |
| `released/belt/robotBelt.fs` | **Robot belt** (`frcBeltCalculator`) | A belt body round 2+ pulleys or idlers: simple, complex, open or double-sided. Its centre distance is solved from the belt's tooth count; it checks the belt length; it adds mate connectors and a `robotLoop` attribute | `unitSystem`, `beltMode` (`BeltMode`), `isDoubleSidedBelt`. Simple: `isStandaloneBelt`, `pulleyOneSelection`/`pulleyTwoSelection` (sketch point, mate connector, circle or Robot pulley), `pulleyOneSelectionType`/`pulleyTwoSelectionType` (`SelectionType.GEOMETRY/ROBOT_PULLEY/PITCH_CIRCLE`), `pulleyOneTeeth`/`pulleyTwoTeeth`. Complex: `pulleys` array (`pulleySelection`, `selectionType`, `beltSide` `BeltSide`, `pulleyTeeth`). `beltPath` (`beltTable`: beltType > [width] > supplier > teeth, e.g. 5mm HTD > 9 mm > WCP > 45T) or `doubleBeltPath`/`beltTypePath`; `beltTeeth`; `modelBeltTeeth`; `addMateConnectors`; `centerToCenterAdjustment`/`beltFitAdjustment`; `disableBeltValidation`; start offset keys | **Yes, but** you must pass the `*SelectionType` keys and `beltTeeth` yourself (the Editing Logic sets them from the selection and the table). "Select closest belt" is a UI button only. Simple mode places pulley two at the **ideal** C-C along the selected direction when the measured C-C is far off. | Alex's |
| `released/belt/pulleyText.fs` | Pulley text (`pulleyText`) | Engraves text on a pulley (a small helper) | (minor) | Yes, but of little use to us | none on the site |
| `released/splineProfile/robotSplineProfile.fs` | **Robot spline profile** (`robotSplineProfile`) | A MAXSpline / SplineXL / SplineXS outside or inside profile, extruded as a new body, add, remove or intersect (bores and bosses), with a fit | std boolean step keys (`operationType`, `defaultScope`/`booleanScope`), `splineType` (`SplineType`), `profileSide` (`ProfileSide`), `location`, `fit`/`fitClearance`, std extrude keys (`endBound`, `depth`, ...) | **Yes** (std-extrude style, so pass std's extrude keys) | Alex's (website: "MAXSpline or SplineXL"; published version may lack SplineXS and Fit) |
| `released/lighten/robotLighten.fs` | **Robot lighten** (`robotLighten`) | Pockets a plate face with walls and ribs along sketch edges, rounded router corners, cuts extra stacked bodies, reports the weight saved | `face` (Query), `ignoreFaces`/`ignoredFaces`/`wallIgnoredFaces`, `ribEdges` (sketch edges), `excludeConstruction`, `wallThickness`, `ribThickness`, `filletCorners`/`filletRadius`, `overrideRibThickness`/`ribOverrides`, end-type keys (`LightenEndType`) | **Possible**: the face and the rib sketch edges are Queries code can make. Unreleased in this snapshot, so check the published one ("Robot lighten"/"Part Lighten" on the site). | Alex's (if published) |
| `released/lighten/quickRib.fs` | Quick rib (`quickRib`) | Sketches rib lines between picked points, hubs, edges (input to Robot lighten) | point/edge selections, `QuickRibType`, `EdgeRibEnd`, delete-ribs manipulator | **Mostly UI-only** (manipulator-driven deletion, picks). Draw rib sketches yourself instead. | Unreleased |
| `chain/robotSprocket.fs` | Robot sprocket (`robotSprocket`) | A printable sprocket (#25/#35/8 mm) at a location or where a Robot chain goes | `creationMethod` (`SprocketCreationMethod`), `chainType` (`ChainType`), `teeth`, `location` / `chainSelections`, bore keys (`bore.fs`), profile offset, `addMateConnectors` | Yes (manual) | **Unreleased**: not on the site |
| `chain/robotChain.fs` | Robot chain (`robotChain`) | A chain body round sprockets and idlers; checks that the links fit | `sprockets` array (`SprocketSelectionType`, `ChainSide`), `chainType`, `links`, `addMateConnectors`, `fitAdjustment` | Yes, with selection types passed | **Unreleased** |
| `released/lighten/partLighten.local.fs` | Part Lighten (Evan Fish, FRC 2471) | Reference copy, std 1560, "not synced" | n/a | Use 2471's own document | 2471 doc (below) |
| `released/lighten/vent.local.fs` | Vent | Reference copy, std 2522, "not synced" | n/a | Use the original | Vent doc (below) |
| `released/lighten/offsetWireTest.local.fs` | Offset wire test | Developer test | n/a | n/a | n/a |

**Properties each feature sets:**
- **Robot shaft, COTS**: NAME `"<len> <partName>"` (e.g. "3 in. Rounded Hex Shaft (WCP 1/2 in.)"), MATERIAL (from the table), APPEARANCE, VENDOR, **PART_NUMBER** (the stock it's cut from, e.g. WCP-0914, if the shaft fits that stock), DESCRIPTION (buy URL), and the `robotShaftAttribute` attribute. It warns when the shaft is longer than the stock sold.
- **Robot shaft, custom**: NAME `"<len> <type> Shaft"`, Aluminum 6061, black or grey. No part number.
- **Robot spacer**: NAME `"<len>. <Hex|Round|...> Spacer"`, material PLASTIC (Onyx), PRINTED_GREEN. **No part number. These are printed or custom spacers, not WCP SKUs.**
- **Robot pulley**: NAME "24T 5mm HTD Pulley" / "1.125 in 5mm HTD Idler", PLASTIC, green. No part number.
- **Robot sprocket**: "16T #25 Sprocket", PLASTIC, green.
- **Robot belt**: "100T [Double Sided] 5mm HTD Belt", material Viton Rubber, black. No part number.
- **Robot chain**: name, material, appearance.
- **None of them set EXCLUDE_FROM_BOM**, except Auto Assembly bodies (below).

---

## 2. Library modules (no feature). Useful exported symbols

| File | What it is | Exported symbols useful to us |
|---|---|---|
| `core/autoAssembly.fs` | **Declared parts for FRCDesignApp's Auto Assembly.** When a feature cuts a hole for a library part (bearing, bushing, motor, gearbox, bearing hat, screw), it records **which FRCDesignLib part goes there**: a mate connector carrying the attribute `frcAutoAssembly` (`{version:1, kind, documentId, elementId, configuration, name, spec, connector}`). FRCDesignApp then inserts that library Part Studio into the assembly and fastens the part's connector of the same name (`face`, `seat`, `bottom`, ...) to it. For big parts there is an "Auto Assembly body": a simple translucent placeholder (blue `AUTO_ASSEMBLY_BLUE`, EXCLUDE_FROM_BOM, named like the product) that Auto Assembly swaps for the real part. No version is stored: the app inserts from the library version it loaded last. | `AUTO_ASSEMBLY_ATTRIBUTE` = `"frcAutoAssembly"`, `AUTO_ASSEMBLY_VERSION` = 1, `enum AutoAssemblyKind {MOTOR, GEARBOX, BEARING, BUSHING, BEARING_HAT, SCREW}`, `type Product` (`documentId`, `elementId`, `configuration` map of config-param-id to option-id, `name`), `autoAssemblyDeclaration(kind, product, spec)`, `declarePart(context, id, {owner, coordSystem, connector, declaration})`, `makeAutoAssemblyBody(context, id, {body, connectors, declaration or name})`, `autoAssemblyBodyPredicate`, `partBehind(context, scope, plane)`. **Our plates could declare their bearings and motors this way, but only FRCDesignApp reads the attribute.** It is unverified whether FRCShaper reads it (FRCShaper infers from hole geometry). |
| `core/bearing.fs` | Placing bearings and bushings (for Robot bearing and Robot bushing): cuts a bore and counterbore through a scope, declares the part, builds Auto Assembly bodies | `BearingPart` type (product, outerDiameter, width, flangeDiameter, flangeThickness), `bearingConnectors(seat, part)` (`mateConnector`, `topMateConnector`, `bottomMateConnector`), `bearingConnector(plane)`, `placeBearings(context, id, definition, planes, part, bore, kind)`, `bearingPlanes`, `bearingEditLogic`. **The bearing tables (`bearingTables.gen.fs`) are not in the snapshot.** |
| `core/bore.fs` | Bore definitions and cutting: hex / round / spline, fit, entrance chamfer, also a "mate" bore | `enum BoreShape {HEX, ROUND, SPLINE}`, `enum BoreHexSize {_1_2_IN, _3_8_IN, CUSTOM}`, `type Bore`, `definitionBore(definition)`, `definitionMateBore`, `BORE_PARAMETERS`, `cutBores(context, id, bore, planes, identities, targets, reconstructOp)`, `chamferBoreEntrances`, `ENTRANCE_CHAMFER_BOUNDS`, `borePredicate` |
| `core/boreProfiles.gen.fs` | SplineXS bore geometry (sketch data) | `SPLINE_XS_BORES`, `SPLINE_XS_BORE_CLEARANCES` (`Fit.FREE` 0.0195 in, `Fit.CLOSE` 0.0105 in, `Fit.NONE` 0) |
| `core/fit.fs` | **Fits and tolerances** | `enum Fit {FREE, CLOSE, NONE, CUSTOM}`, `fitPredicate`, `fitClearance(definition, across)`, `standardFitClearance(fit, custom, across)`: the clearance of std's ANSI clearance hole for the nearest inch fastener (1/64 in close, 1/32 in free from 7/16 to 4 in; 0.011/0.022 in at 3/8 in). `fastenerHoleDiameter(definition, "#10"/"1/4"/"M3")`, `profileAcross`, `FIT_CLEARANCE_BOUNDS` |
| `core/robotProperties.fs` | Materials and colours | `ALUMINUM` (6061, 0.098 lb/in^3), `ALUMINUM_7075`, `STEEL`, `STAINLESS_STEEL`, `PLASTIC` (Onyx), `BRONZE`, `NYLON`, `ACETAL`, colours (`BLACK`, `PRINTED_GREEN`, `REV_ORANGE`, `AUTO_ASSEMBLY_BLUE`, ...), `SOLD_LENGTH_TOLERANCE` = 0.001 in |
| `core/opPointTransform.fs` | **Derive a Part Studio and place it at mate connectors** | `instantiatePointDerivePartStudio(context, id, partStudioData)` (instantiator, with the parts' mate connectors), `opPointPattern(context, id, {entities, locations[CoordSystem], index, identities, flipPrimaryAxis, secondaryAxisType, keepTools, transform...})` (a copy at each location, aligned by mate connector #index), `opPointTransform` (one location), `partStudioData(buildFunction[, configuration][, partQuery])`, `removePlanesAndSketches`, `verifyNonemptyStudioReference`. **This is the ready-made helper for placing library COTS by code (section 4).** |
| `core/mounting.fs` | Axis orientation, angle reference and angle offset for placed parts | `applyAxisOrientation`, `applyAngleReference`, `applyAngleOffset`, `MateConnectorAxisType` (re-exported) |
| `core/linearStock.fs`, `core/cutStock.fs` | The engine behind Robot frame and Robot nut strip (the features themselves are not in the snapshot): stock profiles, hole rows, tying holes to ends, placing along an edge, face, holes or point, trimming | `type Stock`, `type HoleRow`, `holeRow(start, pitch)`, `holePositions(row, extent, length, tie, lead)`, `regularLength`, `isRegularLength`, `holePatternPeriod`, `placeStock`, `buildCutStock`, `sketchProfile`, `stockFaces`, `trimBeyond`, `enum StockPlacement`, `enum TieHolesBy`. The frame's own tube tables live in the frame feature, which isn't here. |
| `core/frameTags.fs` | Tags extrusions as std Frame profiles (cut-list support) | `tagFrameProfile(context, body, description, standard)`, `tagExtrudeAsFrame`, `tagFrameCaps` |
| `core/tappedHole.fs` | Std hole attributes and cosmetic threads on holes made by hand | `setTappedThroughHoles`, `setHoleAttributes`, `clearHoleAttributesAndThreads` |
| `core/stdHole.fs`, `core/stdExtrude.fs`, `core/simpleExtrude.fs`, `core/stdRevolve.fs` | Std hole and extrude wrappers; `StockBoundingType` and the new-extrude predicates every stock feature uses | `enum StockBoundingType`, `newExtrudePredicate`, `transformDefintionForNewExtrude`, `verifyFlatEnds`, `HOLE_DIAMETER_BOUNDS`, `sketchHoleLocations`, `enum HoleStartPlane` |
| `core/loop.fs`, `core/boundary.fs` | **Belt and chain path maths**: tangent lines and arcs round circles, loop length, root finding | `loopLength(circles, ccw)`, `tryLoopLength`, `nearestRoot(f, step, precision)`, `loopCounterClockwise`, `sketchLoop`, `openPath`, `loopAttribute`/`LOOP_ATTRIBUTE`; `type BoundaryCircle` (location, radius, flipped), `circleToCircle`, `arcLength`. Robot belt's own `computeBeltCenterToCenter` is **private** (`function`, not exported), but it is only `nearestRoot` over `loopLength`, so it can be rebuilt from these exports. |
| `released/belt/robotPulleyCommon.fs` | Pulley geometry | `getPulleyRadius(pitch, teeth)`, `getPulleyDiameter`, `getFlangeRadiusOffset`, `getFlangeWidth`, `getBasePulleyTeethWidth`, `getTwoBeltPulleyExtraWidth`, `sketchPulleyProfile(...)`, `enum FlangeSize`, `PULLEY_ATTRIBUTE` |
| `released/belt/robotBeltCommon.fs`, `robotBeltTables.gen.fs`, `robotBeltUi*.fs`, `robotBeltModel.fs` | Belt types and **belt stock tables** | `enum BeltType {_2_MM_GT2, _3_MM_GT2, _3_MM_HTD, _5_MM_HTD, RT25}`, `beltTable` (by type > width > supplier (WCP, AndyMark, The Thrifty Bot, goBILDA, REV) > teeth, each `{beltTeeth, beltType, beltWidth}`; no part numbers), `doubleBeltTable`, `beltTypeTable`, `getBeltPitch`, `getBeltTypeName`, `getBeltOutsideThickness`, `getBeltModelInfo`, `extrudeBelt`, `getBeltTableAndPath`, `getBeltValue` |
| `chain/chainCommon.fs` | Chain data and sprocket geometry | `enum ChainType {ANSI_25, ANSI_35, ISO_05B}`, `getChainInfo` (pitch, roller, inner width, plate height, width), `getSprocketRadius(pitch, teeth)`, `pitchCircleTeeth`, `getSprocketToothForm`, `sketchSprocketProfile` |
| `released/shaft/robotShaftCommon.fs` | Shaft profile enums and sizes | `enum ShaftType`, `enum HexType`, `enum HexSize` (incl. metric 7/11 mm), `getHexWidth`, `getRoundedDiameter`, `getHexCircleRadius`, `SHAFT_ATTRIBUTE` |
| `released/shaft/robotShaftTables.gen.fs` | **Shaft stock tables and hole tables** | `frcShaftTable` (vendor > type > size: WCP rounded hex, hex, Hex Lite, SplineXL, SplineXS, SplineXS stub, plus other vendors; each entry has `partName`, `material`, `appearance`, `stock: [{length, partNumber, url}]`, `presetLength`, factory holes and grooves), `ftcShaftTable`, `tappedHoleTable` (#8/#10/1/4/M-sizes with tap drills), `clearanceHoleTable` (#8 0.177/0.1695, #10 0.201/0.196, 1/4 0.266/0.257 in, Free/Close) |
| `released/spacer/robotSpacerUi.fs` | Spacer dialog and sizes | `enum SpacerType`, spacer `enum HexSize`, `getInnerDiameter(definition)`, `getOuterDiameter(definition, inner)` (hex 3/8 has OD 0.625 in, hex 1/2 has OD 0.75 in; round #8 0.3125, #10 0.375, 1/4 0.5 in; spline 1.625 in), `getTableAndPath` |
| `released/splineProfile/splineProfileCommon.fs`, `splineProfiles.gen.fs` | Spline profiles | `enum SplineType`, `splineName`, `splineDiameter`, `isTubeSpline`, `skSplineProfile(sketch, id, definition)`, data `SPLINE_XL`, `MAX_SPLINE`, `MAX_SPLINE_HOLE`, `SPLINE_XS`, `SPLINE_XS_HOLE` |
| `core/location.fs` | Selection to plane | `getLocationPlane`, `selectionPlane`, `cylinderMiddlePlane`, `locationPredicate` |
| `core/coreUtils.fs`, `iterUtils.fs`, `logging.fs`, `sketchData.fs`, `text.fs` (`opText`), `unitSystem.fs`, `unitSystemDisplay.fs` (`makeValueString`), `program.fs` (`enum Program`), `profileOffset.fs`, `profileSide.fs`, `startOffset.fs`, `pointManipulator.fs`, `simplify.fs`, `wallType.fs`, `robotFeature.fs` (CREDIT, BETA strings) | Helpers | small; `makeValueString` gives FRCDesign's "3 in." length formatting |

Complete `.fs` list (60 files on disk; the brief said 62):
- chain: chainCommon, robotChain, robotSprocket
- core: autoAssembly, bearing, bore, boreProfiles.gen, boundary, coreUtils, cutStock, fit, frameTags, iterUtils, linearStock, location, logging, loop, mounting, opPointTransform, pointManipulator, profileOffset, profileSide, program, robotFeature, robotProperties, simpleExtrude, simplify, sketchData, startOffset, stdExtrude, stdHole, stdRevolve, tappedHole, text, unitSystem, unitSystemDisplay, wallType
- released/belt: pulleyText, robotBelt, robotBeltCommon, robotBeltModel, robotBeltTables.gen, robotBeltUi, robotBeltUiCommon, robotPulley, robotPulleyCommon, robotPulleyUi
- released/lighten: offsetWireTest.local, partLighten.local, quickRib, robotLighten, vent.local
- released/shaft: robotShaft, robotShaftCommon, robotShaftTables.gen
- released/spacer: robotSpacer, robotSpacerUi
- released/splineProfile: robotSplineProfile, splineProfileCommon, splineProfiles.gen

That is 3 + 34 + 10 + 5 + 3 + 2 + 3 = 60 (`find -name "*.fs"` agrees). `files.txt` has 82 entries in all, counting `.md`, `.ts` and `.svg`.

---

## 3. Question: hex-shaft stack-up with stock spacer lengths

**No FRCDesign source has a spacer stock table.** Searching every file for "spacer" finds only `robotSpacer*.fs`, `linearStock`, `stdExtrude` and the shaft tables' `.ts` comment.
- Robot spacer knows bore sizes (`HexSize`, `clearanceHoleTable`), ODs (`getOuterDiameter`) and fits (`fitClearance`). It has **no sold lengths and no part numbers**: it names the spacer by its length and gives it a printed-plastic material.
- The only stock tables with lengths and part numbers are **shafts** (`frcShaftTable[...].stock = [{length, partNumber, url}]`, mostly 36 in sticks) and **belts** (`beltTable`, tooth counts by supplier, no part numbers).

So a FeatureScript **can** compute the stack-up:
- Measure the gaps between bearing faces along the shaft axis with `evDistance` / `evBox3d` and the plane's normal.
- Account for the bore fit (`fitClearance`).
- Get the OD from `getOuterDiameter`.
- Print the result with `println("AXON ...")`.
- Make each spacer with `robotSpacer` (`endBound: BLIND`, `depth: gap`).

But the **stock lengths must come from our own table**, in our FeatureScript, generated from Axon's catalog or WCP data. For example, a `const WCP_HEX_SPACERS = {"1/2 in" : [{length, sku}...]}` written by a Python generator. Then pick the sum of stock lengths closest to each gap and print the leftover. Symbols to use: `getOuterDiameter`, `getInnerDiameter`, `fitClearance`, `HexSize`, `SpacerType`, `robotSpacer`, `makeValueString`, `SOLD_LENGTH_TOLERANCE`. To mark a spacer as a WCP part, set `PART_NUMBER` / `VENDOR` ourselves after `robotSpacer` returns: `setProperty` on `qCreatedBy(id + "spacer", EntityType.BODY)`.

---

## 4. Question: importing FRCDesignLib COTS parts into a Part Studio and placing them by code

**Yes, through std's instantiator.** Std mechanism (FsDoc `imports.html`, forum 8074/17171):

1. **Namespace import of the library Part Studio**, version-pinned:
   ```
   Bearing::import(path : "<docId>/<versionId>/<elementId>", version : "<microversion>");
   ```
   - The import dialog writes this line ("Other documents" always gives a version reference).
   - The namespace exports `build` (configuration map to Context) and, for each List configuration input, an enum `<inputId>_conf`, e.g. `Bearing::Size_conf.Small`.
   - Configuration values by input type: List gives that enum (or a quoted option id), Checkbox gives a boolean, Variable gives a value with units (`"Length" : 2 * inch`), String gives a string. Queries are not allowed.
2. **Place the part**:
   ```
   const inst = newInstantiator(id + "cots");
   const q = addInstance(inst, Bearing::build, {
       "configuration" : { "Type" : Bearing::Type_conf.FLANGED_1_2_HEX },
       "transform" : toWorld(seatCSys),
       // or "mateConnector": <query of a mate connector inside the library Part Studio> to align by it
       // "identity"/"name" for stable ids
   });
   instantiate(context, inst);   // q now resolves to the placed bodies
   ```
   The instantiator derives each distinct configuration once and body-patterns the copies.
   - Alternatively, a feature parameter `definition.part is PartStudioData`: the user picks a Part Studio, and the definition carries `buildFunction`, `configuration` and `partQuery`. Pass it to `addInstance(inst, definition.part, {"transform":..., "configurationOverride": {...}})`, and annotate it with `"ComputedConfigurationInputs"` for any inputs you compute. One forum user found overrides ignored until they used `"configuration"`, so test both keys.
   - FRCDesign's own `opPointTransform.fs` wraps all this: `partStudioData(Bearing::build, config)`, then `instantiatePointDerivePartStudio` (which also brings the parts' mate connectors), then `opPointPattern({locations: [CoordSystem...], index: <mate connector #>})` to put a copy at every bearing hole, aligned by the part's own mate connector.

**What you get, and the limits:**
- The parts are **derived copies inside our Part Studio**, not linked library instances in an assembly. They keep the source part's properties (name, part number and material carry over; the forum notes properties were fixed in the instantiator). In an assembly they appear as parts of *our* Part Studio, so the BOM shows them, but FRCShaper / FRCDesignApp won't recognise them as library parts and they can't be swapped.
- Each library Part Studio needs **its own import line at a fixed version**. The import must match the version the team pins, as with FRCDesignLib in Axon.
- **Configuration ids must match the library's internal input ids and option ids exactly.** Read them from the Part Studio's configuration panel, or from the `_conf` enum the import creates. FRCDesignLib Part Studios often have large configuration tables; every distinct configuration is regenerated in our Part Studio, so expect slow regeneration with many.
- Assemblies can't be imported, only Part Studios (`build` is a Part Studio export).
- Derived geometry is the whole Part Studio result (filter with `partQuery` / `removePlanesAndSketches`).
- **No API calls if done in the browser**: the regeneration runs server-side, as with our other FeatureScripts.
- **Alternative that keeps library instances:** don't import. Declare the part with `autoAssembly.fs`: `declarePart` puts an `frcAutoAssembly` connector with `{documentId, elementId, configuration}` where the part goes, and FRCDesignApp inserts and fastens the real library part in the assembly. Or keep using FRCShaper's `shift+A`, which infers bearings, shafts and motors from hole geometry.

---

## 5. Other widely used FRC FeatureScripts (reference only, no code copied)

| Feature | Author | What it does / inputs | Where |
|---|---|---|---|
| **Belt & Chain Gen** (`BeltChainGen`, std 2045) | Jonathan Mi & Andrew Card, derived from Joshua Wang's Configurable Parts | Belt (HTD 5mm, GT2 3mm, RT25; double-sided, width) or chain (#25/#35...) round **sketch circles picked clockwise** (`guides` array: circle, inside/outside, toothed/round). Inputs: `gen`, `pitch`/`chainPitch`, `d`, `width`, `teeth` (model teeth/links), starting offset (`offsetBound`, `refPlane`, `offsetDistance`, `flipOffset`), `m` (mate connectors), `disableBeltValidation`. Pairs with Origin Cube's C-C functions. Cached at `.cache\featurescripts\onshape\belt_chain_gen.fs`, **no licence** | https://cad.onshape.com/documents/53c0b14cad92676c14e04e97/w/1271c254ccb0a79563210195/e/7394c4a86d8d6c35c9a12041 |
| **Origin Cube** (std 1913) | (frcdesign.org "Recommended") | Places an origin cube/shape (`shape` `OriginType`, `gLoc` ground location, size) with a mate connector for fixing in assemblies. Optionally adds **Part Studio variables**: C-C calculator *functions* for 3mm/5mm/RT25 belts, #25/#35 chain, 20DP/32DP gears, and constants (sprocket/gear OD offsets, standard bolt fits, heat-set inserts, FRC dimensions), each group with its own toggle. Cached at `onshape\origin_cube.fs`, **no licence** | https://cad.onshape.com/documents/321c197a842fc5f1a29e6621/w/fc3cdd5ca7edcd93e02f13cc/e/c66db2b954da7f29d438195a |
| Robot Bearing Hat, Robot Grid, (Robot frame / nut strip) | Alex (FRCDesign) | Bearing retainer hat from mount holes + bearing hole (tapped option); hole grid on a bellypan. Source not in our snapshot | Alex's FeatureScripts (`9cffa92db8b62219498f89af`, URL above) |
| Extrude Individual, **Tube Converter**, FilletXpert, 3D Printed Mass, Gusset Generator, Spacer Generator, Electronics Mounting | Julia | Separate-part extrude; extrusion to punched box tube (presets); fillet all edges normal to a face; print mass from infill; gussets from holes; round/3/8/1/2 hex spacers; electronics hole patterns | https://cad.onshape.com/documents/95c00401c440b44ad8799ef5/w/1f1ebce01a3b8eb6fa102975/e/7f62400703032fab9a7a3320 |
| **Spur Gear** | (Onshape sample, not stated) | Involute spur gears, many options (printed parts, sector gears) | https://cad.onshape.com/documents/5742c8cde4b06c68b362d748/w/b493e0cb681bbf9497d9f4b3/e/01a666571e625f8b819fd75b |
| Part Lighten, Belt & Pulley Generation, Polybelt Generator, Advanced Variables (path length, belt/chain C-C), Part Numbering | FRC 2471 | Lightening with rib control and weight-saved estimate; configurable belts/pulleys; polycord; compound variables; part numbering | https://cad.onshape.com/documents/028ca8fb10baf53e1f6fce96/w/b1250a450d0ba88f0a8b1811/e/a8b9e45297aac9f5688c871d |
| Sprocket, Set Materials, Set Properties, Part Numbering | Abhi | Sprockets for common chains; batch materials/properties; numbering | https://cad.onshape.com/documents/96d32fd4fe5341563a402ecd/w/0366fc53bc15b9d91febc38f/e/d7f04278e0325b6d4426ca34 (numbering: https://cad.onshape.com/documents/443e443bb2a37736743bf314/w/6539c7379d36307a6a2cc01d/e/ef4e1b0c40e1dbf2ee36d02e) |
| MechSketch, CheeseIt!, PatchIt! | TLamp | COTS/electronics/pulley/gear sketch profiles; isogrid/hex/circle pocketing; patch pockets | https://cad.onshape.com/documents/f46510f08cc311a34733cac2/w/771fa732a483fdc5ac45bfd6/e/8e9fbf1ac2f0980e4bc34951 |
| Vent | (not stated) | Pocketing from sketch regions | https://cad.onshape.com/documents/702f94d6e4ffb0c64f611f87/w/f6ac7d31494b1215bb9c8a61/e/4bf4eb130870ebdf0008c5a4 |
| Timing Belt Pulley Generator (GT2) | (not stated) | GT2 pulleys | https://cad.onshape.com/documents/55ae3138e0cd7c325239208b/w/c97698491e3111712f79c19b/e/b08c0071a21e9ab74baaf916 |
| doesinlinechaintensionerfit | (not stated) | Checks an inline chain tensioner fits | https://cad.onshape.com/documents/0a4b1991c2c84d83452b66db/w/16955b48319c55202a97d587/e/2c07d47526c2d94d25697091 |
| Thrifty Insert | (not stated) | ThriftyBot insert cut in printed parts | https://cad.onshape.com/documents/c54b1ff25af8ec89778cac4f/w/ace59da8ae4ae6dd11eabd2a/e/c4fc9251685f8516e9022bc6 |
| Auto Layout | (not stated) | Lays derived plates on sheets by thickness (router/waterjet) | https://cad.onshape.com/documents/576e01dbe4b0cc2e7f46a55d/w/b7cb6876d1121a6c249f59c7/e/887d6e2324589bfd2058c3e1 |
| Measure Cut List | (not stated) | Measurement table for cut lists | https://cad.onshape.com/documents/395304920b30c3b382fd312d/w/86481637ad1e9da01b0e5d60/e/e19230df69a29e1fc2259b9d |
| Laser Joint; Dogbone and Corner Overcut | (not stated) | Tab joints; CNC dogbones | https://cad.onshape.com/documents/578830e4e4b0e65410f9c34e/w/d04a088a0a8ab8361a2aa65c/e/dfd5effddfd7f2ecce4b0246 ; https://cad.onshape.com/documents/51695bc13e3d9fb286023c70/w/f1e387898ad3a323b9fd9a6b/e/3a9512753b299d5fefc39f46 |
| Part Color | (not stated) | Colours faces | https://cad.onshape.com/documents/d997b0ffc30f659113b10c00/w/a6cc43fb8fa670b2b812e8ea/e/b6db0c9545b9a2df1d7ea546 |
| CADSHARP's FeatureScripts | CADSHARP | Collection | https://www.cadsharp.com/featurescripts/ |
| MKCad | (MKCad project) | Not a FeatureScript: a community Onshape *parts library* (the predecessor to FRCDesignLib for many teams). Not listed on the frcdesign.org page; not investigated further | — |

Other relevant frcdesign.org pages: `/resources/featurescript-help/` (how to add FeatureScripts to your toolbar) and `/best-practices/assembly-setup/#the-origin-cube`.

---

## 6. Recommendations for Axon

- **Call directly** (pass every key): `robotShaft` (COTS with `frcShaft` path, to get WCP part numbers for free), `robotSpacer`, `robotPulley` (MANUAL), `frcBeltCalculator` (simple belt between two mate connectors, with `beltPath` and `beltTeeth`, and both selection types `GEOMETRY`), `robotSplineProfile` (spline bores in plates).
- **Use as libraries**: `fit.fs` (`fitClearance`, `fastenerHoleDiameter`), `robotShaftTables.gen.fs` (`clearanceHoleTable`, `tappedHoleTable`, `frcShaftTable`), `robotPulleyCommon.fs` + `loop.fs` (pitch diameters, belt length and C-C via `loopLength` + `nearestRoot`), `chainCommon.fs`, `robotProperties.fs` materials, `opPointTransform.fs` (placing a derived library Part Studio at many mate connectors), `autoAssembly.fs` (declaring bearings and motors for FRCDesignApp).
- **Bring our own**: the spacer stock table (WCP lengths and SKUs) and any bearing table (FRCDesign's isn't in the snapshot).
- **Version hygiene**:
  - Pin each import to its wrapper tab's version.
  - Import std 2960 in files that import FRCDesign's features.
  - Re-read the published precondition: the local snapshot is ahead of published v3.0.1 / v1.1.0.
