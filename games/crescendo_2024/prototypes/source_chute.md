# Where does a ring lie when it leaves the source's chute?

Settles: `source_z`

## Build

A copy of the source's opening and chute: 50 degrees steep, its bottom edge 36.75 in up. The tray's two side plates under it.

## Tries

10 rings slid down with nothing under it, filmed from the side. Then 20 into the tray, with the robot's place off by up to 2 in.

## Result

Not tested yet.

The height of the ring's middle as it leaves is the number. The number goes into `estimates.yaml`. Put this under `estimates:` (the numbers here are made up):

```yaml
  note_from_source:
    {low: 38.2, likely: 38.6, high: 39, unit: in, tested: {date: 2027-01-12, tries: 20, card: prototypes/source_chute.md}}
```

Then change the sketch to it, and mark it measured.
