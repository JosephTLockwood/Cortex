# Could we build FRCShaper's features in SolidCraft? (2026-12-23)

Short answer: most of them, yes. The core, a script that reads the holes and adds the right hardware, worked in a small
trial. The bigger job is a checked library of real FRC parts. Nothing here is on the roadmap yet.

Sources: `research-frcshaper.md` (FRCShaper's public guides), its web page and forum thread, SolidCraft 0.69.1's command
list, and SolidCraft's plugin docs. FRCShaper is "All Rights Reserved": build from what it does, never from its code.

## The trial
Two 1/4 in plates with bolt, bearing and motor holes; stand-in part shapes; bolts in 1/8 in steps, assumed in stock. The
script and designs are in `.cache/shaper_trial/` (git-ignored).

| Case | Expected by hand | Got |
|---|---|---|
| Plates 2 in apart | 4 bolts of 2-7/8 in, 4 Nylocks, 4 spacers of 2 in, 4 bearings, 2 shafts, 1 Kraken; no clash | the same |
| Plates 3 in apart | bolts of 3-7/8 in, spacers of 3 in | the same |
| One hole missing, a bar in the way | that bolt left out and named; bar in spacer, 0.04796 cubic in | the same |
| Laser file of plate A | 4 lines, 13 circles | 17 shapes |

Reading and choosing took 0.3 s, and four inserts 0.2 s. The full clash check took 36 s alone on 21 parts, and about 60 s
with another running: check only what changed, or find a faster check.

Not tried: motor bolts, real part models, joints (parts were placed, not joined), belts, gears, tapped holes, a plugin, a
student using it.

## Feature by feature
**Ready**: SolidCraft has it. **Build**: our script on its commands. **Hard**: missing, or a big job. Only the rows marked
"tried" were run; the rest is from command descriptions.

| FRCShaper | In SolidCraft | Size |
|---|---|---|
| Recognise holes | `inspect.holes`, `inspect.hole_stacks` (gaps to 0.4 in; ours matches wider ones) | Ready, tried |
| Bolts, Nylocks, spacers, lengths | Our rules; its own inch screws start at 1/4-20, so #10-32 must be ours | Build, tried |
| Bearings and shafts | Our rules and parts | Build, tried |
| Motors on a bolt circle | Our rules and parts; bolts and turning still to do | Build, part tried |
| Fill a whole assembly (Shift+A) | The rows above together, with a list to approve first | Build, small case tried |
| Rivets, nut strips, standoffs, retainers | Same method, more rules | Build |
| Same part in many holes | One part placed many times | Ready, tried |
| Part search | Our library with a search | Build |
| Gears | `gear.insert`; 20 DP is module 1.27; check the pressure angle | Ready, bore to add |
| HTD 5 mm pulleys | `pulley.insert` | Ready, bore to add |
| Belts, chain, sprockets | No command found; the length maths is simple, `featurescript/belts.fs` has ours | Build |
| Wheels, stub rollers | Parts and rules | Build |
| Make the gears turn | `joint.gear`, `joint.motion_link` | Ready |
| Frame tubes with punched holes | `frame.member`, then our hole pattern | Build |
| Swerve modules at the corners | An imported model and our hole pattern | Build |
| Gears and pulleys from sketch circles | Read the sketch, then the rules above | Build |
| Assembly check (Shift+L) | `inspect.interference` and our rules: loose bolts, short bolts, wrong belts | Build, part tried |
| Tidy tree, parts list | Named when placed; `assembly.bom` | Ready, list tried |
| Laser file | `file.export_face_dxf` | Ready, tried |
| Nesting on a sheet | No command found | Hard |
| Export to AdvantageScope | Not checked | Unknown |
| A card at the cursor when you click | A plugin can have a side panel, a dialog and picked edges; no card at the cursor found | Hard to match |
| Compare versions | `inspect.compare` | Ready, not tried |
| Several people in one design | Nothing found | Hard |

## How it would be put together
1. **Parts library**: one SolidCraft file per real part, with part number, seat and sizes, each checked against the maker's
   drawing. Shapes from the maker's STEP files, if their terms let us share them; otherwise a script fetches or draws them.
2. **Rules**: plain Python with tests, usable by Claude at once.
3. **Plugin panel** so students can click it without Claude. The plugin interface is still 0.x and may break between
   versions. A plugin can't make a feature that rebuilds itself, so changing a plate means running it again.

SolidCraft itself is MIT or Apache-2.0 and takes contributions, so missing commands could be added there.

## If we go on: the first real piece
Plates, #10-32 bolts, Nylocks, spacers, 1/2 in hex bearings and shafts, one Kraken, with real parts and a second run after a
plate changes. Then the same gearbox in Onshape with FRCShaper: compare time, mistakes and how easily a student edits it.
