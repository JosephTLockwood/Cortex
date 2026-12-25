# Does the ring get into the amp by itself, and how high should it go in?

Settles: `amp_z`

## Build

The arm's tip only: two side plates, the shooter rollers and the rollers that hold the ring, clamped at the drawn angle. A box with the amp's
pocket: 24 in wide, 18 in high, 3 7/8 in deep, its bottom 26 in up.

## Tries

5 at each of four heights: 28, 30, 32 and 35 in. Then 20 at the best one, and 5 each at two other roller speeds. It counts when the ring
stays in. Write down where it hits when it doesn't.

## Result

Not tested yet.

Write the height that worked best, and the lowest and highest that still scored 9 out of 10. The number goes into `estimates.yaml`, and the robots read it from there. Put this under `estimates:` (the numbers here are made up):

```yaml
  note_amp_height:
    {low: 29, likely: 31, high: 33, unit: in, tested: {date: 2027-01-12, tries: 20, card: prototypes/amp_tip.md}}
```

Then write `z: estimates.yaml:estimates.note_amp_height` in the robots' `amp` position, and take `amp_z` out of their `ranges`.
