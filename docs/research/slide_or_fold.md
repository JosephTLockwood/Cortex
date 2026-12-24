# Over the bumper: fold or slide? (2026-12-23)

The same 2026 fuel intake two ways: the folding 4-bar we have built for real (version 2), and one on two sloped rails, drawn rough.
Same rollers in the same place, same front bar, width and motor, so only the way in and out differs.

**In short: the motor doesn't care, the rest of the robot does.** Keep the fold as our ready-made one. Take the slide when the robot
carries many pieces and the hopper should grow with the intake, or when the intake has to move under something low.

![The slide, out and in](slide_intake.png)

| | Fold (built for real) | Slide (rough) |
|---|---|---|
| Out or in, best case, one X44 at 40 A | 0.29 s | 0.31 s (9:1, 1 in pinion) |
| Push on the front that moves it back | about 121 lb | about 101 lb |
| Moving weight | 12.3 lb | about 12 lb (GUESS for the racks) |
| **Highest on the way** | **23.0 in** | **20.1 in** |
| **Middle of the robot it takes when in**, back from the front rail | **16 in** | **10.5 in** |
| Along the sides | the towers: 15 of the frame's 26 in | the rails: 22.5 of the frame's 26 in |
| What moves | 8 pivots, 2 chains | 4 sliding blocks, 2 racks |
| Hit on one front corner | the cross tube and links twist | the drawer sticks: 40 to 75 % of the push goes into rubbing |
| Hopper | needs soft walls | its walls can ride along, so it grows by about 12 in |

Time and push are a tie: with the same motor, faster always means easier to push back.

- **23.0 in is over the 2026 trench (22.25 in).** The fold can be under it folded (20.0 in) or down, but can't swing there. The slide can.
- **The rails need a slope of 23 degrees or more** here, or the roller doesn't clear the bumper's top corner. That is why their back
  ends come up to 20 in.
- **The drawer that sticks**: share lost = 2 x rubbing x how far to one side / how far apart the blocks are (`cortex/calc/intake.py`,
  `sticks`). Our blocks are 8.6 in apart and a corner is 11 in to the side. From a rubbing of 0.39 it locks. So: a rack on both sides
  joined by one shaft, blocks as far apart as the rail allows, bearings or slippery plastic, never bare aluminium on aluminium.

## Who ran which

2026: slides on [254](https://binder.team254.com/2026/), [4414](https://2026.team4414.com/print) (its hopper grows with it) and
[2056](https://2056.ca/wp-content/uploads/2026/10/OPR26-B-2056-Drawing-Package.pdf); folds on 1768, 955 and 6328. In 2025, with one
piece at a time, 254 folded. The same team changed when the game asked for a big hopper. More on each: `intake_comparison.md`.

## Before building a slide for real

Not drawn: rail stock, blocks, racks, the motor's gearbox, wires that follow the slide, and strength when it hangs 12 in out. All three
slides above run on racks. Ask first whether the game needs it: a real one is a new mechanism, the fold is ready.

Files: `cortex/concept/slide_intake.py`, `games/rebuilt_2026/slide.yaml`. Slide and sketch agree in five positions, nothing overlaps.
