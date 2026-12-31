---
name: "cad-viewer"
description: "Make a fast web viewer for a CAD design, with Onshape-style controls, moving joints, sections, measuring, version history, and notes and drawings right on the parts. Use whenever a robot or part should be shown, reviewed or shared, when 3D Builds is slow to open, when the user left notes in a viewer, and after every save of a design that has one."
---

# CAD viewer

The model is built in 3D Builds, and looked at here. The viewer opens fast, also on a phone, and never changes the design. It makes the loop short: **Claude builds, the user looks and draws on the parts, Claude reads that and fixes it, until it's right.**

Give every design one viewer page and refresh that same page. Always give the user the viewer's link first, and the 3D Builds link second.

## Make one

You need Node 18 or later, the folder with the design's `main.asm.txt`, and the 3D Builds command as one file. Its instructions have you make a `$cad` command. If that isn't one file, write a script that passes all its arguments on, and make it executable.

```
node tools/refresh.mjs --cad ./cad.sh --project robot/project --out robot/viewer
```

- It builds the design twice, the second time with each joint moved, to see what each joint carries. That takes seconds for a small design, and minutes for a full robot.
- Read what it prints: the number of joints and positions, and any part that is missing. If it stops, leave the old viewer as it was.
- It ends with the list of files to publish. It also keeps every version in `viewer-history/` beside the project folder. Keep that folder with the project.
- `--source` takes the link of the 3D Builds page, for the button that leads there.

**Then publish** the files that it lists as one artifact, titled "<Design> viewer", with the `history/` folder kept. It starts private, and sharing it is up to the user. Give it these capabilities, or notes, drawings and saved views won't work:

```json
{"db": {"rules": [{"path": "notes", "read": "interact", "write": "interact"}, {"path": "ink", "read": "interact", "write": "interact"}]}, "user": {"scopes": ["profile"]}, "comments": {}, "assets": {}, "dictation": {}}
```

**Without Claude artifacts:** the folder is a plain web page. Run `python3 -m http.server` in it, or put it on any web host. Everything works except notes, drawings and views saved online.

**From Onshape or other CAD:** export the assembly as STEP, add it to a 3D Builds project with `imports.add`, and make `main.asm.txt` with one line in the assembly: `use robot = assembly("robot.step")`. Parts, colors, sections and measuring work. Joints don't come along in a STEP file.

## Get more out of it

- **Subassemblies:** give each one its own `.asm` file, as in `robot-workflow`. Each can then be opened alone, and `#intake` at the end of the link opens that one.
- **Joints:** name them as a person would, with real limits. Clicking a part brings up its joint.
- **Positions:** each `pose` line in `main.asm.txt` becomes a button. Write one for every position that matters in a match.
- **Say what changed:** put `{"title": "...", "reason": "..."}` in `change.json` before a refresh. It shows at the top and in the history.
- **Game pieces, wires and motors:** comment lines add game balls to load and shoot, wires behind a button, parts that show only in some positions, and a motor simulation. See [LINES.md](LINES.md).
- Material `Polycarbonate` shows as see-through dark gray.

## After every save

Run the same command again, and publish the files that it lists to the same page. Remove the ones that it names for removal. Skip it for a save that changes no shape, place, color, joint or position. The open page updates itself and keeps the camera.

## The review, at the start of every round

The user right-clicks a part and picks **Draw on it** or **Add a note**. The Review button lists them, and **Send to Claude** sends them as a comment on the page.

1. Read the page's database, collection `notes`. The open ones have `done` false.
2. For each, read `text`, `part`, `at` (place in mm), `pose`, and `drawing`, which describes the lines in words. Look at the images in `pictures` too. In `talk` is what was said about it before, and the user's last words there count.
3. Fix them all in one round, everywhere the same fault occurs.
4. Save, and refresh the viewer. Only then answer each note, by merging in `{"done": true, "doneBy": "claude", "doneAt": "<time, ISO>", "answer": "<what changed, one sentence with numbers>"}`. The user then sees "Is it right?" and can say no.
5. If you can't do one, leave `done` false and put the reason in `answer`.

On a shared page, others may have written notes. Check with the user before a big change that someone else asked for.

## Going back

`node tools/history.mjs list --history robot/viewer-history` lists the versions. `restore --history ... --version <id> --to <empty folder>` writes the design's files of that version. Save them as the design, and refresh.

## Limits

- Keep a design under about 3.5 million triangles. The command prints the count. Threads, bent wires and bought parts weigh the most.
- Everyone who can open the page can see its earlier versions.
- Motor and ball simulations are estimates that were never checked against a real robot. Compare settings with them, and don't promise numbers.
- Don't edit the files in `tools/page` for one design. Put what only that design needs in `viewer-layer/` beside the project. See the end of [LINES.md](LINES.md).
