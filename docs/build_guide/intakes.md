# Intakes, including two different game pieces

Ours: a 4-bar intake that reaches over the bumper (`cortex/concept/bumper_intake.py`). The 2024 rules on the
piece's way past the frame are F1 and F5 (`frame.md`); rollers and belts are B3, P1 to P3.

## 2025 and 2023 numbers

| | 2910 (2025) | 2910 (2023, cone + cube) | 1690 (2025) | 6328 (2025) |
|---|---|---|---|---|
| Where | on the wrist, at the end of the arm | on the wrist | separate ground intake (2600) + two-sided end effector (3000) | ground intake (0600) + indexer (0800) + end arm / end effector |
| Rollers | coral drive shaft, V-roller cluster, horizontal roller, upper algae roller; 4 in OD x 1 in straight flex wheels | custom dead-axle rollers 1.625 OD x 13.5 in (measured), on 0.75 ID x 1 OD needle bearings with TTB 1/2 hex inserts, two stacked rollers 3.50 in apart centre to centre (1.875 in between surfaces) | star/compliant roller rows; am-3945 3 in compliant wheels; stacks of compliant wheels each side of the end effector | 1 in OD 1/2 hex sushi rollers 50A (am-4541), custom rollers |
| Spacers | "super spacers" of 0.625 OD x 0.035 wall round tube on 1/2 or 3/8 hex | | | |
| Plates | 1/4 in intake plates and ski plates | pocketed triangulated plates | sheet-metal flange (Edge-Flange) parts | |
| Drive | Kraken X44 and X60; HTD 5 mm 15 mm belts (58T, 105T), 15T and 29T pulleys | Falcon 500, HTD 9 to 18 mm belts | Kraken X44, Max Planetary cartridges, REV 90 deg gearbox; HTD 5 mm belts (225, 725 mm, 20 mm wide 305 mm) | belts 50T, 65T, 75T HTD5 |
| Two pieces | one wrist, different rollers for coral and algae; poses "Coral Ground Intake", "Coral Station Intake", "Algae Transit" | one roller pair, cone and cube both squeezed | ground intake for one piece, end effector for both | intake + indexer for coral; end arm |

2056 OP Robotics (2025 binder, read, not measured) passes CORAL along a chain of stages:
- Ground intake (`2056 B25 p.7`): 20 in wide, deploying; rollers on a Kraken X60 at 4:1 by belt,
  driving a shaft coaxial with the intake pivot (the motor stays inside the frame); pivot on a Kraken
  X44 through 51:1, a jackshaft joins both sides, #25 chain with inline turnbuckle tensioners; the
  pivot is 3/16 and 1/4 in aluminium plates bolted 1 in apart with the gearbox between them; the
  intake itself is 1/4 in polycarbonate held by large aluminium clamping plates (doubled where the
  bearings sit, so they stay put as it flexes); front roller of WCP star wheels on a 1-1/2 in x 1/8 in
  polycarbonate round tube with 3D printed end plugs and stub shafts; a floating top roller, a kicker
  roller and a smooth ramp take CORAL even when it arrives across the robot; a beam break retracts it.
- "Straightenator" (`p.9`): each side on its own Kraken X44 at 3:1, sides not coupled so CORAL can
  slip on one side; a current spike means a jam and the sides briefly run opposite; AndyMark compliant
  and star wheels centre it; 3D printed pulleys; it feeds under the elevator.
- Cradle (`p.11`): two-piece PA-CF print with dowel pins; two beam breaks (slow, stop); a printed lip
  and a step stop CORAL bouncing back.
- Gripper (`p.13`): 3 in compliant wheels on an X44 at 19.5:1 pinch ALGAE; the gripper takes CORAL
  from the cradle through side cut-outs; beam break for ALGAE and the hand-off.

## Rules

### IN1. Take two different pieces with separate roller sets on one wrist, chosen by pose
- Numbers: 2910 2025 names a coral drive, a V-roller cluster and a horizontal roller for coral and an
  "Upper Algae" roller for algae on the same wrist, and switches between them by arm pose (Coral
  Ground Intake, Coral Station Intake, Algae Transit configurations). 1690 puts compliant wheel stacks
  on both sides of the end effector; 2910 2023 squeezed cone and cube between the same 1.625 in
  rollers. 2056 takes CORAL off the floor with a dedicated intake and ALGAE with the gripper's 3 in
  compliant wheels, which also take CORAL from the cradle (2056 B25 p.7 to p.13).
- Agree: 4 of 4 two-piece designs score both pieces from one end effector; 3 of 4 give each piece
  its own rollers or its own way in.
- Basis: inferred from part and configuration names; explained by 2056.
- Seasons: 2025 (2023 for the cone/cube wrist).

### IN2. Rollers on dead axles: needle bearings in custom rollers, or round-tube spacers on hex
- Numbers: 2910 2023 1.625 in OD x 13.5 in custom rollers on 0.75 x 1 in needle bearings (5905K511)
  around a dead axle; 2910 2025 rollers built from 0.625 in OD x 0.035 in wall round-tube "super
  spacers" on 1/2 or 3/8 in hex.
- Agree: 2910 both years. Extends B3 (`bearings_shafts.md`).
- Basis: inferred.
- Seasons: 2025.

### IN3. Compliant wheels and soft rollers where the piece varies; 3 to 4 in wheels, 1 in sushi rollers
- Numbers: 2910 4 in OD x 1 in straight flex wheels; 1690 3 in compliant wheels (am-3945) and
  compliant stacks; 6328 1 in OD 50A sushi rollers (am-4541); 2056 3 in compliant wheels on the
  gripper, star wheels on a 1-1/2 in polycarbonate tube at the intake's front, compliant and star
  wheels in the straightenator (2056 B25 p.7, p.9, p.13).
- Agree: 4 of 4 2025 robots.
- Basis: inferred.
- Seasons: 2025. Compression (piece size minus roller gap): **not measured** for 2025; 2910 2023's
  roller pair leaves 1.875 in between surfaces.

### IN4. A ground intake separate from the scorer hands off; one on the scorer needs the arm to reach the floor
- Numbers: 1690 ground intake (2600) on its own pivot (725 mm HTD 5 mm belt) feeding the end effector;
  6328 intake (0600) + indexer (0800), a hand-off read from the sub-assembly names, not traced; 2910 2025 has no separate intake: the arm
  and wrist go to a "Coral Ground Intake" pose; 6995 tilts its whole elevator down to intake; 2056
  deploys a 20 in intake that hands to a straightenator, a cradle under the elevator and the
  gripper, each step watched by a beam break (2056 B25 p.7 to p.13).
- Agree: 3 of 5 separate; the separate ones keep the roller motor inside the frame (2056 coaxial
  with the pivot) and automate the hand-off with beam breaks.
- Basis: inferred; explained by 2056.
- Seasons: 2025.

### IN6. Build a deploying intake of polycarbonate with metal clamp plates, its roller motor on the pivot axis
- Numbers: 2056: 1/4 in polycarbonate arms clamped by large aluminium plates (doubled at the
  bearings so they stay seated as it flexes); roller X60 at 4:1 on a shaft coaxial with the pivot,
  motor inside the frame; pivot X44 at 51:1, a jackshaft between the two sides, #25 chain with
  turnbuckle tensioners; front roller star wheels on 1-1/2 x 1/8 in polycarbonate tube with printed
  end plugs (2056 B25 p.7).
- Agree: 1 of 1 read in detail; 1690's ground intake also drives its pivot by belt (725 mm HTD5).
- Basis: explained (2056). Fits our laser and print first rule; see PV1 to PV3 for the pivot.
- Seasons: 2025.

### IN7. Centre and unjam the piece with two independently driven sides
- Numbers: 2056's straightenator: each side its own Kraken X44 at 3:1, uncoupled so the piece can
  slip on one side; a current spike flags a jam and the sides run opposite briefly; compliant plus
  star wheels centre CORAL before the cradle (2056 B25 p.9).
- Agree: 1 of 1 that describes it.
- Basis: explained (2056).
- Seasons: 2025.

### IN5. Skis or ski plates where the intake meets the floor
- Numbers: 2910 2025 two 1/4 in "Intake Ski Plates" on 3/8 in tube-axle standoffs.
- Agree: 1 of 1 that shows a floor-contact part.
- Basis: inferred.
- Seasons: 2025.
