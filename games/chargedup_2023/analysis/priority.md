# CHARGED UP 2023: priority list

Judgement written by Claude (skill `frc-analysis`) on 2026-11-14 (step 6a backtest) from `uv run poe analyze --game
chargedup_2023` (`build/chargedup_2023/analysis/analysis.md`, §1-§8). The team edits this file; the tables are
regenerated. Points/s are teleop unless marked.

## Priority list

**Must**

1. **Place CONES and CUBES on the top ROW.** §2 high_cone / high_cube: 0.40 pts/s teleop, 0.81 in auto, twice
   the HYBRID row (0.17). Capped at 6 CONE + 3 CUBE high NODES (§2 Caps), so the robot needs **both pieces**: a
   cone-only robot runs out of top NODES after 6.
2. **ENGAGE on the CHARGE STATION, in auto and at the end.** §3 auto_engaged 12 pts in 3.5 s (= 30 s of the best
   cycle), endgame_engaged 10 pts (25 s). ACTIVATION RP needs 26 CHARGE STATION points (§4). A drivetrain and a
   low CG that balance, not a mechanism.
3. **Fast pickup at the DOUBLE SUBSTATION shelf and off the floor.** The drive is 2 x 5.1 s of a 12.6 s cycle
   (§2 every source); pickup 0.7 s over the bumper (§7). The 4 staged pieces are auto only.

**Should**

4. **MID ROW** (§2 mid_cone 0.24 pts/s): when the top ROW is full, mid NODES (6 + 3) are the next best; the same
   elevator or arm reaches them (40.5 in CONE pole, 25.3 in CUBE shelf, §1).
5. **LINKS** (§4: 5 pts per 3 adjacent NODES, SUSTAINABILITY RP at 6): alliance play, decides where to place, not
   what to build.

**Could**

6. **HYBRID NODES** (§2 0.17 pts/s, 9 NODES): anything that can drop a piece; worth it only when the grid fills.
7. **SUPERCHARGED NODES** (§4, 3 pts after all 27 NODES are full): rare in a qualification match.

## Critical point

Top-ROW placement of both pieces inside the 48 in extension, one side at a time (§6 extension_max, G109), from a
54 in starting height to the 52.4 in CONE pole (§1): the robot needs reach out over the HYBRID and MID ROWS, which
is what separates an elevator/arm from a HYBRID-only bot. The CHARGE STATION (12 + 10) is the cheap second.

## Strategy notes

- **Auto:** preload high + one staged piece (§2: 7.4 s staged cycle) + ENGAGE (12 pts) beats three pieces.
- **Endgame:** start for the CHARGE STATION with 3.5 s (A dock_time) + the drive left; 3 ENGAGED robots = 30 pts.
- **Rule limits (§6):** 1 GAME PIECE controlled (I-04: 1 in total, not 1 of each); 78 in height in match; 48 in
  extension, one side only.
- **Ask a mentor (§5):** LINK AUTO value; LINK adjacency across GRIDS.
