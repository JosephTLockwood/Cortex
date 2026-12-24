# Our three intakes against strong teams' (2026-12-23)

The lead asked for this: compare with high-level teams, keep the ideas and the math. Everything was looked at online: two public
Onshape models (view only, measured on screen), 2056's drawings, three binders and the teams' own posts. Nothing was copied, and
no size of ours was changed to match one robot.

**In short:** links, weight, gearing and roller speed are where strong teams have them. Ours is **narrower**, its **front has
no strong bar**, and its **rollers are weaker in bending**. Fix those three before the 2027 intake is cut.

## Side by side

| | Ours | 955 (2026) | 1768 (2026) | 2056 (2026) | 254 (2025) |
|---|---|---|---|---|---|
| Moves on | 4-bar | 4-bar | 4-bar | racks | 4-bar |
| Links, joint to joint | 11.9 and 11.9 in | 12.11 driven, 10.98 passive | about 10.7 and 8.6 (off the picture) | none | not given |
| Frame pivots apart | 5.4 in | about 4.0 in, level | about 2.7 in (off the picture) | none | not given |
| **Rollers cover** | **17 in** (9 wheels) | about 27 in | about 25 in | 25 in tube | full width |
| Rollers | 1 or 2, 2 in wheels on 1/2 in hex | 3 rows or more, 2.25 in wheels, 40A | 2, 2.125 in | 2, 2.125 in: 2 in polycarbonate tube in a urethane sleeve | 3 in, 2 in, 2.125 in: silicone on foam |
| Roller motor | 1 X44, 2:1 | 1 X60, all pulleys 18T | 2 X60 | 1 X60, 18T to 30T | 1 X44, 2.63:1 |
| Roller speed, nothing in it | 34 ft/s | about 60 | not worked out | about 34 | they say about 15 |
| Pull at 40 A | 10 lb | about 6 lb | not worked out | about 10 lb | not worked out |
| Swing motor | X44, 84:1 | planetary, ratio not read | X60, planetary, ratio not read | rack | X44, 43:1 |
| Swing time | 0.29 s at best (fuel, 40 A) | not given | not given | not given | about 0.15 s |
| Moving weight | 11.5 to 14.2 lb | not read | not read | 11.72 lb, with hopper sides | not given |
| Bar at the front | 2x1 tube, behind or above the roller | round tubes | 2x1 tube | 2x1 tube right across | not read |

Speeds and pulls are worked out from the teams' gears with our motor data, straight from motor to roller; belts in between that
we didn't see would change them. 254's 15 ft/s doesn't follow from the gears it lists, so take that one as their word.

No strong 2024 over-the-bumper intake with published sizes was found (254, 1690, 2910 and 2056 went under it). **The note intake
is compared by its links and drive only.**

## What to change

**Done in version 2** (2026-12-23, [four_bar_solidcraft.md](four_bar_solidcraft.md)): rollers cover 21.25 in, a 2x1 bar on edge at the front, and
2 in tube rollers, all on the fuel head. The table above is version 1. What follows is why.

1. **Wider.** Ours covers 17 in of a 26 in robot; the others cover about 25. The chain, links and head sit side by side inside our
   side rails. Two steps: a sleeve the whole length instead of wheels gives 18.4 in with nothing else moved; more needs the links
   outside the rails, above the bumper, as 955 and 1768 have them.
2. **A bar that takes the hit.** 2056 calls a 2x2, or a 2x1 on edge, essential, and bent a 2x1 at one event. On our fuel
   head the first thing a wall meets is a roller on a 1/2 in hex shaft.
3. **Tube rollers.** 2056's 2 in polycarbonate tube (1/8 in wall) is about 3 times as hard to bend as our hex shaft (hand sum), grips
   over the whole length, and one weighs 1.66 lb. Fuel is soft, so a firm roller suits it; coral is hard and wants soft wheels.

## What to keep

- **Links and weight**: within an inch of 955's, and as light as 2056's.
- **84:1.** Gearing it faster makes it slower: the fuel one needs 0.29 s at 84:1 and 0.44 s at 43:1, both at 40 A. More current helps:
  0.23 s at 80 A. 1156 went from 50:1 to 90:1 because theirs drifted down.
- **It folds when hit.** A push from the front starts folding all three, from about 110 to 220 lb with the motor holding at 40 A and
  no friction. Teams aim for this (2056 lets its rack collapse, 254's front roller springs back). So: **a low current limit once down.**
- **Low squeeze.** 955 and 2079 both wrote that theirs squeezed too much and drew too much current; 2056 and 254 say low.

## Ideas worth trying

- Front roller that can lift: 254 (a spring plate) and 2056 (floating top roller), so a coral arriving end-on still gets in.
- A **kicker** where no roller drives: 254, 1768, 2056 and 6328 all have one. It is the answer to our 3 in dead spot at the bumper's corner.
- Lift by itself when a sensor sees the piece (2056, 2025). It spends less time out where it gets hit.
- Two motors on the rollers, for a game with many pieces at once: 254, 1768, 1538 and 4414 in 2026. 2056 managed with one.
- Belts: wide flanges and spacers that hold them on. 7312 and 6328 lost a belt or a roller to a hit.

## The math that is now built in

`cortex/calc/intake.py`, used by `real_check` for any mechanism that names its `ROLLERS` and `DRIVE`:

- **Roller speed**, and the fastest robot it suits. Rule from 254's Andrew Torrance: at least twice the robot's top speed. 1678 used 2.5.
  Ours suits a robot of about 14 ft/s. **Which gear set our MK5n modules have decides whether that is enough.**
- **Pull** at 40 A, **swing time** from the real weights, and **whether a hit folds it** and from what push.

They are notes, never faults. The swing time leaves out friction and the motor's own rotor, so the real one is slower.

## Sources

- 955: [CAD](https://cad.onshape.com/documents/a4675894b9f574bd65662966/w/f77ed39a467897f8aab8b1c4/e/aff3bf924ef1a339f530b949),
  [post](https://www.chiefdelphi.com/t/2026-955-cad-release/527112)
- 1768: [CAD](https://cad.onshape.com/documents/e69560710e95d0bc44da43f0/w/71df5c3fa572bfe86d193027/e/1a245beba64a947322a8cdd1),
  [release](https://www.chiefdelphi.com/t/team-1768-2026-cad-release/525192)
- 2056 2026: [drawings](https://2056.ca/wp-content/uploads/2026/10/OPR26-B-2056-Drawing-Package.pdf) p. 19 (roller), p. 20 (intake);
  [thread](https://www.chiefdelphi.com/t/team-2056-op-robotics-2026-technical-binder-release/525183) posts 15, 16. 2025: binder p. 7
- 254: [2025 binder](https://media.team254.com/2025/09/985607eb-2025-Tech-Binder-254.pdf) p. 13, [2026 binder](https://binder.team254.com/2026/)
- Rules: [golden rules](https://frcdesign-org.pages.dev/learning-course/stage2/2C/intake-golden-rules),
  [1678's 2022 intake](https://frcdesign-org.pages.dev/mechanism-examples/intake/linkage/1678_2022_intake/)
- [1156](https://www.chiefdelphi.com/t/1156-off-season-robot-cad-code-and-systemcore-experience/508834) post 4,
  [2079](https://www.chiefdelphi.com/t/frc-2079-alarm-robotics-2026-rebuilt-build-thread/509762) post 23,
  [7312](https://www.chiefdelphi.com/t/frc-7312-team-t3-2024-crescendo-oa-build-season-thread/448076) post 16,
  [1538](https://team1538.com/site/daisy-saurus/); 4414 and 6328 as in `../reference_robots/4414_2026.md` and `../build_guide/four_bar.md`

Not opened: 1156's CAD asks for a sign-in. 2056's 2026 binder (5.8 MB) wasn't needed.
