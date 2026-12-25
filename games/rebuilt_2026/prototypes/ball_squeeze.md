# How much should the first roller squeeze a ball against the bumper?

Settles: `r1_x`, `r1_z`

## Build

A bumper at its real height, and the two rollers on a plate with three hole positions for the first one. No links: clamp the plate.

## Tries

10 at each hole position, one ball at a time, then 20 at the best one with three balls side by side. It counts when the ball gets over the bumper
without stopping.

## Result

Not tested yet.

The number goes into `estimates.yaml`, and the robots read it from there. Put this under `estimates:` (the numbers here are made up):

```yaml
  fuel_roller_out:
    {low: 22.1, likely: 22.4, high: 22.7, unit: in, tested: {date: 2027-01-12, tries: 20, card: prototypes/ball_squeeze.md}}
```

Then write `r1_x: estimates.yaml:estimates.fuel_roller_out` in `over_bumper.yaml` and `slide.yaml`, and take `r1_x` out of its `ranges`. The next size works the same way.
