# Extra lines for the viewer

3D Builds skips these lines, because they are comments. Write them in `main.asm.txt`, or in the assembly whose names they use. Points are in the design's own axes, in mm. After a refresh, check that the output names what you wrote.

| To get | Write |
|---|---|
| An elevator stage that is picked up later | `// viewer: stage_lift follows lift from 686` and, if it goes twice as fast, `, ratio 2` |
| Parts that show only in some positions, such as field parts | `// viewer: show reef, arm.game_piece only in score_low, score_high` |
| Wires that are off until switched on | `// viewer: off wiring, arm.wiring as Wires` |
| A cable that bends with a joint | `// viewer: loop wiring.arm_loop from carriage [60, -250, 560] out [0, 0, -1] to arm [60, -120, 600] out [0, 1, 0], length 420, wires #c8202a 3.9, #17181a 3.9` |
| An energy chain | `// viewer: chain wiring.lift_chain from tower [230, -60, 900] out [0, 0, -1] to carriage [230, -136, 300] out [0, 0, -1], radius 38, size 25 x 18, length 1100` |

For wires that are also off in the 3D model, use `param show_wires: count = 0 in 0..1` and `copies: show_wires`. The viewer switches them on for itself.

## Game balls

Don't model loose balls. The viewer draws them, fills the robot and shoots them.

```
// viewer: ball Fuel, size 150, color #f2c418, weight 215
// viewer: load in intake_down from [-303, -150, 110] to [303, 640, 556]
// viewer: take in along [1000, 76], [640, 76], [530, 86], [478, 200], [440, 262] at 1100, turning intake.suck 2400, hopper.convey -1200
// viewer: shoot along [5, 232], [-35, 212], [-74, 196.5], [-172.6, 360], [-207.6, 538.2] at 8000, turning shooter.shoot -2400, kicker.feed 2000, then intake.swing to 125
```

- `load`: the position to load in, and a box round the space that holds the balls.
- `take in` and `shoot`: the middle of a ball along its way. Two numbers are [y, z], three are [x, y, z]. `at` is its speed in mm a second.
- `turning`: joints that spin, in degrees a second. The sign matters, because rollers carry the balls by friction.
- `then`: the joint that pushes the last balls in. Leave it out if there is none.

## Motors

These bring up the Simulation panel: how long the robot takes to empty, balls a second, how far the shooter slows down, and sliders for speed and gearing.

```
// viewer: motor Drum, 4 x Kraken X60, driving shooter.shoot by 24:48, at 57
// viewer: motor Kicker, 2 x Kraken X44, driving kicker.feed by 18:36, at 55, from 0.1
// viewer: roller Drum, size 104, on shooter.shoot, throws
// viewer: roller Kicker wheels, size 57.15, on kicker.feed, feeds
```

- `by` is teeth of each pair, driver:driven. `at` is percent of free speed. `from` is seconds after the shot starts.
- Known motors: Kraken X60 and Kraken X44, with figures from WCP. Add others to `MOTOR` in `tools/page/viewer.js`, with their source.

## One long parts list

If a design has no subassembly files, sort its parts in `viewer-groups.json` beside the project folder:

```json
{ "chassis": { "title": "Chassis" },
  "chassis.steering": { "title": "Steering", "parts": ["steering_box", "tie_rod*"] } }
```

`*` stands for any letters. Parts that no line names, such as screws, go with the part they touch.

## A panel of your own

Put a `.js` file in `viewer-layer/` beside the project folder. The viewer loads it after the model:

```js
export default function belt(cad) {
  const panel = cad.panel('Conveyor', { icon: 'motion' }); let stop = null, speed = 5;
  panel.body.append(
    cad.slider('Belt speed', { min: 0, max: 15, value: speed, say: (v) => `${v.toFixed(1)} ft/s` }, (v) => { speed = v; }),
    cad.button('Run', () => { stop?.(); stop = cad.run((dt, t) => { cad.move({ 'intake.belt': t * speed * 40 }); return t < 5; }); }));
}
```

`tools/layers/stress.js` is a bigger example. The viewer adds it by itself when the design has solved stress tests, and shows the stress as colors on the part. Use only what `cad` offers, and never the insides of the page.
