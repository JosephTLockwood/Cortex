# Power transmission: belts, chain, gears, ratios

Ours: X44 16T SplineXS (WCP-1802) to 30T HTD (WCP-0565), 44T 9 mm HTD belt (WCP-2433), 1.875:1,
2.019 in centres.

## 2024: every two-pulley belt, measured

Each belt's arcs are centred on its pulleys; the centre distance is measured, and `cortex.calc`
gives the pulley pair that the belt's tooth count puts at that distance (to 0.001 in).

| Team | Belt | Centres (in) | Pulleys (fit) | Where | Team's claim |
|---|---|---|---|---|---|
| 2910 | 40T HTD 5 mm | 2.349 | 12:20 | intake motor | 12:20 HTD (TB p.5): **confirmed** |
| 2910 | 48T HTD | 3.182 | 12:20 (arc radii same as the 40T's) | intake motor | 12:20: confirmed |
| 2910 | 47T HTD x4, 67T HTD x2 | 2.657, 4.626 | 20:20 | roller to roller | |
| 2910 | 35T HTD | 1.959 | 12:18 | turret | |
| 2910 | 107T HTD | 7.329 | 18:46 | turret | |
| 2910 | 98T HTD (490-5M-09) | 6.756 | 18:40 | shooter/feeder | |
| 2910 | 64T HTD 15 mm | 2.836 | 18:49 | shooter/feeder | |
| 2910 | 131T HTD 15 mm | 9.731 | 24:40 | shooter/feeder | |
| 1690 | 67T GT2 x2 | 2.772 | 16:24 | intake motor | 16:24 GT2 (.../455350/60): **confirmed** |
| 1690 | 95T GT2 | 2.738 | 36:60 | shooter | 60:36 up (.../455350/38, /88): **confirmed** |
| 1690 | 70T GT2 x2 | 2.008 | 36:36 | shooter | |
| 1690 | 80T GT2, 70T GT2 | 3.307, 2.717 | 24:24 | shooter, trigger | |
| 1690 | 160T GT2 | 6.607 | 38:58 | shooter | |
| 1690 | 50T HTD x2 | 2.191 | 18:36 | shooter | |
| 3005 | 90T GT2 x4 | 3.181 | 30:42 | launcher | |
| 3005 | 145T, 161T, 200T, 140T GT2 | 6.79 to 10.04 | 30:30 | intake roller to roller | |
| 3005 | 100T GT2 | 3.230 | 36:54 | pivot | |

(Equal arc radii give equal pulleys; where the fit names two pairs of the same centre the arc
radii pick one.) Belts wrapping three or four pulleys (2910's double-sided 98T shooter belt,
93T/70T turret belts, 3005's 90T idled belts) are not checked by this method.

## Rules

### P1. Drive rollers with belts; link rollers 1:1 on one pulley size
- Numbers: every intake in 2024 is belt driven, and roller-to-roller links are 1:1 (2910 20:20 x6,
  3005 30:30 x5, 1690 24:24 and 36:36).
- Agree: 3 of 3 measured; 2056 (B p.8) and 254 (B p.11, p.13) also belt their rollers.
- Basis: inferred.
- Seasons: 2024.

### P2. Gear the intake motor down about 1.5 to 1.7:1 into the first roller
- Numbers: 2910 12:20 (1.67:1, Kraken X60, 1.25 in rollers); 1690 16:24 (1.5:1, Falcon, 1 in
  rollers); 254 "about 15 ft/s surface speed" (B p.11). Ours: 1.875:1 (X44, 2 in roller).
- Agree: 2 of 2 measured, close. Ours is in the same range once roller size is counted: what
  matters is surface speed, to check against the drivetrain.
- Seasons: 2024.

### P3. HTD 5 mm when there is room, GT2 3 mm when there is not
- Numbers: 2910 is all HTD 5 mm (9 and 15 mm wide); 1690 and 3005 are mostly GT2 3 mm (1690 uses
  HTD only on two 50T shooter belts); 2056 and 254 don't say.
- Agree: split; the choice follows packaging (1690 and 3005 have the densest layouts).
- Seasons: 2024.

### P4. Chain only where the torque is high or the ring is large
- Numbers: 2910 turret: custom 140T #25 sprocket in the turret ring (TB p.7), 164-link #25; shooter
  pitch: 64T #25 (REV-21-1972) with 120-link chain; 3005 pivot: 16T #25 hub sprockets; 2056 shooter
  pivot sprocket (B p.14). No chain on any roller.
- Agree: 3 of 3 that have a pivot or turret drive.
- Seasons: 2024.

### P5. 20 DP gears for reductions
- Numbers: 20 DP everywhere it is named: 2910 (VEX 217-xxxx, WCP-0121/0123, WCP-1010 SplineXS
  pinions), 1690 (VEX 217-5450/5454/3209), 3005 (REV-21-19xx), 254 (B p.12, p.16).
- Agree: 4 of 4.
- Seasons: 2024.
