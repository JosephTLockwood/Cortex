FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");
// the archetypes (Feature Studio "Archetypes" of "Cortex Library", same document): the rig's arm spec, the frame
export import(path : "261b42bd0af409b257a5db40", version : "a663812a72b32f4dd208831d");
// the elevator detail the claw rides on (Feature Studio "Elevator Detail", same document)
Elevator::import(path : "b2bd5ffc709fa70065aad798", version : "0593912b041281b4388aa6a8");
// the intake detail's plate, shaft, spacer and pulley helpers (Feature Studio "Intake OTB", same document)
Intake::import(path : "f9d04336228ebb1f2a4869ae", version : "28c103500e4bcb04b88ac4e9");
Motors::import(path : "5526c4e36e073c2673ef42ee", version : "6dd45663b895e875daba1285");
Fasteners::import(path : "bb56c3afff2a453e9074d140", version : "b83ed1401c571c29413dbaae");
Belts::import(path : "381dbcb0cff9222e5973c2dc", version : "96864d34c48f2fb3381dbebe");
// the pinned flanged bearing (WCP-0783), as intake_otb.fs has it
Bearing::import(path : "836cd26e60025118646fa104/012dfd9839386d9ff4af51d2/9fe8615fbcd734feb310f8f1", version : "0eacb182c42f76b9e916c0f1");

// DETAILED CLAW ARM (2026-12-12): the rig's arm (cxRigDefaults().arms[0]: a 14 in claw, its last 6 in the
// effector, 5 in high, range -60..140 deg, stops 5 deg outside) made real on the elevator detail's carriage, the
// way WCP's 2025 competition concept does it (docs/build_guide/arms.md): a pivot shaft across the carriage's top
// front, two side plates carrying three roller shafts, the rollers on their own X44 at the claw, the pivot on its
// own X60 on the carriage. cxArmDetail(context, id, a, el, es, fr, poses, shown) returns its lines and parts.
// A worked example of detail, from the build guide's pivot rules (PV1 a hard stop on every pivot, PV2 a large
// final stage, AR6 the effector's motor close to the pivot), laser and print first.
//
// Mast frame, inches, as elevator_detail.fs: x forward, y left, z up from the deck, the carriage at travel 0.
// P is the pivot (the spec's, through the placement). Across, from the centre out:
// - the claw: two 1/4 in side plates (y +-3.0 .. 3.25) on the 1/2 in hex pivot shaft, a 6 in hex spacer between
//   them, two 3/8 in standoffs; three roller shafts in flanged bearings near the tip, three 2 in wheels on each
//   (stand-ins), a 1/8 in polycarbonate guide across the bottom; the X44 on the right plate's inboard face near
//   the pivot (AR6), 12T:36T to the first roller, 18T:18T on to the next (left), and the next (right);
// - the claw's belt planes outboard of its plates (y +-3.4375 .. 4.0);
// - the towers: two 1/4 in plates inboard of the carriage plates (y +-4.25 .. 4.5), bolted through the carriage
//   plate's six holes (heads outboard, Nylocks inboard), the pivot in flanged bearings;
// - left, outboard of the tower: the pivot's three belt stages (y 4.5625 .. 6.375), the gearbox plate (y 6.5 ..
//   6.75) on four 2 in standoffs, the X60 on its outboard face. 12T:60T, 15T:48T, 15T:48T = 51.2:1, the last
//   48T on the pivot shaft (PV2), all on stock WCP belts.
// Stops (PV1): printed blocks on the towers' inboard faces where the claw's edge lands at the spec's stops.
// Not detailed (each on a "CX arm_detail gap" line): shaft collars and the short spacers, the wheels' hubs, the
// stops' bolts, the guide's brackets, the claw's cable run, an encoder on the pivot.

const PT = 0.25;
const HOLE10 = 0.201;
const BEARING_D = 1.125;
const W_PULLEY = 0.5625;
const RHO = { "al" : 2.70, "petg" : 1.27, "steel" : 7.85, "rubber" : 1.2, "pc" : 1.20 };
const PRINT_FILL = 0.5;             // ESTIMATED: printed parts at half the solid's mass
const WHEEL_LB = 0.08;              // ESTIMATED: a 2 in x 1 in flex wheel (the stand-in is solid)
const X60_LB = 1.2;
const X44_LB = 0.75;
// across (y, left side; the right is the mirror)
const CLAW_IN = 3.0;                // claw plates
const CLAW_OUT = CLAW_IN + PT;
const CBELT_Y = 3.4375;             // the claw's pulleys' inboard face (bolt heads fit under them)
const TOWER_IN = 4.25;              // towers, inboard of the carriage plates (cpIn)
const TOWER_OUT = TOWER_IN + PT;
const PLANE = [4.5625, 5.1875, 5.8125];   // the pivot's belt stages, each pulley's inboard face (stage 3, 2, 1)
const G_IN = 6.5;                   // the gearbox plate
const G_OUT = G_IN + PT;
const STANDOFF_L = G_IN - TOWER_OUT;
// the claw (u along it from the pivot, v square to it, up at 0 deg)
const ROLLER_V = 1.25;
const WHEEL_R = 1.0;
const WHEEL_Y = [-2.0, 0.0, 2.0];
const WHEEL_W = 1.0;
const C18 = 2.1654;                 // 18T:18T on a 40T belt (cortex.calc belt_for)
const C_ROLL = 4.9627;              // 12T:36T on a 75T belt
const CLAW_SO = [[1.8, 0.9], [6.0, -1.1]];
const STOP_U = [0.6, 1.6];
const STOP_V = [1.48, 2.1];         // past the claw's edge near the pivot (edge at 1.4745 there)
// the pivot drive (from P, in the x-z plane): B below P, A and the motor M below and behind
const C3 = 2.0526;                  // 15T:48T on a 55T belt (FRCDesign draws no 57T)
const C2 = 2.5995;                  // 15T:48T on a 60T belt
const C1 = 3.5171;                  // 12T:60T on a 75T belt
const B_DEG = 264;                  // P to B
const A_DEG = 240;                  // B to A
const M_DEG = 96;                   // A to M
const G_SO = [[-3.4, -6.05], [1.75, -6.6], [1.8, 1.6], [-3.4, 1.5]];
const G_BOX = [-3.85, -7.05, 2.25, 2.05];  // gearbox plate and the towers' front: x0, z0, x1, z1 from P
const RATIO = 60 / 12 * 48 / 15 * 48 / 15;
const STEPS = 4;                    // sweep steps a move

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

function cub(context is Context, id is Id, c1 is array, c2 is array) returns Query
{
    fCuboid(context, id, { "corner1" : w(min(c1[0], c2[0]), min(c1[1], c2[1]), min(c1[2], c2[2])),
                "corner2" : w(max(c1[0], c2[0]), max(c1[1], c2[1]), max(c1[2], c2[2])) });
    return qCreatedBy(id, EntityType.BODY);
}

function cylY(context is Context, id is Id, x is number, z is number, y0 is number, y1 is number, r is number) returns Query
{
    fCylinder(context, id, { "topCenter" : w(x, max(y0, y1), z), "bottomCenter" : w(x, min(y0, y1), z), "radius" : r * inch });
    return qCreatedBy(id, EntityType.BODY);
}

// a 3/8 in OD standoff along y through (x, z)
function standoff(context is Context, id is Id, x is number, z is number, y0 is number, y1 is number) returns Query
{
    const o = cylY(context, id + "o", x, z, y0, y1, 0.1875);
    opBoolean(context, id + "cut", { "tools" : cylY(context, id + "i", x, z, max(y0, y1) + 0.1, min(y0, y1) - 0.1, 0.098), "targets" : o,
                "operationType" : BooleanOperationType.SUBTRACTION });
    return o;
}

// a 3/8 in OD standoff along y through (x, z), y0 < y1, #10-32 tapped 0.5 in deep at each end (tap drill 0.159)
function tappedStandoff(context is Context, id is Id, x is number, z is number, y0 is number, y1 is number) returns Query
{
    const o = cylY(context, id + "o", x, z, y0, y1, 0.1875);
    opBoolean(context, id + "cut", { "tools" : qUnion([cylY(context, id + "a", x, z, y0 - 0.1, y0 + 0.5, 0.0795), cylY(context, id + "b", x, z, y1 - 0.5, y1 + 0.1, 0.0795)]),
                "targets" : o, "operationType" : BooleanOperationType.SUBTRACTION });
    return o;
}

function bodyAt(context is Context, q is Query) returns string
{
    const b = evBox3d(context, { "topology" : q, "tight" : true });
    return "[" ~ r2(b.minCorner[0] / inch) ~ "," ~ r2(b.minCorner[1] / inch) ~ "," ~ r2(b.minCorner[2] / inch) ~ ".." ~ r2(b.maxCorner[0] / inch) ~ ","
        ~ r2(b.maxCorner[1] / inch) ~ "," ~ r2(b.maxCorner[2] / inch) ~ "]";
}

function clashNames(context is Context, tools is Query, targets is Query) returns array
{
    var out = [];
    for (var c in evCollision(context, { "tools" : tools, "targets" : targets }))
        if (!match(toString(c["type"]), "ABUT.*").hasMatch && size(out) < 6)
            out = append(out, bodyAt(context, c.toolBody) ~ " x " ~ bodyAt(context, c.targetBody));
    return out;
}

function lbOf(context is Context, q is Query, rho is number) returns number
{
    return Intake::lbOf(context, q, rho);
}

// mass (lb) and its first moment about x = px (lb in) of the bodies in q at density rho
function moment(context is Context, q is Query, rho is number, px is number) returns map
{
    if (size(evaluateQuery(context, q)) == 0)
        return { "lb" : 0, "m" : 0 };
    const lb = lbOf(context, q, rho);
    const c = evApproximateCentroid(context, { "entities" : q });
    return { "lb" : lb, "m" : lb * (c[0] / inch - px) };
}

// a, the arm spec; el, the elevator detail (built in its mast frame at travel 0); es, its spec; fr, the frame;
// poses, [[name, travel in, deg], ...] in sweep order; shown, the pose to leave it at
export function cxArmDetail(context is Context, id is Id, a is map, el is map, es is map, fr is map, poses is array, shown is string) returns map
{
    const g = el.geom;
    const Tp = rotationAround(line(es.base, vector(0, 1, 0)), es.tilt) * transform(es.base);
    const pm = inverse(Tp) * a.pivot;
    const P = [pm[0] / inch, pm[2] / inch];
    const Lr = a.length / inch;
    const eL = a.effLen / inch;
    const eH = a.effH / inch / 2;
    if (abs(pm[1] / inch) > 0.001 || P[0] - g.front < 4.5)
        throw regenError("arm detail: the pivot must be on the centre line, at least 4.5 in ahead of the carriage (it is " ~ r4(P[0] - g.front) ~ " in)");
    const AL = material("Aluminum 6061-T6", RHO.al * gram / centimeter ^ 3);
    const PETG = material("PETG (printed)", RHO.petg * PRINT_FILL * gram / centimeter ^ 3);
    const PC = material("Polycarbonate", RHO.pc * gram / centimeter ^ 3);
    const at = function(u is number, v is number) returns array
        {
            return [P[0] + u, P[1] + v];
        };
    // the drive's shafts
    const B = [P[0] + C3 * cos(B_DEG * degree), P[1] + C3 * sin(B_DEG * degree)];
    const A = [B[0] + C2 * cos(A_DEG * degree), B[1] + C2 * sin(A_DEG * degree)];
    const M = [A[0] + C1 * cos(M_DEG * degree), A[1] + C1 * sin(M_DEG * degree)];
    // the claw's shafts
    const R3 = Lr - 1.0;
    const RU = [R3 - 2 * C18, R3 - C18, R3];
    const MU = [RU[0] - sqrt(C_ROLL ^ 2 - ROLLER_V ^ 2), 0];
    const gso = mapArray(G_SO, function(s)
        {
            return at(s[0], s[1]);
        });

    var claw = [];     // turns with the pivot
    var pivotHw = [];  // turns with it, left out of the claw's clash check (the shaft and what is on it)
    var mount = [];    // on the carriage
    var al = [];
    var printed = [];
    var steel = [];
    var rubber = [];
    var tpC = [];      // fastener targets and joints: claw, mount
    var jpC = [];
    var tpM = [];
    var jpM = [];

    // --- towers ----------------------------------------------------------------------------------------
    const x0 = P[0] + G_BOX[0];
    const x1 = P[0] + G_BOX[2];
    const z0 = P[1] + G_BOX[1];
    const z1 = P[1] + G_BOX[3];
    const hz = g.holeZ;
    const towerOutline = [[-0.9, hz[1] - 0.9], [x0, z0], [x1, z0], [x1, z1], [x0, z1], [0.05, z1 - 1.1], [0.05, hz[2] + 1.0], [-0.9, hz[2] + 1.0]];
    // the right tower carries only the pivot: its front stays inside 3.3 in of the pivot, clear of the X44's
    // shaft end (1.47 in out of its face, past the claw's belt plane), which swings 3.87 in round the pivot
    const towerOutlineR = [[-0.9, hz[1] - 0.9], [P[0] - 2.0, hz[1] - 0.9], at(1.1, -3.05), at(2.4, -1.45), at(2.4, 0.75), at(0.5, 1.55), [0.05, z1 - 1.1],
        [0.05, hz[2] + 1.0], [-0.9, hz[2] + 1.0]];
    var towers = [];
    for (var sd in [1, -1])
    {
        const n = sd > 0 ? "L" : "R";
        var holes = [[P, BEARING_D]];
        for (var zz in hz)
            for (var xx in g.holeX)
                holes = append(holes, [[xx, zz], HOLE10]);
        if (sd > 0)
        {
            holes = concatenateArrays([holes, [[A, BEARING_D], [B, BEARING_D]]]);
            for (var s in gso)
                holes = append(holes, [s, HOLE10]);
        }
        const t = Intake::plateXZ(context, id + ("tower" ~ n), sd > 0 ? TOWER_OUT : -TOWER_IN, sd > 0 ? towerOutline : towerOutlineR, holes);
        Intake::named(context, t, sd > 0 ? "Arm Tower, Drive Side" : "Arm Tower", sd > 0 ? "5712-27-ARM-01" : "5712-27-ARM-02",
            "1/4 in 6061 plate, laser or router; bolts inside the carriage plate" ~ (sd > 0 ? ", carries the pivot drive" : ", cut back clear of the X44's shaft"), AL);
        towers = append(towers, t);
        tpM = append(tpM, [t, "tower_" ~ n]);
        // through the carriage plate: heads on its outboard face, Nylocks on the tower's inboard face
        var ti = 0;
        for (var zz in hz)
            for (var xx in g.holeX)
            {
                jpM = append(jpM, { "name" : "tower" ~ n ~ ti, "origin" : w(xx, sd * g.cpOut, zz), "axis" : vector(0, -sd, 0), "head" : "button", "grip" : 2 * PT });
                ti += 1;
            }
    }
    mount = concatenateArrays([mount, towers]);
    al = concatenateArrays([al, towers]);

    // --- the gearbox plate, its standoffs, the X60 ------------------------------------------------------
    var hG = [[P, BEARING_D], [A, BEARING_D], [B, BEARING_D]];
    const mOrigin = w(M[0], G_OUT, M[1]);
    for (var h in Motors::motorPlateHoles(mOrigin, vector(0, -1, 0), vector(1, 0, 0), ["X60"]))
        hG = append(hG, [[h[0][0] / inch, h[0][2] / inch], h[1]]);
    for (var s in gso)
        hG = append(hG, [s, HOLE10]);
    const gp = Intake::plateXZ(context, id + "gplate", G_OUT, [[x0, z0], [x1, z0], [x1, z1], [x0, z1]], hG);
    Intake::named(context, gp, "Arm Gearbox Plate", "5712-27-ARM-03", "1/4 in 6061 plate, laser or router", AL);
    mount = append(mount, gp);
    al = append(al, gp);
    tpM = append(tpM, [gp, "gearbox_plate"]);
    var i = 0;
    for (var s in gso)
    {
        const so = standoff(context, id + ("gso" ~ i), s[0], s[1], TOWER_OUT, G_IN);
        Intake::named(context, so, ".196 in ID x 3/8 in OD x " ~ r4(STANDOFF_L) ~ " in Aluminum Spacer", "", "pick the WCP length", AL);
        mount = append(mount, so);
        al = append(al, so);
        tpM = append(tpM, [so, "gso" ~ i]);
        jpM = append(jpM, { "name" : "gso" ~ i, "origin" : w(s[0], G_OUT, s[1]), "axis" : vector(0, -1, 0), "head" : "button", "grip" : PT + STANDOFF_L + PT });
        i += 1;
    }
    // the X60: face on the plate's outboard face, shaft inboard through it, body outboard
    const mBolts = Motors::motorBolts(mOrigin, vector(0, -1, 0), vector(1, 0, 0), "X60");
    const x60 = Motors::cxMotor(context, id + "x60", { "name" : "arm_pivot", "kind" : "X60", "origin" : mOrigin, "axis" : vector(0, -1, 0), "bolts" : mBolts });
    for (var k = 0; k < size(mBolts); k += 1)
        jpM = append(jpM, { "name" : "x60_" ~ k, "origin" : mBolts[k] + w(0, -PT, 0), "axis" : vector(0, 1, 0), "head" : "button", "grip" : PT, "tapped" : x60.body, "tappedLabel" : "x60" });
    tpM = append(tpM, [x60.body, "x60"]);
    mount = append(mount, x60.body);

    // --- the claw's plates, standoffs, guide ----------------------------------------------------------
    const edge = [[-1.25, 0], [-0.9, -0.9], [0, -1.3], [Lr - eL - 2.5, -eH + 0.6], [Lr - eL, -eH], [Lr, -eH], [Lr, eH], [Lr - eL, eH], [Lr - eL - 2.5, eH - 0.6], [0, 1.3], [-0.9, 0.9]];
    const clawOutline = mapArray(edge, function(p)
        {
            return at(p[0], p[1]);
        });
    const mrOrigin = w(P[0] + MU[0], -CLAW_IN, P[1] + MU[1]);
    var plates = [];
    for (var sd in [1, -1])
    {
        const n = sd > 0 ? "L" : "R";
        var holes = [[P, "hex"]];
        for (var u in RU)
            holes = append(holes, [at(u, ROLLER_V), BEARING_D]);
        for (var s in CLAW_SO)
            holes = append(holes, [at(s[0], s[1]), HOLE10]);
        if (sd < 0)
            for (var h in Motors::motorPlateHoles(mrOrigin, vector(0, -1, 0), vector(1, 0, 0), ["X44"]))
                holes = append(holes, [[h[0][0] / inch, h[0][2] / inch], h[1]]);
        const p = Intake::plateXZ(context, id + ("claw" ~ n), sd > 0 ? CLAW_OUT : -CLAW_IN, clawOutline, holes);
        Intake::named(context, p, sd > 0 ? "Claw Plate" : "Claw Plate, Motor Side", sd > 0 ? "5712-27-ARM-04" : "5712-27-ARM-05",
            "1/4 in 6061 plate, laser or router; hex bore on the pivot" ~ (sd > 0 ? "" : ", the X44 on its inboard face"), AL);
        plates = append(plates, p);
        tpC = append(tpC, [p, "claw_" ~ n]);
    }
    claw = concatenateArrays([claw, plates]);
    al = concatenateArrays([al, plates]);
    i = 0;
    for (var s in CLAW_SO)
    {
        const c = at(s[0], s[1]);
        const so = tappedStandoff(context, id + ("cso" ~ i), c[0], c[1], -CLAW_IN, CLAW_IN);
        Intake::named(context, so, "3/8 in OD x " ~ r4(2 * CLAW_IN) ~ " in Aluminum Standoff, #10-32 both ends", "", "pick the WCP length", AL);
        claw = append(claw, so);
        al = append(al, so);
        tpC = append(tpC, [so, "cso" ~ i]);
        // a 6 in through bolt is past the screw table: a bolt into each tapped end
        for (var sd in [1, -1])
            jpC = append(jpC, { "name" : "cso" ~ i ~ (sd > 0 ? "L" : "R"), "origin" : w(c[0], sd * CLAW_OUT, c[1]), "axis" : vector(0, -sd, 0), "head" : "button", "grip" : PT,
                        "tapped" : so, "tappedLabel" : "cso" ~ i });
        i += 1;
    }
    const g0 = at(Lr - eL, -eH);
    const g1 = at(Lr, -eH + 0.125);
    const guide = cub(context, id + "guide", [g0[0], -CLAW_IN, g0[1]], [g1[0], CLAW_IN, g1[1]]);
    Intake::named(context, guide, "Claw Guide", "5712-27-ARM-06", "1/8 in polycarbonate, laser; on printed brackets between the plates", PC);
    claw = append(claw, guide);

    // --- the X44 and the rollers' wheels --------------------------------------------------------------
    const rBolts = Motors::motorBolts(mrOrigin, vector(0, -1, 0), vector(1, 0, 0), "X44");
    const x44 = Motors::cxMotor(context, id + "x44", { "name" : "arm_rollers", "kind" : "X44", "origin" : mrOrigin, "axis" : vector(0, -1, 0), "bolts" : rBolts });
    for (var k = 0; k < size(rBolts); k += 1)
        jpC = append(jpC, { "name" : "x44_" ~ k, "origin" : rBolts[k] + w(0, -PT, 0), "axis" : vector(0, 1, 0), "head" : "button", "grip" : PT, "tapped" : x44.body, "tappedLabel" : "x44" });
    tpC = append(tpC, [x44.body, "x44"]);
    claw = append(claw, x44.body);
    var wheels = [];
    for (var u in RU)
    {
        const c = at(u, ROLLER_V);
        for (var y in WHEEL_Y)
            wheels = append(wheels, cylY(context, id + ("wheel" ~ size(wheels)), c[0], c[1], y - WHEEL_W / 2, y + WHEEL_W / 2, WHEEL_R));
    }
    Intake::named(context, qUnion(wheels), "Flex Wheel (stand-in)", "WCP-1296", "2 in x 1 in flex wheel, 30A, on 1/2 in hex", undefined);
    claw = concatenateArrays([claw, wheels]);

    // --- shafts, spacers, pulleys (FRCDesign), bearings ----------------------------------------------
    fCuboid(context, id + "anchor", { "corner1" : w(-1, -1, -1), "corner2" : w(0, 0, 0) });
    const anchor = qCreatedBy(id + "anchor", EntityType.BODY);
    var mcs = new box([]);
    const mc = function(n is string, p is array, y is number, s is number) returns Query
        {
            const q = Intake::axisMc(context, id + ("mc" ~ n), anchor, p[0], y, p[1], s);
            mcs[] = append(mcs[], q);
            return q;
        };
    // the pivot: through both towers to the gearbox plate; its 48T between the tower and the plate
    const pEnd = G_OUT + 0.0625;
    const pShaft = Intake::hexShaft(context, id + "pShaft", mc("pShaft", P, pEnd, -1), pEnd + TOWER_OUT + 0.0625);
    Intake::named(context, pShaft, "Arm Pivot Shaft", "", "1/2 in rounded hex, cut to " ~ r4(pEnd + TOWER_OUT + 0.0625) ~ " in", undefined);
    pivotHw = append(pivotHw, pShaft);
    pivotHw = append(pivotHw, Intake::hexSpacer(context, id + "pSpIn", mc("pSpIn", P, -CLAW_IN, 1), 2 * CLAW_IN));
    pivotHw = append(pivotHw, Intake::hexSpacer(context, id + "pSpL", mc("pSpL", P, CLAW_OUT, 1), TOWER_IN - 0.125 - CLAW_OUT));
    pivotHw = append(pivotHw, Intake::hexSpacer(context, id + "pSpR", mc("pSpR", P, -CLAW_OUT, -1), TOWER_IN - 0.125 - CLAW_OUT));
    pivotHw = append(pivotHw, Intake::hexSpacer(context, id + "pSpG", mc("pSpG", P, PLANE[0] + W_PULLEY, 1), G_IN - PLANE[0] - W_PULLEY));
    const p48 = Intake::pulley(context, id + "p48", mc("p48", P, PLANE[0], 1), 48, true);
    pivotHw = append(pivotHw, p48);
    // B and A: from the tower's inboard face to the gearbox plate
    var gbx = [];
    for (var sh in [["B", B], ["A", A]])
    {
        const q = Intake::hexShaft(context, id + ("shaft" ~ sh[0]), mc("shaft" ~ sh[0], sh[1], TOWER_IN - 0.0625, 1), pEnd - TOWER_IN + 0.0625);
        Intake::named(context, q, "Arm Jackshaft " ~ sh[0], "", "1/2 in rounded hex, cut to " ~ r4(pEnd - TOWER_IN + 0.0625) ~ " in", undefined);
        gbx = append(gbx, q);
    }
    var pul = [p48];
    pul = append(pul, Intake::pulley(context, id + "b15", mc("b15", B, PLANE[0], 1), 15, true));
    pul = append(pul, Intake::pulley(context, id + "b48", mc("b48", B, PLANE[1], 1), 48, true));
    gbx = append(gbx, Intake::hexSpacer(context, id + "bSp", mc("bSp", B, PLANE[1] + W_PULLEY, 1), G_IN - PLANE[1] - W_PULLEY));
    gbx = append(gbx, Intake::hexSpacer(context, id + "aSp", mc("aSp", A, TOWER_OUT, 1), PLANE[1] - TOWER_OUT));
    pul = append(pul, Intake::pulley(context, id + "a15", mc("a15", A, PLANE[1], 1), 15, true));
    pul = append(pul, Intake::pulley(context, id + "a60", mc("a60", A, PLANE[2], 1), 60, true));
    pul = append(pul, Intake::pulley(context, id + "m12", mc("m12", M, PLANE[2], 1), 12, false));
    mount = concatenateArrays([mount, gbx, subArray(pul, 1, size(pul))]);
    // the rollers: shafts through both plates, the drive outboard of the plates
    var rh = [];
    for (var k = 0; k < 3; k += 1)
    {
        const c = at(RU[k], ROLLER_V);
        const q = Intake::hexShaft(context, id + ("rShaft" ~ k), mc("rShaft" ~ k, c, CBELT_Y + W_PULLEY + 0.0625, -1), 2 * (CBELT_Y + W_PULLEY + 0.0625));
        Intake::named(context, q, "Claw Roller Shaft", "", "1/2 in rounded hex, cut to " ~ r4(2 * (CBELT_Y + W_PULLEY + 0.0625)) ~ " in", undefined);
        rh = append(rh, q);
    }
    const nShafts = size(rh);
    rh = append(rh, Intake::pulley(context, id + "r36", mc("r36", at(RU[0], ROLLER_V), -CBELT_Y, -1), 36, true));
    rh = append(rh, Intake::pulley(context, id + "r18R1", mc("r18R1", at(RU[1], ROLLER_V), -CBELT_Y, -1), 18, true));
    rh = append(rh, Intake::pulley(context, id + "r18R2", mc("r18R2", at(RU[2], ROLLER_V), -CBELT_Y, -1), 18, true));
    rh = append(rh, Intake::pulley(context, id + "r18L0", mc("r18L0", at(RU[0], ROLLER_V), CBELT_Y, 1), 18, true));
    rh = append(rh, Intake::pulley(context, id + "r18L1", mc("r18L1", at(RU[1], ROLLER_V), CBELT_Y, 1), 18, true));
    rh = append(rh, Intake::pulley(context, id + "x12", mc("x12", at(MU[0], MU[1]), -CBELT_Y, -1), 12, false));
    claw = concatenateArrays([claw, rh]);
    opDeleteBodies(context, id + "anchorDel", { "entities" : qUnion(append(mcs[], anchor)) });
    const BCONF = { "List_ov2tlpSsgPV0v3" : Bearing::List_ov2tlpSsgPV0v3_conf.West_Coast_Products,
            "List_RoqEXBA4BSMIR1" : Bearing::List_RoqEXBA4BSMIR1_conf._0_375__ID_x_1_125__OD_x_0_375__WD };
    // [x, z, y origin (the flange's face), z axis sign (into the plate)]
    var atM = [[P[0], P[1], TOWER_IN, 1], [P[0], P[1], -TOWER_IN, -1], [B[0], B[1], TOWER_IN, 1], [A[0], A[1], TOWER_IN, 1],
        [P[0], P[1], G_OUT, -1], [B[0], B[1], G_OUT, -1], [A[0], A[1], G_OUT, -1]];
    var atC = [];
    for (var u in RU)
    {
        const c = at(u, ROLLER_V);
        atC = concatenateArrays([atC, [[c[0], c[1], CLAW_OUT, -1], [c[0], c[1], -CLAW_OUT, 1]]]);
    }
    const bearingsOf = function(tag is string, list is array) returns Query
        {
            const inst = newInstantiator(id + tag);
            var bq = [];
            for (var b in list)
                bq = append(bq, addInstance(inst, Bearing::build, { "configuration" : BCONF, "transform" : toWorld(coordSystem(w(b[0], b[2], b[1]), vector(1, 0, 0), vector(0, b[3], 0))) }));
            instantiate(context, inst);
            return qUnion(bq)->qBodyType(BodyType.SOLID);
        };
    const bM = bearingsOf("instM", atM);
    const bC = bearingsOf("instC", atC);
    mount = append(mount, bM);
    claw = append(claw, bC);
    steel = concatenateArrays([steel, [bM, bC], subArray(rh, 0, nShafts), gbx, subArray(pivotHw, 0, size(pivotHw) - 1)]);
    al = concatenateArrays([al, pul, subArray(rh, nShafts, size(rh))]);

    // --- belts (cxBelt, WCP closed belts) ------------------------------------------------------------
    fCuboid(context, id + "beltAnchor", { "corner1" : w(P[0] - 0.1, -0.1, P[1] - 0.1), "corner2" : w(P[0], 0, P[1]) });
    const bAnchor = qCreatedBy(id + "beltAnchor", EntityType.BODY);
    var bmc = new box([bAnchor]);
    var belts = [];
    const beltOn = function(name is string, pa is array, pb is array, y is number, ta is number, tb is number, n is number) returns map
        {
            const ma = Intake::axisMc(context, id + ("mcBa" ~ name), bAnchor, pa[0], y, pa[1], 1);
            const mb = Intake::axisMc(context, id + ("mcBb" ~ name), bAnchor, pb[0], y, pb[1], 1);
            bmc[] = concatenateArrays([bmc[], [ma, mb]]);
            return Belts::cxBelt(context, id + ("belt" ~ name), { "name" : name, "a" : ma, "b" : mb, "teethA" : ta, "teethB" : tb, "beltTeeth" : n });
        };
    const half = W_PULLEY / 2;
    const bP3 = beltOn("arm_pivot_3", P, B, PLANE[0] + half, 48, 15, 55);
    const bP2 = beltOn("arm_pivot_2", B, A, PLANE[1] + half, 48, 15, 60);
    const bP1 = beltOn("arm_pivot_1", A, M, PLANE[2] + half, 60, 12, 75);
    const bR0 = beltOn("arm_rollers_1", at(RU[0], ROLLER_V), at(MU[0], MU[1]), -CBELT_Y - half, 36, 12, 75);
    const bR1 = beltOn("arm_rollers_2", at(RU[0], ROLLER_V), at(RU[1], ROLLER_V), CBELT_Y + half, 18, 18, 40);
    const bR2 = beltOn("arm_rollers_3", at(RU[1], ROLLER_V), at(RU[2], ROLLER_V), -CBELT_Y - half, 18, 18, 40);
    opDeleteBodies(context, id + "beltAnchorDel", { "entities" : qUnion(bmc[]) });
    belts = [bP3, bP2, bP1, bR0, bR1, bR2];
    mount = concatenateArrays([mount, [bP3.body, bP2.body, bP1.body]]);
    claw = concatenateArrays([claw, [bR0.body, bR1.body, bR2.body]]);
    rubber = concatenateArrays([rubber, [bR0.body, bR1.body, bR2.body]]);

    // --- stops (PV1): on the towers' inboard faces, where the claw's edge lands at the spec's stops -------
    var stops = [];
    for (var sd in [1, -1])
        for (var k = 0; k < 2; k += 1)
        {
            const lo = k == 0;
            const vv = lo ? [-STOP_V[1], -STOP_V[0]] : STOP_V;
            const c0 = at(STOP_U[0], vv[0]);
            const c1 = at(STOP_U[1], vv[1]);
            const q = cub(context, id + ("stop" ~ sd ~ k), [c0[0], sd * CLAW_IN, c0[1]], [c1[0], sd * TOWER_IN, c1[1]]);
            const deg = a.stops[k];
            opTransform(context, id + ("stopT" ~ sd ~ k), { "bodies" : q, "transform" : rotationAround(line(w(P[0], 0, P[1]), vector(0, -1, 0)), deg * degree) });
            Intake::named(context, q, lo ? "Arm Stop, Low" : "Arm Stop, High", lo ? "5712-27-ARM-07" : "5712-27-ARM-08",
                "PETG, printed" ~ (sd > 0 ? "" : " (mirror)") ~ "; on the tower, the claw's edge lands on it at " ~ r2(deg) ~ " deg", PETG);
            stops = append(stops, q);
        }
    mount = concatenateArrays([mount, stops]);
    printed = concatenateArrays([printed, stops]);

    // --- fasteners -------------------------------------------------------------------------------------
    const fasC = Fasteners::cxFasteners(context, id + "fasC", jpC, tpC);
    const fasM = Fasteners::cxFasteners(context, id + "fasM", jpM, tpM);
    claw = append(claw, fasC.bodies);
    mount = append(mount, fasM.bodies);
    steel = concatenateArrays([steel, [fasC.bodies, fasM.bodies]]);

    // --- mass and the pivot's torque (built level, 0 deg: the worst) ------------------------------------
    const CL = qUnion(concatenateArrays([claw, pivotHw]));
    const MT = qUnion(mount);
    const on = function(q is Query, set is Query) returns Query
        {
            return qIntersection([q, set]);
        };
    const qAl = qUnion(al);
    const qSt = qUnion(steel);
    var cm = [moment(context, on(qAl, CL), RHO.al, P[0]), moment(context, on(qSt, CL), RHO.steel, P[0]), moment(context, guide, RHO.pc, P[0]),
        moment(context, on(qUnion(rubber), CL), RHO.rubber, P[0])];
    var clawLb = size(wheels) * WHEEL_LB + X44_LB;
    var clawM = size(wheels) * WHEEL_LB * (RU[1] - 0) + X44_LB * MU[0];
    for (var c in cm)
    {
        clawLb += c.lb;
        clawM += c.m;
    }
    const mountLb = lbOf(context, on(qAl, MT), RHO.al) + lbOf(context, on(qSt, MT), RHO.steel) + lbOf(context, qUnion(stops), RHO.petg) * PRINT_FILL
        + lbOf(context, qUnion([bP3.body, bP2.body, bP1.body]), RHO.rubber) + X60_LB;
    const cgIn = clawM / clawLb;
    const needNm = clawM * 4.4482216 * 0.0254;
    const capNm = KRAKEN.X60.stall_nm / KRAKEN.X60.stall_a * 80 * RATIO;
    const margin = needNm > 0 ? capNm / needNm : inf;

    // --- place, then sweep the poses and the moves between them ------------------------------------------
    const ELV = el.all;
    opTransform(context, id + "place", { "bodies" : qUnion([CL, MT]), "transform" : Tp });
    opTransform(context, id + "placeElev", { "bodies" : ELV, "transform" : Tp });
    const up = (Tp * w(0, 0, 1) - Tp * w(0, 0, 0)) / inch;
    const ax = Tp.linear * vector(0, -1, 0);
    const pw0 = Tp * w(P[0], 0, P[1]);
    const CHECK = qSubtraction(qUnion(claw), qUnion(pivotHw));
    const STATIC = qUnion([el.stage1, el.stage2, el.carriage, MT]);
    const FRAME = qUnion(append(fr.ghost, fr.bumper));
    var st = new box({ "e" : 0, "t" : 0, "n" : 0 });
    const goTo = function(e is number, t is number)
        {
            const s = st[];
            const de = e - s.e;
            if (abs(de) > 1e-9)
            {
                opTransform(context, id + ("mv2_" ~ s.n), { "bodies" : el.stage2, "transform" : transform(up * de / 2 * inch) });
                opTransform(context, id + ("mv3_" ~ s.n), { "bodies" : qUnion([el.carriage, MT, CL]), "transform" : transform(up * de * inch) });
            }
            const dt = t - s.t;
            if (abs(dt) > 1e-9)
                opTransform(context, id + ("rot_" ~ s.n), { "bodies" : CL, "transform" : rotationAround(line(pw0 + up * e * inch, ax), dt * degree) });
            st[] = { "e" : e, "t" : t, "n" : s.n + 1 };
        };
    const fb = evBox3d(context, { "topology" : qUnion(fr.ghost), "tight" : true });
    var seen = {};
    var clashes = [];
    var pairsAt = {};
    var poseLines = [];
    var steps = 0;
    var prev = undefined;
    for (var p in poses)
    {
        const e = min(max(p[1], 0), g.travel);
        const n = prev == undefined ? 1 : STEPS;
        for (var k = 1; k <= n; k += 1)
        {
            const f = k / n;
            const ee = prev == undefined ? e : prev[0] + (e - prev[0]) * f;
            const tt = prev == undefined ? p[2] : prev[1] + (p[2] - prev[1]) * f;
            goTo(ee, tt);
            steps += 1;
            const cS = Intake::hard(context, CHECK, STATIC);
            const cF = Intake::hard(context, qUnion([CL, MT]), FRAME);
            const cM = Intake::hard(context, MT, qUnion([el.stage1, el.stage2]));
            if (cS + cF + cM > 0)
            {
                clashes = append(clashes, (k == n ? p[0] : "to_" ~ p[0] ~ "@" ~ r2(f)) ~ ":" ~ cS ~ "/" ~ cF ~ "/" ~ cM);
                // the pairs at each pose the first time it clashes (robot frame boxes)
                if (k == n && pairsAt[p[0]] == undefined)
                    pairsAt[p[0]] = concatenateArrays([clashNames(context, CHECK, STATIC), clashNames(context, qUnion([CL, MT]), FRAME), clashNames(context, MT, qUnion([el.stage1, el.stage2]))]);
            }
        }
        // where the tip is at the pose (robot frame) and how far the claw is out past the frame
        const tip = pw0 + up * e * inch + (Tp.linear * vector(cos(p[2] * degree), 0, sin(p[2] * degree))) * Lr * inch;
        const bb = evBox3d(context, { "topology" : CL, "tight" : true });
        const ext = max(bb.maxCorner[0] - fb.maxCorner[0], fb.minCorner[0] - bb.minCorner[0]) / inch;
        if (seen[p[0]] == undefined)
            poseLines = append(poseLines, "check arm_detail pose:" ~ p[0] ~ " travel_in:" ~ r4(e) ~ " deg:" ~ r4(p[2]) ~ " tip_in:" ~ r4(tip[0] / inch) ~ "," ~ r4(tip[2] / inch)
                    ~ " top_in:" ~ r4(bb.maxCorner[2] / inch) ~ " out_past_frame_in:" ~ r4(max(ext, 0)));
        seen[p[0]] = true;
        prev = [e, p[2]];
    }
    // leave it at the shown pose
    var shownAt = undefined;
    for (var p in poses)
        if (p[0] == shown)
            shownAt = p;
    if (shownAt != undefined)
        goTo(min(max(shownAt[1], 0), g.travel), shownAt[2]);

    // --- the joint's mate connectors (an assembly's Revolute picks them) ---------------------------------
    const fin = st[];
    const pw = pw0 + up * fin.e * inch;
    const xa = Tp.linear * vector(cos(fin.t * degree), 0, sin(fin.t * degree));
    var made = "";
    var ci = 0;
    for (var side in [["parent", towers[0], vector(1, 0, 0)], ["child", plates[0], xa]])
    {
        const mid = id + ("jmc" ~ ci);
        ci += 1;
        var ok = "none";
        try silent
        {
            opMateConnector(context, mid, { "coordSystem" : coordSystem(pw, side[2], ax), "owner" : side[1] });
            ok = "made";
            setProperty(context, { "entities" : qCreatedBy(mid, EntityType.BODY), "propertyType" : PropertyType.NAME, "value" : "arm " ~ side[0] });
            ok = "named";
        }
        made ~= " " ~ side[0] ~ ":" ~ ok;
    }

    // --- lines -------------------------------------------------------------------------------------------
    const specPivot = a.pivot;
    const pivotOff = norm(pw0 - specPivot) / inch;
    const ratioOff = abs(RATIO / a.ratio - 1) * 100;
    const nParts = size(evaluateQuery(context, qUnion([CL, MT])));
    const wide = 2 * CLAW_OUT;
    var lines = ["arch arm_detail kind:claw length_in:" ~ r4(Lr) ~ " effector_in:" ~ r4(eL) ~ "x" ~ r4(wide) ~ "x" ~ r4(2 * eH) ~ " pivot_in:" ~ r4(pw0[0] / inch) ~ ","
                ~ r4(pw0[1] / inch) ~ "," ~ r4(pw0[2] / inch) ~ " claw_lb:" ~ r2(clawLb) ~ " mount_lb:" ~ r2(mountLb) ~ " shown:" ~ shown ~ " detail:yes"];
    lines = append(lines, motorLine("arm", "pivot", "X60", 1, RATIO, 0));
    lines = append(lines, motorLine("arm", "rollers", "X44", 1, 3, 2 * WHEEL_R));
    lines = append(lines, "check arm_detail conn pivot_off_in:" ~ r4(pivotOff) ~ (pivotOff < 0.001 ? " OK the pivot is the spec's" : " WARNING the pivot moved off the spec's"));
    var driveNote = " WARNING the drive is far from the spec's";
    if (ratioOff < 0.01)
        driveNote = " OK the spec's ratio on stock belts";
    else if (ratioOff < 5)
        driveNote = " OK (stock belts; set the concept's ratio to " ~ r4(RATIO) ~ ")";
    lines = append(lines, "check arm_detail drive teeth:12T:60T,15T:48T,15T:48T belts:75T,60T,55T reduction:" ~ r4(RATIO) ~ " spec:" ~ r4(a.ratio) ~ " off_pct:" ~ r2(ratioOff)
                ~ driveNote);
    lines = append(lines, "check arm_detail hold claw_lb:" ~ r2(clawLb) ~ " cg_in:" ~ r4(cgIn) ~ " need_nm:" ~ r4(needNm) ~ " cap_nm:" ~ r4(capNm) ~ " margin:" ~ r2(margin)
                ~ (margin >= 2 ? " OK" : " WARNING under 2x") ~ " (level, empty, the X60 at 80 A; a piece adds its weight at the rollers)");
    lines = append(lines, "check arm_detail size length_in:" ~ r4(Lr) ~ " spec_in:" ~ r4(a.length / inch) ~ " effector_h_in:" ~ r4(2 * eH) ~ " spec_in:" ~ r4(a.effH / inch)
                ~ " width_in:" ~ r4(wide) ~ " spec_in:" ~ r4(a.effW / inch) ~ (wide >= a.effW / inch - 0.01 ? " OK" : " WARNING narrower than the concept's effector (the towers sit inside a " ~ r4(2 * g.cpOut) ~ " in carriage)")
                ~ " piece_gap_in:" ~ r4(ROLLER_V - WHEEL_R + eH - 0.125) ~ " (wheels to the guide)"
                ~ " claw_lb:" ~ r2(clawLb) ~ " spec_lb:" ~ r2(a.lb + a.effLb));
    lines = append(lines, "check arm_detail sweep steps:" ~ steps ~ " clashes:" ~ size(clashes) ~ (size(clashes) == 0 ? " OK nothing hits through the poses and the moves between them"
                : " WARNING at " ~ toString(clashes) ~ " (claw/mast+mount, claw+mount/frame, mount/mast)"));
    for (var e in pairsAt)
        lines = append(lines, "check arm_detail clash pose:" ~ e.key ~ " pairs (robot frame boxes): " ~ toString(e.value));
    lines = concatenateArrays([lines, poseLines]);
    lines = append(lines, "check arm_detail hardware motors:" ~ ((x60.ok && x44.ok) ? "OK" : "NO_FIT") ~ " fasteners:" ~ (fasC.placed + fasM.placed)
                ~ " fastener_check:" ~ ((fasC.ok && fasM.ok) ? "PASS" : "FAIL") ~ " parts:" ~ nParts ~ " claw_lb:" ~ r2(clawLb) ~ " mount_lb:" ~ r2(mountLb)
                ~ " carriage_payload_lb:" ~ r2(clawLb + mountLb) ~ " elevator_spec_payload_lb:" ~ r2(es.payloadLb)
                ~ (abs(clawLb + mountLb - es.payloadLb) > 0.1 * es.payloadLb ? " WARNING the elevator's hold line above used a payload over 10 % off this: set payloadLb to it and read it again" : " OK the elevator's hold used it")
                ~ " (wheels " ~ r2(WHEEL_LB) ~ " lb each ESTIMATED, printed at " ~ r2(PRINT_FILL * 100) ~ " % fill)");
    lines = append(lines, "check arm_detail stack claw_y:" ~ r4(CLAW_IN) ~ ".." ~ r4(CLAW_OUT) ~ " claw_belts_y:" ~ r4(CBELT_Y) ~ ".." ~ r4(CBELT_Y + W_PULLEY) ~ " tower_y:" ~ r4(TOWER_IN) ~ ".." ~ r4(TOWER_OUT)
                ~ " carriage_plate_y:" ~ r4(g.cpIn) ~ ".." ~ r4(g.cpOut) ~ " pivot_belts_y:" ~ r4(PLANE[0]) ~ ".." ~ r4(PLANE[2] + W_PULLEY) ~ " gearbox_plate_y:" ~ r4(G_IN) ~ ".." ~ r4(G_OUT)
                ~ " shafts_in:P" ~ r4(P[0]) ~ "," ~ r4(P[1]) ~ " B" ~ r4(B[0]) ~ "," ~ r4(B[1]) ~ " A" ~ r4(A[0]) ~ "," ~ r4(A[1]) ~ " M" ~ r4(M[0]) ~ "," ~ r4(M[1]) ~ " (mast frame)");
    for (var b in belts)
        lines = append(lines, b.line);
    lines = append(lines, "mate joint:arm kind:revolute" ~ made ~ " pose:" ~ shown);
    lines = append(lines, "arm_detail gap small: shaft collars, the short spacers (pulley to pulley, pulley to plate), the wheels' hex hubs and spacers, the 12T spline pulleys (check WCP's for each Kraken)");
    lines = append(lines, "arm_detail gap stops: the stop blocks' bolts through the towers, a bumper face on each");
    lines = append(lines, "arm_detail gap guide: the guide's printed brackets to the claw plates");
    lines = append(lines, "arm_detail gap sensing: an absolute encoder on the pivot shaft's free end (right tower), the X44's cable run along the claw");
    return { "name" : "arm", "claw" : CL, "mount" : MT, "lines" : lines, "clawLb" : clawLb, "mountLb" : mountLb, "ok" : size(clashes) == 0 };
}

export enum ArmDetailPose
{
    annotation { "Name" : "Stow" }
    STOW,
    annotation { "Name" : "Intake" }
    INTAKE,
    annotation { "Name" : "L2" }
    L2,
    annotation { "Name" : "L3" }
    L3,
    annotation { "Name" : "L4" }
    L4
}

const POSE_NAME = { (ArmDetailPose.STOW) : "stow", (ArmDetailPose.INTAKE) : "intake", (ArmDetailPose.L2) : "l2", (ArmDetailPose.L3) : "l3", (ArmDetailPose.L4) : "l4" };

// The claw on the detailed elevator on a 26 x 26 concept frame: the rig's arm and its poses (cxRigDefaults), the
// pivot the same distance ahead of and above the carriage connector as the rig has it.
annotation { "Feature Type Name" : "Cortex arm detail" }
export const cxArmDetailFeature = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        annotation { "Name" : "Pose" }
        definition.pose is ArmDetailPose;
    }
    {
        const fs = cxFrameSpec(26 * inch, 26 * inch);
        const fr = cxFrame(context, id + "frame", fs);
        const rd = cxRigDefaults();
        var es = cxElevatorSpec(fs);
        var a = rd.arms[0];
        const car = cxElevatorConn(rd.elevator).carriage.p;
        a.pivot = cxElevatorConn(es).carriage.p + (a.pivot - car);
        // what the carriage carries: the rig's payload, this detail's claw and mount (its hardware line checks it)
        es.payloadLb = rd.elevator.payloadLb;
        const el = Elevator::cxElevatorDetail(context, id + "elev", es, 0);
        var poses = [];
        for (var p in ["stow", "l2", "l3", "l4", "stow", "intake"])
            poses = append(poses, [p, rd.elevator.values[p], a.values[p]]);
        const r = cxArmDetail(context, id + "arm", a, el, es, fr, poses, POSE_NAME[definition.pose]);
        for (var l in concatenateArrays([el.lines, r.lines]))
            println("CX " ~ l);
        cxDropGhosts(context, id + "ghosts", [fr]);
    });
