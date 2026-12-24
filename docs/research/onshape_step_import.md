# Finished mechanisms from SolidCraft into Onshape (step 2, 2026-12-23)

Both real mechanisms were written as STEP files and imported into new tabs of the work document through Onshape's own import
window. **The shapes arrive whole and in place. What makes a design editable does not.**

| | Arm drive | Belt elevator |
|---|---|---|
| File, time to write it | 1.3 MB, 0.6 s | 8.7 MB, 3.2 s |
| Bodies in SolidCraft, in Onshape | 145, 145 | 423, 423 |
| Different shapes | 46, 46 | 114, 114 |
| Count of every part number | all match | all match |
| Volume, centre and inertia of each moving group | the same to the last digit shown (Arm, Frame) | within 1 part in 50,000 (Frame, Stage, Carriage) |
| Onshape's verdict | 2 faulty parts, both stand-in frame rails | no errors |
| Tabs it made | 10 | 26 |

The counts include the stand-in frame, floor and game piece drawn around each mechanism. Positions: with one density on every
part, a shifted or turned part of any size worth noticing changes its group's centre or inertia. None did. A very small part
(a nut) moved a hair would not show.

## What gets lost

| Lost | What arrives instead | How much it hurts |
|---|---|---|
| Sizes and features | One feature, "Import 1" | You can't type a new hinge height. Change it in SolidCraft and import again |
| Joints | "Mate features (0)": nothing is held, nothing swings | Mates have to be added by hand to move it |
| Part number field | Empty. The number is the first half of the name: `WCP-0252__P (3)` | The parts list still counts right, but its Part number column is blank |
| What a bought part is | "#10-32 button screw" is gone, only the number is left | Look the number up |
| Material | None, so no weight and no balance point | Set by hand, or use SolidCraft's numbers |

Kept: every body, its place, colour and see-through setting, our own part names ("Arm plate left"), and the Arm / Frame / Stage /
Carriage grouping.

## Things to know

- Choose "Import to this document", appearances on, Y axis up off.
- The page's file input `upload-file` adds tabs. `update-element` next to it replaces a tab: don't use it. Files under 10 MB.
- Onshape's REST was still refusing reads (429) that day, so the numbers were read in the window: parts list with a Name column
  added, and Mass properties after giving every part one test material of 1 lb/in3.
- The test material ("Position check only (not real)") is still on the imported parts, so weights shown in those tabs are wrong.
- After two larger imports, small ones sat at "Uploading" for minutes and then all arrived, even those cancelled. Wait; don't retry.
- Every part of ours that repeats gets its own assembly tab, so a whole robot would add a lot of tabs. Give it its own document.

## The two faulty rails

Onshape: "Imported parts contained faults", only for the arm drive's two side rails (stand-ins for the chassis). SolidCraft
said nothing. **Cause:** their 1/2 in access holes stood 1/2 in apart, so neighbours touched along a line with no metal between.
Proven with one small file: the old rail came in faulty, the same rail with 0.49 in holes came in clean. The arm drive uses
0.49 in now. **Never let two holes just touch**: leave a wall, or overlap them.
