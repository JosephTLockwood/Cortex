# Playbook: driving Onshape through the browser

Claude reads and types in the page, and may call Onshape's REST API from it with the page's sign-in (free; Rules). FeatureScript is source: keep each feature in
`featurescript/*.fs` and push it from there. Read `docs/capabilities.md` first (which tool does each job; don't
hand-mate a job it gives a tool for) and `docs/kickoff.md` for where the work sits in the season. Every surprise
becomes a case in `featurescript/test_bench.fs`.

## Before starting

- Chrome must be **visible**, not behind another window: a hidden window makes every screenshot time out (JS still
  runs). FRCShaper runs only in the user's Chrome, so assembly work goes through Claude in Chrome.
- `uv run python tools/fs_serve.py` running (serves `featurescript/`, `featurescript/archetypes/`,
  `featurescript/concepts/` and `tools/` by **bare name**; a wrong name returns "Not Found", which the editor will
  happily take as source).
- Stop `fs_serve` at the end by its own task or process id, never by matching "fs_serve" on the command line: other
  sessions run their own.
- Close the FeatureScript notices panel (and the Versions panel) before a screenshot **or a click by coordinate**:
  they stay open after `cx.run` and shift the layout.
- `cx.run` can answer "Failed to fetch" once with `fs_serve` up: run it again. It never adds a second copy of a
  feature (C1F, C3): it waits for the studio's whole feature list (the header's `Features (n)` with n > 0 and n rows
  drawn, read the same twice: a heavy studio shows `Parts (n)` first), reads a feature already there,
  and adds nothing, saying why, when the list hasn't loaded, when it holds two copies, or when a studio it didn't just
  make has parts but no row of the feature (then use a new Part Studio).
- Turn off connectors the session won't use: they cost tokens on every call.
- Cost is tool calls x context: read results as text, one page script per step, screenshots only for 3D picks.

## Setup (once per session)

1. Viewport 1400 x 900 (`resize_window`); the app clears it at the end of each turn, so set it again.
2. Open tabs by element URL (`/documents/<did>/w/<wid>/e/<eid>`), never by clicking tabs: the Feature Studio (the
   code) and the Part Studio (the result, which regenerates when the Feature Studio commits).
3. Open the **FeatureScript notices** panel once (`await cx.openNotices()` after step 4, or the `{ }` icon in the top
   bar). It stays open; `cx.notices()` reads it, and returns nothing while it's closed.
4. Load the helper: fetch `tools/onshape_page.js` (`fs_serve` serves every file by its bare name:
   `http://127.0.0.1:8765/onshape_page.js`, `cx.push('archetypes.fs', ...)`), strip its last line (`.replace(/^export default.*$/m, '')`),
   `(0, eval)` it (Onshape's CSP blocks `import()` from localhost), set `cx.k = <screenshot frame width> /
   innerWidth`.

## One round over REST (R1, 2026-12-21: the default)

Load `tools/onshape_rest.js` after the page helper, the same way, and set `cx.work = '<document id>'` from
`work_document` (every write outside it is refused). Two calls, no clicks, no real ctrl+s:

1. `await cx.pushRest('<file>.fs', '<Feature Studio name>')`: makes the studio if missing, writes the file and
   commits it (one POST), and lists the features it exports: `... | 3 features: Cortex concept, ...`; `0 features`
   is a compile error (open the studio to read it). Like a page commit, it moves the same-document imports of it.
2. `await cx.runRest('<function name>', '<Part Studio name>', { from: '<feature studio id>', params: { width: '24 in',
   pose: 'STOW' } })`: makes the Part Studio if missing, adds the feature with every input at its default except
   `params` (a feature already there is read, never a second copy), and returns `Parts (n) | CX n: OK .. | OK` from
   the `cxLines` variable (`cxSay`, library L1.9 on), posted to `fs_serve`. Note the **function name**
   (`cxJointBench`), not the menu label.

Then `await cx.setParams(studio, feature, { id: value })` changes inputs and rebuilds (a wrong id is refused with the
list), `cx.cxLines(studio)` gives every line, `cx.evalFs('function(context is Context, queries) { ... }', studio)`
runs a FeatureScript lambda at the end of the studio (`{ console, result, errors }`; std only, not our library), and
`cx.features`, `cx.parts`, `cx.box` (in), `cx.mass` (lb) read the studio. Measured 2026-12-21 on the joint bench: the
REST round was 2 calls (push 3.2 s for 285k chars, run 30 s), the page round 6 (`cx.push`, ctrl+s, `cx.pushed`, and
`cx.run` three times: "no dialog", "dialog still open", then the lines, 45 s); the same 197 lines; the personal API
counter unchanged after about 60 REST calls. A studio on a library before L1.9 keeps no `cxLines`: read its lines
from the notices panel (the page round below).

## One round through the page (about 12 s, one `browser_batch`)

0. Lint first: `uv run python tools/fs_lint.py featurescript/<file>.fs` (the traps below, FRCDesign inputs, import pins); fix
   its errors before the push.
1. `await cx.push('<file>.fs', '<Feature Studio name>')`: fetches the file, opens the studio (makes and renames it
   if missing), sets the editor, focuses it.
2. A real `key ctrl+s` (the editor has focus; a script can't commit). Or a real click on Commit.
3. `await cx.pushed('<studio>')`: the `*` gone, editor errors, the studio's notices (a precondition error shows
   here).
4. `await cx.run('<feature name>', '<Part Studio name>')`: makes or opens the Part Studio, inserts the feature,
   reads the notices, posts the `CX` lines to `fs_serve` and returns `Parts (n) | CX n: OK n PASS n FAIL n WARNING n
   | Regeneration complete`. A studio that already has the feature is only read; one it can't be sure of gets
   nothing (`nothing added: ...`).

When it goes wrong:
- A javascript call gets 45 s. A first `cx.run` on a heavy feature can outlast it: call it again; if it opened a
  second copy's dialog, cancel it (its X) and read the notices. A line with `WARNING 2 copies` means a second copy
  went in anyway: delete the newer one.
- Right after a commit the custom-feature menu may still offer the **previous** microversion; its OK stays disabled.
  Cancel, reload the page, `cx.run` again.
- A new Feature Studio can take over 10 s to show its editor and name; a second `cx.push` before that makes a
  second studio. Check `cx.tabs()` after each push; rename by `cx.tab(name)` + `cx.rename(new)`. Delete a stray
  studio from its tab's right-click menu.
- `cx.push` saying "errors 0" doesn't prove it parsed (the editor's markers come late). If a Part Studio says
  "Error imported from ...", read that Feature Studio's notices.
- With the Versions panel open the custom-features button moves to the toolbar's overflow: close the panel.
- The notices panel holds **every** studio's lines: pass the studio (`cx.notices('Part Studio 2')`). It only holds
  studios that regenerated since the page loaded: open a studio's tab to get its lines.
- **Committing a Feature Studio rewrites the same-document imports of it** in the document's other studios. Read the
  moved lines back (`cx.microversions()` from a Part Studio, after it rebuilds) and keep `docs/pins.md` in step.
- Search tools (`alt+c`) doesn't find a feature from a Feature Studio in the same document: it's in the toolbar's
  `{⚙}` dropdown, which reorders by last use (find by name).

## A Pose configuration (once per concept Part Studio, about 2 minutes)

The concept's own Pose dropdown sits inside its feature dialog. A Part Studio configuration puts the same choice in
the Configurations panel at the top left, one pose at a time, the way strong teams show their scoring positions.
After `cx.run` has built the studio:

1. Open the **Configuration panel** (right edge, the second icon down in the strip), then "Configure Part
   Studio". It makes a list input with a row "Default".
2. Add a row per pose: click the empty "Name" cell, type the pose's name, Enter, **one row per click** (typing
   without a focused cell sends shortcuts to the canvas). Rename "Default" to the first pose (double-click it).
   End with "All poses".
3. "Configure features", click the concept feature in the feature list, then its Pose dropdown; "Done". The table
   gets a Pose column.
4. Set each row's Pose from its cell's dropdown (they all start at the feature's current value). Each row's list
   opens at its own offset below the row: read the picked value back before the next row.
5. Close the panel. The Configurations box at the top left now flips poses; each rebuilds in a few seconds (the
   checks run per configuration).

Typing into a configuration table cell: **double-click, wait 1 s, then type, then Return**. Typing at once sends the
keys to the canvas (it opened a Curve analysis dialog once). The right-edge icon strip has "FRCDesignApp" under the
panel icons: a click on that spot opens FRCDesignLib's side panel, not the Configuration panel.

Side view for a screenshot: select the Front plane in the tree, `n`. (`shift+3` is the Left view.) `f` fits the
whole studio, and with the robot standing at the field position (x = 6.5 m) it lands under the right-hand icon strip.

Read lines with the first row picked: `cx.run` and `cx.notices()` read the configuration that is shown.

## Nesting plates for the laser (FRCShaper Nest; tried on the CU3 concept, 2026-12, no DXF yet)

1. New Part Studio "Cut" (`cx.create('Part Studio', 'Cut')`). Search tools (click the box, type `Derived`), pick the
   Derived feature, "Select Part Studio", pick the concept's Part Studio, then **filter the part list by name**
   (`plate`, then `upright`) and click each plate: the selection survives a change of filter. Green check; the parts
   arrive standing in robot space.
2. Select the parts in the Parts list (click, shift+click). **FRCShaper's "Nest on sheets" card appears by itself**
   (`shift+M` opens it too, once parts are selected): Parts, Sheet (default 39.4 x 23.6 in), Spacing (3/8 in).
   Return inserts a **"Sheet layout" feature**. Its FeatureScript import is Shaper's and is not pinned: don't click
   "Update all" without pinning it in `docs/pins.md`.
3. The feature's **Corner** wants a mate connector made in its own sub-dialog (click the field, click Origin,
   "Vertex of Origin", then the parent's check). The Layout slider is only preview zoom.

Not working yet (open): the "Sheet layout" feature does not lay the parts flat by itself. The layout seems to come
from Shaper's separate "Nest" window, which stays blank under automation (also at 1707 x 898; `shift+M` with nothing
selected opens it blank). Next try: Joe starts the nest from the FRCShaper popup. The DXF is then the tab's
right-click, Export, DXF: a download, so name, source and size first.

## Rig for AdvantageScope (FRCShaper export; mate works, export fails on Shaper's side)

The window must be big: at 851 x 931 the tree and dialogs hide the model, and `resize_window` reports success but
changes nothing. Ask Joe to maximise Chrome (1707 x 898 worked).

1. New Assembly tab, Insert, Current document, click the concept's Part Studio row: every part arrives at the studio
   position (82 for the CU3 arm).
2. **Fix the static parts before dragging anything** (the frame, uprights, pivot towers, brackets, gearbox, pivot
   shaft). Don't catch the arm sprocket in a shift-click range.
3. **Group the moving arm** (Search tools, "Group"): tree click and shift-click give a range and can pull in rows you
   didn't mean (the uprights). Read the dialog list before the check; a single tree click toggles a row (it turns
   pink). Hover a truncated row to read its name.
4. **Revolute mate at the pivot.** Collapse the tree (round toggle at its edge), `shift+1`, `f`. Select the tower and
   `z` to centre on it; real scroll ticks zoom about 8% each (a script's wheel events are ignored). Or select the
   pivot cluster in the instance list, right-click, "Hide other instances", then "Zoom to selection" ("Hide all
   instances", next to it, hides everything). `m`, Revolute; **click each connector twice** (the first click after
   the dialog opens is lost). The shaft's end circle, then the concentric outer edge of the arm hub. The dialog shows
   both and 0 deg; check, then "Show all instances". From library L1.4 a rig concept makes a pair of named mate
   connectors at every joint, "<joint> parent" and "<joint> child" (`arm.pivot parent`): expand the two instances in
   the tree and pick those instead of clicking the canvas (a Slider for a prismatic joint).
5. Check by dragging the arm: it must rotate about the pivot. Then right-click Revolute, "Reset" to go back to 0.
6. **Export**: FRCShaper's "Export to..." is in the Chrome extension's toolbar popup, not the page: Joe clicks it
   (Assembly tab open, model drawn). The .zip is a download: name, source and size first.

Traps:

- **A grouped arm that slides instead of swinging**: the Revolute's static side wasn't Fixed, so a drag moved it with
  the group, and Fixing afterwards locks it where the drag left it. A drag is saved as the instance position; reload
  doesn't undo it and Reset on the mate "had no effect". Undo it from Versions and history (left bar, top icon):
  right-click the row before the drag, "Restore to Main..." (keeps the history).
- **"The Assembly couldn't be read: no part's triangles could be read"** from Export to... AdvantageScope. A
  one-plate assembly with no mates and WebGL2 working gives it too, so it is not the model: it is on FRCShaper's side.
  Open; report it to the FRCShaper authors with that repro. Separately, a long session can lose WebGL2 (Onshape says
  "WebGL rendering context has been lost"; `document.createElement('canvas').getContext('webgl2')` is null): restart
  Chrome before blaming the model.

## Make features report on themselves

End each feature with `println("CX ...")` of what it should be checked against: `evVolume`, `evBox3d`, body counts,
distances, clashes, hole positions. The format is `docs/cx_format.md`. Everything that can be computed goes in code:
- Custom parts with the **conventions** (name, material, part number `<part_prefix>-<season>-<subsystem>-<nn>` from the team pack's `team.toml`, description =
  stock and process) by `setProperty`. See `intake_otb.fs`.
- Envelopes of the COTS that will go on (motor housing vs nuts and bolt heads; pulley and belt outlines vs
  standoffs): a clash found in the Part Studio takes seconds, in the assembly much longer.
- **Named mate connectors** where COTS mounts and where things move (roller axis, motor face, belt plane, pivots).
- **Don't change an outline after parts are mated to it**: a polyline with a point added renumbers its edges and
  breaks inferred connectors. Mate to named connectors.

## FeatureScript traps

- Reserved or type names: `box` (also as a map key: read `s["box"]`, not `s.box`), `is` (variable or key read with a
  dot). The error is reported at the enclosing `defineFeature` first.
- Don't name a variable `size`: it hides `size()`.
- No string `indexOf`: return numbers and booleans from helpers.
- **`==` binds tighter than `~`**: bracket the concatenation (`l.joint == (es.name ~ ".lift")`).
- `getProperty` fails during regeneration: track names yourself, read properties in the Parts list.
- **An enum used as a feature input must be exported from that feature's studio**: use `export import(...)` for
  the archetypes, or the feature vanishes from the menu ("Enum used as parameter type must be exported").
- `cx.notices()` blanks `?&=`; `cx.post` and `cx.watch` send the notices raw (`cx.notices(studio, true)`).
- Reading source in Onshape: `document.querySelector('.ace_editor').env.editor.getValue()` returns the whole file
  (the page text only holds the lines on screen).

## Calling FRCDesign's features from our code

- **Where they are**: frcdesign.org/resources/featurescripts/. FRCDesign's own (Robot shaft, spacer, pulley, belt,
  frame, lighten...) are in "Alex's FeatureScripts" (`9cffa92db8b62219498f89af`); each tab is a one-line wrapper
  that `export import`s the source from "Alex's FeatureScript Backend" (`00dd11dabe44da2db458f898`). **Copy the
  wrapper's import line**; the version string is per tab.
- **The import dialog** (toolbar icon next to "Length parameter") opens on Part Studios: choose Feature Studios
  first. It inserts the import at the top of the file.
- **Match their std version** (2960) or namespace the import (`Shaft::import(...)`), which compiles with our 3132.
- **Pass every input**: no defaults and no editing logic when called from code. Runtime errors name the missing one
  (`value undefined cannot be enum BoundingType`).
- A selection input takes a query: make a mate connector owned by a helper body, pass
  `qCreatedBy(id + "mc", EntityType.BODY)`, delete the helper afterwards.

## Assemblies

- **Insert**: Insert dialog, Other documents, confirm with the green check. **Escape cancels the whole insert
  session.** Close the notices panel if it squeezes the dialog. A script can click the dialog's rows.
- **Fix the static parts first** (select a range in the tree, right-click, Fix), or the first mate moves them.
- **Frame**: insert the Cortex Library's "Frame Assembly" (frame + four MK5n) as a sub-assembly. To place a module by hand:
  right-click the instance, "Add mate connector to instance origin" (the MK5n's origin is its corner frame bolt on
  the rail top), Fastened to the rail's corner connector, then in the top view (`shift+5`) the dialog's rotate icon
  (90 deg a click) until the body is inside the frame; check every corner.
- **Mates**: Search tools, `Fastened`, Return; pick connectors by expanding the instance in the tree. Offset field:
  click, ctrl+A, type, Tab (triple-click garbles). The offset's sign follows the *first* connector's Z: check where
  the part went. Before typing in a mate dialog, check `document.activeElement` is its input and the title is the
  mate you meant: stray keys run shortcuts (`i` = Insert).
- **Selection**: shift+click adds in the canvas but is a *range* in the tree; ctrl+click in the tree opens the
  context menu. Hidden parts' bores stay clickable. Mate glyphs steal clicks: zoom in. Escape doesn't clear a tree
  selection: use the menu's "Clear selection". Copy a placed instance with ctrl+c, click the canvas, ctrl+v.
- **Views**: `shift+1` front, `shift+3` left, `shift+5` top, `shift+7` iso, `f` fit; right-click > Zoom to
  selection. `shift+F` is FRCShaper's tidy, not fit.
- **Interference**: select the instances (or the assembly root), right-click, "Check interference...", tick "Include
  standard content"; read the list from `document.body.innerText`. Expected contacts: threads in tapped holes and
  nuts, hex shaft in stretch-bore wheels, a pinion on its motor, belt teeth, parts inside each MK5n.
- Reference manager: update linked documents one by one; a library update can move a part's mate connectors.
- **Done** means: the `CX` lines, `shift+L` text with no problems, interference with only nominal contacts, and
  **nothing deleted or suppressed to pass**: a clash is fixed in the FeatureScript or by moving the part.

## Page helper (`tools/onshape_page.js`; REST: `tools/onshape_rest.js`, above)

`cx.tree()` rows with click points, `await cx.row(name)` (the list is virtual: it scrolls until the row exists),
`cx.mates()`, `cx.shaper()` / `cx.card()` / `cx.shaperButtons(re)` (FRCShaper's shadow roots), `cx.dialog()` (an open
mate's connectors and offsets), `cx.measure()` (selection readout), `cx.notices()`, `cx.microversions()`,
`cx.tabs()`. One script per step, returning one line. Screenshots at `scale 0.5`, then `zoom` on the area.

## Rules

- REST from the page is allowed (2026-12-20): `fetch('/api/v17/...', {credentials: 'same-origin'})` in an Onshape
  tab. Session calls don't count toward the yearly API limit (Onshape's limits page; tested 2026-12-20: five GETs
  on the work document, personal counter stayed at 1,256 / 2,500, and it updates at once).
- **But there is a rate limit** (S6, 2026-12-23): after a few hundred calls that read or change a Part Studio's features,
  Onshape answered 429 with "retry after" 24 hours. The page itself kept working. Count calls, no test loops, and don't look for a way round.
- Never API keys, OAuth apps or the API Explorer's Authorize button: those count. Read our documents freely; write
  only in `work_document`; never sweep public documents (Onshape's API terms forbid it).
