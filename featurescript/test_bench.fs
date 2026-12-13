FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");

// Test bench (2026-12-04): one plate pair, block or tube per common FRC building block, each
// with the holes FRCShaper's one-shot actions look for. Insert every part into the "Test Bench"
// assembly, Fix them all, then build each case with FRCShaper / Onshape built-ins only (no hand
// offsets) and compare with the case's "CX bench <case> ..." line in FeatureScript notices.
//
// Case k sits at x = 12 in * (k mod 4), y = 14 in * floor(k / 4). Plate pairs stand in the x-z
// plane (shaft axes along y), their inboard faces at y = +-gap/2 of the case origin. 1/4 in 6061
// plates; holes: 1.125 in (1/2 in hex flanged bearing), 0.201 in (#10 clearance), X44 / X60
// patterns as in intake_low_shooter.fs and gearbox_test.fs. Centres from cortex.calc:
// 16T:30T HTD 50T belt 2.6207 in, #25 16T:32T 48 links 2.9309 in, 20 DP 18T:48T 1.65 in.
// Names "Bench <case> <part>", part numbers 5712-27-BENCH-<nn> (identical parts share one).

const PT = 0.25;
const BEARING_D = 1.125;
const HOLE10 = 0.201;
const X44_PILOT = 0.77;
const X44_BC = 1.375;
const X60_PILOT = 0.77;
const X60_BC = 2.0;
const BELT_C = 2.6207;
const CHAIN_C = 2.9309;
const GEAR_C = 1.65;
const AL6061 = material("Aluminum 6061-T6", 2.70 * gram / centimeter ^ 3);

// Widths along the shaft (in) of the COTS in the expected stacks: the WCP flanged bearing is
// 0.3125 wide with a 0.0625 flange, so in a 1/4 in plate its body ends flush with the inboard face.
// Hub widths are WCP's drawings as used by intake_low_shooter.fs; check each against the part
// FRCShaper inserts and correct here (add a bench note when one is off).
const W_PULLEY30 = 0.5625;
const W_GEAR20DP = 0.5;
const W_SPROCKET25 = 0.25;
// 1/2 in hex spacer lengths WCP sells: 1/2 in Hex ID x 3/4 in OD Plastic Spacer, WCP-0786..0792
// (wcproducts.com/products/wcp-0786 and the store's product list, read 2026-12-04). No 3/8, 3/4 or
// 1-1/2 in (the earlier guess had them); 1/32 and 1/16 in exist.
const SPACER_STOCK = [1 / 32, 1 / 16, 0.125, 0.25, 0.5, 1.0, 2.0];
const END_PLAY_MAX = 1 / 32;

function w(x is number, y is number, z is number) returns Vector
{
return vector(x * inch, y * inch, z * inch);
}

function r4(v is number) returns string
{
return toString(roundToPrecision(v, 4));
}

function caseOrigin(k is number) returns Vector
{
return w(12 * (k % 4), 14 * floor(k / 4), 0);
}

function props(context is Context, body is Query, name is string, pn is string, desc is string)
{
setProperty(context, { "entities" : body, "propertyType" : PropertyType.NAME, "value" : name });
setProperty(context, { "entities" : body, "propertyType" : PropertyType.MATERIAL, "value" : AL6061 });
setProperty(context, { "entities" : body, "propertyType" : PropertyType.PART_NUMBER, "value" : pn });
setProperty(context, { "entities" : body, "propertyType" : PropertyType.DESCRIPTION, "value" : desc });
}

// A plate in the x-z plane: x 0..wd, z 0..ht (case-local), inboard face at y = yIn, thickness
// towards +y (s = 1) or -y (s = -1). holes: [x, z, d].
function plateY(context is Context, id is Id, o is Vector, yIn is number, s is number, wd is number, ht is number, th is number, holes is array) returns Query
{
const ya = s > 0 ? yIn : yIn - th;
const yb = s > 0 ? yIn + th : yIn;
fCuboid(context, id + "p", { "corner1" : o + w(0, ya, 0), "corner2" : o + w(wd, yb, ht) });
const body = qCreatedBy(id + "p", EntityType.BODY);
if (size(holes) > 0)
{
var tools = [];
for (var i = 0; i < size(holes); i += 1)
{
const h = holes[i];
fCylinder(context, id + ("h" ~ i), { "topCenter" : o + w(h[0], yb + 0.1, h[1]), "bottomCenter" : o + w(h[0], ya - 0.1, h[1]), "radius" : h[2] * inch / 2 });
tools = append(tools, qCreatedBy(id + ("h" ~ i), EntityType.BODY));
}
opBoolean(context, id + "cut", { "tools" : qUnion(tools), "targets" : body, "operationType" : BooleanOperationType.SUBTRACTION });
}
return body;
}

// a motor's face pattern: pilot + 4 bolts on the circle, at (x, z)
function motorHoles(x is number, z is number, pilot is number, bc is number) returns array
{
var out = [[x, z, pilot]];
for (var k = 0; k < 4; k += 1)
{
const a = (45 + 90 * k) * degree;
out = append(out, [x + bc / 2 * cos(a), z + bc / 2 * sin(a), HOLE10]);
}
return out;
}

function pair(context is Context, id is Id, k is number, tag is string, pn is string, gap is number, wd is number, ht is number, holes is array) returns array
{
const o = caseOrigin(k);
const l = plateY(context, id + "L", o, gap / 2, 1, wd, ht, PT, holes);
const r = plateY(context, id + "R", o, -gap / 2, -1, wd, ht, PT, holes);
props(context, l, "Bench " ~ tag ~ " Plate L", pn, "1/4 in 6061 plate, waterjet (bench)");
props(context, r, "Bench " ~ tag ~ " Plate R", pn, "1/4 in 6061 plate, waterjet (bench; same part as L)");
return [l, r];
}

// 2 x 1 x 1/16 in box tube on edge along local x (y -0.5..0.5, z 0..2), MAX pattern: #10 on
// 0.5 in from 0.25 in, through the 2 in faces (at z 1) and the 1 in faces (at y 0); then placed
// with cs (local x -> cs x, local z -> cs z).
function tube2x1(context is Context, id is Id, len is number, cs is CoordSystem) returns Query
{
fCuboid(context, id + "o", { "corner1" : w(0, -0.5, 0), "corner2" : w(len, 0.5, 2) });
fCuboid(context, id + "i", { "corner1" : w(-1, -0.4375, 0.0625), "corner2" : w(len + 1, 0.4375, 1.9375) });
const body = qCreatedBy(id + "o", EntityType.BODY);
var tools = [qCreatedBy(id + "i", EntityType.BODY)];
const n = floor((len - 0.5) / 0.5 + 1e-6) + 1;
for (var i = 0; i < n; i += 1)
{
const x = 0.25 + 0.5 * i;
fCylinder(context, id + ("hy" ~ i), { "topCenter" : w(x, 0.7, 1), "bottomCenter" : w(x, -0.7, 1), "radius" : 0.196 * inch / 2 });
fCylinder(context, id + ("hz" ~ i), { "topCenter" : w(x, 0, 2.2), "bottomCenter" : w(x, 0, -0.2), "radius" : 0.196 * inch / 2 });
tools = concatenateArrays([tools, [qCreatedBy(id + ("hy" ~ i), EntityType.BODY), qCreatedBy(id + ("hz" ~ i), EntityType.BODY)]]);
}
opBoolean(context, id + "cut", { "tools" : qUnion(tools), "targets" : body, "operationType" : BooleanOperationType.SUBTRACTION });
opTransform(context, id + "tf", { "bodies" : body, "transform" : toWorld(cs) });
return body;
}

// Fewest stock spacers that fill `gap` (in) with 0..END_PLAY_MAX of end play, in 1/64 in steps.
// Returns { "pieces" : [lengths, longest first] or undefined, "play" : in }.
function fillGap(gap is number, stock is array) returns map
{
const n = floor(gap * 64 + 1e-6);
if (n <= 0)
return { "pieces" : [], "play" : gap };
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
var pieces = [];
var c = t;
while (c > 0)
{
pieces = append(pieces, stock[prev[c]]);
c -= round(stock[prev[c]] * 64);
}
return { "pieces" : sort(pieces, function(a, b) { return b - a; }), "play" : gap - t / 64 };
}
return { "pieces" : undefined, "play" : gap };
}

function piecesText(f is map) returns string
{
if (f.pieces == undefined)
return "NO-STOCK-FIT";
var s = "";
for (var p in f.pieces)
s = s ~ (s == "" ? "" : "+") ~ r4(p);
return (s == "" ? "none" : s) ~ " play " ~ r4(f.play);
}

annotation { "Feature Type Name" : "Cortex test bench" }
export const cxTestBench = defineFeature(function(context is Context, id is Id, definition is map)
precondition
{
}
{
var lines = [];
var parts = [];

// 0 roller: powered roller between two plates (bearings + hex shaft + 2 in tube + 30T pulley)
{
const g = 6.0;
const ps = pair(context, id + "c0", 0, "Roller", "5712-27-BENCH-01", g, 4, 4,
        [[2, 2, BEARING_D], [0.4, 0.4, HOLE10], [3.6, 0.4, HOLE10], [0.4, 3.6, HOLE10], [3.6, 3.6, HOLE10]]);
parts = concatenateArrays([parts, ps]);
// part-owned mate connector on the left plate's inboard face, z along the axis, inboard
opMateConnector(context, id + "c0mc", { "owner" : ps[0], "coordSystem" : coordSystem(caseOrigin(0) + w(2, g / 2, 2), vector(1, 0, 0), vector(0, -1, 0)) });
setProperty(context, { "entities" : qCreatedBy(id + "c0mc", EntityType.BODY), "propertyType" : PropertyType.NAME, "value" : "MC Bench roller L" });
const tube = g - 0.25 - W_PULLEY30 - 0.125 - END_PLAY_MAX;
lines = append(lines, "roller gap_in=" ~ r4(g) ~ " stack=bearing(flush)|spacer 0.25|30T " ~ r4(W_PULLEY30) ~ "|tube " ~ r4(tube) ~ "|spacer 0.125|play " ~ r4(END_PLAY_MAX) ~ "|bearing(flush) shaft_in=" ~ r4(g + 2 * PT) ~ "+ends mc=MC Bench roller L");
}
// 1 stub: dead-axle stub roller between two #10-32 holes (>= 4.5 in apart)
{
const g = 5.0;
parts = concatenateArrays([parts, pair(context, id + "c1", 1, "Stub", "5712-27-BENCH-02", g, 3, 3, [[1.5, 1.5, HOLE10]])]);
lines = append(lines, "stub gap_in=" ~ r4(g) ~ " holes=#10 one axis span_in=" ~ r4(g + 2 * PT) ~ " expect=stub roller " ~ r4(g) ~ " + 2 bolts");
}
// 2 belt: X44 (16T SplineXS) on plate L's outside, 30T on a 1/2 hex shaft in bearings, 50T HTD
{
const g = 1.5;
const o = caseOrigin(2);
const l = plateY(context, id + "c2L", o, g / 2, 1, 5.5, 4, PT, concatenateArrays([motorHoles(1.2, 2, X44_PILOT, X44_BC), [[1.2 + BELT_C, 2, BEARING_D]]]));
const r = plateY(context, id + "c2R", o, -g / 2, -1, 5.5, 4, PT, [[1.2 + BELT_C, 2, BEARING_D]]);
props(context, l, "Bench Belt Plate L", "5712-27-BENCH-03", "1/4 in 6061 plate, waterjet (bench; X44 face)");
props(context, r, "Bench Belt Plate R", "5712-27-BENCH-04", "1/4 in 6061 plate, waterjet (bench)");
parts = concatenateArrays([parts, [l, r]]);
lines = append(lines, "belt cd_in=" ~ r4(BELT_C) ~ " 16T SplineXS (X44) : 30T 1/2 hex, HTD 50T 9 mm (WCP-0615) gap_in=" ~ r4(g) ~ " ratio=1.875");
}
// 3 chain: #25 16T:32T, 48 links, both on 1/2 hex shafts in bearings
{
const g = 1.5;
parts = concatenateArrays([parts, pair(context, id + "c3", 3, "Chain", "5712-27-BENCH-05", g, 5.5, 4, [[1.2, 2, BEARING_D], [1.2 + CHAIN_C, 2, BEARING_D]])]);
const f = fillGap((g - W_SPROCKET25) / 2, SPACER_STOCK);
lines = append(lines, "chain cd_in=" ~ r4(CHAIN_C) ~ " #25 16T:32T 48 links gap_in=" ~ r4(g) ~ " sprocket centred: spacers each side " ~ piecesText(f));
}
// 4 gear: 20 DP 18T:48T on 1/2 hex shafts
{
const g = 1.5;
parts = concatenateArrays([parts, pair(context, id + "c4", 4, "Gear", "5712-27-BENCH-06", g, 4.5, 4, [[1.2, 2, BEARING_D], [1.2 + GEAR_C, 2, BEARING_D]])]);
const f = fillGap((g - W_GEAR20DP) / 2, SPACER_STOCK);
lines = append(lines, "gear cd_in=" ~ r4(GEAR_C) ~ " 20DP 18T:48T gap_in=" ~ r4(g) ~ " gear centred: spacers each side " ~ piecesText(f));
}
// 5 X60 + planetary: X60 face pattern on a single plate; 6 X44 face pattern on a single plate
{
const p60 = plateY(context, id + "c5", caseOrigin(5), 0, 1, 4, 4, PT, motorHoles(2, 2, X60_PILOT, X60_BC));
props(context, p60, "Bench X60 Plate", "5712-27-BENCH-07", "1/4 in 6061 plate, waterjet (bench; X60 face, 2 in bolt circle)");
const p44 = plateY(context, id + "c6", caseOrigin(6), 0, 1, 3, 3, PT, motorHoles(1.5, 1.5, X44_PILOT, X44_BC));
props(context, p44, "Bench X44 Plate", "5712-27-BENCH-08", "1/4 in 6061 plate, waterjet (bench; X44 face, 1.375 in bolt circle)");
parts = concatenateArrays([parts, [p60, p44]]);
lines = append(lines, "x60 pilot_in=" ~ r4(X60_PILOT) ~ " bc_in=" ~ r4(X60_BC) ~ " expect=Kraken X60 + planetary line (MAXPlanetary / PlanetaryX)");
lines = append(lines, "x44 pilot_in=" ~ r4(X44_PILOT) ~ " bc_in=" ~ r4(X44_BC) ~ " expect=Kraken X44");
}
// 7 hex gap: bearings 2.8125 in apart, a 30T pulley centred 0.5 in left of middle; fill both
// sides (0.625 and 1.625 in: both stock). A 3 in gap leaves 0.719 / 1.719: no stock fit.
{
const g = 2.8125;
parts = concatenateArrays([parts, pair(context, id + "c7", 7, "Gap", "5712-27-BENCH-09", g, 3, 3, [[1.5, 1.5, BEARING_D]])]);
const yc = 0.5;
const fl = fillGap(g / 2 - (yc + W_PULLEY30 / 2), SPACER_STOCK);
const fr = fillGap(g / 2 + (yc - W_PULLEY30 / 2), SPACER_STOCK);
lines = append(lines, "gap gap_in=" ~ r4(g) ~ " 30T centred y+" ~ r4(yc) ~ ": left " ~ r4(g / 2 - (yc + W_PULLEY30 / 2)) ~ " = " ~ piecesText(fl) ~ "; right " ~ r4(g / 2 + (yc - W_PULLEY30 / 2)) ~ " = " ~ piecesText(fr));
}
// 8 standoffs: two plates 1 in apart with a row of five #10 holes
{
const g = 1.0;
var holes = [];
for (var i = 0; i < 5; i += 1)
holes = append(holes, [1 + i, 0.75, HOLE10]);
parts = concatenateArrays([parts, pair(context, id + "c8", 8, "Standoff", "5712-27-BENCH-10", g, 6, 1.5, holes)]);
lines = append(lines, "standoff gap_in=" ~ r4(g) ~ " holes=5 #10 row expect=5 x (#10 bolt + 1 in standoff or spacer + nut), Replicate for the row");
}
// 9 rivets: 1/8 in gusset on a 2x1 tube's 2 in face, holes on the tube's MAX holes
{
const o = caseOrigin(9);
const t = tube2x1(context, id + "c9t", 8, coordSystem(o, vector(1, 0, 0), vector(0, 0, 1)));
props(context, t, "Bench Rivet Tube", "5712-27-BENCH-11", "2 x 1 x 1/16 in 6061 box tube, MAX pattern, 8 in (bench)");
var holes = [];
for (var i = 0; i < 4; i += 1)
holes = append(holes, [2.25 + 0.5 * i, 1, HOLE10]);
const gp = plateY(context, id + "c9g", o, 0.5, 1, 6, 2, 0.125, holes);
props(context, gp, "Bench Rivet Gusset", "5712-27-BENCH-12", "1/8 in 6061 plate, waterjet (bench)");
parts = concatenateArrays([parts, [t, gp]]);
lines = append(lines, "rivet tube=2x1x1/16 8 in gusset=1/8 holes=4 #10 on MAX x 2.25..3.75 expect=4 x 3/16 rivets (grip 0.1875)");
}
// 10 arm pivot: 1/2 hex shaft in bearings, a #25 sprocket centred
{
const g = 2.0;
parts = concatenateArrays([parts, pair(context, id + "c10", 10, "Pivot", "5712-27-BENCH-13", g, 3, 3, [[1.5, 1.5, BEARING_D]])]);
const f = fillGap((g - W_SPROCKET25) / 2, SPACER_STOCK);
lines = append(lines, "pivot gap_in=" ~ r4(g) ~ " bearings + 1/2 hex shaft + #25 sprocket centred: spacers each side " ~ piecesText(f));
}
// 11 elevator bearing block: a 2x1 stage tube standing up, 12 in, MAX pattern
{
const o = caseOrigin(11);
const t = tube2x1(context, id + "c11t", 12, coordSystem(o + w(0, 0, 0), vector(0, 0, 1), vector(1, 0, 0)));
props(context, t, "Bench Elevator Tube", "5712-27-BENCH-14", "2 x 1 x 1/16 in 6061 box tube, MAX pattern, 12 in (bench)");
parts = append(parts, t);
lines = append(lines, "elevator tube=2x1 12 in vertical expect=bearing block (part search) on two MAX holes, mated");
}
// 12 MK5n corner, SDS style: rails on edge, centre lines meet at the case origin, rail ends
// 3.75 in from it (26 in frame: 12.5 - 8.75), not joined; 13 the same corner butt-joined
{
const o = caseOrigin(12);
const ax = tube2x1(context, id + "c12x", 6, coordSystem(o + w(3.75, 0, 0), vector(1, 0, 0), vector(0, 0, 1)));
const ay = tube2x1(context, id + "c12y", 6, coordSystem(o + w(0, 3.75, 0), vector(0, 1, 0), vector(0, 0, 1)));
props(context, ax, "Bench Corner Rail X", "5712-27-BENCH-15", "2 x 1 x 1/16 in 6061 box tube, MAX pattern, 6 in (bench)");
props(context, ay, "Bench Corner Rail Y", "5712-27-BENCH-15", "2 x 1 x 1/16 in 6061 box tube, MAX pattern, 6 in (bench)");
opMateConnector(context, id + "c12mc", { "owner" : ax, "coordSystem" : coordSystem(o + w(0, 0, 2), vector(1, 0, 0), vector(0, 0, 1)) });
setProperty(context, { "entities" : qCreatedBy(id + "c12mc", EntityType.BODY), "propertyType" : PropertyType.NAME, "value" : "MC Bench corner" });
const o2 = caseOrigin(13);
const bx = tube2x1(context, id + "c13x", 6, coordSystem(o2 + w(-0.5, 0, 0), vector(1, 0, 0), vector(0, 0, 1)));
const by = tube2x1(context, id + "c13y", 5.5, coordSystem(o2 + w(0, 0.5, 0), vector(0, 1, 0), vector(0, 0, 1)));
props(context, bx, "Bench Butt Rail X", "5712-27-BENCH-16", "2 x 1 x 1/16 in 6061 box tube, MAX pattern, 6 in (bench)");
props(context, by, "Bench Butt Rail Y", "5712-27-BENCH-17", "2 x 1 x 1/16 in 6061 box tube, MAX pattern, 5.5 in (bench)");
parts = concatenateArrays([parts, [ax, ay, bx, by]]);
lines = append(lines, "mk5n sds_corner rails not joined, ends 3.75 in from the corner, mc=MC Bench corner; butt_corner joined (case 13) expect=swerve card on two tubes at a corner");
}
// 14 stack-up: the intake roller's shaft gaps from WCP widths, filled with stock spacers
{
const side = 6.375;
const fl = fillGap(side - (5.5625 + W_PULLEY30), SPACER_STOCK);
lines = append(lines, "stackup intake_left bearing->30T " ~ r4(side - (5.5625 + W_PULLEY30)) ~ " = " ~ piecesText(fl) ~ "; odd 0.19 = " ~ piecesText(fillGap(0.19, SPACER_STOCK)) ~ "; 1.40 = " ~ piecesText(fillGap(1.40, SPACER_STOCK)));
}

// 15 countersunk belt-gap stack (intake rebuild 2026-12-04): two plates 1 in apart, three #10
// holes, the middle one countersunk on plate R's outer face (a flat head under a motor). shift+A
// said "Custom PLA Spacer came out the wrong way round": loose bolt + loose nut, the spacer outside
// the gap. Expect 2 x bolt + 1 in round spacer (WCP-0204) + Nylock, 1 x flat head.
// FRCShaper issue 290: fixed in 0.329.1 (a #10 countersink now reads as one anywhere in 0.39-0.43 in);
// re-test once released.
{
const g = 1.0;
const o = caseOrigin(15);
const ps = pair(context, id + "c15", 15, "Csk", "5712-27-BENCH-18", g, 4, 2.25, [[0.75, 0.75, HOLE10], [2.0, 1.5, HOLE10], [3.25, 0.75, HOLE10]]);
const cskD = 0.40;
const depth = (cskD - HOLE10) / 2 / tan(41 * degree);
const yOut = -g / 2 - PT;
fCone(context, id + "c15csk", { "topCenter" : o + w(2.0, yOut - 0.02, 1.5), "bottomCenter" : o + w(2.0, yOut + depth, 1.5),
        "topRadius" : (cskD / 2 + 0.02 * tan(41 * degree)) * inch, "bottomRadius" : HOLE10 / 2 * inch });
opBoolean(context, id + "c15cut", { "tools" : qCreatedBy(id + "c15csk", EntityType.BODY), "targets" : ps[1], "operationType" : BooleanOperationType.SUBTRACTION });
parts = concatenateArrays([parts, ps]);
lines = append(lines, "csk gap_in=" ~ r4(g) ~ " holes=3 #10, middle countersunk on plate R outside expect=2 x (bolt + 1 in round spacer WCP-0204 + Nylock) + 1 flat head; seen=spacer wrong way round, loose bolt + nut");
}
// 16 X44 on the outer face of a motor plate, a second plate 1 in away on its shaft side (the
// intake's belt gap), bearing holes in both 2.6207 in away. shift+A listed no Motors row and no
// note (rebuild 2026-12-04; the bench belt case skipped its X44 too). Expect Motors: Kraken X44.
{
const g = 1.0;
const o = caseOrigin(16);
const a = plateY(context, id + "c16A", o, -g / 2, -1, 5.5, 4, PT, concatenateArrays([motorHoles(1.2, 2, X44_PILOT, X44_BC), [[1.2 + BELT_C, 2, BEARING_D]]]));
const b = plateY(context, id + "c16B", o, g / 2, 1, 5.5, 4, PT, [[1.2, 2, 0.75], [1.2 + BELT_C, 2, BEARING_D]]);
props(context, a, "Bench X44 Gap Motor Plate", "5712-27-BENCH-19", "1/4 in 6061 plate, waterjet (bench; X44 face on its outer face)");
props(context, b, "Bench X44 Gap Side Plate", "5712-27-BENCH-20", "1/4 in 6061 plate, waterjet (bench; shaft clearance 0.75 in)");
parts = concatenateArrays([parts, [a, b]]);
lines = append(lines, "x44gap gap_in=" ~ r4(g) ~ " X44 face on plate A outer face, body away from the gap expect=Motors row Kraken X44 (Flip); seen=no row, no note; A search on the pilot edge placed it");
}
// 17 raised-front corner: side rail + 2 in stub front rail (frame_26x26 Front Raised) with a beam
// 2.5 in up over the stub. The swerve card stayed silent on stub + side rail.
// FRCShaper issue 290: by design. A 2 in stub is too short to count as a tube and the module's bolt
// holes sit 2-6 in out from the corner, so nothing on it to bolt to. Route: copy + Fastened.
{
const o = caseOrigin(17);
const sx = tube2x1(context, id + "c17x", 6, coordSystem(o + w(3.75, 0, 0), vector(1, 0, 0), vector(0, 0, 1)));
const sy = tube2x1(context, id + "c17y", 2, coordSystem(o + w(0, 0.5, 0), vector(0, 1, 0), vector(0, 0, 1)));
const bm = tube2x1(context, id + "c17b", 6, coordSystem(o + w(0, 0.5, 2.5), vector(0, 1, 0), vector(0, 0, 1)));
props(context, sx, "Bench Raised Rail X", "5712-27-BENCH-15", "2 x 1 x 1/16 in 6061 box tube, MAX pattern, 6 in (bench)");
props(context, sy, "Bench Raised Stub", "5712-27-BENCH-21", "2 x 1 x 1/16 in 6061 box tube, MAX pattern, 2 in (bench)");
props(context, bm, "Bench Raised Beam", "5712-27-BENCH-15", "2 x 1 x 1/16 in 6061 box tube, MAX pattern, 6 in (bench)");
parts = concatenateArrays([parts, [sx, sy, bm]]);
lines = append(lines, "raised stub_in=2 beam_bottom_in=2.5 expect=no swerve card (FRCShaper: by design, stub too short); MK5n by copy + Fastened to the corner connector");
}
// 18 X44 face bolts at 0/90/180/270 deg (the intake's pattern). FRCDesignLib's X44 (pinned V) has 11
// tapped #10-32 holes on the 1.375 in circle, 30 deg apart, 0.25 in deep, none at its local +x: placed
// unturned, the 0 deg bolt had nothing to go into (the fastener test). Expect: the X44 turned
// 30 deg about its axis, 4 x #10-32 x 3/8 in button head (WCP-0252), 1/8 in of thread in the motor.
// FRCShaper issue 290: fixed in 0.329.1 (a clicked motor turns so the plate's holes land on its holes);
// re-test once released.
{
const o = caseOrigin(18);
var holes = [[2, 2, X44_PILOT]];
for (var a in [0, 90, 180, 270])
holes = append(holes, [2 + X44_BC / 2 * cos(a * degree), 2 + X44_BC / 2 * sin(a * degree), HOLE10]);
const p = plateY(context, id + "c18", o, 0, 1, 4, 4, PT, holes);
props(context, p, "Bench X44 Face Plate", "5712-27-BENCH-22", "1/4 in 6061 plate, waterjet (bench; X44 face bolts at 0/90/180/270 deg)");
parts = append(parts, p);
lines = append(lines, "x44face holes=0/90/180/270 deg on 1.375 in expect=X44 turned 30 deg, 4/4 bolts in its holes, #10-32 x 3/8 button (WCP-0252), engage 0.125 in; seen=unturned: 3/4 holes (0 deg off by 0.0777 in)");
}
// 19 countersunk standoff sized for the library's flat head: FRCDesignLib's #10-32 82 deg flat head is
// 0.411 in (theoretical sharp) and overlapped the intake's 0.40 in countersink. Plates 1 in apart, the
// middle hole countersunk 0.421 in on plate R's outer face. Expect: 2 x #10-32 x
// 1-7/8 in button head (WCP-2240, 4.5 threads past a 0.2344 in Nylock) and 1 x #10-32 x 2 in flat head
// (McMaster: WCP sells none; FRCDesignLib V124 gives it part number "null"), round spacers WCP-0204,
// Nylocks 90631A411, no clash.
{
const g = 1.0;
const o = caseOrigin(19);
const ps = pair(context, id + "c19", 19, "Csk421", "5712-27-BENCH-23", g, 4, 2.25, [[0.75, 0.75, HOLE10], [2.0, 1.5, HOLE10], [3.25, 0.75, HOLE10]]);
const cskD = 0.421;
const depth = (cskD - HOLE10) / 2 / tan(41 * degree);
const yOut = -g / 2 - PT;
fCone(context, id + "c19csk", { "topCenter" : o + w(2.0, yOut - 0.02, 1.5), "bottomCenter" : o + w(2.0, yOut + depth, 1.5),
        "topRadius" : (cskD / 2 + 0.02 * tan(41 * degree)) * inch, "bottomRadius" : HOLE10 / 2 * inch });
opBoolean(context, id + "c19cut", { "tools" : qCreatedBy(id + "c19csk", EntityType.BODY), "targets" : ps[1], "operationType" : BooleanOperationType.SUBTRACTION });
parts = concatenateArrays([parts, ps]);
lines = append(lines, "csk421 gap_in=1 csk_d=0.421 expect=2 x #10-32 x 1-7/8 button WCP-2240 + 1 x #10-32 x 2 flat (McMaster, pn null in FRCDesignLib V124) + WCP-0204 + Nylock 90631A411, clashes=0; seen(0.40 csk)=flat head into the plate");
}
// 20 standoff bolt length: grip 1/4 + 1 + 1/4 in plus a 0.2344 in Nylock needs >= 1.797 in for 2 threads
// past the nut. FRCShaper's shift+A put #10-32 x 1-3/4 in here (Intake Rebuild): 0.016 in, half a
// thread, past the Nylock. Same plates as case 15 (no new parts); the line is the expectation.
// FRCShaper issue 290: by design on their side (just past the Nylock). Our cxFasteners keeps 2 threads.
lines = append(lines, "standoff_len grip_in=1.5 nylock_in=0.2344 need_in=1.797 expect=#10-32 x 1-7/8 button (4.5 threads showing); seen(FRCShaper)=1-3/4 (0.5 thread)");

// 21-24 concept archetypes (featurescript/archetypes/archetypes.fs, 2026-12-05). Their geometry is
// built and checked by "Cortex archetype bench" (13 cases, PASS/FAIL lines) in "Cortex Concept Spike
// C0", Part Studio 2; these lines keep the surprises with the other benches. No parts here.
lines = append(lines, "arch_stow_hood hood 50..86 deg, plate 7 in from 1.5 in behind the axle expect=stowed at the setting with the lowest top (86 deg: 28.85 in); seen(stow at the flattest, 50 deg)=30.52 in, over the 30 in start height");
lines = append(lines, "arch_hood_settings 50..65 deg make the robot 30.16..30.52 in tall expect=no exits printed for them (Cerebellum never offered a setting the robot may not take); seen(first run)=all 10 offered, the reach search used 50 deg");
lines = append(lines, "arch_overhang big_shooter axle 8 in back, piece path R + piece behind it expect=stow WARNING 3.41 in past a 26 in frame (2.41 past 28); seen=Cerebellum's big_shooter never checked it");
lines = append(lines, "arch_handoff_limit a 45 deg turn against a 45 deg limit expect=OK; seen=acos gave 45.000001 and warned (0.01 deg slack now)");

// 25-26 elevator detail (featurescript/elevator_detail.fs, 2026-12-12). Line-only cases, no parts.
// 25: a through bolt across stage 1's 2x1 tube with its Nylock in the 1/4 in gap between stages: the Nylock
// (0.2344 in) and 2 threads past it (0.0625 in) need 0.297 in, so the screw reached stage 2's tube.
lines = append(lines, "stage_gap_nut gap_in=0.25 nylock_in=0.2344 need_in=0.297 expect=button head in the gap (0.102 in), Nylock on the outer plate, sweep clashes=0; seen(first run)=screw tip 0.13 in into stage 2, 16 clashes at every travel");
// 26: setProperty(NAME) takes effect when the feature ends, so a clash report inside it can't read the names it set.
lines = append(lines, "names_late setProperty NAME then getProperty in the same feature expect=report a clash by the bodies' boxes; seen=empty names");

// 27-28 arm detail (featurescript/arm_detail.fs, 2026-12-12). Line-only cases, no parts.
// 27: FRCDesignLib's Kraken X44 shaft sticks out 1.47 in from its face, past a 12T pulley 0.875 in out, so a plate
// in front of the pulley must clear the shaft end, not just the pulley.
lines = append(lines, "x44_shaft_end shaft_in=1.47 pulley_in=0.875 expect=sweep clashes=0 with the right tower cut back past the shaft end; seen(first run)=X44 shaft end into the right tower at l2 and l3");
// 28: an arm on the carriage that swings past the mast's centre line (stow, intake) meets stage 2's centre-line belt.
lines = append(lines, "arm_centre_belt claw through the mast centre line at stow/intake expect=stage 2 belt-in-tube in the uprights, sweep clashes=0; seen(first run)=claw wheels into the centre-line belt at 136.8 deg");
// 29: a chained ternary a ? b : c ? d : e in a feature's line text compiled (push: errors 0) but the Part Studio
// failed with a bare "Error regenerating", no line number. Write it as if / else if.
lines = append(lines, "chained_ternary a ? b : c ? d : e expect=written as if / else if, the feature regenerates; seen=compiles, then Error regenerating with no message");

// self-check: no bench part overlaps another (touching is allowed: gusset on tube, butt corner)
const all = qUnion(parts);
const nb = size(evaluateQuery(context, all));
var clashes = 0;
for (var i = 0; i < size(parts); i += 1)
for (var j = i + 1; j < size(parts); j += 1)
for (var c in evCollision(context, { "tools" : parts[i], "targets" : parts[j] }))
if (c["type"] == ClashType.INTERFERE)
clashes += 1;
println("CX bench parts=" ~ toString(nb) ~ " clashes=" ~ toString(clashes) ~ " volume_in3=" ~ r4(evVolume(context, { "entities" : all }) / (inch ^ 3)));
for (var l in lines)
println("CX bench " ~ l);
});
