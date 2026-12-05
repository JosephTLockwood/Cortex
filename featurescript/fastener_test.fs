FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");
// Fastener bench test (2026-12-05): can our code place the fasteners for holes it made (bolts, nuts,
// standoffs) with no API calls? Route A: FRCDesignLib's generated fastener Part Studios ("Fasteners"
// document, V124: Screw, Nut) placed by Onshape's instantiator at the holes, lengths chosen from the
// grip. Route B (Standard content) has no FeatureScript entry: see docs/capabilities.md.
// Numbers copied from intake_low_shooter.fs (not imported: its parts stay as they are): the motor plate
// (y 5.125..5.375) and the left side plate (y 6.375..6.625), the 1 in belt gap between them.
Screw::import(path : "77461d97ef7c9d816f0c7351/9dc50e5092e6c52392b34c02/33a58862fedc0f265077f7dd", version : "9751848c2174835e93950214");
Nut::import(path : "77461d97ef7c9d816f0c7351/9dc50e5092e6c52392b34c02/7ea1af35e52d2ba86db5870a", version : "c85b276c6012033f00c20052");
// Kraken X44 at the team's pin: its face holes take the face bolts, its housing is a clash target
X44::import(path : "15710549e439233462c28b22/d30a4e26d86f871b72651e91/a34a21b2bfa0e199c0b98c91", version : "6adf3538bca1b04a38578014");

const PT = 0.25;
const SIDE_IN = 6.375;         // left side plate's inboard face; outboard 6.625
const MP_Y = 5.375;            // motor plate's outboard face (belt gap side); inboard 5.125
const ROLLER = [10.75, 1.0];
const BEARING_D = 1.125;
const HOLE10 = 0.201;
const BELT_C = 2.6207;
const TILT = 20;
const MOTOR = [ROLLER[0] - BELT_C * sin(TILT * degree), ROLLER[1] + BELT_C * cos(TILT * degree)];
const PILOT_D = 0.77;
const SHAFT_CLEAR_D = 0.75;
const BOLT_R = 1.375 / 2;
const SIDE_OUTLINE = [[11.95, 0.75], [11.95, 4.5], [8.25, 4.5], [8.25, 1.85], [10.0, 0.25], [11.45, 0.25]];
const MOTOR_OUTLINE = [[8.25, 2.25], [10.95, 2.25], [10.95, 4.5], [8.25, 4.5]];
const STANDOFFS = [[8.55, 4.2], [10.6, 4.2], [8.6, 2.65]];
const COUNTERSUNK = [false, true, false];
// the intake's countersink is 0.40 in; FRCDesignLib's #10 flat head is 0.411 in (82 deg, theoretical sharp,
// as ANSI B18.6.3 gives it) and overlapped it (this test, 2026-12-05). Sized to the head + 0.01 in here.
const CSK_D_INTAKE = 0.40;
const CSK_D = 0.421;
const ANGLE_HOLES_B = [[11.5, 3.0], [11.5, 4.0]];
const GAP = SIDE_IN - MP_Y;    // 1 in: one WCP-0204 round spacer
const SPACER_OD = 0.375;
const SPACER_ID = 0.196;
// the X44's face has 11 tapped holes on the 1.375 in circle, 30 deg apart, none at its local +x (found
// 2026-12-05 by this test): turned 30 deg about its axis, all four of our 0/90/180/270 deg holes land on one
const X44_ROT = 30;

// #10-32
const P = 1 / 32;              // thread pitch
const MIN_SHOWING = 2;         // threads past a Nylock's top
const MIN_ENGAGE = 1.5 * 0.19; // thread engagement in a tapped hole (1.5 D)
const BOTTOM_CLEAR = 0.03;     // screw tip short of a blind hole's bottom
// stock lengths (FRCDesign's fastener tables, robot-education/robot-code fastenerTables.gen.fs):
// WCP #10-32 button head, and the generic flat head set
const STOCK_BUTTON = [0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0, 1.125, 1.25, 1.375, 1.5, 1.625, 1.75, 1.875, 2.0, 2.25, 2.5, 2.75, 3.0];
const STOCK_FLAT = [0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0, 1.125, 1.25, 1.375, 1.5, 1.625, 1.75, 2.0, 2.25, 2.5, 3.0];

function lengthConf(L is number)
{
    const t = [[0.25, Screw::length_conf.IN_0_25], [0.375, Screw::length_conf.IN_0_375], [0.5, Screw::length_conf.IN_0_5],
            [0.625, Screw::length_conf.IN_0_625], [0.75, Screw::length_conf.IN_0_75], [0.875, Screw::length_conf.IN_0_875],
            [1.0, Screw::length_conf.IN_1], [1.125, Screw::length_conf.IN_1_125], [1.25, Screw::length_conf.IN_1_25],
            [1.375, Screw::length_conf.IN_1_375], [1.5, Screw::length_conf.IN_1_5], [1.625, Screw::length_conf.IN_1_625],
            [1.75, Screw::length_conf.IN_1_75], [1.875, Screw::length_conf.IN_1_875], [2.0, Screw::length_conf.IN_2],
            [2.25, Screw::length_conf.IN_2_25], [2.5, Screw::length_conf.IN_2_5], [2.75, Screw::length_conf.IN_2_75], [3.0, Screw::length_conf.IN_3]];
    for (var r in t)
        if (abs(r[0] - L) < 1e-6)
            return r[1];
    throw regenError("no length option " ~ L);
}

// shortest stock length >= need (through bolt), or longest <= limit (blind hole)
function atLeast(stock is array, need is number)
{
    for (var L in stock)
        if (L >= need - 1e-6)
            return L;
    return undefined;
}

function atMost(stock is array, limit is number)
{
    var best = undefined;
    for (var L in stock)
        if (L <= limit + 1e-6)
            best = L;
    return best;
}

function w(x is number, y is number, z is number) returns Vector
{
    return vector(x * inch, y * inch, z * inch);
}

function r4(v) returns string
{
    return toString(roundToPrecision(v, 4));
}

function plateXZ(context is Context, id is Id, name is string, yOuter is number, outline is array, holes is array) returns Query
{
    const pl = plane(w(0, yOuter, 0), vector(0, -1, 0), vector(1, 0, 0));
    const sk = newSketchOnPlane(context, id + "sk", { "sketchPlane" : pl });
    var pts = [];
    for (var v in append(outline, outline[0]))
        pts = append(pts, vector(v[0], v[1]) * inch);
    skPolyline(sk, "outline", { "points" : pts });
    for (var i = 0; i < size(holes); i += 1)
        skCircle(sk, "hole" ~ i, { "center" : vector(holes[i][0][0], holes[i][0][1]) * inch, "radius" : holes[i][1] * inch / 2 });
    skSolve(sk);
    opExtrude(context, id + "ex", { "entities" : qSketchRegion(id + "sk", true), "direction" : vector(0, -1, 0), "endBound" : BoundingType.BLIND, "endDepth" : PT * inch });
    opDeleteBodies(context, id + "del", { "entities" : qCreatedBy(id + "sk") });
    const body = qCreatedBy(id + "ex", EntityType.BODY);
    setProperty(context, { "entities" : body, "propertyType" : PropertyType.NAME, "value" : name });
    return body;
}

// a frame at (x, y, z) whose local z runs along world +y (s = 1) or -y (s = -1): library fasteners have
// their axis on local z (screw: under the head at z 0 for button heads, top of a flat head at z 0, shank
// toward -z; nut: bearing face at z 0, body toward +z)
function frameY(x is number, y is number, z is number, s is number) returns Transform
{
    return toWorld(coordSystem(w(x, y, z), vector(1, 0, 0), vector(0, s, 0)));
}

// offset (in) of the nearest cylinder of radius r0..r1 along y from the line (x, z)
function axisOff(context is Context, body is Query, xz is array, r0 is number, r1 is number) returns number
{
    var best = 1e9;
    for (var f in evaluateQuery(context, qGeometry(qOwnedByBody(body, EntityType.FACE), GeometryType.CYLINDER)))
    {
        const c = evSurfaceDefinition(context, { "face" : f });
        const r = c.radius / inch;
        if (r < r0 || r > r1 || abs(abs(c.coordSystem.zAxis[1]) - 1) > 1e-6)
            continue;
        const o = c.coordSystem.origin / inch;
        best = min(best, sqrt((o[0] - xz[0]) ^ 2 + (o[2] - xz[1]) ^ 2));
    }
    return best;
}

function yRange(context is Context, body is Query) returns array
{
    const bb = evBox3d(context, { "topology" : body, "tight" : true });
    return [bb.minCorner[1] / inch, bb.maxCorner[1] / inch];
}

// labels of the targets ([query, label]) that `tool` overlaps (abutting faces are not clashes)
function clashes(context is Context, tool is Query, targets is array) returns array
{
    var out = [];
    for (var t in targets)
    {
        if (t[0] == tool)
            continue;
        for (var c in evCollision(context, { "tools" : tool, "targets" : t[0] }))
        {
            if (!match(toString(c["type"]), "ABUT.*").hasMatch)
            {
                out = append(out, t[1]);
                break;
            }
        }
    }
    return out;
}

annotation { "Feature Type Name" : "Cortex fastener test" }
export const cxFastenerTest = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        annotation { "Name" : "Simplified X44 model", "Default" : false }
        definition.x44Simple is boolean;
        annotation { "Name" : "Turn the X44 30 deg (its holes on ours)", "Default" : true }
        definition.x44Turn is boolean;
        annotation { "Name" : "Intake's 0.40 in countersink", "Default" : false }
        definition.intakeCsk is boolean;
    }
    {
        // the two plates, holes as in the intake
        var sideHoles = [[ROLLER, BEARING_D], [MOTOR, SHAFT_CLEAR_D]];
        for (var h in concatenateArrays([ANGLE_HOLES_B, STANDOFFS]))
            sideHoles = append(sideHoles, [h, HOLE10]);
        var x44Holes = [];
        for (var a in [0, 90, 180, 270])
            x44Holes = append(x44Holes, [MOTOR[0] + BOLT_R * cos(a * degree), MOTOR[1] + BOLT_R * sin(a * degree)]);
        var motorHoles = [[MOTOR, PILOT_D]];
        for (var h in concatenateArrays([STANDOFFS, x44Holes]))
            motorHoles = append(motorHoles, [h, HOLE10]);
        const sideL = plateXZ(context, id + "sideL", "Intake Side Plate L", SIDE_IN + PT, SIDE_OUTLINE, sideHoles);
        const motorPlate = plateXZ(context, id + "motor", "Intake Motor Plate", MP_Y, MOTOR_OUTLINE, motorHoles);
        const yIn = MP_Y - PT;
        const cskD = definition.intakeCsk ? CSK_D_INTAKE : CSK_D;
        const cskDepth = (cskD - HOLE10) / 2 / tan(41 * degree);
        for (var i = 0; i < size(STANDOFFS); i += 1)
        {
            if (!COUNTERSUNK[i])
                continue;
            const s = STANDOFFS[i];
            fCone(context, id + ("csk" ~ i), { "topCenter" : w(s[0], yIn - 0.02, s[1]), "bottomCenter" : w(s[0], yIn + cskDepth, s[1]),
                        "topRadius" : (cskD / 2 + 0.02 * tan(41 * degree)) * inch, "bottomRadius" : HOLE10 / 2 * inch });
            opBoolean(context, id + ("cskCut" ~ i), { "tools" : qCreatedBy(id + ("csk" ~ i), EntityType.BODY), "targets" : motorPlate, "operationType" : BooleanOperationType.SUBTRACTION });
        }
        // the belt-gap standoffs: WCP-0204 round spacers (custom bodies with WCP's properties)
        var spacers = [];
        for (var i = 0; i < size(STANDOFFS); i += 1)
        {
            const s = STANDOFFS[i];
            const sid = id + ("sp" ~ i);
            fCylinder(context, sid + "o", { "topCenter" : w(s[0], SIDE_IN, s[1]), "bottomCenter" : w(s[0], MP_Y, s[1]), "radius" : SPACER_OD / 2 * inch });
            fCylinder(context, sid + "i", { "topCenter" : w(s[0], SIDE_IN + 0.1, s[1]), "bottomCenter" : w(s[0], MP_Y - 0.1, s[1]), "radius" : SPACER_ID / 2 * inch });
            opBoolean(context, sid + "cut", { "tools" : qCreatedBy(sid + "i", EntityType.BODY), "targets" : qCreatedBy(sid + "o", EntityType.BODY), "operationType" : BooleanOperationType.SUBTRACTION });
            const sp = qCreatedBy(sid + "o", EntityType.BODY);
            setProperty(context, { "entities" : sp, "propertyType" : PropertyType.NAME, "value" : ".196 in ID x 3/8 in OD x 1 in Aluminum Spacer" });
            setProperty(context, { "entities" : sp, "propertyType" : PropertyType.PART_NUMBER, "value" : "WCP-0204" });
            setProperty(context, { "entities" : sp, "propertyType" : PropertyType.VENDOR, "value" : "West Coast Products" });
            setProperty(context, { "entities" : sp, "propertyType" : PropertyType.MATERIAL, "value" : material("Aluminum 6061-T6", 2.70 * gram / centimeter ^ 3) });
            spacers = append(spacers, sp);
        }

        // 1) nuts and the X44 first: their sizes set the bolt lengths
        //    nuts: standoffs 1 and 3 on the motor plate's inboard face (bolt head outboard on the side plate);
        //    standoff 2 (countersunk, flat head flush on the motor plate's inboard face) on the side plate's
        //    outboard face
        const nutConf = { "size" : Nut::size_conf.NO_10_32, "type" : Nut::type_conf.NYLOCK };
        const i1 = newInstantiator(id + "i1");
        var nuts = [];
        for (var i = 0; i < size(STANDOFFS); i += 1)
        {
            const s = STANDOFFS[i];
            const seat = COUNTERSUNK[i] ? [SIDE_IN + PT, 1] : [yIn, -1];
            nuts = append(nuts, [addInstance(i1, Nut::build, { "configuration" : nutConf, "transform" : frameY(s[0], seat[0], s[1], seat[1]) }), s, seat]);
        }
        const rot = definition.x44Turn ? X44_ROT * degree : 0 * degree;
        const qx = addInstance(i1, X44::build, {
                    "configuration" : { "Include_Back_Cap" : true, "Simplified_Model" : definition.x44Simple },
                    "transform" : toWorld(coordSystem(w(MOTOR[0], yIn, MOTOR[1]), vector(cos(rot), 0, sin(rot)), vector(0, 1, 0))) });
        instantiate(context, i1);
        const x44 = qx->qBodyType(BodyType.SOLID);
        const nutH = yRange(context, nuts[0][0]->qBodyType(BodyType.SOLID));
        const H = nutH[1] - nutH[0];

        // the X44's face holes (cylinders r 0.07..0.1 in along y within 0.1 in of the face) and their depth:
        // a ray from just outside the face down each plate hole's axis
        var x44Found = [];
        for (var f in evaluateQuery(context, qGeometry(qOwnedByBody(x44, EntityType.FACE), GeometryType.CYLINDER)))
        {
            const c = evSurfaceDefinition(context, { "face" : f });
            const o = c.coordSystem.origin / inch;
            if (c.radius / inch < 0.07 || c.radius / inch > 0.1 || abs(abs(c.coordSystem.zAxis[1]) - 1) > 1e-6)
                continue;
            if (sqrt((o[0] - MOTOR[0]) ^ 2 + (o[2] - MOTOR[1]) ^ 2) > 1.2)
                continue;
            var dup = false;
            for (var q in x44Found)
                if (abs(q[0] - o[0]) < 1e-4 && abs(q[1] - o[2]) < 1e-4)
                    dup = true;
            if (!dup)
                x44Found = append(x44Found, [o[0], o[2], c.radius / inch]);
        }
        var depth = 1e9;
        var x44Line = "CX fastener x44 face_holes_found=" ~ size(x44Found);
        var x44Miss = [];
        for (var i = 0; i < size(x44Holes); i += 1)
        {
            const h = x44Holes[i];
            var near = 1e9;
            for (var q in x44Found)
                near = min(near, sqrt((q[0] - h[0]) ^ 2 + (q[1] - h[1]) ^ 2));
            const hits = evRaycast(context, { "entities" : x44, "ray" : line(w(h[0], yIn + 0.01, h[1]), vector(0, -1, 0)) });
            const d = size(hits) > 0 ? hits[0].distance / inch - 0.01 : 1e9;
            // a plate hole with no X44 hole behind it gets no bolt: it is reported, not filled
            if (near < 0.002)
                depth = min(depth, d);
            else
                x44Miss = append(x44Miss, i);
            x44Line ~= " [" ~ (i * 90) ~ "deg hole_off=" ~ r4(near) ~ " depth=" ~ r4(d) ~ "]";
        }
        println(x44Line);
        // where the X44's holes are, in polar coordinates round its axis (r in, angle deg from +x toward +z)
        var polar = "CX fastener x44 holes_polar";
        for (var q in x44Found)
        {
            const dx = q[0] - MOTOR[0];
            const dz = q[1] - MOTOR[1];
            polar ~= " r" ~ r4(sqrt(dx ^ 2 + dz ^ 2)) ~ "@" ~ r4(atan2(dz * inch, dx * inch) / degree) ~ "/d" ~ r4(2 * q[2]);
        }
        println(polar);

        // 2) bolt lengths from the grip
        const grip = PT + GAP + PT;                  // side plate + spacer + motor plate
        const needThrough = grip + H + MIN_SHOWING * P;
        const lButton = atLeast(STOCK_BUTTON, needThrough);
        const lFlat = atLeast(STOCK_FLAT, needThrough);  // a flat head's length includes the head; its top is flush
        const lFace = atMost(STOCK_BUTTON, PT + depth - BOTTOM_CLEAR);
        println("CX fastener grip standoff=" ~ r4(grip) ~ " nylock_h=" ~ r4(H) ~ " need=" ~ r4(needThrough) ~ " button=" ~ lButton ~ " flat=" ~ lFlat
                    ~ " | x44 face: plate=" ~ PT ~ " hole_depth=" ~ r4(depth) ~ " button=" ~ lFace ~ " engage=" ~ (lFace == undefined ? "-" : r4(lFace - PT) ~ " (" ~ r4((lFace - PT) / P) ~ " threads)")
                    ~ (lFace != undefined && lFace - PT < MIN_ENGAGE ? " note: under 1.5 D, the X44's 0.25 in holes allow no more" : ""));

        const i2 = newInstantiator(id + "i2");
        // [query, kind, hole (x, z), seat y, s (head side, +1 = +y), length, plate owning the seat]
        var screws = [];
        // WCP button heads (the team's stock); WCP sells no #10-32 flat head ("Invalid enum option: FLAT
        // selected for parameter: head" with vendor WCP), so the countersunk hole takes McMaster-Carr's
        const conf = function(head, L)
            {
                return { "vendor" : head == Screw::head_conf.FLAT ? Screw::vendor_conf.MCMASTER : Screw::vendor_conf.WCP,
                        "size" : Screw::size_conf.NO_10_32, "head" : head,
                        "finish" : head == Screw::head_conf.FLAT ? Screw::finish_conf.ZINC_PLATED : Screw::finish_conf.BLACK, "length" : lengthConf(L) };
            };
        for (var i = 0; i < size(STANDOFFS); i += 1)
        {
            const s = STANDOFFS[i];
            if (COUNTERSUNK[i])
                screws = append(screws, [addInstance(i2, Screw::build, { "configuration" : conf(Screw::head_conf.FLAT, lFlat), "transform" : frameY(s[0], yIn, s[1], -1) }),
                            "standoff" ~ (i + 1) ~ "_flat", s, yIn, -1, lFlat]);
            else
                screws = append(screws, [addInstance(i2, Screw::build, { "configuration" : conf(Screw::head_conf.BUTTON, lButton), "transform" : frameY(s[0], SIDE_IN + PT, s[1], 1) }),
                            "standoff" ~ (i + 1) ~ "_button", s, SIDE_IN + PT, 1, lButton]);
        }
        if (lFace != undefined)
            for (var i = 0; i < size(x44Holes); i += 1)
            {
                if (isIn(i, x44Miss))
                    continue;
                const h = x44Holes[i];
                screws = append(screws, [addInstance(i2, Screw::build, { "configuration" : conf(Screw::head_conf.BUTTON, lFace), "transform" : frameY(h[0], MP_Y, h[1], 1) }),
                            "x44_" ~ (i + 1) ~ "_button", h, MP_Y, 1, lFace]);
            }
        instantiate(context, i2);
        // FRCDesignLib V124 gives McMaster's #10-32 x 2 in flat head (black and zinc) the part number "null":
        // our feature owns the derived bodies, so it can fill the gap (a marked placeholder until a person
        // looks the number up; getProperty can't tell us whether the library had one)
        for (var sc in screws)
            if (match(sc[1], ".*_flat").hasMatch)
                setProperty(context, { "entities" : sc[0]->qBodyType(BodyType.SOLID), "propertyType" : PropertyType.PART_NUMBER,
                            "value" : "TBD: McMaster #10-32 x " ~ sc[5] ~ " in flat head (FRCDesignLib has none)" });

        // 3) report: landing, length, clashes
        var all = [];
        var targets = [[sideL, "side_plate"], [motorPlate, "motor_plate"], [x44, "x44"]];
        for (var i = 0; i < size(spacers); i += 1)
            targets = append(targets, [spacers[i], "spacer" ~ (i + 1)]);
        for (var i = 0; i < size(nuts); i += 1)
        {
            all = append(all, nuts[i][0]->qBodyType(BodyType.SOLID));
            targets = append(targets, [nuts[i][0]->qBodyType(BodyType.SOLID), "nut" ~ (i + 1)]);
        }
        for (var sc in screws)
        {
            all = append(all, sc[0]->qBodyType(BodyType.SOLID));
            targets = append(targets, [sc[0]->qBodyType(BodyType.SOLID), sc[1]]);
        }
        // nominal: a screw's thread in its own nut or in the X44's tapped hole (modelled at the minor
        // diameter, as in an assembly's interference check)
        const nominal = function(who is string, what is string) returns boolean
            {
                if (what == "x44" && match(who, "x44_.*").hasMatch)
                    return true;
                const m = match(who, "standoff([0-9]).*");
                if (m.hasMatch && what == ("nut" ~ m.captures[1]))
                    return true;
                const n = match(who, "nut([0-9])");
                return n.hasMatch && match(what, ("standoff" ~ n.captures[1] ~ "_.*")).hasMatch;
            };
        var worst = 0;
        var nClash = 0;
        var ok = 0;
        for (var sc in screws)
        {
            const b = sc[0]->qBodyType(BodyType.SOLID);
            const nb = size(evaluateQuery(context, b));
            const yr = yRange(context, b);
            const off = axisOff(context, b, sc[2], 0.07, 0.1);
            // button: head up (s), shank tip at seat - s*L; flat: top flush at the seat, tip at seat - s*L
            const tip = sc[3] - sc[4] * sc[5];
            const tipErr = sc[4] > 0 ? abs(yr[0] - tip) : abs(yr[1] - tip);
            const headSide = sc[4] > 0 ? yr[1] - sc[3] : sc[3] - yr[0];
            const bx = evBox3d(context, { "topology" : b, "tight" : true });
            const headD = (bx.maxCorner[0] - bx.minCorner[0]) / inch;
            var fit = "";
            if (match(sc[1], "standoff.*").hasMatch)
            {
                const show = (sc[5] - grip - H) / P;
                fit = " grip=" ~ r4(grip) ~ "+nut " ~ r4(H) ~ " showing_threads=" ~ r4(show) ~ (show >= MIN_SHOWING ? " LEN_OK" : " LEN_SHORT");
                if (show >= MIN_SHOWING)
                    ok += 1;
            }
            else
            {
                const eng = sc[5] - PT;
                fit = " engage=" ~ r4(eng) ~ " bottom_clear=" ~ r4(depth - eng) ~ (depth - eng >= BOTTOM_CLEAR - 1e-6 ? " LEN_OK" : " BOTTOMS");
                if (depth - eng >= BOTTOM_CLEAR - 1e-6)
                    ok += 1;
            }
            var c = [];
            var nom = [];
            for (var t in clashes(context, b, targets))
            {
                if (nominal(sc[1], t))
                    nom = append(nom, t);
                else
                    c = append(c, t);
            }
            nClash += size(c);
            const err = max(off, tipErr);
            worst = max(worst, err);
            println("CX fastener " ~ sc[1] ~ " L=" ~ sc[5] ~ " bodies=" ~ nb ~ " axis_off=" ~ r4(off) ~ " tip_err=" ~ r4(tipErr) ~ " head_above_seat=" ~ r4(headSide) ~ " head_d=" ~ r4(headD) ~ fit ~ " clash=" ~ toString(c) ~ " nominal=" ~ toString(nom));
        }
        for (var i = 0; i < size(nuts); i += 1)
        {
            const n = nuts[i];
            const b = n[0]->qBodyType(BodyType.SOLID);
            const yr = yRange(context, b);
            const faceErr = n[2][1] > 0 ? abs(yr[0] - n[2][0]) : abs(yr[1] - n[2][0]);
            const off = axisOff(context, b, n[1], 0.07, 0.1);
            var c = [];
            var nom = [];
            for (var t in clashes(context, b, targets))
            {
                if (nominal("nut" ~ (i + 1), t))
                    nom = append(nom, t);
                else
                    c = append(c, t);
            }
            nClash += size(c);
            worst = max(worst, max(off, faceErr));
            println("CX fastener nut" ~ (i + 1) ~ " h=" ~ r4(yr[1] - yr[0]) ~ " axis_off=" ~ r4(off) ~ " face_err=" ~ r4(faceErr) ~ " y=" ~ r4(yr[0]) ~ ".." ~ r4(yr[1]) ~ " clash=" ~ toString(c) ~ " nominal=" ~ toString(nom));
        }
        // every #10 hole in the motor plate gets exactly one screw on its axis, a flat head where countersunk
        var holeLine = "";
        var holesOk = 0;
        var holes = concatenateArrays([STANDOFFS, x44Holes]);
        for (var i = 0; i < size(holes); i += 1)
        {
            var n = 0;
            var kind = "";
            for (var sc in screws)
                if (axisOff(context, sc[0]->qBodyType(BodyType.SOLID), holes[i], 0.07, 0.1) < 0.001)
                {
                    n += 1;
                    kind = sc[1];
                }
            const csk = i < size(STANDOFFS) && COUNTERSUNK[i];
            const right = n == 1 && (csk == match(kind, ".*_flat").hasMatch);
            if (right)
                holesOk += 1;
            else
                holeLine ~= " " ~ i ~ ":" ~ n ~ ":" ~ kind;
        }
        // the outboard stack against the MK5n (modules start at |y| 6.75: information only, not in this test)
        var outboard = 0;
        for (var q in all)
            outboard = max(outboard, yRange(context, q)[1]);
        println("CX fastener summary holes=" ~ holesOk ~ "/" ~ size(holes) ~ holeLine ~ " fasteners=" ~ size(all) ~ " worst_err_in=" ~ r4(worst)
                    ~ " lengths_ok=" ~ ok ~ "/" ~ size(screws) ~ " clashes=" ~ nClash ~ " outboard_y=" ~ r4(outboard) ~ " (MK5n at 6.75)");
    });
