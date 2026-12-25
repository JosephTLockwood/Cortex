# Does one wheel roll out only the lowest coral, and does it land from there?

Settles: `exit_along`

## Build

One lane for four coral leaning 35 degrees, a spring finger at each place, one 1.5 in wheel under the lowest coral, and a branch at its real angle.

## Tries

Empty it 5 times with the wheel at each of three places (3, 4 and 5 in ahead of the coral's middle), the branch 8 in from the coral's nose when it is
let go. Then 20 coral at the best one, and 5 from 4 and from 6 in. Count the last coral of a lane, with nothing on top, apart.

## Result

Not tested yet.

The number goes into `estimates.yaml`, and the robot reads it from there. Put this under `estimates:` (the numbers here are made up):

```yaml
  coral_exit_wheel_place:
    {low: 3, likely: 4, high: 5, unit: in, tested: {date: 2027-01-12, tries: 20, card: prototypes/coral_lane.md}}
```

Then write `exit_along: estimates.yaml:estimates.coral_exit_wheel_place` in `hoarder.yaml`, and take `exit_along` out of its `ranges`.
