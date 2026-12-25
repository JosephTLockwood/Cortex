# How low may the way in be, and how much should the first roller squeeze?

Settles: `lip_z`, `intake_z`

## Build

A piece of bumper at its real height, the intake roller on slots so that its height can change, and the first foot of the sloped floor plate.
Push it over carpet by hand.

## Tries

5 at each of four roller heights: 2.2, 2.5, 2.8 and 3.1 in to its middle. Then 5 at each of three plate heights: 3/8, 1/2 and 3/4 in. Then
20 at the best pair, half of them with the ring 6 in off to one side.

## Result

Not tested yet.

The number goes into `estimates.yaml`, and the robots read it from there. Put this under `estimates:` (the numbers here are made up):

```yaml
  note_floor_edge:
    {low: 0.45, likely: 0.5, high: 0.7, unit: in, tested: {date: 2027-01-12, tries: 20, card: prototypes/under_the_bumper.md}}
```

Then write `lip_z: estimates.yaml:estimates.note_floor_edge` in `low_arm.yaml` and `straight_through.yaml`, and take `lip_z` out of its `ranges`. The next size works the same way.
