# Try to break the rough robot

Between the picked rough robot and the real mechanism. It has been dialled in already ([dial_in.md](dial_in.md)). An hour here is cheaper than a second version: our first over-the-bumper intakes had
rollers that were too narrow, a front that bends in a hit and the wrong roller for a soft ball. All three showed in the rough drawing.

**It never says what the robot should look like.** Everything here is true for any robot, so a strange new idea gets the same
treatment as a familiar one. **Other teams' robots are not a yardstick here**: no "strong teams have 25 inches", no list taken from
a past robot. Comparing with them pulls every design toward theirs, and on a practice game it hands over the answers.

## Who does it

Not whoever drew it. Start a fresh helper or session with only: this page, the brief, the game pack, the rough robot's `.yaml`, its
pictures and its finished `dial` page (hand that over: the size table alone can take ten minutes to work out again). Where a part
is and how thick it is stands in the robot's `.py` file; look it up there. Its job is to find what breaks, not to improve the idea. It may not suggest another mechanism.

## The three questions

**1. Do real parts fit where it needs them?** Put each motor, gearbox, belt, shaft and bearing in as a plain box or cylinder of its
real size. What we have measured, in inches:

| Part | Room it takes |
|---|---|
| Kraken X44 | 1.73 across, 1.87 over its bump, 2.96 long, shaft 1.25 more |
| Kraken X60 | 2.37 across, 2.50 over its bump, 2.96 long, shaft 1.47 more |
| PlanetaryX gearbox | 2.5 x 2.0, 1.5 long and 0.75 more for each stage |
| Any other part | the maker's own drawing, or the tables in `cortex/concept/kit.py` and `cortex/concept/stock.py`. Never from memory |

Then: a plate is 1/4 thick, a #10 screw head sticks out 0.1, a nut 0.23, a shaft collar is 1 across and 1/4 thick. What sits on
both sides of every moving gap? Can a hand and a wrench get there?

**2. Does it do the job the game asks?** From the pack, with the page: every rule on size, reach and height, in every position and on
the way between. The piece at its biggest and smallest size, and from every side it can arrive: end-on, at a corner, two at once.
Does the roller suit it: soft wheels on a hard piece, a firm smooth tube on a soft one? For each thing it touches: what moves the
piece there, and where is it touched by nothing?

Then follow one piece all the way with sums, because the drawing only shows a perfect one:

- **How far off the middle, and how far askew, may it come in** before it hits an edge? Under 1/2 in is a finding.
- **What stops it** at the end, at the speed the rollers give it? How far would it coast?
- **What holds it** when no wheel turns, and in a hard stop?
- **What happens to the others** while this one is late, or when two come together?

**3. What carries the load?** Walk from the motor to what stops it, and from the front bumper to the frame. Name the 5 to 10 parts
the force goes through. For each: what hits it first, how thin is it, how far does it stick out from what holds it? A rough sum is
enough (`cortex/calc/strength.py`). So that everybody sums the same hit: the whole robot, battery and bumpers too, at 5 ft/s, stopped
in 2 in (a guess, nobody measured it): about 390 lb for 167 lb of robot. Under twice as strong as needed is a finding. A thin shaft across the very front is always one.

"What holds each number back?" is asked before the pick now, by the size table on the `dial` page. Look at that page for sizes without
a range: nobody asked it of those. "The rollers cover 17 of 26 inches: what stops them being wider?" No reason, or a weak one, is a
finding. So is a size that is only there because it was in the example we copied.

And for whatever moves: where does each motor's wire go, and what does it do on the way?

**When is "not drawn" a finding?** When the piece needs it to be stopped or held, when it needs room nobody left, or when it carries
one of the loads above. Bolts, bearings and wires in general aren't. What the brief already admits only counts with a new number.

## What comes out

One page, `games/<id>/briefs/<name>_check.md`. One line each, worst first; not more than ten:

| What breaks | How we know | Fix it now, prototype it, or live with it |
|---|---|---|
| <the rollers cover 17 of 26 in> | <measured in the drawing; the links stand inside the frame> | <now: move the links outward> |

- **Now**: a real part doesn't fit, a rule is broken, or a part that carries load is under twice as strong as needed.
- **Prototype**: nobody can know from a drawing. It goes on the idea's `PROTOTYPE` list, riskiest first.
- **Live with it**: say why. The lead decides these.

Nothing here rejects an idea. It says what to fix or find out before anyone draws bolts. Change the rough robot, check its moves
again, and only then start the real mechanism (`/cortex:detail`).
