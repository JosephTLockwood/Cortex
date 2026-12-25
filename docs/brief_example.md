<!-- A filled brief, to copy how it asks. The answers and the numbers in question 9 are made up for the example. -->

# Brief: A, lift and claw (elevator, pivoting coral claw)

## Pitch

"An elevator with a pivoting claw that takes coral from the coral station and scores it on L2 to L4."

## What I understood

- **Robot type**: elevator + arm. It starts from `cortex/concept/lift_arm.py`.
- **Every piece, picked up**: coral only, from the coral station, about 41 in up, arriving level. The claw takes it
  straight out of the opening, from the front of the robot. No floor pickup, no algae.
- **Every piece, scored**: coral on the reef branches, L2 (31 in up) and L3 (47 in up), both entered 35 degrees down,
  and L4 (72 in up), entered straight down. Placed by the claw at the robot's front. Not L1, not algae, not the cage:
  the pitch doesn't mention them.
- **Each piece, hard or soft**: coral is hard (plastic pipe): compliant wheels on a hex shaft.
- **Positions**: start, station, l2, l3, l4.
- **Frame and drive**: 26 x 26 in, SDS MK5n (the team's).
- **Motors**: Kraken X60 on the elevator, Kraken X44 on the claw and rollers.
- **Build style**: our own laser-cut plates and printed parts.
- **Limits that bite**: start height 42 in at most, reach 18 in past the frame, hold 1 coral (4.5 in across,
  11.875 in long).

## Open questions

1. How does the claw hold the coral? Default: end-on, along the claw, with rollers on two side plates, so the claw's
   angle is the coral's angle and it can slide onto a branch. (Other way: gripped across its side.)
2. Which way does the coral go onto the branches? Default: hollow end first, 35 degrees down at L2 and L3, straight
   down at L4.
3. Does "pivoting" mean one hinge across the robot, near the top of the carriage (the part that rides up the
   elevator)? Default: yes.
4. Does the claw take from the station facing forward? Default: yes, the same side as scoring, so the robot does not
   turn round.
5. Does the robot start holding a coral? Default: yes, one.
6. How many moving elevator stages? Default: one stage and the carriage, sized so it starts under 42 in.
7. Where does the elevator sit? Default: centred, upright, claw in front of it.
8. L1, floor coral, algae, climb? Default: leave out.

9. (raised while drawing) With the claw as first drawn it could not reach L4 without the elevator hitting the bumper.
   A claw 3 in longer reaches. Default: take the longer claw (it still starts inside the frame).

## Decisions

| Decision | Our options | Riskiest part of each | Picked | Why | What would change it |
|---|---|---|---|---|---|
| How the coral gets up | elevator; long arm on the frame | elevator: stiffness at full height. Arm: swinging past 42 in | elevator | three heights at one distance | the game adds a target far from the frame |
| How the claw holds it | end-on; across the side | end-on: the station feeds it crooked. Across: tipping it onto L4 | end-on | the claw's angle is the coral's | the prototype can't pull it in end-on |

## Goals

- score: the L2, L3 and L4 branches
- pickup: the coral station
- holds: 1

## Answers

1 to 8: "take the defaults". 9: "yes, take the longer claw".
