# Pins: library imports at fixed versions

Every import in `featurescript/` is pinned to a version and its microversion is listed here (`tests/test_pins.py`
checks). To import: the Feature Studio's import dialog, "Other documents", paste
`https://cad.onshape.com/documents/<document>/v/<version>/e/<element>`; it writes the `import(path, version)` line.
Configuration keys are the inputs' FeatureScript IDs; a list value is `<NS>::<ID>_conf.<option id>`.

## Cortex Library

"Cortex Library" `37cb9ebabbd2a1ca1883ba26` (workspace `10cdc8031f74146502786752`, FRC Team 5712) holds our shared
Feature Studios and their benches, no game. It is **public** (2026-12-13: all Onshape users can view, copy, link
and export), so any team's documents can import it; anything put in it is public too. Game and robot documents import it **at a version**: import dialog,
Other documents, paste `https://cad.onshape.com/documents/37cb9ebabbd2a1ca1883ba26/v/<version>`, Feature Studios.

**Current version: L1.9** `ad8e081cb40b4c1a80ce5f7f` (2026-12-21): `cxSay` (R1): every concept and bench `CX` line is also kept in the studio's `cxLines` variable, so `cx.runRest` / `cx.cxLines` read them back in one REST call. Geometry unchanged: Archetypes pushed from main (the library's matched main's L1.8 file exactly before), Onshape moved the in-library imports of Archetypes, Intake OTB and Elevator Detail (read back into the files); every studio's part count as at L1.8 (read over REST from both versions), every bench feature OK; Bench C1 35/35 twice (244 lines, 22 warnings: twice `c1f_archetype_bench_cx.txt`'s 122 and 11), Joint Bench 41/41 twice (394 lines, 18 warnings: twice the recorded 197 and 9); Shooter Bench its squeeze warning per copy. A concept imports Archetypes as
`export import(path : "37cb9ebabbd2a1ca1883ba26/ad8e081cb40b4c1a80ce5f7f/261b42bd0af409b257a5db40", version : "31166fca1338c9daf8329efa")`.

L1.8 `5da385b4c4fa3cffbfd6b978` (2026-12-18): a hopper holds 0 of a piece longer or wider than its bin (C1F). Only Archetypes changed; the detail studios are L1.7's with their imports moved. Benches at L1.8: Bench C1 35/35, Joint Bench 41/41, Belt Bench 6/6; Intake Detail, Elevator Bench and Arm Bench no warnings; Shooter Bench its one squeeze warning, as at L1.7; Test Bench and Frame Bench output identical to L1.7. Every bench studio's features and parts as at L1.7 (two archetype benches, two joint benches, two intake details, two elevator details, two shooter details). Archetypes at L1.8: `37cb9ebabbd2a1ca1883ba26/5da385b4c4fa3cffbfd6b978/261b42bd0af409b257a5db40` @ `a22ee62cb64cb2ac2b2b10f2` (works; no `cxLines`, so REST reads no lines: the notices panel).
Make a new version at a milestone only (before kickoff, at the start of detail), named L1.1, L1.2...
Still pinned by older concept files: L1.7 `aa67a59afe101b7633efe022`, Archetypes
`37cb9ebabbd2a1ca1883ba26/aa67a59afe101b7633efe022/261b42bd0af409b257a5db40` @ `a663812a72b32f4dd208831d` (works; a hopper
counts a piece bigger than its bin by volume); L1.6 `34712db16a77b7d6f67b43f5`, Archetypes
`37cb9ebabbd2a1ca1883ba26/34712db16a77b7d6f67b43f5/261b42bd0af409b257a5db40` @ `e3dbe3d126ef095a11895ee6` (works; no pieces
or exits); L1.5 `1ff18c0150810dc20035d23b`, Archetypes
`37cb9ebabbd2a1ca1883ba26/1ff18c0150810dc20035d23b/261b42bd0af409b257a5db40` @ `572d183a32988cceb3a5d463` (works; the
concept frame's rails 1 in up); L1.4 `d3ce6cbeabe25c8e485bb3b1`, Archetypes
`37cb9ebabbd2a1ca1883ba26/d3ce6cbeabe25c8e485bb3b1/261b42bd0af409b257a5db40` @ `893256a4f21a88ddb1c6af3a` (works; the
rig claw at 49.8:1, 9.75 in, 8.2 lb on the carriage); L1.3 `6ecec3d16ab97bb071334d25`, Archetypes
`37cb9ebabbd2a1ca1883ba26/6ecec3d16ab97bb071334d25/261b42bd0af409b257a5db40` @ `2c84e3e95b7382cca991a8eb` (works; no joint
connectors or bumper gap); L1.1 `88b65740b92496879f1b5ff5`, Archetypes
`37cb9ebabbd2a1ca1883ba26/88b65740b92496879f1b5ff5/261b42bd0af409b257a5db40` @ `c604eca56be7a24cd872379a` (works; re-pin
to the current version for its fixes).

| Tab | Type | Source | Element |
|---|---|---|---|
| Archetypes | Feature Studio | `archetypes/archetypes.fs` | `261b42bd0af409b257a5db40` |
| Motors | Feature Studio | `motors.fs` | `5526c4e36e073c2673ef42ee` |
| Fasteners | Feature Studio | `fasteners.fs` | `bb56c3afff2a453e9074d140` |
| Belts | Feature Studio | `belts.fs` | `381dbcb0cff9222e5973c2dc` |
| Intake OTB | Feature Studio | `intake_otb.fs` | `f9d04336228ebb1f2a4869ae` |
| Shooter Detail | Feature Studio | `shooter_detail.fs` | `51f12c145b5e1a1c847504ab` |
| Bench C1 | Part Studio | archetype bench, 26/26 | `11e5bd2298e95a0d1eb090fb` |
| Joint Bench | Part Studio | joint bench, 39/39 | `3d8e083881ef3facfac903be` |
| Belt Bench | Part Studio | belt bench, 6/6 | `9095b5e6422f5734ba7bcbc3` |
| Intake Detail | Part Studio | intake example | `df4cfa93dfc9321f6b062a0a` |
| Shooter Bench | Part Studio | shooter example | `a37c6be9bfcfc549bec9a40f` |
| Elevator Detail | Feature Studio | `elevator_detail.fs` | `b2bd5ffc709fa70065aad798` |
| Elevator Bench | Part Studio | elevator example | `6b0e2dafc3a7cd3946114866` |
| Arm Detail | Feature Studio | `arm_detail.fs` | `a428a1423eb6450363ca6b3e` |
| Arm Bench | Part Studio | arm example | `2b530cef94f1c1ce2cf9d859` |
| Test Cases | Feature Studio | `test_bench.fs` | `63d350d01837e043b894d0b6` |
| Test Bench | Part Studio | test bench, cases 0-29 | `0f33bf6f5ddb04c0c7cf36f0` |
| Frame Detail | Feature Studio | `frame_detail.fs` | `7ab4a3856f86dac1a838c50a` |
| Frame Bench | Part Studio | the frame (rails, pan, bumpers) | `b5c17b6697a5d96aab266a62` |
| Frame Assembly | Assembly | Frame Bench + four MK5n (B at back-left), the frame sub-assembly | `33ed992a5a4d3b5489c86ed3` |

Inside the library the studios import each other **by workspace**: an element-only path at a microversion, which
Onshape rewrites itself when the imported studio is committed (a version string can't be left out: it doesn't parse).
After a commit, read the moved lines back into the files (`cx.microversions()` from a Part Studio).

Imports inside the library (read from its workspace at L1.9, 2026-12-21; `intake_otb.fs`, `shooter_detail.fs`,
`elevator_detail.fs`, `arm_detail.fs` and `frame_detail.fs` hold them): Archetypes `261b42bd0af409b257a5db40` @ `31166fca1338c9daf8329efa`,
Motors `5526c4e36e073c2673ef42ee` @ `6dd45663b895e875daba1285`, Fasteners `bb56c3afff2a453e9074d140` @
`b83ed1401c571c29413dbaae`, Belts `381dbcb0cff9222e5973c2dc` @ `96864d34c48f2fb3381dbebe`, Intake OTB
`f9d04336228ebb1f2a4869ae` @ `94b7d6078cd95528310dcd58`, Elevator Detail `b2bd5ffc709fa70065aad798` @
`6c47247ef55d7cebba8aa89a`.

Releasing a new version: push the changed files (`cx.push`), read back any import Onshape moved, run the benches
(read each bench studio's notices after its "Features (n)" shows; don't `cx.run` in the library, see plan_onshape.md "Found in C3"), "Create version", and update this section. Read the moved lines from each studio's editor text, not only
`cx.microversions()`: that menu lists only studios with features (Fasteners has none). Its button is the left bar's
"Create version…" (second icon); the version id is in the URL after clicking its row in Versions and history.

Each game gets its own document importing the library at a version (`docs/kickoff_onshape.md`). "Move to document" on a concept
that imports Archetypes by workspace drags Archetypes along: pin the concept to a version first. Archetypes' benches and
defaults still use REEFSCAPE and REBUILT names (`cxConceptDefaults()` hub targets, the reef rig fixture).

## COTS (FRCDesignLib)

| Part | Part number | Document | Version | Element | Kind | Configuration |
|---|---|---|---|---|---|---|
| Kraken X44 | WCP-0941 | `15710549e439233462c28b22` | `d30a4e26d86f871b72651e91` | `a34a21b2bfa0e199c0b98c91` | `partstudio` | `Include_Back_Cap=true;List_8SlhIsDr34jl3l=Default;Simplified_Model=true` |
| Kraken X60 | WCP-0940 | `15710549e439233462c28b22` | `d30a4e26d86f871b72651e91` | `1dc57d78f0c1662b9387c89f` | `partstudio` |  |
| SDS MK5n swerve module, layout A |  | `698e922b5304f1d6a2b06339` | `e135cc530403ab0d63edd718` | `b0de6e64ae93a2d955f5c9a2` | `assembly` |  |
| SDS MK5n swerve module, layout B |  | `698e922b5304f1d6a2b06339` | `e135cc530403ab0d63edd718` | `b0de6e64ae93a2d955f5c9a2` | `assembly` | `List_wyMvaEnHstXiqn=B` |
| #10-32 screw (button, flat, socket; all lengths) | per configuration, e.g. WCP-0252 (3/8 in button), WCP-2240 (1-7/8 in button) | `77461d97ef7c9d816f0c7351` ("Fasteners", V124) | `9dc50e5092e6c52392b34c02` | `33a58862fedc0f265077f7dd` | `partstudio` | `vendor=WCP;size=NO_10_32;head=BUTTON;finish=BLACK;length=IN_1_875` |
| #10-32 nut | 90631A411 (Nylock) | `77461d97ef7c9d816f0c7351` ("Fasteners", V124) | `9dc50e5092e6c52392b34c02` | `7ea1af35e52d2ba86db5870a` | `partstudio` | `size=NO_10_32;type=NYLOCK` |
| Flanged bearing, 1/2 in hex, 1.125 in OD x 0.313 in WD (WCP) | WCP-0783 | `836cd26e60025118646fa104` | `012dfd9839386d9ff4af51d2` | `9fe8615fbcd734feb310f8f1` | `partstudio` | `List_ov2tlpSsgPV0v3=West_Coast_Products;List_RoqEXBA4BSMIR1=_0_375__ID_x_1_125__OD_x_0_375__WD` |
| REBUILT 2026 field, "FE-2026: REBUILT Playing Field" (V7; origin = field centre on the carpet) |  | `8a691e28680da30504859fce` | `889972710f0061d31c1296df` | `f4e47c668796f504844c94a0` | `assembly` |  |
| KrayonCAD (V108; Assemblies only, not used for concepts: `docs/decisions.md`, "Block CAD"). Variable Hood Shooter |  | `3b1327a7833c100083f0c653` | `1d3f1baa433a509f7f53e673` | `e5a44e147d6c62f3150fdc90` | `assembly` |  |

Import lines:

- Flanged bearing: `import(path : "836cd26e60025118646fa104/012dfd9839386d9ff4af51d2/9fe8615fbcd734feb310f8f1", version : "0eacb182c42f76b9e916c0f1")`
- Kraken X44: `import(path : "15710549e439233462c28b22/d30a4e26d86f871b72651e91/a34a21b2bfa0e199c0b98c91", version : "6adf3538bca1b04a38578014")`
- Kraken X60: `X60::import(path : "15710549e439233462c28b22/d30a4e26d86f871b72651e91/1dc57d78f0c1662b9387c89f", version : "93f98811d4bb92ae23b8a78a")`
- Screw: `Screw::import(path : "77461d97ef7c9d816f0c7351/9dc50e5092e6c52392b34c02/33a58862fedc0f265077f7dd", version : "9751848c2174835e93950214")`
- Nut: `Nut::import(path : "77461d97ef7c9d816f0c7351/9dc50e5092e6c52392b34c02/7ea1af35e52d2ba86db5870a", version : "c85b276c6012033f00c20052")`

## FRCDesign's generators

Copy each wrapper tab's import line from "Alex's FeatureScripts" (`9cffa92db8b62219498f89af`); the version is per tab.

- Robot shaft v3.0.1: `Shaft::import(path : "00dd11dabe44da2db458f898/48772b4e7edf451f48ee2031/b1351a2be9415e873eb0b5a8", version : "6fde858300af0c352e3c04f4")`
- Robot spacer v0.4.0: `Spacer::import(path : "00dd11dabe44da2db458f898/7a9ea83c213dbac23f1b3651/18825381b1e4a193b5448a79", version : "15d0ef12158c58ca43e46a89")`
- Robot pulley v1.1.1: `Pulley::import(path : "00dd11dabe44da2db458f898/7a861538f7c1a0fb91068b76/6ee1babe7f56dc1439271f45", version : "ec2d8e8f66f35503a8487821")`
- Robot belt (`frcBeltCalculator`, used by `belts.fs`; the dialog took the backend's "Retainers - v1.0.1" version):
  `Belt::import(path : "00dd11dabe44da2db458f898/7f2dddafcafb4b68dc203f99/8fce00629c71b941d2d87732", version : "916503bd82be603e21704257")`.
  It needs `isCustomBeltWidth : false` (the published UI is newer than `.cache`'s copy; its text is in
  `.cache/frcdesign_published/`).

## Fastener configurations

Option ids are FRCDesign's enum keys (robot-education/robot-code `fastenerTables.py`):
- Screw: `vendor` (`WCP`, `MCMASTER`, `REV`, `ANDYMARK`, `GENERIC`), `size` (`NO_10_32`, ...), `head` (`BUTTON`,
  `FLAT`, `SOCKET`), `finish` (`BLACK`, `ZINC_PLATED`, `STAINLESS`, ...), `length` ("IN_" + inches with "." as "_":
  `IN_0_375`, `IN_1_875`, `IN_2`). A combination the vendor doesn't make fails at regeneration: WCP has no #10-32
  flat head (use `MCMASTER`; its part number comes through as "null").
- Nut: `size` (`NO_10_32`), `type` (`NYLOCK`, `THIN_NYLOCK`, `HEX`, `THIN_HEX`, `SQUARE`).
- FRCShaper inserts its bolts from "FRCDesignLib Test Library" (`b82fec8aded5d7a705a3d658`), a test branch: not pinned.

## Part frames (where each part sits in its own Part Studio, for the placer transform)

- Flanged bearing: body z 0..0.25 in, flange face at z 0.25 facing -z, axis z.
- Kraken X44 / X60: front face at z 0, pilot r 0.375 in, shaft along +z. 11 tapped #10-32 face holes, 30 deg apart,
  0.25 in deep, **none on the local +x**: on a 1.375 in circle (X44), 2.0 in (X60). Bolts at 0/90/180/270 deg need a
  30 deg turn; `cxMotor` finds it (it counts 14 / 13 "holes": the extra are cylinders near the pilot, not used).
- Screw: axis on z, shank toward -z; button and socket heads have z 0 under the head (#10 button: 0.102 in high,
  0.375 in across); a flat head has its top at z 0 (0.411 in across, 82 deg).
- Nut: bearing face at z 0, body toward +z (#10-32 Nylock 0.2344 in high).
