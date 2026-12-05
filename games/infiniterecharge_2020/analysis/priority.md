# INFINITE RECHARGE 2020: priority list

Judgement written by Claude (skill `frc-analysis`) on 2026-11-14 during step 6b's blind kickoff run, from `uv run poe
analyze --game infiniterecharge_2020` (`build/infiniterecharge_2020/analysis/analysis.md`, §1-§8), before any real
2020 robot or match data was looked at. The team edits this file; the tables are regenerated. Points/s are teleop
unless marked. Every pickup, shot and climb time is a pack estimate (A-167..A-177), none timed.

## Priority list

**Must**

1. **Shoot POWER CELLS into the OUTER PORT, five a trip.** §2 power_cell_outer: 0.53 pts/s teleop (15.0 s cycle),
   2.22 in auto, 104 match points alone; the BOTTOM PORT is 0.32 (62). The OUTER PORT is at 98 in. (§1), far above
   the 45 in. height limit (§6): a flywheel shooter, not a lift. A five-ball hopper (power_cell_controlled_max 5, §6).
2. **Shoot from range.** Override of the table: §2 prices a trip as LOADING BAY -> POWER PORT, 20.8 m, 2 x 5.39 s of
   the 15.0 s cycle, because the LOADING BAY and our POWER PORT are at opposite ends of the field. Shooting from the
   INITIATION LINE (3 m out) or the TRENCH RUN cuts the drive by a third or more. G9 forbids shots from inside our own
   SECTOR (§4), so the range is mid-field, not full field.
3. **HANG.** §3 hang: 25 points, worth 47 s of the best cycle, plus the ALLIANCE's 15-point LEVEL (§4). The RUNG is at
   62.5 in. (§1), above the 45 in. limit: a climber that extends in the RENDEZVOUS POINT in the ENDGAME (I-02, §5).
4. **Floor intake over the bumper, plus the LOADING BAY.** A 7 in. POWER CELL does not pass under a bumper (BUMPER ZONE
   7.5 in., §6). Two sources (§2): the HUMAN PLAYER feeds the LOADING BAY, and 10 POWER CELLS are staged on our side.

**Should**

5. **Fit under the TRENCH (28 in. tunnel, §6 trench_clearance).** It opens the TRENCH RUN, a protected lane (G10)
   between the LOADING BAY end and mid-field, its 5 staged POWER CELLS, and the CONTROL PANEL. Cost: a shooter and a
   climber that fold under about 27 in. Not credited by the table (no path model); a judgement call.
6. **AUTO: preload 3 + the TRENCH RUN.** §2 2.22 pts/s auto at 4 pts each; 3 preloaded (§6) + 3-5 from the TRENCH RUN
   is 6-8 shots, 24-32 points before the 5 for the INITIATION LINE.
7. **CONTROL PANEL spinner.** ROTATION 10 and POSITION 20 (§3: 2.0 and 2.9 pts/s, better than cycling) once the
   ALLIANCE has scored 29 / 49 POWER CELLS (§4), and they unlock Stage 3 (ENERGIZED RP). One per ALLIANCE; cheap on a
   robot that already drives under the TRENCH.
8. **Aim for the INNER PORT** (3 vs 2 pts). §2 prices it lower (0.39) at the assumed 40 % success (A-172), but a miss
   mostly scores OUTER, which the table does not combine (§4): worth it with a good turret or vision.

**Could**

9. **BOTTOM PORT** (§2 0.32 pts/s): the fallback when shots are defended, or a simple low robot's main goal.
10. **Balance for LEVEL** with partners (15 per ALLIANCE, §4): a climber that can traverse the RUNG.

## Critical point

The drive between the LOADING BAY and our POWER PORT, which sit at opposite ends (§2: 20.8 m, 72 % of the cycle).
Shooting five POWER CELLS from range, and getting there through the protected TRENCH RUN, is what separates a 0.5
pts/s robot from a 1 pts/s one. The 25-point HANG (§3, 47 s of cycling) is the second decider.

## Strategy notes

- **Auto:** shoot the 3 preloaded from the INITIATION LINE, run the TRENCH RUN for 3 more (§2 staged), shoot again.
- **Endgame:** 30 s; a HANG is worth ~47 s of cycling, so start it with ~10 s to go (climb 6 s, A-177).
- **Rule limits (§6):** 45 in. height, 12 in. extension, 5 POWER CELLS controlled, 3 preloaded, TRENCH tunnel 28 in.
- **Unclear (§5):** I-02 (the climb above 45 in. is legal only in the RENDEZVOUS POINT in the ENDGAME) is how the
  viewer will flag the climb pose; a mentor should confirm the reading of G16/G17 before the climber is designed.
- **Not modelled:** SHIELD GENERATOR stages and the ENERGIZED / OPERATIONAL Ranking Points (§4) are alliance-level.
