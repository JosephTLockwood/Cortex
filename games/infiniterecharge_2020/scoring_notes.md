# INFINITE RECHARGE 2020 scoring notes: what the cycle model does not credit

From Table 4-1 (p.40), Table 4-2 (p.41) and 4.4 (p.39-41). `scoring.yaml` holds the per-robot MATCH points the
cycle model can earn; these are left out or need reading with it.

## SHIELD GENERATOR stages (Table 4-1, p.40)

- Stage 1 is ACTIVATED once 9 POWER CELLS are scored and TELEOP has begun; Stage 2 needs 20 more and ROTATION
  CONTROL; Stage 3 needs 20 more and POSITION CONTROL. POWER CELLS scored past a stage's CAPACITY still earn
  points but do not count toward the next stage, so an ALLIANCE that cannot do ROTATION CONTROL stops charging at
  29. The CAPACITY may be raised for District Championships and the Championship (p.40).
- ROTATION CONTROL (10) and POSITION CONTROL (20) are one per ALLIANCE, at the CONTROL PANEL on the ALLIANCE's
  TRENCH, and are only evaluated once the stage is at CAPACITY (29 and 49 POWER CELLS scored). The model lists them
  as one-offs; it does not check the CAPACITY condition.
- **SHIELD GENERATOR ENERGIZED** (Ranking Point): Stage 3 ACTIVATED, i.e. 49 POWER CELLS + both CONTROL PANEL tasks.

## ENDGAME (4.4.4, p.40-41)

- **LEVEL**: 15 points per ALLIANCE when the GENERATOR SWITCH ends within 8 degrees of level with 1-3 ROBOTS HANGING
  and every ALLIANCE ROBOT touching it HANGING. A single robot hanging at the middle of the RUNG may level it alone;
  two or three must balance (the switch weighs about 93 lb, p.20). Not in `scoring.yaml` (alliance-level).
- **SHIELD GENERATOR OPERATIONAL** (Ranking Point): ENDGAME points of 65 or more, i.e. two HANGS + LEVEL (65), or
  three HANGS.
- HANG is assessed 5 s after TELEOP; the RUNG starts 5 ft 3 in. above the floor protection and swings 14.5 degrees
  either way (4 ft 2 1/4 in. to 6 ft 6 3/4 in. at its ends, Figure 3-9). G16 and G17 lift the BUMPER ZONE and the
  45 in. height limit for robots in their RENDEZVOUS POINT in the ENDGAME.
- Buddy climbs are legal in the RENDEZVOUS POINT (G13).

## Other points not credited

- **Win / tie** Ranking Points.
- **POWER CELLS a robot carries**: 5 (G6), preload 3 (p.37); the model carries the cited 5 a trip.
- **Assessment grace**: POWER CELLS count up to 5 s after AUTO and TELEOP (4.4.1).
- **Fouls** (Table 4-3): 3 / 15 points to the opponent; G9 forbids shots from a robot fully inside its own SECTOR
  into the opponent's SECTOR; G10 / G11 protect the TRENCH RUN, TARGET ZONE and LOADING ZONE.
- **Shots from range**: the analysis prices a trip as driving to the POWER PORT; a shooter that fires from the
  INITIATION LINE or the TRENCH RUN saves that leg.
- **INNER vs OUTER**: a shot aimed at the INNER PORT that misses it usually still scores OUTER; the model scores
  each opening as its own action with its own success.

## Design requirements (not a table row)

- **Fit under the TRENCH**: the tunnel is 2 ft 4 in. tall (p.29). A robot under about 27 in. can drive its TRENCH
  RUN (protected by G10), collect the 5 POWER CELLS there and reach the CONTROL PANEL from below its edge.
- **Height**: 45 in. during the MATCH (G17), 12 in. extension (R4).
