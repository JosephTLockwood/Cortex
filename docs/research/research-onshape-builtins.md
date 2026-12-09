> Research notes from 2026-12-04, written in the old Axon project: file paths and "Axon" refer to it.
> The findings still hold; `docs/capabilities.md` has the current decisions.

# Onshape built-ins that save mating work (for a browser agent that picks from the tree and dialogs)

Researched 2026-12-04 from Onshape help, FsDoc, tech tips and the forum. Quotes are kept under 15
words. **(doc)** = stated by an Onshape help page or FsDoc. **(forum)** = forum or community, may be
out of date. **(inferred)** = my reading, not stated anywhere: test it in the browser before
relying on it.

## 0. Bottom line for a tree-first agent

1. **A tree-only mate workflow exists.** Right-click an instance in the Instances list, choose
   **"Add Mate connector to instance origin"**. This makes an *explicit* assembly connector, which
   sits at the top level of the list and can be picked there when you make a mate (doc). Do it
   for both instances, press `m` (Fastened), pick both connectors in the list, then type the
   offset X/Y/Z and rotation into the mate dialog. This needs no 3D pick. It only works when
   each part's origin is a useful datum, which is true of Axon-generated parts if they are
   modelled about their mounting frame.
   Sources: https://www.onshape.com/en/resource-center/tech-tips/mate-connector-origin-reference ,
   https://cad.onshape.com/help/Content/Assembly/assembly_mate_connector.htm
2. **Part-owned connectors (made in a Part Studio) are not documented as selectable from the
   Instances list.** The Mates page says connectors are picked in the graphics area. The
   Instances list page lists "Mate connectors" among its items, but in context that means the
   assembly's own explicit connectors under Mate features. No page says that expanding a part
   instance shows its Part Studio connectors (doc, absence). Plan for 3D picks of part-owned
   connectors: press `k` to show connectors and `shift+i` to isolate the two instances, so the
   pick has few candidates. Or avoid them with item 1, or with FeatureScript placement (section 5).
3. **Placing everything in one Part Studio with FeatureScript removes mating entirely** for parts
   that never move. `addInstance(instantiator, build, {"transform": ..., "configuration": ...})`
   places configured library Part Studios at a coordinate transform (doc). Then insert that Part
   Studio "as rigid" into the assembly, and mate only the moving parts.
4. **Replicate, patterns and Standard content preselection** turn one hand-made mate into N.

## 1. Fix, Group, mate types

| Tool | What / trigger | Hand work saved | Traps |
|---|---|---|---|
| **Fix / Unfix** | Right-click instance in the list, then **Fix**. **Unfix all** on the assembly or sub-assembly context menu (doc, instances_list). | One click grounds the base part, with no mate to the origin. | Fix "does not carry over to any other assembly" (doc, mates). It is a temporary constraint: a fixed part inside a sub-assembly does nothing one level up (forum 22027). Forum advice: fix one part per assembly at most; better, mate it to an origin connector. Inserted parts are **not** locked: "Once placed, parts are not locked" (doc, insert). |
| **Group** | Group icon on the toolbar, select instances (list or graphics), then the checkmark. No shortcut listed (doc, group). | Removes all DOF between N instances in one feature, at their current relative positions (by origins). Best for parts built together in one Part Studio. | Sub-assemblies must be rigid to join a group. Picking a part inside a sub-assembly selects the whole sub-assembly. Members "cannot be acted upon individually". **Replicate does not support groups** (doc, replicate). To re-pose: suppress the group, move, unsuppress. You still need to Fix or mate the group itself. |
| **Fastened** | `m` opens the Fastened mate (doc, shortcuts). Change the type inside the dialog. | 0 DOF from two connectors. | Without explicit connectors you need 3D hover picks of implicit ones. Hold Shift to lock the hovered reference (doc, mates). |
| **Revolute / Slider / Cylindrical / Planar / Pin slot / Ball** | Mate type in the dialog (no per-type key). Revolute = Rz. Slider = Tz. Cylindrical = Tz+Rz. Planar = Tx, Ty, Rz. Pin slot = Rz+Tx. Ball = Rx, Ry, Rz. | Motion about or along the connector **Z**, so put the axle along a connector's Z. | Limits are "measured from the second Mate connector selected, to the first" (doc). |
| **Parallel** | Mate type: keeps Z axes parallel, translation free (doc). | Orientation-only constraint. | Usually combined with other mates. |
| **Tangent** | Mate type: faces, edges or vertices tangent. Does **not** use mate connectors (doc). | Cam and roller contact. | Needs face picks in 3D, so it is expensive for the agent. |
| **Width** | Centres up to two tabs between two connectors (doc). | Centring a part in a slot. | Face picks. |

**Offsets and axis tools in the mate dialog** (doc, https://cad.onshape.com/help/Content/Assembly/mates.htm):
- **Offset** checkbox. "The offset is relative to the Mate connector selected first." So the
  X/Y/Z offsets follow the **first-picked connector's** frame. Pick the fixed or base part's
  connector first.
- Offset axes allowed by type: Fastened X, Y, Z. Planar Z. Revolute Z. Pin slot Z. Slider X and Y.
  With Offset checked, Fastened, Revolute, Slider, Pin slot and Planar also take a rotation about
  a chosen axis.
- **Flip primary axis**: flips Z 180 deg. **Reorient secondary axis**: rotates the XY quadrant
  90 deg per click.
- Numeric fields take expressions and trig (doc, numeric_fields).
- The head-up display checkmark commits the mate and starts the next one. **Solve** solves all
  mates including the current one.
- Mates have no per-type shortcut. `j` shows or hides mates. `h` toggles Show-mates mode.

## 2. Replicate, patterns, mirror

**Replicate** (doc, https://cad.onshape.com/help/Content/replicate.htm)
- Takes a seed instance (for example a bolt) that is already mated, finds geometry identical to
  what the seed is mated to, and copies seed + mate to every match.
- Dialog fields: **Instances** (seed). **Mate to be matched** (filled automatically if the seed
  has one mate). **Match scope**: for a face-based mate, faces in parts, in features, or
  individual faces; for an edge-based mate, edges on a plane, on a face, or individual edges.
  **Parts to find match in**.
- Result: a Replicate feature in the list with its mates under it. **Dissolve Replicate** turns
  them into ordinary mates.
- Saves: one mate, then N bolts, nuts or standoffs on every matching hole edge of a plate or rail.
  Huge for MAX-pattern tube.
- Traps:
  - The seed should have **one** external mate.
  - Groups are not supported.
  - Suppressing the seed makes every copy inactive.
  - The seed's mate must reference the target's **edge or face**, which is an implicit connector
    on a hole edge, so one 3D pick is unavoidable. A mate to an origin connector gives Replicate
    nothing to match against (inferred).
  - On a MAX-pattern rail, "edges on a face" matches every #10 hole on that face. Use individual
    matches to limit it.
  - The help page does not mention Hole-feature metadata. Matching is geometric.

**Assembly Linear pattern** (doc, https://cad.onshape.com/help/Content/Assembly/assembly_linear_pattern.htm)
- Instances: parts, sub-assemblies, sketches or surfaces, picked from the list or the graphics
  area. Direction: "an edge or face" (a mate connector is not listed for linear).
- Fields: Distance, Instance count (minimum 1), Equal spacing, Centered, second and third
  directions, flip direction.
- Pattern copies join the seed's group.
- Trap: suppressing the seed kills the pattern. Patterned sub-assembly components are "not
  rigid": moving one moves the others.

**Assembly Circular pattern** (doc, https://cad.onshape.com/help/Content/Assembly/assembly_circular_pattern.htm)
- Axis: edge, face, cylindrical or conic face, or a **mate connector (implicit or explicit)**. An
  explicit connector made from the list can be the axis without a 3D pick (inferred from the doc).
- Fields: Angle, Instance count, Equal spacing.
- Same seed and suppression trap.

**Assembly Mirror** (doc, https://cad.onshape.com/help/Content/Assembly/assembly_mirror.htm)
- Mirror plane: a plane, edge or planar face (implicit connector), or an explicit mate connector.
- Action **Transform**: moves a copy of the same part, for symmetric parts.
- Action **Derived**: makes an opposite-hand part in a new Part Studio tab with a "-Mirrored"
  suffix. A sub-assembly gets a new "<name>-Mirrored" assembly.
- Traps:
  - Mates are **not** recreated: the mirrored copy follows the original.
  - Mirror only fully constrained sub-assemblies.
  - No skip option.
  - Configuration tables in derived items are view-only.
  - Relevant to the team's swerve corners, where handedness matters.

## 3. Sub-assemblies, inserting, configurations, replace

**Insert dialog** (`i`; doc, https://cad.onshape.com/help/Content/Assembly/insert_parts_and_assemblies.htm)
- Tabs: **Current document / Other documents / Standard content**, then Part Studios /
  Assemblies.
- Other documents need at least one version. Pick a version from the version graph, or released
  items. Configured items show their inputs; set them, then press **Generate**.
- Clicking the Part Studio or Assembly name inserts all its contents. **"Insert entire Part Studio
  as rigid"** keeps it live, including new parts.
- The first instance lands with its Part Studio origin at the assembly origin. Later copies are
  offset slightly. Moving the cursor into the graphics area and clicking places it there.
- Desktop multi-insert: tick several items.
- Agent trap: keep the cursor in the dialog so the part lands at its origin. A stray graphics
  click places it elsewhere.
- Copy/paste of parts from a Part Studio into an assembly in the same document works (Ctrl+C,
  Ctrl+V).

**Sub-assembly behaviour**
- Sub-assemblies are **flexible by default**: their internal DOF carry up (forum 22027;
  https://cad.onshape.com/help/Content/Assembly/instances_list.htm).
- An assembly with 0 internal DOF and one part fixed shows as **rigid** (doc via search
  summary), and rigid sub-assemblies skip solving.
- **Lock**: hover the sub-assembly in the list, click the lock icon, or right-click
  **Lock/follow position to** a named position. This removes all its DOF in the parent
  (https://www.onshape.com/en/resource-center/tech-tips/optimize-large-assembly-performance-rigid-lock-subassembly).
- Fixing a sub-assembly *instance* in the parent is plain Fix on that instance.
- The help pages show no "Make flexible / Make rigid" command: rigidity comes from constraint
  state, Lock, or "insert as rigid" (Part Studios).

**Configurations** (doc, https://cad.onshape.com/help/Content/configurations.htm)
- Inputs: lists, checkboxes, configuration variables (for example a length). Configured features
  and parameters fill a table.
- Choose the configuration at insert. Afterwards, right-click the instance and choose **Change
  configuration** (doc, instances_list). The help pages do not say whether mates survive a
  configuration change. In practice they survive when the referenced faces persist (inferred).
- Saves: one tube or shaft Part Studio with a length variable, instead of N parts.

**Replace instance** (doc, https://cad.onshape.com/help/Content/Assembly/replace_instance.htm)
- Replaces selected or all instances of a part, sub-assembly, sketch or surface. The replacement
  can come from this document, other documents (workspace or version shown), or Standard
  content. There is a **Replace all instances** checkbox.
- Mates: "all previously associated mates reapplied". The mapping is not documented. Expect
  breakage if the new part lacks the referenced faces or connectors.

## 4. Mate connectors

Sources: https://cad.onshape.com/help/Content/mateconnector.htm ,
https://cad.onshape.com/help/Content/Assembly/assembly_mate_connector.htm

- **Explicit** connectors are made with the Mate connector tool (`ctrl+m`). They sit at the top
  level of the feature or instance list and are "selectable when creating a mate".
- **Implicit** connectors are inferred on hover while mating. They are listed under the first
  mate that uses them and "Cannot be selected from the Feature list".
- **Part Studio connectors.** Set **Owner entity = the part**, otherwise they do not come into
  the assembly. Owner-less ones, or ones owned by a sketch, are dropped (doc and forum 23277).
  Advantages: the Part Studio origin can be picked from the feature list, sketch geometry can be
  referenced, and the connector is reused on every instance in every assembly.
- **FeatureScript:**
  `opMateConnector(context, id, {"coordSystem": coordSystem(origin, xAxis, zAxis), "owner": qCreatedBy(...bodies)})`.
  The owner must be a body (forum 4922 and the "owner needs to be a solid body" thread). The
  connector is itself a body of type `BodyType.MATE_CONNECTOR`. To find its owner part later,
  `qOwnerBody` does not work (forum 13781).
- **Selecting part-owned connectors in an assembly.** The help pages describe picking them only
  in the graphics area (`k` toggles visibility). Visibility is set per tab. See section 0.2.
- **Assembly-made connectors:**
  - From the list: right-click instance, then **Add Mate connector to instance origin**
    (tech tip). This works in the graphics area or the Instances list.
  - In the tool, the Origin can be picked "in the graphics area or Instances list" (doc).
  - Placement can be "On entity" or "Between entities" (midpoint).
  - **Move**: X, Y, Z and Rotate, with expressions allowed. Also **Flip primary axis** and
    **Reorient secondary axis** (one quadrant per click). **Realign** sets the primary and
    secondary axes.
- Trap: an origin connector created inside a sub-assembly snapped to the parent origin after
  insertion (forum, search summary). Mate a part to it inside the sub-assembly so it stays put.

## 5. Derived and FeatureScript placement of library parts

**Derived (Part Studio feature)** (doc, https://cad.onshape.com/help/Content/derived.htm)
- Brings parts from another Part Studio or document, at a chosen version and configuration.
- **Locations** field: explicit or implicit connectors. The derived origin aligns to each one.
- **Placement**: Base origin, or **Base mate connector** (one of the source part's explicit
  connectors).
- **Include mate connectors** carries the source's explicit connectors over.
- Several instances can go in one Derived feature: edit each one's location with its connector
  icon.
- Trap: derived connectors are hard to hide (forum 4909).

**FeatureScript import and instantiator** (doc, https://cad.onshape.com/FsDoc/imports.html)
- Import another document's Part Studio, pinned to a version:
  ```
  Thing::import(path : "<docId>/<versionId>/<elementId>", version : "<microversion>");
  ```
  This exposes `Thing::build(configuration)`, which returns a context. Other documents are
  always version references, and a blue link icon offers updates. Same-workspace imports update
  live.
- Place it:
  ```
  var inst = newInstantiator(id + "inst");
  addInstance(inst, Thing::build, {"configuration": {"Length": 10 * inch}, "transform": T});
  instantiate(context, inst);
  ```
  Call `instantiate` once for all instances. **Yes, configured library parts can be placed by a
  coordinate transform in a Part Studio** (doc, and forum 17171: `"transform": toWorld(cSys)`).
- **User-picked Part Studio parameter**:
  ```
  definition.ps is PartStudioData;
  ```
  It has fields `buildFunction`, `partQuery` and `configuration`. Filter it with
  `PartStudioItemType.SOLID || PartStudioItemType.ENTIRE_PART_STUDIO`. `MaxNumberOfPicks` must
  be 1. Use `addInstance(inst, definition.ps, {"configurationOverride": {...}})`, and list the
  overridden inputs in `"ComputedConfigurationInputs"`.
- **Key trap:** with a direct `build` import use `"configuration"`; with `PartStudioData` use
  `"configurationOverride"`. Forum threads report silent fallback to the default configuration
  when the wrong key is used (forum 17162, 17171). Omitted inputs take their defaults.
- **Mate connectors of instanced parts are not included by default.** Add
  `qMateConnectorsOfParts(partQuery)` to the part query (doc).
- `isPartStudioData` is not mentioned in imports.html. Use `is PartStudioData` in the
  precondition. The full library page (library.html, instantiator module) was too long to
  read through the fetch tool. Check the exact overloads there.
- Payoff: an Axon layout (poses in mm) becomes one FeatureScript that places every COTS part. No
  mates. Version-pinned, which matches the team's pinned FRCDesignLib versions. This costs 0 API
  calls if pasted through the browser's Feature Studio (see memory: Onshape via browser).

## 6. Standard content (fasteners)

Source: https://cad.onshape.com/help/Content/Assembly/standard_content.htm
- Trigger: Insert (`i`), **Standard content** tab, then filter Standard / Category / Class /
  Component. Only ANSI, DIN, ISO and PEM.
- **Preselect holes first, then Insert.** This places one fastener per selected hole edge or
  face. **Preselecting a planar face puts one in every hole on it, "whether or not the size"**
  suits.
- **Auto-size** icon, then click a circular edge or cylindrical face. Bolts round **down**, nuts
  on a shaft round **up**. If nothing fits: "Unable to find matching size for selection."
- Holes made by the **Hole feature** pass on their fine or coarse thread. Otherwise the default
  is coarse.
- Each placed fastener gets a **Fastened** mate. Washers and nuts have two mates, so they stack:
  **Alt+Insert** places it closest to the selection (top), **Shift+Insert** furthest (bottom). A
  washer in the same hole as a bolt goes under the head.
- Trap: you cannot change Standard or Category later, only Size and Length (Edit standard
  content instance). Free and EDU plans can edit only part number and description in the
  metadata. Hole selection is still a 3D pick, but a single face pick covers a whole MAX-pattern
  face (wrong sizes included).
- Tech tip, multiple pieces:
  https://www.onshape.com/en/resource-center/tech-tips/tech-tip-inserting-multiple-standard-content-pieces

## 7. Checks, measure, BOM properties

- **Interference detection**
  (doc, https://cad.onshape.com/help/Content/View/interference_detection.htm). Open it from
  **Show analysis tools** (bottom right), then Interference detection. Or right-click an instance
  and choose **Check interference** (doc, instances_list).
  - Select two or more parts. A box select dragged left to right takes parts fully inside; right
    to left takes parts touching.
  - Options: **Include standard content**, **Show top level only**.
  - Results are listed with a bounding box size on hover.
  - **No clearance (minimum gap) check** is documented. Use Measure, or an `evDistance`
    FeatureScript in a Part Studio (forum).
  - Opening it from the menu clears selections. Using a shortcut keeps them
    (doc, analysis_tools).
- **Measure**: `[` opens the Measure dialog (doc, shortcuts).
- **Mass properties** has no detail in the fetched pages. It uses the part's material from Part
  Studio properties.
- **Section view**: `shift+x`.
- **Properties and BOM:**
  - FeatureScript `setProperty(context, {"entities": q, "propertyType": PropertyType.NAME | PART_NUMBER | DESCRIPTION | MATERIAL | APPEARANCE | EXCLUDE_FROM_BOM | CUSTOM, "value": v})`.
    Properties can be set but not read back.
  - Precedence: FeatureScript first, then values set in the properties dialog, then the
    Configured Part Properties table, which wins. A manual value blocks the FeatureScript value
    until it is reset (forum 8872, 9274, 22043).
  - Part properties flow into the assembly BOM as ordinary part properties (inferred: the BOM
    help page did not load).
  - Revision comes from Release management, not from `setProperty`.
  - Standard content brings its own part number and description.

## 8. Shortcuts and list tricks

Source: https://cad.onshape.com/help/Content/shortcut_keys.htm
- Views: `shift+1` Front, `shift+2` Back, `shift+3` Left, `shift+4` Right, `shift+5` Top,
  `shift+6` Bottom, `shift+7` Iso. `f` fits. `n` makes the selected face normal to the screen
  (press again for the reverse).
- `i` Insert. `m` Fastened mate. `ctrl+m` Mate connector. `k` shows connectors. `j` shows mates.
  `h` Show-mates mode. `shift+s` Snap mode (assembly). `alt+c` search tools.
- `y` hides. `shift+y` shows hidden. `shift+i` isolates. `shift+t` makes transparent.
  `shift+x` section view. `[` Measure. `space` deselects.
- **Instances list filter** (doc, instances_list). Type a name, or use colon tokens: `:part`,
  `:assembly`, `:mate`, `:matelimits`, `:item`, `:folder`, `:errors`, `:warnings`, `:suppressed`,
  `:hidden`, `:shown`. They combine, for example `:mate :errors`. This is cheap verification for
  the agent.
- **Go to item in list**: right-click in the graphics area. Clicking in the graphics area
  highlights the item in the list.
- **Isolate the two instances** you are mating (`shift+i`) before any unavoidable 3D pick. This
  cuts wrong picks.
- **Name mates as you go** (forum advice). The list's Rename makes later edits addressable by
  name.

## 9. Folders in the Instances list

Source: https://cad.onshape.com/help/Content/Assembly/instances_list.htm
- Click the **New folder** icon at the top of the list, or select instances and right-click
  **Add selection to folder**. Folders can nest. Creating and editing folders is desktop only.
- Suppressing a folder suppresses it as one item. Members keep their own suppression state.
- **Delete** removes the folder *and its contents*. **Unpack folder** keeps the contents.
- Mates can be put in folders, but only inside Mate features.
- Agent trap: use Unpack, never Delete, to remove a folder.
- The `:folder` filter token lists folders.
- **Unfix all** also reaches into folders, patterns and replicates.

## 10. Configurations driving a custom feature (2026-12-08)

- A Part Studio's list configuration input can drive a custom feature's enum parameter: "Configure Part Studio",
  add the rows, then "Configure features", pick the feature, click its parameter, Done. Each row's cell is a
  searchable dropdown of the enum's values.
- The selector sits above the feature list; a switch regenerates the feature (about 40 s with 15 sweeps).
- Same-document imports follow commits: committing the imported Feature Studio rewrites the importer's microversion.

## Sources

- Help:
  - https://cad.onshape.com/help/Content/Assembly/mates.htm
  - https://cad.onshape.com/help/Content/Assembly/assembly_mate_connector.htm
  - https://cad.onshape.com/help/Content/mateconnector.htm
  - https://cad.onshape.com/help/Content/Assembly/instances_list.htm
  - https://cad.onshape.com/help/Content/Assembly/group.htm
  - https://cad.onshape.com/help/Content/replicate.htm
  - https://cad.onshape.com/help/Content/Assembly/assembly_linear_pattern.htm
  - https://cad.onshape.com/help/Content/Assembly/assembly_circular_pattern.htm
  - https://cad.onshape.com/help/Content/Assembly/assembly_mirror.htm
  - https://cad.onshape.com/help/Content/Assembly/insert_parts_and_assemblies.htm
  - https://cad.onshape.com/help/Content/Assembly/replace_instance.htm
  - https://cad.onshape.com/help/Content/configurations.htm
  - https://cad.onshape.com/help/Content/derived.htm
  - https://cad.onshape.com/help/Content/Assembly/standard_content.htm
  - https://cad.onshape.com/help/Content/View/interference_detection.htm
  - https://cad.onshape.com/help/Content/View/analysis_tools.htm
  - https://cad.onshape.com/help/Content/shortcut_keys.htm
- FsDoc:
  - https://cad.onshape.com/FsDoc/imports.html
  - https://cad.onshape.com/FsDoc/library.html
- Tech tips:
  - https://www.onshape.com/en/resource-center/tech-tips/mate-connector-origin-reference
  - https://www.onshape.com/en/resource-center/tech-tips/optimize-large-assembly-performance-rigid-lock-subassembly
  - https://www.onshape.com/en/resource-center/tech-tips/auto-size-standard-content
- Forum:
  - https://forum.onshape.com/discussion/22027/dealing-with-subassemblies-in-an-assembly
  - https://forum.onshape.com/discussion/23277/custom-mate-connectors-not-coming-over-to-assembly
  - https://forum.onshape.com/discussion/13781/given-a-mate-connector-how-do-you-find-the-owner-body-for-it
  - https://forum.onshape.com/discussion/4922/crash-course-on-opmateconnectors
  - https://forum.onshape.com/discussion/17171/configuration-override-in-instantiator
  - https://forum.onshape.com/discussion/17162/configurations-in-feature-script
  - https://forum.onshape.com/discussion/8074/
  - https://forum.onshape.com/discussion/8872/how-to-get-the-part-number-with-featurescript
  - https://forum.onshape.com/discussion/9274/can-we-use-fs-to-set-the-exclude-from-bom-property
  - https://forum.onshape.com/discussion/4909/impossible-to-hide-mate-connector-of-derived-part-in-part-studio
