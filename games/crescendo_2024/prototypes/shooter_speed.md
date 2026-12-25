# How fast does a ring leave the shooter?

Settles: `exit_speed`

## Build

Two pairs of rollers, 2.5 in across, on two plates, 2 in apart less the squeeze. One motor on each side. Nothing else: no arm, no intake.

## Tries

10 to find a good roller speed, then 20 at that one speed. Film each from the side at 120 pictures a second or more, with a tape measure in
view. The speed is how many inches the ring goes in one second just after it leaves. Note the slowest, the middle one and the fastest.

## Result

Not tested yet.

The number takes the place of `note_exit_speed` in `estimates.yaml`; the three robots that shoot then follow by themselves. The unit is `in`: inches in one second (the numbers here are made up):

```yaml
  note_exit_speed:
    {low: 430, likely: 455, high: 480, unit: in, tested: {date: 2027-01-12, tries: 20, card: prototypes/shooter_speed.md}}
```

The angles for each shot come out new. Print them with `python -m cortex.concept.side_view build`.
