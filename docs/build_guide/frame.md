# Frame, belly pan, bumpers, and the game piece's way in

Our frame for comparison (`featurescript/frame_detail.fs`): 26 x 26 in perimeter, four separate
2x1x1/8 rails on edge per SDS's MK5n guide, 17.5 in long, not joined at the corners; bottoms
1.75 in off the floor (measured on the MK5n); a 1/8 in pocketed belly pan riveted under the rails,
corners cut 7 in for the modules; bumpers on quick-release pins.

## 2024 numbers

| | 1690 | 2910 | 3005 | 2056 (binder) | 254 (binder) | Ours |
|---|---|---|---|---|---|---|
| Perimeter (in) | 25.59 x 25.59 | 26 x 26 drivebase + 4.2 in intake extension (26.5 x 30.25) | 26 x 26 | 28.5 x 30.6 frame assembly (2056 D p.4) | 27 x 27 (254 B p.10) | 26 x 26 |
| Rails | 25x50x3 mm 6061 on edge | 2x1x1/8 on edge, 1x1x1/8 stacked on the sides, 1x1x1/16 above | 2x1 MAX-pattern, 0.040 wall, 19 in between MAXSwerve corners | 2x1x1/8 U (no front tube) | 3x1x1/8 on edge | 2x1x1/8 on edge |
| Rail bottom off floor (in) | 0.79 | 0.75 | 2.75 | not drawn (rails) | not given | 1.75 |
| Front member underside (in) | 3.79 (front rail raised on 3 in posts) | 3.94 (extension tube); module rail 0.75 to 2.75 behind it | 2.75 (all rails) | about 3 (steel bar foot of a formed plate, scaled) | not given | 1.75 |
| Belly pan | steel 0.08 in, about 0.71 in up | 1/8 Al, 26 x 26, 85 pockets, about 0.63 in up | none; electronics on plates | 1/8 5052 solid, riveted | 1/8 Al pocketed, 1/2 in up | 1/8 Al pocketed, riveted under the rails, 1.625 in up |
| Height (in) | 12.0 | 21.6 (turret) | 26.8 | 24.1 tower | not given | 4.25 (intake only) |

## Rules

### F1. Give the game piece a way past the frame before anything else
- Numbers: the note is 2 in thick. Every measured robot's member over the note path is at least
  2.75 in off the floor: 1690 3.79, 2910 3.94 (then lifted over a 2.75 in rail top), 3005 2.75,
  2056 about 3. Clearance over the note: 0.75 to 1.94 in. Ours: 1.75 in, **blocked by 0.25 in**.
- Four ways, all seen in 2024:
  1. **Raise the front member only** (1690): the intake-side rail sits on two 1x2x3 in posts
     (1690-24-11112/11113), underside 3.79 in; every other rail stays low (0.79 in). Picture:
     `1690/shots/notepath_closeup.png`.
  2. **Replace the front rail** (2056): no front tube at all; a formed 1/8 in 5052 plate with a
     1x1 steel bar at its foot, about 3 in up, "so the NOTE can pass right under the chassis"
     (2056 B p.4; D p.46, p.52). The front module motors are inverted to clear the note (B p.6).
  3. **Raise the whole frame** (3005): rails 2.75 to 4.75 in, no belly pan; the note passes under
     every rail, so the intake works from both ends.
  4. **Lift the note over a low rail** (2910): the drivebase keeps a 2x1 front rail (21-01-05,
     0.75 to 2.75 in); the intake is a 4.2 in frame extension whose front tube is at 3.94 in, and
     its rollers lift the note onto a deck at about 4.1 in, between the narrow front MK4n modules
     (2910 TB p.5; R/27).
- Agree: 4 of 4 measured or drawn robots clear the note by at least 0.75 in; none passes it
  under a rail lower than 2.75 in.
- Basis: explained by 2056 (B p.4) and 2910 (TB p.5); 1690 and 3005 inferred from CAD.
- Seasons: 2024.

### F2. Use 1/8 in wall for drive rails
- Numbers: 2910 2x1x1/8 (measured 0.125), 2056 2x1x1/8 (D p.44), 254 3x1x1/8 (B p.10), 1690 3 mm
  (0.118). 3005 uses REV MAX-pattern tube, measured 0.040 in. Ours: 1/16.
- Agree: 4 of 5. 3005 differs (thin MAX tube, rails raised, many rivets).
- Basis: inferred from CAD and drawings; 1690 tells a story for it: the intake-side tube bent and
  dented after many heavy hits and they carried a spare (.../455350/106, /108).
- Seasons: 2024.

### F3. Keep the frame low and put weight in a low belly pan
- Numbers: rail bottoms 0.75 to 0.79 in (1690, 2910); belly pans 0.63 to 0.71 in off the floor
  (2910, 1690), 1/2 in (254, B p.10). 2910 stacks 1x1 on 2x1 to drop the pan and "stop the robot
  driving up onto notes" (TB p.5). 1690 used a steel pan for CG (.../455350/296). 3005 is the
  exception (no pan, rails at 2.75 in, see F1).
- Agree: 4 of 5.
- Basis: explained (2910 TB p.5, 1690 .../455350/265 and /296, 254 B p.10, 2056 B p.4).
- Seasons: 2024.

### F4. Pocket the belly pan, or rivet it solid as a stressed skin
- Numbers: 2910 pocketed (85 pockets, webs 0.113 min, 0.375 median); 254 pocketed diamond
  lattice (B p.10); 2056 solid 1/8 riveted with 1/4 in rivets on 1-1/4 in pitch as a stiffener
  (B p.10); 1690 steel solid (weight is the point).
- Agree: split 2 pocketed / 2 solid; the solid ones say why (stiffness, CG).
- Seasons: 2024.

### F5. Make the bumper on the intake side work for the intake
- Numbers: 2910 raises the front bumper so notes enter under it (front bumper bottom about 2.5 in
  off the floor in the CAD; TB p.5); 3005 uses "lifted backing" segments at both intake ends; 1690 found intake
  behaviour got worse when the bumper was fitted lower (.../455350/300).
- Agree: 3 of 3 robots with under-bumper intakes shape the bumper round it.
- Seasons: 2024.

### F6. Bumpers come off without tools
- Numbers: 2056: four segments, 5/16-18 studs with wing nuts dropping into U-slotted 1/4 in
  brackets (D p.29, p.51); 3005 1x1 bumper mount tubes (9A05 7.5 in, 9A06 12.5 in) at 4.75 in.
- Agree: shown by 2 of 5; the others don't say.
- Seasons: 2024.
