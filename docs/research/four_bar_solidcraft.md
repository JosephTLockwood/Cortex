# Three over-the-bumper intakes in SolidCraft: results (step 8, version 2, 2026-12-23)

Each went from a rough robot to a real mechanism with bought parts, laser files and a parts list. The lead's answers are in
[the brief](four_bar_brief.md). **Nothing has been cut or tried yet, and no person has checked the design.**

![2024 note, 2025 coral, 2026 fuel: down and folded](over_bumper_intakes.png)

(The picture is from before the new hard stops and the wires.)

## What they are

One folding 4-bar, three heads. The frame side, the links and the drive are the same parts for all three; only the head
changes. **Version 2** is wider, has a strong bar across the front of the fuel head, tube rollers for fuel, and stands on SDS's corner
blocks. One Kraken X44 on a 25:1 PlanetaryX turns a cross shaft through a pair of 36T gears; at each side a #25 chain (16T to
54T, 82 links) turns the crank: 84.4:1 in all. A second X44 turns the rollers by belt, 2:1.

| | 2024 note | 2025 coral | 2026 fuel |
|---|---|---|---|
| Head | steep ramp, one roller | 45 degree ramp, two rollers | two tube rollers and a front bar, the bumper is the ramp |
| Between the roller plates (version 1) | 22.5 in (20.1) | 22.5 in (20.1) | 22.5 in (20.1), rollers cover 21.25 |
| Reach past the frame (limit) | 11.2 in (12) | 14.3 in (18) | 11.9 in (12) |
| Highest point on the way (limit) | 23.0 in (48) | 23.0 in (42) | 23.0 in (30) |
| Folded, against the frame's front | level | level | level |
| Lowest part, intake down | 0.27 in | 0.26 in | 1.75 in |
| Weight, likely | 24.9 lb, 21.5 to 28.2 | 27.8 lb, 24.0 to 31.6 | 25.2 lb, 21.8 to 28.6 |
| Most it takes to hold it up, at the crank | 124 in-lb | 165 in-lb | 125 in-lb |
| Bought parts | 262 | 294 | 236 |

The motor gives about 410 in-lb at the crank at 40 A (motor data times 84.4, no friction), so holding is easy. That margin is for speed:
0.27 to 0.32 s to come down, at best.

## Checked

- Rough and real agree: the real one reads every shared size from the rough robot.
- `real_check --full`: nothing to fix on any of the three. Every hole has its bolt, belts and chains have the right length, nothing
  slides on its shaft, no part goes into another folded, down or in 52 steps between, and reach, height and frame limits hold.
- The holes for all three squeeze positions are in, and all three positions were put together and checked (quick check).
- Every laser file (35) was read back: hole sizes and outside size match the design. `make` now does that every time.

## Against strong teams

[The comparison](intake_comparison.md): links, weight, gearing and roller speed match theirs. Version 2 fixes what it found: rollers cover 21.25 in
(was 17; theirs about 25, on wider robots or with the links outside), the fuel head's front is a 2x1 tube on edge, about 7.7 times as strong as the old
roller shaft (hand sum), and fuel rolls on 2 in tubes. Against a slide on rails: [slide_or_fold.md](slide_or_fold.md).

## Mistakes the checks found on the way

A count of 2 rollers read as 2 mm; the motor belt pointing the wrong way; screws in the way of a link; sprocket bolts 0.002 cubic in
into the head's side when folded; a stop and a tower's corner past the frame when folded (seen in a picture, now checked);
screw heads under the ramp. Each is now something the kit refuses or `real_check` names, or is covered by a test.

## Defaults taken, for the lead to look at

1. The same links for all three. The brief's option A had its pivot over a swerve module, where the roller could not fold past.
2. Note: one roller. Coral and fuel: two, because one lets go before the piece is over the bumper.
3. Squeeze: three hole positions, 0.25 in apart. Middle: note 2 in to about 1.5; coral 4.5 to 4.25; fuel at most about 1 in.
4. Aluminium links and roller plates, polycarbonate head sides and ramp. **Polycarbonate gets routed, not lasered.**
5. Two pivots a side on short fixed shafts; one cross shaft and one 2x1 cross tube over the rails join the sides.
6. Towers bolt to the **outside** of the side rails and to SDS's corner blocks at the front (2 needed, $22 each, for MK5 modules). The
   frame gets 26.5 in wide there, and the side bumpers sit 3/8 in further out. Hard stops at both ends.
7. Current limit 80 A as a placeholder.
8. Note bumper bottom at 1.5 in, so its ramp can be short.
9. Fuel rollers: 2 in polycarbonate tube in a grippy sleeve, on printed plugs with a hex hole. The front bar stands on edge, because only
   1.6 in is left in front of the roller.

## Guesses to settle before cutting

- **The swerve module's height, 6.17 in**: from a spreadsheet, not SDS. Measure ours; the pivots sit just over it.
- The 12T motor pulley's flange, and that WCP-1740 is the screw that holds it on the motor. Needs SplineXS spacers beside it.
- Weights of the plain drawn parts, within 15 %.
- Folded, the corner blocks and the frame are what is furthest forward (13.00 in); the head is behind them.
- **The roller motor's belt**: 12 teeth, 9 mm wide, good for about 6 in-lb (another project's reading of the belt maker's tables, not
  checked). The motor gives 4.9 at 40 A and 10 at 80 A. Limit it to 40 A, or fit a bigger pulley.

## To prototype

- Does a note climb a 52 degree ramp, and a coral a 45 degree one?
- Fuel: about 3 in at the bumper's corner where no roller drives the ball. Does it carry over?
- The squeeze, and which wheel (2 in flex wheels are drawn).

## Strength and wires (2026-12-24)

Hand sums that read their sizes from the drawing (`loads` in `bumper_intake.py`), printed by every `real_check`. We ask for twice as
strong as needed. The lifting motor is taken at 80 A, our placeholder. **No mentor has looked at them yet.** Not in them: friction,
wear, and slamming onto a stop at full speed, so the software has to slow it down first.

| Part | Times as strong as needed | |
|---|---|---|
| Lower stop: bolts, and the plates under it | 3.2, 3.7 | was one #10 screw with spacers, which bent on paper even at 40 A |
| Upper stop | 12 | the same plates |
| Rocker's pivot: shaft, and its hole | 4.1, 3.1 | now held by two plates |
| Crank's pivot, its hole | 2.6 | |
| Chain; cross shaft | 3.9; 3.3 | the chain feels 199 lb at 80 A, and is rated 140 for years of running |
| 36T gears | 2.1 | GUESS: that they are 7075 aluminium |
| Fuel head's front bar, hit with 300 lb | 4.3 | GUESS: the 300 lb, about twice a robot |
| **Roller motor's belt, at 40 A** | **1.2** | GUESS: its rating of 6 in-lb. Not found in a maker's table yet |
| **Head sides' pivot holes, hit with 300 lb** | **1.0** | GUESS as above. Polycarbonate; aluminium would be about 4 |
| **Note and coral: the front roller's shaft, hit with 300 lb** | **0.5** | GUESS as above. It would stay bent: they have no front bar |

**The hard stops** are now three 1/4 in plates a side at each end, bolted flat to the tower; the link's edge lands on them.

**The roller motor's wires** go from its back end across to the left head side, through a 3/4 in hole, along the crank's inner face with
zip ties at both ends, and to a tie on the tower. Leave 4.4 in of loose wire at the crank's head end and 7.8 in at its pivot. The
room for the slack is drawn (orange, not in the parts list) and checked through the whole swing. GUESS: the wires lie flat, 0.5 x 0.2 in.
The first path ran into screw heads on the note and coral heads when folded; the check named them.

## Not done

Wires past the tower, and the bumper cut. A crash onto the stops. Threads need Loctite.

## Bought parts measured from the maker's own files

From wcproducts.info, kept in `.cache/intake_parts/`: WCP-0941 (Kraken X44, 12.5 MB), WCP-1802 (16T pulley, 2.1 MB), WCP-0565
(30T pulley, 3.5 MB), WCP-1296 (2 in flex wheel, 4.6 MB). From SDS's product page: `MK5 Corner Block.x_t` (0.6 MB).

## Files

- Rough: `cortex/concept/over_bumper.py`, `games/<game>/over_bumper.yaml`, `games/over_bumper_links.yaml`
- Real: `cortex/concept/bumper_intake.py`; `python -m cortex.concept.bumper_intake build --game <id>` writes the design,
  `laser/` and `parts.csv` to `.cache/intake/<id>/` in about half a minute
