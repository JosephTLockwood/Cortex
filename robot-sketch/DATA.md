# What a sketch is made of

A sketch is one JSON file. Inches and degrees. X is forward from the middle of the frame, Y to its left, Z up from the carpet. Side view = X and Z, with the front to the right. Front view = Y and Z. Top view = X and Y.

3D Builds has X to the right and Y forward, in mm: `x = -Y * 25.4`, `y = X * 25.4`, `z = Z * 25.4`.

## Edits

`sketch.cjs edit` takes a list. The four kinds:

```json
[
  {"op": "set", "at": "robot/height", "to": 48},
  {"op": "set", "at": "groups/intake", "to": {"n": "Intake", "o": 1, "j": {"t": "pivot", "pl": "side", "u": 11, "v": 9, "min": 0, "max": 110}}},
  {"op": "set", "at": "positions/down", "to": {"n": "Intake down", "o": 2, "v": {"intake": 0}, "say": "The roller pulls the ball over the bumper."}},
  {"op": "set", "at": "positions/start/v", "to": {"intake": 110}},
  {"op": "set", "at": "parts/roller", "to": {"n": "Intake roller", "k": "roller", "s": "circle", "g": "intake", "pl": "side", "u": 22, "v": 8, "d": 2, "w0": -12, "w1": 12, "trace": true}},
  {"op": "set", "at": "parts/arm", "to": {"n": "Pivot to roller", "k": "guide", "s": "bar", "g": "intake", "pl": "side", "u": 11, "v": 9, "u2": 22, "v2": 8, "t": 0.1, "w0": -0.5, "w1": 0.5, "tie1": "@intake", "tie2": "roller"}},
  {"op": "set", "at": "dims/pivot_up", "to": {"n": "Pivot off the carpet", "a": ["#floor"], "b": ["@intake"], "ax": "v", "view": "side", "off": 6}},
  {"op": "move", "parts": ["roller"], "by": [1, 0, 0.5]},
  {"op": "dim", "id": "pivot_up", "to": 9.5},
  {"op": "delete", "at": "parts/pdh"}
]
```

`move` shifts things as they stand in the start position, by X, Y, Z. `dim` types a new size into a dimension, and what it points at moves. The page drops what it doesn't understand, and `check` names it.

## Fields

**`robot`**: `l`, `w` frame. `bt` bumper thickness, `bz` from and to height. `rz` underside of the rails. `swerve` mk5n, thrifty or none. `per`, `start`, `height`, `reach`, `weight` limits, 0 for none. `src` where the limits come from. Rails, modules, wheels and bumpers follow from these, with ids that start with `#`.

**`groups/<id>`**, the mechanisms: `n` name, `o` order, `up` the group that carries it, `j` its joint: `t` pivot or slide, `pl` the view it is seen face on in, `u`, `v` where it is, `a` direction of a slide, `min`, `max`, and `with` and `x` to follow another joint. The numbers of a part in a group are for joint value 0.
A drag on the still half of a mechanism moves the moving half when their names start with the same word: "Elevator, fixed stage" and "Elevator, moving stage".

**`parts/<id>`**: `n` name, `k` kind, `s` shape, `g` its group ("" is the frame), `pl` the view it is drawn in, `w0` and `w1` from and to across that view, `mir` one on each side. By shape:

| Shape | Fields |
|---|---|
| `circle` | `u`, `v` middle, `d`. `ball: true` for a ball. `star` for a star roller with that many stars |
| `box` | `u`, `v` middle, `a`, `b` size, `r` turned |
| `bar` | `u`, `v` to `u2`, `v2`, `t` thickness. `tie1`, `tie2` tie an end to a circle or `"@group"` |
| `poly` | `pts` outline, `rd` or `rs` corner radii |
| `path` | `pts`, `t` thickness, `rd` bend radius: ramps and guides |
| `plate` | `of` circles or `"@group"`, `m` margin: circles joined by tangent lines |
| `belt` | `of` two circles, `t1`, `t2` teeth |
| `element` | `e` a field piece: hub, trench, bump, tower, depot, outpost (2026), reef, net, processor, cage (2025). `u` the side that faces the robot, `flip` puts it behind the robot |
| `flow` | `pts` the way of the game piece, `rd`, `d`, `count`, `every` seconds, `speed` for show. `from` a held piece, `a` length of a tube, `then` the shot it goes on into |
| `shot` | `of` the roller it wraps round, the last roller it touches, and others that turn along. `d` ball. `goal`, `rpm`, `top`, `pct`, `wt`, `pose` as below |

Optional: `c` color, `lb` weight, `in` the positions that show it, `lock`, `hide`, `fine` hidden until Detail is pressed, `trace` shows the way its middle takes.

Kinds: frame, plate, poly (see-through), printed, roller, shaft, motor, elec, belt, piece, field, guide (a helper that nothing overlaps), space (room to keep free).

**A shot's** `goal` has `n`, `gap` bumper to goal, `up` height of its near edge, `open` the opening, `tilt` 0 when it faces up and 90 when it faces the robot, `deep`, and `room` from the goal to the alliance wall. `rpm` is the wheel speed: leave it out, and it follows the distance. `top` is the fastest the wheel turns, `pct` how much of the wheel's surface speed the ball gets (90 unless you know better), `wt` the ball's pounds, `pose` the position it shoots in.

**A field piece** goes on a slide group of its own, such as "Reef, distance" at `u` 0. Then every position has its own distance, and the user can drag it.

**`positions/<id>`**: `n`, `o`, `v` a value for each joint, `start: true` on one, `set` a heading, `say` one or two sentences on what happens, `hang: true` when the robot hangs.

**`dims/<id>`**: `a` and `b` the ends, `ax` h, v or d, `view`, `off` how far away the line stands, `in`. An end is `["part", "c"]` with c, l, r, t, b, p1 or p2, or `["@group"]`, or one of `["#floor"]`, `["#front"]`, `["#rear"]`, `["#left"]`, `["#right"]`, `["#mid"]`, `["#bfront"]`, `["#brear"]`. `lock` with `to` keeps the size.

**`ok`**: pairs that are meant to touch, such as `"@arm|@carriage"`, in alphabetical order.

**`hang`**: climbing on a cage. `g` the joint that turns it, `eye`, `corner`, `mid` in the front view at joint value 0, `x`, `cg`, `lb`, `cage`, `anchor`. See `reefscape-2025.json`.

## Files of the page

Plain scripts, loaded in this order: `model.js` data and geometry, `field.js` field pieces and hanging, `library.js` the Add menu and the starter, `flight.js` the shot, `draw.js` the drawing, `hands.js` pointer and keyboard, `panel.js` panel and menus, `shot.js` the Shot view, `act.js` Play and what dragging a game piece does, `app.js` undo, saving and Claude. The first four also run in Node.
