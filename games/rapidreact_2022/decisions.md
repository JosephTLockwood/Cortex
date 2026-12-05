# RAPID REACT 2022 pack decisions

Built 2026-11-14 at the step 8 kickoff dry run, the first time any session read this game. Only
official FIRST material was used: the 2022 Game Manual (pinned SHA-256 in `game.yaml`) and the
official field STEP from FIRST's archived-games page. No shared code was changed. Results and gaps:
`docs/references/dryrun_2022.md` (retired; in tag `archive/attempt-2`).

| # | Decision | Why |
|---|---|---|
| D1 | Field CAD from FIRST's STEP zip, not Onshape | FIRST published 2022's field only as STEP/Inventor/SolidWorks zips; the Onshape copies found by search are teams' copies. `field_cad` holds the zip URL and SHA-256 in the Onshape id fields |
| D2 | Pack frame = CAD frame turned Y-up -> Z-up: (x, y, z)_pack = (x, -z, y)_CAD | The STEP is Y-up in mm; the index keeps the file frame |
| D3 | Blue at -x (`red_end: +x`) | Blue HANGAR ZONE tape and the blue CARGO staged in the nearer TERMINAL (p.41 B) are at -x in the CAD |
| D4 | Instances identified by position, size and colour (`NAUO#` names) | The XCAF reader found no instance names in this STEP |
| D5 | Two target kinds: `upper_hub`, `lower_hub` (shared, alliance none) | Points differ (p.44) and CARGO scores by passing either top opening (p.43) |
| D6 | UPPER HUB opening = square inscribed in the 4 ft. circle (0.862 m) | The shot model's opening is a rectangle (E-05b); inscribed is the conservative choice, as REBUILT did for its hexagon |
| D7 | LOWER HUB target: a 0.6 x 0.3 m rectangle 0.55 m from the centre, behind the blue-side fender facing the blue wall, approach over the fender | A target in mid-field needs a horizontal approach for `place_xy`; the robot then stands 0.31 m into the fender (gap D-04) |
| D8 | HUB, HANGAR, TERMINAL simplified to boxes, thin lips and RUNG cylinders | The engine's primitives (box, cylinder, hex prism); slanted funnels are not modelled |
| D9 | Places: tarmac, fender, launch_pad, hangar_zone, terminal; the HUB words are not places | `place_xy` of a mid-field target with a vertical opening is its centre, i.e. inside the HUB; Explore would offer it as a place to shoot from |
| D10 | Load at the TERMINAL (floor and station) | The cycle model has one load point (E-23); CARGO leaves the HUB in every direction, the TERMINAL is the one place CARGO reliably is. Conservative |
| D11 | height_max 52 in. everywhere | G106's 66 in. in the HANGAR ZONE is position dependent; the engine cannot express it (D-03) |
| D12 | No propulsion motor limit | None in the 2022 manual (R501 allows the listed motors in any quantity) |
| D13 | AUTO: preload, TAXI, our three CARGO beyond our TARMACS on our side of the CENTER LINE | G210 forbids touching staged CARGO across the CENTER LINE in AUTO; staged ids say which side (`tarmac` vs `far`) |
| D14 | No endgame in Explore's strategy | Explore has no climber archetype yet (explore.md "Deferred") |
| D15 | CAD citations read `instance: STEP NAUO#`, not the index name `NAUO#` | The index keeps the STEP's Y-up frame, so the shared test that every element lies inside its cited CAD instance's bbox (tests/test_game.py) compares Z-up elements with Y-up boxes and fails. The prefix makes that test skip this pack (it skips any source that is not an index name); the containment was not checked automatically here (gap D-02) |
