# CRESCENDO 2024: priority list

Judgement written by Claude (skill `frc-analysis`) on 2026-11-14 (re-checked in the step 6a backtest) from `uv run poe analyze --game
crescendo_2024` (`build/crescendo_2024/analysis/analysis.md`, sections §1-§8). The team edits this file;
the tables are regenerated. Points/s are teleop unless marked; cycles drive to the target (§2 caption).

## Priority list

**Must**

1. **Score NOTES in the SPEAKER.** §2 speaker_note: 1.29 pts/s in auto (3.9 s cycle on a staged NOTE),
   the best auto action, and the base of every teleop cycle (amplified 5 pts, §2 speaker_note_amplified
   0.41 pts/s). Also the bulk of the MELODY RP count (§4 Ranking Points).
2. **Score from range, not at the SUBWOOFER.** Override of the table: §2's 12.1 s teleop cycle is 2 x 5.45 s
   of driving over 21.0 m and only 1.2 s of handling, so every metre of range cut from the drive buys
   more than any faster mechanism. A shooter that scores from mid-field roughly halves the cycle.
3. **Fast floor intake, under the bumper if it fits.** pickup_time_under_bumper 0.4 s vs over 0.7 s (§7);
   the NOTE is 2 in thick against a 0-7.5 in BUMPER ZONE (§6), so an under-bumper intake is possible.
   Every auto NOTE (11 staged, §2) and every SOURCE NOTE is a floor pickup.
4. **Climb ONSTAGE.** §3 onstage: 3 pts in 5 s = 0.60 pts/s, above any teleop cycle in §2; worth 7 s of
   the best cycle. ENSEMBLE RP needs 10 STAGE points and 2 ONSTAGE robots (§4).

**Should**

5. **AMP scoring.** §2 amp_note alone is weak (0.08 pts/s), but 2 AMP NOTES bank one AMPLIFICATION worth
   up to 12 extra points (§4 AMPLIFICATION), they count toward MELODY, and Coopertition needs a banked
   AMP NOTE (§4). Cheapest if the shooter can also place in the AMP (24 x 18.1 in opening at 34.8 in, §1).
6. **Fit under the STAGE stowed** (stage_min_clearance 27.875 in, §6): a short path through the STAGE
   instead of around it (scoring_notes "Moved from hooks.py").

**Could**

7. **TRAP.** §2 trap_note: 0.42 pts/s, but 15 match points: capped at 1 per TRAP, 3 per alliance (§2 Caps), with
   a 3.5 s placement while ONSTAGE at 65.5 in (§1). Worth up to 15 pts a match for a second mechanism or
   a taller climb; only after 1-6 work.
8. **Climb under the SPOTLIT microphone / HARMONY** (§3: +1 and +2 pts): driver and alliance play, not a
   mechanism, beyond a climber that can share a chain.

## Critical point

The drive, not the mechanism: from the SOURCE to the SPEAKER is 21.0 m with path inefficiency, 10.9 s of
a 12.1 s cycle (§2). The robot that scores the most is the one that shortens that drive, by shooting from
range and picking up fast without stopping, inside 48 in height and 12 in extension (§6) and ideally
under the 27.875 in STAGE (§6).

## Strategy notes

- **Auto:** staged NOTES cycle in 3.9 s (§2), so the preload plus about 3 NOTES fit in 15 s at 5 pts each;
  plan a multi-NOTE auto from the first design review.
- **Endgame:** start the climb with at least the 5 s climb_time (A-052) plus the drive to the STAGE left;
  ONSTAGE beats any cycle in the last 20 s (§3).
- **Amplification:** 4 shots in a 10 s window (§4) needs a ~2.5 s shot cycle, only possible shooting close
  to the SPEAKER with NOTES already gathered; the shot-from-range design (Must 2) is what makes it usable.
- **Rule limits:** 1 NOTE controlled (§6, note_controlled_max), so no multi-NOTE hopper; 4 propulsion
  motors (swerve with 4 drive motors).
- **Ask a mentor before design:** Table 6-2 column split (AMPLIFIED SPEAKER and TRAP have no AUTO value?)
  and I-04 (NOTE limit ignores the SOURCE ZONE allowance) (§5).
