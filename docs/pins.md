# COTS pins (FRCDesignLib)

The library Part Studios the team uses, at fixed versions. Import one into a Feature Studio with the
import dialog (Other documents, paste `https://cad.onshape.com/documents/<document>/v/<version>/e/<element>`):
it writes the `import(path, version)` line with the microversion. Configuration keys are the inputs' FeatureScript
IDs; a list value is `<NS>::<ID>_conf.<option id>`. Microversions found so far are listed under the table.

| Part | Part number | Document | Version | Element | Kind | Configuration |
|---|---|---|---|---|---|---|
| Kraken X44 | WCP-0941 | `15710549e439233462c28b22` | `d30a4e26d86f871b72651e91` | `a34a21b2bfa0e199c0b98c91` | `partstudio` | `Include_Back_Cap=true;List_8SlhIsDr34jl3l=Default;Simplified_Model=true` |
| Kraken X60 | WCP-0940 | `15710549e439233462c28b22` | `d30a4e26d86f871b72651e91` | `1dc57d78f0c1662b9387c89f` | `partstudio` |  |
| SDS MK5n swerve module, layout A |  | `698e922b5304f1d6a2b06339` | `e135cc530403ab0d63edd718` | `b0de6e64ae93a2d955f5c9a2` | `assembly` |  |
| SDS MK5n swerve module, layout B |  | `698e922b5304f1d6a2b06339` | `e135cc530403ab0d63edd718` | `b0de6e64ae93a2d955f5c9a2` | `assembly` | `List_wyMvaEnHstXiqn=B` |
| #10-32 screw (generated: button, flat, socket heads; all lengths) | per configuration, e.g. WCP-0252 (3/8 in button), WCP-2240 (1-7/8 in button) | `77461d97ef7c9d816f0c7351` ("Fasteners", V124) | `9dc50e5092e6c52392b34c02` | `33a58862fedc0f265077f7dd` | `partstudio` | `vendor=WCP;size=NO_10_32;head=BUTTON;finish=BLACK;length=IN_1_875` |
| #10-32 nut (generated) | 90631A411 (Nylock) | `77461d97ef7c9d816f0c7351` ("Fasteners", V124) | `9dc50e5092e6c52392b34c02` | `7ea1af35e52d2ba86db5870a` | `partstudio` | `size=NO_10_32;type=NYLOCK` |
| REBUILT 2026 official field, "FE-2026: REBUILT Playing Field" top-level assembly (V7, 2026-02-26; same pin as Cerebellum's `game.yaml`; origin = field centre on the carpet) |  | `8a691e28680da30504859fce` | `889972710f0061d31c1296df` | `f4e47c668796f504844c94a0` | `assembly` |  |
| KrayonCAD (V108, 2026; the concept library, Assemblies only, inserted through FRCDesignApp; its Part Studios are in a document we can't open, so FeatureScript can't import it: `docs/decisions.md`, "Block CAD"). Element: Variable Hood Shooter |  | `3b1327a7833c100083f0c653` | `1d3f1baa433a509f7f53e673` | `e5a44e147d6c62f3150fdc90` | `assembly` | `Flywheel_Diameter=4 in;Ball_Diameter=7 in;Ball_Compression=0.5 in;MaxAngle=60 deg;MinAngle=15 deg;Shooter_Width=7 in;Hood_Roller_Diameter=1 in` |
| Flanged bearing, 1/2 in hex bore, 1.125 in OD x 0.313 in WD (WCP) | WCP-0783 | `836cd26e60025118646fa104` | `012dfd9839386d9ff4af51d2` | `9fe8615fbcd734feb310f8f1` | `partstudio` | `List_ov2tlpSsgPV0v3=West_Coast_Products;List_RoqEXBA4BSMIR1=_0_375__ID_x_1_125__OD_x_0_375__WD` |

Imports made (microversions):

- Flanged bearing (WCP-0783): `import(path : "836cd26e60025118646fa104/012dfd9839386d9ff4af51d2/9fe8615fbcd734feb310f8f1", version : "0eacb182c42f76b9e916c0f1")`
- Kraken X44 (WCP-0941): `import(path : "15710549e439233462c28b22/d30a4e26d86f871b72651e91/a34a21b2bfa0e199c0b98c91", version : "6adf3538bca1b04a38578014")`
- Screw (Fasteners V124): `Screw::import(path : "77461d97ef7c9d816f0c7351/9dc50e5092e6c52392b34c02/33a58862fedc0f265077f7dd", version : "9751848c2174835e93950214")`
- Nut (Fasteners V124): `Nut::import(path : "77461d97ef7c9d816f0c7351/9dc50e5092e6c52392b34c02/7ea1af35e52d2ba86db5870a", version : "c85b276c6012033f00c20052")`
- Kraken X60 (WCP-0940, "Kraken X60 Part Studio"): `X60::import(path : "15710549e439233462c28b22/d30a4e26d86f871b72651e91/1dc57d78f0c1662b9387c89f", version : "93f98811d4bb92ae23b8a78a")`
- Our motor placer (Feature Studio "Motors" in AI Design, `featurescript/motors.fs`):
  `Motors::import(path : "3b7220cbcd13f31015e2ac67", version : "71876f39d43f811e904aa2c1")`
- Our fastener placer (Feature Studio "Fasteners" in AI Design, `featurescript/fasteners.fs`; same
  document, so the dialog's "Current document" tab writes it; re-import after changing it):
  `Fasteners::import(path : "f868de46b83ab77a397b980f", version : "f5fa91bcf229c7021ef549c5")`
- FRCDesign's generators (as `placer_test.fs` and `intake_otb.fs` call them):
  - Robot shaft v3.0.1: `Shaft::import(path : "00dd11dabe44da2db458f898/48772b4e7edf451f48ee2031/b1351a2be9415e873eb0b5a8", version : "6fde858300af0c352e3c04f4")`
  - Robot spacer v0.4.0: `Spacer::import(path : "00dd11dabe44da2db458f898/7a9ea83c213dbac23f1b3651/18825381b1e4a193b5448a79", version : "15d0ef12158c58ca43e46a89")`
  - Robot pulley v1.1.1: `Pulley::import(path : "00dd11dabe44da2db458f898/7a861538f7c1a0fb91068b76/6ee1babe7f56dc1439271f45", version : "ec2d8e8f66f35503a8487821")`

- FRCDesign's Robot belt (`frcBeltCalculator`, called by `belts.fs`): the import dialog took the backend document's
  version "Retainers - v1.0.1" (`7f2dddafcafb4b68dc203f99`), not the pulley's `7a861538...`; two versions of one
  document import side by side. `Belt::import(path : "00dd11dabe44da2db458f898/7f2dddafcafb4b68dc203f99/8fce00629c71b941d2d87732", version : "916503bd82be603e21704257")`.
  The published `robotBeltUi.fs` is newer than `.cache`'s: it requires a hidden `isCustomBeltWidth` (pass false);
  its text is in `.cache/frcdesign_published/`.

## Cortex Library (current, 2026-12-09)

"Cortex Library" `37cb9ebabbd2a1ca1883ba26` (workspace `10cdc8031f74146502786752`, FRC Team 5712) is a copy of the old
library's clean workspace, made when the old one could not lose a version that still held the removed 2025 robot
studios (Onshape's web UI cannot delete a version). Concepts and robots in other documents import it **at a version**
(the import dialog: Other documents, paste `https://cad.onshape.com/documents/37cb9ebabbd2a1ca1883ba26/v/<version>`,
Feature Studios, click each).

**Current version: L1.0 "clean library"** `1d876debf74cb51eb3866725` (2026-12-09). Use it for every new import; a
microversion is read from the import dialog when a concept needs one. Make the next version at a milestone only
(before kickoff, at the start of detail), named L1.1, L1.2...

| Tab | Type | Element |
|---|---|---|
| Archetypes | Feature Studio | `261b42bd0af409b257a5db40` |
| Motors | Feature Studio | `5526c4e36e073c2673ef42ee` |
| Fasteners | Feature Studio | `bb56c3afff2a453e9074d140` |
| Belts | Feature Studio | `381dbcb0cff9222e5973c2dc` |
| Intake OTB | Feature Studio | `f9d04336228ebb1f2a4869ae` |
| Shooter Detail | Feature Studio | `51f12c145b5e1a1c847504ab` |
| Bench C1 (archetype bench) | Part Studio | `11e5bd2298e95a0d1eb090fb` |
| Joint Bench | Part Studio | `3d8e083881ef3facfac903be` |
| Belt Bench | Part Studio | `9095b5e6422f5734ba7bcbc3` |
| Intake Detail | Part Studio | `df4cfa93dfc9321f6b062a0a` |
| Shooter Bench | Part Studio | `a37c6be9bfcfc549bec9a40f` |

The feature files in `featurescript/` still hold the old library's workspace microversions in their same-document
imports; Onshape rewrites them in the new library, so read the moved lines back after the first commit there
(`cx.microversions()` from a Part Studio lists every studio that defines a feature; Fasteners defines none).

## Old Cortex Library (retired 2026-12-09, `8fa6f01de0a747cbdbdb4ad9`)

Sent to Onshape's trash. Its version C0.5 still held the removed 2025 robot studios; C0.1 to C0.4 did not.
library when that concept is rebuilt. Everything below is the old library's record, kept because the repo's feature
files and the pins test refer to these versions.

### Old library: Phase C part 0, 2026-12-06

"Cortex Library" (`8fa6f01de0a747cbdbdb4ad9`, workspace `e2a6bb6318947337cc46ecb2`, FRC Team 5712) holds the shared
FeatureScript, one Onshape version per release. Concepts and robots in other documents import it **at a version**
(the import dialog: Other documents, paste `https://cad.onshape.com/documents/8fa6f01de0a747cbdbdb4ad9/v/<version>`,
Feature Studios, click each). An element's microversion is the same in the workspace and in a version made from it.

Retired 2026-12-08: Archetypes P4 / P5 / P6, Joint Bench P4 / P5 / P6.

| Feature Studio | Source | Element |
|---|---|---|
| Archetypes (the concepts in game documents import it at C0.5) | `archetypes/archetypes.fs` | `2e201f2b15e0fabe47e264e4` |
| Motors | `motors.fs` | `da7368015b88f1621cad03fe` |
| Fasteners | `fasteners.fs` | `147e5dedb68e9fff69d618c1` |
| Belts | `belts.fs` | `5ef4f66bb9639f0138a34c45` |
| Intake OTB | `intake_otb.fs` | `2d783ceed3edb51b1aec2f6d` |
| Shooter Detail | `shooter_detail.fs` | `ca937c01b7385f0d92eb95c8` |

Part Studios: "Bench" and "Bench C1" (the archetype bench: 31/31 at C0.2, 40/40 at C0.3, 26/26 at C0.4), "Belt Bench"
(5/5), "Intake Detail", "Shooter Bench". Deleted at C0.4 (2026-12-07, the lead): the staged robot ("Robot Detail",
"Trench Robot", "Trench Robot Shooter", "Frame Detail"), "Trench Detail", the empty "Part Studio 1" and "Assembly 1".

Versions:

  `export import(path : "8fa6f01de0a747cbdbdb4ad9/1ec803c40f03fe0a91b3009d/2e201f2b15e0fabe47e264e4", version : "f0143a97a4feccd79717980c")`.
  Intake OTB at C0.1: `bdb9ada2e85f8cbcdf4a6d44` (no belt).
- **C0.2** `0e6700cc0ad2b90b879c7e8b` (adds Belts; Intake OTB with its belt). Import lines:
  - Archetypes `"8fa6f01de0a747cbdbdb4ad9/0e6700cc0ad2b90b879c7e8b/2e201f2b15e0fabe47e264e4"` @ `f0143a97a4feccd79717980c`
  - Motors `"8fa6f01de0a747cbdbdb4ad9/0e6700cc0ad2b90b879c7e8b/da7368015b88f1621cad03fe"` @ `f929807614bd232e9d09cb9e`
  - Fasteners `"8fa6f01de0a747cbdbdb4ad9/0e6700cc0ad2b90b879c7e8b/147e5dedb68e9fff69d618c1"` @ `8d4f38ac6b94f46fad327043`
  - Belts `"8fa6f01de0a747cbdbdb4ad9/0e6700cc0ad2b90b879c7e8b/5ef4f66bb9639f0138a34c45"` @ `1065054c74915d0955540a48`
  - Intake OTB `"8fa6f01de0a747cbdbdb4ad9/0e6700cc0ad2b90b879c7e8b/2d783ceed3edb51b1aec2f6d"` @ `60168c97265f116e0a783d3b`
- **C0.3** `50e5db989ad1d9c37cda8a66` (Phase C part 1, 2026-12-07: the archetype looks; Archetypes changed, the rest
  `concepts/turrets.fs` (Spike C0 Feature Studio 4, moved off Spike C0's copy):
  - Archetypes `"8fa6f01de0a747cbdbdb4ad9/50e5db989ad1d9c37cda8a66/2e201f2b15e0fabe47e264e4"` @ `2c3d85b132f9d9ce664d102c`
- **C0.4 "lean"** `85799366e7af09a5cc979994` (2026-12-07, `docs/plan.md` phase 1: no turret, spindexer or cross hopper
  "Trench C0.4 lean" `afe94999f0ec2dff3104b24f`, run in Part Studio "Trench C0.4 run" `40c64fdd8640380689a4f5a5`;
  - Archetypes `"8fa6f01de0a747cbdbdb4ad9/85799366e7af09a5cc979994/2e201f2b15e0fabe47e264e4"` @ `0fd9f0c2d96ec7498c653d7e`
  - Intake OTB `2d783ceed3edb51b1aec2f6d` @ `b03b82985ba79aa7e33af1be`; Motors, Fasteners, Belts as at C0.2
  - Shooter Detail `ca937c01b7385f0d92eb95c8` (its microversion: read it from the import dialog when a concept needs it)

- **C0.6** `36ba0cc8c94c3d5fc3950ad2` (2026-12-09) cleaned the old workspace; superseded by the new library's L1.0.
- **C0.5** `678985e5913d5f0517f3b304` still contains the removed Reef concept studios. Do not import it.
- **C0.5 "game-agnostic"** `678985e5913d5f0517f3b304` (2026-12-08, the lead's milestone: Joint Bench 36/36 after
  `rig_bodies_on_links` became a placement check, Bench C1 26/26).
  Import lines: element ids as in
  the table above, version `678985e5913d5f0517f3b304`; microversions are the workspace's at this version (read them
  from the import dialog when a concept needs one). Microversions at C0.5 (read from a Part Studio, 2026-12-08):
  - Archetypes `2e201f2b15e0fabe47e264e4` @ `9f5b24478aff050f1aa451ff`
  - Intake OTB `2d783ceed3edb51b1aec2f6d` @ `f357881d8c1111e1d7f2ec9a`
  - Shooter Detail `ca937c01b7385f0d92eb95c8` @ `d18dceabc0aacd6c76131633`
  - Motors `da7368015b88f1621cad03fe` @ `f929807614bd232e9d09cb9e`; Belts `5ef4f66bb9639f0138a34c45` @ `1065054c74915d0955540a48`
  A game document's concepts import Archetypes as
  `export import(path : "8fa6f01de0a747cbdbdb4ad9/678985e5913d5f0517f3b304/2e201f2b15e0fabe47e264e4", version : "9f5b24478aff050f1aa451ff")`.

Imports inside the library workspace (same document, "Current document"; the pins test needs each listed): Archetypes
`2e201f2b15e0fabe47e264e4` @ `96b0735af4a36f0283f8e705`; Intake OTB `2d783ceed3edb51b1aec2f6d` @ `5de6dae5674cee38e8120e86`.
Everything outside the library pins a version.

Inside the library at C0.2 (same document, "Current document" writes them):
`intake_otb.fs` imported Archetypes `2e201f2b15e0fabe47e264e4` @ `f0143a97a4feccd79717980c`, Motors
`da7368015b88f1621cad03fe` @ `f929807614bd232e9d09cb9e`, Fasteners `147e5dedb68e9fff69d618c1` @
`8d4f38ac6b94f46fad327043`, Belts `5ef4f66bb9639f0138a34c45` @ `1065054c74915d0955540a48`.

**Inside the library the studios import each other by workspace** (decided 2026-12-07): an element-only path at the
workspace's microversion, which Onshape rewrites by itself when the imported studio is committed. The version can't be
left out: `import(path : "<element>")` alone doesn't parse ("mismatched input ')'", 2026-12-07). At C0.4
`intake_otb.fs` and `shooter_detail.fs` import Archetypes @ `0fd9f0c2d96ec7498c653d7e`, and `shooter_detail.fs`
imports Intake OTB @ `b03b82985ba79aa7e33af1be`. After a commit, read the moved line back into the file
(`cx.microversions()` from a Part Studio lists every studio that defines a feature; Fasteners defines none).

Releasing: push the changed files (`cx.push`), re-import any studio that imports a changed one, run the benches
(`cx.run`), then "Create version" (C0.n) and add its lines here.

In "Cortex Concept Spike C0" (`7f6aaea9a5efda226b1ac1a4`; same document, so "Current document" writes them).
**Superseded by the library** (Phase C part 0): Feature Studios 2, 5, 6, 7 are Phase B's copies, kept so Phase B's Part
importing the library; its runs are Part Studios "Trench C0.1 run", "Trench timed run", "Trench timed run 2".

- The archetypes (Feature Studio 2, `archetypes/archetypes.fs`): `7faf499f2b6f53874ade25c5` at
  `fd84fe1539595249b3aae123` (Phase B part 3, `intakeBuild`; `intake_otb.fs`), `aec8833a7a5305f499b05043`
- The shared placers, pushed here because "AI Design" has no version since "Start" and a Feature Studio can only
  be imported from another document at a version (Phase B part 3, 2026-12-06): `motors.fs` as Feature Studio 6,
  `Motors::import(path : "5734e6955f1b17982df84492", version : "482e5f0dfd1f6e56d9f33ce4")`; `fasteners.fs` as
  Feature Studio 7, `Fasteners::import(path : "5bbabaae7d9bdb5a45daaa1e", version : "61f229e65e53a8de1b9b3946")`.
  Same source as AI Design's; push both places after a change. `tests/test_pins.py` checks every import is here.

Fastener configurations (read from the Part Studio's configuration panel, `data-parameter-id`; the
option ids are FRCDesign's enum keys, robot-education/robot-code `fastenerTables.py`):
- Screw: `vendor` (`WCP`, `MCMASTER`, `REV`, `ANDYMARK`, `GENERIC`), `size` (`NO_10_32`, ...), `head`
  (`BUTTON`, `FLAT`, `SOCKET`), `finish` (`BLACK`, `ZINC_PLATED`, `STAINLESS`, ...), `length`
  (`IN_0_375`, `IN_1_875`, `IN_2`: "IN_" + the length in inches with "." as "_"). A combination the
  vendor doesn't make fails at regeneration: WCP has no #10-32 flat head ("Invalid enum option: FLAT
  selected for parameter: head").
- Nut: `size` (`NO_10_32`), `type` (`NYLOCK`, `THIN_NYLOCK`, `HEX`, `THIN_HEX`, `SQUARE`).
- The same document holds older per-size studios ("#10-32 Bolt (WCP)", "#10-32 Nut", with `List_...`
  ids): not used. FRCShaper inserts from "FRCDesignLib Test Library" (`b82fec8aded5d7a705a3d658`,
  version "Fasteners test - main 6f4ef88"), a test branch: not pinned.

Part frames (where each part sits in its own Part Studio, needed for the placer transform):

- Flanged bearing: body z 0..0.25 in, flange face at z 0.25 facing -z, axis z.
- Kraken X44 / X60: front face at z 0, pilot r 0.375 in, shaft along +z. Face holes (motor test,
  2026-12-05): both have 11 tapped #10-32 holes 30 deg apart with none on the local +x; the X44's on
  a 1.375 in circle, the X60's on 2.0 in. Bolts at 0/90/180/270 deg need a 30 deg turn
  (`cxMotor` finds it).
- Kraken X44 face holes: 11 x #10-32 on the 1.375 in circle, 30 deg apart, 0.25 in deep, **none on
  its local +x**. A plate with bolts at 0/90/180/270 deg needs the X44 turned 30 deg about its axis
  (`coordSystem(face, vector(cos 30, 0, sin 30), axis)` for a plate in x-z). `cxMotor` prints
  `face_holes 14` for the X44 and 13 for the X60: the 11 on the bolt circle plus the cylindrical faces
  near the pilot (r 0.61 and 0.62 in on the X44, 0.75 in on the X60); only the bolt circle is used.
- Screw: axis on z, shank toward -z; button and socket heads have z 0 under the head (head 0.102 in
  high, 0.375 in across for #10 button), a flat head has its top at z 0 (0.411 in across, 82 deg).
- Nut: bearing face at z 0, body toward +z (#10-32 Nylock 0.2344 in high).
