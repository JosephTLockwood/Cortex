# Belt-in-tube elevator: the spec (2026-12-23)

A two-stage elevator with WCP's blocks and belt, drawn in SolidCraft by `cortex/concept/belt_elevator.py`. Inches, pounds.
Zero is the middle of the uprights on the floor: x forward, y left, z up. No game or arm behind it, so heights and loads are
guesses. **Practice only: nobody builds this robot.**

**In:** fixed uprights, one moving stage, a carriage, both belts and their clamps, the gearbox with one Kraken, stops at both ends,
the tubes that carry it, every bolt, nut and spacer. **Out:** what the carriage holds, cable chain, knee braces, height sensor.

## How it works
Each side has one belt. From the drive pulley it runs under the fixed upright, up **inside** it, over the top, down the gap to
the bottom of the stage, up inside the stage, over its top and down to the carriage. The other end goes from the carriage
straight down and back to the drive pulley. So the motor pulls the carriage up **and** down, and one belt moves both stages.
Friction decides which one moves first, so **both have to be clear at every mix of heights**. The left and right belts turn
opposite ways; two equal gears join them.

## Sizes
| | |
|---|---|
| Height, down | 41.5 to the top (42 was the limit in 2025) |
| Travel | stage 28.9 + carriage 21.4 = **50.3** |
| Carriage plates' middle | 12.5 above the carpet when down, 62.8 when up |
| Tubes left on each other, all the way up | bearings 5.5 apart (stage in the fixed uprights), 10 apart (carriage) |
| Middle to upright (y) | carriage 5.5, stage 6.75, fixed 8.0: 1/4 gaps, set by WCP's bearings |
| Fixed uprights, 2 | 2x1x1/16, 36.4 long, from 2.35 up; the block below ends 0.85 above the carpet |
| Stage uprights, 2 | 2x1x1/16, 30.65 long, joined by a 2x1x1/8 bar at the top and bottom |
| Carriage uprights, 2 | 2x1x1/16, 9 long, between two 1/4 plates |
| Base tubes, 2 | 2x1x1/8 on edge, rail to rail (24), at x 1 to 2 and -2 to -1 |
| Gear plates, 2 alike | 1/4, outside the base tubes: drive shafts at y +-1, z 2.75; return pulleys at y +-5.687, z 4.25 |
| Top brace | 1/4, a U behind the uprights, so they can't spread (2056 did this in 2025) |

## Drive and loads
| What moves (guess: 10 of it is stage and carriage) | Light | Middle | Heavy |
|---|---|---|---|
| Weight | 20 | 25 | 35 |
| Motor current to hold it (80 % efficient) | 13 A | 16 A | 23 A |
| Time for the full 50.3, `cortex.calc.linear` | about 1.1 s | 1.1 s | 1.2 s |

**9:1** (PlanetaryX 3:1 x 3:1), then a 24T pulley: 53 in/s flat out. At a 60 A motor limit the belts pull 93 lb together.

## Parts to buy
| Part | Number | Size from |
|---|---|---|
| Belt in tube block (8) | WCP-2113 | WCP's model, placed as it is |
| Corner bearing block (4): short spacers on top of the fixed uprights, long under the stage | WCP-2072 | WCP's model |
| The same with a plug, short spacers (4), on the carriage | WCP-1810 | WCP's model |
| Hard stop plates (8 halves) | WCP-2169, 2-pack | WCP's model |
| Belt, 18 mm wide HTD 5 mm, 12.8 ft a side | WCP-0598, 34 ft roll | [drawing](https://wcproducts.info/files/frc/drawings/Web-WCP-0598.PDF) |
| Drive pulley (2): 24T flanged halves and two slices, 1 in between the flanges | WCP-1444 + 2 x WCP-1445 | WCP's models |
| Return pulley (2) | WCP-1472 | WCP's model |
| 40T gear, 20 DP, 1/2 hex (2) | WCP-0711 | WCP's model |
| PlanetaryX, two 3:1 stages; Kraken X60 | WCP-1476, 2 x WCP-1473; WCP-0940 | as in `arm_drive_spec.md` |
| 1/2 hex shaft, bearings, spacers, collars | WCP-2053, 0783, 0786 to 0792, 0799 | the same |
| Tube 2x1x1/16; 2x1x1/8; plug (4) | WCP-0921; WCP-0922; WCP-2067 | the same |
| #10-32 button heads, Nylocks, spacers; thin nut | WCP lengths; WCP-0326 | `docs/pins.md`; WCP's model |

WCP's models: `https://wcproducts.info/files/frc/cad/WCP-2113.zip`, and the same with 2072.zip, 1810.zip, 2169.STEP, 1444.STEP,
1445.STEP, 1472.STEP, 0711.step, 0326.step.

## Finished means
1. Every hole in our parts has its screw, and every screw a stock length that holds.
2. Nothing touches with stage and carriage at any mix of heights; the smallest gap is written down.
3. A parts list with real numbers, and 1:1 laser files for the flat plates, checked by hand.
4. Width, height and gear plate thickness each changed once: everything follows, and the values are put back.
5. Start and end time, number of corrections, what was slow and what the tool can't do.

## Questions for the lead (we go on with the default)
1. **One Kraken or two?** 2056 used two. Default: one. A second would allow a faster gear ratio (theirs did its full travel in
   about 0.6 s).
2. **May the fixed uprights' blocks hang 0.85 above the carpet?** Higher costs the same in travel. Default: yes.
3. **How wide between the carriage uprights?** An arm that swings through needs its own width. Default: 10.
4. **Print the belt clamps, or machine them?** Default: print in nylon and test one before trusting it.
