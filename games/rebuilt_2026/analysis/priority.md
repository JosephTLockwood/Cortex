# REBUILT 2026: priority list

Judgement written by Claude (skill `frc-analysis`) on 2026-11-14 (step 6a backtest) from `uv run poe analyze --game
rebuilt_2026` (`build/rebuilt_2026/analysis/analysis.md`, §1-§8) and `scoring_notes.md` (its table is not parsed into
§4). The team edits this file; the tables are regenerated.

## Priority list

**Must**

1. **Score FUEL in the HUB, many per trip.** §2 fuel_active_hub: 0.78 pts/s in each active SHIFT with 40 FUEL a trip
   (fuel_per_trip A-128); 1 point a FUEL, no cap. With one FUEL a trip it was 0.15 pts/s: **the hopper is the robot**.
2. **Shoot from inside the ALLIANCE ZONE, never drive to the HUB.** The 72 in HUB (§1) is above the 30 in height limit
   (§6): a shooter. Every metre not driven is FUEL scored.
3. **Fit under the TRENCH** (22.25 in clearance, §6, scoring_notes "Moved from hooks.py"): the short path from the
   neutral zone to the HUB; sets a 21 in robot.
4. **Fast mass intake over the bumper.** pickup_time_over_bumper 0.5 s a FUEL (A-124) x 40 = 20 s of a 52 s cycle;
   a full-width roller that swallows FUEL while driving is the biggest lever.

**Should**

5. **TOWER LEVEL 1 in auto** (§3: 15 pts, 2 robots max): one climb worth 19 s of the best cycle.
6. **Feed the shooter while moving** (index and shoot in one stream): per-FUEL handoff 0.2 s + shot 0.3 s = 20 s a trip.

**Could**

7. **TOWER LEVEL 2/3 at the end** (§3: 20 / 30 pts, = 26 / 39 s of cycling): the 30 in height limit vs 45-63 in RUNGS
   (§1) makes a tall climber costly; only after 1-4 work.

## Critical point

FUEL throughput: a trip is 2 x 2.4 s of driving and 40 x 1.0 s of handling (§2), so intake rate, hopper size and
shot rate decide the game, inside a 30 in robot that fits under a 22.25 in TRENCH (§6).

## Strategy notes

- **SHIFTS:** our HUB is inactive in SHIFT 1 and 3 (I-10): gather in those, shoot in the active ones (holding FUEL
  through an inactive SHIFT is not modelled, scoring_notes).
- **Auto:** 8 preloaded FUEL (fuel_preload_max, §6) + the DEPOT (24 staged per alliance, §2).
- **RPs:** ENERGIZED 100 / SUPERCHARGED 360 alliance FUEL (scoring_notes): volume, again.
- **Ask a mentor:** I-10 SHIFT order; whether a LEVEL 2/3 climb is worth a mechanism at 30 in.
