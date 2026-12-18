# A shooter concept, to copy

Copy to `featurescript/concepts/<name>.fs`, set the import to the current library version (`docs/pins.md`), then
replace every number with the game's (`brief --game <id>`, the pack's `field/markers.yaml` and `pieces/`). Robot
frame, inches: x forward, y left, z up. Field frame for the stand and target: metres. Keys left out take
`cxConceptDefaults()` (`featurescript/archetypes/archetypes.fs`), which are REBUILT 2026's: set the game's own
`target`, `piece`, `heightMax`, `extMax`, `preload` for any other game.

```
FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");
export import(path : "37cb9ebabbd2a1ca1883ba26/<version>/261b42bd0af409b257a5db40", version : "<microversion>");

// S: fixed full-width drum shooter, no turret, hood; roller intake; tall hopper with a moving floor.
annotation { "Feature Type Name" : "S drum" }
export const sDrum = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        annotation { "Name" : "Pose", "Default" : CxPose.SCORE }
        definition.pose is CxPose;
    }
    {
        var d = {};
        d.pose = definition.pose;
        // game: the target marker's position (field frame, m) and the piece
        d.target = vector(-3.6449, 0.0, 1.825);
        d.piece = 5.91 * inch;
        // limits: heightMax is the lowest roof at any pose and hood setting (start height, or a trench under it)
        d.heightMax = 22 * inch;
        d.extMax = 12 * inch;
        d.preload = 8;
        // where it shoots from (field frame) and the frame
        d.standX = -6.05 * meter;
        d.standY = 0 * meter;
        d.heading = 0 * degree;
        d.length = 29 * inch;
        d.width = 25 * inch;
        // shooter: lanes are pieces side by side; the wheel, the axle's place, the hood range, the exit speed
        d.lanes = 4;
        d.wheelR = 2.5625 * inch;     // a 5.125 in flywheel
        d.axleX = -8 * inch;          // behind the frame centre
        d.axleZ = 13 * inch;
        d.hood = 60 * degree;
        d.hoodMin = 40 * degree;
        d.hoodMax = 85 * degree;
        d.hoodStep = 5 * degree;
        d.speed = 8.0;                // m/s
        d.turret = undefined;         // or cxTurretSpec(...)
        // a top and bottom roller box instead of the hood: d.shooter = "rollers"; axleX/axleZ its pivot, hood its
        // angle (past 90 deg out the back), wheelR the rollers, d.rollerReach = 7 * inch (pivot to nip); a ring: d.pieceThick (it goes
        // through flat)
        // intake: a pivot arm (the only intake block; a slide is drawn as a pivot with the same reach)
        d.stowDeg = 100 * degree;
        d.intakeDeg = -20 * degree;
        d.intakeReach = 10 * inch;
        d.intakeRollerD = 3 * inch;
        d.intakeWidth = 23 * inch;
        // hopper: wall height and width (undefined width: the frame less the floor motors)
        d.hopperWall = 8 * inch;
        d.hopperWidth = 20 * inch;
        // a game of many pieces: d.hopperFull = true (frame wide, walls to heightMax) and
        // d.hopperExtend = 10 * inch (the bin slides out with the intake) instead of the two lines above
        cxConceptBuild(context, id, d, "S: fixed drum, hood, roller intake, tall hopper");
    });
```

Then build it (`cx.push`, ctrl+s, `cx.run`), add the Pose configuration (`docs/playbook.md`), and only then run
`fly`: it reads the `CX` lines the build posts. Watch the lines for: `setting hood_<deg> ... WARNING
taller than` (that hood setting is dropped: lower `axleZ` or narrow the hood range), `start_overhang` (the shooter's
side plates past the frame's back: move `axleX` forward), and the hopper's `holds` count against `preload`.

## The same shooter as rig pieces (pieces plan step 3, not yet the students' feature)

The template above is still the feature students use (the "Cortex concept" keys, until pieces plan step 6). The same
keys also build as a rig concept from pieces, with the same exit lines (`tests/concept/data/b3_template_cx.txt`
against `b3_rig_cx.txt`). Use this form when the shooter rides something (an elevator, a pivot) or needs a joint the
template has no key for:

```
var d = cxRigDefaults();          // then d.poses = ["stow", "intake", "score"], the stand, as above
// the game's limits: its pack's rules.yaml (starting_height_max, extension_max, height_max; `search.rules(game)`),
// not cxRigDefaults()' 42 / 18 in. REBUILT starts at 30 in; heightMax here is the lowest roof (the 22 in trench)
d.startMax = 30 * inch;
d.extMax = k.extMax;
d.heightMax = k.heightMax;
d.elevator = undefined;
d.arms = [];
const fs = cxFrameKeys(k);        // k: the map of keys above
d.intake = cxIntakeKeys(fs, k);
const ss = cxShooterKeys(fs, k);
// a hood shooter on the robot (or "elevator.lift", or a cxTurretOn joint), its hood a real joint, shooting at score;
// cxRollerBox(name, parentJoint, ss, values, speed, poses) for a roller box (ss.kind "rollers")
const shooter = cxHoodShooter("shooter", "robot", ss, cxHoodValues(ss, d.poses), k.speed, ["score"]);
d.recipes = [shooter];
d.hopper = cxHopperKeys(fs, k, shooter.entry.p);
d.hopper.meet = mergeMaps(shooter.entry, { "pose" : "intake" });
cxRigConceptBuild(context, id, d, "S as rig pieces");
```

Set `d.startMax` to the game's starting height (`starting_height_max`), `d.extMax` to its `extension_max` and
`d.heightMax` to the lowest roof: `verdict` refuses lines whose starting height is not the game's.
