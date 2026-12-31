---
name: "frc-parts"
description: "Put real FRC parts into a design: motors, swerve modules, gears, wheels, bearings, shafts, tube, screws and electronics from WCP, REV, AndyMark, ThriftyBot, SDS, CTRE and Limelight, as the manufacturers' own CAD, colored and with named mounting points. Use whenever a robot design needs a bought part, a part number or a STEP file."
---

# FRC parts

`frcparts.py` beside this file has a catalog of 1,442 parts, 1,181 of them with the manufacturer's own CAD file. It needs Python 3.8 or later, and no packages. Run it by its full path, and save files in the user's project.

**Every bought part in a design is the manufacturer's file. Never redraw one.**

## Into a 3D Builds design

```
python frcparts.py add @drivebase @electronics WCP-1302 --into robot/project
```

For each part, this downloads the manufacturer's file, translates it if it isn't STEP, gives it its real colors, and writes a small file with its mounting points. Then:

1. Run `imports.add` with the list of files that it prints.
2. Use a part as it says: `use hub = assembly("rev_11_1850.asm")`.
3. Join it by a mounting point: `joint hub_seat = fixed(hub_at, hub.base)`. Never place a part by eye.

- **Groups:** `@drivebase` is the MK5n in both hands, Kraken X60 and X44, their Powerpole boards and 2x1 grid tube. `@electronics` is Systemcore, PDH, radio, main breaker, battery, signal light and Pigeon.
- **Mounting points** that most parts have: `low`, `high` and `middle` on the main axis, `flat` on the largest flat side, and `hole_1` and up. Motors have `face`, modules `mount`, `drive_motor` and `steer_motor`, electronics `base` and their plugs. The output lists them, with size, bores and hole sizes.
- **Tube and shaft** come as the manufacturer's stock, cut to length: `use rail = part("wcp_1025.part", length: 466.7 mm)`. X runs along it. `shift:` slides its holes to line up with a neighbour.
- Add all the parts of a mechanism in one go. Don't download the whole catalog.

## Find parts, or get plain files

```
python frcparts.py search bearing 1/2 hex --brand rev --json   # every word must match
python frcparts.py show WCP-0940 --json                        # links and notes for one part
python frcparts.py get WCP-0940 REV-21-1650 -o cad --json      # the same files, colored, for other CAD tools
python frcparts.py list --groups                               # what it covers
```

- Never guess a part number or a link. If a part isn't in the catalog, say so.
- "No file to download" means that no direct link was found. Give the user the product page, and ask them to attach the STEP file. List all such parts once, in one message. Or pick an equal part that has a file.
- **Colors: import only the files that `add` or `get` wrote**, never one you downloaded yourself or took from `cad/original`. Two in three of the manufacturers' files have no color, or a placeholder. The tool sets the real one, body by body, from product photos (`fits.json`), and a part it doesn't know gets the usual color of its kind (`part_colors.py`). No body comes in without one. Shapes and sizes are never changed.
- A part that still shows without its color came in some other way, or with an older version of these tools. Update them, run `add` again, and import the file as a revision.

## If a download is blocked

The sandbox may not reach the manufacturers' sites. Ask the user to allow these hosts in their network settings, and carry on with the sketch meanwhile:

`wcproducts.info`, `www.revrobotics.com`, `documents.andymark.com`, `drive.google.com`, `drive.usercontent.google.com`, `downloads.limelightvision.io`, `cdn.shopify.com`, `www.dropbox.com`

If they can't, give them each part's `cad_url` to click and attach, in one message. 

## A file from the user

Put it in `robot/cad/original`, named by its part number, such as `am-3940.step`, and run `add` as usual. This also works for the 261 parts that have no link. Those have no measured mounting points, so read their faces and holes from the file.
