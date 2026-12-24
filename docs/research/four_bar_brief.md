# Brief: deploying four-bar intake block (`cxFourBarIntake`)

Brief for a block, not a game concept (`docs/brief_template.md`). Nothing about the default link geometry is
built until the questions below are answered; the research is `docs/build_guide/four_bar.md`, the maths
`cortex/calc/fourbar.py`.

## Pitch

"Add a deploying four-bar intake to Cortex" (`docs/plan_onshape.md`, "Intake blocks"), next to `cxIntake`.

## What I understood

- **Robot type**: any concept that picks up over the bumper; a drop-in for `cxIntake` with the same connectors
  (`mount`, `pivot`, `mouth`, `handoff_out`) and the same poses (`stow`, `intake`), so the hand-off check and the
  concept runs work unchanged.
- **Piece pickup**: from the floor, in front of the frame, roller across the full width; no piece is named: the
  roller diameter and the piece size are inputs.
- **Poses**: stow (roller and links inside the frame perimeter), intake (roller out past the bumper, near the floor).
- **Frame and drive**: 26 x 26 in, MK5n (team pack); frame front, bumper and deck from `cxFrame`.
- **Motors**: Kraken X60 or X44 only. Roller: X44 (as `cxIntake`). Deploy: X44 or X60 (question 4).
- **Build style**: custom, 1/4 in polycarbonate or SRPP plates, laser and print (team pack); chain last stage.
- **Limits that bite**: extension 12 in beyond the perimeter (R105, 2026 pack) over the whole swing, not only in
  the end poses; stow inside the perimeter; bumper clearance through the swing.
- **No behaviour checks on the piece**: squeeze and grip are numbers to prototype (`docs/decisions.md`).

## Open questions

Each has the default I would take. Numbers in 2 are from the calc, on a 26 in frame (front at 13 in), a 2 in roller.

1. **Which shape: parallelogram or non-parallel?** A parallelogram keeps the roller's ramp level (turns 0 degrees)
   but needs long links and a lot of room to fold inside a 26 in frame; a non-parallel linkage folds smaller and the
   roller tilts (about 45 to 60 degrees over the travel in the options below). Default: **non-parallel**, as every
   2026 build read folds up and in (`four_bar.md`).
2. **Default link geometry.** Both options deploy to a roller underside under 0.5 in, stow with the roller's front
   3 in (A) or 1.2 in (B) inside the frame, keep the transmission angle above 40 degrees and the extension under 12 in:
   - **A:** crank 9 in, coupler 7 in, rocker 10 in, ground 5 in vertical, crank pivot 10 in forward of the frame
     centre and 8 in up, crank swinging from +105 deg (stow) to -45 deg; the roller beside the coupler's first joint,
     2 in to its left. Roller out 9.0 in past the frame at most (mid-swing), 6.4 in deployed; coupler turns 59 deg;
     holding 4.9 N*m at the crank.
   - **B:** crank 10 in, coupler 8 in, rocker 9 in, ground 3 in forward and 5 in down, crank pivot 10 in forward and
     11 in up, +120 deg to -10 deg; roller on the coupler 8 in along, 1 in right. Out 9.0 in at most, 7.7 in deployed;
     coupler turns 47 deg; holding 5.4 N*m.
   Default: **A** (shorter links; lower pivot, so the tower is shorter and the deploy motor sits low in the frame).
   These are masses-guessed shapes, not tuned ones: `cxFourBarSpec` takes every number as an input, and the block
   prints the same checks, so the first concept can change them.
3. **Which link does the motor drive?** The crank (the link on the frame that swings the roller up and in), through a
   jackshaft to both sides. Default: **crank, jackshaft to both sides** (1678, 254, 2056 all drive both sides; 1156
   sized the drive to hold the intake with the motor in brake).
4. **Deploy motor, reduction and current limit.** Default: **one Kraken X44 at 90:1 overall** (1156's final
   ratio), chain as the last stage, **80 A stator** as a placeholder: the calc's margin at A is 18x at the limit, so
   a lower limit that lets a hit push it back is possible; no team gave one, so this is yours to set.
5. **Roller on the coupler or on a separate roller arm?** Default: **on the coupler** (one roller, drive from the
   frame side); a second dead-axle roller or a kicker bar (6328, 1768) is an option the block leaves out.
6. **Hard stops.** Default: **the plates stop on each other at both ends** (1678), so the stow and intake angles in
   the block are the hard stops and the sweep check uses them.

## Answers

The lead, 2026-12-23:

- **Three intakes, one per game:** 2024 note, 2025 coral, 2026 fuel. "Almost every year the best teams have an over the
  bumper intake."
- **Shape and small choices:** folding (1), my defaults for the rest (2 to 6). Anything new: take the default and list it.
- **Goal:** cut and prototype. Real bought parts, laser files, several hole positions to try different squeezes.
- **Built in SolidCraft**, from a rough robot, not as an Onshape block.

What the search for link sizes then changed (2026-12-23; the numbers are in `four_bar_solidcraft.md`):

- **2, link sizes:** option A's crank pivot sat over a swerve module, where a roller as wide as the robot can't fold past
  it. The new pivots clear the modules, and **the same pivots and links work for all three pieces**; only the head differs.
- **5, one roller:** the note keeps one roller (a ring is long enough to stay under it). Coral and fuel get a second one,
  because one lets go before the piece is over the bumper.
