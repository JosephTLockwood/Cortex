# Cortex Library tabs (2026-12-08)

Document `8fa6f01de0a747cbdbdb4ad9`, workspace `e2a6bb6318947337cc46ecb2`. Version C0.5 `678985e5913d5f0517f3b304`.
"Rebuilds" = read from the tab's notices after the Archetypes commit of 2026-12-08.

| Tab | Type | What it is | Game or shared | Rebuilds |
|---|---|---|---|---|
| Archetypes | Feature Studio | the blocks, joint helper, sweeps, benches' functions | shared (game content left: see below) | yes |
| Motors | Feature Studio | `cxMotor` | shared | yes |
| Fasteners | Feature Studio | `cxFasteners` | shared | yes |
| Belts | Feature Studio | `cxBelt` | shared | yes |
| Intake OTB | Feature Studio | over-the-bumper intake detail | shared | yes |
| Shooter Detail | Feature Studio | shooter detail | shared | yes |
| Bench C1 | Part Studio | archetype bench | shared | yes, 26/26 |
| Joint Bench | Part Studio | joint bench | shared | yes, 36/36 |
| Belt Bench | Part Studio | belt bench | shared | yes, 5/5 |
| Intake Detail | Part Studio | intake detail example | shared | not rechecked |
| Shooter Bench | Part Studio | shooter bench | shared | not rechecked |

They were not in the library when this was read.

## Not done: the game documents

imports Archetypes by workspace). Moving would take Archetypes out of the library. Nothing was moved. The way
forward is copy (tab menu "Copy to clipboard", paste into the new document), re-import Archetypes at C0.5 in the copy,
check it rebuilds, then delete the original.

## Game-specific content left in shared studios

Not searched in full (archetypes.fs was not touched beyond one bench case). Known: Archetypes' benches and defaults
use REEFSCAPE and REBUILT names (the `cxConceptDefaults()` hub targets, the reef rig fixture `cxRigFixture`).
