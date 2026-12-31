---
name: "robot-sketch"
description: "Make a to-scale, interactive 2D sketch of an FRC robot: side, front and top view, mechanisms that move through their travel, real field pieces, positions, shot curve, overlaps and limits. Use before any 3D, when a layout should be tried out or changed, when someone wants to recreate or change the 2025 or 2026 example sketch, and to answer notes left on a sketch."
---

# Robot sketch

One page that holds the 2D sketch of any robot. The user drags the arm, elevator, intake or climber through its travel, steps through the positions, types a new size on the drawing, and says or draws what should change. Everything is at real size, so the sketch settles pivots, lengths and packaging before anything is made in 3D.

| Folder | What it is |
|---|---|
| `page/` | The page. Plain files, nothing to build |
| `sketches/` | Two finished robots: `dumper-2026` and `reefscape-2025`. The `.json` is the sketch, the `.md` lists every step and number to draw it again |
| `tools/sketch.cjs` | Makes, changes and checks a sketch. Node 18 or later, no packages |
| `DATA.md` | Every field of a sketch, and the edits |

## Make a sketch

1. **Start.** `node tools/sketch.cjs new robot/my-robot.json --name "Cargo robot" --length 27 --width 27` gives a swerve frame with bumpers. Set `robot` to this season's limits, and `src` to where they come from.
2. **Pivots first.** One group for each mechanism, with its joint: where it turns or slides, and from where to where. Then one position for each thing the robot does in a match, with a value for each joint.
3. **Then what touches the game piece:** rollers, wheels, the arm, the release angle. Then the outlines round them: plates, hopper, tubes.
4. **The game around it.** The game piece at real size, each field piece in the positions that use it, and the way the piece takes through the robot. For a shooter, the shot with its goal.
5. **Detail last.** Mark motors, brackets and electronics `fine: true`.
6. **Check.** `node tools/sketch.cjs check robot/my-robot.json`. Go on until it prints no FIX line. Then look at a picture of every position: does each part look like what it is, and does the piece get through?

Write the edits as a list in a file and apply them with `node tools/sketch.cjs edit robot/my-robot.json steps.json`. That checks each one, and the file stays readable. `DATA.md` has examples.

**Keep it simple.** A sketch shows the frame, wheels, bumpers, rollers, plate outlines, the game piece and 3 to 5 sizes. Straight things straight, curves as real arcs. The front and top views carry the same parts as the side view. A ball is round in every view.

## Show it

**With Claude artifacts:** publish everything in `page/` as one artifact, titled "FRC sketch tool", with `index.html` as its first page. One page holds all of the user's sketches, so look for an existing one first. Give it these capabilities, or nothing is saved and nobody can ask Claude on the page:

```json
{"db": {"rules": [{"path": "sketches", "read": "view", "write": "interact"}]}, "sample": {}, "comments": {}, "dictation": {}, "user": {}}
```

Then write each sketch into the page's database as the document `sketches/<id>`, and give the user the link with `#<id>` at the end. An id is lower case letters, digits and hyphens. The page starts private, and sharing it is up to the user.

**Without them:** `node tools/sketch.cjs page my-sketch robot/my-robot.json` makes a folder. Open its `index.html` in any browser. Changes stay in that browser, and the menu at the top left saves a sketch as a file and opens one. Asking Claude on the page doesn't work there.

**Then stop and let the user review it.** Nothing is built in 3D before they say yes. After that, take pivots, lengths and positions from the sketch as exact. "Copy numbers for 3D" in the menu gives them in mm.

## Recreate one of the examples, or your own robot

- **To use an example as it is:** `node tools/sketch.cjs page examples sketches/dumper-2026.json sketches/reefscape-2025.json`, or write the two files into the page's database.
- **To draw one yourself:** follow `sketches/dumper-2026.md` or `sketches/reefscape-2025.md` from step 1. The order is the one to use for any robot. The 2026 robot is the easier one: two joints and a shooter. The 2025 robot has an elevator, an arm, an intake whose parts follow each other, and a climber that hangs on a cage.
- **To change one:** duplicate it in the menu, or copy the `.json`, and change what differs. Frame size, bumpers and limits are in one place, and the wheels and modules follow.
- **To sketch a robot that exists:** measure the frame and bumpers, then each pivot (forward from the middle of the frame, up from the carpet), then from each pivot to the roller or wheel it carries, then the ends of its travel. Ten good numbers are enough for a first version. From CAD, read the same points off a side view.
- **To pass one on:** `node tools/sketch.cjs recipe robot/my-robot.json robot/my-robot.md` writes the same kind of guide for any sketch.

## Change one that is open

The user changes the sketch on the page, so **read the document right before you write it**, and keep what they changed. Change the copy with `sketch.cjs edit`, check it, and write the whole document back. If the database takes a version, pass the one you read. An open page takes the change over and marks what moved.

**Notes:** the user points or draws, writes what they want, and presses Send to Claude. They are in `notes` of the sketch. For each one that isn't `done`: look at `at`, `part`, `pos` and `ink`, make the change, then set `done: true` and `answer`, one or two plain sentences with the numbers. Never set `ok`, since that is the user's "Looks good".

## A new season

Add the field pieces to `page/field.js` at their real size from the manual's drawings, and the game piece to the list in `page/library.js`. Put the new limits in `STARTER` there.

After any change in `page/`, run `NODE_PATH=$(npm root -g) node tools/test.cjs`. It needs Playwright, and uses the page as a person would.

## Limits

- Swerve modules are outlines. The Thrifty Narrow's height is a guess.
- Overlaps are found from outlines in three views. An L-shaped hollow counts as full where the outline is.
- The shot counts gravity and air drag, not spin, a wheel that slows down, or aiming sideways. Wheel speeds are estimates: set the first number until it matches a real shot.
- "Check every move" moves all joints evenly at once, which a real robot may not do.
- The 2025 and 2026 limits and field sizes were read from summaries of the manuals. Check them before you rely on them.
