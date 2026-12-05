# Plates: thickness by job, material, pocketing, bends

Ours: intake side plates 1/4 in (4.875 x 2.5 in, on side-rail holes), motor plate 1/4 in; not
pocketed.

## 2024 numbers

Plates counted by stock thickness (parts whose thinnest side is a stock size and the next side is
over 0.75 in), per subsystem:

| Team | 1/8 in or 3 mm | 3/16 in or 5 mm | 1/4 in | thicker | thinner |
|---|---|---|---|---|---|
| 2910 | climber 15, drivebase 20, intake 6, shooter 3 | | shooter/feeder 13, intake 5, climber 4 | turret 3/8, drivebase 1/2 x8 | |
| 1690 | frame 14 (3 mm), intake 2 | shooter 4 mm x4, climber 5 mm | intake 8, shooter 4, frame 5 | | belly pan 2 mm (steel) |
| 3005 | drivetrain 3 mm x3 | intake 5 mm x2, drivetrain 5 mm x8 | pivot 10 | drivetrain 1/2 x8 (MAXSwerve), pivot 1/2 | pivot 2 mm x22, climber 2 mm x10 |

Pocket webs, measured on every pocketed plate (`webs.json`):

| Team | Plate | Thickness | Pockets | Web min / median (in) |
|---|---|---|---|---|
| 2910 | shooter side plates 52-03-01/02 | 1/4 | 28 | 0.075 / 0.150 |
| 2910 | shooter plates 52-01-01/16 | 1/4 | 32 | 0.149 / 0.150 |
| 2910 | intake side plate 31-01-01 | 1/4 | 38 | 0.150 / 0.150 |
| 2910 | turret motor plate | 1/4 | 16 | 0.150 / 0.150 |
| 2910 | drivebase plates 21-01-12 | 1/4 | 34 | 0.180 / 0.187 |
| 2910 | intake plates 31-01-12/15 | 1/4 | 21 | 0.250 / 0.250 |
| 2910 | belly pan 21-01-21 | 1/8 | 85 | 0.113 / 0.375 |
| 1690 | shooter plates 1690-24-3111/3112 | 1/4 | 44, 35 | 0.163 / 0.197 |
| 1690 | intake plates 1690-24-1211/1212 | 1/4 | 25, 23 | 0.138 to 0.197 / 0.197 |
| 3005 | intake side plates 2A01/2A02 | 5 mm | 8 | 0.163 / 0.80 |
| 3005 | pivot plates 4A19/20/30/31 | 2 mm | 5 | 0.500 / 0.500 |

## Rules

### PL1. 1/4 in for anything that carries a bearing; 1/8 in for gussets, brackets and pans
- Numbers: side plates carrying rollers and bearings are 1/4 in on every robot (2910 intake and
  shooter, 1690 intake and shooter, 3005 pivot; 2056 0.250 6061 intake plates, D p.59; 254 1/4 in
  intake, turret and elevator plates, B pp.10-15). 3005's intake side plates are 5 mm (0.197).
  Brackets and climber plates: 1/8 in or 3 mm (2910 climber, 1690 frame brackets).
- Agree: 5 of 5 for bearing plates (3005 at 5 mm).
- Basis: inferred; 2056 changed polycarbonate intake plates to aluminium to stiffen the front
  (B p.8).
- Seasons: 2024.

### PL2. Pocket 1/4 in plate with 0.150 in webs (0.20 in on metric 1/4 in)
- Numbers: 2910's medians are 0.150 in on 1/4 in plate almost everywhere (6 of 7 plates); 1690's
  are 0.197 in (5 mm); 254 and 2056 pocket "heavily" with triangles (no numbers). 3005 barely
  pockets (8 large windows).
- Agree: 4 of 5 pocket; web 0.15 to 0.20 in where measured.
- Basis: inferred.
- Seasons: 2024.

### PL3. Brake-form sheet for brackets and long thin members
- Numbers: 2056 formed front plate and shooter side rails (B p.22, D p.46); 1690 laser-cut and bent
  brackets by a sponsor, hand brake for one-offs, avoid CNC-cutting 5052 in quantity
  (.../464838/113).
- Agree: 2 of 2 that say.
- Seasons: 2024.

### PL4. Materials by job
- 6061-T6 for tube and machined plate; 5052-H32 for formed sheet (2056 title blocks, D p.44-59);
  7075 for hex shafts and a solid front bar (2056 D p.56; 254 B p.11); steel only for a belly pan
  (1690) or a front bar (2056). Polycarbonate for covers and note guides (254 B p.13, 2056 B p.4).
- Seasons: 2024.
