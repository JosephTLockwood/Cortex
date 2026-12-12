FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");
// Cortex motors (2026-12-05): the shared placer for the team's motors (Kraken X60 and X44 only), the
// static part of a drive: the housing is fixed to its plate, only the shaft turns. A subsystem feature
// imports this Feature Studio ("Motors" in the Cortex Library) and calls cxMotor for each motor it mounts.
//
// cxMotor(context, id, m) places FRCDesignLib's model (pinned, docs/pins.md) with its front face at
// m.origin and its shaft along m.axis, then turns it about the axis so a tapped face hole sits behind
// every bolt in m.bolts (world points on the face). It finds the turn from the model's own holes:
// FRCDesignLib's X44 has 11 face holes, 30 deg apart, none on its local +x (docs/pins.md, "Part frames"), so a
// fixed angle written by hand is easy to get wrong.
//   m: { "name" : string, "kind" : "X44" | "X60", "origin" : Vector, "axis" : unit Vector (shaft
//        direction, out of the face), "bolts" : [Vector, ...] }
// Returns { "body" : Query (the motor's solids), "turn" : number (deg), "ok" : boolean,
//           "holes" : [[angle deg, radius in], ...], "housingR" : number (in, the widest point
//           round the axis: clear other parts by this) }. CX lines: "CX motor <name> ...".
//
// Swappable mounts: motorPlateHoles(origin, axis, xRef, ["X44", "X60"]) gives the holes a plate needs
// for either motor (one 0.77 in pilot, the X44's bolts at 0/90/180/270 deg on 1.375 in, the X60's
// at 45/135/225/315 deg on 2.0 in, so the two sets keep apart), and motorBolts(..., kind) the bolt
// points for whichever motor is fitted. Clear the other parts by the bigger housing.

X44::import(path : "15710549e439233462c28b22/d30a4e26d86f871b72651e91/a34a21b2bfa0e199c0b98c91", version : "6adf3538bca1b04a38578014");
X60::import(path : "15710549e439233462c28b22/d30a4e26d86f871b72651e91/1dc57d78f0c1662b9387c89f", version : "93f98811d4bb92ae23b8a78a");

const R_HOLE = [0.07, 0.1];    // radius of a #10-32 tapped hole as modelled (minor to major diameter)
const R_FACE = [0.3, 1.5];     // where face holes can be, radially from the axis (in)
const LAND = 0.002;            // a bolt is on a hole within this (in)
export const MOTOR_BC = { "X44" : 1.375, "X60" : 2.0 };     // face bolt circles (in), motor test 2026-12-05
export const MOTOR_PILOT_D = 0.77;                           // 0.75 in pilot + clearance, both motors
export const MOTOR_HOLE_D = 0.201;                           // #10 clearance
const MOTOR_ANGLES = { "X44" : [0, 90, 180, 270], "X60" : [45, 135, 225, 315] };

// the face's x (angle 0) and y in the plane square to the axis
function faceX(axis is Vector, xRef is Vector) returns Vector
{
    return normalize(xRef - dot(xRef, axis) * axis);
}

// where the bolts go for one motor: world points on the face (pass them to cxMotor and use them as
// the fastener joints' origins)
export function motorBolts(origin is Vector, axis is Vector, xRef is Vector, kind is string) returns array
{
    const x = faceX(axis, xRef);
    const y = cross(axis, x);
    var out = [];
    for (var a in MOTOR_ANGLES[kind])
        out = append(out, origin + (MOTOR_BC[kind] / 2) * inch * (cos(a * degree) * x + sin(a * degree) * y));
    return out;
}

// the holes a plate needs for any of `kinds`: [[point (Vector), diameter (in), label], ...]
export function motorPlateHoles(origin is Vector, axis is Vector, xRef is Vector, kinds is array) returns array
{
    var out = [[origin, MOTOR_PILOT_D, "pilot"]];
    for (var k in kinds)
        for (var p in motorBolts(origin, axis, xRef, k))
            out = append(out, [p, MOTOR_HOLE_D, k]);
    return out;
}

function r4(v) returns string
{
    return toString(roundToPrecision(v, 4));
}

// |a - b| in degrees, wrapped to 0..180
function angDiff(a is number, b is number) returns number
{
    var d = (a - b) % 360;
    if (d < 0)
        d += 360;
    return d > 180 ? 360 - d : d;
}

// wrapped to (-180, 180]
function wrap(a is number) returns number
{
    var d = a % 360;
    if (d < 0)
        d += 360;
    return d > 180 ? d - 360 : d;
}

// [angle deg, radius in] of a point about the axis through o, angle from x toward a x x
function polar(p is Vector, o is Vector, a is Vector, x is Vector) returns array
{
    const d = p - o;
    const q = d - dot(d, a) * a;
    return [atan2(dot(q, cross(a, x)), dot(q, x)) / degree, norm(q) / inch];
}

// the face holes of a motor body: thread-sized cylinders parallel to the axis, R_FACE out from it
function faceHoles(context is Context, body is Query, o is Vector, a is Vector, x is Vector) returns array
{
    var out = [];
    for (var f in evaluateQuery(context, qGeometry(qOwnedByBody(body, EntityType.FACE), GeometryType.CYLINDER)))
    {
        const c = evSurfaceDefinition(context, { "face" : f });
        const r = c.radius / inch;
        if (r < R_HOLE[0] || r > R_HOLE[1] || abs(abs(dot(c.coordSystem.zAxis, a)) - 1) > 1e-6)
            continue;
        const h = polar(c.coordSystem.origin, o, a, x);
        if (h[1] < R_FACE[0] || h[1] > R_FACE[1])
            continue;
        var dup = false;
        for (var q in out)
            if (abs(q[1] - h[1]) < 1e-3 && angDiff(q[0], h[0]) < 0.05)
                dup = true;
        if (!dup)
            out = append(out, h);
    }
    return out;
}

// how far (in) each bolt is from the nearest hole, the motor turned by t deg
function offsets(holes is array, bolts is array, t is number) returns array
{
    var out = [];
    for (var b in bolts)
    {
        var best = 1e9;
        for (var h in holes)
        {
            // chord between the two points on their circles
            const a1 = (h[0] + t) * degree;
            const a2 = b[0] * degree;
            best = min(best, sqrt((h[1] * cos(a1) - b[1] * cos(a2)) ^ 2 + (h[1] * sin(a1) - b[1] * sin(a2)) ^ 2));
        }
        out = append(out, best);
    }
    return out;
}

function maxOf(v is array) returns number
{
    var m = 0;
    for (var e in v)
        m = max(m, e);
    return m;
}

export function cxMotor(context is Context, id is Id, m is map) returns map
{
    const a = m.axis;
    const x = perpendicularVector(a);
    const inst = newInstantiator(id + "inst");
    const q = m.kind == "X60"
        ? addInstance(inst, X60::build, { "configuration" : {}, "transform" : toWorld(coordSystem(m.origin, x, a)) })
        : addInstance(inst, X44::build, { "configuration" : { "Include_Back_Cap" : true, "Simplified_Model" : false }, "transform" : toWorld(coordSystem(m.origin, x, a)) });
    instantiate(context, inst);
    const body = q->qBodyType(BodyType.SOLID);

    // the holes as placed, the bolts in the same frame; try every turn that puts some hole on the
    // first bolt, keep the smallest that lands them all
    const holes = faceHoles(context, body, m.origin, a, x);
    var bolts = [];
    for (var b in m.bolts)
        bolts = append(bolts, polar(b, m.origin, a, x));
    var turn = undefined;
    if (size(bolts) > 0)
        for (var h in holes)
        {
            if (abs(h[1] - bolts[0][1]) > LAND)
                continue;
            const t = wrap(bolts[0][0] - h[0]);
            if (maxOf(offsets(holes, bolts, t)) < LAND && (turn == undefined || abs(t) < abs(turn)))
                turn = t;
        }
    if (turn != undefined && abs(turn) > 1e-9)
        opTransform(context, id + "turn", { "bodies" : q->qEntityFilter(EntityType.BODY), "transform" : rotationAround(line(m.origin, a), turn * degree) });

    // check on the turned model: every bolt on a hole
    const after = faceHoles(context, body, m.origin, a, x);
    const off = offsets(after, bolts, 0);
    var onHole = 0;
    for (var o in off)
        if (o < LAND)
            onHole += 1;
    const ok = turn != undefined && onHole == size(bolts);
    const hb = evBox3d(context, { "topology" : body, "cSys" : coordSystem(m.origin, x, a), "tight" : true });
    const housingR = max(max(-hb.minCorner[0], hb.maxCorner[0]), max(-hb.minCorner[1], hb.maxCorner[1])) / inch;
    var pol = "";
    for (var h in holes)
        pol ~= " " ~ r4(h[0]) ~ "@r" ~ r4(h[1]);
    println("CX motor " ~ m.name ~ " " ~ m.kind ~ " face_holes=" ~ size(holes) ~ " turn_deg=" ~ (turn == undefined ? "NONE" : r4(turn))
                ~ " bolts_on_holes=" ~ onHole ~ "/" ~ size(bolts) ~ " worst_off_in=" ~ r4(maxOf(off)) ~ " housing_r_in=" ~ r4(housingR) ~ (ok ? " OK" : " NO_FIT"));
    println("CX motor " ~ m.name ~ " holes_polar_unturned(deg@r_in)" ~ pol);
    return { "body" : body, "turn" : turn, "ok" : ok, "holes" : holes, "housingR" : housingR };
}

// The bench: two 3.5 in square plates (1/4 in), each cut for both motors; an X44 on one and an X60 on
// the other, bolted to their own set. Checks: each motor finds its turn, the web between any two holes,
// the motor against its plate, and the housing radius (what a design must clear).
annotation { "Feature Type Name" : "Cortex motor test" }
export const cxMotorTest = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
    }
    {
        const T = 0.25;
        const S = 3.5;
        var ok = 0;
        const cases = [["x44", "X44", 0], ["x60", "X60", 5]];
        for (var c in cases)
        {
            const o = vector(c[2], 0, 0) * inch;
            const a = vector(0, 1, 0);
            const xRef = vector(1, 0, 0);
            // the plate on the shaft side of the face: y 0..T
            fCuboid(context, id + (c[0] ~ "pl"), { "corner1" : o + vector(-S / 2, 0, -S / 2) * inch, "corner2" : o + vector(S / 2, T, S / 2) * inch });
            const plate = qCreatedBy(id + (c[0] ~ "pl"), EntityType.BODY);
            const holes = motorPlateHoles(o, a, xRef, ["X44", "X60"]);
            var tools = [];
            for (var i = 0; i < size(holes); i += 1)
            {
                const h = holes[i];
                fCylinder(context, id + (c[0] ~ "h" ~ i), { "topCenter" : h[0] + a * (T + 0.1) * inch, "bottomCenter" : h[0] - a * 0.1 * inch, "radius" : h[1] / 2 * inch });
                tools = append(tools, qCreatedBy(id + (c[0] ~ "h" ~ i), EntityType.BODY));
            }
            opBoolean(context, id + (c[0] ~ "cut"), { "tools" : qUnion(tools), "targets" : plate, "operationType" : BooleanOperationType.SUBTRACTION });
            setProperty(context, { "entities" : plate, "propertyType" : PropertyType.NAME, "value" : "Bench Motor Plate (X44 + X60) " ~ c[1] });
            // the closest two holes, edge to edge
            var web = 1e9;
            for (var i = 0; i < size(holes); i += 1)
                for (var j = i + 1; j < size(holes); j += 1)
                    web = min(web, norm(holes[i][0] - holes[j][0]) / inch - (holes[i][1] + holes[j][1]) / 2);
            const r = cxMotor(context, id + c[0], { "name" : c[0], "kind" : c[1], "origin" : o, "axis" : a, "bolts" : motorBolts(o, a, xRef, c[1]) });
            var clash = 0;
            for (var k in evCollision(context, { "tools" : r.body, "targets" : plate }))
                if (!match(toString(k["type"]), "ABUT.*").hasMatch)
                    clash += 1;
            println("CX motor " ~ c[0] ~ " plate holes=" ~ size(holes) ~ " min_web_in=" ~ r4(web) ~ " motor_vs_plate_clash=" ~ clash);
            if (r.ok && clash == 0 && web >= 0.1)
                ok += 1;
        }
        println("CX motor summary motors=" ~ size(cases) ~ " fit=" ~ ok ~ "/" ~ size(cases));
    });
