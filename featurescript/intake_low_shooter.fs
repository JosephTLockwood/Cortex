FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");
// the shared fastener placer (Feature Studio "Fasteners" in AI Design, featurescript/fasteners.fs)
Fasteners::import(path : "f868de46b83ab77a397b980f", version : "f5fa91bcf229c7021ef549c5");
// the shared motor placer (Feature Studio "Motors" in AI Design, featurescript/motors.fs)
Motors::import(path : "3b7220cbcd13f31015e2ac67", version : "71876f39d43f811e904aa2c1");

// low_shooter's intake (Onshape, COTS-first; 2026-12-03). The custom parts only: everything else
// (bearings, hex shaft, pulleys, belt) is FRCDesign COTS placed by FRCShaper on these parts' holes,
// except the roller tube (2 in polycarbonate, cut to length). The static hardware is placed here: the
// X44 (motors.fs: it finds the turn that puts a face hole behind every bolt), the belt-gap spacers (WCP-0204), and every fastener of our
// #10 holes in the belt gap and the X44 face (fasteners.fs, from fastener_test.fs). Use it
// in the Part Studio that holds the raised-front frame
// (frame_26x26.fs, Front "Raised"): the checks read the frame's bodies there.
//
// Frame coordinates, inches: x forward, y left, z up from the rail bottoms; the floor is
// z -1.75 (rail bottoms 1.75 in up), so the old Axon layout's "h" is z + 1.75.
// - Roller (2 in OD) at x 10.75, z 1.0 (old Axon front_intake: h 2.75, so the NOTE hand-off to the
//   feed shooter head is unchanged). WCP 1/2 in hex flanged bearings in two 1/4 in side plates,
//   inboard faces at |y| 6.375 (the modules start at 6.75).
// - Drive: Kraken X44, 16T SplineXS (WCP-1802) : 30T 1/2 in hex (WCP-0565), HTD 9 mm, 50T belt
//   (WCP-0615), 1.875:1, centre 2.621 in (cortex.calc), the X44 20 deg back from straight above the
//   roller. The belt runs in a 1 in gap between the left side plate and a motor plate (1/4 in,
//   y 5.125..5.375) on three standoffs; the X44's face on the motor plate's inboard face, its
//   body inboard over the roller, its shaft through the plate into the gap.
// - Each side plate hangs from Front_Beam's back face on a 1-1/2 x 1 x 1/8 in angle, 2 in long:
//   leg A on the beam (2 bolts in its MAX holes at |y| 6.0 and 5.5), leg B on the plate's
//   inboard face (2 bolts). The two side plates are one part (the same plate turned over).
// Checks print as "CX intake ..." in FeatureScript notices.

const PT = 0.25;               // plate thickness, in
const SIDE_IN = 6.375;         // |y| of each side plate's inboard face
const ROLLER = [10.75, 1.0];   // (x, z) of the roller axis
const BEARING_D = 1.125;
const HOLE10 = 0.201;          // #10 clearance
const BELT_C = 2.6207;         // 50T HTD on 16T:30T (cortex.calc belt_for)
const TILT = 20;               // deg back from straight above the roller
const MOTOR = [ROLLER[0] - BELT_C * sin(TILT * degree), ROLLER[1] + BELT_C * cos(TILT * degree)];
const PILOT_D = 0.77;          // X44 pilot 0.75 in + clearance
const SHAFT_CLEAR_D = 0.75;    // the X44 shaft's tip passes into the left side plate
const BOLT_R = 1.375 / 2;      // X44 face bolt circle
const MP_Y = 5.375;            // motor plate's outboard face (its inboard face at 5.125)
// side plate: lead-in chamfer at the front-bottom corner for the NOTE's edge
const SIDE_OUTLINE = [[11.95, 0.75], [11.95, 4.5], [8.25, 4.5], [8.25, 1.85], [10.0, 0.25], [11.45, 0.25]];
const MOTOR_OUTLINE = [[8.25, 2.25], [10.95, 2.25], [10.95, 4.5], [8.25, 4.5]];
// standoffs between the left side plate and the motor plate (1 in, #10). A bolt head or nut on the
// motor plate's inboard face must clear the X44 housing (r 1.03 in at its face, from WCP-0941's
// STEP) by a nut's corner (0.22 in); a standoff closer in gets a flush flat head (countersunk).
const STANDOFFS = [[8.55, 4.2], [10.6, 4.2], [8.6, 2.65]];
const COUNTERSUNK = [false, true, false];
const X44_R = 1.03;
const SPACER_OD = 0.375;        // WCP-0204
const SPACER_ID = 0.196;
const MK5N_Y = 6.75;           // the modules start at |y| 6.75 (information: they're not in this Part Studio)
const NUT_R = 0.22;
const CSK_D = 0.421;           // #10 82 deg flat head seat: FRCDesignLib's head is 0.411 in (0.40 clashed; fastener_test.fs)
// the X44's face has 11 #10-32 holes 30 deg apart, none on its local +x: "MC X44 face" turns its x
// 30 deg about the motor axis so the bolts at 0/90/180/270 deg all land in holes (fastener_test.fs)
const X44_TURN = 30;
const ANGLE_HOLES_B = [[11.5, 3.0], [11.5, 4.0]];   // (x, z) on the side plate
const BEAM_BACK = 12.0;
const BEAM_Z = [2.5, 4.5];
const LEG_A = 1.5;
const LEG_B = 1.0;
const ANG_T = 0.125;
const LEG_A_HOLES = [0.375, 0.875];  // in from the corner, along y (beam holes at 6.0 and 5.5)
const FLOOR = -1.75;
// roller: 2 in OD x 1/16 in wall polycarbonate tube (WCP stock, cut to length) on the 1/2 in hex
// shaft. Shaft stack between the bearings' inboard faces (|y| 6.375): a 1/4 in hex spacer against
// the left bearing, the 30T (9/16 in wide, y 5.5625..6.125, in line with the 16T that sits on its
// 3/16 in of 8 mm spacers off the motor plate, y 5.375), the tube, a 1/8 in hex spacer against the
// right bearing; 1/32 in end play shared at the tube's two ends. (Flush against the left bearing the
// 30T sat ~1/4 in outboard of the 16T: the belt ran off its teeth onto the tube, 2026-12-04.)
const TUBE_OD = 2.0;
const TUBE_WALL = 0.0625;
const PULLEY_SPACER = 0.25;    // 1/2 in hex spacer between the left bearing and the 30T
const PULLEY_IN = SIDE_IN - PULLEY_SPACER - 0.5625;   // 30T's inboard face (5.5625)
const END_SPACER = 0.125;      // 1/2 in hex spacer at the right bearing
const END_PLAY = 1 / 32;
const TUBE_Y = [PULLEY_IN - END_PLAY / 2, -SIDE_IN + END_SPACER + END_PLAY / 2];
// hub inserts: modelled here. FRCDesign's library (FRCShaper part search "hex insert", 2026-12-04)
// has only hex stub ends (AM, VEX "Tube Roller Insert", 0.515 in body), none for a 2 in tube.
const HUBS = true;
const HUB_LEN = 0.5;
const HEX_AF = 0.503;          // 1/2 in hex bore, slip fit
// WCP stock lengths (wcproducts.com, read 2026-12-04; product pages and the store's product list):
// 1/2 in hex: "1/2 in Hex ID x 3/4 in OD Plastic Spacer" WCP-0786..0792 (wcp-0786 page);
// SplineXS: "5/8 in OD x 8mm SplineXS ID Spacer" WCP-1403/1404/1405 (wcp-1405 page);
// #10 round: ".196 in ID x 3/8 in OD Aluminum Spacers" (aluminum-spacers page);
// #10-32 threaded standoffs: 3/8 hex 2..8 in, 1/2 OD 2-1/2..4-1/2 in (aluminum-standoffs page):
// none under 2 in, so the 1 in belt gap takes a round spacer (WCP-0204) on a through bolt + Nylock.
const STOCK_HEX = [1 / 32, 1 / 16, 0.125, 0.25, 0.5, 1.0, 2.0];
const STOCK_SPLINE = [1 / 16, 0.125, 0.25];
const STOCK_ROUND10 = [0.125, 0.25, 0.375, 0.4375, 0.5, 0.625, 0.75, 1.0, 1.125, 1.25, 1.375, 1.5, 1.75, 1.875, 2.0, 2.25, 2.5, 2.75, 3.0];
const STOCK_STANDOFF10 = [2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 6.0, 7.0, 8.0];
const END_PLAY_MAX = 1 / 32;
// pulley widths along the shaft (WCP 9 mm HTD): checked against what FRCShaper inserts
const W_30T = 0.5625;
const W_16T = 0.5625;
const PINION_SPACER = 0.1875;  // 8 mm SplineXS spacers between the motor plate and the 16T

function p2(v is array) returns Vector
{
return vector(v[0] * inch, v[1] * inch);
}

function w(x is number, y is number, z is number) returns Vector
{
return vector(x * inch, y * inch, z * inch);
}

// A plate in the x-z plane: outline and holes in (x, z), outer face at y = yOuter, thickness
// towards -y.
function plateXZ(context is Context, id is Id, name is string, yOuter is number, outline is array, holes is array) returns Query
{
const pl = plane(w(0, yOuter, 0), vector(0, -1, 0), vector(1, 0, 0));
const sk = newSketchOnPlane(context, id + "sk", { "sketchPlane" : pl });
var pts = [];
for (var v in outline)
pts = append(pts, p2(v));
pts = append(pts, p2(outline[0]));
skPolyline(sk, "outline", { "points" : pts });
for (var i = 0; i < size(holes); i += 1)
skCircle(sk, "hole" ~ i, { "center" : p2(holes[i][0]), "radius" : holes[i][1] * inch / 2 });
skSolve(sk);
opExtrude(context, id + "ex", { "entities" : qSketchRegion(id + "sk", true), "direction" : vector(0, -1, 0), "endBound" : BoundingType.BLIND, "endDepth" : PT * inch });
opDeleteBodies(context, id + "del", { "entities" : qCreatedBy(id + "sk") });
const body = qCreatedBy(id + "ex", EntityType.BODY);
setProperty(context, { "entities" : body, "propertyType" : PropertyType.NAME, "value" : name });
return body;
}

// The angle on the beam's back face; s = +1 left (leg A runs to -y from its corner), -1 right.
function beamAngle(context is Context, id is Id, name is string, s is number) returns Query
{
const yc = s * SIDE_IN;
fCuboid(context, id + "a", { "corner1" : w(BEAM_BACK - ANG_T, yc, BEAM_Z[0]), "corner2" : w(BEAM_BACK, yc - s * LEG_A, BEAM_Z[1]) });
fCuboid(context, id + "b", { "corner1" : w(BEAM_BACK - LEG_B, yc, BEAM_Z[0]), "corner2" : w(BEAM_BACK, yc - s * ANG_T, BEAM_Z[1]) });
opBoolean(context, id + "u", { "tools" : qUnion([qCreatedBy(id + "a", EntityType.BODY), qCreatedBy(id + "b", EntityType.BODY)]), "operationType" : BooleanOperationType.UNION });
var tools = [];
for (var i = 0; i < size(LEG_A_HOLES); i += 1)
{
const y = yc - s * LEG_A_HOLES[i];
fCylinder(context, id + ("ha" ~ i), { "topCenter" : w(BEAM_BACK + 0.1, y, (BEAM_Z[0] + BEAM_Z[1]) / 2), "bottomCenter" : w(BEAM_BACK - ANG_T - 0.1, y, (BEAM_Z[0] + BEAM_Z[1]) / 2), "radius" : HOLE10 * inch / 2 });
tools = append(tools, qCreatedBy(id + ("ha" ~ i), EntityType.BODY));
}
for (var i = 0; i < size(ANGLE_HOLES_B); i += 1)
{
const h = ANGLE_HOLES_B[i];
fCylinder(context, id + ("hb" ~ i), { "topCenter" : w(h[0], yc + s * 0.1, h[1]), "bottomCenter" : w(h[0], yc - s * (ANG_T + 0.1), h[1]), "radius" : HOLE10 * inch / 2 });
tools = append(tools, qCreatedBy(id + ("hb" ~ i), EntityType.BODY));
}
const body = qUnion([qCreatedBy(id + "a", EntityType.BODY), qCreatedBy(id + "b", EntityType.BODY)]);
opBoolean(context, id + "holes", { "tools" : qUnion(tools), "targets" : body, "operationType" : BooleanOperationType.SUBTRACTION });
setProperty(context, { "entities" : body, "propertyType" : PropertyType.NAME, "value" : name });
return body;
}

// a tube along y on the roller axis, y0 > y1
function tubeY(context is Context, id is Id, y0 is number, y1 is number, od is number, id_ is number) returns Query
{
const a = w(ROLLER[0], y0, ROLLER[1]);
const b = w(ROLLER[0], y1, ROLLER[1]);
fCylinder(context, id + "o", { "topCenter" : a, "bottomCenter" : b, "radius" : od / 2 * inch });
fCylinder(context, id + "i", { "topCenter" : a + w(0, 0.1, 0), "bottomCenter" : b - w(0, 0.1, 0), "radius" : id_ / 2 * inch });
opBoolean(context, id + "cut", { "tools" : qCreatedBy(id + "i", EntityType.BODY), "targets" : qCreatedBy(id + "o", EntityType.BODY), "operationType" : BooleanOperationType.SUBTRACTION });
return qCreatedBy(id + "o", EntityType.BODY);
}

// a hub insert: a disc in the tube's bore with a 1/2 in hex hole, from y0 towards -y
function hubInsert(context is Context, id is Id, y0 is number) returns Query
{
fCylinder(context, id + "d", { "topCenter" : w(ROLLER[0], y0, ROLLER[1]), "bottomCenter" : w(ROLLER[0], y0 - HUB_LEN, ROLLER[1]), "radius" : (TUBE_OD / 2 - TUBE_WALL) * inch });
const pl = plane(w(ROLLER[0], y0 + 0.05, ROLLER[1]), vector(0, -1, 0), vector(1, 0, 0));
const sk = newSketchOnPlane(context, id + "sk", { "sketchPlane" : pl });
var pts = [];
const r = HEX_AF / 2 / cos(30 * degree);
for (var k = 0; k <= 6; k += 1)
pts = append(pts, vector(r * cos(k * 60 * degree), r * sin(k * 60 * degree)) * inch);
skPolyline(sk, "hex", { "points" : pts });
skSolve(sk);
opExtrude(context, id + "hx", { "entities" : qSketchRegion(id + "sk"), "direction" : vector(0, -1, 0), "endBound" : BoundingType.BLIND, "endDepth" : (HUB_LEN + 0.1) * inch });
opBoolean(context, id + "cut", { "tools" : qCreatedBy(id + "hx", EntityType.BODY), "targets" : qCreatedBy(id + "d", EntityType.BODY), "operationType" : BooleanOperationType.SUBTRACTION });
opDeleteBodies(context, id + "del", { "entities" : qCreatedBy(id + "sk") });
return qCreatedBy(id + "d", EntityType.BODY);
}

// how many of `bodies` have a cylindrical face on the line through p along axis
function coaxial(context is Context, bodies is array, p is Vector, axis is Vector) returns number
{
var n = 0;
for (var b in bodies)
{
for (var f in evaluateQuery(context, qGeometry(qOwnedByBody(b, EntityType.FACE), GeometryType.CYLINDER)))
{
const cs = evSurfaceDefinition(context, { "face" : f }).coordSystem;
if (abs(abs(dot(cs.zAxis, axis)) - 1) > 1e-6)
continue;
const v = p - cs.origin;
if (norm(v - dot(v, cs.zAxis) * cs.zAxis) < 0.001 * inch)
{
n += 1;
break;
}
}
}
return n;
}

// Front_Beam: the body whose back wall holds a point between its holes (getProperty can't be
// read while a feature regenerates)
function frontBeam(context is Context) returns Query
{
const q = qContainsPoint(qAllModifiableSolidBodies(), w(BEAM_BACK + 0.03, 0.25, 3.0));
if (size(evaluateQuery(context, q)) != 1)
throw regenError("no Front_Beam: use this feature after the raised frame (frame_26x26, Front Raised)");
return q;
}

// Fewest stock pieces that fill `gap` (in) with 0..END_PLAY_MAX of end play, in 1/64 in steps
// (as test_bench.fs). Text: "0.25" or "0.125+0.0313 play 0.0156", or NO-STOCK-FIT.
function fillGap(gap is number, stock is array) returns string
{
const n = floor(gap * 64 + 1e-6);
const big = 1000;
var best = makeArray(n + 1, big);
var prev = makeArray(n + 1, -1);
best[0] = 0;
for (var t = 1; t <= n; t += 1)
for (var j = 0; j < size(stock); j += 1)
{
const u = round(stock[j] * 64);
if (u <= t && best[t - u] + 1 < best[t])
{
best[t] = best[t - u] + 1;
prev[t] = j;
}
}
for (var t = n; t >= 0 && (gap - t / 64) <= END_PLAY_MAX + 1e-9; t -= 1)
if (best[t] < big)
{
var s = "";
var c = t;
while (c > 0)
{
s = s ~ (s == "" ? "" : "+") ~ toString(roundToPrecision(stock[prev[c]], 4));
c -= round(stock[prev[c]] * 64);
}
return (s == "" ? "none" : s) ~ " play " ~ toString(roundToPrecision(gap - t / 64, 4));
}
return "NO-STOCK-FIT(" ~ toString(roundToPrecision(gap, 4)) ~ ")";
}

annotation { "Feature Type Name" : "Cortex intake low_shooter" }
export const cxIntakeLowShooter = defineFeature(function(context is Context, id is Id, definition is map)
precondition
{
}
{
const before = evaluateQuery(context, qAllModifiableSolidBodies());
var sideHoles = [[ROLLER, BEARING_D], [MOTOR, SHAFT_CLEAR_D]];
for (var h in concatenateArrays([ANGLE_HOLES_B, STANDOFFS]))
sideHoles = append(sideHoles, [h, HOLE10]);
var motorHoles = [[MOTOR, PILOT_D]];
for (var h in STANDOFFS)
motorHoles = append(motorHoles, [h, HOLE10]);
for (var a in [0, 90, 180, 270])
motorHoles = append(motorHoles, [[MOTOR[0] + BOLT_R * cos(a * degree), MOTOR[1] + BOLT_R * sin(a * degree)], HOLE10]);

const sideL = plateXZ(context, id + "sideL", "Intake Side Plate L", SIDE_IN + PT, SIDE_OUTLINE, sideHoles);
const sideR = plateXZ(context, id + "sideR", "Intake Side Plate R", -SIDE_IN, SIDE_OUTLINE, sideHoles);
const motorPlate = plateXZ(context, id + "motor", "Intake Motor Plate", MP_Y, MOTOR_OUTLINE, motorHoles);
// countersinks on the motor plate's inboard face (y = MP_Y - PT), for flat heads under the X44
const yIn = MP_Y - PT;
const cskDepth = (CSK_D - HOLE10) / 2 / tan(41 * degree);
var x44Clear = 1e9;
for (var i = 0; i < size(STANDOFFS); i += 1)
{
const s = STANDOFFS[i];
if (COUNTERSUNK[i])
{
fCone(context, id + ("csk" ~ i), { "topCenter" : w(s[0], yIn - 0.02, s[1]), "bottomCenter" : w(s[0], yIn + cskDepth, s[1]),
"topRadius" : (CSK_D / 2 + 0.02 * tan(41 * degree)) * inch, "bottomRadius" : HOLE10 / 2 * inch });
opBoolean(context, id + ("cskCut" ~ i), { "tools" : qCreatedBy(id + ("csk" ~ i), EntityType.BODY), "targets" : motorPlate, "operationType" : BooleanOperationType.SUBTRACTION });
}
else
x44Clear = min(x44Clear, sqrt((s[0] - MOTOR[0]) ^ 2 + (s[1] - MOTOR[1]) ^ 2) - X44_R - NUT_R);
}
const angL = beamAngle(context, id + "angL", "Intake Angle L", 1);
const angR = beamAngle(context, id + "angR", "Intake Angle R", -1);
const mine = qUnion([sideL, sideR, motorPlate, angL, angR]);
// named mate connectors for COTS, picked from the tree (stable when outlines change; no 3D picks):
// z along the axis, pointing inboard (away from the plate), on the plate's inboard face
const MCS = [[sideL, "MC Roller L", ROLLER, SIDE_IN, -1], [sideR, "MC Roller R", ROLLER, -SIDE_IN, 1],
        [sideL, "MC Motor shaft L", MOTOR, SIDE_IN, -1], [motorPlate, "MC X44 face", MOTOR, MP_Y - PT, -1],
        [motorPlate, "MC Belt gap", MOTOR, MP_Y, 1],
        // standoff seats in the belt gap: a 1 in spacer fastened here with no offset
        [motorPlate, "MC Standoff 1", STANDOFFS[0], MP_Y, 1], [motorPlate, "MC Standoff 2", STANDOFFS[1], MP_Y, 1],
        [motorPlate, "MC Standoff 3", STANDOFFS[2], MP_Y, 1]];
for (var i = 0; i < size(MCS); i += 1)
{
const m = MCS[i];
const xa = m[1] == "MC X44 face" ? X44_TURN * degree : 0 * degree;
opMateConnector(context, id + ("mc" ~ i), { "owner" : m[0],
"coordSystem" : coordSystem(w(m[2][0], m[3], m[2][1]), vector(cos(xa), 0, sin(xa)), vector(0, m[4], 0)) });
setProperty(context, { "entities" : qCreatedBy(id + ("mc" ~ i), EntityType.BODY), "propertyType" : PropertyType.NAME, "value" : m[1] });
}
// the roller tube (and hub inserts when the library has none); "MC Roller tube" sits where
// "MC Roller L" does, so Fastened with no offset puts the tube in place
const tube = tubeY(context, id + "tube", TUBE_Y[0], TUBE_Y[1], TUBE_OD, TUBE_OD - 2 * TUBE_WALL);
setProperty(context, { "entities" : tube, "propertyType" : PropertyType.NAME, "value" : "Intake Roller Tube" });
setProperty(context, { "entities" : tube, "propertyType" : PropertyType.MATERIAL, "value" : material("Polycarbonate", 1.20 * gram / centimeter ^ 3) });
setProperty(context, { "entities" : tube, "propertyType" : PropertyType.PART_NUMBER, "value" : "5712-27-INT-04" });
setProperty(context, { "entities" : tube, "propertyType" : PropertyType.DESCRIPTION, "value" : "2 in OD x 1/16 in wall polycarbonate tube (WCP stock), cut to " ~ toString(roundToPrecision(TUBE_Y[0] - TUBE_Y[1], 3)) ~ " in" });
opMateConnector(context, id + "mcTube", { "owner" : tube, "coordSystem" : coordSystem(w(ROLLER[0], SIDE_IN, ROLLER[1]), vector(1, 0, 0), vector(0, -1, 0)) });
setProperty(context, { "entities" : qCreatedBy(id + "mcTube", EntityType.BODY), "propertyType" : PropertyType.NAME, "value" : "MC Roller tube" });
var roller = [tube];
if (HUBS)
{
// [outboard face y, inboard sign, side]: a named connector on each hub's outboard face and one on
// the tube's end there, both z inboard, so Fastened with no offset seats the hub flush
for (var e in [[TUBE_Y[0], -1, "L"], [TUBE_Y[1], 1, "R"]])
{
const hub = hubInsert(context, id + ("hub" ~ e[2]), e[1] < 0 ? e[0] : e[0] + HUB_LEN);
for (var o in [[hub, "MC Hub ", "mcHub"], [tube, "MC Tube end ", "mcEnd"]])
{
const mid = id + (o[2] ~ e[2]);
opMateConnector(context, mid, { "owner" : o[0], "coordSystem" : coordSystem(w(ROLLER[0], e[0], ROLLER[1]), vector(1, 0, 0), vector(0, e[1], 0)) });
setProperty(context, { "entities" : qCreatedBy(mid, EntityType.BODY), "propertyType" : PropertyType.NAME, "value" : o[1] ~ e[2] });
}
const sideTag = e[2];
setProperty(context, { "entities" : hub, "propertyType" : PropertyType.NAME, "value" : "Intake Roller Hub " ~ sideTag });
setProperty(context, { "entities" : hub, "propertyType" : PropertyType.MATERIAL, "value" : material("PETG", 1.27 * gram / centimeter ^ 3) });
setProperty(context, { "entities" : hub, "propertyType" : PropertyType.PART_NUMBER, "value" : "5712-27-INT-05" });
setProperty(context, { "entities" : hub, "propertyType" : PropertyType.DESCRIPTION, "value" : "1/2 in hex hub insert for the 2 in OD tube, 3D printed PETG, pressed in flush" });
roller = append(roller, hub);
}
}

// conventions: material, part number <team>-<season>-<subsystem>-<nn>, description (stock, process)
const AL6061 = material("Aluminum 6061-T6", 2.70 * gram / centimeter ^ 3);
const PROPS = [[sideL, "5712-27-INT-01", "1/4 in 6061 plate, waterjet"], [sideR, "5712-27-INT-01", "1/4 in 6061 plate, waterjet (same part as L, turned over)"],
        [motorPlate, "5712-27-INT-02", "1/4 in 6061 plate, waterjet; one countersink"], [angL, "5712-27-INT-03", "1-1/2 x 1 x 1/8 in 6061 angle, 2 in, drilled"],
        [angR, "5712-27-INT-03", "1-1/2 x 1 x 1/8 in 6061 angle, 2 in, drilled (same part as L)"]];
for (var p in PROPS)
{
setProperty(context, { "entities" : p[0], "propertyType" : PropertyType.MATERIAL, "value" : AL6061 });
setProperty(context, { "entities" : p[0], "propertyType" : PropertyType.PART_NUMBER, "value" : p[1] });
setProperty(context, { "entities" : p[0], "propertyType" : PropertyType.DESCRIPTION, "value" : p[2] });
}

// the X44 on the motor plate's inboard face, shaft through it (+y), turned by the placer so its face
// holes (11, 30 deg apart, none on its local +x) meet our 0/90/180/270 deg bolts; and the belt-gap
// spacers: .196 in ID x 3/8 in OD x 1 in aluminum (WCP-0204)
var motorBolts = [];
for (var a in [0, 90, 180, 270])
motorBolts = append(motorBolts, w(MOTOR[0] + BOLT_R * cos(a * degree), yIn, MOTOR[1] + BOLT_R * sin(a * degree)));
const mot = Motors::cxMotor(context, id + "x44", { "name" : "intake", "kind" : "X44", "origin" : w(MOTOR[0], yIn, MOTOR[1]), "axis" : vector(0, 1, 0), "bolts" : motorBolts });
const x44 = mot.body;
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
setProperty(context, { "entities" : sp, "propertyType" : PropertyType.MATERIAL, "value" : AL6061 });
spacers = append(spacers, sp);
}
// the joints: standoffs through side plate L, spacer and motor plate with a Nylock (button head on the
// side plate's outboard face; the countersunk one a flat head flush on the motor plate's inboard face,
// under the X44), and the X44's face bolts from the belt gap into its tapped holes
const grip = PT + (SIDE_IN - MP_Y) + PT;
var joints = [];
for (var i = 0; i < size(STANDOFFS); i += 1)
{
const s = STANDOFFS[i];
joints = append(joints, COUNTERSUNK[i]
        ? { "name" : "standoff" ~ (i + 1), "origin" : w(s[0], yIn, s[1]), "axis" : vector(0, 1, 0), "head" : "flat", "grip" : grip }
        : { "name" : "standoff" ~ (i + 1), "origin" : w(s[0], SIDE_IN + PT, s[1]), "axis" : vector(0, -1, 0), "head" : "button", "grip" : grip });
}
for (var a in [0, 90, 180, 270])
joints = append(joints, { "name" : "x44_" ~ a, "origin" : w(MOTOR[0] + BOLT_R * cos(a * degree), MP_Y, MOTOR[1] + BOLT_R * sin(a * degree)),
            "axis" : vector(0, -1, 0), "head" : "button", "grip" : PT, "tapped" : x44, "tappedLabel" : "x44" });
var ftargets = [[sideL, "side_plate_L"], [motorPlate, "motor_plate"], [x44, "x44"], [qUnion(before), "frame"]];
for (var i = 0; i < size(spacers); i += 1)
ftargets = append(ftargets, [spacers[i], "spacer" ~ (i + 1)]);
const fas = Fasteners::cxFasteners(context, id + "fas", joints, ftargets);
// the hardware against the frame and the plates, and how far out it reaches: the MK5n start at |y| 6.75
const hw = qUnion([x44, qUnion(spacers)]);
var hwClash = [];
for (var t in [[qUnion(before), "frame"], [sideL, "side_plate_L"], [sideR, "side_plate_R"], [angL, "angle_L"], [angR, "angle_R"]])
for (var c in evCollision(context, { "tools" : hw, "targets" : t[0] }))
if (!match(toString(c["type"]), "ABUT.*").hasMatch)
hwClash = append(hwClash, t[1]);
const hb = evBox3d(context, { "topology" : qUnion([hw, fas.bodies]), "tight" : true });
const reach = max(hb.maxCorner[1], -hb.minCorner[1]) / inch;
println("CX intake hardware motor_fit=" ~ (mot.ok ? "OK" : "NO_FIT") ~ " spacers=" ~ toString(size(spacers)) ~ " fasteners=" ~ toString(size(evaluateQuery(context, fas.bodies)))
        ~ " fastener_check=" ~ (fas.ok ? "PASS" : "FAIL") ~ " hw_clash=" ~ toString(hwClash)
        ~ " reach_y_in=" ~ toString(roundToPrecision(reach, 4)) ~ (reach > MK5N_Y ? " OVER_MK5N(" ~ toString(MK5N_Y) ~ ")" : " clear_of_MK5N"));

// checks
const beam = frontBeam(context);
var lines = [];
for (var s in [1, -1])
{
const ang = s > 0 ? angL : angR;
const side = s > 0 ? sideL : sideR;
for (var a in LEG_A_HOLES)
lines = append(lines, [[ang, beam], w(BEAM_BACK, s * (SIDE_IN - a), (BEAM_Z[0] + BEAM_Z[1]) / 2), vector(1, 0, 0)]);
for (var h in ANGLE_HOLES_B)
lines = append(lines, [[ang, side], w(h[0], 0, h[1]), vector(0, 1, 0)]);
}
for (var h in STANDOFFS)
lines = append(lines, [[sideL, motorPlate], w(h[0], 0, h[1]), vector(0, 1, 0)]);
lines = append(lines, [[sideL, sideR], w(ROLLER[0], 0, ROLLER[1]), vector(0, 1, 0)]);
lines = append(lines, [[sideL, motorPlate], w(MOTOR[0], 0, MOTOR[1]), vector(0, 1, 0)]);
var ok = 0;
for (var l in lines)
{
if (coaxial(context, l[0], l[1], l[2]) == size(l[0]))
ok += 1;
}
// clashes with the frame and among the parts (abutting faces are fine)
var clashes = 0;
const frame = qUnion(before);
for (var c in evCollision(context, { "tools" : mine, "targets" : frame }))
{
if (!match(toString(c["type"]), "ABUT.*").hasMatch)
clashes += 1;
}
const parts = evaluateQuery(context, mine);
for (var i = 0; i < size(parts); i += 1)
{
for (var c in evCollision(context, { "tools" : parts[i], "targets" : qSubtraction(mine, parts[i]) }))
{
if (!match(toString(c["type"]), "ABUT.*").hasMatch)
clashes += 1;
}
}
// the roller against the frame and the plates (it runs between the side plates)
var rollerClashes = 0;
for (var c in evCollision(context, { "tools" : qUnion(roller), "targets" : qUnion([frame, mine]) }))
{
if (!match(toString(c["type"]), "ABUT.*").hasMatch)
rollerClashes += 1;
}
const tb = evBox3d(context, { "topology" : tube, "tight" : true });
const squeeze = (FLOOR + 2) - tb.minCorner[2] / inch;
// a centred NOTE (14 in OD, 10 in ID, 2 in thick) on the floor, slid in from the front under
// the static parts (not the roller or its pulley: they press it 0.25 in by design)
const ringPlane = plane(w(0, 0, 0), vector(0, -1, 0), vector(1, 0, 0));
const rsk = newSketchOnPlane(context, id + "ringSk", { "sketchPlane" : ringPlane });
skCircle(rsk, "tube", { "center" : vector(6 * inch, (FLOOR + 1) * inch), "radius" : 1 * inch });
skSolve(rsk);
opRevolve(context, id + "ring", { "entities" : qSketchRegion(id + "ringSk"), "axis" : line(w(0, 0, 0), vector(0, 0, 1)), "angleForward" : 360 * degree });
const ring = qCreatedBy(id + "ring", EntityType.BODY);
const statics = qUnion([frame, mine]);
var minClear = 1e9 * inch;
var minAt = 0;
opTransform(context, id + "ringStart", { "bodies" : ring, "transform" : transform(w(20, 0, 0)) });
for (var x = 20; x >= 3; x -= 0.5)
{
const d = evDistance(context, { "side0" : ring, "side1" : statics }).distance;
if (d < minClear)
{
minClear = d;
minAt = x;
}
opTransform(context, id + ("ringStep" ~ (x * 2)), { "bodies" : ring, "transform" : transform(w(-0.5, 0, 0)) });
}
opDeleteBodies(context, id + "ringDel", { "entities" : qUnion([ring, qCreatedBy(id + "ringSk")]) });

const vol = evVolume(context, { "entities" : mine });
const bb = evBox3d(context, { "topology" : mine, "tight" : true });
println("CX intake parts=" ~ toString(size(parts)) ~ " volume_in3=" ~ toString(roundToPrecision(vol / (inch ^ 3), 4))
        ~ " box_in=x" ~ toString(roundToPrecision(bb.minCorner[0] / inch, 3)) ~ ".." ~ toString(roundToPrecision(bb.maxCorner[0] / inch, 3))
        ~ " y" ~ toString(roundToPrecision(bb.minCorner[1] / inch, 3)) ~ ".." ~ toString(roundToPrecision(bb.maxCorner[1] / inch, 3))
        ~ " z" ~ toString(roundToPrecision(bb.minCorner[2] / inch, 3)) ~ ".." ~ toString(roundToPrecision(bb.maxCorner[2] / inch, 3))
        ~ " motor_xz_in=" ~ toString(roundToPrecision(MOTOR[0], 3)) ~ "," ~ toString(roundToPrecision(MOTOR[1], 3))
        ~ " bolt_lines=" ~ toString(ok) ~ "/" ~ toString(size(lines)) ~ " clashes=" ~ toString(clashes)
        ~ " note_clear_in=" ~ toString(roundToPrecision(minClear / inch, 3)) ~ " at_x=" ~ toString(minAt)
        ~ " x44_nut_clear_in=" ~ toString(roundToPrecision(x44Clear, 3)) ~ (x44Clear < 0 ? " X44_CLASH" : "")
        ~ " x44_turn_deg=" ~ toString(X44_TURN) ~ " csk_d_in=" ~ toString(CSK_D)
        ~ " roller=tube od_in=" ~ toString(roundToPrecision((tb.maxCorner[2] - tb.minCorner[2]) / inch, 3))
        ~ " len_in=" ~ toString(roundToPrecision((tb.maxCorner[1] - tb.minCorner[1]) / inch, 4))
        ~ " y_in=" ~ toString(roundToPrecision(tb.minCorner[1] / inch, 4)) ~ ".." ~ toString(roundToPrecision(tb.maxCorner[1] / inch, 4))
        ~ " hubs=" ~ toString(size(roller) - 1) ~ " roller_clashes=" ~ toString(rollerClashes)
        ~ " note_squeeze_in=" ~ toString(roundToPrecision(squeeze, 3)));
// stack gaps from WCP stock (Phase 1 checkpoint: none may read NO-STOCK-FIT) and the belt planes
const plane30 = PULLEY_IN + W_30T / 2;
const plane16 = MP_Y + PINION_SPACER + W_16T / 2;
const sGap = SIDE_IN - MP_Y;
println("CX intake gaps hex_left=" ~ fillGap(SIDE_IN - (PULLEY_IN + W_30T), STOCK_HEX)
        ~ " hex_right=" ~ fillGap(TUBE_Y[1] + SIDE_IN, STOCK_HEX)
        ~ " spline_16T=" ~ fillGap(PINION_SPACER, STOCK_SPLINE)
        ~ " belt_gap_round10=" ~ fillGap(sGap, STOCK_ROUND10) ~ (sGap < STOCK_STANDOFF10[0] ? " (no WCP #10 standoff under 2 in: bolt + round spacer + Nylock)" : " standoff10=" ~ fillGap(sGap, STOCK_STANDOFF10))
        ~ " belt_plane_30T_y=" ~ toString(roundToPrecision(plane30, 4)) ~ " belt_plane_16T_y=" ~ toString(roundToPrecision(plane16, 4))
        ~ " belt_plane_diff_in=" ~ toString(roundToPrecision(plane30 - plane16, 4)));
});
