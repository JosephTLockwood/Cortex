# Dumper 2026, step by step

How to draw this robot again. Written by `sketch.cjs recipe` from [`dumper-2026.json`](dumper-2026.json), which holds the same numbers for the tool.

Inches and degrees. Side view: the first number is forward from the middle of the frame, the second is up from the carpet. Front view: left, up. Top view: forward, left. Parts on a joint are given with that joint at 0.

## 1. Name and frame

Everything else is measured from the middle of the frame, on the carpet.

| | |
|---|---|
| Frame | 27 long, 27 wide |
| Swerve | mk5n |
| Bumper | 3.5 thick, from 1.72 to 6.23 up |
| Rails | underside 1.75 up |
| Limits | start 22.25 high, 30 high, 12 past the frame, 115 lb (2026 rules. The start height is the trench, 22.25 in) |

## 2. Mechanisms and their joints

Pivots first: they decide the robot. A slide has a direction in degrees, 0 forward and 90 up.

| Mechanism | Joint | At | Travel | Rides on |
|---|---|---|---|---|
| Hopper, sliding | slides, 180° | 12, 21.95 | 0 to 11.77 | frame |
| Intake | turns | 11.69, 7.36 | 0 to 125 | frame |

Without a joint: Shooter, Kicker and ramp, Hopper, fixed, Intake pivot drive, Electronics, Belly pan.

## 3. Positions

One for each thing the robot does in a match.

| Position | Hopper, sliding | Intake | What happens |
|---|---|---|---|
| Stowed | 11.77 | 125 | The intake is up, the hopper is pushed in and the robot fits under the trench. |
| Intake down | 0 | 0 | The hopper slides out and the intake drops. The roller pulls fuel off the carpet, over the bumper and into the hopper. |
| Halfway | 0 | 60 | The intake swings up and pushes the fuel toward the kicker. |
| Shooting | 0 | 125 | The floor rollers and the kicker feed the drum. The hood sets the angle and the fuel flies into the hub. |

## 4. Shooter

Rollers and wheels first, then the outlines around them.

| Part | Kind | Size | Where | Across |
|---|---|---|---|---|
| Drum, 4 in | roller | ⌀ 4 | middle -11.25, 16.93 | -10.9 to 10.9 |
| Lower hood roller | roller | ⌀ 2.08 | middle -2.97, 18.39 | -10.35 to 10.35 |
| Upper hood roller | roller | ⌀ 2.08 | middle -3.81, 20.81 | -10.35 to 10.35 |
| Side plates, rough outline | plate | outline, corners 0.5 0.5 1.5 1.5 4 2 2 | -13.33, 1.91 / 13.2, 1.91 / 13.2, 8 / 11.6, 10.7 / 4.9, 10.7 / 0.3, 21.83 / -13.33, 21.83 | 12 to 12.25, both sides |

## 5. Kicker and ramp

| Part | Kind | Size | Where | Across |
|---|---|---|---|---|
| Lower kicker wheels | roller | ⌀ 2.25 | middle -2.92, 11.63 | -11 to 11 |
| Upper kicker wheels | roller | ⌀ 2 | middle -3.04, 14.18 | -11 to 11 |
| Ball ramp | printed | 0.12 thick, corners 6.63 | -0.95, 4.98 / -9.55, 4.98 / -9.55, 15.51 | -11.96 to 11.96 |

## 6. Hopper, fixed

| Part | Kind | Size | Where | Across |
|---|---|---|---|---|
| Floor roller 1 | roller | ⌀ 1.59 | middle -0.05, 5.02 | -10.3 to 10.3 |
| Floor roller 2 | roller | ⌀ 1.59 | middle 1.79, 5.74 | -10.3 to 10.3 |
| Floor roller 3 | roller | ⌀ 1.59 | middle 3.62, 6.46 | -10.3 to 10.3 |
| Floor roller 4 | roller | ⌀ 1.59 | middle 5.45, 7.18 | -10.3 to 10.3 |
| Floor roller 5 | roller | ⌀ 1.59 | middle 7.28, 7.9 | -10.3 to 10.3 |
| Floor roller 6 | roller | ⌀ 1.59 | middle 9.12, 8.62 | -10.3 to 10.3 |
| Floor roller 7 | roller | ⌀ 1.59 | middle 10.95, 9.34 | -10.3 to 10.3 |

## 7. Hopper, sliding

| Part | Kind | Size | Where | Across |
|---|---|---|---|---|
| Sliding hopper sides | poly | outline | -1.26, 7.87 / 25.06, 7.87 / 25.06, 16.73 / 16.87, 21.98 / -1.26, 21.98 | 13.29 to 13.38, both sides |

## 8. Intake

| Part | Kind | Size | Where | Across |
|---|---|---|---|---|
| Intake roller | roller | ⌀ 2.08 | middle 22.93, 6.42 | -11.85 to 11.85 |
| Intake arms, polycarbonate, rough outline | poly | outline | 10.3, 7.4 / 11, 8.9 / 12.2, 9.5 / 21.9, 10.3 / 23.6, 10.1 / 24.4, 8.6 / 24.2, 6 / 23, 4.9 / 21.5, 5.3 / 20, 6.6 / 13.5, 6.5 / 11.5, 5.9 | 12.62 to 12.87, both sides |
| Pivot to roller | guide | 0.1 thick | from the Intake pivot to Intake roller | -0.5 to 0.5 |
| Crash bar, 2 x 1 | frame | 1 x 2 | middle 24.46, 8.66 | -12.62 to 12.62 |

## 9. Game pieces, field pieces, their way and the shot

At real size, each in the positions that use it.

| Part | Kind | Size | Where | Across |
|---|---|---|---|---|
| Release | guide | ⌀ 5.91 | around Drum, 4 in, Upper hood roller, Lower hood roller. Hub, 2026: 96 from the bumper, 72 up, opening 41.7 | -1 to 1 |
| Fuel (Intake down) | piece | ⌀ 5.91 | middle 25.2, 2.96 | -2.95 to 2.96 |
| Fuel (Intake down, Shooting, Halfway) | piece | ⌀ 5.91 | middle 8.2, 12.95 | -2.95 to 2.96 |
| Fuel (Shooting) | piece | ⌀ 5.91 | middle -6.8, 13.1 | -2.95 to 2.96 |
| Way of the game piece (Intake down) | guide | ⌀ 5.91, corners 2.5 | 34, 2.96 / 21.8, 2.96 / 20.2, 7 / 16.5, 12.6 / 10, 13.1 / 4.3, 11.4 |  |
| Way of the game piece (Shooting) | guide | ⌀ 5.91, corners 4 | 10, 13.1 / -0.6, 7.95 / -6.7, 7.95 / -6.7, 13 |  |

## 10. Detail

Motors, brackets, tie tubes and electronics. They stay hidden until Detail is pressed, and count in the overlap check.

| Part | Kind | Size | Where | Across |
|---|---|---|---|---|
| Drum motor, upper, X60 | motor | ⌀ 2.4 | middle -11.3, 12.17 | 7.56 to 11.97, both sides |
| Drum motor, lower, X60 | motor | ⌀ 2.4 | middle -11.3, 9.68 | 7.56 to 11.97, both sides |
| Tie tube, front of drum | frame | 1 x 1 | middle -12.99, 14.25 | -10.5 to 10.5 |
| Tie tube, above drum | frame | 1 x 1 | middle -12.99, 19.29 | -12 to 12 |
| Tie tube, over the hood | frame | 1 x 1 | middle -1.73, 21.14 | -12 to 12 |
| Tie tube, intake end | frame | 1 x 1 | middle 12.97, 6.89 | -12 to 12 |
| Kicker and floor motors, X44 | motor | ⌀ 1.9 | middle -6.69, 4.49 | 9.06 to 11.95, both sides |
| Fixed roof | poly | 7.27 x 0.06 | middle 1.4, 21.67 | -11.97 to 11.97 |
| Inner wall | poly | 0.06 x 6.4 | middle -1.2, 18.4 | -11.97 to 11.97 |
| Sliding hopper roof | poly | 0.06 thick | -1.26, 21.95 to 17, 21.95 | -13.28 to 13.28 |
| Sliding hopper slope | poly | 0.06 thick | 16.87, 21.95 to 25.06, 16.73 | -13.28 to 13.28 |
| Sliding hopper front | poly | 0.06 thick | 25.06, 16.73 to 25.06, 7.87 | -13.28 to 13.28 |
| Intake motors, X44 | motor | ⌀ 1.9 | middle 22.95, 8.61 | 8.27 to 11.2, both sides |
| Ball bar 1, 3/8 hex | shaft | ⌀ 0.4 | middle 16.97, 6.85 | -12.62 to 12.62 |
| Ball bar 2, 3/8 hex | shaft | ⌀ 0.4 | middle 17.48, 4.02 | -12.62 to 12.62 |
| Ball bar 3, 3/8 hex | shaft | ⌀ 0.4 | middle 18.7, 2.2 | -12.62 to 12.62 |
| Intake pivot motor, X60 | motor | ⌀ 2.4 | middle 4.02, 4.4 | -9.97 to -5.56 |
| Pivot cross shaft | shaft | ⌀ 0.5 | middle 5.42, 5.16 | -13.02 to 13.02 |
| Belly pan | plate | 14.4 x 0.06 | middle -6.2, 1.72 | -13.43 to 13.43 |
| Raised pan | plate | 13.4 x 0.13 | middle 6.7, 3.81 | -11.95 to 11.95 |
| Battery | elec | 2.99 x 6.57 | middle -10.84, 5.16 | -3.57 to 3.57 |
| Power hub, REV PDH | elec | 4.4 x 1.56 | middle 4.59, 2.84 | -4.44 to 4.44 |
| Systemcore | elec | 2.8 x 1.13 | middle 3.94, 4 | 5.56 to 10.9 |
| Radio, VH-109 | elec | 1.19 x 2.13 | middle -12.08, 7.29 | -10.18 to -5.65 |
| Limelight 4 | elec | 1.64 x 2.1 | middle -12.52, 11.32 | -7.21 to -4.05 |
| Main breaker | elec | 1.66 x 1.9 | middle -12.15, 7.24 | 5.28 to 8.18 |

## 11. Sizes to show

Three to five, the ones that matter.

- Intake pivot off the carpet
- Pivot to intake roller
- Intake roller past the bumper
- Intake roller off the carpet
- Intake width

## 12. What may touch, and the climb

Pairs that are bolted together or slide in each other.

- Intake pivot drive and Intake
- Intake pivot drive and Shooter
- Kicker and ramp and Shooter
- Hopper, fixed and Shooter
- Intake and Shooter
- Belly pan and Shooter
- Hopper, fixed and Hopper, sliding
- Electronics and Belly pan
- Intake pivot drive and Belly pan
- swerve module and Shooter
- swerve module and Belly pan
- wheel and Belly pan
- swerve module and Kicker and ramp
- swerve module and Intake
