# From how far, and at what angle, does a coral stay on a branch?

Settles: `stand_off`, `l4_tilt`, `l4_over`

## Build

Two rollers on two plates that hold one coral, on a stand whose height and angle can change. One slanted branch and one upright one, of 1 1/4 in
pipe, at their real angles.

## Tries

Slanted branch: 5 at each of four distances, 1.5, 3, 5 and 8 in from the coral's nose to the tip. Upright branch: 5 at each of three angles
(65, 75 and 85 degrees below level), from 1 and from 3 in over the tip. Then 20 at the best of each.

## Result

Not tested yet.

Write the furthest distance that still scored 9 out of 10 as `high`. The number goes into `estimates.yaml`, and the robots read it from there. Put this under `estimates:` (the numbers here are made up):

```yaml
  coral_stand_off:
    {low: 2.7, likely: 4, high: 5.5, unit: in, tested: {date: 2027-01-12, tries: 20, card: prototypes/let_go.md}}
```

Then write `stand_off: estimates.yaml:estimates.coral_stand_off` in `lift_arm.yaml`, and take `stand_off` out of its `ranges`. The next size works the same way.
