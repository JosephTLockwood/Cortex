# Setup: building a subsystem this way

For a person doing it by hand, or Claude driving the browser. Nothing here uses the Onshape API.

## Once

0. **Settings**: copy `cortex.example.toml` to `cortex.local.toml` and set your team number and work document
   (Claude reads it first and asks for anything empty). Your team's standards, parts and examples go in
   `teams/<number>/` (`docs/team_pack.md`; copy `teams/5712/`).
1. **Onshape**: an account with your team's workspace. Make a document for the robot (or a test
   document) where you can make Feature Studios and Part Studios.
2. **Chrome + FRCShaper**: install FRCShaper from the Chrome Web Store. It works only in Chrome, through
   the page. Keep its units on **Imperial**.
3. **FRCDesign's library**: nothing to install. Our features import FRCDesign's generators
   (Robot shaft, spacer, pulley) and FRCDesignLib's Part Studios by version; the import lines are
   in the `.fs` files and `docs/pins.md`.
4. **Python** (only for the calculators): install `uv`, then `uv run pytest` in this folder.
5. **Claude only**: run `uv run python tools/fs_serve.py` while working, so the page can fetch the
   `.fs` files and `tools/onshape_page.js`.

## Each subsystem

1. **Numbers first**: ratios and centres from `cortex/calc` (e.g. `belts.belt_for("HTD", 16, 30, 50)`),
   stock lengths from WCP, the stack-up along each shaft. Size every gap to stock.
2. **Feature Studio**: create one, paste the subsystem's `.fs` (start from `intake_otb.fs`), click **Commit**. Library imports: toolbar import icon, "Other
   documents", paste the pinned version URL from `docs/pins.md`, pick the Part Studio; it writes
   the import line. Give it a namespace (`Bearing::import(...)`).
3. **Part Studio**: insert the feature (Search tools, `alt+c`, its name, Return; tick its options,
   accept). Open **FeatureScript notices** (`{ }` icon in the top bar) and read the `CX` lines:
   offsets, clashes, the game piece's path. Fix the code until they pass. Nothing is deleted or
   suppressed to pass.
4. **Check the parts**: the Parts list names every part; right-click, Properties shows part number
   and vendor. (A feature can't read properties during regeneration.)
5. **Assembly**: insert the frame as a sub-assembly and the Part Studio as one rigid instance;
   Fix the static parts. Then **FRCShaper** for belts and the mates of what moves; `shift+L`
   checks it.
6. **Done** when: the `CX` lines pass, `shift+L` has no problems, Interference shows only nominal
   contacts. Then run
   `docs/mechanism_checklist.md` once (intent, completeness, assembly, records), not during the build.

## Writing a placer call

See `featurescript/intake_otb.fs`:
- Generators: make a mate connector on the axis (owned by a helper body), call
  `Shaft::robotShaft` / `Spacer::robotSpacer` with **every** input (they have no defaults when
  called from code), delete the helper. Robot pulley is centred on its connector and makes a
  printable pulley: use the library pulley instead.
- Library parts: `newInstantiator`, `addInstance(inst, NS::build, { "configuration" : {...},
  "transform" : toWorld(coordSystem(origin, xAxis, zAxis)) })`, then `instantiate` once. A list
  configuration value is `NS::<input id>_conf.<option id>`; checkboxes are booleans. The part
  frames (where the face and axis are) are in `docs/pins.md`.

## Motors (by code, `featurescript/motors.fs`)

Import the Feature Studio "Motors" as `Motors::` and call `Motors::cxMotor(context, id, { "name",
"kind" : "X44" | "X60", "origin" (front face on the axis), "axis" (shaft direction), "bolts" (world
points of your face bolts) })`. It places the pinned model and turns it so a face hole is behind
every bolt; `CX motor ... OK` or `NO_FIT`. Pass its `body` as the `tapped` body of the face-bolt
joints.
- **Default for new mechanisms: cut for both motors.** `Motors::motorPlateHoles(origin, axis, xRef,
  ["X44", "X60"])` gives the pilot and both bolt sets (they keep 0.2 in of metal apart);
  `Motors::motorBolts(origin, axis, xRef, kind)` the bolts for the motor fitted. Swapping is then the
  `kind` alone. Keep other parts clear of the X60's housing (1.35 in from the axis).

## Fasteners (by code, `featurescript/fasteners.fs`)

The feature that makes a hole places its fastener too; FRCShaper isn't needed for them.
- **How**: import the Feature Studio "Fasteners" (`featurescript/fasteners.fs`; Import, "Current
  document", Feature Studios) as `Fasteners::`, build a joint for each hole (seat point, axis from
  the head into the stack, `"button"` or `"flat"`, grip, and `"tapped"` for a motor face) and call
  `Fasteners::cxFasteners(context, id, joints, targets)` once. Read its `CX fastener` lines; the
  summary must say PASS. `intake_otb.fs` is the example.
- **Source**: FRCDesignLib's "Fasteners" document at V124, the generated **Screw** and **Nut** Part
  Studios (import lines and configuration ids in `docs/pins.md`). Not the "FRCDesignLib Test
  Library" FRCShaper uses, and not Onshape's Standard content (a feature can't reach it).
- **Team stock**: #10-32 **button heads from WCP**, black; **Nylock** nuts; a **flat head
  (McMaster: WCP has none)** only in a countersunk hole. The 1 in belt gap takes a WCP-0204 round
  spacer on a through bolt (no WCP #10 standoff under 2 in).
- **Place nuts and motors first, then measure** (Nylock height, tapped-hole depth) and instantiate
  the screws with lengths from those numbers. Frames: screw axis on its z, button head's underside
  at z 0, flat head's top at z 0, shank toward -z; nut's bearing face at z 0.
- **Through bolt length** = grip (plates + spacers) + nut height + at least 2 threads (1/16 in for
  #10-32), rounded up to a stock length. 1/4 + 1 + 1/4 in with a Nylock: **1-7/8 in** button head
  (FRCShaper's 1-3/4 in leaves half a thread), 2 in flat head.
- **Bolt into a tapped hole** (a motor face): the longest stock length that stays 0.03 in short of
  the hole's bottom. Kraken X44 (0.25 in holes) through a 1/4 in plate: **3/8 in**.
- **Turn the motor so its holes meet yours**: the X44's face has 11 holes 30 deg apart (none on its
  local +x); for bolts at 0/90/180/270 deg turn it 30 deg. Check every bolt lands on a hole.
- **Countersinks**: size them to the library's head (#10 flat head 0.411 in): **0.421 in**, 82 deg.
- **Check on `CX fastener` lines**: each fastener's axis and seat within 0.001 in, threads showing,
  no clash except a thread in its own nut or tapped hole, one fastener per hole, a flat head where
  countersunk. Then the Properties dialog: part number and vendor came along (a gap, like the
  2 in McMaster flat head's "null", is filled with `setProperty` in our feature once looked up).
- Watch what sticks out past the plates (heads, nuts, long shanks) against the swerve modules in
  the Part Studio that holds the frame.
