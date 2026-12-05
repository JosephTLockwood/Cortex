> Research notes from 2026-12-04, written in the old Axon project: file paths and "Axon" refer to it.
> The findings still hold; `docs/capabilities.md` has the current decisions.

# FRCShaper catalogue (researched 2026-12-04)

FRCShaper is a free, closed-source beta browser extension for Onshape by Ethan (FRC 7415), with
developers from 7415 and 4999. It runs in Chrome, Edge, Opera GX and Firefox. It is written for an
assistant that will drive FRCShaper through a browser to build FRC assemblies without hand-mating.

## Sources and how they were read

- **Guides** (https://www.frcshaper.org/guides). The page is a shell ("Loading the guides…"). All
  guide text, the animated demo captions and the demo pill values live in the bundle
  `https://www.frcshaper.org/js/guides.js` (405 KB). I extracted every string from it. The guide has
  33 topics in 4 sections: start, assembly, tools, partstudio. Topic ids are listed in the appendix.
  Below, "G:<id>" means the guide topic with that id at https://www.frcshaper.org/guides (the topic
  text is in guides.js).
- **Home page** https://www.frcshaper.org/ (features, FAQ "Questions", credits). There is no
  separate FAQ, docs or changelog page: /faq, /docs, /changelog, /releases, /release-notes,
  /sitemap.xml and /robots.txt all return 404.
- https://www.frcshaper.org/privacy and https://www.frcshaper.org/discord (the Discord status
  helper), plus https://www.frcshaper.org/js/dashboard.js, which holds the internal list of every
  card "line" name used for stats.
- **Chief Delphi thread** https://www.chiefdelphi.com/t/526053 (all 53 posts,
  2026-11-10 to 2026-12-01, read through the Discourse JSON). Cited as CD#n =
  https://www.chiefdelphi.com/t/526053/n.
- **Version history:** the Firefox AMO API
  (https://addons.mozilla.org/api/v5/addons/addon/frcshaper/versions/) and the Chrome Web Store
  listing.
- Things I could not read: the Discord server, where announcements and release notes moved on
  2026-11-13 (CD#29), and the private GitHub repo. The dashboard and stats pages need sign-in.

---

## 0. Core interaction model (applies to everything)

- **Select, card, Enter.** When a selection matches something FRCShaper knows (a bearing hole, two
  bolt holes, a motor mount, two pulleys), a card appears near the pointer with one *line* per
  option. The highlighted line is previewed in place as the real part. **Nothing changes until
  Enter.** (G:rules)
- **Keys on a card:** Tab or ↑↓ moves between lines. 1–9 run a line directly. Enter inserts. Esc
  closes. ← → changes the highlighted pill. Shift+← → moves between pills. Clicking a pill opens
  its list. (G:rules)
- **Pill memory:** next time, pills start where you last ran that line. A part's own size and the
  side picked by where you clicked are not remembered. (G:rules) Remembered settings arrived in
  Beta 2. (CD#15)
- **Card position:** you can drag the card, and later cards appear in the same place. A click made
  only to measure needs nothing from the card. (G:rules)
- **Errors:** only problems show a note in a corner, with a "Copy error" button. (G:rules) A user
  reported that long error notes were cut off. (CD#40)
- **Multi-select:** bolts, bearings and rivets accept several head holes on one face. FRCShaper
  places the first one and copies it to the rest with Onshape **Replicate**. Holes of different
  kinds can be filled with one Enter. (G:bolts)
- **Undo:** Ctrl+Z right after a run undoes the whole run in one step, using Onshape's own undo.
  Ctrl+Y or Ctrl+Shift+Z redoes it. The next Ctrl+Z goes back to undoing your own edits. The
  auto-assembler's card and the failure note also have an Undo button. (G:undo)
- **How it edits the document:** no Onshape REST API. It reads the page in your browser and does
  the inserting in a **hidden second copy of the Onshape page in the same tab**, and may open up to
  two more hidden copies to prepare parts. (https://www.frcshaper.org/privacy; home-page FAQ)
  Side effect: phantom or flashing copies of your own avatar in Onshape's collaborator bar, caused
  by background readers of sketches. The developer is looking for an alternative. (CD#47–49)
- **Background part prep:** opening a document triggers library reads so that the first insert is
  quicker. The "Get parts ready in the background" setting turns this off. (privacy)
- **Part sources:** FRCDesignLib (MKCad) for almost everything, Onshape standard content for metric
  bolts. (home-page FAQ) Library updates are picked up automatically (part search checks once a
  day). (G:part-search, privacy)
- **Where cards appear:** cards are for Assemblies. Part Studio cards cover Robot shaft, Robot
  spacer, Robot nut strip, Robot frame and Origin Cube. The A key works only in an Assembly, and
  never while typing or inside an Onshape dialog. (G:part-search)
- **Lock a part:** the lock at the right of a card's key bar stops that part from raising cards.
  Alt+click shows the card anyway, with an unlock button. A lock applies to one part in one tab,
  and Settings → General lists all locked parts. (G:lock)
- **Shift+J** hides or shows the cards. Shift+A, part search and the theme still work while cards
  are hidden. (G:quick)

## 1. Keyboard shortcuts (defaults; all can be rebound in Settings → Shortcuts)

| Key | Action | Source |
|---|---|---|
| Enter / Tab / ↑↓ / 1–9 / Esc | card: insert / next line / run line n / close | G:rules |
| ← → , Shift+← → | change pill value / move between pills | G:rules |
| A | part search (Assembly only) | G:part-search |
| Shift+A | auto-assembler (also the "Auto-assemble" button in the popup) | G:auto |
| Shift+L | Assembly check (press again to close) | G:assembly-check |
| Shift+F | Tidy tree | G:tidy |
| Shift+K | quick settings (on/off, theme, accent) | G:quick, G:theme |
| Shift+J | cards off/on | G:quick |
| Shift+B | ReCalc/AmbCalc window (one demo caption says "The C key") | G:calculator |
| Ctrl+Z / Ctrl+Y (⌘Z / ⌘⇧Z) | undo / redo a whole run | G:undo |
| Alt+click | card on a locked part | G:lock |

Rebinding: keys the browser needs (Ctrl+C, Ctrl+T…) and keys already taken by another command are
refused. You are warned when Onshape also uses the key. (G:quick) Known bug: Shift+F did nothing on
Opera GX (Windows) and on Chrome for Mac, while the tidy function ran from Shift+L instead (CD#34,
2026-11-14). No fix was announced.

---

## 2. Assembly actions

All of these happen in an Assembly. "Line" means an option on the card. Line names come from
dashboard.js and the guides.

### 2.1 Bearings, retainers, shafts, shaft end screws (G:bearings)

- **Trigger, bearing:** click the **edge of a 1.125" hole**, which gives a 1/2" hex bearing, or a
  **0.875" hole**, which gives a 3/8" hex bearing. Click the edge on the face where the **flange**
  should sit. Clicking the edge on the inner face of a plate puts the flange inside. Clicking the
  bearing face (not only an edge) also works since Beta 2. (CD#15)
- **Tolerance:** a hole cut for a hand press fit (1.127") is still recognised. Settings → Hole sizes
  sets how far off a hole may be. This was added in Beta 2 after CD#13 and CD#14 (2026-11-12). No
  default value is published.
- **Retainer:** if the plate has a retainer's two #10 holes round the bearing hole, the first line
  is **Bearing + retainer**: WCP's retainer is bolted on with Nylock nuts. ↓ or Tab gives the
  bearing alone. For a bearing that is already in, click it, then a #10 hole beside it ("Bearing
  retainer"). The retainer maker follows the order in Settings → Makers.
- **Several holes on one face:** one bearing goes in, and a Replicate copies it to the rest.
- **Round bore:** for a lathed 1/2" round shaft end, set the bearing line's **Bore** pill to Round,
  which gives a 0.500" round-bore bearing. This was requested in CD#13.
- **Shaft:** click the **bores of two bearings on one axis**, or two holes. You get a WCP hex shaft
  exactly as long as the distance between the two edges, with a **#10-32 shaft end screw in each
  end**.
- **Bearings + shaft:** click two empty bearing holes on one axis, in two plates. It puts a bearing
  in each and the shaft through both. The **End screws** pill leaves the screws out.
- **Past bearings** pill: the shaft sticks out past each bearing by the same amount, from 1/4" to
  2". The default is Flush. Use it for a cantilevered pulley or wheel.
- **Shaft end screw afterwards:** click the hole in the end of a hex shaft that has no screw. The
  first line is "Shaft end screw". This also works on your own Robot Shaft parts, meaning anything
  shaped like a 1/2" or 3/8" hex shaft. It was missing at launch (CD#10–11) and added in Beta 2
  (CD#15). A report that it did not recognise the tapped hole of a FeatureScript Robot Shaft
  (CD#27, 2026-11-13) is now covered by the guide's statement.
- **Shaft ending at a #10 hole** stops at the plate, and a bolt goes through the plate instead.

### 2.2 Bolts and nuts (G:bolts, G:part-options)

- **Trigger:** click the head's hole edge, then the far hole, face or edge, in that order. FRCShaper
  measures the distance and picks the stock bolt that reaches through a Nylock nut. If there is a
  gap between the parts, the bolt line can add a spacer cut to fit (↓ picks the line with the
  spacer). Only lines that can reach are shown.
- **Single hole:** "Fastener through this hole" works out the rest from what lines up behind the
  hole.
- **Size comes from the hole:** #4-40, #8-32, #10-32 or 1/4-20. Countersunk holes get flat heads.
  **Tapped holes get a bolt with no nut.** No hole diameters for these sizes are published.
- **Lines** (from dashboard.js), each in Button, Countersunk and Socket form: `<size> Bolt + Nylock
  nut`, `Bolt into a tapped hole`, `Bolt to plane + Nylock nut`, `Bolt + spacer + Nylock nut`,
  `Bolt to plane + spacer + Nylock nut`, and for #10-32 also `Bolts + standoff` and `Bolts to plane
  + standoff`. Metric versions exist for M3, M4, M5, M6 and M8.
- **Pills:**
  - **Head:** Button (default) or Socket. No setting needed. (CD#43–46: one user saw no Head pill,
    and the developer was investigating.)
  - **Washer:** #10-32 and 1/4-20 only. None (default), Head, Nut or Both. Uses FRCDesign flat
    washers, 0.03" for #10 and 1/16" for 1/4"; the bolt is chosen longer to match. Flat heads take
    a washer only under the nut.
  - **Nut:** Nylock or None. Use None for a tapped part or a heat-set insert.
- **Change an existing bolt:** click any face or edge of a placed bolt. The **Length** pill offers
  stock lengths, or only the lengths in stock. The bolt keeps its mates, the head stays put and the
  shank changes from the tip. This also works on bolts inserted by FRCDesign's own inserter.
  Replicated bolts change together: click the first one (the one the Replicate copies).
- **Metric:** "Metric bolts" in Settings → Bolts & gears is off at first. A hole that fits both
  offers both lines, and the auto-assembler picks imperial. NEO 550 M3 holes always get M3 bolts.
  Bug: metric mode put M5 bolts in Kraken X60 #10-32 holes (CD#35, 2026-11-14). The developer
  promised to make COTS parts keep imperial bolts (CD#36).
- **In stock:** Settings → Parts → In stock marks the bolt, spacer and standoff lengths the team
  lacks, and FRCShaper then uses the next longer length. Added in Beta 2. (CD#15)
- **Other options in Settings → Bolts & gears:** thin Nylock nuts and pocketed gears (these change
  the part a line puts in) and 10 DP gears. (G:part-options)

### 2.3 Spacers and standoffs (G:spacers)

- **Hex shaft spacer:** click a bearing's bore or a spacer's edge. The **Length** pill gives stock
  WCP lengths.
- **Two edges on one hex shaft**, whatever they belong to (bearing face, gear face, two gears):
  "Fill the gap with hex spacers" stacks stock lengths to the nearest 1/32" under the gap.
- **Bare stretch of hex shaft** (between gears or out to the end): "Fill the shaft with hex
  spacers". Spacers between two edges are offered only along a shaft that already exists.
- **Between plates:** click two holes facing each other.
  - The bolt line adds a round spacer cut to the gap.
  - "Spacer between 2 edges" is the spacer alone, in #10, #8, #4-40, 1/4-20 or M3–M8.
  - "Bolts + standoff" adds a #10-32 standoff with a bolt at each end.
  - "Standoff between 2 edges" and "Standoff to plane" also exist (dashboard.js).
  - A single #10 hole with a gap behind it offers "Standoff through this hole".
- **Change length:** click a placed hex or round spacer. The end against the part it sits on stays
  put, and anything stacked on the other end moves with it. A spacer copied by a Replicate cannot
  change length on its own.
- **Limits:** spacers come in fixed imperial stock sizes. A user with a 9 mm gap got three imperial
  spacers (CD#35). The developer planned to switch to FRCDesign's configurable spacer (CD#36). The
  current guide still describes stock stacks for hex spacers and spacers "cut to fit" between
  plates. The auto-assembler adds spacers between plates by itself.

### 2.4 Blind rivets (G:rivets)

- **Trigger:** click the hole on the plate's **outer face** (where the rivet head goes), then the
  matching **edge on the inside of the tube wall**. FRCShaper measures the stack and picks the grip.
- **Size from the hole:** 1/8", 5/32" or 3/16". Rivets are offered only when the parts touch and
  are up to 3/8" thick together. Lines: `<size> Rivet` and `<size> Rivet to plane`.
- The auto-assembler rivets plates lying on tubes. Thick gearbox plates get bolts instead.

### 2.5 Replicate and linear pattern (G:replicate)

- **Add holes to a Replicate:** select a replicated part together with new hole edges, then choose
  "Add selected edges to Replicate". The new copies are previewed first. Selecting the part alone
  opens the Replicate with its edge list ready. Clicking a single hole that the part fits also
  joins it.
- **Linear pattern:** select **at least two parts, then a straight edge**. Pills:
  - **How many**, counting the original.
  - **Apart**, starting at flush.
  - **Way**.
  - "Fill the edge" spreads copies to the end of the edge.
  It fills in Onshape's own Linear pattern and checks the direction.

### 2.6 Wheels (G:wheels)

- **Trigger:** click the **outer edge of a 1/2" or 3/8" hex shaft spacer**. To put a spacer on
  first, see 2.3.
- **Wheel line pills:** wheel type (Colson, Flex, Stealth, compliant, mecanum, omni, Swyft, REV
  ION, Thrifty vectored), size, and tread. Tread starts from the wheel hardness in Settings → Wheels
  & swerve. Mecanum and vectored wheels get the right hand for their corner.
- Select four spacer edges to put a wheel on each.
- The auto-assembler adds wheels for wheel-sized circles in the master sketch.

### 2.7 Swerve modules (G:swerve; demo in guides.js) — important

- **Trigger:** in an Assembly, **click the two frame tubes at a corner, anywhere on each tube**.
  The guide defines a swerve corner as two tubes **at right angles whose ends stop short of the
  corner**, leaving a gap for the module.
- **The line appears only when a module's bolt holes line up with holes in the tubes.** In the
  guide's words, the Swerve module line appears when the module's bolt holes "line up with the
  tubes' holes". If there is no line, either the tube holes match no module, or the tubes meet with
  no gap. (G:swerve)
- **What it inserts and mates:** the module's **plate sits on the tubes' tops**, held by **two of
  their holes** with a **Revolute + Cylindrical** mate pair. (Demo caption, guides.js)
- **Pills, with demo defaults:**
  - Maker: SDS, WCP, REV or Thrifty
  - Type: MK4n in the demo; L1+/L2+/L3+ are drive ratios
  - Drive Motor: Kraken X60
  - Steer Motor: Kraken X60
  - Wheel: "Billet (Simplified)"
  - Drive Ratio: L2+ (menu L1+, L2+, L3+)
  - L Plate Configuration: "Below Frame"
  - Encoder: CTRE CANcoder
  - Module Type: A
  These look like the configuration inputs of the FRCDesignLib module. The **side** (A/B or
  Left/Right) is picked from the corner so the frame comes out symmetric. The card previews the
  module you used last.
- **Model detail:** Settings → Wheels & swerve picks Simplified (the default), Full detail or Block.
- **Demo geometry:** two `Tube 2"x1"x10"` parts in a "Frame" folder. Inserted part: "SDS MK4n
  <1>". The done note reads "SDS MK4n on the frame (side A)".
- **MK5n:** **not mentioned anywhere** in the guides, the bundle strings, the Chief Delphi thread
  or the store listings. The Type list is probably the FRCDesignLib module's configuration list,
  but MK5n support is **unverified**. Check the Type pill live.
- **Why it would silently do nothing on plain extruded 2x1 boxes:**
  1. **No holes.** The trigger needs bolt holes in the tubes that match a module's pattern, and the
     module is mated by two tube holes. A plain extruded box with no #10 holes, or with holes that
     don't match the module's plate pattern, gives no line. This is the most likely cause.
  2. **No gap at the corner.** If the rails meet, or overlap at the corner, there is no line.
     Rails that stop short of the corner, as in SDS's MK5n layout, should satisfy this part.
  3. **Tube detection.** The guide never says the tubes must be WCP punched tube or come from the
     Robot frame feature. It only says "tubes" with holes. The demo uses FRCDesignLib-style tube
     parts named `Tube 2"x1"`. Tidy tree recognises frame parts by name keywords (box tube, punch
     tube, extrusion, channel), and FRCShaper's hardware recognition is often name and keyword
     based (see the Tidy "rivet" bug, CD#53). So a part named like a tube may matter, but this is
     not documented.
  4. **Orientation.** The module plate sits on the tubes' **tops**. In the demo both tubes have the
     same height and the module goes on the top face. The guide does not say whether 2x1 must be
     on edge or flat. The holes must be on the face the module plate bolts to.
  5. Cards must be on (Shift+J), and the part must not be locked.
  - **Fix for an Axon-style frame:** make the rails with the Part Studio **Robot frame** tool (2.13).
    Clicking a solid 2x1 block turns it into WCP punched tube with holes starting 0.5" or 0.25" from
    the end, and the block is deleted. Alternatively, put the SDS MK5n guide's hole pattern into
    the rail tops so they match the module.

### 2.8 Stub rollers (G:stub-rollers)

- **Trigger:** click a #10-32 hole on one side, then the matching hole on the other side. They must
  be on one axis and **at least 4.5" apart**.
- **Inserts:** a WCP dead-axle roller hub on each hole, fastened by its stub shaft, and a **1.25"
  round tube** between them, shoulder to shoulder. Line: "Stub roller between two holes".
- Clicking two hubs puts a **15 mm belt** on their 20T pulleys.
- The auto-assembler never adds stub rollers.

### 2.9 Motors and planetaries (G:motors)

- **Trigger:** click the **middle hole** of a motor mount, then **one #10-32 hole of its bolt
  circle**. The distance tells FRCShaper which motors fit, and each fitting motor gets its own
  line.
  - **Kraken X60: 2" bolt circle. Kraken X44: 1.375" bolt circle.** In the demo, the Falcon 500 and
    NEO Vortex lines are described as having a 6-hole bolt circle.
- **Motors available:** Krakens are on at first. Falcon 500, NEO 2.0, NEO Vortex, NEO 550, Minion
  and Thrifty Pulsar 775 are in Settings → Motors, which also sets the order the auto-assembler
  picks from.
- **Placement:** the motor goes on the outside of the plate, with its holes lined up with yours.
  The auto-assembler turns motors so their wires point down where it can.
- **Motor on spacers:** click the plate's middle hole, then a bolt hole on top of a spacer. The
  motor sits on the plane of the second hole.
- **Planetary:** motors on a **2" circle** also get a "<motor> + planetary" line, such as "Kraken
  X60 + planetary" or "Kraken X44 motor + planetary" (dashboard.js lists one for every motor).
  Pills:
  - **Gearbox:** REV MAXPlanetary (demo default) or WCP PlanetaryX.
  - **Stage 1/2/3:** a ratio each (demo 3:1, then 4:1 and 5:1), or None.
  The gearbox goes on the plate and the motor on the gearbox.
- **Swap a motor:** click a placed motor. "Swap this … motor" has a **For** pill listing the other
  motors that fit the same holes. The old motor and whatever is on its shaft are removed.
- **Pinion:** click a placed motor. If a master-sketch circle is on its axis, FRCShaper offers the
  pinion that fits the shaft (SplineXS, Falcon spline or 8 mm keyed; the demo shows a WCP SplineXS
  pinion, 8–16T), placed in the sketch plane. Otherwise "Add motion part" / "Pinion, pulley or
  sprocket on the motor" offers Kind, Teeth and Offset up the shaft, with motor shaft spacers and an
  end screw if needed. A motor's existing pinion gets a "Change this …" line instead. (G:gears)
- **Bug:** a Kraken X44 auto-assembled on an FRCDesign bearing plate (#10, 0.118" thick) got a
  Revolute **and** a Cylindrical mate. That overdefined the assembly, and the note said the top hole
  ended up 30° off (CD#40, 2026-11-15). The user's workaround was to delete the Cylindrical mate.
  No fix was announced in the thread.
- **Bug:** the preview showed the motors correctly, but the build flipped them (CD#7, 2026-11-10).
  The plan card now has a per-motor **Flip** button (G:auto).

### 2.10 Gears, pulleys, sprockets (G:gears)

- **From the master sketch:** draw circles in the sketch. A 20 DP gear's circle is teeth ÷ 20
  inches across. A pulley or sprocket is drawn at its pitch diameter. Click a **bearing or shaft
  edge on a circle's axis** and the card offers that part. Gears are turned so their teeth mesh,
  and parts shift along the shaft to clear plates and bearings. Lines:
  - "Gear, pulley or sprocket from the master sketch"
  - "Gear of the other pitch…"
  - "Wheel from the master sketch": a wheel-sized circle that meshes with no gear. The wheel goes
    where the shaft runs out past the frame.
- **Any size, no sketch:** click a circular edge or the flat face of a hex spacer or hex bearing.
  "Add motion part" pills:
  - **Kind:** 20 DP or 10 DP gear, 9 or 15 mm HTD pulley, #25 or #35 sprocket.
  - **Teeth:** sizes your makers make.
  - **Offset:** from the face; with Spacers on, hex spacers fill the gap.
  - Gears mesh with any gear they touch.
  - If a belt or chain is already on that shaft, Offset starts at "On the belt" / "On the chain".
- **Custom sizes:** a size no maker makes (27T pulley, any 15 mm pulley, 31T sprocket) comes from
  FRCDesign's custom configurable 3D-printed pulley or sprocket. "FRCDesign custom" is listed last
  in Settings → Makers unless you move it up.
- **Pulley Width** pill: 9 mm or 15 mm. One pill since Beta 2.
- **3/8" hex:** on a 3/8" spacer or bearing, the Kind pill also offers each 1/2" part "on a 1/2"
  hex adapter", held together by a Group. The adapter maker is set in Settings → Makers → 3/8" to
  1/2" hex adapters (WCP 1/2" long, or AndyMark 1/2" or 1" long). Shift+A puts 1/2"-only sizes on an
  adapter.
- **10 DP:** WCP's only 10 DP size is 10T, which shares the 1" pitch circle of a 20T 20 DP gear.
  The setting turns such circles into the 10 DP gear.
- **Resize or move a placed gear, pulley or sprocket:** click it.
  - The **Resize** pill changes the size, and any belt or chain round it is refitted.
  - On a hex shaft, the **Move** pill slides it 1/16" to 2" or swaps it with the gear beside it,
    and touching spacers are restacked. Spacers that other parts hang from, or that a Replicate
    copies, stay put.
  - You get a warning with the mismatch if the gear no longer meshes.
  - Moving a gear that carries a belt or chain is not offered.
- **Your own (printed) gears:** name the part with its teeth ("Printed Gear 36T", "Spur 24 teeth",
  optionally "20 DP" or "Mod 1"). The Assembly check then tests its mesh, and Tidy files it under
  Gears. Requested in CD#28.
- **Makers missing at the time of the thread:** TTB 11T pinion pulleys (CD#43) and a 3D-printed
  HTD5 maker (CD#42; FRCDesign custom now covers this).

### 2.11 Make the gears turn (G:gear-turn) — experimental

- Turn it on in Settings → General → Make the gears turn, then press the popup button "Make the
  gears turn".
- Each shaft with its gears, pulleys and spacers, and each motor's pinion stack, becomes one
  **Group on one Revolute mate**. Every mesh, belt and chain gets an Onshape **Gear relation** by
  tooth count. Dragging any gear turns the train at its real ratios.
- Placed parts are normally **Fastened**. Running the tool again adds only what is new.

### 2.12 Belts and chain (G:belts)

- **Belt:** select **two pulleys in one plane**, the first and then the second. FRCShaper picks the
  nearest whole tooth count for their distance and wraps the belt round both.
  - 15 mm pulleys and stub roller hubs get a 15 mm belt.
  - **⚠ if no belt fits within 0.010"**, and the line shows how far off it is.
- **Chain:** select two sprockets of the same chain size (#25 or #35). FRCShaper picks the even link
  count that fits best and **warns if none fits within 0.020"**.
- Refusal messages in the bundle cover two sprockets that take different chains, a hub's 15 mm
  pulley next to a 9 mm one, and parts that are not in one plane (with the axial offset).
- The master-sketch popup also warns about belts and chains that don't fit.

### 2.13 Nut strips (G:ps-frame / nut strip topic)

- In an Assembly, click **two #10 or #8 holes on one face that are a whole number of 1/2" apart**.
  The "#10-32 nut strip" or "#8-32 nut strip" line puts in FRCDesign's WCP nut strip, as long as it
  needs to be (holes 2" apart take a 2.5" strip). It goes on the face you clicked, with its holes on
  yours, and is mated by them. The demo uses a tube's top face.

### 2.14 Part search (A key) (G:part-search)

- Press **A** in an Assembly with nothing selected. Type the part the way you would say it ("20t
  gear", "1/2 hex bearing", "1/2 round bearing 1.125 OD", "10-32 x 1.5"). 1/2, .5 and 0.500 count as
  the same size.
- It searches the whole FRCDesign library: WCP, REV, AndyMark, TTB, **SDS**, VEX and more,
  including swerve modules and electronics.
- **Placement:** the part goes in where the **cursor was when A was pressed**. **If a circular edge
  is selected first, the part is also mated to it.**
- **Pills:** the line shows the part's configuration as pills (like Onshape's Insert dialog).
  "+ more" shows the rest, and you can type into numeric fields. Enter inserts through Onshape's own
  insert.

### 2.15 Auto-assembler (Shift+A) (G:auto, G:master)

- **Input:** an Assembly of **plates**, structure only. The demo has a 1×1 frame and two plates
  with bearing, motor and bolt holes. You need **no selection**.
- **What it reads:** the holes and the master sketch.
  - Bearing holes: 1.125" or 0.875", with tolerance.
  - Motor centre plus bolt circle.
  - #10 retainer and bolt holes.
  - Circles in the master sketch: gears by DP size, pulleys and sprockets by pitch circle, wheels.
- **What it plans:** bearings, shafts, gears, pulleys, sprockets, motors, wheels, belts, chain,
  bolts and spacers. Plates lying on tubes get rivets. The plan card lists everything, previewed in
  place.
  - Open a row to leave out single parts.
  - **Motors** row: a **Flip** button puts a motor on the other face, with its shaft the other way.
  - **Belts** row: untick belts, or tick another pulley pair that works. A 15 mm pulley with room
    for two 9 mm belts has a **Split** button.
  - Enter builds, and the card ticks off each job. Esc cancels.
- **Output:** new parts go into **folders by kind, with mates hidden**. The card ends with what it
  placed and an Undo button.
- **Settings → Auto-assembler** sets what the plan card starts with, for example:
  - **Split 15 mm pulleys**.
  - **Shaft end screws** on or off (added after CD#23–24).
  - Whether colliding parts are placed with a warning instead of being skipped.
- **What it skips, and why:**
  - A bolt, spacer or shaft that would **run into another part, or into a plate with no hole
    there**, is left out and named in a note. Intersection checking was added in Beta 2 after
    CD#14.
  - It **never adds stub rollers** (G:stub-rollers).
  - **Washers:** it puts in none, and keeps button heads (G:part-options).
  - **Imperial wins** when a hole fits both imperial and metric.
  - In FTC mode it **never places motors**, and it does not fill the hole patterns of goBILDA
    channel or plate (G:ftc-mode).
- **Per face:** select a face and use "Auto-assemble this face", or "Customize: auto-assemble this
  face…" (dashboard.js).
- **Scope and limits (developer):** it uses hand-coded rules and was mainly tested on simple
  FRCDesign gearboxes (Stage 1B, Exercise 3). Complex CAD benefits more from the per-click cards
  (CD#1, CD#8). Cantilevered shafts were poorly recognised (CD#7); use the **Past bearings** pill.
- **Master sketch** (G:master):
  - Pick it once per Assembly in the toolbar popup under "Master sketch". You can tick several,
    including Derived ones, and they are read in the background even from Part Studios you have not
    opened.
  - If you pick nothing, it defaults to the sketch most likely to be the master (CD#44).
  - Popup status: **Up to date / Not finished yet / Out of date**. The button
    (Auto-assemble / **Update Assembly**) adds what is missing. One Ctrl+Z undoes an update.

### 2.16 Assembly check (Shift+L) (G:assembly-check)

- **Checks:**
  - broken mates
  - gears that don't mesh, including named printed gears
  - **bolts with no nut, or too short for it** (demo note: no nut, and no threaded hole where the
    bolt ends)
  - nuts with no bolt
  - holes slightly out of line
  - doubled parts
  - belts and chains that don't fit
  - the Assembly behind its master sketch
  - parts not in folders
- **Each row:**
  - **Show** selects the parts involved.
  - A one-click fix: **Edit** (opens the mate, Replicate or master sketch), **Redo** (re-inserts a
    bolt or nut correctly), **Delete** (stray or doubled part), **Update**, **Auto-assemble** or
    **Tidy tree**.
  - It checks again after the fix.
- **Bug:** a mate still being created (before both entities are picked) was reported as broken
  (CD#38, 2026-11-15). The developer said he would fix it.

### 2.17 Tidy tree (Shift+F) (G:tidy)

- Files every top-level bolt, nut, bearing, shaft, spacer, gear, pulley, sprocket, belt, chain,
  motor and wheel into a folder for its kind. Box tube, punch tube, extrusion, channel, gussets and
  tube plugs go in **Frame**.
- **Mates are hidden**, and clashing mate names are renumbered. Folders you made, parts already in a
  folder and mates you named are left alone. When there is nothing to file, a note says so.
- Folder names are set in Settings → Assembly tree.
- **Matching is by name keywords.** Bug: "drivetrain" contains "rivet", so a drivetrain
  sub-assembly went into the fastener folder (CD#52–53, 2026-12-01; "fixed in the next update").
  Name sub-assemblies carefully.

### 2.18 Other tools

- **Calculator** (Shift+B): ReCalc (reca.lc) or AmbCalc (ambcalc.com) in a floating window that
  also works during sketching. The default is set in Settings → General → Calculator. (G:calculator)
  ReCalc embedding on Firefox was blocked at launch and fixed by jtrv (CD#22). AmbCalc was added
  after CD#20–24.
- **FRCShaper AI:** a chat button on Onshape's left bar. It uses your own Anthropic API key, stored
  encrypted in the browser (Settings → AI).
  - In a Part Studio it makes real features (sketches, extrudes, holes, patterns, custom
    FeatureScripts).
  - In an Assembly it selects holes and runs FRCShaper's lines and the auto-assembler, and can
    delete instances.
  - It shows a plan first (Do it / Change / Cancel), and "Undo all" takes back the last request.
  - It is relevant to a browser-driving assistant, but needs the user's key. (G:ai)
- **Version changes:** the Versions panel shows +N, ~N and −N counts, and opening a version colours
  its parts in 3D. The comparison runs in a hidden copy, and nothing changes. (G:versions)
- **Themes** (Shift+K), Theme builder, smooth zoom, trackpad gestures, sketch auto-naming, and
  Discord status (needs a Windows helper download). (G:theme, G:quick,
  https://www.frcshaper.org/discord)
- **Stats and friends:** active CAD time and streak. Per-document stats are end-to-end encrypted.
  (G:stats) One user objected to the tracking (CD#30); the developer promised a full opt-out
  (CD#32).

## 3. Part Studio tools (G:ps-shaft, G:ps-spacer, G:ps-frame, G:origin-cube)

None of these needs the FeatureScript in your toolbar; FRCShaper adds it if missing. They fill in
FRCDesign's FeatureScripts (by Alex Kempen) and check the result against Onshape's preview.

- **Robot shaft:** click two circular edges (the holes the shaft passes through), first then
  second. Lines: "1/2 Hex shaft between 2 edges" and "3/8 Hex shaft between 2 edges". It fills in
  start, end, size and direction.
- **Robot spacer:** click a #8, #10 or 1/4" hole in each of two parts on one axis (either end of
  each hole). The spacer runs from one facing side to the other.
- **Robot nut strip:** click two #10 or #8 holes on one face, a whole number of 1/2" apart. The
  strip runs 1/4" past the first hole and on to the next 1/2" past the last.
  - The side is set by the face whose edges you click: the outer face of a tube wall puts the strip
    on the tube, and the inner face puts it inside the tube under the wall.
  - The **Size** pill gives 1/2" or 3/8" (3/8" for #10-32 only).
- **Robot frame:**
  - **Lines:** select **two or more sketch lines** and pick a tube size (lines "Robot frame: 1x1 /
    2x1 / 2x2 tube"). This puts WCP punched tube along each line. One line alone offers nothing.
  - **Block:** or click a **solid 1x1, 2x1 or 2x2 block** (the part or a face of it). The tube goes
    exactly where the block was, and the block is deleted.
  - **Pills:** **Wall** gives 1/16", 3/32" or 1/8" (2x2 only in 1/16" and 3/32"). The hole start
    line choice gives 0.5" or 0.25" from the end.
  - Each line gets its own editable Robot frame feature.
  - **This is how to give plain 2x1 boxes the hole pattern** the swerve tool needs (see 2.7).
- **Origin Cube:** click the origin of a Part Studio that has no Origin Cube. A 2" cube goes in at
  the very top of the feature tree, and the rollback bar is restored.

## 4. Settings map (from the guide text)

- **General:**
  - on/off master switch
  - Cards (Shift+J)
  - FTC mode, and Experimental → FTC
  - Make the gears turn
  - Calculator (ReCalc or AmbCalc)
  - Zoom
  - Sketches and features naming
  - Discord status
  - list of locked parts
  - "Get parts ready in the background" (privacy page)
- **Parts → In stock:** bolt, spacer and standoff lengths you don't have.
- **Hole sizes:** recognition tolerance.
- **Bolts & gears:** metric bolts, thin Nylock nuts, pocketed gears, 10 DP gears.
- **Motors:** which motors are on, and the order the auto-assembler picks from. Krakens are on by
  default.
- **Makers:** maker order for retainers, gears, pulleys, sprockets and end screws, "FRCDesign
  custom" (last), and the 3/8"→1/2" hex adapter maker.
- **Wheels & swerve:** wheel hardness (sets the default tread), and swerve model detail: Simplified
  (default), Full detail or Block.
- **Auto-assembler:** plan defaults, Split 15 mm pulleys, Shaft end screws, and placing collisions
  with a warning.
- **Assembly tree:** folder names, or folders off.
- **Features:** turn off individual lines (for example "Auto-assemble this face"), tools, keys,
  popup buttons, auto-notes and FRCShaper AI.
- **Shortcuts:** rebind keys, trackpad gestures.
- **Appearance / Theme builder / Account / AI:** look, account and API key.

## 5. Known bugs, limits and versions

| Date | Issue | Status | Source |
|---|---|---|---|
| 11-10 | Motors flipped in the build compared with the preview; cantilevered shafts not inferred | Flip button and Past bearings pill now exist; the auto-assembler is still rule-based | CD#7–8 |
| 11-11 | No shaft end screw after the fact | Added in Beta 2 (11-12) | CD#11, CD#15 |
| 11-12 | 1.127" bearing holes not recognised; no 0.5" round-bore bearing | Hole size tolerance (Beta 2); Bore pill (in the guide) | CD#13, CD#15, G:bearings |
| 11-12 | Auto-assembler places parts that collide | Intersection checking in Beta 2; skipped parts named in a note | CD#14–15, G:auto |
| 11-12 | Beta 2 slowed things down badly | Fix pushed the same day | CD#26 |
| 11-13 | Robot Shaft tapped hole not recognised for an end screw | The guide now says Robot Shaft parts work | CD#27, G:bearings |
| 11-14 | Shift+F did nothing (Opera GX, Chrome on Mac) | No fix reported | CD#34 |
| 11-14 | Metric mode put M5 bolts on a Kraken X60 | Developer: COTS parts will keep imperial bolts | CD#35–36 |
| 11-14 | Spacers only in imperial stock stacks | Planned switch to FRCDesign's configurable spacer | CD#36 |
| 11-15 | Mate being created flagged as broken | "I'll get that fixed" | CD#38–39 |
| 11-15 | X44 on a bearing plate got a Revolute and a Cylindrical mate (overdefined); "30° off" note | Not answered in the thread | CD#40 |
| 11-15 | Error notes cut off | Suggested change only | CD#40 |
| 11-17 | Bolt Head pill missing for one user | Developer investigating | CD#45–46 |
| 11-18 | Phantom or flashing own-avatar icons (background readers) | FRCShaper tries to hide them; alternative being sought | CD#47–49 |
| 12-01 | Tidy filed "drivetrain" under fasteners (contains "rivet") | "Fixed in the next update" | CD#52–53 |

- **Beta 2** (2026-11-12, CD#15) added: Firefox support, washers, spacer length change, shaft end
  screw by tapped hole, gear offset change, gap fill, belt/chain-aware offsets, single width pill,
  remembered configs, bearing face clicks, auto-assembler intersection checks, smarter search, In
  Stock, tolerance setting, cards switch, per-document stats, migration to the new FRCDesign
  fasteners, FTC mode with every tool, and a fix for transparent or isolated mode breakage.
- **Latest version:**
  - **0.321.2**: Firefox AMO file dated 2026-12-04T00:20Z; Chrome Web Store "0.321.2 beta",
    updated **December 3, 2026**, 609 users, 31.37 MiB.
  - The website footer shows **v0.32.0**.
  - Earlier AMO versions:
    - 0.221.0 (11-08)
    - 0.250.3 to 0.250.5 (11-12/13)
    - 0.258.3 (11-14)
    - 0.275.2 (11-16)
    - 0.292.0/0.292.3 (11-23/24)
    - 0.298.1 (11-24)
    - 0.311.0 (11-30)
    - 0.320.6 (12-03)
  - AMO publishes no release notes; they are on Discord (not readable).
- **Not supported or unknown:**
  - Safari support is in progress (CD#51).
  - The extension is not open source (CD#32).
  - Standard-content bolts in place of FRCDesign ones were requested (CD#25), with no answer.
  - Churro standoffs were requested (CD#43).
  - MK5n swerve support is unconfirmed.

## 6. Notes for a browser-driving assistant

- Every action is "select in Onshape's 3D view, then read the card, then Enter". Read the card's
  lines and pills before pressing Enter. Lines appear **only when the geometry matches** (hole
  diameter, distance, axis, gap). A missing line means a geometry mismatch, not a need to wait.
- **Click order matters:**
  - bolts: head hole first, then the far side
  - rivets: outer hole first, then the inner wall edge
  - motors: middle hole first, then a bolt-circle hole
  - shafts and spacers: first edge, then second
  - linear pattern: the parts, then the edge
- **The face you click sets the side** for bearing flanges, nut strips and spacer stacks.
- After a run, Ctrl+Z undoes the whole run. Use Shift+L to verify and Shift+F to file.
- Inserted parts are **Fastened** (or Revolute plus Cylindrical for swerve and motors), and mates
  are hidden in folders. "Make the gears turn" changes this to Revolute mates and Gear relations.
- Pressing a key while focus is in an Onshape dialog or text field does nothing (A is ignored
  there).

## Appendix: guide topic ids (in guides.js)

- **start:** rules, ftc-mode, undo, part-search, account, theme, stats
- **assembly:** bearings, bolts, spacers, rivets, part-options, replicate, wheels, swerve,
  stub-rollers, motors, gears, gear-turn, belts
- **tools:** auto, master, calculator, ai, versions, tidy, assembly-check, lock, quick
- **partstudio:** ps-shaft, ps-spacer, ps-frame, origin-cube
