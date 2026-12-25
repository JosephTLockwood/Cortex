# How steep a ramp does a coral climb, over the bumper?

Settles: `tilt`, `foot_z`, `r1_z`

## Build

A bumper on a board, a ramp on a hinge in front of it, and two rollers of 2 in wheels along the ramp, on three hole positions.

## Tries

5 at each of three slopes: 38, 45 and 52 degrees. Then 5 at each roller height (5, 5.25 and 5.5 in) and at two heights of the ramp's foot.
Then 20 at the best set, half of them with the coral lying 20 degrees askew.

## Result

Not tested yet.

The number goes into `estimates.yaml`, and the robots read it from there. Put this under `estimates:` (the numbers here are made up):

```yaml
  coral_ramp_angle:
    {low: 40, likely: 45, high: 50, unit: deg, tested: {date: 2027-01-12, tries: 20, card: prototypes/ramp_climb.md}}
```

Then write `tilt: estimates.yaml:estimates.coral_ramp_angle` in `over_bumper.yaml`, and take `tilt` out of its `ranges`. The next size works the same way.
