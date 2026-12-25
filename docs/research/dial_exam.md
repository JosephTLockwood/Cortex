# The exam: `dial` on robots it wasn't built with

Step 10 of [plan.md](../plan.md), 2026-12-25. The question: does the new flow work on a robot nobody tuned it for, and does a hit slip
past the page? Sizes are from the drawings; weights, friction and speeds are guesses.

## In short

- **No hit slipped past the page.** Three practice robots and one new idea were drawn again from nothing, and SolidCraft looked at every
  position and every move. It found nothing the page hadn't told.
- **The new idea worked, as a rough robot.** A helper that read only the pages drew a robot for 12 coral and dialled it in, in about
  2 hours. It meets 3 of its 4 goals, and the page says what stops the fourth.
- **A second helper then found ten things that break**, most of them about the coral itself. `dial` can't see those: it checks a piece that
  arrives perfectly. The pages now ask about it.
- **The exam found faults in our tools, one of them made while fixing another.** All are fixed or written down below.

## Three robots we had

| Robot | As drawn | Better sizes, checked in SolidCraft |
|---|---|---|
| `turntable` (2024) | meets 0 of 3 goals, clear | meet 2 of 3 |
| `lift_shooter` (2025) | meets 0 of 2, clear | meet 1 of 2: 53.6 in of lift |
| `slide` (2026) | meets 0 of 2; its drive shaft is in the ball's way, and the page says so | clear the shaft, still 0 of 2 |

## The new one: twelve coral on a lift

The lead's idea: the 2025 game with its limit of one coral lifted. Files: `cortex/concept/hoarder.py`, `games/reefscape_2025/hoarder.yaml`.

Coral comes off the floor end first, over the front bumper, into three lanes of four that lean 35 degrees nose down on a lift. A wheel for
each lane rolls out one at a time. It reaches L2 and L3. It gives up L4 (about 81 in of lift needed, two stages give about 60) and L1 (the
folded intake is in the way). The human player station wasn't drawn.

| Goal | Result | Good enough |
|---|---|---|
| Coral held | 12 | 4 |
| Lift for L3 | 53.5 in | 58 in |
| Coasting into place | 1.38 in | 1.5 in |
| Coral's nose to the branch when the wheel lets go | **7.19 in, not met** | 6 in |

Drawn again from nothing with the repaired tools: no hit in 8 positions and 12 moves; the smallest gap in a move is 0.26 in.
`dial` was run on it again too, with `--minutes 40` beside the tests: 23 minutes, nothing wrong, 3 of 4 goals met. 20 of those minutes went
into the size table, which left the search 3; it found no better set and said that it ran out of time. In the helper's longer search the
best was 7.04 in instead of 7.19.

### What the second helper found

It had [rough_check.md](../rough_check.md), the brief, the pack and the pictures. The numbers marked * were worked out a second time.

| What breaks | Number |
|---|---|
| A coral a little off its lane's middle hits the ramp's rail ends | 0.06 in of room* |
| Nothing stops a coral at the back, and it comes in fast | at the planned 15 ft/s it coasts about 51 in*, not 1.4 |
| Nothing drawn holds the upper nine coral in; they slide by themselves | slope 0.70*, friction 0.2 to 0.45 |
| Probably too heavy | 95 / 124 / 165 lb, limit 115 |
| The ramp's rails and the front roller's shaft bend in a hit | they bend at about 345 and 204 lb; the hit is about 390 |
| Three coral have to come in together | one roller and one lift for all lanes |
| The coral may drop below the branch | falls 2.3 in at 5 ft/s, 1.2 in at 7 ft/s*; there is 1.17 in of room |
| Folded, the front roller can swing into the magazine | 11.5 degrees is enough |
| It tips easily with the lift up | at about 0.4 g |

None of this was put right: it is a practice robot. It is kept as the example of a robot that holds many pieces.

## Faults of the tools, and what became of them

| Fault | Now |
|---|---|
| A part that starts folded more than 90 degrees was drawn half a turn round, while the build said "0.00000 apart" | Fixed, with a test. None of the ten practice robots had it |
| That fix made the fast 2D check leave out every hinge. It said "not read", never "clear", but its table and search were worth little | Fixed. The tests only read old drawings, so none noticed; a new one reads every rough robot as it is drawn today |
| What is left of a squeezed piece was put in the wrong place if the first position wasn't the robot as drawn: false hits, or missed ones | Fixed, with a test |
| 12 coral were told as 0.47 | Fixed, with a test |
| The search ran 25 minutes whatever `--minutes` said | It stops in time and the page says so |
| SolidCraft waited while the idea was read, minutes for a robot with 60 bodies | They start together; a slow part says what it is doing |
| The page said nothing of small steps that meet one more goal | Fixed |
| The moves check was silent for 24 minutes and looked dead | It says how far it is |
| No page said how to draw many pieces, a field that is only there at some positions, or grip | Written, at the top of `side_view.py` and in [dial_in.md](../dial_in.md) |
| `rough_check.md` gave no hit to sum with, and didn't ask what stops or holds a piece | Written |
| `choosing.md` put past robots in front of whoever read it top to bottom | A page of its own, only when asked |

## Still open

- **`dial` doesn't ask how far off the middle a piece may come in.** It is a question on the pages now, not a check.
- A robot full of game pieces is slow: about 25 minutes for its moves on a busy computer, and ten to twenty for its size table.
- Wheels that grip a piece count on moves only. In a position the piece has to be drawn just touching them.
- The 2D check reads round things that lie forward a little too big. It can say "hit" where SolidCraft doesn't.
- L1 isn't in the 2025 field file.
- Not tried: a climb, and two kinds of piece at once (the lead's second and third idea).
