# From a rough robot to a real Onshape design (roadmap S6)

Only dimensions cross over. The result is a Part Studio with Onshape's own variables and ordinary sketches, which a
person opens and edits as if they had drawn them. No SolidCraft shape, no Cortex Library, no custom feature.
Practice example: the 2024 low arm, `tools/low_arm_layout.js`, from `games/crescendo_2024/low_arm_dimensions.md`.

## Steps

1. **Have the dimension list**: name, value, and where each comes from (game, measured, guess, team or choice, worked out).
2. **Copy `tools/low_arm_layout.js`** for the new robot and change three things: the variables `V`, the lines in `side`
   and `top`, and the words in `notes`. Worked-out values are formulas of the others (`#hinge_x`). Each description starts
   with its source.
3. **Try it without Onshape**: `node --check` the file. A formula that names a missing variable is refused when it loads.
4. `uv run python tools/fs_serve.py`, then open the `work_document` in Chrome, signed in. In the page:

   ```js
   for (const f of ['onshape_rest', 'onshape_layout', 'low_arm_layout']) (0, eval)((await (await fetch('http://127.0.0.1:8765/' + f + '.js')).text()).replace(/^export default.*$/m, ''));
   cx.work = '<document id>';
   const [ps] = await cx.studio('PARTSTUDIO', '<new name>');      // check first that the name isn't taken
   const L = cx.layout(ps.id, lowArm.V);
   await L.variables();                                            // [] when all are fine
   [await lowArm.top(L).add(), await lowArm.side(L).add(), await lowArm.notes(L).add()];   // each should end in OK
   ```

5. **Check it**: `await L.read('Side layout')` gives every end and centre in inches. Compare with values worked out
   separately. Change a few variables (`await L.set('hinge_x', '-7 in')`), compare again, put them back. Open each sketch once:
   black is fixed, blue is loose, and a red mark on the sketch in the list means something in it is loose.

`add()` on a sketch that exists replaces it, **and with it anything a person changed in it**. Once people work in the
studio, change variables and sketches in Onshape, not from the file.

## Traps

- **A sketch dimension has no sign.** A value that changes from minus to plus puts its line on the wrong side, and Onshape says
  OK. So places that may cross the robot's middle are measured from the back of the frame (`fromBack`). `ring_off` still
  has this: it must stay negative (its description says so).
- A constraint written wrongly gives only "WARNING" for the whole sketch. Leave out one kind at a time to find it.
- **Onshape limits how often a page may read or change features**, about a day at a time. After a few hundred calls it answered 429
  "Too many requests, retry after 85,725 s" (24 hours); the normal window kept working, and so did one other kind of
  call. So: get the file right in `node` first, add everything once, test with few changes, and finish by hand. Don't look for a way round it.
  One robot costs about 80 calls. If a test change is cut off, put the value back in Onshape's own dialog.
- Dimension numbers pile up over the robot when a sketch is opened zoomed out: select both bumpers, right-click, "Zoom to selection".
- Speeds are plain numbers (inches per second): Onshape's variables have no seconds here.

## How long the first one took (2026-12-23)

About 20 minutes in Onshape and the files, before the write-up; most of it writing the two files and finding how Onshape wants an angle and a midpoint written. The variables
took 17 s to add (71, one call each), a sketch a few seconds. Slow: finding the bad constraint, and the wait after too many
requests. The next robot should mostly need its own lists and lines.
