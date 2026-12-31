# Reefscape 2025, step by step

How to draw this robot again. Written by `sketch.cjs recipe` from [`reefscape-2025.json`](reefscape-2025.json), which holds the same numbers for the tool.

Inches and degrees. Side view: the first number is forward from the middle of the frame, the second is up from the carpet. Front view: left, up. Top view: forward, left. Parts on a joint are given with that joint at 0.

## 1. Name and frame

Everything else is measured from the middle of the frame, on the carpet.

| | |
|---|---|
| Frame | 26 long, 26 wide |
| Swerve | mk5n |
| Bumper | 3.25 thick, from 0.5 to 6 up |
| Rails | underside 1.75 up |
| Limits | start 42 high, 18 past the frame, 115 lb (2025 rules, as in the 2025 sketch) |

## 2. Mechanisms and their joints

Pivots first: they decide the robot. A slide has a direction in degrees, 0 forward and 90 up.

| Mechanism | Joint | At | Travel | Rides on |
|---|---|---|---|---|
| Elevator, moving stage | slides, 90° | 4.9, 42 | 0 to 31.4 | frame |
| Carriage | slides, 90° | 7, 14 | 0 to 31.4, follows Elevator, moving stage x 1 | Elevator, moving stage |
| Arm | turns | 8.25, 24.85 | -90 to 90 | Carriage |
| Intake | turns | -11, 9.65 | -97.5 to 0 | frame |
| Star roller swing | turns | -22.05, 9.1 | -60 to 0, follows Intake x 0.51 | Intake |
| Ramp | turns | -11, 9.65 | -30 to 0, follows Intake x 0.24 | Intake |
| End stop | turns | 12.65, 6.65 | 0 to 90 | frame |
| Climber | turns, front view | 12.13, 19 | 0 to 180 | frame |
| Reef, distance | slides, 0° | 0, 9 | 13 to 60 | frame |
| Net, distance | slides, 0° | 0, 96 | 13 to 60 | frame |
| Processor, distance | slides, 0° | 0, 40 | 13 to 60 | frame |

Without a joint: Elevator, fixed stage, Coral bed, Climber base.

## 3. Positions

One for each thing the robot does in a match.

| Position | Elevator, moving stage | Arm | Intake | End stop | Climber | Reef, distance | Net, distance | Processor, distance | What happens |
|---|---|---|---|---|---|---|---|---|---|
| Start | 0 | -90 | -97.5 | 90 | 125 | 0 | 0 | 0 | Everything sits inside the frame and under the height limit. The arm hangs straight down, one coral waits on the bed and the end stop is folded up. |
| Pick up | 3.75 | -90 | 0 | 0 | 125 | 0 | 0 | 0 | The star roller comes down on the coral and keeps its grip up the ramp, until the normal rollers take over. The coral runs along the bed to the end stop, right under the arm. |
| Grab coral | 1 | -90 | -97.5 | 0 | 125 | 0 | 0 | 0 | The elevator drops, the U closes over the coral and the wheels pull it in. |
| L1 | 4.83 | -30 | -97.5 | 0 | 125 | 28.39 | 0 | 0 | The arm points down at the trough and the wheels push the coral forward into it. |
| L2 | 0.17 | 46 | -97.5 | 0 | 125 | 22.83 | 0 | 0 | The elevator is almost all the way down, so the arm angles up. The elevator lowers the coral on and the robot backs away. |
| L3 | 6.9 | 55 | -97.5 | 0 | 125 | 21.24 | 0 | 0 | The arm angles up so that the coral lines up with the branch. The elevator lowers it on and the wheels let go. |
| L4 | 26.85 | 0 | -97.5 | 0 | 125 | 24.3 | 0 | 0 | The elevator is almost fully up and the arm is level, so the coral stands straight up over the branch. |
| Reef low | 0.24 | 22 | -97.5 | 0 | 125 | 28.56 | 0 | 0 | The ball rests on the L2 branches. The arm reaches up and the wheels pull it against the open U. |
| Reef high | 5.41 | 35 | -97.5 | 0 | 125 | 25.54 | 0 | 0 | The ball rests on the L3 branches. The arm reaches up under it the same way. |
| Net | 31.15 | 59.5 | -97.5 | 0 | 125 | 0 | 19.31 | 0 | The arm reaches over the rim of the net and the wheels push the ball up and over. |
| Processor | 2.91 | -30 | -97.5 | 0 | 125 | 0 | 0 | 26.45 | The arm dips and the wheels push the ball through the opening in the wall. |
| Grab cage | 0 | -90 | -97.5 | 0 | 0 | 0 | 0 | 0 | The arm hangs down, out of the way. The climb arm swings out and its wheels pull one corner of the cage into the U. |
| Rotate in | 0 | -90 | -97.5 | 0 | 124 | 0 | 0 | 0 | The winch turns the arm and the cage together. Once the chain is tight, the robot rolls under it and then lifts. |

## 4. Elevator, fixed stage

Rollers and wheels first, then the outlines around them.

| Part | Kind | Size | Where | Across |
|---|---|---|---|---|
| Fixed uprights, 2 x 1 | frame | 2 x 38 | middle 4.9, 22 | 11 to 12, both sides |

## 5. Elevator, moving stage

| Part | Kind | Size | Where | Across |
|---|---|---|---|---|
| Moving uprights | frame | 1.6 x 40.5 | middle 4.9, 21.75 | 9 to 10, both sides |

## 6. Carriage

| Part | Kind | Size | Where | Across |
|---|---|---|---|---|
| Carriage and arm bracket | plate | outline | 4, 3 / 5.9, 3 / 5.9, 8.6 / 9.35, 21.45 / 9.35, 25.95 / 7.15, 25.95 / 6.2, 21.45 / 6.2, 12.2 / 4.3, 12.2 / 4.3, 9.6 / 4, 9.6 | 7.35 to 8.75, both sides |

## 7. Arm

| Part | Kind | Size | Where | Across |
|---|---|---|---|---|
| Gripper wheels, 4 in | roller | ⌀ 4 | middle 27.05, 3.75, top view | 23.85 to 25.85, both sides |
| Arm, 2 x 1 | frame | 2 thick | 8.25, 24.85 to 23.25, 24.85 | -1 to 1 |
| Gripper plates | plate | 4.8 x 3 | middle 25.25, 24.85 | 3.1 to 4.6, both sides |

## 8. Intake

| Part | Kind | Size | Where | Across |
|---|---|---|---|---|
| Roller 1 | roller | ⌀ 2 | middle -22.05, 9.1 | -11.7 to 11.7 |
| Roller 2 | roller | ⌀ 2 | middle -19.4, 11.35 | -11.7 to 11.7 |
| Roller 3 | roller | ⌀ 2 | middle -14.6, 12.15 | -11.7 to 11.7 |
| Pivot to roller 1 | guide | 0.1 thick | from the Intake pivot to Roller 1 | -0.5 to 0.5 |
| Intake plates | plate | outline | -10.35, 9.3 / -10.45, 10.2 / -13.7, 13 / -15.1, 13 / -19.6, 12.15 / -21.4, 10.9 / -22.8, 9.4 / -22.7, 8.3 / -21.7, 8.1 / -20.6, 9.2 / -19, 10.3 / -15, 11.2 / -11.5, 9.1 | 11.9 to 12.38, both sides |

## 9. Star roller swing

| Part | Kind | Size | Where | Across |
|---|---|---|---|---|
| Star roller, 5 in | roller | ⌀ 5 | middle -24.5, 6 | -11.8 to 11.8 |
| Roller 1 to the star roller | guide | 0.1 thick | from the Star roller swing pivot to Star roller, 5 in | -0.5 to 0.5 |
| Star roller arms | plate | 0.9 thick | -22.05, 9.1 to -24.5, 6 | 11.8 to 11.9, both sides |

## 10. Ramp

| Part | Kind | Size | Where | Across |
|---|---|---|---|---|
| Ramp | plate | outline | -24.22, 0.25 / -16.57, 6.5 / -13.4, 6.5 / -13.4, 6.3 / -16.45, 6.3 / -24.02, 0 | -11.4 to 11.4 |

## 11. Coral bed

| Part | Kind | Size | Where | Across |
|---|---|---|---|---|
| Coral bed | plate | 16.5 x 0.7 | middle -4.55, 6.15 | -5.95 to 5.95 |

## 12. Climber base

| Part | Kind | Size | Where | Across |
|---|---|---|---|---|
| Climber post | frame | 6.8 x 16 | middle -1.6, 12 | 11.6 to 12.65 |

## 13. Climber

| Part | Kind | Size | Where | Across |
|---|---|---|---|---|
| Climber wheel, front | roller | ⌀ 4 | middle 0.78, 17.88, top view | 18.5 to 19.5 |
| Climber wheel, rear | roller | ⌀ 4 | middle -3.97, 17.88, top view | 18.5 to 19.5 |
| Climb arm | plate | outline | 11.83, 19.75 / 14.78, 19.75 / 14.78, 20.5 / 18.68, 20.5 / 18.68, 19.5 / 19.88, 19.5 / 19.88, 18.5 / 18.68, 18.5 / 18.68, 17.5 / 14.78, 17.5 / 14.78, 18.25 / 11.83, 18.25, front view | -6 to 2.8 |

## 14. Game pieces, field pieces, their way and the shot

At real size, each in the positions that use it.

| Part | Kind | Size | Where | Across |
|---|---|---|---|---|
| Coral (Grab coral, L1, L2, L3, L4) | piece | 4.5 x 11.88 | middle 26.25, 24.85 | -2.25 to 2.25 |
| Algae (Reef low, Reef high, Net, Processor) | piece | ⌀ 16.25 | middle 36.19, 24.85 | -8.12 to 8.13 |
| Coral, loaded (Start) | piece | 11.88 x 4.5 | middle -3, 8.85 | -2.25 to 2.25 |
| Coral on the carpet (Pick up) | piece | ⌀ 4.5 | middle -27.3, 2.25 | -5.94 to 5.94 |
| Cage (Grab cage, Rotate in) | field | real size | -6.81 from its own distance |  |
| Reef (L1, L2, L3, L4, Reef low, Reef high) | field | real size | 0 from its own distance |  |
| Net (Net) | field | real size | 0 from its own distance |  |
| Processor (Processor) | field | real size | 0 from its own distance |  |
| Way of the game piece (Pick up) | guide | ⌀ 4.5, corners 4 | -27.3, 2.25 / -25.6, 2.25 / -17.2, 8.75 / 8.25, 8.75 |  |
| Way of the game piece (L1) | guide | ⌀ 4.5 | 0, 0 / 6.5, -3.75 |  |
| Way of the game piece (L2, L3, L4) | guide | ⌀ 4.5 | 0, 0 / 0, -3.5 |  |
| Way of the game piece (Reef low, Reef high) | guide | ⌀ 16.25 | 4.5, 2.2 / 0, 0 |  |
| Way of the game piece (Net) | guide | ⌀ 16.25, corners 8 | 0, 0 / 5, 5 / 13, 4 / 16, -20 |  |
| Way of the game piece (Processor) | guide | ⌀ 16.25 | 0, 0 / 13, 0 |  |

## 15. Detail

Motors, brackets, tie tubes and electronics. They stay hidden until Detail is pressed, and count in the overlap check.

| Part | Kind | Size | Where | Across |
|---|---|---|---|---|
| Fixed top crossbar | frame | 1 x 1 | middle 3.4, 40.5 | -12 to 12 |
| Front brace | frame | 1 thick | 5.9, 30 to 12.3, 5 | 11 to 12, both sides |
| Moving top crossbar | frame | 1 x 1 | middle 3.6, 41.5 | -10 to 10 |
| Moving bottom crossbar | frame | 1.6 x 1 | middle 4.9, 2 | -9 to 9 |
| Arm hub | plate | ⌀ 2.5 | middle 8.25, 24.85 | -4.8 to 4.8 |
| Gripper back | plate | 0.8 x 3 | middle 23.25, 24.85 | -4.6 to 4.6 |
| Front lip | plate | 6.6 x 0.7 | middle 9.6, 6.15 | -1.5 to 1.5 |
| End stop | plate | outline | 12.65, 6.52 / 14.45, 6.52 / 14.45, 8.85 / 14.25, 8.85 / 14.25, 6.78 / 12.65, 6.78 | -1.25 to 1.25 |
| Battery | elec | 7.1 x 6.6 | middle -1.65, 6.3 | -10 to -7 |
| Winch | motor | 4 x 3.05 | middle -1.6, 5.27 | 5.9 to 9.1 |
| Rope lever | plate | 1 thick | 12.13, 19 to 12.13, 27.5, front view | -2.1 to -1.1 |
| Straightener wheels, 2 in | roller | ⌀ 2 | middle -9.2, 5.65, top view | 9.1 to 10.1, both sides |
| Straightener stars, 3 in | roller | ⌀ 3 | middle -6.7, 4.4, top view | 9.1 to 10.1, both sides |
| Straightener wheels, 2 in | roller | ⌀ 2 | middle -4.2, 3.1, top view | 9.1 to 10.1, both sides |
| Straightener wheels, 2 in | roller | ⌀ 2 | middle -0.6, 3.1, top view | 9.1 to 10.1, both sides |
| Straightener wheels, 2 in | roller | ⌀ 2 | middle 2.9, 3.1, top view | 9.1 to 10.1, both sides |

## 16. Sizes to show

Three to five, the ones that matter.

- Arm, pivot to coral center
- Arm pivot off the carpet
- Climber pivot off the carpet
- Intake pivot off the carpet
- Intake width

## 17. What may touch, and the climb

Pairs that are bolted together or slide in each other.

- Carriage and Elevator, moving stage
- Elevator, fixed stage and Elevator, moving stage
- Arm and Carriage
- Intake and Star roller swing
- Intake and Ramp
- Climber and Climber base
- Coral bed and End stop
- swerve module and Front brace
- Coral bed and Climber base
- swerve module and Coral bed

The climb, in the front view at joint value 0: the Climber holds the cage at 21.66, 15.13, its chain ends at 21.66, 28.41, and the corner that is held is at 26.87, 27.13. The robot is 148 lb with its center of gravity at -0.84, 0, 9.5 (forward, left, up). It then hangs and turns with the cage.
