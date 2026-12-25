# How steep a ramp does a ring climb, over the bumper?

Settles: `tilt`, `foot_z`, `r1_z`

## Build

A bumper on a board, a ramp on a hinge in front of it, and one roller of 2 in wheels over the ramp, on three hole positions.

## Tries

5 at each of three slopes: 45, 52 and 58 degrees. Then 5 at each roller height (2.35, 2.5 and 2.85 in) and at two heights of the ramp's foot.
Then 20 at the best set, pushed at the speed the robot drives.

## Result

Not tested yet.

The number goes into `estimates.yaml`, and the robots read it from there. Put this under `estimates:` (the numbers here are made up):

```yaml
  note_ramp_angle:
    {low: 45, likely: 52, high: 56, unit: deg, tested: {date: 2027-01-12, tries: 20, card: prototypes/ramp_climb.md}}
```

Then write `tilt: estimates.yaml:estimates.note_ramp_angle` in `over_bumper.yaml`, and take `tilt` out of its `ranges`. The next size works the same way.
