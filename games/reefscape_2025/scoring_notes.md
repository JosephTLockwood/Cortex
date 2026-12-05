# REEFSCAPE 2025 scoring: notes for the mentor

Companion to `scoring.yaml`. Page numbers are PDF pages of the pinned manual (Section 6 is V13).
Everything here is either not plain points, or a judgement call made while filling the YAML.

## Periods

- Only two MATCH periods exist. Section 6.4 (pp. 46-47): AUTO "15 seconds long", TELEOP "the
  remaining 2 minutes and 15 seconds (2:15)" = 135 s. The MATCH as a whole is "the 2-minute and
  30-second MATCH" (6.1, p. 41).
- There is no endgame period. The BARGE lights "will flash to indicate that there are 20 seconds left
  in the match" (5.4, p. 25); that is a cue, not a period. BARGE points are scored as TELEOP.
- Not a period: "a 3-second delay between AUTO and TELEOP for scoring purposes" (p. 47).

## Assessment timing (6.5, p. 47)

- CORAL on the REEF and ALGAE in the PROCESSOR or NET keep being assessed "for up to 3 seconds after
  the ARENA timer displays 0:00" after both AUTO and TELEOP. A piece released just before the buzzer
  still counts if it settles in time.
- CAGE points are assessed "3 seconds after the ARENA timer displays 0:00 following TELEOP, or when
  all ROBOTS have come to rest", whichever is first. The BARGE lights turn off at that moment (p. 25).
- LEAVE, CORAL, NET, PARK and CAGE are judged by human volunteers (p. 47); only the PROCESSOR has a
  sensor array (p. 48).

## Table 6-2 column reading (p. 50)

The extracted text loses the table grid. Two-number rows read as AUTO then TELEOP (CORAL L1 3/2,
L2 4/3, L3 6/4, L4 7/5; PROCESSOR 6/6; NET 4/4). One-number rows were placed by meaning:
- LEAVE 3 -> AUTO only (6.5.2 p. 48: BUMPERS no longer overlap the ROBOT STARTING LINE "at the end of AUTO").
- PARK 2, shallow CAGE 6, deep CAGE 12 -> TELEOP (assessed at the end of the MATCH, 6.5 item C;
  the PARK row has a blank cell before the 2 in the text). **Mentor: confirm against the PDF table.**

## When a piece counts (6.5.1, pp. 47-48)

- Trough (L1): CORAL "not in contact with a ROBOT on that ALLIANCE, not scored on any other level",
  and contacting the trough or "directly supported (either fully or partially) by a CORAL in contact
  with the trough". **There is no stated trough capacity**: CORAL may stack on CORAL (Figure 6-5).
  The physical capacity is whatever stays put; a cycle model has no cap here. G409 lets a ROBOT push
  scored L1 CORAL while scoring more (p. 66).
- L2-L4: "the BRANCH is inside the volume of the CORAL and the CORAL is not in contact with a ROBOT
  on that ALLIANCE or an ALGAE. Only 1 CORAL can be scored per BRANCH." (p. 48). Each level has 12
  BRANCHES per REEF (p. 24), so at most 12 CORAL per level per ALLIANCE.
- PROCESSOR: "once it has passed through the opening of the PROCESSOR and by the sensor array" (p. 48).
  Opening 2 ft 4 in wide, 1 ft 8 in tall, 7 in from the carpet (p. 28).
- NET: "above the NET and within the perimeter of the NET, contacting the NET or ALGAE contacting the
  NET, and not in contact with a ROBOT on that ALLIANCE" (p. 48).
- AUTO CORAL knocked off in TELEOP loses its AUTO points but still counts for the AUTO RP; re-scoring
  that BRANCH restores them. Trough CORAL is untracked by location: removals take TELEOP CORAL first,
  re-scores restore AUTO CORAL first (p. 48).

## ALGAE on the REEF blocks BRANCHES

- 12 ALGAE start on the REEF, "6 ALGAE are staged on pairs of BRANCHES" per REEF (6.3.4.2 p. 45,
  Figure 6-3 p. 46). A CORAL touching an ALGAE does not score (p. 48), so the BRANCHES next to a staged
  ALGAE cannot be scored until it is removed: "To unlock all scoring locations on the reef, robots must
  dislodge algae from the reef" (game overview, p. 17). "Staged ALGAE will not contact CORAL placed on
  L4" (p. 45), so L4 is never blocked.
- Removing ALGAE must be done by the robot directly: "Using CORAL to dislodge ALGAE from the REEF" is
  a MAJOR FOUL example under G406 (p. 66).
- A further 6 ALGAE sit on top of the CORAL on the CORAL MARKS (p. 45).

## PROCESSOR -> opponent HUMAN PLAYER -> NET

- "Once an ALGAE passes through the PROCESSOR, it rolls past a scoring sensor array and into the
  opponent's PROCESSOR AREA" (5.5 p. 28). "HUMAN PLAYERS can score ALGAE in their NET once it has
  been passed to them via their opponent's PROCESSOR" (6.1 p. 41).
- So each PROCESSOR ALGAE (6 pts to us) hands the opponent HUMAN PLAYER an ALGAE worth up to 4 NET
  points. Net gain of a PROCESSOR score is 6 - (opponent HP NET success x 4). Also the HP may put
  ALGAE back onto the FIELD from their PROCESSOR AREA (G433 B, p. 73); PROCESSOR AREA storage is at
  most 4 ALGAE (G435, p. 73).
- At most one ALGAE and one CORAL held at a time (G409, p. 66).

## Coopertition (6.5.3, p. 49)

- Qualification only: "if at least 2 ALGAE are scored in each ALLIANCE'S PROCESSOR, all teams earn
  1 Coopertition Point, and the threshold for the CORAL RP decreases". BARGE lights show progress (p. 25).
- Average Coopertition Bonus points is the 2nd ranking sort criterion (Table 10-1, p. 122).
- Not a MATCH-points action, so not in `scoring.yaml` actions.

## Ranking Points (Table 6-2, p. 50; Qualification only)

- AUTO RP 1: "all non-BYPASSED ROBOTS LEAVE and at least 1 CORAL scored in AUTO".
- CORAL RP 1: "at least 7 CORAL scored on each level"; with Coopertition "at least 7 CORAL must be
  scored on each of 3 levels". 4 levels x 7 = 28 CORAL (21 with Coopertition).
- BARGE RP 1: "at least 16 BARGE points are scored" (e.g. deep 12 + shallow 6, or deep 12 + 2 PARKS).
- Win 3 RP, Tie 1 RP. The CORAL and BARGE RP thresholds "may increase" at District Championship and
  FIRST Championship events (footnote, p. 50).

## Penalties (Table 6-3, p. 50)

MINOR FOUL credits 2 points and MAJOR FOUL 6 points to the opponent. Not robot actions; left out.

## Vocabulary choices

- target kinds: `robot_starting_line` (LEAVE; the manual's name, 6.5.2 p. 48, is ROBOT STARTING LINE,
  "a black line that spans the width of the FIELD between each REEF and the BARGE", p. 22),
  `reef_l1`..`reef_l4`, `processor`, `net`, `barge_zone` (PARK), `cage_shallow`, `cage_deep`.
  Shallow vs deep is a per-team CAGE setting chosen before the MATCH (6.3.5 p. 46), so a concept
  climbs one or the other.
- methods: `place` (CORAL on a BRANCH or in the trough; ALGAE through the PROCESSOR opening, 7 in off
  the carpet), `shot` (ALGAE up into the NET), `drive_in` (LEAVE), `park` (BARGE ZONE), `climb` (CAGE).
- plans: `descore_algae` (remove REEF ALGAE to open BRANCHES), `feed_human_player` (PROCESSOR ALGAE for
  the HP), `coral_marks` (pick up the staged CORAL/ALGAE), plus the usual cycle and endgame words.

## What a points-per-match cycle model can and cannot credit

Can credit (plain per-action points): LEAVE, CORAL L1-L4 (AUTO and TELEOP values), PROCESSOR and NET
ALGAE, PARK, shallow and deep CAGE; the 3 s end-of-period assessment grace (as a release deadline).

Cannot credit without a hook or extra state:
- BRANCH capacity (1 CORAL per BRANCH, 12 per level) and the AUTO/TELEOP point bookkeeping when CORAL
  is knocked off: a model cycling to L4 forever over-counts after 12.
- BRANCHES blocked by REEF ALGAE until descored (descore time is a cost with no points of its own).
- The opponent HUMAN PLAYER's NET points from our PROCESSOR ALGAE, and our HP's NET points from theirs.
- Ranking Points (AUTO, CORAL, BARGE), Coopertition and its lower CORAL RP threshold: not MATCH points,
  and they depend on alliance partners and the opponent.
- Win/Tie RP, fouls, defence.

## Moved from hooks.py (2026-11-14)

The pack no longer has a `hooks.py` (packs are data only; the old file is in git tag
`archive/attempt-2`).

- Every scoring.yaml action has its own target kind.
- Not credited by attempt 2's cycle model: 1 CORAL per BRANCH (12 per level), BRANCHES blocked by
  staged ALGAE, ALGAE from REEF de-scoring, the opponent's NET ALGAE from our PROCESSOR, Ranking
  Points and Coopertition.
