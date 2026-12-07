FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");
// the archetypes (Feature Studio "Archetypes" of "Cortex Library", same document): cxIntakeSpec, cxIntakeConn, the concept
export import(path : "2e201f2b15e0fabe47e264e4", version : "d021ab347051ad0206535a87");
// the shared placers: motors.fs and fasteners.fs, Feature Studios "Motors" and "Fasteners" of "Cortex Library"
// (Phase C part 0; the Spike C0 copies, Feature Studios 6 and 7, are superseded)
Motors::import(path : "da7368015b88f1621cad03fe", version : "f929807614bd232e9d09cb9e");
Fasteners::import(path : "147e5dedb68e9fff69d618c1", version : "8d4f38ac6b94f46fad327043");
// cxBelt (belts.fs, Feature Studio "Belts", same document)
Belts::import(path : "5ef4f66bb9639f0138a34c45", version : "1065054c74915d0955540a48");
// FRCDesign's generators (Robot shaft v3.0.1, Robot spacer v0.4.0, Robot pulley v1.1.1) and the pinned
// flanged bearing (WCP-0783), as placer_test.fs has them
Shaft::import(path : "00dd11dabe44da2db458f898/48772b4e7edf451f48ee2031/b1351a2be9415e873eb0b5a8", version : "6fde858300af0c352e3c04f4");
Spacer::import(path : "00dd11dabe44da2db458f898/7a9ea83c213dbac23f1b3651/18825381b1e4a193b5448a79", version : "15d0ef12158c58ca43e46a89");
Pulley::import(path : "00dd11dabe44da2db458f898/7a861538f7c1a0fb91068b76/6ee1babe7f56dc1439271f45", version : "ec2d8e8f66f35503a8487821");
Bearing::import(path : "836cd26e60025118646fa104/012dfd9839386d9ff4af51d2/9fe8615fbcd734feb310f8f1", version : "0eacb182c42f76b9e916c0f1");

// DETAILED OVER-THE-BUMPER INTAKE (Phase B part 3, 2026-12-06): the archetype cxIntake made real, at the
// archetype's own numbers (cxIntakeSpec), so its connectors (mount, pivot, mouth, handoff_out) are the
// same and the concept's hand-off check runs unchanged. cxIntakeDetail(context, id, s, pose) returns
// what cxIntake returns; the concept takes it through `intakeBuild` (cxRobot, archetypes.fs).
//
// Requirements (from the spec; 26 x 26 frame): roller 2 in polycarbonate tube centred, 10 in from a
// pivot 1.5 in behind the frame front and 9 in up; arms -20 deg (intake) to 100 deg (stowed); roller
// Kraken X44 16T:30T HTD 9 mm (1.875:1, 2.6207 in centres, cortex.calc, low_shooter's drive); pivot
// Kraken X60 at 45:1.
// Robot frame, inches: x forward, y left, z up from the carpet. Built level (arm along +x) and turned
// about the pivot (axis -y, as the archetype).
// - Towers: two 1/4 in plates, inboard faces at |y| = width/2 (12), flanged bearings (WCP-0783) for a
//   1/2 in hex pivot shaft, the X60 on the left tower's inboard face 2 in back and 2.4 in down from
//   the pivot (outside the arm's swept quadrant), cut for an X44 as well.
// - Arms: two 1/4 in plates (one part, turned over), inboard faces at |y| 11.625, hex-bored on the
//   pivot shaft, 1/8 in hex spacers to the towers; flanged bearings for the 1/2 in hex roller shaft.
// - Roller drive, as intake_low_shooter.fs: a 1/4 in motor plate 1 in inboard of the left arm on three
//   1 in round spacers (WCP-0204), the X44 on its inboard face (X44 only: an X60's bolts land on
//   standoff 2), the belt in the gap; roller stack 1/4 in hex spacer, 30T, tube, 1/8 in hex spacer.
// Not detailed here (each printed on a "CX intake_detail gap" line): the pivot's 45:1 (no planetary or
// sprocket in the pins), the towers' feet on the frame (the concept frame is an envelope), shaft
// collars, the SplineXS spacer under the 16T, the belt (FRCShaper, in the assembly).

const PT = 0.25;
const ARM_GAP = 0.125;          // arm outboard face to tower inboard face (a 1/8 in hex spacer)
const BEARING_D = 1.125;
const HOLE10 = 0.201;
const HEX_AF = 0.503;
const SHAFT_CLEAR_D = 0.75;
const BELT_C = 2.6207;          // 50T HTD on 16T:30T (cortex.calc belt_for)
const TILT = 20;                // the X44 this far back from straight above the roller (deg)
const BELT_GAP = 1.0;           // arm L inboard face to motor plate outboard face
// relative to the roller (u along the arm, v up from it), from intake_low_shooter.fs
const STANDOFFS = [[-2.2, 3.2], [-0.15, 3.2], [-2.15, 1.65]];
const COUNTERSUNK = [false, true, false];
const MOTOR_OUTLINE = [[-2.5, 1.25], [0.2, 1.25], [0.2, 3.5], [-2.5, 3.5]];
const CSK_D = 0.421;
const SPACER_OD = 0.375;
const SPACER_ID = 0.196;
const TUBE_WALL = 0.0625;
const PULLEY_SPACER = 0.25;
const END_SPACER = 0.125;
const END_PLAY = 1 / 32;
const W_PULLEY = 0.5625;
const PINION_SPACER = 0.1875;
const HUB_LEN = 0.5;
const X60_AT = [-2.0, -2.4];    // from the pivot (u, v), level
// masses: our parts by volume and density; motors from the catalog (archetypes.fs KRAKEN)
const RHO = { "al" : 2.70, "pc" : 1.20, "petg" : 1.27, "steel" : 7.85 };   // g/cm^3
const MOTOR_LB = { "X44" : 0.75, "X60" : 1.2 };
// the towers' feet (Phase C part 2): along the side rail from FOOT_BACK to FOOT_FRONT (the rail's end is at
// 8.75 on a 26 in frame), bolted at FOOT_BOLTS (on the rail's MAX pitch from its end: 8.5 - 0.5 k)
const FOOT_BACK = 3.25;
const FOOT_FRONT = 8.75;
const FOOT_BOLTS = [4.0, 7.5];
const ANGLE_T = 0.125;
const ANGLE_LEG = 0.75;
const BRACKET_Z = 0.45;         // the side bolt's height above the rail top
const RAIL_H = 2.0;

// an angle bracket (ANGLE_LEG legs) 1 in long centred on x: one leg up the tower's outboard face (at y yo), one on the rail top,
// a #10 hole in each (the side bolt at BRACKET_Z, the down bolt at holeY: see the feet below)
function bracket(context is Context, id is Id, x is number, yo is number, sd is number, railTop is number, holeY is number) returns Query
{
    const sk = newSketchOnPlane(context, id + "sk", { "sketchPlane" : plane(w(x - 0.5, 0, 0), vector(1, 0, 0), vector(0, 1, 0)) });
    const pts = [[yo, railTop], [yo + sd * ANGLE_LEG, railTop], [yo + sd * ANGLE_LEG, railTop + ANGLE_T], [yo + sd * ANGLE_T, railTop + ANGLE_T],
            [yo + sd * ANGLE_T, railTop + ANGLE_LEG], [yo, railTop + ANGLE_LEG], [yo, railTop]];
    var v = [];
    for (var p in pts)
        v = append(v, vector(p[0], p[1]) * inch);
    skPolyline(sk, "l", { "points" : v });
    skSolve(sk);
    opExtrude(context, id + "ex", { "entities" : qSketchRegion(id + "sk"), "direction" : vector(1, 0, 0), "endBound" : BoundingType.BLIND, "endDepth" : inch });
    opDeleteBodies(context, id + "del", { "entities" : qCreatedBy(id + "sk", EntityType.BODY) });
    const b = qCreatedBy(id + "ex", EntityType.BODY);
    fCylinder(context, id + "h1", { "topCenter" : w(x, yo - sd * 0.1, railTop + BRACKET_Z), "bottomCenter" : w(x, yo + sd * (ANGLE_T + 0.1), railTop + BRACKET_Z), "radius" : HOLE10 / 2 * inch });
    fCylinder(context, id + "h2", { "topCenter" : w(x, sd * holeY, railTop + ANGLE_T + 0.1), "bottomCenter" : w(x, sd * holeY, railTop - 0.1), "radius" : HOLE10 / 2 * inch });
    opBoolean(context, id + "holes", { "tools" : qUnion([qCreatedBy(id + "h1", EntityType.BODY), qCreatedBy(id + "h2", EntityType.BODY)]), "targets" : b,
                "operationType" : BooleanOperationType.SUBTRACTION });
    return b;
}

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

export function named(context is Context, q is Query, name is string, pn is string, desc is string, mat)
{
    setProperty(context, { "entities" : q, "propertyType" : PropertyType.NAME, "value" : name });
    if (pn != "")
        setProperty(context, { "entities" : q, "propertyType" : PropertyType.PART_NUMBER, "value" : pn });
    if (desc != "")
        setProperty(context, { "entities" : q, "propertyType" : PropertyType.DESCRIPTION, "value" : desc });
    if (mat != undefined)
        setProperty(context, { "entities" : q, "propertyType" : PropertyType.MATERIAL, "value" : mat });
}

// A plate in the x-z plane: outline and holes in (x, z) inches, outer face at y = yOuter, PT toward -y.
// holes: [[[x, z], diameter], ...] round, or [[x, z], "hex"] a 1/2 in hex.
export function plateXZ(context is Context, id is Id, yOuter is number, outline is array, holes is array) returns Query
{
    const pl = plane(w(0, yOuter, 0), vector(0, -1, 0), vector(1, 0, 0));
    const sk = newSketchOnPlane(context, id + "sk", { "sketchPlane" : pl });
    var pts = [];
    for (var v in append(outline, outline[0]))
        pts = append(pts, vector(v[0], v[1]) * inch);
    skPolyline(sk, "outline", { "points" : pts });
    for (var i = 0; i < size(holes); i += 1)
    {
        const c = holes[i][0];
        if (holes[i][1] == "hex")
        {
            var hx = [];
            const r = HEX_AF / 2 / cos(30 * degree);
            for (var k = 0; k <= 6; k += 1)
                hx = append(hx, vector(c[0] + r * cos(k * 60 * degree), c[1] + r * sin(k * 60 * degree)) * inch);
            skPolyline(sk, "hex" ~ i, { "points" : hx });
        }
        else
            skCircle(sk, "hole" ~ i, { "center" : vector(c[0], c[1]) * inch, "radius" : holes[i][1] * inch / 2 });
    }
    skSolve(sk);
    opExtrude(context, id + "ex", { "entities" : qSketchRegion(id + "sk", true), "direction" : vector(0, -1, 0), "endBound" : BoundingType.BLIND, "endDepth" : PT * inch });
    opDeleteBodies(context, id + "del", { "entities" : qCreatedBy(id + "sk") });
    return qCreatedBy(id + "ex", EntityType.BODY);
}

// a location connector on the line through (x, z) along y, at y, z along +y (s 1) or -y (s -1)
export function axisMc(context is Context, id is Id, owner is Query, x is number, y is number, z is number, s is number) returns Query
{
    opMateConnector(context, id, { "coordSystem" : coordSystem(w(x, y, z), vector(1, 0, 0), vector(0, s, 0)), "owner" : owner });
    return qCreatedBy(id, EntityType.BODY);
}

export function hexSpacer(context is Context, id is Id, loc is Query, len is number) returns Query
{
    Spacer::robotSpacer(context, id, {
                "unitSystem" : Spacer::UnitSystem.IMPERIAL, "location" : loc,
                "spacerType" : Spacer::SpacerType.HEX, "hexSize" : Spacer::HexSize._1_2_IN,
                "snapOn" : false, "addProfileOffset" : false, "customWall" : false,
                "endBound" : Spacer::SMExtrudeBoundingType.BLIND, "depth" : len * inch, "oppositeDirection" : false,
                "startOffset" : false, "symmetric" : false, "hasSecondDirection" : false,
                "secondDirectionBound" : Spacer::SMExtrudeBoundingType.BLIND, "secondDirectionOppositeDirection" : true });
    return qCreatedBy(id, EntityType.BODY)->qBodyType(BodyType.SOLID);
}

export function hexShaft(context is Context, id is Id, loc is Query, len is number) returns Query
{
    Shaft::robotShaft(context, id, {
                "program" : Shaft::Program.FRC, "shaftSource" : Shaft::ShaftSource.CUSTOM,
                "presetShaft" : false, "factoryGrooved" : false, "factoryEnd" : false,
                "shaftType" : Shaft::ShaftType.HEX, "hexType" : Shaft::HexType.ROUNDED_HEX, "hexSize" : Shaft::HexSize._1_2_IN,
                "location" : loc, "endBound" : Shaft::StockBoundingType.BLIND, "depth" : len * inch, "oppositeDirection" : false,
                "startOffset" : false, "symmetric" : false, "hasSecondDirection" : false, "mirrorShaft" : false,
                "secondDirectionBound" : Shaft::StockBoundingType.BLIND, "secondDirectionOppositeDirection" : true,
                "modifyFirstEnd" : false, "modifySecondEnd" : false, "symmetricEnds" : false });
    return qCreatedBy(id, EntityType.BODY)->qBodyType(BodyType.SOLID);
}

export function pulley(context is Context, id is Id, loc is Query, teeth is number, hexBore is boolean) returns Query
{
    Pulley::robotPulley(context, id, {
                "unitSystem" : Pulley::UnitSystem.IMPERIAL, "creationMethod" : Pulley::CreationMethod.MANUAL,
                "locations" : loc, "beltType" : Pulley::BeltType.HTD, "htdBeltWidth" : Pulley::HtdBeltWidth._9_MM,
                "pulleyTeeth" : teeth, "startOffset" : false, "addFlanges" : false,
                "addBore" : hexBore, "boreType" : Pulley::BoreType.HEX, "hexWidth" : 0.5 * inch,
                "offsetBoreProfile" : false, "entranceChamfer" : false,
                "twoBelts" : false, "offsetProfile" : false, "oppositeDirection" : false,
                "addMateConnectors" : false, "index" : 0 });
    return qCreatedBy(id, EntityType.BODY)->qBodyType(BodyType.SOLID);
}

// a tube along y through (x, z), y0 > y1
function tubeY(context is Context, id is Id, x is number, z is number, y0 is number, y1 is number, od is number, idd is number) returns Query
{
    fCylinder(context, id + "o", { "topCenter" : w(x, y0, z), "bottomCenter" : w(x, y1, z), "radius" : od / 2 * inch });
    fCylinder(context, id + "i", { "topCenter" : w(x, y0 + 0.1, z), "bottomCenter" : w(x, y1 - 0.1, z), "radius" : idd / 2 * inch });
    opBoolean(context, id + "cut", { "tools" : qCreatedBy(id + "i", EntityType.BODY), "targets" : qCreatedBy(id + "o", EntityType.BODY), "operationType" : BooleanOperationType.SUBTRACTION });
    return qCreatedBy(id + "o", EntityType.BODY);
}

// a hub insert in the tube's bore with a 1/2 in hex hole, from y0 toward -y
function hubInsert(context is Context, id is Id, x is number, z is number, y0 is number, od is number) returns Query
{
    fCylinder(context, id + "d", { "topCenter" : w(x, y0, z), "bottomCenter" : w(x, y0 - HUB_LEN, z), "radius" : (od / 2 - TUBE_WALL) * inch });
    const sk = newSketchOnPlane(context, id + "sk", { "sketchPlane" : plane(w(x, y0 + 0.05, z), vector(0, -1, 0), vector(1, 0, 0)) });
    var pts = [];
    const r = HEX_AF / 2 / cos(30 * degree);
    for (var k = 0; k <= 6; k += 1)
        pts = append(pts, vector(x + r * cos(k * 60 * degree), z + r * sin(k * 60 * degree)) * inch);
    skPolyline(sk, "hex", { "points" : pts });
    skSolve(sk);
    opExtrude(context, id + "hx", { "entities" : qSketchRegion(id + "sk"), "direction" : vector(0, -1, 0), "endBound" : BoundingType.BLIND, "endDepth" : (HUB_LEN + 0.1) * inch });
    opBoolean(context, id + "cut", { "tools" : qCreatedBy(id + "hx", EntityType.BODY), "targets" : qCreatedBy(id + "d", EntityType.BODY), "operationType" : BooleanOperationType.SUBTRACTION });
    opDeleteBodies(context, id + "del", { "entities" : qCreatedBy(id + "sk") });
    return qCreatedBy(id + "d", EntityType.BODY);
}

// lb of bodies at a density (g/cm^3)
export function lbOf(context is Context, q is Query, rho is number) returns number
{
    if (size(evaluateQuery(context, q)) == 0)
        return 0;
    return (evVolume(context, { "entities" : q }) * rho * gram / centimeter ^ 3) / pound;
}

export function hard(context is Context, tools is Query, targets is Query) returns number
{
    var n = 0;
    for (var c in evCollision(context, { "tools" : tools, "targets" : targets }))
        if (!match(toString(c["type"]), "ABUT.*").hasMatch)
            n += 1;
    return n;
}

function turnAbout(P is Vector, a is ValueWithUnits) returns Transform
{
    return rotationAround(line(P, vector(0, -1, 0)), a);
}

export function cxIntakeDetail(context is Context, id is Id, s is map, pose is CxPose) returns map
{
    const P = [s.pivot[0] / inch, s.pivot[2] / inch];
    const R = s.reach / inch;
    const OD = s.rollerD / inch;
    const towerIn = s.width / 2 / inch;
    const armOut = towerIn - ARM_GAP;
    const armIn = armOut - PT;
    const mpOut = armIn - BELT_GAP;
    const mpIn = mpOut - PT;
    const deck = s.deck / inch;
    // level arm: (u, v) from the pivot -> (x, z)
    const roller = [P[0] + R, P[1]];
    const motor = [roller[0] - BELT_C * sin(TILT * degree), roller[1] + BELT_C * cos(TILT * degree)];
    const x60 = [P[0] + X60_AT[0], P[1] + X60_AT[1]];
    var stand = [];
    for (var t in STANDOFFS)
        stand = append(stand, [roller[0] + t[0], roller[1] + t[1]]);
    const AL = material("Aluminum 6061-T6", RHO.al * gram / centimeter ^ 3);

    // --- custom parts -----------------------------------------------------------------------------
    const armOutline = [[P[0] - 1.25, P[1] - 1.0], [roller[0] + 0.4, P[1] - 1.0], [roller[0] + 0.85, P[1] - 0.55], [roller[0] + 0.85, P[1] + 0.9],
            [roller[0] + 0.5, P[1] + 3.8], [roller[0] - 2.6, P[1] + 3.8], [roller[0] - 3.6, P[1] + 1.0], [P[0] - 1.25, P[1] + 1.0]];
    var armHoles = [[P, "hex"], [roller, BEARING_D], [motor, SHAFT_CLEAR_D]];
    for (var t in stand)
        armHoles = append(armHoles, [t, HOLE10]);
    const armL = plateXZ(context, id + "armL", armOut, armOutline, armHoles);
    const armR = plateXZ(context, id + "armR", -armIn, armOutline, armHoles);
    named(context, armL, "Intake Arm L", "5712-27-OTB-01", "1/4 in 6061 plate, waterjet, 1/2 in hex broached", AL);
    named(context, armR, "Intake Arm R", "5712-27-OTB-01", "1/4 in 6061 plate, waterjet (same part as L, turned over)", AL);
    var mpOutline = [];
    for (var v in MOTOR_OUTLINE)
        mpOutline = append(mpOutline, [roller[0] + v[0], roller[1] + v[1]]);
    var mpHoles = [];
    for (var h in Motors::motorPlateHoles(w(motor[0], mpIn, motor[1]), vector(0, 1, 0), vector(1, 0, 0), ["X44"]))
        mpHoles = append(mpHoles, [[h[0][0] / inch, h[0][2] / inch], h[1]]);
    for (var t in stand)
        mpHoles = append(mpHoles, [t, HOLE10]);
    const mp = plateXZ(context, id + "mp", mpOut, mpOutline, mpHoles);
    const cskDepth = (CSK_D - HOLE10) / 2 / tan(41 * degree);
    for (var i = 0; i < size(stand); i += 1)
        if (COUNTERSUNK[i])
        {
            fCone(context, id + ("csk" ~ i), { "topCenter" : w(stand[i][0], mpIn - 0.02, stand[i][1]), "bottomCenter" : w(stand[i][0], mpIn + cskDepth, stand[i][1]),
                        "topRadius" : (CSK_D / 2 + 0.02 * tan(41 * degree)) * inch, "bottomRadius" : HOLE10 / 2 * inch });
            opBoolean(context, id + ("cskCut" ~ i), { "tools" : qCreatedBy(id + ("csk" ~ i), EntityType.BODY), "targets" : mp, "operationType" : BooleanOperationType.SUBTRACTION });
        }
    named(context, mp, "Intake Motor Plate", "5712-27-OTB-02", "1/4 in 6061 plate, waterjet; one countersink", AL);
    // the tower and its foot (Phase C part 2): the corner under the tower is the MK5n's, so the foot runs back
    // along the side rail's top to FOOT_BACK and a gusset edge climbs to the tower; two angle brackets on its
    // outboard face bolt it to the rail through the rail's MAX holes (centre line, every 0.5 in)
    const railTop = s.railTop / inch;
    const towerOutline = [[FOOT_BACK, railTop], [FOOT_FRONT, railTop], [FOOT_FRONT, deck], [P[0] + 1.25, deck], [P[0] + 1.25, P[1] + 1.25],
            [P[0] - 3.5, P[1] + 1.25], [FOOT_BACK, deck]];
    var towerHoles = [[P, BEARING_D]];
    for (var bx in FOOT_BOLTS)
        towerHoles = append(towerHoles, [[bx, railTop + BRACKET_Z], HOLE10]);
    for (var h in Motors::motorPlateHoles(w(x60[0], towerIn, x60[1]), vector(0, 1, 0), vector(1, 0, 0), ["X44", "X60"]))
        towerHoles = append(towerHoles, [[h[0][0] / inch, h[0][2] / inch], h[1]]);
    const towerL = plateXZ(context, id + "towerL", towerIn + PT, towerOutline, towerHoles);
    const towerR = plateXZ(context, id + "towerR", -towerIn, towerOutline, towerHoles);
    named(context, towerL, "Intake Tower L", "5712-27-OTB-03", "1/4 in 6061 plate, waterjet; cut for X44 and X60", AL);
    named(context, towerR, "Intake Tower R", "5712-27-OTB-03", "1/4 in 6061 plate, waterjet (same part as L, turned over)", AL);
    // roller tube and hub inserts
    const pulleyIn = armIn - PULLEY_SPACER - W_PULLEY;
    const tubeY0 = pulleyIn - END_PLAY / 2;
    const tubeY1 = -armIn + END_SPACER + END_PLAY / 2;
    const tube = tubeY(context, id + "tube", roller[0], roller[1], tubeY0, tubeY1, OD, OD - 2 * TUBE_WALL);
    named(context, tube, "Intake Roller Tube", "5712-27-OTB-04", r2(OD) ~ " in OD x 1/16 in wall polycarbonate tube (WCP stock), cut to " ~ r4(tubeY0 - tubeY1) ~ " in",
        material("Polycarbonate", RHO.pc * gram / centimeter ^ 3));
    const hubL = hubInsert(context, id + "hubL", roller[0], roller[1], tubeY0, OD);
    const hubR = hubInsert(context, id + "hubR", roller[0], roller[1], tubeY1 + HUB_LEN, OD);
    for (var hb in [[hubL, "L"], [hubR, "R"]])
        named(context, hb[0], "Intake Roller Hub " ~ hb[1], "5712-27-OTB-05", "1/2 in hex hub insert for the tube, 3D printed PETG, pressed in flush",
            material("PETG", RHO.petg * gram / centimeter ^ 3));

    // --- the placer: FRCDesign generators, the pinned bearing, the motors -------------------------
    fCuboid(context, id + "anchor", { "corner1" : w(-1, -1, -1), "corner2" : w(0, 0, 0) });
    const anchor = qCreatedBy(id + "anchor", EntityType.BODY);
    const rollerShaft = hexShaft(context, id + "rShaft", axisMc(context, id + "mcRS", anchor, roller[0], armOut, roller[1], -1), 2 * armOut);
    const pivotShaft = hexShaft(context, id + "pShaft", axisMc(context, id + "mcPS", anchor, P[0], towerIn + PT, P[1], -1), 2 * (towerIn + PT));
    const spL = hexSpacer(context, id + "spRL", axisMc(context, id + "mcSRL", anchor, roller[0], armIn, roller[1], -1), PULLEY_SPACER);
    const spR = hexSpacer(context, id + "spRR", axisMc(context, id + "mcSRR", anchor, roller[0], -armIn, roller[1], 1), END_SPACER);
    const spPL = hexSpacer(context, id + "spPL", axisMc(context, id + "mcSPL", anchor, P[0], towerIn, P[1], -1), ARM_GAP);
    const spPR = hexSpacer(context, id + "spPR", axisMc(context, id + "mcSPR", anchor, P[0], -towerIn, P[1], 1), ARM_GAP);
    const p30 = pulley(context, id + "p30", axisMc(context, id + "mcP30", anchor, roller[0], armIn - PULLEY_SPACER, roller[1], -1), 30, true);
    const p16 = pulley(context, id + "p16", axisMc(context, id + "mcP16", anchor, motor[0], mpOut + PINION_SPACER, motor[1], 1), 16, false);
    opDeleteBodies(context, id + "anchorDel", { "entities" : qUnion([anchor, qCreatedBy(id + "mcRS", EntityType.BODY), qCreatedBy(id + "mcPS", EntityType.BODY),
                    qCreatedBy(id + "mcSRL", EntityType.BODY), qCreatedBy(id + "mcSRR", EntityType.BODY), qCreatedBy(id + "mcSPL", EntityType.BODY),
                    qCreatedBy(id + "mcSPR", EntityType.BODY), qCreatedBy(id + "mcP30", EntityType.BODY), qCreatedBy(id + "mcP16", EntityType.BODY)]) });
    // bearings: body z 0..0.25 in, flange at z 0.25: origin on the plate's inboard face, z outboard
    const inst = newInstantiator(id + "inst");
    const BCONF = { "List_ov2tlpSsgPV0v3" : Bearing::List_ov2tlpSsgPV0v3_conf.West_Coast_Products,
            "List_RoqEXBA4BSMIR1" : Bearing::List_RoqEXBA4BSMIR1_conf._0_375__ID_x_1_125__OD_x_0_375__WD };
    var bRoll = [];
    var bPiv = [];
    for (var sd in [1, -1])
    {
        bRoll = append(bRoll, addInstance(inst, Bearing::build, { "configuration" : BCONF, "transform" : toWorld(coordSystem(w(roller[0], sd * armIn, roller[1]), vector(1, 0, 0), vector(0, sd, 0))) }));
        bPiv = append(bPiv, addInstance(inst, Bearing::build, { "configuration" : BCONF, "transform" : toWorld(coordSystem(w(P[0], sd * towerIn, P[1]), vector(1, 0, 0), vector(0, sd, 0))) }));
    }
    instantiate(context, inst);
    const bearRoll = qUnion(bRoll)->qBodyType(BodyType.SOLID);
    const bearPiv = qUnion(bPiv)->qBodyType(BodyType.SOLID);
    const x44Bolts = Motors::motorBolts(w(motor[0], mpIn, motor[1]), vector(0, 1, 0), vector(1, 0, 0), "X44");
    const m44 = Motors::cxMotor(context, id + "x44", { "name" : "intake_roller", "kind" : "X44", "origin" : w(motor[0], mpIn, motor[1]), "axis" : vector(0, 1, 0), "bolts" : x44Bolts });
    const x60Bolts = Motors::motorBolts(w(x60[0], towerIn, x60[1]), vector(0, 1, 0), vector(1, 0, 0), "X60");
    const m60 = Motors::cxMotor(context, id + "x60", { "name" : "intake_pivot", "kind" : "X60", "origin" : w(x60[0], towerIn, x60[1]), "axis" : vector(0, 1, 0), "bolts" : x60Bolts });
    // belt-gap spacers (WCP-0204)
    var spacers = [];
    for (var i = 0; i < size(stand); i += 1)
    {
        const t = stand[i];
        const sid = id + ("so" ~ i);
        fCylinder(context, sid + "o", { "topCenter" : w(t[0], armIn, t[1]), "bottomCenter" : w(t[0], mpOut, t[1]), "radius" : SPACER_OD / 2 * inch });
        fCylinder(context, sid + "i", { "topCenter" : w(t[0], armIn + 0.1, t[1]), "bottomCenter" : w(t[0], mpOut - 0.1, t[1]), "radius" : SPACER_ID / 2 * inch });
        opBoolean(context, sid + "cut", { "tools" : qCreatedBy(sid + "i", EntityType.BODY), "targets" : qCreatedBy(sid + "o", EntityType.BODY), "operationType" : BooleanOperationType.SUBTRACTION });
        const sp = qCreatedBy(sid + "o", EntityType.BODY);
        named(context, sp, ".196 in ID x 3/8 in OD x 1 in Aluminum Spacer", "WCP-0204", "", AL);
        spacers = append(spacers, sp);
    }

    // --- the belt (cxBelt, belts.fs): 50T HTD 9 mm round the 30T and 16T, on their shared mid-plane -----------
    const beltY = pulleyIn + W_PULLEY / 2;
    fCuboid(context, id + "beltAnchor", { "corner1" : w(roller[0] - 0.1, beltY - 0.1, roller[1] - 0.1), "corner2" : w(roller[0], beltY, roller[1]) });
    const bAnchor = qCreatedBy(id + "beltAnchor", EntityType.BODY);
    const mcBA = axisMc(context, id + "mcBeltA", bAnchor, roller[0], beltY, roller[1], 1);
    const mcBB = axisMc(context, id + "mcBeltB", bAnchor, motor[0], mpOut + PINION_SPACER + W_PULLEY / 2, motor[1], 1);
    const belt = Belts::cxBelt(context, id + "belt", { "name" : "intake_roller", "a" : mcBA, "b" : mcBB, "teethA" : 30, "teethB" : 16, "beltTeeth" : 50 });
    opDeleteBodies(context, id + "beltAnchorDel", { "entities" : qUnion([bAnchor, mcBA, mcBB]) });

    // --- fasteners: the arm's joints and the tower's -----------------------------------------------
    const grip = PT + BELT_GAP + PT;
    var jm = [];
    for (var i = 0; i < size(stand); i += 1)
    {
        const t = stand[i];
        jm = append(jm, COUNTERSUNK[i]
                ? { "name" : "standoff" ~ (i + 1), "origin" : w(t[0], mpIn, t[1]), "axis" : vector(0, 1, 0), "head" : "flat", "grip" : grip }
                : { "name" : "standoff" ~ (i + 1), "origin" : w(t[0], armOut, t[1]), "axis" : vector(0, -1, 0), "head" : "button", "grip" : grip });
    }
    for (var k = 0; k < size(x44Bolts); k += 1)
        jm = append(jm, { "name" : "x44_" ~ k, "origin" : x44Bolts[k] + w(0, PT, 0), "axis" : vector(0, -1, 0), "head" : "button", "grip" : PT, "tapped" : m44.body, "tappedLabel" : "x44" });
    var tm = [[armL, "arm_L"], [mp, "motor_plate"], [m44.body, "x44"]];
    for (var i = 0; i < size(spacers); i += 1)
        tm = append(tm, [spacers[i], "spacer" ~ (i + 1)]);
    const fasM = Fasteners::cxFasteners(context, id + "fasM", jm, tm);
    var js = [];
    for (var k = 0; k < size(x60Bolts); k += 1)
        js = append(js, { "name" : "x60_" ~ k, "origin" : x60Bolts[k] + w(0, PT, 0), "axis" : vector(0, -1, 0), "head" : "button", "grip" : PT, "tapped" : m60.body, "tappedLabel" : "x60" });
    // the feet: per tower and bolt, an angle bracket (3/4 x 3/4 x 1/8 in) outboard; a bolt through bracket and
    // tower (Nylock inboard) and one down through bracket and rail (Nylock under the rail)
    // the towers stand over the side rail (outer face towerIn + PT, rail 1 in wide on railY): a bolt on the MAX
    // hole line would put its head in the bracket's upright, so the down bolt goes halfway between the upright
    // and the rail's outer edge, in a hole drilled in the rail top
    const uprightOut = towerIn + PT + ANGLE_T;
    const railOut = s.railY / inch + 0.5;
    const holeY = (uprightOut + railOut) / 2;
    var brackets = [];
    var railBolt = [];
    for (var sd in [1, -1])
        for (var bx in FOOT_BOLTS)
        {
            const yo = sd * (towerIn + PT);
            const br = bracket(context, id + ("br" ~ (sd > 0 ? "L" : "R") ~ round(bx * 10)), bx, yo, sd, railTop, holeY);
            named(context, br, "Intake Foot Bracket", "5712-27-OTB-06", "3/4 x 3/4 x 1/8 in 6061 angle, 1 in long, two #10 holes", AL);
            brackets = append(brackets, br);
            js = append(js, { "name" : "foot_side" ~ (sd > 0 ? "L" : "R") ~ round(bx * 10), "origin" : w(bx, yo + sd * ANGLE_T, railTop + BRACKET_Z),
                        "axis" : vector(0, -sd, 0), "head" : "button", "grip" : ANGLE_T + PT });
            js = append(js, { "name" : "foot_down" ~ (sd > 0 ? "L" : "R") ~ round(bx * 10), "origin" : w(bx, sd * holeY, railTop + ANGLE_T),
                        "axis" : vector(0, 0, -1), "head" : "button", "grip" : ANGLE_T + RAIL_H });
        }
    const fasS = Fasteners::cxFasteners(context, id + "fasS", js, concatenateArrays([[[towerL, "tower_L"], [towerR, "tower_R"], [m60.body, "x60"]],
                    mapArray(brackets, function(b) { return [b, "bracket"]; })]));

    // --- move: stowed, then swept down to intake past a bumper and deck stand-in, then the pose -----
    const beltClear = evDistance(context, { "side0" : belt.body, "side1" : qUnion(spacers) }).distance;
    const moving = qUnion([armL, armR, mp, tube, hubL, hubR, rollerShaft, pivotShaft, spL, spR, spPL, spPR, p30, p16, bearRoll, m44.body, qUnion(spacers), fasM.bodies, belt.body]);
    const statics = qUnion([towerL, towerR, bearPiv, m60.body, fasS.bodies, qUnion(brackets)]);
    const b = s.bumper;
    const yb = s.width / 2 + 4.25 * inch;
    fCuboid(context, id + "tmpB", { "corner1" : vector(b.x0, -yb, b.z0), "corner2" : vector(b.x1, yb, b.z1) });
    fCuboid(context, id + "tmpD", { "corner1" : vector(-s.frontX, -yb, s.deck - inch), "corner2" : vector(s.frontX, yb, s.deck) });
    const tmpB = qCreatedBy(id + "tmpB", EntityType.BODY);
    const tmpD = qCreatedBy(id + "tmpD", EntityType.BODY);
    opTransform(context, id + "toStow", { "bodies" : moving, "transform" : turnAbout(s.pivot, s.stowDeg) });
    var at = s.stowDeg;
    var bump = inf * inch;
    var bumpAt = at;
    var deckC = inf * inch;
    var hitStatic = 0;
    const steps = ceil(abs((s.stowDeg - s.intakeDeg) / degree) / 5);
    for (var i = 0; i <= steps; i += 1)
    {
        const a = s.stowDeg + (s.intakeDeg - s.stowDeg) * i / steps;
        if (i > 0)
            opTransform(context, id + ("sw" ~ i), { "bodies" : moving, "transform" : turnAbout(s.pivot, a - at) });
        at = a;
        const d = evDistance(context, { "side0" : moving, "side1" : tmpB }).distance;
        if (d < bump)
        {
            bump = d;
            bumpAt = a;
        }
        deckC = min(deckC, evDistance(context, { "side0" : qSubtraction(moving, qUnion([pivotShaft, spPL, spPR])), "side1" : tmpD }).distance);
        hitStatic += hard(context, qSubtraction(moving, qUnion([pivotShaft, spPL, spPR])), qSubtraction(statics, bearPiv));
    }
    opDeleteBodies(context, id + "tmpDel", { "entities" : qUnion([tmpB, tmpD]) });
    const a = pose == CxPose.INTAKE ? s.intakeDeg : s.stowDeg;
    if (abs(a - at) > 1e-9 * degree)
        opTransform(context, id + "toPose", { "bodies" : moving, "transform" : turnAbout(s.pivot, a - at) });

    // --- checks ------------------------------------------------------------------------------------
    const all = qUnion([moving, statics]);
    const bb = evBox3d(context, { "topology" : all, "tight" : true });
    const c = cxIntakeConn(s, a);
    // the connectors, measured: the pivot shaft's axis and the roller tube's at this pose against the spec
    const pb = evBox3d(context, { "topology" : pivotShaft, "tight" : true });
    const pivotOff = norm(vector((pb.minCorner[0] + pb.maxCorner[0]) / 2 - s.pivot[0], (pb.minCorner[2] + pb.maxCorner[2]) / 2 - s.pivot[2])) / inch;
    const tb = evBox3d(context, { "topology" : tube, "tight" : true });
    const rollerSpec = turnAbout(s.pivot, a) * (s.pivot + vector(s.reach, 0 * inch, 0 * inch));
    const rollerOff = norm(vector((tb.minCorner[0] + tb.maxCorner[0]) / 2 - rollerSpec[0], (tb.minCorner[2] + tb.maxCorner[2]) / 2 - rollerSpec[2])) / inch;
    const rollerI = turnAbout(s.pivot, s.intakeDeg) * (s.pivot + vector(s.reach, 0 * inch, 0 * inch));
    const rollerS = turnAbout(s.pivot, s.stowDeg) * (s.pivot + vector(s.reach, 0 * inch, 0 * inch));
    const stowOut = (rollerS[0] + s.rollerD / 2 - s.frontX) / inch;
    // inside the robot, between the arms: the hardware's reach inward (a 2-lane path is |y| < 5.91)
    const inner = evBox3d(context, { "topology" : qUnion([m44.body, m60.body]), "tight" : true });
    // mass
    const lbAl = lbOf(context, qUnion([armL, armR, mp, towerL, towerR, qUnion(brackets), qUnion(spacers), spL, spR, spPL, spPR, p30, p16, rollerShaft, pivotShaft]), RHO.al);
    const lbPlastic = lbOf(context, tube, RHO.pc) + lbOf(context, qUnion([hubL, hubR]), RHO.petg);
    const lbSteel = lbOf(context, qUnion([bearRoll, bearPiv, fasM.bodies, fasS.bodies]), RHO.steel);
    const lb = lbAl + lbPlastic + lbSteel + MOTOR_LB.X44 + MOTOR_LB.X60;
    const width = (tubeY0 - tubeY1);
    const nParts = size(evaluateQuery(context, all));

    var lines = ["arch intake pose:" ~ toString(pose) ~ " width_in:" ~ r4(width) ~ " reach_in:" ~ r4(R)
            ~ " pivot_in:" ~ r4(P[0]) ~ ",0," ~ r4(P[1]) ~ " travel_deg:" ~ r2(s.stowDeg / degree) ~ ".." ~ r2(s.intakeDeg / degree)
            ~ " roller_at_intake_in:" ~ r4(rollerI[0] / inch) ~ ",0," ~ r4(rollerI[2] / inch)
            ~ " beyond_frame_in:" ~ r4((rollerI[0] + s.rollerD / 2 - s.frontX) / inch)
            ~ " top_in:" ~ r4(bb.maxCorner[2] / inch) ~ " mass_lb:" ~ r2(lb) ~ " detail:yes"];
    lines = append(lines, "check intake bumper_clear_in:" ~ r4(bump / inch) ~ " at_deg:" ~ r2(bumpAt / degree) ~ (bump < 0.01 * inch ? " WARNING the arm or roller passes through the bumper" : " OK"));
    lines = append(lines, "check intake stow_beyond_frame_in:" ~ r4(stowOut) ~ (stowOut > 0 ? " WARNING stowed roller outside the frame perimeter" : " OK"));
    lines = append(lines, motorLine("intake", "roller", "X44", 1, s.rollerReduction, OD));
    lines = append(lines, motorLine("intake", "pivot", "X60", 1, s.pivotReduction, 0));
    lines = append(lines, "check intake_detail conn pivot_off_in:" ~ r4(pivotOff) ~ " roller_off_in:" ~ r4(rollerOff) ~ ((pivotOff < 0.001 && rollerOff < 0.001) ? " OK the connectors hold" : " WARNING the parts moved off the archetype's connectors"));
    lines = append(lines, "check intake_detail sweep deck_clear_in:" ~ r4(deckC / inch) ~ " moving_vs_static_clashes:" ~ hitStatic ~ (deckC < 0.01 * inch || hitStatic > 0 ? " WARNING" : " OK"));
    lines = append(lines, "check intake_detail hardware motors:" ~ ((m44.ok && m60.ok) ? "OK" : "NO_FIT") ~ " fasteners:" ~ (fasM.placed + fasS.placed)
            ~ " fastener_check:" ~ ((fasM.ok && fasS.ok) ? "PASS" : "FAIL") ~ " parts:" ~ nParts ~ " motors_inboard_to_y_in:" ~ r4(min(abs(inner.minCorner[1]), abs(inner.maxCorner[1])) / inch)
            ~ " mass_lb:" ~ r2(lb) ~ " (al " ~ r2(lbAl) ~ ", plastic " ~ r2(lbPlastic) ~ ", steel " ~ r2(lbSteel) ~ ", motors " ~ r2(MOTOR_LB.X44 + MOTOR_LB.X60) ~ ") spec_lb:" ~ r2(s.lb));
    lines = append(lines, "check intake_detail stack tube_in:" ~ r4(width) ~ " y:" ~ r4(tubeY1) ~ ".." ~ r4(tubeY0) ~ " end_play_in:" ~ r4(END_PLAY)
            ~ " belt_planes_y:" ~ r4(pulleyIn + W_PULLEY / 2) ~ "/" ~ r4(mpOut + PINION_SPACER + W_PULLEY / 2));
    lines = append(lines, "intake_detail gap pivot_drive: the X60 is placed and bolted; its 45:1 to the pivot shaft is not (no planetary or sprocket in the pins)");
    // the down bolt must clear the upright and the rail's edge by a #10 head's radius (0.19 in), on the leg
    const legEnd = towerIn + PT + ANGLE_LEG;
    const holeEdge = min(holeY - uprightOut, railOut - holeY);
    const onMax = abs(holeY - s.railY / inch) < 0.01;
    const feetOk = holeEdge >= 0.19 && holeY <= legEnd - 0.19;
    lines = append(lines, "check intake_detail feet brackets:" ~ size(brackets) ~ " rail_bolts:" ~ (2 * size(FOOT_BOLTS)) ~ " foot_x_in:" ~ r4(FOOT_BACK) ~ ".." ~ r4(FOOT_FRONT)
            ~ " rail_top_in:" ~ r4(railTop) ~ " upright_y_in:" ~ r4(towerIn + PT) ~ ".." ~ r4(uprightOut) ~ " leg_end_y_in:" ~ r4(legEnd)
            ~ " rail_hole_y_in:" ~ r4(holeY) ~ (onMax ? " (MAX line)" : " (drilled: MAX line " ~ r4(s.railY / inch) ~ ")") ~ " hole_edge_in:" ~ r4(holeEdge)
            ~ (feetOk ? " OK the towers bolt to the side rails (the corners are the MK5n's)" : " FAIL the rail bolt has no room between the upright and the rail's edge"));
    if (!onMax)
        lines = append(lines, "intake_detail gap rail_holes: drill 4 #10 holes in the side rails' tops at y +-" ~ r4(holeY) ~ ", x " ~ r4(FOOT_BOLTS[0]) ~ " and " ~ r4(FOOT_BOLTS[1]) ~ " (the frame feature doesn't drill them)");
    lines = append(lines, belt.line ~ " standoff_clear_in:" ~ r4(beltClear / inch) ~ (beltClear < 0.03 * inch ? " WARNING the belt runs on a belt-gap standoff" : ""));
    lines = append(lines, "intake_detail gap small: shaft collars, the 16T's SplineXS spacer");

    // parts with their masses, for the robot's mass and centre of mass
    const parts = [{ "q" : qUnion([moving, statics]), "lb" : lb }];
    return { "name" : "intake", "parts" : parts, "owner" : towerR, "conn" : c, "lines" : lines, "clear" : bump / inch, "stowOut" : stowOut };
}

// The detailed intake alone on a 26 x 26 concept frame, robot frame (for the assembly and FRCShaper).
annotation { "Feature Type Name" : "Cortex intake detail" }
export const cxIntakeDetailFeature = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        annotation { "Name" : "Pose", "Default" : CxPose.INTAKE }
        definition.pose is CxPose;
    }
    {
        const fs = cxFrameSpec(26 * inch, 26 * inch);
        cxFrame(context, id + "frame", fs);
        const r = cxIntakeDetail(context, id + "intake", cxIntakeSpec(fs), definition.pose);
        for (var l in r.lines)
            println("CX " ~ l);
    });

// Phase B part 1's concept with the detailed intake in place of the block (Phase B part 3).
annotation { "Feature Type Name" : "Concept: trench two-lane, detailed intake" }
export const conceptTrenchDetail = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        annotation { "Name" : "Pose", "Default" : CxPose.SCORE }
        definition.pose is CxPose;
    }
    {
        const standX = -4.8 * meter;
        const standY = 3.2 * meter;
        const hub = vector(-3.6449, 0) * meter;
        cxConceptBuild(context, id, mergeMaps(cxConceptDefaults(), {
                        "pose" : definition.pose, "standX" : standX, "standY" : standY,
                        "heading" : atan2(hub[1] - standY, hub[0] - standX),
                        "lanes" : 2, "axleZ" : 15 * inch, "hood" : 55 * degree, "speed" : 7.6,
                        "intakeBuild" : function(context is Context, id is Id, s is map, pose is CxPose) returns map
                            {
                                return cxIntakeDetail(context, id, s, pose);
                            } }), "trench two-lane, detailed intake");
    });
