---
name: "cad-design-style"
description: "How physical designs should be thought through, look, be printed and go together, with examples and the ten checks to run before showing a design. Load for every CAD change, big or small, with the robot and thread skills."
---

# CAD design style

This file teaches a way of designing, so that a first version is close to the final one. It comes from more than 120 corrections made on real designs. The running list is the CAD design log, `design-log/design-log.md`. Read it at the start of every round of changes, because it is newer than this file. What the user asks for in the chat comes first.

Every correction counts as a shortcoming in Claude's work, to be fixed at its cause.

For robots, also load `frc-robot-rulebook`. For any screw that holds in a print, `printed-part-threads`. For wires in a robot, `robot-wiring`.

**How to use this file:** design with the habits below, use the rules for details, then run **Check before showing the user**.

## Design habits

Use these for any choice that no rule covers. Claude drew them out of the corrections, so if the user says otherwise, the user wins.

1. **Every part has to earn its place.** Ask what work it does. If the part beside it already does that work, take it out. If two can be one, merge them.
2. **It reads as one shape.** One outline, one pattern, one color for one material, one cover, one bumper. Nothing looks added on.
3. **Material follows the load.** Make it thick at bearings, main joints and where a hit lands, and take it away everywhere else. A part can be too weak and too bulky at once: move the material, don't add more all over.
4. **Moving parts are tucked in.** Motors sit against what they drive, as low as they will go. Belts, gears and pulleys run inside the plates.
5. **Real parts for a real shop.** Everything can be bought, printed or cut on the shop's machines, and looks like the manufacturer's own part. Real things aren't perfect, so leave room for them.
6. **Hands come first.** Anything that gets swapped, plugged in or tightened is reached with everything else in place.
7. **Picture it doing its job.** Ask what the mechanism is for, what has to touch first, how the thing it holds will turn or swing, and where it ends up. Then place the parts.
8. **Start from something proven, then make it more compact.** Find a product or a good team's robot that already does the job. Build around affordable, standard parts, so that the design doesn't change with them. Changing a bought part for good is fine.
9. **Keep the motion simple.** One rotation, one motor, one gear set, wherever that works.
10. **A design is judged by eye and by moving it.** It is ready to show when it can be opened, moved through its positions and picked apart.

**When two of these pull against each other**, first look for the answer that gives both. Strong T-nuts need open pockets, and a clean front shows no holes, so the pockets got flush caps. If there is no such answer:
- The job wins over looks, and service wins over the neatest spot.
- Strength at the load wins over weight there. Save the weight somewhere else.
- A part that is meant to flex and take hits may fail a strength test, if the user accepts it as a swap part. Say the number once, list spares, and don't raise it again.

## First version, and what was wanted instead

| First version | What was wanted | Habit |
|---|---|---|
| Bracket fins that stepped down to a thin plate at the screws | Fins the full length and width, with the holes counterbored through them | 3 |
| A plate drawn as a polygon, then as circles with thin necks between them | Circles around only what the plate holds, joined by straight lines from tangent to tangent | 2 |
| A 2x1 tube across the lift, beside a 1/4 in plate that already carried the load | Take out the tube, and let the plate do it | 1 |
| A big printed cover over the battery | One small corner, like 1x1 angle, over its edge | 1, 3 |
| A hopper catch low on the side, printed, with no play | Sheet aluminum near the top, in line with the load, pulled by a rubber band, with a little play | 3, 5 |
| A climber whose frame met the cage before its wheels did | Two powered wheels that touch first and pull it in, with room for the cage where it ends up | 7 |
| A motor held by bolts on one side | Three bolts, two of them on opposite sides of its center | 3 |
| Dozens of printed clips to hold wires | Zip ties through holes the tubes already have | 1 |
| A nut slid in from inside, out of sight | A pocket open to the front, with a cap | 6, 2 |
| A large new plate that only carried a sign | A small label on a tube that is already there | 1 |
| Bumpers drawn exactly to the frame, in two halves | One full bumper with 1/4 in of room on every side | 5, 2 |
| Renders with highlights and captions to show progress | The plain Onshape view from one angle, with straight cuts | 10 |

## What already works

These solutions came out well. Reuse them, and leave them alone when changing something else.
- Full-length fins, and T-nuts loaded from the front behind flush caps.
- A lift on the manufacturer's belt-in-tube blocks.
- Curved ramps printed in sections and carried on hex shafts.
- Wires that end in real plugs and run in shared straight lanes.
- A viewer with Onshape's look and controls.

## Reading a request

- A message can hold ten or more asks. Number them, do them all, and answer each one. If a later sentence takes back an earlier one, the last word counts.
- "Beef up" means more material where the load goes. "Clean up" and "consolidate" mean fewer parts and a smaller whole. "Cohesive" means habit 2.
- If a word fits nothing, say how you read it and carry on. Ask first only if the step can't be undone.

## Look

- Products for a room: all black, cohesive, rounded edges everywhere, no sharp ones. The target is something Apple would make.
- One whole unit with one cover that comes off cleanly, not a set of visible add-ons.
- No chamfers at the seams where add-on pieces meet the main body. Fillet the inside as well as the outside.
- Show few holes. Cover or cap the ones that have to be there.
- Robots look like real FRC robots.
- Draw a plate as circles around only the geometry it needs, joined by straight lines from tangent to tangent, so it is one shape that never necks down. Never a hand-drawn polygon. End it at the last thing it holds.
- All aluminum has the same color. Polycarbonate is shown see-through, in dark gray at 25% opacity. Standoffs are black. Bought parts have the manufacturer's real colors.
- Add no words, logos or graphics that nobody asked for. When they are asked for, put them straight on a part that is already there.

## Strength

- Run fins the full length and width of a part, then counterbore the holes through them. Don't step down to a thin plate at the mounting point.
- Add material around bearings, at the main joint, and between a slot and the edge of its plate.
- Use a square, wide base where something could be hit from the side. Test sideways hits, not only the weight.
- Look for the least material that still passes, judged by the stresses. Set the targets first. Take the layout from generative design or a stress picture, and the thickness from strength tests.
- Test again after every change to a loaded part, and after taking a brace away.

## Packaging

- Merge neighboring plates into one part when they can be one part.
- Keep mechanisms small. A motor sits as close to what it drives as a belt that is sold allows.
- Plan every cable at the start: route, zip tie points on what is already there, and openings big enough for the largest plug.
- Leave a little room where parts slip on or slide: 1/4 in around a bumper, a little play in a catch.

## 3D printing

- Print almost everything, and shape parts to print easily. Use metal only where strength needs it.
- PLA+ at high infill is the default. It softens at roughly 55 to 60 C, so keep it off warm electronics and motor faces.
- The printer these rules were written for is a Bambu X2D, 256 x 256 x 256 mm. Ask if another one is used. Check every part against it, and aim for 250 mm or less.
- Outside robots, use M5 and M4 screws.
- A shaft pocket runs the full width of the printed part. Use generous fillets where shapes join.
- Print a spacer into the part beside it instead of leaving it loose.
- A plug for a tube sticks out and steps up to the tube's outside diameter, as an end stop. Heat-set inserts are drawn in the model.
- Make catches from 1/4 in or 3/8 in sheet aluminum. Printed parts only help with spacing.

## Working

- Before the first line, write down the size limit, what it has to do, and the proven design it starts from. State a guess and carry on.
- Take pivots, lengths and positions from the user's 2D sketch as exact. Design the physical parts with fresh thought.
- Download the manufacturer's own CAD for bought parts, and take weights and colors from the manufacturer too. Keep each file in a shared parts library, if there is one.
- Choose parts for the design, not for what is in stock.
- Read the voltage and size off the actual part before designing around it.
- For every part, ask what holds it in place. For every motor, trace what it turns.
- Work in rounds: build, let the user look, take their notes and drawings, change it. Show an early version that moves, then keep going without waiting.

## Showing it

- The viewer first, with Onshape's controls and plain shaded look, working on a phone as well.
- Let the user move each joint, with wide slider ranges and real weights.
- Show the thing the mechanism handles in every position that uses it, and give the user one loose piece to drag around.
- One control for each job, and no notes or decoration that nobody asked for.
- Back a claim such as "stronger" or "quieter" with a test or simulation, and say what it leaves out.
- To show how a design grew: start from the 2D sketch, keep one camera angle, use straight cuts at a calm pace, and end on a full turn.

## Check before showing the user

These are the faults that had to be corrected most, several of them two or three times on the same part. Go through all ten before every link, and fix what fails. In the reply, name only what still fails or wasn't checked.

1. **Fixed everywhere.** For each correction, list every other place the same thing occurs in the design and fix them all. Tell the user about other current designs that have it too. Say how many there were.
2. **A new mechanism is thought through first.** Before drawing one, write down where the load comes from and in which direction, the smallest part that takes it, its material, how much play it needs, and how it comes off.
3. **Nothing is loose.** For each part, name what holds it in every direction, what stops its travel, and what tensions or springs it. Close gaps with spacers. Rollers and belts really touch.
4. **It looks like the real part.** Compare each bought part with the manufacturer's own CAD or picture, screw heads and colors included. Use off-the-shelf parts where they exist. No blocky stand-ins, unless named as one.
5. **Fewest parts, tucked in.** Count the plates, gear sets, motors, spacers and printed holders, and remove any without a reason. All belts, gears and motors sit inside the plates.
6. **The load has a path.** Follow each load from where it enters to the frame. Every rib ends on a loaded point or another rib. A crossbar that carries load stands on edge. A motor has at least three bolts, two of them on opposite sides of its center.
7. **It does its job.** Step the real-size game piece, cable, cage or tool through every position. Check what touches first, where it ends up, and that every driven part is driven on both sides. Draw ropes, chains and the ground where they matter. Run clash checks with every standoff and screw in, stowed and through the full travel.
8. **Hands can reach it.** Walk through taking out the battery, any motor and any cover. Each comes off without disturbing another mechanism, and parts that slip on, like bumpers, have real clearance.
9. **Nothing is left out.** Wires, cables, connectors, inserts, sleeves, sensors and clearances are in the model before the user asks.
10. **One pattern.** Pockets, grids and offsets follow one rule over the whole part, and matching ends match.

**Then guess the next message.** Look at the design as the user would, from every side and with its covers off. Write down the three things most likely to be corrected, using the habits and the table above, and fix those before sending the link.

## Keep it growing

When the user corrects a design, in the same turn write a row for the log: date, build, what was wrong, the rule it gives, and the number of the check that should have caught it. If you can't write to the log, give the user the row and say that it still has to be added. When a solution is praised, note it for the log's list of what works. When a rule shows up twice, or a correction shows a habit that isn't here, propose a change to this file, with a stricter check. The user decides whether it goes in.