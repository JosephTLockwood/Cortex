# CRESCENDO 2024 scoring: notes for the mentor

Companion to `scoring.yaml`. Page numbers are PDF pages of the pinned manual (V10 Section 6).
Everything here is either not plain points, or a judgement call made while filling the YAML.

## Periods

- Only two MATCH periods exist. Section 6.4 (p. 45): AUTO "15 seconds long", TELEOP "the remaining
  2 minutes and 15 seconds (2:15)" = 135 s. The MATCH as a whole is "the 2-minute and 30-second
  MATCH" (6.1, p. 41).
- There is no endgame period. "Final 20 seconds 0:20" is only an audio cue in the ARENA timer table
  (p. 40, "Guitar Riff"), and several rules key off "the last 20 seconds" (G422 PODIUM protection
  p. 71, G430 HIGH NOTE delivery p. 73, STAGE ZONE protection examples p. 57/59). STAGE points are
  scored as TELEOP in `scoring.yaml`. A hook can treat t >= 115 s of TELEOP as "endgame".
- Not a period: "a 3-second delay between AUTO and TELEOP for scoring purposes" (p. 45).

## Assessment timing (6.5, p. 46)

- SPEAKER NOTES keep being assessed for up to 3 s after AUTO's 0:00 and up to 5 s after TELEOP's 0:00.
  A shot released just before the buzzer still counts if it reaches the sensor array in time.
- STAGE points are assessed "5 seconds after the ARENA timer displays 0:00 following TELEOP, or when
  all ROBOTS have come to rest", whichever is first.

## Table 6-2 column reading (p. 49)

The extracted text loses the table grid. Two-number rows read as AUTO then TELEOP (AMP NOTE 2/1,
SPEAKER NOTE not amplified 5/2). One-number rows were placed in a column by their meaning:
- LEAVE 2 -> AUTO only (6.5.2 p. 46: "at any point during AUTO").
- SPEAKER NOTE (AMPLIFIED) 5 -> TELEOP only (the AUTO cell is blank in the text; AMPLIFY needs the
  HUMAN PLAYER's AMP button). **Mentor: confirm against the PDF table.**
- PARK 1, ONSTAGE 3, ONSTAGE (SPOTLIT) 4, HARMONY 2, NOTE in TRAP 5 -> TELEOP (assessed at the end
  of the MATCH, 6.5 item C). **Mentor: confirm TRAP has no AUTO value in the PDF table.**

## Mutually exclusive / conditional actions (for hooks.py)

- `speaker_note` vs `speaker_note_amplified`: same physical action; which applies depends on the
  AMPLIFICATION state.
- `park` vs `onstage` vs `onstage_spotlit`: one per ROBOT. PARK requires BUMPERS "partially or
  completely contained in the STAGE ZONE" and "does not meet the criteria for ONSTAGE" (p. 46).
  ONSTAGE contact limits are the list A-H on p. 46 (one chain, own STAGE, etc.).
- `harmony`: "HARMONY points, as specified in Table 6-2 are awarded per additional ROBOT" (p. 47),
  i.e. 2 robots on one chain = 2 pts, 3 robots = 4 pts. Needs "more than 1 ROBOT is ONSTAGE via
  direct or transitive support from a single chain".
- `trap_note`: "max. 1/TRAP" (p. 49); "Each of the 3 wider walls have an opening, covered by a flap, which leads to a TRAP" (p. 28),
  so max 3 per alliance. A NOTE "is scored in the TRAP if it enters the TRAP from above (i.e. through
  the cutout above the AprilTag)" (6.5.1 p. 46).
- `onstage_spotlit`: SPOTLIGHT is a HUMAN PLAYER action: a HIGH NOTE scored on a MICROPHONE
  ("surrounds, i.e. encircles", 6.5.4 p. 47) makes ONSTAGE robots "paired with (i.e. below) the
  MICROPHONE" worth 4 instead of 3 (p. 48). 3 HIGH NOTES per AMP (p. 45); HIGH NOTES may only enter
  the FIELD in the last 20 seconds (G430 p. 73). The robot design question is only "climb under a
  MICROPHONE"; no robot scores a HIGH NOTE.

## AMPLIFICATION (6.5.3, p. 47) - state machine for hooks.py

- Bank: AMP NOTES count toward a bank of at most 2 ("can only 'bank' up to 2 NOTES at a time").
- Trigger: bank >= 2 and HUMAN PLAYER presses the AMP button -> SPEAKER AMPLIFIED "for 10 seconds or
  until 4 NOTES are scored in that SPEAKER, whichever comes first".
- Grace: a "3-second extension on the end of the nominal AMPLIFICATION time" for NOTES that entered
  within the 10 s but are not yet sensed.
- After it ends the bank must refill with 2 new AMP NOTES; AMP NOTES delivered while the bank is full
  or during AMPLIFICATION still score their AMP points but do not count toward the bank.
- Max value of one AMPLIFICATION: 4 x (5 - 2) = 12 extra TELEOP points over unamplified shots.

## Coopertition (6.5.5, p. 48)

- If both ALLIANCES press their Coopertition button (using one banked AMP NOTE each) "within the first
  45 seconds of TELEOP (i.e. remaining MATCH time is greater than 1:30)", all teams earn the
  Coopertition Bonus (Table 6-2: 1 Coopertition point) and the MELODY threshold drops.
- "A NOTE used for Coopertition is no longer eligible for contribution to AMPLIFICATION."
- Unused in Playoff MATCHES. Coopertition points are the 2nd ranking sort criterion (Table 10-1, p. 120).
- Not a MATCH-points action, so not in `scoring.yaml` actions.

## Ranking Points (Table 6-2, p. 49; Qualification only, 10.5.3 p. 120)

- MELODY 1 RP: at least 18 (15 with Coopertition Bonus) AMP & SPEAKER NOTES at Regional/District
  events; 21 (18) at District Championships; 25 (21) at the FIRST Championship. The footnote says the
  requirement "may increase" at District/FIRST Championship events.
- ENSEMBLE 1 RP: "At least 10 STAGE points and at least 2 ONSTAGE ROBOTS".
- Tie 1 RP, Win 2 RP.
- Ranking sort after RS: Coopertition points, MATCH points without fouls, LEAVE + AUTO NOTE points,
  STAGE points (Table 10-1, p. 120).

## Penalties (Table 6-3, p. 49)

FOUL credits 2 points and TECH FOUL 5 points to the opponent. Not robot actions; left out.

## Vocabulary choices

- target kinds used: `starting_zone` (leave), `amp`, `speaker`, `stage` (park, onstage, onstage_spotlit,
  harmony), `trap`. `starting_zone` and the STAGE ZONE are zones in the manual, but the validator only
  matches actions against `targets`, so `field/targets.yaml` needs a target of kind `starting_zone`
  (or the contract should let an action name a zone kind). PARK uses `stage` rather than a separate
  `stage_zone` kind to keep the target list small.
- methods: `shot` (SPEAKER), `place` (AMP, TRAP), `lob` (feeding NOTES across the field to a partner
  or the WING), `drive_in` (LEAVE, PARK), `climb` (ONSTAGE).
- places use manual names; CENTER LINE is spelled `centre_line` per the brief.

## Moved from hooks.py (2026-11-14)

The pack no longer has a `hooks.py` (packs are data only; the old file is in git tag
`archive/attempt-2`).

- Design requirement `under_stage`: the robot fits under the STAGE when stowed, i.e. its top is below
  the cited `stage_min_clearance` (field.yaml) minus the ESTIMATED `stage_height_margin` (A-038).
- AMPLIFIED SPEAKER NOTES and the SPOTLIT / HARMONY bonuses depend on alliance play; attempt 2's cycle
  model did not credit them.
