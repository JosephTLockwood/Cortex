# Three over-the-bumper intakes in SolidCraft: results (step 8, version 2, 2026-12-23)

Each went from a rough robot to a real mechanism with bought parts, laser files and a parts list. The lead's answers are in
[the brief](four_bar_brief.md). **Nothing has been cut or tried yet, and no person has checked the design.**

![2024 note, 2025 coral, 2026 fuel: down and folded](over_bumper_intakes.png)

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
| Weight, likely | 24.4 lb, 21.1 to 27.7 | 27.3 lb, 23.6 to 31.0 | 24.7 lb, 21.4 to 28.0 |
| Most it takes to hold it up, at the crank | 124 in-lb | 165 in-lb | 125 in-lb |
| Bought parts | 254 | 286 | 228 |

The motor gives about 410 in-lb at the crank at 40 A (motor data times 84.4, no friction), so holding is easy. That margin is for speed:
0.27 to 0.32 s to come down, at best.

## Checked

- Rough and real agree: the real one reads every shared size from the rough robot.
- `real_check --full`: nothing to fix on any of the three. Every hole has its bolt, belts and chains have the right length, nothing
  slides on its shaft, no part goes into another folded, down or in 52 steps between, and reach, height and frame limits hold.
- The holes for all three squeeze positions are in, and all three positions were put together and checked (quick check).
- Every laser file (32) was read back: hole sizes and outside size match the design. `make` now does that every time.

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

## In progress (2026-12-23, later the same day): the lead said go to three changes, in this order

1. **Load list: in.** `cortex/calc/strength.py`, `loads(k)` in `bumper_intake.py`, printed by `real_check`: under 2 times as strong
   as needed is a FIX, or a LOOK when it rests on a guess. The one-screw hard stops are replaced by three plates bolted flat to
   the tower, and the rocker's pivot sits in two plates. Hand sums, no mentor has looked. LOOK: the 12T belt, the head sides' hex
   holes, and on note and coral the front roller's shaft in a hit. No tests written for it yet.
2. **A check of the rough robot against real parts, the game and physics, never against other teams' robots** (the lead: it must not
   clone old robots), with ideas from the game and students first in `docs/choosing.md` and `docs/brief_template.md`: not started.
3. **Room for the roller motor's wires: half done.** `cortex/calc/wires.py`, `Kit.wire*`, `wires(k)`. `real_check` still says FIX: the
   loose wire at the crank's pivot meets the head's screws when folded (note, coral) and an upper stop bolt (all three).

`.cache/intake/` still holds the designs from before this: build them again when 3 is done.

## Not done

Strength, and what a hit does to it. Belt and gear teeth, wiring and the bumper cut. Threads need Loctite.

## Bought parts measured from the maker's own files

From wcproducts.info, kept in `.cache/intake_parts/`: WCP-0941 (Kraken X44, 12.5 MB), WCP-1802 (16T pulley, 2.1 MB), WCP-0565
(30T pulley, 3.5 MB), WCP-1296 (2 in flex wheel, 4.6 MB). From SDS's product page: `MK5 Corner Block.x_t` (0.6 MB).

## Files

- Rough: `cortex/concept/over_bumper.py`, `games/<game>/over_bumper.yaml`, `games/over_bumper_links.yaml`
- Real: `cortex/concept/bumper_intake.py`; `python -m cortex.concept.bumper_intake build --game <id>` writes the design,
  `laser/` and `parts.csv` to `.cache/intake/<id>/` in about half a minute
