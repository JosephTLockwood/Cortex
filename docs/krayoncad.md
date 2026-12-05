# KrayonCAD, explored (Phase A part 0, 2026-12-05)

The decision gate before the hopper / indexer archetype: is KrayonCAD the archetype body, a layer on top
of our blocks, or a visual reference? Tested in the lead's document "Cortex Concept Spike C0", new tab
**Assembly 2** (the spike's own tabs and Feature Studio 2 were not changed). Driven with Claude in Chrome, no
API or REST calls. About 60 browser calls and 30 minutes, including finding the library document.

## 1. What it is

| Question | Answer | Source |
|---|---|---|
| Publisher | The "KrayonCAD Team": Nick Kremer (3512) original idea and developer, many contributors | [frcdesign.org/resources/krayoncad](https://frcdesign.org/resources/krayoncad/), [Chief Delphi announcement](https://www.chiefdelphi.com/t/announcing-krayoncad-a-robot-planning-library-for-onshape/444484) |
| License | **Not stated** on either page. It is a public Onshape document (522 copies, 77,343 views shown in its header) | same |
| Intent | "simply the first step to CADing your robot", "not a replacement for traditional CADing" nor for sketches checking height, extension and interference | announcement, first post |
| Version | **V108** in Onshape; the forum's latest release note is 1.3.10 (2026-02-02: symmetrical swerve on non-square chassis). 1.3.00 (2026-01-19) added the 2026 fuel piece, MK5n and other modules, bumpers to the 2026 rules | posts #182, #187 |
| Where | Document "KrayonCAD", `3b1327a7833c100083f0c653`, version `1d3f1baa433a509f7f53e673` (V108). Searching Onshape's public documents for "KrayonCAD" returns dozens of teams' copies with the same name; the real one has the green logo and versions. Reached here through FRCDesignApp's insert, then "Open linked document" | Onshape |
| How to insert | FRCDesignApp (already installed in the team's Onshape, no prompt): FRCDesignLib tab, search "krayon", the sliders icon shows the configuration, **Insert** places it, already pinned to V108 | tried |

**Mechanisms in V108** (FRCDesignLib's search, 23 entries; the document's tabs agree): Clearance Zone, Generic
Game Object, Generic Structure Piece, Generic Belt, Generic Frame, Generic Googly Eye, Ball Tunnel, Arm
Segment, Elevator, Fixed Hooded Shooter, Variable Hood Shooter, Four Bar Intake, Slap Down Intake, Linear
Slide Intake, Roller Claw, Horizontal Roller, FRC Game Piece, Kitbot, Pinkarm / Telescoping Climber,
Spindexer, Swerve, Turret, WCD. **No hopper as such**: Spindexer and Ball Tunnel are its indexers.

**How it's built.** The library document holds **only Assemblies** (one per mechanism, plus a "Generic
Objects" folder and a placeholder Part Studio named "GO TO ASSEMBLIES"). Each Assembly nests another
Assembly from a **second document we can't open**: "Open linked document" on Variable Hood Shooter's inner
"Adjustable Hood Shooter V2" gives "Resource does not exist, or you do not have permission to access it".
Variable Hood Shooter = Adjustable Hood Shooter V2 (parts "Fixed Hood Shooter" and "Hood") with mates
Fastened 1, Revolute 1 (the hood) and one mate connector, **"Mounting"**, fastened to the top Assembly.

**Configuration inputs read** (FRCDesignApp's hover card; the IDs are from the configured URL):

| Entry | Inputs (defaults) |
|---|---|
| Variable Hood Shooter | `Flywheel_Diameter` 4 in, `Ball_Diameter` 7 in, `Ball_Compression` 0.5 in, `MaxAngle` 60 deg, `MinAngle` 15 deg, `Shooter_Width` 7 in, `Hood_Roller_Diameter` 1 in, Hood Roller (list: No Hood Roller, ...) |
| Spindexer | Game Piece Diameter 5 in, Game Piece Count 5, Ball Spacing 1 in, Outer Height 4 in, Inner Height 6 in, Fin Toggle, Fin Height 2 in |
| Swerve | Length 26 in, Width 26 in, four bumper gaps, Bumper Height 4.5 in, Bumper Width 3.125 in, Bumper Ground Clearance 2.5 in, Module Type (REV MAXSwerve default; MK5n listed in 1.3.00), Swerve Corners, Team Number, four frame cutouts |
| Roller Claw | Wheel Diameter 2 in, Num. Wheels 2, Length Between Wheel Diameters 2.5 in, Angle Between Arms 110 deg, Width Between Arms at Base 4 in, Base Tube (1x1 Boxtube) |

## 2. Inserted through FRCDesignApp

Assembly 2 in the test document: Variable Hood Shooter inserted in **one click** ("Successfully inserted
Variable Hood Shooter"), no install or access prompt. Reference manager: KrayonCAD V108, newer versions for 0
documents. Pinned in `docs/pins.md`. Then "Change configuration...", Shooter Width 7 -> 21 in (three
lanes), Generate: rebuilt in about 8 s and the instance followed. Left in Assembly 2 at 21 in.

## 3. Probes

| Probe | Result |
|---|---|
| Sizes from inputs? | **Yes**, per mechanism (tables above). Only the inputs the authors chose: no hood angle *setting* (only its min / max), no axle position, no exit point, no motor or reduction |
| Connectors at piece entry / exit and mount? | **Mount only**: one mate connector "Mounting" on the shooter. Nothing where a piece enters or leaves. No `handoff_in` / `handoff_out` / `exit` |
| Mass or materials? | **No**. Mass properties on the instance: volume 174.76 in^3, mass blank, "One or more parts do not have a material defined" |
| Can our FeatureScript use it? | **No.** The Feature Studio import dialog on KrayonCAD V108 lists one Part Studio, the "GO TO ASSEMBLIES" placeholder; the import dialog has no Assemblies tab; the real Part Studios are in a document we can't access. So neither the instantiator nor Derived can reach its geometry, and nothing can be pinned below the Assembly level |
| Measurable for `CX` lines? | **Not by code.** FeatureScript runs in Part Studios, and the geometry is only in Assemblies. A student could measure it with Onshape's measure tool, by hand, each time |
| Sensible when the pose changes? | Poses are **mates** (the hood is a Revolute between its min and max angles). Dragging a mate doesn't run FeatureScript, so no check would follow a pose change; our concept uses a `pose` parameter for exactly that reason (`concept_plan.md`, live loop limits). Its own known issue: a configuration change that adds or removes parts can break mates to it |

## 4. Compared with our archetypes on frame + intake + shooter

| | KrayonCAD | Our archetypes (`archetypes.fs`) |
|---|---|---|
| To a rough robot | About 3 browser calls an insert + configure, plus a Fasten per mechanism to place it (its "Mounting" connector to the frame): roughly 20 to 30 calls for three mechanisms, all clicks and 3D picks | About 35 calls for the whole first run (archetypes written, 5 pushes); a new concept is one feature with numbers, no 3D picks |
| How it reads to students | **Better.** Clean, coloured, recognisable mechanisms, browsable with thumbnails; students already know it from Chief Delphi | Blocks that read as mechanisms, plainer |
| Numbers students can change | The authors' inputs (above), per instance, through a dialog | Every input we chose, including hood settings, axle and exit positions, motors and reductions, from one "Cortex concept" feature and a pose dropdown |
| Checks that still run | **None** of ours: no reach (no exit point or direction), no hand-off (no connectors), no height / overhang by code, no mass. Interference by hand in the Assembly | Reach, hand-off, start height, overhang, mass and CG, refused hood settings, all printed as `CX` lines and posted to `fly --watch` |
| Rough to detailed | Delete and redraw: nothing to keep, the geometry is a sealed library | Same connector names in block and detail, replaced one subsystem at a time (`concept_plan.md`) |

## 5. Recommendation: (c) our blocks, KrayonCAD as a visual reference

(a) is impossible as things stand: FeatureScript can't import or measure Assemblies, and KrayonCAD's Part
Studios are in a document we can't open. (b) would mean two models of the same robot kept in step by hand.
KrayonCAD's sizes are set in an instance dialog and ours in a feature, so nothing links them. Its parts have
no connectors where a piece moves and no mass, so the Assembly layer would add looks but none of the checks.

So:

- **Archetypes stay our own FeatureScript blocks**, as built in step 3. The hopper / indexer (part 1) is next.
- **Borrow KrayonCAD's look and inputs.** Its Spindexer inputs (piece diameter, count, spacing, heights) and
  Ball Tunnel are a good parameter set for our hopper / indexer. Its colours and shapes are a good target for
  how our blocks read.
- **Students can still use it**: for a five-minute sketch in a separate Assembly, before anything goes into
  "Cortex concept". It is never the concept of record, because no check runs on it.
- **Revisit if** the KrayonCAD Team publishes the Part Studios (then the instantiator could place them inside
  our archetypes and we could add our connectors and `CX` lines on top: option (a)).

**Decided 2026-12-05 by the lead: (c).** KrayonCAD is not used; archetypes are our own blocks.
