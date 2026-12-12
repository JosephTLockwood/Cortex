# REBUILT 2026: scoring rules that are not plain points

What `scoring.yaml` does not credit, with where the manual says it. The cycle model credits only the
actions in `scoring.yaml`.

| Rule | Manual | In the pack | Why not data yet |
|---|---|---|---|
| HUB active / inactive by SHIFT | Tables 6-2, 6-3 (p.44-45) | Yes: one period per timeframe, 0 points in SHIFT 1 and 3 (I-10: we won AUTO) | - |
| Winning AUTO makes our HUB inactive first | 6.4.1 (p.44) | I-10 fixes the order | The order is decided in the match; both orders give 2 active SHIFTS. A block match could play both. |
| FUEL scored up to 3 s after a HUB deactivates or after 0:00 still counts | 6.5 A, B (p.45-46) | No | Needs time-resolved shots; the cycle model scores at the end of a trip. |
| Holding FUEL through an inactive SHIFT and dumping when it turns active | (strategy; no control limit, p.32) | No | The cycle model keeps cycling and scores 0 in inactive periods. |
| HUMAN PLAYERS score FUEL directly / feed through the CHUTE and CORRAL | 6.1 (p.39), G425 (p.74) | No | Not a robot action; would add alliance points independent of the concept. |
| TOWER LEVEL 1 in AUTO, max 2 robots | Table 6-4 (p.47) | Points listed (`tower_level1` auto 15) | The cycle model only plays `endgame` in the last period. |
| One TOWER LEVEL per robot in TELEOP; LEVEL 2/3 need BUMPERS above the LOW/MID RUNG | 6.5.2 (p.46) | Actions per RUNG kind | Reach checks the hook height only, not where the bumpers end up. |
| ENERGIZED (100), SUPERCHARGED (360) FUEL RPs, TRAVERSAL (50 TOWER points) RP | Tables 6-4, 6-5 (p.47-48) | No | Alliance totals; no RP model in the engine. |
| G420 TOWER protection: opponent climb awarded LEVEL 3 | p.73 | No | Fouls are not modelled. |
| Fouls (MINOR 5, MAJOR 15) | Table 6-6 (p.49) | No | Not modelled. |

## Not in scoring.yaml

- Design requirement `under_trench`: the robot fits under a TRENCH when stowed, i.e. its top is below
  the cited `trench_clearance` height (field.yaml), with a margin the design states.
- The HUB's active/inactive SHIFTS are per-period points in scoring.yaml.
- Real robots carry many FUEL per trip (no control limit, p.32); a simple cycle model moved one, a
  large underestimate. Inactive-HUB SHIFTS score 0.
