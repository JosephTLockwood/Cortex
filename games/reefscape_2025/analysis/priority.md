# REEFSCAPE 2025: priority list

Judgement written by Claude (skill `frc-analysis`) on 2026-11-14 (re-checked in the step 6a backtest after
capacity and supply caps were added to the tables) from `uv run poe analyze --game
reefscape_2025` (`build/reefscape_2025/analysis/analysis.md`, sections §1-§8). The team edits this file;
the tables are regenerated. Points/s are teleop unless marked; cycles drive to the target (§2 caption).

## Priority list

**Must**

1. **CORAL on L4 and L3 from the CORAL STATION.** §2 coral_l4: 0.91 pts/s, 67 match points capped at 12 (5.5 s cycle,
   5.4 m from the station); coral_l3: 0.75 pts/s. L4 is 71.9 in high on a 1.7 in wide BRANCH (§1).
   Each level holds 12 per REEF (§4), and a 5.5 s cycle fills 12 L4 in about 66 s, so the robot must
   also score L3 (and L2) in the same match: one mechanism that reaches every level.
2. **Deep CAGE climb.** §3 deep_cage: 12 pts in 6 s = 2.00 pts/s, the best rate in the game, worth 10 s
   of the best cycle; deep + shallow (18) clears the 16-point BARGE RP (§4).
3. **Reach L4 from a 42 in start.** starting_height_max 42 in, extension_max 18 in, no in-match height
   limit (§6, I-02): an elevator or telescoping arm is required for L4 (71.9 in) and the NET (76 in, §1).
4. **Remove REEF ALGAE.** BRANCHES next to staged ALGAE cannot be scored until the robot dislodges it,
   and using CORAL to do it is a MAJOR FOUL (§4). A cost with no points of its own, but it unlocks L2-L4.

**Should**

5. **ALGAE in the NET.** §2 net_algae: 0.78 pts/s from the REEF ALGAE; 4 pts and no gift to the opponent.
6. **Floor CORAL pickup** as well as the station: §2 staged coral (6 on the marks) feeds auto at 1.60
   pts/s on L4; 4.5 in CORAL vs a 2.5-5.75 in BUMPER ZONE band (§6) means an over-bumper intake.

**Could**

7. **PROCESSOR.** §2 processor_algae: 1.23 pts/s but only 54 match points, capped by the 9 ALGAE staged on our
   side (§2 Caps; it topped the table at 185 before the cap), and each one gives the opponent HUMAN
   PLAYER an ALGAE worth up to 4 NET points (§4), so the net gain is 2-6 pts. Worth it for Coopertition
   (2 per PROCESSOR, §4) or when the NET is out of reach.
8. **CORAL on L1** (§2 0.38 pts/s): only for the CORAL RP's 7 per level (§4).

## Critical point

Reaching the high BRANCHES quickly and accurately: L4 (71.9 in, 1.7 in BRANCH) is worth 5 teleop / 7 auto
points against 2 for L1 (§1), and the robot must start inside 42 in (§6). The 12-per-level cap and ALGAE
blocking BRANCHES (§4) mean the same mechanism must also hit L3/L2 and knock ALGAE off: a single
end effector on an elevator or arm that serves every level is the robot.

## Strategy notes

- **Auto:** LEAVE (3 pts) + CORAL on L4 at 7 pts; staged CORAL 3.2 m from the REEF cycles in 4.4 s (§2),
  so preload + 2 staged CORAL is the target. AUTO RP needs every robot to LEAVE and 1 CORAL (§4).
- **Endgame:** deep CAGE beats any cycle; leave the 6 s climb_time (A-047) plus the drive to the BARGE.
- **CORAL RP:** 7 CORAL on each of 4 levels (21 with Coopertition, §4) pushes the alliance to spread
  across levels: plan who scores L1/L2.
- **Rule limits:** 1 CORAL and 1 ALGAE at a time (§6), 115 lb robot / 135 lb with bumpers (§6).
- **Ask a mentor before design:** which NET belongs to which alliance (decisions.md, unconfirmed), and the
  Table 6-2 PARK/CAGE column split (§5).
