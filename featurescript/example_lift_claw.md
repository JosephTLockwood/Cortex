# Brief: Example lift + claw (elevator, tilting claw, coral and algae)

**REEFSCAPE answer key: don't open this while designing REEFSCAPE (a dry run, a test of the flow, a mentor trying it
on 2025). Copying a finished robot tests nothing; test on another game.** It sits here, not in `games/reefscape_2025/`,
so a copied game pack doesn't carry it.

The brief of Cortex's worked whole-concept example (C3, 2026-12-18). Concept file: `featurescript/example_lift_claw.fs`
(it imports the Cortex Library at L1.8). Built in the work document's Part Studio "C3 example"; its `CX` lines are
`tests/concept/data/c3_example_cx.txt`. It is C1R's concept A (`games/reefscape_2025/briefs/c1r_a_lift_claw.md`, the team's defaults
taken for every question) with the algae held where a claw really holds a ball.

## Pitch

"Elevator with a claw on the end that tilts. Coral on L2, L3, L4 and it can grab algae off the reef too." (ideas_c1r.md,
ideas 1, 2, 16, 17, 18, 21, 30)

## What I understood

- **Robot type**: elevator + arm (the claw on a pivot on the carriage); `cxRigDefaults()` + `cxRigConceptBuild()`.
  The search's shape S-P.
- **Every piece, picked up**: coral from the coral station (`coral_station`, 41 in up, level). Algae off the reef,
  high (`reef_algae_high`, centre 51.7 in) and low (`reef_algae_low`, centre 35.8 in).
- **Every piece, scored**: coral on `reef_l2`, `reef_l3` (35 deg down) and `reef_l4` (straight down), placed at the
  front. Algae into the processor.
- **Each piece, hard or soft**: coral hard (PVC tube), algae soft (inflated ball, 16.25 in).
- **Poses**: `stow`, `intake` (station), `reef_l2`, `reef_l3`, `reef_l4`, `algae_low`, `algae_high`, `processor`.
- **Frame and drive**: 26 x 26 in, SDS MK5n. **Motors**: Kraken X60 (the archetypes' defaults). **Build**: custom.
- **Limits that bite**: start 42 in (R104), extension 18 in (R105), one coral and one algae at most.

## Answers (C1R A's, the team's defaults)

1. Coral pickup: the station only.
2. Algae scored in the processor (17 in up, level: the claw reaches it low, no shot).
3. One claw for both pieces, one piece at a time.
4. One pivot (S-P): the search ranked it first (5 deg lean, 2.9 in of margin); no wrist.
5. No L1 trough.
6. The elevator may lean: 5 deg forward.
7. A coral preloaded in the claw at stow.
8. Where the claw holds the ball (C3): against its front, touching its top and bottom front edges, so the centre is
   7.75 in ahead of the tip. C1R held it centred at the tip (half inside the claw), and the low algae missed by 11 in.
   Assumed: the held ball is not part of the ROBOT, so it does not count toward R105's 18 in (the claw itself is
   12.8 in out at the low algae).

## Goals

- score: reef_l2, reef_l3, reef_l4, processor
- pickup: coral_station, reef_algae_high, reef_algae_low
