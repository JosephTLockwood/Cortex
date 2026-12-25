# How tight may the bend be before a ring slows down or jams?

Settles: `bend`, `feed_up`

## Build

The bend from the floor to the shooter: two side plates and a curved sheet, with the feed roller on slots. Make the sheet easy to swap.

## Tries

5 at each of three radii: 13, 15 and 18 in, at three roller heights each. Then 20 at the tightest one that never jammed.

## Result

Not tested yet.

The number goes into `estimates.yaml`, and the robots read it from there. Put this under `estimates:` (the numbers here are made up):

```yaml
  note_bend:
    {low: 13, likely: 14, high: 16, unit: in, tested: {date: 2027-01-12, tries: 20, card: prototypes/bend.md}}
```

Then write `bend: estimates.yaml:estimates.note_bend` in `straight_through.yaml`, and take `bend` out of its `ranges`. The next size works the same way.
