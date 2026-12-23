# Low arm drive: the spec both tools build (2026-12-23)

Built twice from this page: SolidCraft (T1) and Onshape (T2), then compared (T3, `docs/plan.md`). Inches, pounds. Zero is the
robot's middle on the floor: x to the speaker, y left, z up. Arm sizes come from `games/crescendo_2024/low_arm_dimensions.md`;
most are guesses. **Practice only: nobody builds this robot.**

**In:** two arm side plates and the tube between them, the hinge, the plates and tubes that hold it, a bought gearbox with a
Kraken, the chain to the arm, hard stops, every bolt, nut and spacer. **Out:** intake, shooter, rollers, swerve, the raised back
rail, wiring, encoder.

## Does it fit?
**Yes, but not on the hinge.** The hinge sits beside the back swerve modules, which start 8.3 in from the middle (y). A gearbox and
Kraken are 6 in long, so there is no room there. They go in front of the module and turn the arm by chain. The smallest changes:

| | Concept | Now | Why |
|---|---|---|---|
| What holds the hinge | posts, y 7.6 to 8.1 | 1/4 in plates, y 8.0 to 8.25 | the chain needs 0.5 in beside the arm; 0.05 in is left to the module, so **nothing may stick out of these plates behind x = -6.3** |
| Arm plate's tail | 0.8 in round the hinge | 1.25 to 1.3 in | the sprocket's bolts sit 1 in from the hinge |
| Hinge | 1 in tube, a guess | 1/2 in hex shaft that doesn't turn | team standard; bearings WCP-0783 in the arm plates |

The sprocket and chain hang to 0.87 in above the carpet; the arm plates already come down to 0.65 in. #35 chain, which WCP advises
for arms, is too wide for the gap.

## Loads and ratio
| Arm with rollers, motors and ring (guess) | Light | Middle | Heavy |
|---|---|---|---|
| Weight, balance point from the hinge | 9 lb, 10 in | 14 lb, 11.5 in | 20 lb, 13 in |
| Torque to hold it level (weight x distance) | 90 in-lb | 161 in-lb | 260 in-lb |
| Chain pull, holding (torque / 2.15 in) | 42 lb | 75 lb | 121 lb |
| Motor current, holding (80 % efficient) | 8 A | 14 A | 22 A |

- **Ratio 84.4:1:** PlanetaryX 5:1 x 5:1, then #25 chain 16T to 54T. The largest sprocket that stays above the arm plate's lowest point.
- Chain: WCP gives 154 lb working load, 1058 lb to break it. Heavy holds at 121 lb. At a 60 A motor limit it sees 323 lb, a third of breaking.
- Gearbox: at 60 A its output gives about 23 Nm; WCP's load test held 310 Nm.
- Hold to amp (101 degrees) takes about 0.3 s flat out, without slowing down. Plan 0.6 to 0.8 s.

## Sizes
| | |
|---|---|
| Hinge | x -8, z 3.135 |
| Arm plate, two alike, 1/4 in 6061-T6 | inner faces y +-7.25. Corners (along, off) from the hinge, arm level: (-1.3, -1.25) (1.3, -1.25) (6, -3.7) (18, -4.9) (18, 0.3) (5, 1.25) (-1.3, 1.25). **Arm length 18** moves the two tip corners |
| Arm tube | 2x1x1/8, on its side, middle 6.6 along, 0 off; a tube plug and 3 screws at each end |
| Sprocket on the arm | 54T on the left (+y) arm plate, 1/4 in ring plate between, 4 bolts on a 2 in circle at 45 degrees, heads outside |
| Side to side (y), left | arm plate 7.25 to 7.5, ring plate to 7.75, 54T to 7.868, its bolt heads to 7.969, hinge plate 8.0 to 8.25, 1/16 in shim (room for the bearing's flange) to 8.3125, gearbox to 11.31, Kraken to 14.27 |
| Small sprocket's shaft | bearing in the hinge plate, flange outside; hub against the bearing, held by a ring on the shaft's inner end at 7.536 |
| Hinge plate, two alike, 1/4 in 6061-T6 | corners from the hinge (x, z): (-3.0, 1.7) (-2.85, 2.8) (1.2, 3.45) (4.95, 3.45) (4.95, 1.3) (7.55, 0.6) (7.55, -1.35) (3.0, -1.35) (2.6, -1.9) (1.4, -1.9) (-0.9, -0.8) |
| Small sprocket and gearbox | 16T, left side, 4.0959 from the hinge (70 links), 29.5 degrees up: x -4.435, z 5.152. Gearbox on the outside, its 2.5 in side upright, 4 screws |
| Frame tubes, 2 a side | 2x1x1/8 on edge, from hinge plate to side rail (y 14), z 1.75 to 3.75, middle at 3.6 and 7.1 in front of the hinge; plug and 3 screws at each end, through a 1/2 in access hole in the rail |
| Chain tightener | small bearing on a bolt in a slot, on the upper (slack) strand; 0.4 in of travel |
| Hard stops, both sides | bolt in a 3/8 in spacer, tapped into the hinge plate: down at 11 degrees, where the arm rests in the hold position (lower, a held ring meets the floor plate), up at 114 |
| Arm positions | hold 11, podium 38.08, base 59.43, amp 112.02 degrees |

## Parts to buy
| Part | Number | Size from |
|---|---|---|
| PlanetaryX kit, two 5:1 stages | WCP-1476, 2 x WCP-1475 | WCP's model: holes tapped 0.68 deep; [loads](https://docs.wcproducts.com/welcome/gearboxes/planetaryx/general-info/load-ratings) |
| Kraken X60 | WCP-0940 | WCP's model |
| 54T plate, #25, HXL bore, 0.118 thick | WCP-1995 | WCP's model: 12 holes on the 2 in circle |
| 16T steel double hub, #25, 1/2 hex | WCP-0578 | WCP's model: hub 0.375 wide (our bench file said 0.25) |
| #25 chain, 70 links with a master link | WCP roller chain, 10 ft | [loads](https://docs.wcproducts.com/welcome/frc-build-system/belts-chain-and-gears/sprockets-and-chain) |
| Bearing, 1/2 hex, flanged (3) | WCP-0783 | WCP's model |
| Hinge shaft, cut to 16.5 | WCP-2053 | 1/2 hex stock |
| Gearbox shaft, cut from a 4 in one with a ring groove; ring | WCP-1367; am-2371 | WCP's model; [ring 0.035 thick](https://www.andymark.com/product-p/am-2371.htm) |
| Collar, 1/2 hex (2), inside the arm plates | WCP-0799 | WCP's model: 1.0 across, 0.25 wide |
| Tube 2x1x1/8; plug (10) | WCP-0922; WCP-2067 | WCP's model |
| Tightener bearing | R3-2RS, any maker | standard size 3/16 x 1/2 x 0.196 |
| #10-32 button heads, Nylock, spacers | WCP lengths, 90631A411 | `docs/pins.md` |

WCP's models: `https://wcproducts.info/files/frc/cad/WCP-0578.step`, and the same with 1995, 0799, 1367, 2067, 0783, 0940; `PlanetaryX.STEP`.

## Finished means
1. Every hole has its bolt, and every bolt the right length: at least 2 threads past a Nylock, at least 3/16 in into tapped metal.
2. The hinge shaft, gearbox shaft and arm can't slide sideways.
3. Nothing touches in the four positions or on the way between them; the smallest gap is written down.
4. A parts list with real numbers, and 1:1 laser files for the arm plate, hinge plate, ring plate and shim, checked by hand.
5. Arm length 18 to 20, then hinge to x -7.5, z 3.385, then arm plate 1/4 to 3/16: each once, everything follows, values put back.
6. Start and end time, number of corrections, what was slow and what the tool can't do.

## Questions for the lead (we go on with the default)
1. **Is a bought PlanetaryX right?** It is new (October 2026), and the team hasn't used one. Default: yes.
2. **Chain on one side or both?** Both halves the chain pull, but adds a shaft, sprockets and chain. Default: left side only.
3. **May the chain hang 0.87 in above the carpet?** Smaller sprockets hang higher but pull the chain harder. Default: yes.
4. **Could the hinge move forward past the modules (x -5 or more)?** Then the gearbox could sit on the hinge, without chain, but
   the intake, floor and shot angles all change. Default: no.
