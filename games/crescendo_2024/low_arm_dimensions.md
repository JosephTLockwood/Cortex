# Low arm: starting dimensions (2024 practice robot)

For roadmap S6, the practice step into Onshape. A practice example, not a chosen robot. On the 26 x 30 in frame that clears the
swerve modules. Values are from the SolidCraft design of `low_arm.yaml` (`ring_robots.yaml` has the shared ones);
`test_note_robots.py` fails if a named one no longer matches. Names are the design's; one without a name is a size in the
drawing code.

Zero is the middle of the robot, on the floor. Forward (plus) is towards the speaker; the intake and the amp are at the back
(minus). Most of the arm and floor sizes are guesses: they fit together, but nothing says yet that they are good.

**Where from:** *Game* = manual or field drawing. *Measured* = off a real part or its CAD. *Guess* = ours, not confirmed.
*Team or choice* = the team's standard or picked for this robot. *Worked out* = follows from the others.

## Frame and bumpers

| Name | What | Value | Where from | Note |
|---|---|---|---|---|
| `frame_length` | Frame, front to back | 26 in | Team or choice | the team's 26 in frame |
| `frame_width` | Frame, side to side | 30 in | Team or choice | chosen: the narrowest that clears is 29.6 in; the team's usual is 26 |
| `frame_bottom` | Bottom of the rails above the floor | 1.75 in | Measured | SDS MK5n |
| `rail_short` | Each rail is shorter than its side by | 8.5 in | Measured | from SDS's MK5n guide; half at each end |
|  | Rails, height | 2 in | Team or choice | 2 x 1 in tube on edge, as ours are |
| `module_in` | Swerve module reaches in from each frame edge | 6.7 in | Measured | MK5n |
| `module_low` | Module's lowest point above the floor | 1.5 in | Guess | measure ours; the motors may hang lower |
| `module_top` | Module's highest point above the floor | 6.17 in | Guess | community spreadsheet, not SDS; measure ours |
| `wheel_in` | Middle of a wheel, in from each frame edge | 2.625 in | Measured | MK5n |
|  | Bottom of the raised back rail above the floor | 4 in | Guess | drawn between the modules only; its joint to the frame is open |
| `bumper` | Bumper thickness | 3.386 in | Guess | game pack estimate A-030 |
| `bumper_height` | Bumper height | 5 in | Game | two 2.5 in noodles, R408 |
| `bumper_bottom` | Bottom of the bumpers above the floor | 2.5 in | Game | as high as R402 allows with a 5 in bumper |

## Ring

| Name | What | Value | Where from | Note |
|---|---|---|---|---|
| `note_od` | Ring, outside diameter | 14 in | Game | manual p. 34 |
| `note_thick` | Ring, thickness | 2 in | Game | manual p. 34 |
| `ride` | Room drawn between the ring and what it slides on | 0.05 in | Guess | a drawing allowance; the real ring squeezes |

## Floor and intake

| Name | What | Value | Where from | Note |
|---|---|---|---|---|
| `lip_x` | Front edge of the floor plate | -4 in | Guess | further forward keeps the ring flatter under the bumper |
| `lip_z` | Top of that edge above the floor | 0.5 in | Guess | leaves 3/8 in under a 1/8 in plate |
| `ramp` | Slope of the floor | 11 deg | Guess | the arm lies at this angle when it is down |
|  | Width of the floor plate | 14 in | Guess | the ring's own width |
| `intake_x` | Middle of the intake roller, forward or back | -10.9 in | Guess | behind the raised back rail |
| `intake_z` | Middle of the intake roller above the floor | 3.1 in | Guess | just clear of a stiff ring; prototype |
| `small_od` | Intake and feed rollers, diameter | 1.5 in | Guess |  |

## Arm

| Name | What | Value | Where from | Note |
|---|---|---|---|---|
| `hinge_x` | Hinge, forward or back | -8 in | Guess | at the intake side, the lead's choice |
| `hinge_z` | Hinge above the floor | 3.135 in | Worked out | so that the arm, down, lies on the ring |
| `ring_off` | Ring's line from the hinge, square to the arm | -2.3 in | Guess | minus: under the hinge |
| `held_r` | Hinge to the middle of the held ring, along the arm | 7.3 in | Guess |  |
| `feed_r` | Hinge to the feed rollers, along the arm | 11.5 in | Guess |  |
| `shooter_r` | Hinge to the shooter rollers, along the arm | 16.5 in | Guess |  |
|  | Hinge to the arm's tip, along the arm | 18 in | Guess | 1.5 in past the shooter rollers |
| `wheel_od` | Shooter rollers, diameter | 2.5 in | Guess |  |
|  | Between the arm's side plates | 14.5 in | Guess | the 14 in ring and 1/4 in each side |
|  | Over the arm's side plates | 15 in | Guess | 1/4 in plates |
|  | Over the hinge posts | 16.2 in | Guess | this sets the frame's width |
|  | Hinge tube, diameter | 1 in | Guess |  |

## Where the arm goes (angle of the ring's line above level)

| Name | What | Value | Where from | Note |
|---|---|---|---|---|
| `hold_angle` | Down, driving and picking up | 11 deg | Worked out | the floor's slope |
| `podium_angle` | Speaker, from the podium | 38.077 deg | Worked out | changes with the exit speed |
| `base_angle` | Speaker, from its base | 59.427 deg | Worked out | changes with the exit speed |
| `amp_angle` | Amp, over the intake side | 112.023 deg | Worked out | past straight up |
| `exit_speed` | Ring's speed when it leaves | 449 in per second | Guess | game pack estimate A-077; prototype (`prototypes/shooter_speed.md`) |

## Targets these come from

| Name | What | Value | Where from | Note |
|---|---|---|---|---|
| `opening_low` | Speaker opening, low edge above the floor | 78 in | Game | manual p. 31 |
| `opening_high` | Speaker opening, high edge above the floor | 82.875 in | Game | manual p. 31 |
| `opening_in` | Speaker opening, how far it stands out from the wall | 18 in | Game | manual p. 31 |
| `base_deep` | Speaker's base, out from the wall | 36.125 in | Game | manual p. 32 |
| `podium_away` | Podium's face, out from the speaker's wall | 126.7 in | Game | field CAD |
| `podium_side` | Podium, to the side of the speaker's middle | 56.8 in | Game | field CAD |
| `amp_low` | Amp pocket, bottom above the floor | 26 in | Game | manual p. 26 |
| `amp_high` | Amp pocket, height | 18 in | Game | manual p. 25 |
| `amp_deep` | Amp pocket, depth | 3.875 in | Game | manual p. 25 |
| `amp_z` | Where the ring goes into the amp, above the floor | 30 in | Guess |  |

## Not settled

- How the raised back rail joins the back modules. There is no dimension for it yet.
- The module's real height, how low its motors hang, and whether its outer face backs the bumper's ends.
- Motors, gears, bearings, chain and wiring: none is drawn, and no room is kept for them.
- What to prototype: the list for this robot on the comparison page (`PROTOTYPE` in `low_arm.py`).
