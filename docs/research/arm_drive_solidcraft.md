# Low arm drive in SolidCraft: results (T1, 2026-12-23)

Built from [the spec](arm_drive_spec.md) by a script, `cortex/concept/arm_drive.py`, in SolidCraft 0.69.1. T2 builds the same page
in Onshape; T3 compares. **Practice only: nobody builds this robot.** T2 should work from the spec and not read this page first.

![Hold](arm_drive_hold.png)

## For the comparison
| | |
|---|---|
| Start, end | 01:52:58 to 02:50:39 (2026-12-23), one sitting. About 15 minutes of that was the loads, layout and spec, which T2 gets for free |
| Head start | the screw, spacer, bearing and motor tables came from the earlier trial (`shaper_trial.py`); T3 should count that. Some of the time also went to reading for the elevator |
| Corrections needed | 6 (below) |
| Finished drive | 122 bought parts and 11 of ours: 83 screws, 5 Nylocks, 10 tube plugs, 3 bearings, 11 spacers and the rest |
| Built from nothing again | 22 s |
| One change and its hardware | 5 to 11 s |
| Collision check, one position | 80 to 130 s, with other work running on the computer |
| Swing 11 to 114 degrees, every 1 degree | 160 to 340 s |

## Finished means (the spec's list)
| | |
|---|---|
| 1. Bolts | **Yes.** Every used hole has its bolt, at a stock length. 9 holes and a slot on the right side stay empty, because left and right plates are the same part |
| 2. Nothing slides sideways | **Yes** by design: collars inside both arm plates; the gearbox shaft between its sprocket hub and a ring |
| 3. No collisions | **Yes**, in the four positions and every degree between. Only the four stop screws overlap their plate: that is their thread. Tightest: 0.031 in from the sprocket's bolt heads to the hinge plate, 0.037 in from the gearbox shaft's end to the arm plate, 0.050 in from a held ring to the floor plate |
| 4. Parts list and laser files | **Yes**, both checked against numbers worked out by hand; four files |
| 5. Three changes | **Yes.** Length: only the plate tips move. Hinge: all 122 parts move. Plate to 3/16: the tool picked other screws and spacers (126 parts). Each put back exactly |
| Opens in the window | **Yes**: it opened, settled and answered. Checked by its title and state; nobody has looked at it there yet |

**0.031 in is tight.** A plate that bows that much rubs on turning bolt heads. If this were real: flatter
screw heads there. A wider lane doesn't fit, the swerve module is 0.05 in away.

## The six corrections
1. The 16T sprocket's hub is 0.375 in wide, not 0.25 as our bench file says. Found by measuring WCP's model, before drawing.
2. The hinge plate's hex hole and the gearbox shaft were turned 30 degrees from the hex in them. Found by the collision check.
3. The groove cut the gearbox shaft into two bodies. Found by the collision check.
4. The hinge bearing was drawn turning with the arm; its bore stays with the shaft. Found by the collision check.
5. The lower stop at 10 degrees let a held ring press into the floor plate. Now 11, the hold angle. Found by the swing check.
6. The sprockets were 0.011 in too close for 70 links: I had written my own formula instead of using `cortex/calc/chains.py`. **No collision check
   would have found it**; reading the laser file against the spec did.

**Found later (2026-12-23, roadmap step 6): most hardware can follow by itself.** The drive was built again with the building kit
(`cortex/concept/kit.py`), which gives each bought part its place as an expression of the sizes instead of a number. Move the hinge in
SolidCraft's window and all 122 bought parts go along, to the same places a refit gives. With arm plates of 3/16 in, 102 of the
122 are right by themselves; the rest need another length, and that still takes a refit. Same parts list and laser files as below, for the drive
as it is and after both changes. The drive's own code went from 649 lines to about 210; the kit is about 620, written once.

**Found later (roadmap step 5):** the intake roller around the arm was typed in as 1.25 in across; the rough robot's
is 1.5. The clearances above were measured with the smaller one. Shared sizes now come from the rough robot.

## What was slow, and what it can't do
- **Collision checks are the slow part**, more than all the drawing. The whole swing in one call ran past 3 minutes, so it goes in ranges.
- The swing check leaves out pairs whose boxes never meet, so it hid the 0.031 in gap until asked for everything closer than 0.05 in.
- **The hardware didn't follow by itself** in this first build. It does now, but for lengths: see "Found later" above.
- The chain is a solid band: no links, no check that teeth mesh. Sprocket teeth are a plain disc, the gearbox and motor simple shapes.
- One pair (the gearbox bearing in its hole, same size) could not be measured; that is its press fit.
- Strength isn't checked: the loads in the spec are hand sums, on guessed weights.
- The mirrored-side holes stay in both plates; a real design might leave them out.

## Files
Design and laser files: `.cache/arm_drive/final/` (not in git; run `arm_drive.draw`, `fit` and `lasers` to make them again). Tests:
`tests/concept/test_arm_drive.py`, 9, about 3 minutes.

Downloaded, all from `https://wcproducts.info/files/frc/cad/`, kept in `.cache/arm_parts/`: WCP-0578.step (1,019,774 bytes), WCP-1995.step
(2,418,177), WCP-0799.step (570,610), WCP-2067.step (387,823), WCP-1367.step (63,658), PlanetaryX.STEP (28,719,155).
