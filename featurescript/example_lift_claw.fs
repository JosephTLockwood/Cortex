FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");
// The Cortex Library's Archetypes at L1.8 (docs/pins.md): cxRigDefaults, cxArmSpec, cxHoldOn, cxRigConceptBuild...
export import(path : "37cb9ebabbd2a1ca1883ba26/5da385b4c4fa3cffbfd6b978/261b42bd0af409b257a5db40", version : "a22ee62cb64cb2ac2b2b10f2");

// REEFSCAPE ANSWER KEY. Don't open this file or its brief while designing REEFSCAPE (a dry run, a test of the flow,
// a mentor trying it on 2025): it is a finished REEFSCAPE robot, and copying it tests nothing. Test on another game.
//
// WORKED EXAMPLE: a whole concept, REEFSCAPE (2025). Open it to see how a concept is laid out, then copy it to
// featurescript/concepts/<name>.fs for your own game (docs/rig_concept_example.md says what to change first).
//
// The robot: a 2-stage elevator leaning 5 deg forward, with a tilting claw on its carriage. Coral from the coral
// station onto L2, L3 and L4; algae off the reef (high and low) into the processor, in the same claw.
// Brief: featurescript/example_lift_claw.md (its goals are what the verdict checks: all 7 met).
// It started as the C1R dry run's concept A (2026-12-18), which met 6 of 7: see "The algae" below for the fix.
//
// Where the numbers come from, in short:
//   - the game's limits: games/reefscape_2025/rules.yaml
//   - the elevator, the claw's pivot and length and every coral pose: the geometry search,
//     `search --targets reef_l2,reef_l3,reef_l4,coral_station` (shape S-P, an elevator with an arm; it ranked
//     first, leaning 5 deg forward, with 2.9 in of margin to the field)
//   - the claw's size and its range: chosen by hand to hold a coral (4.5 in across, 11.875 in long)
//   - the algae poses: by hand (the search sizes one piece, the coral), then checked by the verdict
// Robot frame, inches: x forward, y left, z up, origin at the frame's centre on the floor.

// a point in inches (robot frame)
function w(x is number, y is number, z is number) returns Vector
{
    return vector(x, y, z) * inch;
}

// The poses, in the order the robot moves through them. "All poses" draws every pose at once.
export enum ExampleLiftClawPose
{
    annotation { "Name" : "Stow" }
    STOW,
    annotation { "Name" : "Intake (coral station)" }
    INTAKE,
    annotation { "Name" : "L2" }
    L2,
    annotation { "Name" : "L3" }
    L3,
    annotation { "Name" : "L4" }
    L4,
    annotation { "Name" : "Algae low" }
    ALGAE_LOW,
    annotation { "Name" : "Algae high" }
    ALGAE_HIGH,
    annotation { "Name" : "Processor" }
    PROCESSOR,
    annotation { "Name" : "All poses" }
    ALL
}

// the pose's name as the checks and the CX lines spell it (the targets' names, from the game's field markers)
function shownPose(p is ExampleLiftClawPose) returns string
{
    if (p == ExampleLiftClawPose.ALL)
        return "all";
    const names = { ExampleLiftClawPose.STOW : "stow", ExampleLiftClawPose.INTAKE : "intake",
            ExampleLiftClawPose.L2 : "reef_l2", ExampleLiftClawPose.L3 : "reef_l3", ExampleLiftClawPose.L4 : "reef_l4",
            ExampleLiftClawPose.ALGAE_LOW : "algae_low", ExampleLiftClawPose.ALGAE_HIGH : "algae_high",
            ExampleLiftClawPose.PROCESSOR : "processor" };
    return names[p];
}

annotation { "Feature Type Name" : "Example lift + claw (REEFSCAPE)" }
export const exampleLiftClaw = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        annotation { "Name" : "Pose", "Default" : ExampleLiftClawPose.STOW }
        definition.pose is ExampleLiftClawPose;

        annotation { "Name" : "Run the checks", "Default" : true }
        definition.checks is boolean;
    }
    {
        // ---- The game: start from the library's defaults, then put in this game's limits (rules.yaml) ----
        var d = cxRigDefaults();
        d.startMax = 42 * inch;   // R104 starting_height_max: 42 in tall at the start
        d.extMax = 18 * inch;     // R105 extension_max: 18 in past the frame perimeter, start and in the match
        d.heightMax = undefined;  // REEFSCAPE has no height limit in the match (I-02)

        // ---- The poses: every one the robot needs (the brief's "Poses"), and the one it starts in ----
        d.poses = ["stow", "intake", "reef_l2", "reef_l3", "reef_l4", "algae_low", "algae_high", "processor"];
        d.startPose = "stow";
        d.shown = shownPose(definition.pose);
        d.view = !definition.checks;   // checks off: just draw the pose, faster while you look around

        // ---- Where the coral goes, from the search's output (robot frame, standing at the reef) ----
        // the claw's tip must reach each branch's peg, the coral tipped down at each branch's angle
        d.targets = { "reef_l2" : w(19.77, 0, 32.08), "reef_l3" : w(21.22, 0, 47.93), "reef_l4" : w(22.28, 0, 73.48) };
        d.targetDeg = { "reef_l2" : 35.09, "reef_l3" : 34.77, "reef_l4" : 89.93 };   // L2/L3 35 deg down, L4 straight down
        // where the robot is drawn on the field (the search's stand for L2, at red reef face 1, branch a)
        d.standX = 5.5648 * meter;
        d.standY = -0.1645 * meter;
        d.heading = 180.0 * degree;

        // ---- The elevator: the search's keys ----
        var e = d.elevator;
        e.base = w(3, 0, 4.091);   // its foot: 3 in ahead of the frame's centre, on the deck
        e.tilt = 5 * degree;       // leaning 5 deg forward (the search tries -15 to 15; 5 gave the most margin)
        e.tubeLen = 36.91 * inch;  // stage tubes as tall as the 42 in start height allows
        e.travel = 42 * inch;      // the carriage's travel the two stages give with those tubes
        // carriage travel in each pose, in: the coral poses from the search; the algae poses solved by hand to put
        // the ball's centre at the reef's algae height (low 35.8 in, high 51.7 in; field markers.yaml)
        e.values = { "stow" : 0, "intake" : 0.947, "reef_l2" : 25.87, "reef_l3" : 41.72, "reef_l4" : 41.93,
                "algae_low" : 16.43, "algae_high" : 16.78, "processor" : 0 };
        d.elevator = e;

        // ---- The claw: an arm pivoting on the carriage ----
        // its pivot is 3.6 in ahead of and 6.7 in above the carriage's connector (the search's keys)
        var arm = cxArmSpec("arm", "elevator.carriage", "elevator.lift", cxElevatorConn(e).carriage.p + w(3.599, 0, 6.712));
        arm.length = 16 * inch;   // pivot to tip (the search's key)
        arm.width = 5 * inch;     // the beam's cross-section: a guess for concept size, detail sets it
        arm.depth = 3 * inch;
        arm.effLen = 6 * inch;    // the claw at the tip: long, wide and tall enough to hold a coral (4.5 in across)
        arm.effW = 6.5 * inch;
        arm.effH = 5 * inch;
        arm.range = [-61, 100];   // deg, 0 = level forward: covers every pose below
        arm.stops = [-66, 105];   // hard stops 5 deg past the range
        // claw angle in each pose, deg: the coral poses from the search; the algae poses by hand (see below)
        arm.values = { "stow" : 95, "intake" : 85, "reef_l2" : -55.09, "reef_l3" : -54.77, "reef_l4" : 50.07,
                "algae_low" : 0, "algae_high" : 41, "processor" : -9 };
        arm.pieceDeg = 30;        // the coral sits 30 deg to the claw (the search's key), so it meets each branch
        arm.exitPoses = ["reef_l2", "reef_l3", "reef_l4"];   // the poses where the claw lets the coral go
        arm.placeSpeed = 1.0;     // m/s as it lets go: a placement, not a shot
        d.arms = [arm];

        // ---- The algae: the same claw holds a ball (16.25 in across, pieces.yaml) ----
        // C1R put the ball's centre at the claw's tip, half inside the claw and its beam: then the beam met the
        // reef before the ball reached the low algae (11 in short). A ball held against the claw's front touches
        // its top and bottom front edges, 5 in apart (effH), so its centre is sqrt(8.125^2 - 2.5^2) = 7.75 in
        // ahead of the tip. Held there, the low algae is reached with the claw level (0 deg) and the carriage at
        // 16.43 in, bumpers against the reef; the high algae at 41 deg, 16.78 in. The ball isn't part of the robot,
        // so it doesn't count toward the 18 in extension (R105 limits the ROBOT; the claw itself stays 12.8 in out).
        d.holds = [cxHoldOn("arm.pivot", "algae", arm.pivot + w(16 + 7.75, 0, 0), vector(1, 0, 0), 0 * inch, "front", 1,
                    ["algae_low", "algae_high", "processor"])];

        cxRigConceptBuild(context, id, d, "Example: leaning lift, tilting claw, coral and algae");
    });
