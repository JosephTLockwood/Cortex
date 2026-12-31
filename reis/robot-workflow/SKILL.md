---
name: "robot-workflow"
description: "How to build a whole FRC robot in CAD: a 2D sketch to approve, one shared layout, a real drivetrain, a subassembly for each mechanism, then electronics, wires and belly pan for that robot, and rounds of corrections. With tools for each. Use when a design has more than one mechanism, when a robot model is one long list of parts, or when several people or chats work on one robot."
---

# Robot workflow

Don't model a robot as one big unit. Agree on one layout, build each subassembly by itself against it, then merge. A change then stays in one place, and a clash shows up where two subassemblies meet.

`frc-robot-rulebook` has the engineering rules, `cad-design-style` the looks and checks. This file is the order of work. Stop once, after the 2D sketch, for the user's review. From then on, show something at the end of every step, in the design's viewer (`cad-viewer`), and carry on with the next without waiting.

## 1. Rules and robot sheet

One page: the job, this season's limits with rule numbers, the motor list, and open guesses.

## 2. The 2D sketch, and stop

Draw the robot in 2D at real size, from the side, the front and above: frame, bumpers, game piece, field element, every mechanism in all its positions, battery and electronics. Settle pivots, lengths and travel here, where a change takes seconds. The user's own sketch counts as exact.

`robot-sketch` has the page and the steps: mechanisms that move, every position, field pieces, the shot, overlaps and limits. Without Node, `python tools/sketch.py sketch.json robot/sketch.html` draws a plain side and top view. The top of that file explains sketch.json.

**Then stop and let the user review it.** Nothing is built in 3D before they say yes, unless they told you not to wait.

## 3. Layout file

Put every number that two subassemblies share in one file, with no solid in it: limits, tubes and plates that others bolt to, pivots, travels, shared holes, and the space that each subassembly may use. Parts read their positions from it. Never type a shared number a second time.

## 4. Split into subassemblies

Take only the ones that the robot has.

| Subassembly | Holds | Gets from the layout |
|---|---|---|
| Drivebase | Chassis, electronics, belly pan, wires, bumpers, each its own file | Frame size, mounting holes of all the others |
| Intake | Pivot, arms, rollers, their motors | Pivot, travel, handoff point |
| Hopper or indexer | Floor, walls, feed rollers | Handoff points in and out |
| Shooter | Side plates, wheels, hood, feed, motors | Exit point and angle, side plates |
| Elevator and arm | Uprights, stage, carriage, arm, gripper | Uprights, travel, scoring heights |
| Climber | Hooks or wheels, winch, its load path | Frame points that carry the load |

- Give each one its own assembly file, and break large ones down once more.
- Each has to come off the robot as a unit. Mechanisms share the frame, not each other's plates.
- The main file only puts subassemblies together. No parts or numbers of its own.

In 3D Builds, copy the three files in `starter/` next to this file. In Onshape or another CAD tool, use a layout sketch or variables, one document or folder for each subassembly, and a top assembly.

## 5. Drivetrain

Two commands give a whole drivetrain from the manufacturers' own files: four swerve modules, eight Krakens with their Powerpole boards, and 2x1 tube with the hole grid.

```
python ../frc-parts/frcparts.py add @drivebase @electronics --into robot/project
python tools/chassis.py robot/project --width 27 --length 27 --cross 4.5 -4.5
```

The first prints the files for `imports.add`. The second takes any frame size, and prints heights, free space, the names of the motor plugs and an outline for the belly pan. Build it, and look at a picture: four modules at the corners, every motor inside the frame.

For other modules or rails, add their parts and write `chassis.asm.txt` the same way.

## 6. Mechanisms, one at a time

First the one that decides the robot, then the others along the game piece's path. For each one:

1. Add the bought parts first with `frcparts.py add`: motors, bearings, gears, belts' pulleys, wheels, shaft, tube, gussets. Never draw one yourself.
2. Draw the plates, spacers and printed parts around them. Join parts by their named mounting points, such as `motor.face` and `bearing.low`.
3. Build it alone. Move every joint through its full travel, and fix clashes.
4. Trace every motor to the part it turns, and name what holds each part. A plate that nothing holds isn't finished.
5. Run the ten checks in `cad-design-style`, and show it.

Structural tube is the kind with the 1/2 in hole grid, at real length, with its holes lined up with what bolts to it.

If several chats or people work at once, each owns one subassembly. Only one of them changes the layout, and tells the others.

## 7. Electronics, wires and belly pan

These are designed for each robot. Never take them from another one: the space, the motors and even the side of the frame that the pan goes on differ.

1. **Place the electronics** in `electronics.asm.txt`, round what the mechanisms left free: battery low and near the middle, breaker where a hand can reach it, power hub with its terminals toward the wires, controller and radio away from motors, signal light where it can be seen. Leave 30 mm in front of every plug. Set the pan's height first: under the rails, or on top of them.
2. **Lay the wires** with `robot-wiring`: `python ../robot-wiring/wires.py wires.json robot/project`. Every motor gets power and CAN. Keep going until it prints no FIX line.
3. **Then the belly pan**, from where all of that ended up: `python tools/pan.py pan.json robot/project/belly_pan.part.txt`. It cuts an even hexagon grid, and leaves solid metal at rivets, mounts, tie slots and the edge. Give it the outline from chassis.py, the slots from wires.py, and the holes of what is mounted on it. Look at it from above.

A part goes onto the pan by its base:

```
use pdh = assembly("rev_11_1850.asm")
frame pdh_at = place(origin: [0, -232 mm, 44.45 mm], z: [0, 0, 1], x: [0, 1, 0])
joint pdh_seat = fixed(pdh_at, pdh.base)
```

## 8. Merge

- Put all of them together, and check in every position that a match uses: start, intake down, scoring, climbing. Then move the joints that can move together.
- Follow a real-size game piece from the floor to the goal.
- Add up motors, power and weight. Leave about 6 lb for wires and connectors. Most manufacturers' files carry no weight, so take it from the product page.
- Fix a clash in the subassembly or the layout that caused it, never in the main file. Then build that one alone again.
- Small overlaps inside one manufacturer's file, or between a motor and the gearbox it bolts to, come with the files. Leave them.

## 9. Is it finished?

`python tools/finished.py robot/project --wires wires.json` lists what is missing: modules, motors, grid tube, pan, power hub, controller, radio, breaker, battery, signal light, bumpers, and power and CAN to every motor. Work through its list before you tell the user that it's done. Then check what a script can't see:

- Every mechanism from the approved sketch is there, and moves.
- Every motor, plate and tube is held by something, with its screws or rivets.
- No stand-in is left, or each one is named to the user with the reason.
- The colors are right, and nothing floats. Look from above, from below and from the side.

## 10. Rounds of corrections

Expect several rounds. The first full version is never the last.

1. The user looks at it in the viewer, moves it, and draws or writes on the parts that are wrong. Read those notes first, at the start of every round.
2. Fix each point everywhere it occurs, also on the other subassemblies.
3. Write it in the design log: what was wrong, the rule it gives, and the check that would have caught it.
4. Rebuild that subassembly, merge, and check again. Refresh the viewer, answer each note there, and say what still fails.

The viewer's history keeps every version, so any round can be undone.

## An existing robot that is one long list

Convert it with no design changes first: layout file, then subassemblies, then main. The part count, weight and positions must match the old model exactly. Only then go on designing.
