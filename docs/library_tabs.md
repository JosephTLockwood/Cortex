# Cortex Library tabs (2026-12-08)

Document `8fa6f01de0a747cbdbdb4ad9`, workspace `e2a6bb6318947337cc46ecb2`. Version C0.6 `36ba0cc8c94c3d5fc3950ad2`.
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


## The game documents

Each game gets its own Onshape document that imports the library at a version (`docs/kickoff.md`). The library holds no
game tabs. "Move to document" on a concept that imports Archetypes by workspace drags Archetypes along: pin the
concept to a library version first, after which the dialog lists nothing shared.

## Game-specific content left in shared studios

Not searched in full (archetypes.fs was not touched beyond one bench case). Known: Archetypes' benches and defaults
use REEFSCAPE and REBUILT names (the `cxConceptDefaults()` hub targets, the reef rig fixture `cxRigFixture`).
