---
name: "start-frc-robot"
description: "Start a new FRC robot or mechanism: from one sentence to a 2D sketch the user approves, then a complete 3D robot from the manufacturers' own CAD. Use when someone wants to start designing a robot, drivetrain, intake, shooter, arm, elevator or climber and has no design yet."
---

# Start an FRC design

Two parts, with one stop between them: a 2D sketch that the user reviews, then the whole robot in 3D. Don't skip the sketch, and don't stop short in 3D.

## Part 1: the sketch

1. **Take what they said and go.** If they haven't said what to build, ask that one question. For the rest, use these defaults and say them in one line: MK5n swerve, Kraken motors, 2x1 tube with the 1/2 in hole grid, 1/4 in plate, a 27 x 27 in frame, Systemcore, REV PDH. If they name other parts, use theirs.
2. **Load `robot-sketch`, `robot-workflow`, `frc-robot-rulebook` and `cad-design-style`.** Look up the season's manual for the size, weight and reach limits, and the sizes of the game piece and field element. If you can't reach it, call them provisional.
3. **Work it out before drawing.** Follow the game piece from where it comes in to where it leaves. What holds it, what moves it, what drives that, and how fast?
4. **Draw it with `robot-sketch`**: side, front and top view at real size, every mechanism in every position, the game piece in each, the field element, the limits, and where the battery and electronics go.
5. **Show it and stop.** Give the page, two lines on why this layout, one alternative, and what you aren't sure of. Say that they can drag the mechanisms, type a size, and draw or write what should change. Go on only when the user says yes. If they told you beforehand not to wait, show it and carry on.

## Part 2: the robot

Now build it to the end, following `robot-workflow` from step 3. The user shouldn't have to ask for the modules, the electronics or the wires.

- **Every bought part is the manufacturer's own file**, put in with `frcparts.py add` (skill `frc-parts`). Never draw one yourself. If a part has no file, tell the user where to get it, and call the gap a gap.
- **Make for this robot what differs on every robot:** where the electronics go, the belly pan with its pockets, and the wires.
- Show it as soon as the drivetrain and main mechanism build, with a viewer from `cad-viewer`. Then keep going without waiting.
- **It's finished when `finished.py` finds nothing missing** and the checks in `robot-workflow` pass. Until then, don't call it done. If you have to stop early, say exactly what is missing.

End with three lines: what it does, what is still a guess, and the one choice that would change it most. Never call it ready to cut or order: the checks in the rulebook's section 9 come first.

After that come rounds: the user says what's wrong, Claude fixes it everywhere it occurs. Keep those corrections in `design-log/design-log.md` in the user's project, and create it if it isn't there.
