# Elevators

Ours: `featurescript/elevator_detail.fs` (2026-12-12), a 2-stage cascade at the spec's numbers, built from
these rules: 2x1x1/16 stages with a 1/4 in gap (EL1), printed roller blocks at the tube ends (EL2), belt
rigging with one clamp per strand (EL3; stage 2 belt-in-tube inside each upright, so the centre line stays clear
for an arm that swings through it), printed top stops (EL6); EL5 braces and the EL7 cable chain are gap
lines. The rig concepts (`cxRigDefaults()` + `cxRigConceptBuild()`) give the travel, stage count and carriage
height that a detail has to meet; these rules say how the strong robots build it.

## 2025 numbers

Measured in the browser with Onshape's Measure tool (edge and vertex picks), or read from part
names where a team writes the stock into the name. "Name" means read from the part name, not
measured.

| | 1690 (2025) | 6328 "25O" | 6328 "25D" | 6995 (2025) | 254 clone (2025 off-season, pictures only) |
|---|---|---|---|---|---|
| Stages (incl. fixed) + carriage | 2 + carriage | 2 + carriage | 3 + carriage | 2 + carriage, the whole elevator on a pivot | 2910 drive/pivot + continuous elevator |
| Fixed stage tube | 50 x 25 mm (1.969 x 0.984), 40.32 long | 2x2, 37.000 long (outer edge, re-measured 2026-12-12) | 2x1, 31.97 long | 2x2x27 (name) | 2x2x1/16 central tube (post) |
| Moving stage tube | 40 mm wide (1.575), 39.33 long | 2x1, 37.0 long (edges 2 x 37.000; name "2x1 Long Inner Stage Elevator Tube") | 2x1, 33.44 and 35.47 / 35.84 long (inner: the two side edges differ, the end is not square) | 2x1x25 (name) | not shown |
| Carriage | 50 mm (1.969) tube, 9.84 long, 4 roller cartridges | 2x1 frame (top, bottom, uprights) | own sub-assembly | stage-mounted hand | not shown |
| Wall | not measured | 0.060 (WCP tube plugs) | 0.0625 (SDS tube plugs) | 1/16 (tube plugs) | 1/16 (post) |
| Nesting | not measured | side by side | side by side, 1.250 in pitch, 0.250 in gap | not measured | not measured |
| Rollers | printed/machined cartridge, 2 rollers on M5 shoulder bolts, 4x11x5 mm bearings, axes 2.402 apart | not visible in names | "SDS Elevator Block" | TTB "Elevator Bearing Block (Short Spacers)", F698Z 8x19x6 mm | WCP "Elevator Blocks" with track rollers |
| Rigging | belt ("BeltTensioned") | rope ("Strings"), wire-rope pulley 3434T74, printed pulley supports | rope, 3 loops a side, printed pulley holders and string guides | Dyneema, tension drum on 1/2 Thunderhex with a ratchet plate | belt in tube, continuous, clamp and tension blocks |
| Cables | | e-chain | | cable chain plates, cable pulley plates | |

2056 OP Robotics (2025 binder, `2056 B25 p.15`, read, not measured): a **2-stage continuous elevator on
SDS bearing blocks, driven inside the tubes by a WCP 18 mm wide HTD 5 mm belt**; inline gearbox 5:1 onto
a 30T pulley from 2 Kraken X60s (internal encoders); full range in about 0.6 s; aluminium and 3D
printed idlers on bearings give the drive pulley wrap; machined belt clamps and a sliding tensioner on
the carriage; 3/8 in plate carriage with the wrist gearbox built in, shifted up for reach; billet L
gussets inside the first-stage corners (clear of the bearings); knee braces to a sheet-metal corner
brace; a 3/8 in billet U plate stops the uprights splaying; WCP cable carrier; fixed frame 2x2,
attached to the chassis with 2x2 tube plugs; Limelights on both uprights.

## Rules

### EL1. Build the stages from 1/16 in wall tube, 2x1 for moving stages, 2x2 or 2x1 for the fixed one
- Numbers: 6328 "25O" fixed 2x2 x 37 in, moving 2x1 x 37 in; 6328 "25D" three 2x1 stages; 6995 fixed
  2x2 x 27 in, moving 2x1 x 25 in; 254's clone a 2x2x1/16 centre tube. Wall from the tube plugs they
  fit: WCP 0.060 (6328), SDS 0.0625 (6328), 2x1x1/16 and 2x2x0.06 plugs (6995). 1690 uses metric
  50x25 mm for the fixed stage and the carriage and 40 mm for the moving stage, lightened with a row of
  triangle pockets along the whole length. 2056 builds the fixed frame of 2x2 "for excellent lateral
  stiffness and mounting versatility" (2056 B25 p.15).
- Agree: 4 of 4 teams with readable stock use 1/16 in wall; 3 of 4 use 2x1 for moving stages; 3 of 3
  that name the fixed stage use 2x2 (6328 "25O", 6995, 2056).
- Basis: inferred (CAD and part names); 254 stated the 2x2x1/16 tube in the post (CD 504530/126).
- Seasons: 2025.

### EL2. Put the rollers in a block at each tube end, not on loose bolts through the tube
- Numbers: 1690's carriage has four "1290-Cartridge Version" blocks, each with 2 rollers on
  5 mm x 20 mm shoulder bolts riding 4x11x5 mm bearings, roller axes 2.402 in apart (measured);
  6328 "25D" uses the SDS Elevator Block; 6995 the Thrifty Bot bearing block (F698Z 8x19x6 mm
  bearings); 254 used WCP's new Elevator Blocks and says the block lets a roller run up in line with the
  next tube's rollers, "about 1 in more overlap per stage" (CD 504530/126); 2056 rides on SDS bearing
  blocks (2056 B25 p.15).
- Agree: 5 of 5 that show their rollers use a block (4 COTS, 1690 their own).
- Basis: explained by 254 (overlap); the others inferred from CAD.
- Seasons: 2025. New in 2025: COTS blocks from SDS, TTB and WCP replace drilled-through bearing stacks.

### EL3. Rig continuously with rope or belt; tension it at one place you can reach
- Numbers: 6328 both versions rope ("Strings": 3 loops a side, printed pulley holders on each stage,
  upper and lower string guides); 6995 Dyneema on a 1.5 in tension drum (1/2 in Thunderhex) with a
  ratchet plate; 254 a continuous belt inside the tubes, clamped and tensioned by two blocks in the
  central 2x2 (CD 504530/126); 1690 a belt with a "BeltTensioned" part; 2056 a WCP 18 mm HTD 5 mm belt
  inside the tubes, continuous, with machined belt clamps and a sliding tensioner on the carriage,
  idlers giving the drive pulley wrap, 2 Kraken X60 through 5:1 onto a 30T pulley, full range in about
  0.6 s (2056 B25 p.15). Chain appears only on 2910's telescoping arm (see `arms.md`, AR3).
- Agree: 5 of 5 elevators are rope or belt; 4 of 5 rig continuous (1690 not readable); 2 of 5 run the
  belt inside the tubes (254, 2056).
- Basis: 254 and 2056 explained where they tension; others inferred.
- Seasons: 2025.

### EL4. Make the inner stages a little longer and leave a few inches of stagger at rest
- Numbers: 6328 "25D" stage lengths 31.97 / 33.44 / 35.47-35.84 in (outer to inner; the inner tube's side edges differ, so its end is not square; re-measured 2026-12-12), the stages offset
  4.65 and 5.08 in in Z at rest; 1690 40.32 fixed, 39.33 moving, carriage 9.84 in; 6328 "25O" 37 fixed,
  37 moving. Overlap at full extension: **not measured** (no extended configuration in these
  documents); 254 extended range with their own hard-stop plates and made them interlock so the
  elevator is stiffer at full extension.
- Agree: lengths within 4 in of each other on every robot; the order differs (1690 shorter moving
  stage, 6328 "25O" equal, 6328 "25D" longer).
- Basis: inferred from CAD; 254 explained the interlocking stops.
- Seasons: 2025.

### EL5. Brace the fixed stage to the frame and fill tube ends where loads go in
- Numbers: 6328 "25O" ties the uprights with a 2x2 belly-pan cross tube, gussets
  ("Drivetrain to 2x2 Cross Tube Gusset", "Elevator Main 2x2 Gusset", "Top Elevator Gusset") and
  angled rear braces; 6328 "25D" metal tube inserts at the bottom; 6995 3D printed crush blocks inside
  the tubes at the belt plate, front box tube and main pivot, and aluminium nutstrips (#10-32,
  0.5 in pitch); 254 and 6328 tube plugs at every open end; 2056 billet L gussets inside the
  first-stage corners (to clear the bearings), knee braces to a sheet-metal corner brace, a 3/8 in
  billet U plate so the uprights can't splay, and the elevator bolted to the chassis through 2x2 tube
  plugs; its 1/16 in baseplate is fastened directly to the elevator gearbox (2056 B25 p.5, p.15).
- Agree: 4 of 4 with readable parts.
- Basis: explained by 2056; others inferred.
- Seasons: 2025.

### EL6. Hard stops at both ends of travel, as parts of their own
- Numbers: 6995 "Plate, Alu, hardstop" and "Revised Bottom Hardstop Plate"; 254 their own hard-stop
  plates, interlocking at full extension; 2910's telescoping arm a "Stage 1 Hard Stop" next to the
  chain anchor. 1690 puts Hall-effect sensors (printed holders) on the elevator for homing.
- Agree: 4 of 4 show a stop or a homing sensor.
- Basis: inferred, 254 explained. Extends PV1 (`pivots_hardstops.md`).
- Seasons: 2025.

### EL7. Carry the cables on an e-chain or a spring spool, designed in CAD
- Numbers: 6328 "EChain Retracted / Extended" parts (both states drawn); 6995 cable chain plates,
  cable pulley plates and a 3D printed constant-force spring drum; 2910 (2023) an E-chain spring
  spool on the arm; 2056 a WCP cable carrier to the carriage (2056 B25 p.15).
- Agree: 4 of 4 that show cables.
- Basis: inferred. Extends E3 (`electronics.md`).
- Seasons: 2025.
