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

## The game documents

"Move to document" on a concept that imports Archetypes by workspace lists **Archetypes** as a referenced tab to be moved
with it, which would take it out of the library. So each Concept Feature Studio was first pinned to C0.5 (its import
now names the version), after which the dialog lists nothing shared. Moved with "Move all referenced tabs", Part Studio
first (its concept comes along):

  Concept Feature Studios. Each rebuilds there with 0 FAIL (same OK counts as in the library); the Pose dropdown lists
  L4, Stow, Intake, L2, L3, All.
  open in the user's other window; after they closed it the move went through (0 FAIL, 28 OK there, Pose dropdown present).
  The library now holds only the shared studios and benches.
- **"Cortex - REBUILT 2026"** not made: the trench concept (Feature Studio "Trench C0.4 lean", Part Studio "Trench C0.4
  run") is in "Cortex Concept Spike C0", which other sessions use; it already imports the library at C0.4.

## Game-specific content left in shared studios

Not searched in full (archetypes.fs was not touched beyond one bench case). Known: Archetypes' benches and defaults
use REEFSCAPE and REBUILT names (the `cxConceptDefaults()` hub targets, the reef rig fixture `cxRigFixture`).
