# Onshape through the browser (no API calls)

Tested 2026-12-03 in the document "AI Design" (team 5712's Onshape). Writing FeatureScript in a
Feature Studio through the Claude desktop app's built-in browser pane and using it in a Part
Studio left the API counter unchanged (personal 1,256 / 2,500; team 0 / 2,500, both before and
after). Recheck the counter a day later before treating this as settled: it may update late.

FeatureScript is source: keep each feature in `featurescript/*.fs` and paste it from there.

## Playbook: a subsystem in Onshape (from the intake run, 2026-12-04)

**Read first:** `docs/capabilities.md`, the map of which one-shot tool (FRCShaper card,
auto-assembler, Onshape built-in, FeatureScript) does each job, with the test bench results; and
`docs/kickoff.md` for where a subsystem sits in the season. Don't hand-mate a job the map gives a
tool for. New surprises become cases in
`featurescript/test_bench.fs`.

The intake run took 65 min of work but 864 model calls and 352 images, and it hit the 5-hour
usage limit: each call re-reads the whole context. Cost is calls x context, so cut both.

**Before starting**
- Chrome (FRCShaper's browser) must be **visible**, not behind another window: a hidden window
  makes every screenshot time out after 30 s, so 3D picks become impossible.
- The user picks the **master sketch** once in FRCShaper's toolbar popup (Claude can't open it);
  then one `shift+A` places gears, pulleys and belts together.
- Turn off connectors the session won't use (they cost ~27k tokens on every call).

**Phase 1 - FeatureScript (one session, ~15 min)**: everything that can be computed goes in code.
- Custom parts with **conventions**: name, material (6061-T6), part number
  `5712-<season>-<subsystem>-<nn>` (mirror-identical parts share one), description (stock and
  process), all set by `setProperty` in the feature. See `intake_otb.fs`.
- **Checks printed on an `CX` line**: bolt lines, clashes, the NOTE's path (a warning, not a
  gate), and envelopes of the COTS that will go on (the X44 housing r 1.03 in vs nuts and bolt
  heads; pulley and belt outlines vs standoffs). The X44 clash in the first run was found only in
  the assembly; this check catches it in seconds.
- **Gaps sized to stock**: standoffs, spacers and belt planes come out at lengths WCP sells (the
  first run left a 0.19 in gap no spacer fits).
- **Named mate connectors** on the parts where COTS mounts (roller axis, motor face, belt plane).
  Unverified whether an assembly lists part-owned connectors in its tree: part instances show as
  leaves, so they may only be pickable in the 3D view.
- **Don't change an outline after parts are mated to it**: a polyline with a point added renumbers
  its edges and breaks inferred connectors on them (it broke Fastened 19, the 30T pulley). Change
  holes and add points before assembling, or mate to named connectors.
- Getting code in: `uv run python tools/fs_serve.py` (localhost, read-only, CORS), then in the
  Feature Studio: fetch the file, `cx.ace(src)`, click Commit (`span.tool-label` "Commit"), and
  read the Part Studio's `CX` line as text. No typing, no screenshots.

**Phase 2 - assembly (a fresh session with a hand-over note)**
- **Insert the frame as a sub-assembly** (Assembly 1, frame + MK5n), never re-mate four modules.
- Fix the frame and plates, `shift+A`, then FRCShaper cards for motor, pulleys, belt, wheels.
- **Read state as text ("code mode")**: load `tools/onshape_page.js` once per page (fetch + eval:
  Onshape's CSP blocks `import()` from localhost), set `cx.k = <screenshot frame width> /
  innerWidth` (0.895 at 150 % scaling: tool clicks use the screenshot frame, not CSS px), then:
  `cx.tree()` rows with click points, `await cx.row(name)` (the list is virtual: it scrolls
  until the row exists), `cx.mates()`, `cx.shaper()` (FRCShaper's windows: shadow root of
  `#frcshaper-host`, so `shift+L` is read as text), `cx.dialog()` (an open mate's connectors
  and offsets), `cx.notices()`. One script per step, returning one line.
- Screenshots only for 3D picks, at `scale 0.5`, then `zoom` on the area; batch the click and the
  check together. No fixed `wait`s longer than needed (the run had 409).
- Done means: the `CX` line, `shift+L` text with no problems, interference read as text with
  only nominal contacts, and **nothing deleted or suppressed to pass**: a clash is fixed in the
  FeatureScript or by moving the part, then rechecked.

**Phase 3 - report**: parts list (COTS / custom with part numbers), ratio and gains, checks,
API counter before and after, 3 pictures with mate connectors hidden.

## Setup (once per session)

1. Viewport 1400 x 900 on both tabs (`resize_window`); the app clears it at the end of each turn,
   so set it again. Screenshots then come back in an 800 x 514 coordinate frame.
2. Two tabs, opened by element URL (`/documents/<did>/w/<wid>/e/<eid>`), never by clicking tabs:
   - Feature Studio tab: the code.
   - Part Studio tab: the result. It regenerates by itself when the Feature Studio commits.
3. Open the **FeatureScript notices** panel once: the `{ }` icon in the top bar (about x 472,
   y 11 in the 800 x 514 frame). It stays open.

## One round (about 12 s, one `browser_batch`; Phase C part 0, 2026-12-06)

Load the helper (`fetch` + `(0, eval)`, `cx.k = 1488 / innerWidth`), then in **one** batch:

1. `await cx.push('<file>.fs', '<Feature Studio name>')`: fetches the file from `fs_serve`, opens the studio
   (makes and renames it if missing), sets the editor, focuses it. A script can't commit, so:
2. a real `key ctrl+s` (the editor has focus; without focus ctrl+s does nothing). Or a real click on Commit,
   which moves with the toolbar (575, 51 in an empty studio, 421, 51 with custom-feature buttons).
3. `await cx.pushed('<studio>')`: the `*` gone, editor errors, the studio's notices (a precondition error shows here).
4. `await cx.run('<feature name>', '<Part Studio name>')`: makes or opens the Part Studio, inserts the feature from
   "Custom features in this workspace" (its OK pressed until the preview finishes), reads the notices, posts the
   `CX` lines to `fs_serve` and returns `Parts (n) | CX n: OK n PASS n FAIL n WARNING n | Regeneration complete`.
   A studio that already has the feature is only read. Two studios defining the same name: it takes the one
   `cx.pushed` last, or `{ from: '<element id>' }`.

Measured on a two-lane shooter concept (library C0.1): push to posted lines in one browser call, 11 s; then `diff` or
`fly` (one more). Limits: a javascript call gets 45 s (`cx.run` returns before that: call it again if the dialog
is still open); the tab bar holds every tab's DOM, so the helper looks only at what's visible.

What the page takes from a script (checked 2026-12-06): tab clicks, the `+` menu, the tab's context menu and its
rename box, the custom-features menu, a feature dialog's OK, the notices toggle (`.notice-pane-toggle-button`).
What it doesn't: Commit (button or ctrl+s), so that one step stays a real key press. Onshape doesn't always open a
tab it just made: `cx.create` finds it by name and opens it.

## Make features report on themselves

End each feature with `println("CX ...")` of what it should be checked against: `evVolume`,
`evBox3d`, body counts (later: distances, clashes, hole positions). The Part Studio tab's notices
then hold the numbers; no screenshot and no API call. The test feature printed
`CX volume_in3=7.1875 size_in=20x2x1 bodies=1` (expected 40 - 32.8125 = 7.1875 in^3).

## FeatureScript traps found

- `box` is a reserved word (`mismatched input 'box' expecting ID`). So is `is`, also as a variable
  or a map key read with a dot (`r.is` gives `missing ID at 'is'`, reported at the enclosing
  `defineFeature` line first; archetypes, 2026-12-05).
- No string `indexOf`: return numbers and booleans from helpers and test those, not their text.
- The FeatureScript notices panel holds **every** studio's lines: `cx.notices()` and `cx.watch()`
  read the spike's Part Studio 1 too (two `CX concept stand` lines). Use
  `cx.notices('Part Studio 2')` / `cx.watch(1500, 'Part Studio 2')`.
- The same-document custom-feature menu (`{⚙}` dropdown) reorders by last use: find the item by
  name (`find`) rather than by position.
- Don't name a variable `size`: it hides the `size()` function.
- After `cx.commit()`, check the tab name: a leading `*` means it did not commit (Phase A, 2026-12-05: the
  first call reported "clicked Commit" and nothing happened; clicking Commit again worked). Part 3: two scripted
  `cx.commit()` calls in a row both failed; a real `computer` click on Commit (toolbar, about 588, 50 in a
  1528-wide window) worked first time. Read the `*` from a screenshot zoom of the tab bar: the DOM text omits it.
- `cx.notices()` reads the notices **panel**: closed, it returns nothing and `cx.post` sends 0 lines (400).
  It only holds studios that have regenerated since the page loaded: open a studio's tab to get its lines.
- **An enum used as a feature input must be exported from that feature's studio** (Phase B, 2026-12-06): importing the
  archetypes with `import(...)` and declaring `definition.pose is CxPose` failed with "Enum used as parameter type must
  be exported" / "precondition analysis failed", and the feature vanished from the custom-feature menu and Search
  tools. Use `export import(...)`. `cx.errors()` (editor annotations) stayed empty: read the Feature Studio's
  notices after each commit.
- `tools/fs_serve.py` serves files by **bare name** (`/archetypes.fs`), from `featurescript/`, `featurescript/archetypes/`,
  `featurescript/concepts/` and `tools/`. A wrong path returns "Not Found", which `cx.ace` will happily set as the source.
- To insert a feature in a Part Studio, use **Search tools** (top right, or `alt+c`): type its
  name, `Return`. No hunting through toolbar icons. **Exception** (spike C0, 2026-12-05): a feature
  from a Feature Studio in the *same* document is not found by Search tools in a new document;
  it is in the toolbar's last menu (the `{⚙}` icon's dropdown, just left of Search tools).
- (2026-12-07) **Committing a Feature Studio rewrites the same-document imports of it** in the document's other
  Feature Studios to its new microversion, and they rebuild. The files then lag the page: read the pins back
  (`cx.microversions()` from a Part Studio, after it rebuilds: before that the menu lists the old ones) and keep
  `docs/pins.md` in step.
- (2026-12-07) Right after a commit the custom-feature menu may still offer the feature's **previous** microversion
  (its dialog shows the old defaults). Its OK then stays disabled for good: cancel, reload the page, `cx.run` again
  (`cx.run` says so).
- (2026-12-07) A new Feature Studio's editor and its new name can take over 10 s to appear. A second `cx.push`
  before the name shows makes a second studio. `cx.push` now waits for both; if it still says "no editor yet",
  wait and push again. Delete a stray studio from its tab's right-click menu (find the "Delete" `li.context-menu-item`
  by text when screenshots time out).
- (2026-12-07) `cxFasteners` tapped joints need a **blind** hole: the ray from the grip looks for the hole's
  bottom, so a hole bored right through gives NO_FASTENER. And a tapped body's label in the targets must equal the
  joint's `tappedLabel`, or the thread reads as a clash.
- (2026-12-07) `box` is a FeatureScript type name: `s.box` is a **parse error** ("no viable alternative at input
  'box'"), and `cx.push` still said "errors 0" (the editor's markers come late). Read a map key that is a type or
  keyword as `s["box"]`. After a push, if a Part Studio says "Error imported from ...", read that Feature Studio's
  notices.
- (2026-12-07) `cx.run` on a studio just switched to looked for the feature before the studio drew its tree and
  **inserted a second copy** (the 145-part robot drew it after about 11 s). It now waits for the tree's "Parts (n)"
  row. If a run reports twice the parts it should, delete the extra copies (select their rows, Delete).

- (2026-12-07, phase 2) **`==` binds tighter than `~`**: `if (l.joint == es.name ~ ".lift")` compares first and fails
  at run time with "If statement condition must be boolean, value is string". Bracket the concatenation.
- (2026-12-07, phase 2) `cx.notices()` blanks `?&=` for the extension's output filter; `cx.post` and `cx.watch` now
  send the notices raw (`cx.notices(studio, true)`), so recorded lines keep `value:stow=0`.
- (2026-12-07, phase 2) A first `cx.run` on a heavy feature can outlast the 45 s call; a second `cx.run` then may
  open a second copy's dialog while the first is in the tree. Cancel the dialog (its X), then read the notices.

## Reading source in Onshape

- The FeatureScript editor is ACE: `document.querySelector('.ace_editor').env.editor.getValue()`
  returns the whole file (the page text only holds the lines on screen). Read with it; type to
  write.
- In the editor, `ctrl+d` deletes the current line (`ctrl+Home Down Down ctrl+d` deletes line 3).
- (2026-12-08, phase 4) `tools/onshape_page.js` ends in `export default`, which `(0, eval)` rejects: load it with
  `.replace(/^export default.*$/m, '')` on the fetched text.
- (2026-12-08, phase 4) `cx.create`'s rename can land on the tab that was active before the new one opened: `cx.push`
  says "created, rename failed", and the next `cx.run` then renamed the Feature Studio to the Part Studio's name.
  Check `cx.tabs()` after each push; rename by `cx.tab(name)` + `cx.rename(new)`. When the tab's context menu stops
  opening, reload the page. With the Versions panel open the custom-features button is in the toolbar's overflow
  ("no custom features menu"): close the panel.

## Calling FRCDesign's features from our code (tested 2026-12-03)

`frcdesign_shaft_test.fs` (removed 2026-12-07, git history) called FRCDesign's **Robot shaft v3.0.1** from a feature of
ours: a custom 1/2 in rounded hex, 6 in, at a mate connector our code makes. It printed
`CX shaft bodies=1 volume_in3=1.1581 size_in=0.5413x0.5x6`, and the part is named
"6 in. Rounded Hex …" as Robot shaft names it in the UI. No API calls.

- **Where they are**: frcdesign.org/resources/featurescripts/ links each feature's document.
  FRCDesign's own (Robot shaft, spacer, pulley, belt, frame, grid, bearing hat, spline profile,
  lighten) are in "Alex's FeatureScripts" (`9cffa92db8b62219498f89af`). Each tab there is a
  one-line wrapper (`robotShaft.fs`) that `export import`s the real source from "Alex's
  FeatureScript Backend" (`00dd11dabe44da2db458f898`), and names it. **Copy the wrapper's import
  line**; open the backend link in it to read the source (ACE, above).
- **The version string is per tab**, not per document version: don't reuse one from another tab.
- **The import dialog** (toolbar icon next to "Length parameter") opens on *Part Studios*:
  choose *Feature Studios* first. It inserts the import at the top of the file.
- **Match their std version**: Robot shaft re-exports std 2960; with our std 3132 every std name
  is declared twice. Import `onshape/std/common.fs` at `2960.0` in a file that imports theirs.
- **Pass every input**: FRCDesign's features have no defaults and their editing logic (which the
  UI runs) doesn't run when called from code. Read the precondition for the keys (enums
  `Program`, `ShaftSource`, `ShaftType`, `HexType`, `HexSize`, `StockBoundingType` are
  exported). Runtime errors name the missing one, e.g. `value undefined cannot be enum
  BoundingType`: Robot shaft reads `secondDirectionBound` even with no second direction.
- A selection input (`location`) takes a query: make a mate connector (owned by a body) and pass
  `qCreatedBy(id + "mc", EntityType.BODY)`; delete the helper bodies afterwards.

## The 26 x 26 frame with four MK5n (tested 2026-12-03)

`featurescript/frame_26x26.fs` (Feature Studio 3, used in Part Studio 2) makes the four rails and
one mate connector per corner (on the rail top at the corner point, y along the rail that starts
there, z up). It printed `CX frame rails=4 rail_len_in=17.5 volume_in3=23.9366 hole_faces=560
module_bolts_on_holes=16/16` (the earlier model's value: 23.9363 in^3). Assembly 1 holds the rails and
four SDS MK5n from FRCDesignLib (Swerve document, V238, the team's pinned version), each fastened
to its corner: A at front-left and back-right, B at front-right and back-left. Onshape's
interference check then found nothing against the rails; what remains is inside each module
(FRCDesignLib's simplified model, which the earlier model left out too).

How, without picking anything small in the 3D view:

- **Insert** (Insert dialog, Other documents): confirm with the green check. **Escape cancels the
  whole insert session** and removes everything inserted in it. If the notices panel squeezes the
  dialog, close the panel first.
- **Fix the rails** (select them in the instance list, right-click, Fix) before any mate, or the
  first mate moves the rail instead of the module.
- **Each module's datum**: right-click the instance in the list, **Add mate connector to instance
  origin…**, confirm. The MK5n's origin is its corner frame bolt on the rail top, so no offset is
  needed. Don't pick the module's own mate connectors in the view: they belong to bolts
  (`Mounting Mate of #10-32 x 2-1/2" SHCS`), sit at the bolt head, and the four modules overlap
  at the origin, so a pick lands on any of them.
- **Mate from the list**: Search tools, `Fastened`, Return; click `Mate connector N` (under Mate
  features), then the rail's `Mate connector` (expand the rail in the list). Then the top view
  (`shift+5`): click the dialog's rotate icon (90 deg a click) until the module's body is inside
  the frame. The number of clicks differs from corner to corner, so check every one in the top
  view.
- **Check**: select every instance in the list (click, shift-click), right-click, Check
  interference…, then read the list as text and filter for `Rail`.
- Read the instance list's positions with
  `[...document.querySelectorAll('#assembly-tree .os-list-item-name')]` (getBoundingClientRect x
  0.5714 for the 800 x 514 frame); rows move when a rail is expanded.
- Views: `shift+1` front, `shift+5` top, `shift+7` isometric, `f` fit. A click in a dialog's
  list area can land in the instance list behind it and replace a selection: cancel (X) and redo.

## FRCShaper (tried 2026-12-03)

FRCShaper (frcshaper.org, FRC 7415) is a browser extension: it runs only in the user's own Chrome,
not in the app's built-in browser, so drive it through Claude in Chrome (the user signs in to
Onshape there). It works through the open page, no API calls (its FAQ; the counter stayed at
1,256 personal after using it).

- `shift+L` (canvas focused) opens its **Assembly check** window: on the frame assembly, 1 note,
  "the auto-assembler would add 4 bearings, 2 shafts, 16 bolts".
- `shift+A` (auto-assembler) on the same assembly: "Nothing to place. 320 hole stacks go through
  one part only (a tube's own holes with no plate on them)". The MK5n brings its own frame bolts
  (FRCDesignLib's model includes the #10-32 x 2-1/2 in SHCS), so the frame needs none added.

### Test gearbox (2026-12-03)

`gearbox_test.fs` (removed 2026-12-07, git history; Feature Studio 4 → Part Studio 3) makes two 1/4 in plates 1.5 in
apart: 1.125 in bearing holes for the output, an X60 pilot + 2 in bolt circle on plate A 1.85 in
away (14T:60T 20 DP), #10 standoff holes in the corners. Printed `CX gearbox plates=2
volume_in3=9.4461 cd_in=1.85`. In Assembly 2 FRCShaper then built it with no hand mating:

1. Insert both plates, **Fix both** (first run without that moved plate B; `ctrl+z` undid the
   whole run).
2. `shift+A`, Assemble: 2 hex bearings (flanges set by itself), a 2 in hex shaft with end screws,
   4 standoff bolts with spacers and Nylocks, a Kraken X60 on plate A. 9 mates, sorted into
   folders.
3. Click the X60's face: card "Add motion part", Pinion gear; `shift+→` to Teeth, `→` to 14T,
   Enter: spline pinion with retaining rings and screw.
4. Hide plate B, click the bearing flange face on plate A's inside: "Add motion part (1/2 in hex)",
   Gear (20 DP); Teeth to 60T (`→` steps unevenly: read the card), Enter. It lands in mesh with the
   pinion. Show plate B.
5. `shift+L`: "Nothing wrong found" (no broken mates, loose bolts, gears out of mesh, misaligned
   holes).

Lessons: picking a shaft body then `A` (part search) inserts at the cursor **unmated**; give it a
circular edge or a bearing/spacer face. Small edges are hard to hit with a click; faces are easy,
and hiding the part in front helps. The master sketch is set in the extension's toolbar popup,
which Claude in Chrome can't open, so gears go on one at a time this way. FRCShaper's cards and
windows aren't in the accessibility tree: use screenshots/zoom for them. Writing a Feature Studio
in Chrome: `document.querySelector('.ace_editor').env.editor.setValue(text, -1)`, then Commit
(typing works too, but slower). Counter after all of it: 1,256 personal, unchanged.

### How to drive it (from frcshaper.org/guides, read 2026-12-03)

Select something: a card offers lines that fit, previewing the highlighted one in place. Tab or
arrows pick a line, left/right change its pills (size, count), Enter inserts it and mates it, 1-9
runs a line directly, Esc closes. `ctrl+z` right after undoes the whole run. Nothing changes
before Enter. Settings live in the extension (Shift+K quick settings; Settings: Motors, Makers,
Parts in stock, Auto-assembler, Wheels & swerve).

Assembly (clicks are on edges of holes unless noted):

| Want | Do |
| --- | --- |
| Any part by name | `A` in an Assembly, type "20t gear", "1/2 hex bearing", "10-32 x 1.5", Enter. Inserted at the cursor; a circular edge selected first mates it there. Whole FRCDesign library (WCP, REV, AndyMark, TTB, SDS, VEX) |
| Bearing | 1.125 in hole edge (1/2 hex) or 0.875 (3/8); flange on the face clicked; a retainer too if its two #10 holes are there |
| Shaft | two bearing bores on one axis: WCP hex shaft of that length + end screws; "Bearings + shaft" from two empty holes; "Past bearings" pill for overhang |
| Bolt | head-side hole, then the far hole/face: right stock length, Nylock, spacer for a gap; select many head holes, far face last, for a row (Replicate). Countersunk gets flat heads, tapped gets no nut |
| Spacers | two facing holes between plates (spacer, or bolts + standoff); hex spacers filling a shaft gap |
| Rivet | plate's hole, then the inside edge of the tube wall behind it |
| Motor | mount's middle hole, then one bolt-circle hole (2 in X60, 1.375 in X44); "+ planetary" line for MAXPlanetary / PlanetaryX stages |
| Gear/pulley/sprocket | a bearing/shaft edge on a master-sketch circle's axis, or any hex spacer/bearing face ("Add motion part", any size) |
| Belt/chain | two pulleys or two sprockets in one plane (nearest tooth count, warns if off > 0.010 in) |
| Wheel | outer edge of a hex spacer |
| Swerve module | click the two frame tubes at a corner; maker/type on pills, A/B side picked from the corner |
| Stub rollers | two #10-32 holes on one axis >= 4.5 in apart |

Tools: `shift+A` auto-assembler (reads plates' holes + master sketch, plans bearings, shafts,
gears, motors, belts, bolts, spacers; plan card, Enter builds), master sketch picked once in the
extension popup (Update Assembly after edits), `shift+L` Assembly check (broken mates, unmeshed
gears, short bolts, misaligned holes; one-click fixes), `shift+F` tidy tree, `shift+B` ReCalc /
AmbCalc calculator, "Make the gears turn" (revolutes + gear relations). Part Studio: two circular
edges -> Robot shaft; a hole in each of two parts -> Robot spacer; two #10 holes -> nut strip; two
sketch lines or a 1x1/2x1/2x2 block -> Robot frame (WCP punched tube). It also has "FRCShaper AI"
(a Claude chat inside Onshape on the user's own Anthropic API key): not needed while Claude drives
the page.

### low_shooter intake from COTS (AI Design, Assembly 3, 2026-12-04, 0 API calls)

Frame (`featurescript/frame_26x26.fs`, Front = Raised) + 4 MK5n, intake plates from
`intake_low_shooter.fs` (removed 2026-12-07, git history; Part Studio 4), everything else FRCDesign library through
FRCShaper. Lessons:

- Getting source in: a local CORS server serving `featurescript/` + `fetch` in the page, then
  `document.querySelector('.ace_editor').env.editor.setValue(text, -1)` and Commit. Reading
  Onshape's own JS state is blocked by the query-string filter; read the DOM.
- FeatureScript: `getProperty` is not allowed during regeneration (track names yourself).
- FRCShaper's swerve card did nothing on our frame; MK5n placed by hand on the corner connectors.
- Fix (ground) the frame and plates before `shift+A`. `shift+A` leaves out bolts that would hit the
  MK5n (the 4 front-beam spacer bolts: reported, not placed) and uses rivets on the angles.
- `shift+L` "Not finished yet: would add 4 bearings, 2 shafts, 16 bolts" stays even when
  auto-assemble says "Nothing to place": read the note text, not the summary line.
- Belt: select the two coplanar pulleys **in the canvas** (selecting them in the list gives no card).
- `A` part search "Insert a part on this edge" inserts the part **unmated** somewhere else: mate it
  yourself (Fastened, named connectors).
- "Add motion part" stacks spacers on the motor shaft; moving the pulley later leaves them behind,
  overlapping. Delete them (one at a time: right-click > Delete on a single row; `Delete` after a
  shift-click range also took a pulley - undo with ctrl+z).
- Mates: alt+C Fastened; pick named connectors by expanding the instance in the tree ("Center
  Mate", "Front/Back Mate"). Offset field: click, ctrl+A, type, Tab (triple-click garbles). The
  offset's sign is along the *first* connector's Z, which is easy to get backwards: check where the
  part went (the wheel moved the wrong way twice). Rotate about Z is in the same dialog.
- Selection: shift+click adds in the canvas but is a *range* in the tree; ctrl+click in the tree
  opens the context menu. Hidden parts' bearing bores stay clickable. Mate glyphs steal clicks: zoom
  in until the part is bigger than the glyph. "Isolate" makes other parts unselectable; Esc ends it.
- View: `f` fits, `z` zooms out, scroll zoom is slow; right-click > Zoom to selection. `shift+F` is
  FRCShaper's tidy, not fit. shift+3/5/7 = left/top/iso. Replace instances swaps configurations.
- Interference: select two instances > right-click > "Check interference..." opens a panel; remove
  both, focus the list, click the assembly root in the tree, tick "Include standard content". Read
  the result with JS from the panel's `innerText` (about 110 lines). Expected nominal contacts:
  threads in tapped holes and nuts, hex shaft in stretch-bore wheels, SplineXS pulley on the X44,
  belt teeth, and parts inside each MK5n.
- Linear pattern (assembly): direction can be a mate connector (the 30T's Center Mate).

Second pass (same day, after a library update and the shaft-stack fix):

- **Before typing into a mate dialog**, check `document.activeElement` is the INPUT and the
  dialog's title is the mate you meant: after a tree scroll a double-click opened Revolute 1, the
  triple-click removed its connector, and the typed keys ran shortcuts (`i` = Insert). Undo with
  ctrl+z on the canvas.
- Feature Studio: after `setValue`, focus the editor and press ctrl+s to commit.
- Reference manager: update linked documents one by one (skip FRCDesignLib's test branch). A
  library update can change a part's mate-connector frame: re-check pulley alignment after it.
- **Nothing in Assembly 3 is fixed.** A new mate between an unmated part and the intake moves the
  whole intake to the part. Fix one plate (right-click > Fix), mate, then Unfix. Copy/paste of an
  instance also copies its instance mate connector ("Mate connector 9 (1)"), which a new Fastened
  mate can use from the tree; Change configuration swaps 1/8 to 1/4 in.
- Interference reports overlapping volume. It can't tell touching from 0.01 in of overlap, and it
  doesn't say where a part is. To place along an axis: hold the camera (top view, zoomed), isolate
  one part at a time (right-click > Isolate, close the panel, next part) and `zoom` the same
  region. A known thickness gives the scale (a 1/4 in plate = 26 px): positions within 0.01 in.
  Don't use scroll in a batch: each tick returns a screenshot.
- Check every flanged bearing against its plate: on the right, `Fastened 5` was right at offset 0.
  Copying the left bearing's 0.25 in pushed it 1/4 in outboard, and a mate offset's sign depends
  on the connectors' Z.
- ctrl+click in the tree opens a menu and keeps only some of the selection: isolate one part at a
  time instead. Hide mate connectors from a mate connector's own menu ("Hide all mate
  connectors"). `cx.text()` stops at 60 lines: read the interference list from
  `document.body.innerText`. FRCShaper's buttons need a real click at their shadow-DOM position
  (`cx.click` doesn't trigger them).
- Screenshots time out while Chrome isn't the front window; JS still runs. Ask the user to bring it
  forward before work that needs picks.

## Rules

- Read and type in the page; don't use the page's sign-in to call Onshape's REST endpoints from
  a script (that sidesteps the metered API and is likely against Onshape's terms).
- If the API is ever needed, use the team allocation (unused), not the personal one.
- Looked at and not used (2026-12-04): Onshape's FeatureScript MCP server (Onshape Labs) writes
  Feature Studios and reads errors, but its FAQ says its calls count against the API limit, and it
  doesn't cover assemblies; Chrome DevTools MCP (`--autoConnect` to the user's Chrome) gives what
  Claude in Chrome's `javascript_tool` already does, plus an open debugging port. The 2026-07-28
  MCP spec changes transport and sessions, not screenshots. The saving is "code mode": one page
  script per step (`tools/onshape_page.js`), as Cloudflare's Code Mode does for MCP tools.
