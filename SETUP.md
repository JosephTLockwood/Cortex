# Setup: building a subsystem this way

For a person doing it by hand, or Claude driving the browser. Everything here costs **0 Onshape
API calls**.

## Once

1. **Onshape**: an account with your team's workspace. Make a document for the robot (or a test
   document) where you can make Feature Studios and Part Studios.
2. **Chrome + FRCShaper**: install FRCShaper from the Chrome Web Store (we tested v0.321.2). It works
   only in Chrome, through the page.
3. **FRCDesign's library**: nothing to install. Our features import FRCDesign's generators
   (Robot shaft, spacer, pulley) and FRCDesignLib's Part Studios by version; the import lines are
   in the `.fs` files and `docs/pins.md`.
4. **Python** (only for the calculators): install `uv`, then `uv run pytest` in this folder.
5. **Claude only**: run `uv run python tools/fs_serve.py` while working, so the page can fetch the
   `.fs` files and `tools/onshape_page.js`.

## Each subsystem

1. **Numbers first**: ratios and centres from `cortex/calc` (e.g. `belts.belt_for("HTD", 16, 30, 50)`),
   stock lengths from WCP, the stack-up along each shaft. Size every gap to stock.
2. **Feature Studio**: create one, paste the subsystem's `.fs` (start from `placer_test.fs` or
   `intake_low_shooter.fs`), click **Commit**. Library imports: toolbar import icon, "Other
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
   contacts, and the API counter (cad.onshape.com/user/developer) is unchanged.

## Writing a placer call

See `featurescript/placer_test.fs`:
- Generators: make a mate connector on the axis (owned by a helper body), call
  `Shaft::robotShaft` / `Spacer::robotSpacer` with **every** input (they have no defaults when
  called from code), delete the helper. Robot pulley is centred on its connector and makes a
  printable pulley: use the library pulley instead.
- Library parts: `newInstantiator`, `addInstance(inst, NS::build, { "configuration" : {...},
  "transform" : toWorld(coordSystem(origin, xAxis, zAxis)) })`, then `instantiate` once. A list
  configuration value is `NS::<input id>_conf.<option id>`; checkboxes are booleans. The part
  frames (where the face and axis are) are in `docs/pins.md`.
