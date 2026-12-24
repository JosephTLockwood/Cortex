# An elevator concept to copy

A game-neutral starting point for an elevator or arm concept (`docs/kickoff_onshape.md`, step 3). Copy it to
`featurescript/concepts/<name>.fs`, rename the enum and the feature, set the import to the current library version
(`docs/pins.md`), then replace every number with the game's, the limits first (`d.startMax`, `d.extMax`,
`d.heightMax`: a concept left on `cxRigDefaults()`' 42 / 18 in is checked against the wrong game, and `verdict`
refuses it when the start height differs). Robot frame, inches: x forward, y left, z up. A whole concept built this
way, with every number's source in its comments, is `featurescript/example_lift_claw.fs` (REEFSCAPE, 7 of 7 goals). It is REEFSCAPE's answer: when the game being
designed is REEFSCAPE (a dry run or a test of the flow), don't open it.

```
FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");
export import(path : "37cb9ebabbd2a1ca1883ba26/<version>/261b42bd0af409b257a5db40", version : "<microversion>");

// A: elevator with a fixed-angle effector between two side plates, a funnel off the back feeding it.
function w(x is number, y is number, z is number) returns Vector
{
    return vector(x, y, z) * inch;
}

export enum APose
{
    annotation { "Name" : "Pickup" }
    PICKUP,
    annotation { "Name" : "Low" }
    LOW,
    annotation { "Name" : "High" }
    HIGH,
    annotation { "Name" : "All poses" }
    ALL
}

annotation { "Feature Type Name" : "A elevator" }
export const aElevator = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        annotation { "Name" : "Pose", "Default" : APose.PICKUP }
        definition.pose is APose;

        annotation { "Name" : "Run the checks", "Default" : true }
        definition.checks is boolean;
    }
    {
        var d = cxRigDefaults();
        // the game's limits: its pack's rules.yaml (starting_height_max, extension_max, height_max; the geometry
        // search prints them). FeatureScript can't read the rules, and cxRigDefaults() has the library's 42 / 18 in
        d.startMax = 42 * inch;
        d.extMax = 18 * inch;
        d.heightMax = undefined;            // the game has no in-match height; else set it
        d.poses = ["pickup", "low", "high"];
        d.shown = definition.pose == APose.ALL ? "all" : (definition.pose == APose.PICKUP ? "pickup"
                : (definition.pose == APose.LOW ? "low" : "high"));
        d.view = !definition.checks;
        // d.drawn = DRAWN;   // once `drawn` has written its block
        d.targets = { "low" : w(12.25, 0, 23.75), "high" : w(12.25, 0, 51.75) };   // where the piece should be at each place pose
        d.targetDeg = { "low" : 45, "high" : 45 };                                 // its angle there, deg below level

        var e = d.elevator;
        e.travel = 40 * inch;
        e.values = { "pickup" : 0, "low" : 12, "high" : 40 };
        d.elevator = e;                     // a copy: put it back
        // the effector: a fixed "arm" whose beam is the piece's way out (here 45 deg down), riding the carriage
        var s = cxArmSpec("effector", "elevator.carriage", "elevator.lift", w(8, 0, 16));
        s.length = 6 * inch;
        s.width = 1 * inch;
        s.depth = 1 * inch;
        s.values = { "pickup" : -45, "low" : -45, "high" : -45 };
        s.pieceDeg = 0;
        s.exitPoses = ["low", "high"];
        s.placeSpeed = 2.0;
        d.arms = [s];

        // the effector's side plates and rollers, as one part: rows along the piece's path (x along fwd, z along up)
        const fwd = vector(cos(45 * degree), 0, -sin(45 * degree));
        const up = vector(sin(45 * degree), 0, cos(45 * degree));
        const st = cxRollerStack("effector", "elevator.lift", w(8, 0, 16), fwd, up, 10, [[1, -2.5, 2], [4, -2.5, 2], [1, 2.5, 2],
                    [4, 2.5, 2]], 0.75, 0.25, "aluminum");
        // a funnel off the back: a sloped floor and two walls, fixed
        d.plates = concatenateArrays([st.plates, [
                    { "name" : "funnel_floor", "joint" : "robot", "origin" : w(-12.5, 0, 32.5), "xDir" : normalize(vector(1, 0, -1)),
                      "normal" : normalize(vector(1, 0, 1)), "outline" : [[0, -9], [19, -5], [19, 5], [0, 9]], "thick" : 0.125, "material" : "polycarb" },
                    { "name" : "funnel_left", "joint" : "robot", "origin" : w(0, 9.125, 0), "xDir" : vector(1, 0, 0), "normal" : vector(0, -1, 0),
                      "outline" : [[-12.5, 32.5], [1, 19], [1, 25], [-12.5, 38.5]], "thick" : 0.125, "material" : "polycarb" },
                    { "name" : "funnel_right", "joint" : "robot", "origin" : w(0, -9, 0), "xDir" : vector(1, 0, 0), "normal" : vector(0, -1, 0),
                      "outline" : [[-12.5, 32.5], [1, 19], [1, 25], [-12.5, 38.5]], "thick" : 0.125, "material" : "polycarb" }]]);
        d.rollers = st.rollers;
        // the piece path: funnel exit (the floor's low end) to effector entry at pickup; the gap is what something
        // (rollers, a chute) must carry the piece across, and the check warns past the allowed gap
        d.handoffs = [{ "name" : "funnel_effector", "from" : { "joint" : "robot", "p" : w(1, 0, 21), "z" : normalize(vector(1, 0, -1)) },
                        "to" : { "joint" : "elevator.lift", "p" : w(8, 0, 16), "z" : fwd }, "pose" : "pickup", "gap" : 2 * inch, "deg" : 15 }];
        cxRigConceptBuild(context, id, d, "A: elevator, fixed effector, back funnel");
    });
```

Then build it (`cx.push`, ctrl+s, `cx.run`), give its Part Studio a Pose configuration (`docs/playbook.md`), and
record its `CX` lines.

As written it builds clean except two WARNINGs, which are worth learning to read: the effector's plates stick 2 in
past the front of the frame at pickup (the starting overhang), and the funnel's exit is 8.6 in from the effector's
entry (something must carry the piece across). A real concept fixes them or keeps them knowingly.
