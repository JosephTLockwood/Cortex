FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");

// Spike C0 (docs/concept_plan.md, "Order of work" step 1). A concept robot as FeatureScript, in the
// FIELD FRAME: this Part Studio's origin is the field centre on the carpet, +x along the long axis
// toward blue, +z up (the official field CAD's own frame, Cerebellum games/rebuilt_2026/field.yaml).
// Insert it and the field into one Assembly at their origins and the robot stands on the field.
//
// Two archetypes, each a function a concept calls (as Cerebellum's starters were):
//   cxFrameBlock   - the drive base envelope (26 x 26 in frame, deck 5 in)
//   cxShooterBlock - a flywheel and hood, `lanes` FUEL wide, its exits as mate connectors
// The concept feature places the robot at a stand (x, y, heading), flies one FUEL from each exit with
// Cerebellum's drag model and time step (flight/fly.py: STEP_S 0.02 s, the same update), draws each
// arc as a 3D curve, draws the red HUB opening from Cerebellum's marker, and prints CX lines that
// spike/c0/fly_cx.py reads (posted by cx.watch() to tools/fs_serve.py).
//
// The robot geometry copies Cerebellum's big_shooter (robots/big_shooter/robot.py) so the numbers
// can be compared: shooter axle 8 in behind centre, 23 in up; exit 3 in out along the hood, 0.4 FUEL
// above it (starters.shooter); hood angle above level.

// FUEL and air, as Cerebellum's REBUILT pack has them
const BALL = 5.91 * inch;        // manual p.32, 5.10.1
const BALL_KG = 0.227;           // manual p.33, the heaviest end (Cerebellum uses the same)
const CD = 0.5;                  // ESTIMATED, A-117 nominal
const RHO = 1.18;                // ESTIMATED, A-060 nominal, kg/m^3
const G = 9.80665;
const DT = 0.02;                 // s
const TMAX = 4.0;                // s

// red_hub marker (Cerebellum markers.yaml, measured on the field CAD), metres, field frame
const HUB = vector(-3.6449, 0.0, 1.825);
const HUB_OUTLINE = [[-3.3426, -0.5277], [-3.0355, 0.0], [-3.3426, 0.5277], [-3.9525, 0.5227], [-4.2543, 0.0], [-3.9427, -0.5277]];

// big_shooter's numbers
const DRIVE_BASE = 26 * inch;
const DECK = 5 * inch;
const FRAME_BOTTOM = 1 * inch;
const AXLE_BACK = 8 * inch;
const AXLE_UP = 23 * inch;
const WHEEL_R = 2 * inch;
const EXIT_OUT = 3 * inch;
const EXIT_UP = 0.4 * BALL;

const X_BOUNDS = { (meter) : [-8.2, -4.645, 8.2] } as LengthBoundSpec;
const Y_BOUNDS = { (meter) : [-4.0, 0.2252, 4.0] } as LengthBoundSpec;
const HEADING_BOUNDS = { (degree) : [-180, 0, 180] } as AngleBoundSpec;
const HOOD_BOUNDS = { (degree) : [10, 77, 89] } as AngleBoundSpec;
const SPEED_BOUNDS = { (unitless) : [0.5, 6.25, 20] } as RealBoundSpec;
const LANE_BOUNDS = { (unitless) : [1, 4, 6] } as IntegerBoundSpec;

function r4(x is number) returns number
{
    return roundToPrecision(x, 4);
}

function v3(v is Vector) returns string
{
    return r4(v[0]) ~ "," ~ r4(v[1]) ~ "," ~ r4(v[2]);
}

function name(context is Context, q is Query, n is string)
{
    setProperty(context, { "entities" : q, "propertyType" : PropertyType.NAME, "value" : n });
}

// Archetype: drive base envelope, robot frame (origin at the frame centre on the carpet, +x front).
// Connectors: mount (deck centre), mouth (front edge of the deck, mid width).
function cxFrameBlock(context is Context, id is Id) returns map
{
    fCuboid(context, id + "frame", { "corner1" : vector(-DRIVE_BASE / 2, -DRIVE_BASE / 2, FRAME_BOTTOM), "corner2" : vector(DRIVE_BASE / 2, DRIVE_BASE / 2, DECK) });
    const body = qCreatedBy(id + "frame", EntityType.BODY);
    name(context, body, "Concept frame block (26 x 26 in)");
    return { "body" : body,
            "mount" : vector(0 * inch, 0 * inch, DECK),
            "mouth" : vector(DRIVE_BASE / 2, 0 * inch, DECK) };
}

// Archetype: flywheel shooter with a hood, robot frame. The hood turns about the axle (-y), `hood`
// above level. Returns its bodies and one exit per lane: position and unit direction.
function cxShooterBlock(context is Context, id is Id, lanes is number, hood is ValueWithUnits) returns map
{
    const across = lanes * BALL;
    const axle = vector(-AXLE_BACK, 0 * inch, AXLE_UP);
    fCylinder(context, id + "wheel", { "bottomCenter" : axle + vector(0 * inch, -across / 2, 0 * inch), "topCenter" : axle + vector(0 * inch, across / 2, 0 * inch), "radius" : WHEEL_R });
    const plate = vector(2 * inch, 0 * inch, 0.85 * BALL);
    fCuboid(context, id + "hood", { "corner1" : axle + plate + vector(-3.5 * inch, -across / 2, -0.125 * inch), "corner2" : axle + plate + vector(3.5 * inch, across / 2, 0.125 * inch) });
    opTransform(context, id + "turn", { "bodies" : qCreatedBy(id + "hood", EntityType.BODY), "transform" : rotationAround(line(axle, vector(0, -1, 0)), hood) });
    name(context, qCreatedBy(id + "wheel", EntityType.BODY), "Concept shooter flywheel (" ~ lanes ~ " lanes)");
    name(context, qCreatedBy(id + "hood", EntityType.BODY), "Concept shooter hood");
    var exits = [];
    const c = cos(hood);
    const s = sin(hood);
    for (var k = 0; k < lanes; k += 1)
    {
        const off = (k - (lanes - 1) / 2) * BALL;
        exits = append(exits, { "p" : axle + vector(EXIT_OUT * c - EXIT_UP * s, off, EXIT_OUT * s + EXIT_UP * c), "d" : vector(c, 0, s) });
    }
    return { "bodies" : qUnion([qCreatedBy(id + "wheel", EntityType.BODY), qCreatedBy(id + "hood", EntityType.BODY)]),
            "owner" : qCreatedBy(id + "wheel", EntityType.BODY), "exits" : exits };
}

// One FUEL from p (m) at velocity v (m/s), Cerebellum's update with no field: stops when it crosses
// the HUB plane going down, falls below -0.5 m, or after TMAX. Returns the points and the numbers.
function fly(p0 is Vector, v0 is Vector) returns map
{
    const d = BALL / meter;
    const k = 0.5 * RHO * CD * (PI / 4 * d * d) / BALL_KG;
    var p = p0;
    var v = v0;
    var t = 0;
    var pts = [p0 * meter];
    var closest = inf;
    var apex = p0[2];
    var cross = undefined;
    while (t <= TMAX)
    {
        const sp = norm(v);
        const a = vector(-k * sp * v[0], -k * sp * v[1], -k * sp * v[2] - G);
        const np = p + v * DT + a * (0.5 * DT * DT);
        v = v + a * DT;
        t += DT;
        closest = min(closest, norm(np - HUB));
        apex = max(apex, np[2]);
        pts = append(pts, np * meter);
        if (p[2] > HUB[2] && np[2] <= HUB[2])
        {
            cross = p + (np - p) * ((p[2] - HUB[2]) / (p[2] - np[2]));
            break;
        }
        if (np[2] < -0.5)
            break;
        p = np;
    }
    return { "pts" : pts, "closest" : closest, "apex" : apex, "cross" : cross, "t" : t };
}

annotation { "Feature Type Name" : "Cortex concept spike" }
export const cxConceptSpike = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        annotation { "Name" : "Stand x (field frame)" }
        isLength(definition.standX, X_BOUNDS);
        annotation { "Name" : "Stand y (field frame)" }
        isLength(definition.standY, Y_BOUNDS);
        annotation { "Name" : "Heading (0 = facing +x, blue)" }
        isAngle(definition.heading, HEADING_BOUNDS);
        annotation { "Name" : "Hood angle above level" }
        isAngle(definition.hood, HOOD_BOUNDS);
        annotation { "Name" : "Exit speed (m/s)" }
        isReal(definition.speed, SPEED_BOUNDS);
        annotation { "Name" : "Lanes" }
        isInteger(definition.lanes, LANE_BOUNDS);
    }
    {
        // the robot, built in its own frame, then stood on the field
        const frame = cxFrameBlock(context, id + "base");
        const gun = cxShooterBlock(context, id + "gun", definition.lanes, definition.hood);
        const at = vector(definition.standX, definition.standY, 0 * meter);
        const fwd = vector(cos(definition.heading), sin(definition.heading), 0);
        const T = toWorld(coordSystem(at, fwd, vector(0, 0, 1)));
        opTransform(context, id + "stand", { "bodies" : qUnion([frame.body, gun.bodies]), "transform" : T });

        // connectors, in the field frame
        const up = vector(0, 0, 1);
        opMateConnector(context, id + "mcMount", { "coordSystem" : coordSystem(T * frame.mount, fwd, up), "owner" : frame.body });
        opMateConnector(context, id + "mcMouth", { "coordSystem" : coordSystem(T * frame.mouth, fwd, up), "owner" : frame.body });
        println("CX concept stand:" ~ r4(definition.standX / meter) ~ "," ~ r4(definition.standY / meter) ~ " heading_deg:" ~ r4(definition.heading / degree) ~ " hood_deg:" ~ r4(definition.hood / degree) ~ " speed:" ~ r4(definition.speed) ~ " lanes:" ~ definition.lanes);

        for (var k = 0; k < size(gun.exits); k += 1)
        {
            const e = gun.exits[k];
            const p = (T * e.p) / meter;
            const d = T.linear * e.d;
            const side = normalize(cross(up, d));
            opMateConnector(context, id + ("mcExit" ~ k), { "coordSystem" : coordSystem(p * meter, side, d), "owner" : gun.owner });
            const f = fly(p, d * definition.speed);
            opFitSpline(context, id + ("arc" ~ k), { "points" : f.pts });
            println("CX exit lane:" ~ (k + 1) ~ " p:" ~ v3(p) ~ " d:" ~ v3(d) ~ " speed:" ~ r4(definition.speed));
            var crossed = "none";
            var miss = "";
            if (f.cross != undefined)
            {
                crossed = r4(f.cross[0]) ~ "," ~ r4(f.cross[1]);
                miss = " from_centre_in:" ~ r4(norm(vector(f.cross[0] - HUB[0], f.cross[1] - HUB[1])) / 0.0254);
            }
            println("CX arc lane:" ~ (k + 1) ~ " closest_m:" ~ r4(f.closest) ~ " apex_m:" ~ r4(f.apex) ~ " cross:" ~ crossed ~ miss ~ " t_s:" ~ r4(f.t) ~ " points:" ~ size(f.pts));
        }

        // the red HUB opening from Cerebellum's marker, 1 cm thick below its plane: it should sit in
        // the official field's HUB funnel when both are in one Assembly (the frame check)
        const sk = newSketchOnPlane(context, id + "hubSk", { "sketchPlane" : plane(vector(0, 0, HUB[2]) * meter, vector(0, 0, 1), vector(1, 0, 0)) });
        for (var i = 0; i < size(HUB_OUTLINE); i += 1)
        {
            const a = HUB_OUTLINE[i];
            const b = HUB_OUTLINE[(i + 1) % size(HUB_OUTLINE)];
            skLineSegment(sk, "edge" ~ i, { "start" : vector(a[0], a[1]) * meter, "end" : vector(b[0], b[1]) * meter });
        }
        skSolve(sk);
        opExtrude(context, id + "hub", { "entities" : qSketchRegion(id + "hubSk"), "direction" : vector(0, 0, -1), "endBound" : BoundingType.BLIND, "endDepth" : 0.01 * meter });
        name(context, qCreatedBy(id + "hub", EntityType.BODY), "Red HUB opening (Cerebellum marker)");
        opDeleteBodies(context, id + "hubSkDel", { "entities" : qCreatedBy(id + "hubSk", EntityType.BODY) });

        const bb = evBox3d(context, { "topology" : qUnion([frame.body, gun.bodies]), "tight" : true });
        println("CX envelope height_in:" ~ r4(bb.maxCorner[2] / inch) ~ " footprint_in:" ~ r4((bb.maxCorner[0] - bb.minCorner[0]) / inch) ~ "x" ~ r4((bb.maxCorner[1] - bb.minCorner[1]) / inch));
    });
