# Does a coral come in end first off the carpet, and how far may the soft wheels press into it?

Settles: `foot_z`, `r1_x`, `r1_z`, `bite`, `soft`

## Build

One lane: two rails at 35 degrees over a bumper on a board, a roller under the coral at the rails' top, and a front roller of 2 in wheels on
an arm that can swing up about 3 in, with a light spring.

## Tries

5 at each of three roller heights (5.2, 5.3 and 5.4 in to its middle). Then 20 at the best one. Then 5 each with the coral 10, 20 and 30 degrees
askew, and 1 and 2 in off the lane's middle.

## Result

Not tested yet.

The number goes into `estimates.yaml`, and the robot reads it from there. Put this under `estimates:` (the numbers here are made up):

```yaml
  coral_front_roller_height:
    {low: 5.2, likely: 5.3, high: 5.4, unit: in, tested: {date: 2027-01-12, tries: 20, card: prototypes/coral_end_first.md}}
```

Then write `r1_z: estimates.yaml:estimates.coral_front_roller_height` in `hoarder.yaml`, and take `r1_z` out of its `ranges`.
