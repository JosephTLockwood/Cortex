FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");
// the archetypes (Feature Studio "Archetypes" of "Cortex Library", same document): cxShooterConn, hoodTop, the concept
export import(path : "2e201f2b15e0fabe47e264e4", version : "d021ab347051ad0206535a87");
// the intake detail's plate and placer helpers (Feature Studio "Intake OTB", same document)
Intake::import(path : "2d783ceed3edb51b1aec2f6d", version : "d24c38cb6a8c20207061fb20");
Motors::import(path : "da7368015b88f1621cad03fe", version : "f929807614bd232e9d09cb9e");
Fasteners::import(path : "147e5dedb68e9fff69d618c1", version : "8d4f38ac6b94f46fad327043");
Belts::import(path : "5ef4f66bb9639f0138a34c45", version : "1065054c74915d0955540a48");
// the pinned flanged bearing (WCP-0783), as intake_otb.fs has it
Bearing::import(path : "836cd26e60025118646fa104/012dfd9839386d9ff4af51d2/9fe8615fbcd734feb310f8f1", version : "0eacb182c42f76b9e916c0f1");

// DETAILED FLYWHEEL SHOOTER (Phase C part 2, 2026-12-07): the archetype cxShooter made real at the
// archetype's own numbers (cxShooterSpec, the concept's axle and hood), so its connectors (mount, pivot,
// handoff_in, exit1..n) are the same and the concept's hand-off check and exits run unchanged.
// cxShooterDetail(context, id, s) returns what cxShooter returns; the concept takes it through
// `shooterBuild` (cxRobot, archetypes.fs).
//
// Robot frame, inches: x forward, y left, z up. Across, from the lanes (|y| < lanes x piece / 2) out:
// - a 1/4 in hood arm on a flanged bearing on the axle (1/32 in from the lane), flange outboard;
// - 3/16 in gap; a 1/4 in side plate with the axle's bearing, flange inboard;
// - 1 in belt gap on three WCP-0204 spacers (flat heads countersunk on the side plate's inboard face,
//   the hood arm sweeps 3/16 in from it); the 36T on the axle, the 24T on the X60;
// - a 1/4 in motor plate, the X60 on its outboard face, shaft inboard.
// Axle: 1/2 in hex, a flywheel per lane (4 in x 2 in, centred on the lane), hex spacers between.
// Drive: X60 24T : 36T HTD 9 mm = 1.5:1 (cxShooterSpec, two lanes), 65T belt at 3.4242 in
// (cortex.calc belt_for), the motor MOTOR_DEG round from the axle (back and down: clear of the bin).
// Hood: 1/8 in polycarbonate, an arc at the archetype's radius (cxHoodR: the wheel plus 1 - squeeze of a piece) from the lip's
// tangent back HOOD_ARC deg, and a flat lip 5.5 in along the hood angle; two tapped standoffs hold it
// between the arms. Built at hood 0 (lip along +x), turned to the pose's hood about the axle (axis -y).
// Not detailed (each on a "CX shooter_detail gap" line): the side plates' mounts, the hood's actuator,
// the flywheels (stand-ins: no wheel in the pins), shaft collars.

const PT = 0.25;
const LANE_CLEAR = 1 / 32;      // lane edge to hood arm
const ARM_GAP = 0.1875;         // hood arm to side plate: both bearing flanges sit in it
const BELT_GAP = 1.0;           // side plate to motor plate (WCP-0204)
const AXLE_SPACER = 0.25;       // side plate's outboard face to the 36T
const PINION_SPACER = 0.1875;   // motor plate to the 24T
const W_PULLEY = 0.5625;
const AXLE_PAST = 0.0625;       // axle past the 36T (a collar's worth is a gap line)
const WHEEL_W = 2.0;
const WHEEL_LB = 0.75;          // ESTIMATED: a 4 x 2 in urethane flywheel with a hex hub
const T_AXLE = 36;
const T_MOTOR = 24;
const T_BELT = 65;
const BELT_C = 3.4242;          // cortex.calc belt_for("HTD", 24, 36, 65): 86.976 mm
const MOTOR_DEG = 225;
const STANDOFFS_UV = [[0.5, 1.75], [0.5, -1.75], [1.0, 1.6]];   // [u fraction of C or C + v, v]: see below
const SHEET_T = 0.125;
const LIP = 5.5;
const HOOD_ARC_END = 212;       // the arc's back end at the highest hood (deg): clear of handoff_in at 225
const HOLE10 = 0.201;
const TAP10 = 0.159;
const TAP_DEPTH = 0.6;
const BEARING_D = 1.125;
const CSK_D = 0.421;
const RHO = { "al" : 2.70, "pc" : 1.20, "steel" : 7.85 };
const X60_LB = 1.2;

function w(x is number, y is number, z is number) returns Vector
{
    return vector(x, y, z) * inch;
}

function r4(v) returns string
{
    return toString(roundToPrecision(v, 4));
}

function r2(v) returns string
{
    return toString(roundToPrecision(v, 2));
}

function inV(v is Vector) returns string
{
    return r4(v[0] / inch) ~ "," ~ r4(v[1] / inch) ~ "," ~ r4(v[2] / inch);
}

// a tube along y through (x, z) from y0 down to y1
function tubeAlongY(context is Context, id is Id, x is number, z is number, y0 is number, y1 is number, od is number, idd is number) returns Query
{
    fCylinder(context, id + "o", { "topCenter" : w(x, y0, z), "bottomCenter" : w(x, y1, z), "radius" : od / 2 * inch });
    fCylinder(context, id + "i", { "topCenter" : w(x, y0 + 0.1, z), "bottomCenter" : w(x, y1 - 0.1, z), "radius" : idd / 2 * inch });
    opBoolean(context, id + "cut", { "tools" : qCreatedBy(id + "i", EntityType.BODY), "targets" : qCreatedBy(id + "o", EntityType.BODY), "operationType" : BooleanOperationType.SUBTRACTION });
    return qCreatedBy(id + "o", EntityType.BODY);
}

// a rod along y through (x, z) from y0 down to y1, tapped `depth` deep at each end
function tappedRod(context is Context, id is Id, x is number, z is number, y0 is number, y1 is number, od is number, tap is number, depth is number) returns Query
{
    fCylinder(context, id + "o", { "topCenter" : w(x, y0, z), "bottomCenter" : w(x, y1, z), "radius" : od / 2 * inch });
    fCylinder(context, id + "t0", { "topCenter" : w(x, y0 + 0.1, z), "bottomCenter" : w(x, y0 - depth, z), "radius" : tap / 2 * inch });
    fCylinder(context, id + "t1", { "topCenter" : w(x, y1 + depth, z), "bottomCenter" : w(x, y1 - 0.1, z), "radius" : tap / 2 * inch });
    opBoolean(context, id + "cut", { "tools" : qUnion([qCreatedBy(id + "t0", EntityType.BODY), qCreatedBy(id + "t1", EntityType.BODY)]), "targets" : qCreatedBy(id + "o", EntityType.BODY),
                "operationType" : BooleanOperationType.SUBTRACTION });
    return qCreatedBy(id + "o", EntityType.BODY);
}

// a flywheel stand-in: OD x width centred on y, a 1/2 in hex bore
function flywheel(context is Context, id is Id, x is number, z is number, y is number, od is number) returns Query
{
    fCylinder(context, id + "d", { "topCenter" : w(x, y + WHEEL_W / 2, z), "bottomCenter" : w(x, y - WHEEL_W / 2, z), "radius" : od / 2 * inch });
    const sk = newSketchOnPlane(context, id + "sk", { "sketchPlane" : plane(w(x, y + WHEEL_W / 2 + 0.05, z), vector(0, -1, 0), vector(1, 0, 0)) });
    var pts = [];
    const r = 0.503 / 2 / cos(30 * degree);
    for (var k = 0; k <= 6; k += 1)
        pts = append(pts, vector(x + r * cos(k * 60 * degree), z + r * sin(k * 60 * degree)) * inch);
    skPolyline(sk, "hex", { "points" : pts });
    skSolve(sk);
    opExtrude(context, id + "hx", { "entities" : qSketchRegion(id + "sk"), "direction" : vector(0, -1, 0), "endBound" : BoundingType.BLIND, "endDepth" : (WHEEL_W + 0.1) * inch });
    opBoolean(context, id + "cut", { "tools" : qCreatedBy(id + "hx", EntityType.BODY), "targets" : qCreatedBy(id + "d", EntityType.BODY), "operationType" : BooleanOperationType.SUBTRACTION });
    opDeleteBodies(context, id + "del", { "entities" : qCreatedBy(id + "sk") });
    return qCreatedBy(id + "d", EntityType.BODY);
}

// the hood sheet at hood 0, axle at (ax, az): the lip from the tangent point (0, hr) 5.5 in along +x, the arc
// from 90 deg back to 90 + arc deg, SHEET_T thick outward; from y yIn down to -yIn
function hoodSheet(context is Context, id is Id, ax is number, az is number, hr is number, arc is number, yIn is number) returns Query
{
    const sk = newSketchOnPlane(context, id + "sk", { "sketchPlane" : plane(w(0, yIn, 0), vector(0, -1, 0), vector(1, 0, 0)) });
    const ro = hr + SHEET_T;
    const p = function(r is number, a is number) returns Vector
        {
            return vector(ax + r * cos(a * degree), az + r * sin(a * degree)) * inch;
        };
    skLineSegment(sk, "l1", { "start" : vector(ax + LIP, az + hr) * inch, "end" : p(hr, 90) });
    skArc(sk, "a1", { "start" : p(hr, 90), "mid" : p(hr, 90 + arc / 2), "end" : p(hr, 90 + arc) });
    skLineSegment(sk, "l2", { "start" : p(hr, 90 + arc), "end" : p(ro, 90 + arc) });
    skArc(sk, "a2", { "start" : p(ro, 90 + arc), "mid" : p(ro, 90 + arc / 2), "end" : p(ro, 90) });
    skLineSegment(sk, "l3", { "start" : p(ro, 90), "end" : vector(ax + LIP, az + ro) * inch });
    skLineSegment(sk, "l4", { "start" : vector(ax + LIP, az + ro) * inch, "end" : vector(ax + LIP, az + hr) * inch });
    skSolve(sk);
    opExtrude(context, id + "ex", { "entities" : qSketchRegion(id + "sk"), "direction" : vector(0, -1, 0), "endBound" : BoundingType.BLIND, "endDepth" : 2 * yIn * inch });
    opDeleteBodies(context, id + "del", { "entities" : qCreatedBy(id + "sk") });
    return qCreatedBy(id + "ex", EntityType.BODY);
}

export function cxShooterDetail(context is Context, id is Id, s is map) returns map
{
    const A = [s.axle[0] / inch, s.axle[2] / inch];
    const R = s.wheelR / inch;
    const piece = s.piece / inch;
    const lane = s.lanes * piece / 2;
    const armIn = lane + LANE_CLEAR;
    const armOut = armIn + PT;
    const plateIn = armOut + ARM_GAP;
    const plateOut = plateIn + PT;
    const mpIn = plateOut + BELT_GAP;
    const mpOut = mpIn + PT;
    const beltY = plateOut + AXLE_SPACER + W_PULLEY / 2;
    const axleEnd = plateOut + AXLE_SPACER + W_PULLEY + AXLE_PAST;
    const hr = cxHoodR(s) / inch;                 // the archetype's hood radius (hoodTop, the look)
    const arc = HOOD_ARC_END - 90 - s.hoodMax / degree;
    const deck = s.deck / inch;
    const AL = material("Aluminum 6061-T6", RHO.al * gram / centimeter ^ 3);
    // the motor and the motor plate's standoffs, in (u, v): u from the axle toward the motor, v across
    const md = MOTOR_DEG * degree;
    const uDir = [cos(md), sin(md)];
    const vDir = [-sin(md), cos(md)];
    const at = function(u is number, v is number) returns array
        {
            return [A[0] + u * uDir[0] + v * vDir[0], A[1] + u * uDir[1] + v * vDir[1]];
        };
    const M = at(BELT_C, 0);
    const stand = [at(STANDOFFS_UV[0][0] * BELT_C, STANDOFFS_UV[0][1]), at(STANDOFFS_UV[1][0] * BELT_C, STANDOFFS_UV[1][1]), at(BELT_C + STANDOFFS_UV[2][1], 0)];

    // --- side plates: the axle's bearing, the standoffs (countersunk inboard) ------------------------
    const plateOutline = [[A[0] - 4.9, deck], [A[0] + R + 2, deck], [A[0] + R + 2, A[1] + R + 0.5], [A[0] + 1, A[1] + R + 1.5], [A[0] - 3.5, A[1] + R + 1.5], [A[0] - 4.9, A[1] + 1]];
    var plateHoles = [[A, BEARING_D]];
    for (var t in stand)
        plateHoles = append(plateHoles, [t, HOLE10]);
    const plateL = Intake::plateXZ(context, id + "plateL", plateOut, plateOutline, plateHoles);
    const plateR = Intake::plateXZ(context, id + "plateR", -plateIn, plateOutline, plateHoles);
    const cskDepth = (CSK_D - HOLE10) / 2 / tan(41 * degree);
    for (var sd in [1, -1])
        for (var i = 0; i < size(stand); i += 1)
        {
            const cid = id + ("csk" ~ (sd > 0 ? "L" : "R") ~ i);
            fCone(context, cid, { "topCenter" : w(stand[i][0], sd * (plateIn - 0.02), stand[i][1]), "bottomCenter" : w(stand[i][0], sd * (plateIn + cskDepth), stand[i][1]),
                        "topRadius" : (CSK_D / 2 + 0.02 * tan(41 * degree)) * inch, "bottomRadius" : HOLE10 / 2 * inch });
            opBoolean(context, cid + "cut", { "tools" : qCreatedBy(cid, EntityType.BODY), "targets" : sd > 0 ? plateL : plateR, "operationType" : BooleanOperationType.SUBTRACTION });
        }
    Intake::named(context, plateL, "Shooter Side Plate L", "5712-27-SHT-01", "1/4 in 6061 plate, waterjet; three countersinks inboard", AL);
    Intake::named(context, plateR, "Shooter Side Plate R", "5712-27-SHT-01", "1/4 in 6061 plate, waterjet (same part as L, turned over)", AL);
    // motor plates
    var mpOutline = [];
    for (var uv in [[0.9, 2.5], [BELT_C + 0.6, 1.9], [BELT_C + 2.1, 0.5], [BELT_C + 2.1, -0.5], [BELT_C + 0.6, -1.9], [0.9, -2.5]])
        mpOutline = append(mpOutline, at(uv[0], uv[1]));
    var mps = [];
    var m60s = [];
    for (var sd in [1, -1])
    {
        var mpHoles = [];
        for (var h in Motors::motorPlateHoles(w(M[0], sd * mpOut, M[1]), vector(0, -sd, 0), vector(1, 0, 0), ["X60"]))
            mpHoles = append(mpHoles, [[h[0][0] / inch, h[0][2] / inch], h[1]]);
        for (var t in stand)
            mpHoles = append(mpHoles, [t, HOLE10]);
        const mp = Intake::plateXZ(context, id + ("mp" ~ (sd > 0 ? "L" : "R")), sd > 0 ? mpOut : -mpIn, mpOutline, mpHoles);
        Intake::named(context, mp, "Shooter Motor Plate " ~ (sd > 0 ? "L" : "R"), "5712-27-SHT-02", "1/4 in 6061 plate, waterjet" ~ (sd > 0 ? "" : " (same part as L, turned over)"), AL);
        mps = append(mps, mp);
    }
    // hood: arms (at hood 0), sheet, standoffs
    var armOutline = [[A[0] + 1.0, A[1] - 1.0], [A[0] + LIP, A[1] + hr - 0.75], [A[0] + LIP, A[1] + hr + 0.75]];
    const nArc = ceil(arc / 10);
    for (var k = 0; k <= nArc; k += 1)
    {
        const a = (90 + arc * k / nArc) * degree;
        armOutline = append(armOutline, [A[0] + (hr + 0.75) * cos(a), A[1] + (hr + 0.75) * sin(a)]);
    }
    const aEnd = (90 + arc) * degree;
    armOutline = append(armOutline, [A[0] + 1.0 * cos(aEnd), A[1] + 1.0 * sin(aEnd)]);
    armOutline = append(armOutline, [A[0] - 1.0, A[1] - 1.0]);
    const midA = (90 + arc / 2) * degree;
    const hoodStand = [[A[0] + (hr + 0.4) * cos(midA), A[1] + (hr + 0.4) * sin(midA)], [A[0] + LIP - 0.75, A[1] + hr + 0.4]];
    var armHoles = [[A, BEARING_D]];
    for (var t in hoodStand)
        armHoles = append(armHoles, [t, HOLE10]);
    const armL = Intake::plateXZ(context, id + "armL", armOut, armOutline, armHoles);
    const armR = Intake::plateXZ(context, id + "armR", -armIn, armOutline, armHoles);
    Intake::named(context, armL, "Shooter Hood Arm L", "5712-27-SHT-03", "1/4 in 6061 plate, waterjet", AL);
    Intake::named(context, armR, "Shooter Hood Arm R", "5712-27-SHT-03", "1/4 in 6061 plate, waterjet (same part as L, turned over)", AL);
    const sheet = hoodSheet(context, id + "sheet", A[0], A[1], hr, arc, armIn);
    Intake::named(context, sheet, "Shooter Hood Sheet", "5712-27-SHT-04", "1/8 in polycarbonate, bent: " ~ r2(arc) ~ " deg at " ~ r4(hr) ~ " in radius and a " ~ r2(LIP) ~ " in lip",
        material("Polycarbonate", RHO.pc * gram / centimeter ^ 3));
    var hoodSO = [];
    for (var i = 0; i < size(hoodStand); i += 1)
    {
        const so = tappedRod(context, id + ("hso" ~ i), hoodStand[i][0], hoodStand[i][1], armIn, -armIn, 0.375, TAP10, TAP_DEPTH);
        Intake::named(context, so, "Shooter Hood Standoff", "5712-27-SHT-05", "3/8 in OD 6061 round, " ~ r4(2 * armIn) ~ " in, tapped 10-32 x " ~ r2(TAP_DEPTH) ~ " in deep both ends", AL);
        hoodSO = append(hoodSO, so);
    }
    // flywheels
    var wheels = [];
    for (var k = 0; k < s.lanes; k += 1)
    {
        const y = (k - (s.lanes - 1) / 2) * piece;
        const wh = flywheel(context, id + ("wheel" ~ k), A[0], A[1], y, 2 * R);
        Intake::named(context, wh, "Shooter Flywheel (stand-in)", "", r2(2 * R) ~ " x " ~ r2(WHEEL_W) ~ " in flywheel, 1/2 in hex bore: pick the wheel (ESTIMATED " ~ r2(WHEEL_LB) ~ " lb)", undefined);
        wheels = append(wheels, wh);
    }

    // --- the placer: axle, spacers, pulleys (FRCDesign), bearings, motors ----------------------------
    fCuboid(context, id + "anchor", { "corner1" : w(-1, -1, -1), "corner2" : w(0, 0, 0) });
    const anchor = qCreatedBy(id + "anchor", EntityType.BODY);
    var mcs = new box([]);
    const mc = function(n is string, x is number, y is number, z is number, sg is number) returns Query
        {
            const q = Intake::axisMc(context, id + ("mc" ~ n), anchor, x, y, z, sg);
            mcs[] = append(mcs[], q);
            return q;
        };
    const axle = Intake::hexShaft(context, id + "axle", mc("axle", A[0], axleEnd, A[1], -1), 2 * axleEnd);
    var spacers = [];
    const wheelOut = (s.lanes - 1) / 2 * piece + WHEEL_W / 2;
    if (s.lanes == 2)
        spacers = append(spacers, Intake::hexSpacer(context, id + "spMid", mc("spMid", A[0], piece / 2 - WHEEL_W / 2, A[1], -1), piece - WHEEL_W));
    var pAxle = [];
    var pMotor = [];
    for (var sd in [1, -1])
    {
        const n = sd > 0 ? "L" : "R";
        spacers = append(spacers, Intake::hexSpacer(context, id + ("spOut" ~ n), mc("spOut" ~ n, A[0], sd * armIn, A[1], -sd), armIn - wheelOut));
        spacers = append(spacers, Intake::hexSpacer(context, id + ("spAx" ~ n), mc("spAx" ~ n, A[0], sd * plateOut, A[1], sd), AXLE_SPACER));
        pAxle = append(pAxle, Intake::pulley(context, id + ("p36" ~ n), mc("p36" ~ n, A[0], sd * (plateOut + AXLE_SPACER), A[1], sd), T_AXLE, true));
        pMotor = append(pMotor, Intake::pulley(context, id + ("p24" ~ n), mc("p24" ~ n, M[0], sd * (mpIn - PINION_SPACER), M[1], -sd), T_MOTOR, false));
    }
    opDeleteBodies(context, id + "anchorDel", { "entities" : qUnion(append(mcs[], anchor)) });
    const inst = newInstantiator(id + "inst");
    const BCONF = { "List_ov2tlpSsgPV0v3" : Bearing::List_ov2tlpSsgPV0v3_conf.West_Coast_Products,
            "List_RoqEXBA4BSMIR1" : Bearing::List_RoqEXBA4BSMIR1_conf._0_375__ID_x_1_125__OD_x_0_375__WD };
    var bPlate = [];
    var bArm = [];
    for (var sd in [1, -1])
    {
        // body z 0..0.25 in, flange past z 0.25: the plate's from its outboard face inboard, the arm's from its inboard face out
        bPlate = append(bPlate, addInstance(inst, Bearing::build, { "configuration" : BCONF, "transform" : toWorld(coordSystem(w(A[0], sd * plateOut, A[1]), vector(1, 0, 0), vector(0, -sd, 0))) }));
        bArm = append(bArm, addInstance(inst, Bearing::build, { "configuration" : BCONF, "transform" : toWorld(coordSystem(w(A[0], sd * armIn, A[1]), vector(1, 0, 0), vector(0, sd, 0))) }));
    }
    instantiate(context, inst);
    const bearPlate = qUnion(bPlate)->qBodyType(BodyType.SOLID);
    const bearArm = qUnion(bArm)->qBodyType(BodyType.SOLID);
    var jp = [];
    var tp = [];
    for (var sd in [1, -1])
    {
        const n = sd > 0 ? "L" : "R";
        const bolts = Motors::motorBolts(w(M[0], sd * mpOut, M[1]), vector(0, -sd, 0), vector(1, 0, 0), "X60");
        const m = Motors::cxMotor(context, id + ("x60" ~ n), { "name" : "shooter_flywheel_" ~ n, "kind" : "X60", "origin" : w(M[0], sd * mpOut, M[1]), "axis" : vector(0, -sd, 0), "bolts" : bolts });
        m60s = append(m60s, m);
        for (var k = 0; k < size(bolts); k += 1)
            jp = append(jp, { "name" : "x60" ~ n ~ k, "origin" : bolts[k] - w(0, sd * PT, 0), "axis" : vector(0, sd, 0), "head" : "button", "grip" : PT, "tapped" : m.body, "tappedLabel" : "x60" });
        tp = concatenateArrays([tp, [[m.body, "x60"], [mps[sd > 0 ? 0 : 1], "motor_plate_" ~ n], [sd > 0 ? plateL : plateR, "side_plate_" ~ n]]]);
    }
    // belt-gap spacers (WCP-0204), flat heads in the side plates' countersinks, Nylocks outboard of the motor plates
    var gapSO = [];
    for (var sd in [1, -1])
        for (var i = 0; i < size(stand); i += 1)
        {
            const n = (sd > 0 ? "L" : "R") ~ i;
            const so = tubeAlongY(context, id + ("so" ~ n), stand[i][0], stand[i][1], sd > 0 ? mpIn : -plateOut, sd > 0 ? plateOut : -mpIn, 0.375, 0.196);
            Intake::named(context, so, ".196 in ID x 3/8 in OD x 1 in Aluminum Spacer", "WCP-0204", "", AL);
            gapSO = append(gapSO, so);
            tp = append(tp, [so, "spacer" ~ n]);
            jp = append(jp, { "name" : "standoff" ~ n, "origin" : w(stand[i][0], sd * plateIn, stand[i][1]), "axis" : vector(0, sd, 0), "head" : "flat", "grip" : PT + BELT_GAP + PT });
        }
    const fasP = Fasteners::cxFasteners(context, id + "fasP", jp, tp);
    // the hood's standoffs: a button head through each arm into the tapped end
    var jh = [];
    var th = [[armL, "arm_L"], [armR, "arm_R"]];
    for (var i = 0; i < size(hoodStand); i += 1)
    {
        th = append(th, [hoodSO[i], "hood_standoff"]);
        for (var sd in [1, -1])
            jh = append(jh, { "name" : "hood" ~ (sd > 0 ? "L" : "R") ~ i, "origin" : w(hoodStand[i][0], sd * armOut, hoodStand[i][1]), "axis" : vector(0, -sd, 0), "head" : "button", "grip" : PT,
                        "tapped" : hoodSO[i], "tappedLabel" : "hood_standoff" });
    }
    const fasH = Fasteners::cxFasteners(context, id + "fasH", jh, th);
    // belts (cxBelt), one a side, on the pulleys' shared mid-plane
    fCuboid(context, id + "beltAnchor", { "corner1" : w(A[0] - 0.1, -0.1, A[1] - 0.1), "corner2" : w(A[0], 0, A[1]) });
    const bAnchor = qCreatedBy(id + "beltAnchor", EntityType.BODY);
    var belts = [];
    var bmc = [bAnchor];
    for (var sd in [1, -1])
    {
        const n = sd > 0 ? "L" : "R";
        const a = Intake::axisMc(context, id + ("mcBA" ~ n), bAnchor, A[0], sd * beltY, A[1], 1);
        const b = Intake::axisMc(context, id + ("mcBB" ~ n), bAnchor, M[0], sd * beltY, M[1], 1);
        bmc = concatenateArrays([bmc, [a, b]]);
        belts = append(belts, Belts::cxBelt(context, id + ("belt" ~ n), { "name" : "shooter_flywheel_" ~ n, "a" : a, "b" : b, "teethA" : T_AXLE, "teethB" : T_MOTOR, "beltTeeth" : T_BELT }));
    }
    opDeleteBodies(context, id + "beltAnchorDel", { "entities" : qUnion(bmc) });

    // --- the hood: to the pose, then through every setting --------------------------------------------
    const hood = qUnion([armL, armR, sheet, qUnion(hoodSO), fasH.bodies, bearArm]);
    const turn = function(a is ValueWithUnits) returns Transform
        {
            return rotationAround(line(s.axle, vector(0, -1, 0)), a);
        };
    var beltBodies = [];
    for (var b in belts)
        beltBodies = append(beltBodies, b.body);
    const statics = qUnion([plateL, plateR, qUnion(mps), qUnion(wheels), axle, qUnion(spacers), qUnion(pAxle), qUnion(pMotor), bearPlate, qUnion(gapSO), fasP.bodies, qUnion(beltBodies),
                m60s[0].body, m60s[1].body]);
    var sc = s;
    if (s.scoreHood != undefined)
        sc.hood = s.scoreHood;
    const settings = cxHoodSettings(sc);
    var cur = 0 * degree;
    var clashes = 0;
    var topMin = inf;
    var topMax = -inf;
    var modelMin = inf;
    var modelMax = -inf;
    var topAt = {};
    for (var i = 0; i < size(settings); i += 1)
    {
        const a = settings[i];
        opTransform(context, id + ("hood" ~ i), { "bodies" : hood, "transform" : turn(a - cur) });
        cur = a;
        clashes += Intake::hard(context, qSubtraction(hood, bearArm), qSubtraction(statics, axle));
        const top = evBox3d(context, { "topology" : hood, "tight" : true }).maxCorner[2] / inch;
        topAt[r2(a / degree)] = top * inch;
        topMin = min(topMin, top);
        topMax = max(topMax, top);
        modelMin = min(modelMin, hoodTop(s, a) / inch);
        modelMax = max(modelMax, hoodTop(s, a) / inch);
    }
    opTransform(context, id + "hoodPose", { "bodies" : hood, "transform" : turn(s.hood - cur) });

    // --- checks ----------------------------------------------------------------------------------------
    const all = qUnion([hood, statics]);
    const ab = evBox3d(context, { "topology" : axle, "tight" : true });
    const axleOff = norm(vector((ab.minCorner[0] + ab.maxCorner[0]) / 2 - s.axle[0], (ab.minCorner[2] + ab.maxCorner[2]) / 2 - s.axle[2])) / inch;
    const bb = evBox3d(context, { "topology" : all, "tight" : true });
    const gap = hr - R;                                 // wheel surface to hood
    const squeeze = piece - gap;
    const pct = squeeze / piece * 100;
    const lbAl = Intake::lbOf(context, qUnion([plateL, plateR, qUnion(mps), armL, armR, qUnion(hoodSO), axle, qUnion(spacers), qUnion(pAxle), qUnion(pMotor), qUnion(gapSO)]), RHO.al);
    const lbPc = Intake::lbOf(context, sheet, RHO.pc);
    const lbSteel = Intake::lbOf(context, qUnion([bearPlate, bearArm, fasP.bodies, fasH.bodies]), RHO.steel);
    const lbWheels = WHEEL_LB * s.lanes;
    const lb = lbAl + lbPc + lbSteel + lbWheels + 2 * X60_LB;
    const reduction = T_AXLE / T_MOTOR;
    const nParts = size(evaluateQuery(context, all));
    const unguided = 225 - (s.hood / degree + 90 + arc);

    var lines = ["arch shooter lanes:" ~ s.lanes ~ " width_in:" ~ r4(2 * plateOut) ~ " over_motors_in:" ~ r4(bb.maxCorner[1] / inch - bb.minCorner[1] / inch) ~ " axle_in:" ~ inV(s.axle)
            ~ " wheel_d_in:" ~ r4(2 * R) ~ " hood_deg:" ~ r2(s.hood / degree) ~ " hood_range_deg:" ~ r2(s.hoodMin / degree) ~ ".." ~ r2(s.hoodMax / degree)
            ~ " settings:" ~ size(settings) ~ " hood_top_in:" ~ r4(modelMin) ~ ".." ~ r4(modelMax) ~ " mass_lb:" ~ r2(lb) ~ " detail:yes"];
    lines = append(lines, motorLine("shooter", "flywheel", "X60", 2, reduction, 2 * R));
    lines = append(lines, "check shooter_detail conn axle_off_in:" ~ r4(axleOff) ~ (axleOff < 0.001 ? " OK the connectors hold" : " WARNING the axle moved off the archetype's"));
    lines = append(lines, "check shooter_detail drive teeth:" ~ T_MOTOR ~ "T:" ~ T_AXLE ~ "T reduction:" ~ r4(reduction) ~ " spec:" ~ r4(s.reduction)
            ~ (abs(reduction - s.reduction) < 0.01 ? " OK" : " WARNING the belts don't give the spec's reduction"));
    lines = append(lines, "check shooter_detail hood settings:" ~ size(settings) ~ " clashes:" ~ clashes ~ " arc_deg:" ~ r2(arc) ~ " top_in:" ~ r4(topMin) ~ ".." ~ r4(topMax)
            ~ " model_top_in:" ~ r4(modelMin) ~ ".." ~ r4(modelMax) ~ " top_over_model_in:" ~ r4(topMax - modelMax)
            ~ (clashes == 0 ? (topMax > modelMax + 0.01 ? " NOTE the real hood is taller than the archetype's model: the concept's setting check takes the real tops (topAt)" : " OK") : " WARNING the hood hits the shooter at a setting"));
    lines = append(lines, "check shooter_detail squeeze wheel_to_hood_in:" ~ r4(gap) ~ " piece_in:" ~ r4(piece) ~ " squeeze_in:" ~ r4(squeeze) ~ " squeeze_pct:" ~ r2(pct)
            ~ " unguided_deg_at_pose:" ~ r2(unguided)
            ~ ((pct < 10 || pct > 30) ? " WARNING outside 10..30 % (the spec's squeeze is " ~ r2(100 * (s.squeeze == undefined ? 0.2 : s.squeeze)) ~ " %: cxHoodR)" : " OK"));
    lines = append(lines, "check shooter_detail hardware motors:" ~ ((m60s[0].ok && m60s[1].ok) ? "OK" : "NO_FIT") ~ " fasteners:" ~ (fasP.placed + fasH.placed)
            ~ " fastener_check:" ~ ((fasP.ok && fasH.ok) ? "PASS" : "FAIL") ~ " parts:" ~ nParts
            ~ " mass_lb:" ~ r2(lb) ~ " (al " ~ r2(lbAl) ~ ", plastic " ~ r2(lbPc) ~ ", steel " ~ r2(lbSteel) ~ ", wheels " ~ r2(lbWheels) ~ " ESTIMATED, motors " ~ r2(2 * X60_LB) ~ ") spec_lb:" ~ r2(s.lb));
    lines = append(lines, "check shooter_detail stack lanes_y:+-" ~ r4(lane) ~ " arm_y:" ~ r4(armIn) ~ ".." ~ r4(armOut) ~ " plate_y:" ~ r4(plateIn) ~ ".." ~ r4(plateOut)
            ~ " motor_plate_y:" ~ r4(mpIn) ~ ".." ~ r4(mpOut) ~ " belt_plane_y:" ~ r4(beltY) ~ " axle_len_in:" ~ r4(2 * axleEnd) ~ " motor_in:" ~ r4(M[0]) ~ ",+-" ~ r4(mpOut) ~ "," ~ r4(M[1]));
    for (var b in belts)
        lines = append(lines, b.line);
    lines = append(lines, "shooter_detail gap mount: the side plates stand on the 5 in deck, which the frame doesn't have yet (frame_detail gap deck)");
    lines = append(lines, "shooter_detail gap hood_drive: the hood is set at the pose; its actuator (an X44 and a sector, the later \"pivot\" archetype) is not placed");
    lines = append(lines, "shooter_detail gap small: flywheels are stand-ins (no wheel in the pins), shaft collars");

    return { "name" : "shooter", "parts" : [{ "q" : all, "lb" : lb }], "owner" : plateR, "hood" : hood, "conn" : cxShooterConn(s), "lines" : lines, "settings" : settings,
            "topAt" : topAt };
}

// The detailed shooter alone on a 26 x 26 concept frame, at the trench concept's axle (15 in) and hood (55 deg).
annotation { "Feature Type Name" : "Cortex shooter detail" }
export const cxShooterDetailFeature = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
    }
    {
        const fs = cxFrameSpec(26 * inch, 26 * inch);
        cxFrame(context, id + "frame", fs);
        var ss = cxShooterSpec(fs, 2);
        ss.axle = vector(ss.axle[0], 0 * inch, 15 * inch);
        ss.hood = 55 * degree;
        ss.hoodMin = 45 * degree;
        ss.hoodMax = 86 * degree;
        const r = cxShooterDetail(context, id + "shooter", ss);
        for (var l in r.lines)
            println("CX " ~ l);
    });
