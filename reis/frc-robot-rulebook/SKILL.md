---
name: "frc-robot-rulebook"
description: "Rulebook for designing FRC robots in 3D, for a competition team or for Ri3D. Use whenever the user asks to design, change, check, review or buy parts for a robot, drivetrain, intake, shooter, arm, elevator or gearbox."
---

# FRC robot rulebook

Two things decide whether a design is good here: **it goes together easily, and it can be changed later.** A clever mechanism that is hard to bolt up or has to be torn down to fix has failed, even if it works in the model.

This file holds the engineering rules and shop standards. The 3D tool's own instructions cover how to draw, save and test. What the user asks for directly comes first, except on safety and competition rules.

Lines marked *(unconfirmed)* are guesses. Follow them, but say so when one shapes the design, and replace it once the user answers.

## 1. Which robot is it?

| | Competition robot | Ri3D (robot in 3 days) |
|---|---|---|
| Swerve | SDS MK5n, confirmed for 2027 | Thrifty Narrow Swerve |
| Priority | Performance, service between matches, iteration all season | Fast to build from parts on hand or in stock *(unconfirmed)* |

If it isn't clear, use the competition column for parts and priorities. Put no team name, number or logo on a robot, its part names or its notes unless the user asks.

Older robots often have another swerve module. Learn from their mechanisms, but don't copy their frame corners, module holes or rail lengths into an MK5n robot.

Keep one short robot sheet per robot: job, limits with rule numbers, layout, motor list, mass, power, bought parts with links, and open guesses. Read it first in any later chat. Label each number **measured**, **datasheet**, **rule**, **calculated** or **guess**.

## 2. Order of work

This holds for every round of changes, not only a new robot. At the start of each round, load this file and `cad-design-style` again and read the CAD design log (`design-log/design-log.md`). Before showing the result, run section 9.

1. **Rules and job.** Read that season's manual and the latest team updates. Never use a limit from memory or another season. If the manual isn't out, call the limits provisional.
2. **Look at good robots** for the same kind of task (section 11).
3. **Layout.** Start with a 2D side-view sketch showing the frame, bumpers, game piece, field element and every limit, then a simple block model. One sketch keeps all the mechanisms lined up. Offer two or three layouts that differ in kind, with trade-offs. **Stop for the user's pick**, unless they said to go ahead.
4. **Numbers.** Motors, ratios, mass and power (section 7).
5. **Bought parts first.** Place swerve modules, motors, gearboxes, battery, electronics and game pieces at real size, from official CAD (see below). The design goes around them.
6. **Structure and custom parts.** Keep pivots, travels and shared hole patterns in one layout that every subsystem reads. Detail each subsystem and check it alone, then merge and check for clashes between them.
7. **Checks** (section 9).
8. **Hand-off** (section 10). **Stop for the user's go-ahead before calling anything ready to order or cut.**

A quick rough sketch at the start is fine. It is a guess to react to, and doesn't pass a step.

### Official CAD for bought parts

Every bought part in the model is the manufacturer's own file, never a redraw: swerve modules, motors, gearboxes, electronics, battery, tube, shaft, bearings, gears, pulleys, wheels, gussets and screws. Bring them in before drawing around them.

Look in this order:
1. The `frc-parts` skill. `frcparts.py add` downloads the manufacturer's file, gives it its real colors, and names its mounting points.
2. A file the user has attached.
3. The manufacturer's product page, or FRCDesignLib in Onshape. Ask the user for the file.

- Ask for every missing file in one list at this step, not one at a time.
- Tube and shaft come from `frcparts.py add` as the manufacturer's stock, cut to any length. Belts and chain are still yours to draw, and so are plates, spacers and printed parts.
- Read hole patterns and faces from the imported file, not from memory.
- Use one file for every copy, and only the parts that the robot uses.
- **Know what a file leaves out.** Many carry no weight, screws or inner gears. Take the weight from the product page.
- If the user says to go ahead without a file, put a plain box or cylinder of the listed size there, name it `STAND-IN - part name`, and list it as an open item. Don't dress it up as the real part.

**Swerve mounting, measured from the models.** The bolts are #10-32, 0.5 in from the plate's outer edge, with one at the corner.

| Module | Bolts along each tube, from the corner bolt | Overall size | Wheel below bottom plate |
|---|---|---|---|
| SDS MK5n | 4 in and 5.5 in | 7.66 x 6.25 x 6.16 in | 1.44 in |
| Thrifty Narrow | Pairs at 3.75/4, 4.75/5 and 5.75/6 in | 7.46 in plates, 6.75 in legs | 1.31 in |

The tool couldn't read every bit of the MK5n, Thrifty Narrow and Kraken X60 files. **Before any plate that bolts to one of them is cut, have the user check one hole against the real part.**

## 3. Materials

**Tube: pre-drilled aluminum box tube for everything**, with #10 clearance holes on a 1/2 in grid.

| Use | Stock |
|---|---|
| Drivetrain frame | 2x1, 1/8 in wall |
| Everything above it | 2x1 or 1x1, 1/16 in wall |
| Joints between plates, pans and tubes | Nut strip first. Where one can't go, pre-drilled 1x1 angle, 1/8 in (AndyMark am-5526). No 2x2 angle |

- Keep hole centres on the 1/2 in grid, and pick tube lengths that keep the pattern lined up at both ends. An off-grid joint means match drilling.
- Don't thin the drive rails to save weight. 1678 went from 1/8 in to 1/16 in, the rails bent from repeated hits, and they went back up to 0.090 in.
- Put a crush block (printed is fine) inside any tube that a through-bolt squeezes.

**Plate**

| Stock | Use |
|---|---|
| 1/8 in aluminum | Small plates, and gearboxes that are well supported |
| 1/4 in aluminum | Pivot points and main structural sheets |
| 3/8 in aluminum | Small parts that need threads in their edge, such as an elevator inner carriage |
| 1/4 in polycarbonate | The default for building shapes from sheet |
| 1/8 in polycarbonate | Hopper walls and guards. Rarely, since 1/4 in is preferred |

- Don't tap #10-32 into the edge of 1/4 in plate: only 0.03 in of wall is left each side. In 3/8 in it is about 0.09 in.
- **Alloy:** 6061 is the default. Use 7075 for intake side plates, pivot plates and thin gussets, where stiffness and hits matter. Use 5052 for anything bent.
- **#10 clearance holes are 0.201 in.**
- Polycarbonate is for sheets, guards and intake plates that should flex. The part on the pivot is aluminum. A 1/4 in polycarbonate intake plate bolted outboard of the hub can break in a hit. It is still preferred here, so treat it as a swap part, report its margin and list spares.

**3D prints: use lots of them.** PLA Plus, carbon-fiber nylon and TPU. In the model, color prints dark gray, near black or bright blue, and give polycarbonate parts a real polycarbonate material.

- PLA Plus for spacers, mounts, guides and light pulleys. Carbon-fiber nylon for loaded parts. TPU for grip, battery trays and shock-isolating electronics mounts *(unconfirmed)*.
- Don't print main pivots or anything whose failure drops an arm *(unconfirmed)*.
- Lay the main load along the layers. Keep PLA Plus away from motor faces, since it softens at roughly 55 to 60 C.

### Lightening

**Every structural plate is lightened.** The method copies the Robot Lighten FeatureScript in Onshape:

1. Finish the outline, holes, bores and hard stops first. Draw the outline as circles around only the geometry the plate needs, joined by straight lines from tangent to tangent, so the plate is one shape that never necks down. Trim plate that reaches past the last bolt or bearing. Lightening comes last, because moving a hole afterwards means redoing it.
2. Mark the points that carry load: bearing bores, motor mounts, hard stops, and the screws that join other parts.
3. Draw rib lines between those points so they split the plate into **triangles**. Follow the load from where it enters to where it leaves.
4. Keep material along each rib, plus a minimum wall around the outer edge and around every hole and bore. Remove the rest.
5. Round every pocket corner, 1/8 in radius or more, so the router can cut it and it doesn't start a crack.

- **Typical sizes: 1/4 in ribs and a 1/2 in minimum wall.** They change from part to part, so start there, adjust for the load, and state the sizes used on each plate.
- Every rib ends at a loaded point or another rib. A rib that ends in open plate does nothing.
- Leave plate solid where game pieces slide or could catch on a pocket.
- Triangles are for plates that carry load. A belly pan gets one sparse hexagon grid, with large cutouts, over the whole pan.
- Run ribs from a drum or roller bearing to everything around it. Pocket freely around rollers, and pocket polycarbonate supports too.
- Rerun the stress test after lightening, not only before. Report the mass before and after.
- Keep an unlightened version, and list the rib lines, so the user can redo it with Robot Lighten.

## 4. Joining and fasteners

- **Nothing is welded.**
- **#10-32 is the standard screw**: button head, socket head, or flat head where a head would rub. Every screw on the robot's bottom face is countersunk. Nuts are always nylock.
- **1/4-20 only** for very high torque joints, or into 1/2 in churro.
- **3/16 in rivets only** where the back can't be reached.
- **Thread into the part instead of using a loose nut** wherever possible. In order of preference: tube plugs and nut strips in tube, tapped standoffs and shafts, tapped 3/8 in plate edges, inserts or captive nuts in prints.
- Threadlocker on screws into tapped metal. Not on nylocks, and keep it off polycarbonate, which it can crack *(unconfirmed)*.

**Access is checked for every screw:**
- A straight path for the driver with the neighbouring parts installed.
- If there is a nut, room for a wrench on it. If there isn't, change it to a threaded part.
- No screw that can only be reached by removing a different mechanism.

## 5. Shafts, rollers and pivots

| Part | Use |
|---|---|
| 1/2 in rounded hex | Rotating shafts |
| REV MAXSpline | Long arms and intake arms |
| 3/8 in rounded hex | All standoffs, and shafts only in tight gearboxes |

- Rounded hex runs in round-bore bearings: 13.75 mm for 1/2 in, 10.25 mm for 3/8 in. Check the outer diameter for the exact part.
- Hold every shaft in with a tapped end and REV's [#10-32 Shaft End Screw](https://www.revrobotics.com/10-32-Shaft-End-Screws/), 1/2 in version, drawn as it really looks. Not on standoffs that bolt to aluminum. Check the depth of the tapped hole first, since an X44's is too shallow for it.
- Cut a pivot's MAXSpline short, and hold each end with a flange and a bolt.
- Close every gap along a shaft with spacers. Every shaft needs a bearing at each end, something that stops it sliding, and something that carries the torque. Name all three.

**Rollers**
- *Easiest:* spinning 1/2 in hex with compliant or flex wheels. Use for Ri3D and first versions. Wheels that are proven: 2 in compliant 35A on intakes, 2 in stealth 50A, and 2 in or 4 in Thrifty Squish 45A for feeding.
- *Best performing:* fixed shaft, stub rollers and polycarbonate tube. Use when weight, width or spin-up time matters. For grip on the tube, try grip tape before a silicone sleeve: 1678 switched because it lasts longer and is easier to replace.
- Make each tube as long as it can be, with no spacer beside it. Stop the silicone the same small amount short of both ends, on every roller, so the tube shows.
- Bolts into tubes are button heads. A tube plug sticks out and steps up to the tube's outside diameter, as an end stop.

**Pivots**
- *Spinning:* MAXSpline, driven through its bore, in MAXSpline bearings.
- *Fixed:* a large round tube with large bushings.

**Quick-release rule.** A long arm or intake never mounts straight to its pivot. A hub part stays on the main pivot axle, and the arm or intake bolts to that hub. The mechanism then comes off with a few reachable screws while the axle, bearings and gearing stay on the robot.

**Intakes must be stiff and strong, and spring back.** Stiff hubs and arms, with flex in the polycarbonate at the outer edge. Give the hit a path into the frame through a hard stop, not through the gearbox.

### How mechanisms are laid out

Taken from corrections on two full robot models, one that places game pieces and one that shoots balls. They are defaults, so a new game can change them.

- **Intake mounting:** as 2910 and 1678 do it. A short, wide aluminum hub on the pivot steps out to a bolt pattern, and a 1/4 in polycarbonate plate bolts to it and becomes the intake. The hub is smaller than the intake plate. On the ball shooter the bolt pattern sits no more than 3/4 in out from the chain. The hub is a round shape around the sprocket, and the arm runs tangent from it to the motor and roller. Use one polycarbonate plate a side, with motors stepped off it on standoffs.
- **Intake pivot:** one axle across the full width, so both sides stay in sync. Raise the pivot if the game piece is in the way. Spread the end stops apart.
- **Intake pickup:** as wide as possible, with a small powered bottom roller instead of a fixed ramp or bare floor plate. The floor joins the side arms. A roller that pivots to grip needs a real spring force. Every roller is powered. A vertical 2x1 crash bar crosses the front, as close to the rollers as the game piece allows, and the rear stays slim. Where the game piece would have only the bumper to push against, put three 3/8 in hex bars in a curve.
- **Packaging:** motors sit as close to what they drive as a belt that is sold allows. Check them stowed and through the whole swing. Belts, gears and pulleys go inside the plates. Neighboring plates that can be one part become one part.
- **Elevator:** narrow, first stage driven, the next cascaded, with WCP's own belt-in-tube blocks. A slide at the carriage tensions the belt by hand, from outside, with nothing removed. Carry the lift on 1/4 in aluminum plate, not on 2x1 across the frame. The top crossbar stands on edge, and paired motors sit side by side.
- **Arm:** one rotation and one motor. It rests high enough for the game piece to come fully in before the arm drops onto it. Its swing ends on a hard stop.
- **End effector:** thin and straight, on 2x2 tube, with the motor close to the arm and the drive inside the tube. Two plates only: the wheels, a small gap, then all belts and gears between them.
- **Climber:** compact, one rotation, geared drive with a MAXPlanetary brake. The rope drum goes inboard, and the motor and brake outboard. The pocket fits the field tube snugly, and latches snap shut with rubber bands. Two powered wheels, about 4 in and turning opposite ways, touch the cage before anything else does. Place the climber for where the cage ends up at the end of the climb. Use one gear set. Take its pivot from the 2D sketch. Draw the winch rope, the cage's chain and the ground, and keep everything but the climber away from the cage and chain through the whole climb.
- **Shooter:** hood rollers are belted to the drum instead of having their own motor. The intake comes up together with the feed, so that it keeps pushing game pieces into the shooter. Judge it by the seconds it takes to empty the robot.
- **Hopper:** clean inside, with corner plates on the outside. An extending hopper is pushed by the intake, not fastened to it. Its sliding top reaches as far back as its sides, and its front comes down over the 2x1. A sheet aluminum catch near the top, in line with the load and pulled by a rubber band, holds it out with a little play.
- **Ball ramp:** printed in sections on hex shafts that run the full width. It comes off by itself, and its shafts never pass through the shooter's supports.
- **Bumpers:** one full piece, in blue, with 1/4 in of room to the frame on every side.

## 6. Belts, chain and gears

- **5 mm HTD belt is the default.** Exact centre distance, no tensioner. Calculate it from tooth counts and belt length, show the number, and cut both holes in the same plate so the spacing is held.
- 9 mm wide belt for rollers, hoods and feeders. 15 mm for elevators and other heavy loads.
- **Pulleys are 3D printed with a metal hex insert** (ThriftyBot TTB-0034). The printed pocket follows the insert's spokes, not a plain round hole. On a Kraken, print the Kraken spline beside the insert and build the spacer into the same part. Buy aluminum from WCP for high loads.
- **Chain** for arms, heavy pivots, elevators and climbers, or where a belt won't fit. Chain needs a tensioning method and something that keeps it on, such as a printed lock that clamps inside the MAXSpline (not test printed yet) or an outer plate; show both. Sprockets are off the shelf, with a part number.
- **Gears are 20 DP.** `centre distance in inches = (teeth A + teeth B) / 40`.
- **MAXPlanetary** where a high reduction is needed. Check REV's load chart for that stage and output.

**Gear ratios must stay adjustable.** Give each driven mechanism at least two ratios that fit the same plate:
- Gears with the same total tooth count share a centre distance. 12:60 and 14:58 both sit at 1.800 in.
- Belt pulleys with the same total nearly do, but the centre shifts up to about 0.5 mm. Recalculate each pair.

**Shooter angle or exit must stay adjustable**, by a hole row, slot or swappable plate.

## 7. Motors

| Motor | Use |
|---|---|
| Kraken X60 | Anything that works hard for a long time: swerve drive, shooters, and pivots that hold or take hits |
| Kraken X44 | Swerve steering, intake and feeder rollers, light joints |
| NEO or Vortex | Only when out of Krakens |

An X44 can do an X60's job for a short time. The difference is thermal mass, so decide on how hard and how long it runs, not on peak power. 1678 overheated an X44 on their 2026 intake pivot and moved to an X60.

- **Count motors at the layout step** against that season's cap. The 2027 preview sets 18, and swerve uses 8, which leaves 10. In 2026, 1678 ran 21 motors and 2910 ran 20, so their layouts need motors combined before they fit.
- **Krakens mount straight to the plate**, with no Kraken spacer, wherever possible.
- **Every Kraken gets at least three bolts, and at least two of them sit on opposite sides of its center**, so the motor never hangs from one side. Lay out the plate, its pockets and the belt around those holes.
- **Any single motor must come out alone.** Its screws are reachable with the robot assembled, and either the pinion passes through the mounting bore or the pulley sits outside the plate.

Show the working in one line each:

- **Arm:** `torque = sum of (mass x 9.81 x horizontal distance to pivot)` at the worst angle. Plan for no more than about 30% of stall at the output after losses. For long holds, check heat, or add a counterbalance.
- **Speed:** `output speed = free speed / ratio`, then expect about 80% of it.
- **Tipping:** `tip acceleration in g = distance from centre of gravity to tipping edge / its height`, with everything raised, extended and loaded.
- **Mass:** hold back 10 to 15% at the layout step.

If a number doesn't work, change the design. Don't quietly shrink the margin.

## 8. Electronics

Reserve space for all of this at the layout step. It is the most common thing left out of a model.

**Every robot**
- Limelight Systemcore, the only legal main controller from 2027
- 12 V robot battery with its connector, and a 120 A main breaker reachable from outside
- One power distribution device: CTRE PDP 2.0, Thrifty PowerHub or REV PDH, with a spare breaker slot or two
- Vivid-Hosting VH-109 V2 radio, with its lights visible. Models found so far are the V1.5, so measure a real V2 before making its mount
- Robot signal light, visible from the sides
- Pigeon 3.0, mounted solidly near the robot centre
- An absolute encoder on each swerve module
- Every power and CAN wire, drawn in the model. Each Kraken gets Anderson Powerpole power connectors and a CAN connector, clear of the belly pan. Both ends of each CAN bus are terminated

**Usually**
- Limelight cameras, with clear view through the full travel of every mechanism, and an Ethernet switch if there are more cables than ports
- CANrange sensors to detect game pieces
- An absolute encoder or a hard-stop homing routine on every pivot and elevator
- A CANivore if a separate CAN bus is wanted. The 2027 preview allows it for that season only
- A 5 V regulator, such as a VRM, only if something needs 5 V
- A legal servo power module if there are servos. Systemcore doesn't power servos directly
- LEDs and their controller

**Layout rules**
- **Belly pan on top of the 2x1 rails, with the electronics hung upside down under it**, laid out square and neat. Raise only the part of the pan that needs it if a mechanism is in the way. The radio and Limelights can go elsewhere.
- The Systemcore's front face stays open and easy to reach. No device is reachable only by removing a mechanism. Center the battery and keep it removable. Hold it down over its top with a small corner lip, like 1x1 angle, on quick-release pins.
- Cameras stay clear of every mechanism's full travel. One Limelight looks out the front.
- Model battery cable as thick and stiff. It needs a large bend radius, and it often decides where the breaker goes.
- Wire by breaker size, from the 2026 manual: 40 A uses 12 AWG, 30 A uses 14 AWG, 20 A uses 18 AWG. Recheck each season.
- Load `robot-wiring` for every wire. Zip tie wires straight to the frame, through holes a tube already has, round a standoff or through slots, with no printed clips.
- Clamp wires close to every motor. Broken crimps at Kraken terminals from vibration are a known failure.
- Leave slack for full travel at each joint, with a clamp on both sides.

## 9. Checks before it's done

Report each as pass, fail or not checked, with the figure. Never call an unchecked item a pass.

1. **Size and reach against each rule, with the margin.** Aim for 1/4 in inside on size and 3 to 5 lb under on weight. Give the weight without bumpers and battery and with the wiring in, and use each manufacturer's published weight. Exactly on the limit is a fail: plates, screw heads and bumper mounts add up on the real robot.
2. Reach measured through the whole swing. A pivoting intake often reaches furthest partway down.
3. Every joint through full travel, alone and combined, with nothing overlapping. Include standoffs, spacers and any part the clash check couldn't read, and check stowed mechanisms against each other. Step a lift by 1/4 in where parts pass, and a climb every 4 degrees with the rope and chain drawn.
4. Clearance to field elements with bumpers on and game pieces loaded.
5. Game piece path from intake to exit: compression at every handoff, and no gap wider than half a piece.
6. Motor count, torque, speed and heat for each mechanism. Trace every motor to the part it turns, since a pulley on a dead axle drives nothing. Check the direction of every roller that touches the game piece. Go through every motor on the robot and confirm that it has three bolts, two of them on opposite sides of its center.
7. Every screw reachable. Every nut is a nylock, or has been designed out.
8. **Service test.** Write the steps to remove each of these, and simplify any that needs another mechanism off first:
   - any single motor
   - the intake, and each long arm
   - the battery
   - the bumpers
   - a swerve module
9. Every custom part fits a machine:
   - In house: the shop's own router. These rules were written for a 22 x 30 in cutting area, less room for clamping, so check yours
   - Sent out: larger parts, from 4 x 8 ft sheets of 1/8, 1/4 and 3/8 in aluminum and 1/8 and 1/4 in polycarbonate
   - Prefer splitting a part to fit in house, if the joint costs no strength
10. An assembly order that works, with subassemblies built on the bench and bolted on.
11. Stress test on the pivot hubs, the intake arms, and whatever takes a hit. Rerun it after every change to a plate's pockets. Follow a climb's load from the hook to a frame tube, never through a thin pan.
12. **No custom part is cut or drilled to fit a stand-in.** List every stand-in left, and every custom part that mounts to one. Those parts aren't ready to make until the real CAD is in and the holes are rechecked.
13. **The ten checks in `cad-design-style`**, under "Check before showing the user". They cover the faults that had to be corrected most.

Don't integrate so tightly that one change forces a rebuild. Mechanisms should share the frame, not each other's plates.

**Repeat parts.** Use one roller, bearing stack, standoff length or gearbox plate in several places. 1678's 2026 floor is one roller design used five times, so one spare fits all of them.

## 10. Hand-off

1. **STEP file for Onshape.** Keep every part a true solid, since mesh parts are left out of a STEP file.
   - Group parts by subsystem: CHASSIS, HOPPER, SHOOTER, KICKER, INTAKE, ELECTRONICS.
   - Name every custom part by stock, subsystem and number, such as `25AL - SHOOTER 04`, `125AL - HOPPER 01` or `25POLY - KICKER 02`. Never leave a default name like "Part 16", because nobody can find it on the router or in a parts list.
2. **Parts list with vendor links**: name, part number, quantity, price, link and stock status. For custom parts give the material and what stock to make it from, as 2910 does, plus stock lengths for tube, hex and sheet. Open each page to confirm it. Never guess a part number.
3. **Print files**, with material, orientation and quantity for each.
4. **Swap list for Onshape**: each bought part with its part number and where it mounts, so the user can replace the imported copy with the native FRCDesignLib one.

Then in a few lines: what fails or is on thin margin, which guesses need the user's answer, and the next step.

**Where to buy.** Check the manufacturer first, then the others for stock.

| Vendor | First choice for |
|---|---|
| WestCoast Products | Krakens, high-load pulleys, gears, bearings, hex shaft |
| REV Robotics | MAXSpline, MAXPlanetary |
| AndyMark | Pre-drilled tube and angle, churro |
| Swerve Drive Specialties | MK5n modules and spares |
| ThriftyBot | Narrow Swerve, PowerHub |
| CTR Electronics | Pigeon, CANrange, encoders, PDP 2.0 |
| Limelight | Cameras |
| McMaster-Carr | Screws, nylocks, raw stock, anything urgent |
| Swyft | Check for stock and alternatives |

The split between vendors is *(unconfirmed)*. Nut strip is mostly interchangeable between vendors: 1/2 in square, #10-32, 1/2 in hole spacing. Use whichever is in stock, after checking the size and spacing match.

## 11. Robots to learn from

**Start with your own team's earlier robots**, since the parts, tools and people are the same.

1. **1678 Citrus Circuits first.** Their robots are approachable to build. Each year has a page with CAD: https://www.citruscircuits.org/2026-robot (change the year, back to 2022). They answer design questions at https://www.chiefdelphi.com/t/1678-citrus-circuits-2026-cad-and-robot-code-release/521535
2. **2910 Jack in the Bot.** CAD and tech binders for [2026](https://www.chiefdelphi.com/t/2910-cad-and-tech-binder-release-2026/521705), [2025](https://www.chiefdelphi.com/t/2910-cad-and-tech-binder-release-2025/500310) and [2023](https://www.chiefdelphi.com/t/2910-cad-and-tech-binder-release-2023/436653). They machine more, in 7075 and thick billet, so check each part against this shop first.
3. **The top 25 teams by xP for that season**, at https://www.match13.com/teams?year=2026 (change the year). Then look for their CAD release on Chief Delphi. The page may need a browser to show its table.

What their robots have in common:
- A small set of standards used everywhere: #10-32, 1/2 in rounded hex, 20 DP gears, 5 mm belt, #25 chain.
- Low, central weight, with the battery and motors near the belly pan.
- A size margin. 1678's 2026 frame is 27 x 27 in, 2 in under the perimeter limit.
- Several versions a season. Parts that take hits are replaced with stronger ones, not patched.
- Big pivots on large thin bearings, on a dead axle or MAXSpline, usually driven by chain.

How to use them:
- Before the layout step, find two or three that solved the same problem. Say what each did, why it worked, and what they changed during the season. The changes teach the most.
- Compare packaging, proportions, ratios and compression. Prefer the simplest version that did well.
- Check every idea against the current rules, this shop's machines and these standards.
- Name the team an idea came from.

## 12. Safety

- List pinch points, stored energy (springs, raised arms, flywheels, batteries, compressed air) and anything that could fall. Design each out where possible, then guard it.
- Every powered joint has a physical hard stop.
- First power-up: wheels off the ground, low current limits, one mechanism at a time, a hand on the breaker.
- Say a feature is meant to reduce a risk, never that the robot is safe. A mentor reviews flywheels, climbers and springs before they run.

## 13. Keep improving this file

The running log of corrections is the CAD design log, `design-log/design-log.md`. Read it before a design, and add each new correction to it.

Each correction from the user is a shortcoming to fix at its cause: fix it everywhere on the robot, and log it in the same turn. When the user corrects the same thing twice, or answers something marked *(unconfirmed)*, propose a change to this rulebook. After each event, ask what broke, what was slow to fix, and what they wished they could adjust, and turn each answer into a rule.
