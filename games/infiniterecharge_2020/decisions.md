# INFINITE RECHARGE 2020 pack decisions

Built 2026-11-14 at step 6b's blind kickoff run, the first time any session read this game. Only official FIRST
material was used: the 2020 Game and Season Manual (pinned SHA-256 in `game.yaml`) and FIRST's 2020 Layout and
Marking Diagram (pinned in `field_cad`). No field CAD was read. Results and gaps: `docs/references/history/blind_2020.md` (retired; in tag `archive/attempt-3-checklist`).

| # | Decision | Why |
|---|---|---|
| D1 | Field geometry from the manual and the Layout and Marking Diagram's reference dimensions; `field_cad` pins the diagram PDF (URL, SHA-256, file) | The Onshape / STEP field was not read in the time budget; every size the robot designs against is printed in the manual |
| D2 | Red ALLIANCE WALL at +x (`red_end: +x`); red TRENCH RUN at +y | Diagram sheet 3 tape colours: red LOADING ZONE in the +x wall, red TRENCH RUN tape along the +y guardrail |
| D3 | Three POWER PORT target kinds: `outer_port`, `inner_port`, `bottom_port` | Points differ (p.41); each opening is its own scoring sensor (p.39) |
| D4 | OUTER PORT opening = the hexagon's extents through its centre (0.88 m wide, 0.762 m tall); INNER PORT = its 13 in. diameter both ways | The shot model's opening is a rectangle and judges the window along the centre lines; an inscribed square (first try) left a 7 in. ball 0.1 in. in the INNER PORT, so no shot scored. Exact for a shot aimed at the centre, generous off-centre |
| D5 | INNER PORT shots ignore the OUTER PORT in front of them | The shot model has no field elements in the flight path (step 3 open problem 2) |
| D6 | LOADING BAY centre 60 in. off the long axis; RUNG 35 in. off the black BOUNDARY pair; RENDEZVOUS staging at one corner | Not dimensioned in the drawings read; scaled or judged, said so in each source note |
| D7 | Load at the LOADING BAY (`supplies: [power_cell]`, p.24) and the staged POWER CELLS on our side (TRENCH RUN, TRENCH, RENDEZVOUS POINT) | The cycle model's sources |
| D8 | HANG credited at 25 per robot in TELEOP; LEVEL (15, per ALLIANCE) only in `scoring_notes.md` | LEVEL needs the whole ALLIANCE's robots to balance |
| D9 | height_max 45 in. everywhere (I-02) | G17's ENDGAME exception in the RENDEZVOUS POINT is position dependent |
| D10 | `trench_clearance` (28 in.) is a field dimension | The analysis lists `*clearance*` dimensions beside the rule limits: fitting under the TRENCH is the game's packaging question |
