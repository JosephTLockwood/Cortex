# REEFSCAPE 2025: decisions

| Date | Decision | Notes |
|---|---|---|
| 2026-11-13 | **Pack built as the kickoff dry run** (docs/ARCHITECTURE.md step 8, moved up before step 4b) to test "games are data" on a placement game with two piece types. rules.yaml, pieces/pieces.yaml + field dimensions, and scoring.yaml were extracted by three parallel agents from the pinned manual (sha256 dc6aa9dd..., 164 pages); everything passed `validate --quotes` on the first run. | Timing below. Engine gaps: `docs/references/reefscape_gaps.md` (retired; in tag `archive/attempt-2`). |
| 2026-11-13 | **Field elements and targets from the CAD**: the official STEP (Onshape version 2a3d0d95 "Start", sha256 2d7879eb..., the leftover export in the main checkout, checked against its export record) re-indexed with `index-field`; REEF branches, troughs, PROCESSOR, CORAL STATION, CAGE and NET measurements converted from the earlier measurement of the same STEP (commit 59356d2) by `field/convert_cad.py`; boxes, BARGE ZONE and ROBOT STARTING LINE tape, CORAL MARKS and staged ALGAE from the new index. Field frame = the CAD frame (red at +X). | No shared targets tool yet (gap G-11), so the converter is kept in the pack as the record. |
| 2026-11-13 | **Manual vs CAD cross-check** (inches, manual / CAD): L2 top 31.875 / 31.83; L3 top 47.625 / 47.70; L4 top 72 / 71.88; trough edge 18 / 18.0; PROCESSOR opening 28 x 20 at 7 / 27.76 x 19.98 at 6.99; CAGE bottoms deep 3.125 / 3.125, shallow 30.125 / 30.125; CAGE centres from mid-field 41.5, 84.375, 127.375 / 41.44, 84.37, 127.32; BARGE ZONE 46 x 146.5 / 46.0 x 146.5; CORAL STATION opening 76 wide / 75.98. | **Off by more than 0.5 in.:** CORAL STATION opening bottom 37.5 / 38.09 and height 7 / 6.4 (the CAD scan at 2.5 mm steps measures the clear opening; the manual may measure to a different edge). Mentor to look. |
| 2026-11-13 | **BRANCH opening = the branch's vertical extent** (pipe leaving the post to its tip, from the CAD), centred on the highest point: the window the held CORAL must be in for the `place` reach check. L1 troughs (an open shelf) get an ESTIMATED release window `trough_window` (A-049, 2026-11-14) as their opening height, so the placement model and reach check cover them (was gap G-09). BRANCH `capacity: 1` cited ("Only 1 CORAL can be scored per BRANCH", p.48); troughs have no limit (CORAL may stack, scoring_notes.md). | Interpretation for a mentor. |
| 2026-11-13 | **Which NET belongs to which alliance is UNCONFIRMED**: the manual text says only that each alliance has one (p.27) and the NET mesh is not in the CAD; both NET targets are `alliance: none`. | Mentor: read Figure 5-12 / the field drawings. |
| 2026-11-13 | **Estimates**: robot-generic values copied unchanged from CRESCENDO (A-031..A-039, A-048); game values (A-040..A-047) are engineering estimates with no REEFSCAPE trial or match data; bumper estimates set so the padding covers the 2025 BUMPER ZONE band (rules.yaml I-07). Piece properties A-010..A-027: CORAL mass is the printed 1.1-1.8 lb range as an ESTIMATED low/high (the cited range is `mass_range`); ALGAE has no printed weight. | 35 assumption rows. |
| 2026-11-13 | **Test concepts**: `coral_elevator` (should pass) and `broken/reach_l4_elevator_short` (reach). Not iterated for score. `coral_elevator` needed 16 builds to pass the checks: plain blocks on a wrist could not satisfy structure and self-collision together, and the `pivot_arm` template collides with a 3-stage carriage, so the passing robot has a fixed end effector with the CORAL held 4 in. proud of it (gaps G-05, G-06). | It passes every check, scores 65 points (110 before BRANCH capacity), and does not pass the gate: no intake trial for CHUTE loading, no placement trial (G-01, G-02). |
| 2026-11-14 | **`supplies: [coral]` on the four CORAL STATION targets** (step 2 game analysis), manual p.32: "A CORAL STATION is an assembly through which HUMAN PLAYERS feed CORAL into the FIELD." Cited in a comment beside the key in `field/targets.yaml`. | `analysis/priority.md` is the step 2 priority list. |
| 2026-11-15 | **The NET is a cited stand-in on the converted field**: `field/sim.yaml` NET `stand_in` (a 4 ft. x 12 ft. x 1/4 in. box, top at the 6 ft. 4 in. lowest point, at each `targets.yaml` net point) with a `NET.NET` site, so `net_algae` runs and its contact rule is judged on a NET body, not on the BARGE truss (A-052). The robot drives in level along the site frame's +x (from the -x side); which alliance scores in which NET stays UNCONFIRMED (row above). | The NET mesh is not in the CAD; a site on the BARGE would score a piece that hits the truss. The `reef_algae` task stays not in v1: a piece staged on the REEF needs a new intake kind, not pack data (docs/tools/tasks.md). |

## Dry-run timing (wall clock, 2026-11-13; one laptop, Claude Opus 5.5 in Claude Code)

| Stage | Start-end | Wall clock | Tokens (rough) |
|---|---|---|---|
| Read the architecture, game spec and reference pack | 20:58-21:00 | ~1 min | in the main session |
| Manual: pin, fetch from local copy, page text and index | 21:00-21:01 | ~1 min | small |
| Rules (agent) | 21:01-21:05 | 3.2 min | 127k (agent total) |
| Pieces + cited field dimensions (agent) | 21:01-21:05 | 3.5 min | 122k |
| Scoring + scoring notes (agent) | 21:01-21:03 | 1.8 min | 105k |
| Field CAD: re-index STEP (1 min), convert targets/elements, tape zones, staged pieces (parallel with the agents) | 21:01-21:06 | ~5 min | in the main session |
| Estimates, assumptions, hooks, registry, validate --quotes, pack review | 21:06-21:09 | ~3 min | in the main session |
| **Pack ready (manual pinned -> validated and reviewable)** | 21:00-21:09 | **~9.5 min** | ~354k in agents + main session |
| Two test concepts (16 builds for the good one) | 21:09-21:15 | ~6 min | in the main session |
| Engine gap fixes, tests, gap list | 21:15-21:23 | ~8 min | in the main session |

The main session's own token use was not metered separately; it read the reference pack and the shared
engine (~10 k lines of `frc/` sampled, not read in full). A kickoff weekend with a mentor review would add the
review time (the pack-review sheet is 240 lines).
