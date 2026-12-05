# CHARGED UP 2023 scoring: notes for the mentor

Companion to `scoring.yaml`. Page numbers are PDF pages of the pinned manual (Section 6 is V4).
Everything here is either not plain points per action, or a judgement call made while filling the YAML.

## Periods

- Only two MATCH periods exist. 6.2 (p. 44): AUTO is "15 seconds long"; 6.3 (p. 44): TELEOP is "the
  remaining two minutes and fifteen seconds (2:15)" = 135 s.
- There is no separate endgame period. 6.3 (p. 44): "The final thirty (0:30) seconds of the TELEOP
  stage is the ENDGAME". So `endgame_docked`, `endgame_engaged` and `park` are scored under `teleop`.
  A hook can treat t >= 105 s of TELEOP as ENDGAME. The `endgame_` prefix on the action names is a
  label only.
- Not a period: "There is a 3 second delay between AUTO and TELEOP for scoring purposes" (p. 44).

## Assessment timing (6.4, pp. 44-45)

- CHARGE STATION is assessed "3 seconds after the ARENA timer displays 0 following AUTO" and again
  3 s after TELEOP's 0 (with PARKING). Not continuously: a robot only has to be DOCKED/ENGAGED at
  that instant, so a balance reached at 0:00 has to hold for the 3 s.
- GRID scoring "continues for up to 3 seconds" after AUTO's and TELEOP's 0 (p. 45).
- AUTO points stay with the piece: "If a GAME PIECE scored in AUTO gets removed from its NODE during
  TELEOP, the AUTO points are removed" and are restored if a piece is scored in that NODE again (p. 45).

## Table 6-2 column reading (p. 47)

The extracted text loses the grid. Two-number rows read as AUTO then TELEOP (GAME PIECES rows 3/2,
4/3, 6/5; DOCKED and not ENGAGED 8/6; DOCKED and ENGAGED 12/10). One-number rows were placed by meaning:
- MOBILITY 3 -> AUTO only ("at any point during AUTO").
- LINK 5, PARK 2, SUPERCHARGED NODE 3 -> TELEOP (the AUTO cell is blank in the text; PARK is assessed
  at the end of TELEOP per 6.4 item C). **Mentor: confirm LINK has no AUTO value in the PDF table.**
- The DOCKED/ENGAGED rows are each split into an AUTO action and a TELEOP action, same quote.

## GAME PIECE scoring criteria (Table 6-1, p. 45)

- Bottom ROW (HYBRID NODE), CONE or CUBE: "Fully contained in GRIDS and touching FIELD carpet,
  BARRIER in only 1 HYBRID NODE" (or touching carpet/BARRIER in only 1 HYBRID NODE). No orientation
  requirement; a dropped or pushed-in piece counts. Design: an intake that can spit forward, or a
  bumper push, is enough.
- Middle/Top CONE NODE (a pole), CONE only: "The top of the CONE NODE is contained within the volume
  defined by the conical surface of the CONE". The CONE must be dropped over the pole, open end
  down (tip up). A CONE lying on its side or tip-down does not score. Design: control CONE orientation
  (tip direction) at the intake, or re-orient before placing.
- Middle/Top CUBE NODE (a shelf), CUBE only: "partially or completely (regardless of inflation state)
  supported by a CUBE NODE" (or by a CUBE on the node). No orientation requirement. A CUBE can land
  there from a throw (see Methods).
- A piece "may not be supported directly or transitively by an ALLIANCE ROBOT" (p. 46): the robot
  has to let go and move away.
- Grid layout (5.5, p. 26): each GRID has "3 HYBRID NODES", "2 CUBE NODES", "4 CONE NODES"; the
  bottom ROW is 9 HYBRID NODES; "The middle ROW and top ROW each consist of 6 CONE NODES and 3 CUBE NODES".
  Per alliance: 27 NODES (3 GRIDS), max one counted piece per NODE until the set is complete.

## LINK (6.4.1, p. 45; Table 6-2 p. 47)

- "An ALLIANCE earns 1 LINK if 3 adjacent NODES in a ROW contains a scored GAME PIECE." 5 points each.
- "A scored GAME PIECE only contributes towards 1 LINK at a time." LINKS are assessed "in a manner
  that optimizes the number of LINKS awarded". So a full ROW of 9 = 3 LINKS; max 9 LINKS (45 pts).
- Adjacency is along the ROW: "A ROW is a series of 9 horizontally adjacent NODES" (p. 26), so a LINK
  can span two GRIDS. **Mentor: confirm with Figure 6-2 (p. 46).**
- Not in `scoring.yaml`: a LINK has no single target kind (it can be 3 HYBRID NODES, or CONE-CUBE-CONE
  in the mid/top ROW), so it cannot be written honestly as one action.

## SUPERCHARGED NODES (6.4.1, p. 46)

- Only once "all ALLIANCE'S NODES are populated with a scored GAME PIECE, i.e. the set of GRIDS is
  complete". Then "A NODE is SUPERCHARGED if it contains more than 1 scored GAME PIECE"; "A GAME PIECE
  may only SUPERCHARGE 1 NODE". 3 TELEOP points per SUPERCHARGED NODE (Table 6-2).
- Extra pieces on a complete set "do not earn ROW-specific points or contribute to LINKS". The node-type
  rule still applies ("a CONE cannot score on a CUBE NODE", p. 46).
- Not in `scoring.yaml` for the same reason as LINK: any NODE kind can be SUPERCHARGED, and the
  value depends on the whole-alliance GRID state.

## CHARGE STATION (6.4.2, p. 47)

- DOCKED: "contacting only the CHARGE STATION and/or other items also directly or transitively fully
  supported by the CHARGE STATION".
- ENGAGED: "the CHARGE STATION is LEVEL" and "all ALLIANCE ROBOTS contacting the CHARGE STATION are
  DOCKED". LEVEL: "within approximately 2½° of parallel to FIELD carpet" (5.4, p. 23).
- Points are per ROBOT ("Each ROBOT"), so 3 robots ENGAGED at end of MATCH = 30.
- AUTO: "1 ROBOT max in AUTO" for both DOCKED rows (Table 6-2). A second docked robot in AUTO earns nothing.
- ENGAGED is a property of the whole station: one undocked alliance robot touching it (e.g. a wheel
  on the ramp from the carpet) removes ENGAGED for everyone.
- `docked` vs `engaged` are mutually exclusive per robot; PARK requires "does not meet the criteria for
  DOCKED" (p. 47), so per robot at end of MATCH it is one of park / endgame_docked / endgame_engaged.

## MOBILITY and PARK

- MOBILITY: "each ROBOT whose BUMPERS have completely left its COMMUNITY at any point during AUTO"
  (p. 47). Once is enough; it need not come back.
- PARK: BUMPERS "completely contained within its COMMUNITY" (p. 47), assessed 3 s after TELEOP's 0 (p. 45).

## COOPERTITION BONUS (Table 6-2, p. 48)

- "At least 3 GAME PIECES scored on each ALLIANCE'S CO-OP GRID" (the centre GRID). Effect: "The
  SUSTAINABILITY BONUS threshold is reduced to 5 LINKS for both ALLIANCES". No MATCH points.
  Needs the opponent to cooperate.

## Ranking Points (Table 6-2, pp. 47-48; Qualification only)

- SUSTAINABILITY BONUS, 1 RP: "At least 6 LINKS scored." (p. 47); 5 LINKS with the COOPERTITION BONUS (p. 48).
- ACTIVATION BONUS, 1 RP: "At least 26 total CHARGE STATION points earned in AUTO and/or ENDGAME." (p. 48).
  E.g. AUTO ENGAGED 12 + 2 end ENGAGED 20 = 32; or 12 + 10 + 6 = 28; 3 robots end ENGAGED alone = 30.
- Tie 1 RP, Win 2 RP. "An ALLIANCE can earn up to 4 Ranking Points (RP) per Qualification MATCH" (p. 48).
  "There are no Ranking Points in Playoff MATCHES."
- G405 (p. 62): moving a scored piece from an opponent's NODE gives the opponents the SUSTAINABILITY
  BONUS RP (plus a FOUL).

## Penalties that matter to design

- Table 6-3 (p. 48): FOUL = "a credit of 5 points"; TECH FOUL = "a credit of 12 points" to the opponent.
- G107 (p. 53): no extension beyond the FRAME PERIMETER of more than 48 in.; TECH FOUL "if the
  over-extension scores a GAME PIECE". Limits arm reach to the top NODES.
- G108 (p. 54): a ROBOT whose BUMPERS are in the opponent's LOADING ZONE or COMMUNITY "may not extend
  beyond its FRAME PERIMETER": stow before crossing.
- G403 (p. 61): outside its LOADING ZONE or COMMUNITY a ROBOT "may not have CONTROL of more than 1 GAME
  PIECE": one-piece intake is enough for transit.
- G404 (p. 62): "A ROBOT may not launch GAME PIECES unless any part of the ROBOT is in its own
  COMMUNITY"; launched includes "shot into the air, kicked across the floor, or thrown in a forceful way".
  TECH FOUL per GAME PIECE.

## Vocabulary choices

- Target kinds: `hybrid_node`, `cone_node_mid`, `cone_node_high`, `cube_node_mid`, `cube_node_high`,
  `charge_station`, `community` (zone; MOBILITY and PARK). `field/targets.yaml` must define all of them.
- Methods: `place` (arm/elevator lowers the piece onto a pole or shelf, or into a HYBRID NODE);
  `shot` (a CUBE thrown onto a CUBE shelf: CUBE scoring has no orientation rule, and G404 allows
  launching while any part of the robot is in its own COMMUNITY; a CONE must land over a pole open-end
  down, so `shot` is CUBE-only in practice); `drive_in` (MOBILITY, pushing a piece into a HYBRID
  NODE); `dock`, `engage` (CHARGE STATION); `park`. `lob` left out: no target in 2023 needs a high arc,
  and launching outside the COMMUNITY is a TECH FOUL, so there is no feeding across the field.
- Places use manual names; CENTER LINE is spelled `centre_line`; `substation_area` is the SUBSTATION
  AREA in 6.1.1 (p. 43), `staging_marks` the 4 STAGING MARKS between COMMUNITY and CENTER LINE.

## What the engine cannot express

Each item is a rule `scoring.yaml` can't hold as data; a hook or a later engine feature would need it.

1. LINK (p. 45): 5 points per 3 adjacent scored NODES in a ROW, each piece in only one LINK, assessed
   to maximise the count. Needs NODE positions (index 1-9 per ROW) and an alliance-wide GRID state.
2. SUPERCHARGED NODE (p. 46): only after all 27 NODES are filled; extra pieces earn 3 instead of
   their row value, and no LINK credit. Depends on the whole-alliance GRID state.
3. One counted piece per NODE (p. 46: "only 1 GAME PIECE is counted per NODE") and 27 NODES per
   alliance: the engine has no NODE capacity, so a cycle model could score unlimited pieces on top.
4. A NODE accepts only one piece type (p. 45 Table 6-1; p. 46 "a CONE cannot score on a CUBE NODE"):
   held only by naming target kind + piece per action; nothing stops a concept pairing a CONE with a
   `cube_node_*` target unless the engine checks for a matching action.
5. CONE orientation (p. 45): a CONE scores on a pole only open-end down. No orientation field in an action.
6. CHARGE STATION points depend on how many robots are on it (p. 47: "1 ROBOT max in AUTO") and on
   the station being LEVEL with every touching alliance robot DOCKED (ENGAGED is all-or-nothing for
   the alliance). Points are per robot but the condition is per alliance.
7. Mutually exclusive end states per robot (p. 47): PARK only if not DOCKED; DOCKED vs ENGAGED.
8. AUTO points travel with the piece (p. 45): removed if the piece leaves the NODE in TELEOP, restored
   if the NODE is refilled.
9. Assessment instants (pp. 44-45): CHARGE STATION/PARK assessed 3 s after 0; GRID scoring has a 3 s grace.
10. Ranking Points (pp. 47-48): SUSTAINABILITY (6 LINKS, 5 with COOPERTITION), ACTIVATION (26 CHARGE
    STATION points in AUTO and/or ENDGAME), Win/Tie. Alliance-level thresholds, not points.
11. COOPERTITION BONUS (p. 48): depends on both alliances' CO-OP GRIDS.
12. ENDGAME as the last 30 s of TELEOP (p. 44): no sub-period, so "end of MATCH" actions are just `teleop`.
13. Launch legality by robot position (G404 p. 62): `shot` is legal only with part of the robot in its
    own COMMUNITY; the engine has no per-method position constraint.

## Moved from hooks.py (2026-11-14)

The pack no longer has a `hooks.py` (packs are data only; the old file is in git tag
`archive/attempt-2`).

- Several actions share a target kind: a HYBRID NODE takes a CONE or a CUBE for the same points
  (Table 6-2, p.47); the CHARGE STATION earns the end-of-MATCH DOCKED / ENGAGED points.
- Not credited by attempt 2's cycle model, so weigh them by hand in the game analysis: LINKS,
  SUPERCHARGED NODES, ENGAGED (needs every alliance robot DOCKED and the station LEVEL), node capacity
  (27) and the ranking points.
