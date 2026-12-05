# RAPID REACT 2022: priority list

Judgement written by Claude (skill `frc-analysis`) on 2026-11-14 (step 6a backtest) from `uv run poe analyze --game
rapidreact_2022` (`build/rapidreact_2022/analysis/analysis.md`, §1-§8). The team edits this file; the tables are
regenerated. Points/s are teleop unless marked. Pickup, score and climb times are shared fallbacks (§8 gaps).

## Priority list

**Must**

1. **Shoot CARGO into the UPPER HUB, two per trip.** §2 cargo_upper_hub: 0.36 pts/s teleop (11.2 s cycle, 2 CARGO
   per trip, cargo_controlled_max 2, §6), 1.11 in auto: twice the LOWER HUB (0.18). The HUB is 104 in high (§1), above
   the 52 in height limit: a shooter, not a lift.
2. **Shoot from range.** Override of the table: the cycle drives to the HUB (2 x 2.97 s of 11.2 s); shooting from the
   TARMAC edge or further cuts the drive, and the HUB takes CARGO from every side.
3. **Climb to HIGH, then TRAVERSAL.** §3 hangar_traversal 15 pts (= 42 s of the best cycle), hangar_high 10 (28 s); far
   above any cycle. TRAVERSAL RP needs 16 HANGAR points (scoring_notes).
4. **Over-bumper floor intake.** CARGO is 9.5 in, above the 7.5 in BUMPER ZONE top (§6): it cannot pass under.

**Should**

5. **Auto with 3+ CARGO** from the TARMAC edges (§2: 8 staged per alliance, 1.11 pts/s auto at 4 pts each).
6. **TERMINAL pickup** (§2 blue_terminal source, 10.4 m): a human-fed second source.

**Could**

7. **LOWER HUB** (§2 0.18 pts/s): a fallback only when shooting is defended.

## Critical point

The climb: TRAVERSAL is 15 points in one action, worth 42 s of the best cycle (§3), and the rungs are at 48-91 in
(§1) against a 52 in robot (§6) with only 16 in of extension: the climber design decides the robot. Second, a
two-CARGO shooter from range.

## Strategy notes

- **Auto:** 2-ball from the TARMAC is the floor; 4-5 balls separate top robots (§2 auto 1.11 pts/s).
- **Endgame:** a TRAVERSAL climb takes far longer than the 5 s fallback (A-303); budget it from the prototype.
- **Rule limits (§6):** 52 in height, 16 in extension (one side), 2 CARGO controlled, 1 preloaded.
- **Gaps (§8):** no RAPID REACT pickup, score or climb estimates: replace A-300, A-301, A-303 before trusting points.
