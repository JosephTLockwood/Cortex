FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");

// FRCShaper test gearbox: two 1/4 in plates, 1.5 in apart, for FRCShaper's auto-assembler
// (Shift+A) to fill in. Output shaft at the origin (1.125 in bearing holes in both plates); a
// Kraken X60 on the outside of plate A, 1.85 in away (14T:60T 20 DP), with its 0.75 in pilot hole
// and four #10 holes on the 2 in circle; a #10 standoff hole in each corner of both plates. A
// layout sketch ("Layout") holds the gear pitch circles. Front plate A is z 0 to 1/4 in, the
// motor goes on its z < 0 side.

const T = 0.25 * inch;
const GAP = 1.5 * inch;
const CD = 1.85 * inch; // (14 + 60) / 20 / 2
const X0 = -2.0 * inch;
const X1 = 3.8 * inch;
const Y = 1.75 * inch;
const BEARING_D = 1.125 * inch;
const PILOT_D = 0.77 * inch;
const BOLT_D = 0.196 * inch;
const BOLT_CIRCLE = 2 * inch;
const STANDOFFS = [[-1.5, -1.5], [-1.5, 1.5], [3.3, -1.5], [3.3, 1.5]];

function hole(context is Context, id is Id, x is ValueWithUnits, y is ValueWithUnits, d is ValueWithUnits)
{
fCylinder(context, id, { "topCenter" : vector(x, y, GAP + 2 * T + 0.1 * inch), "bottomCenter" : vector(x, y, -0.1 * inch), "radius" : d / 2 });
}

annotation { "Feature Type Name" : "Cortex gearbox test" }
export const cxGearboxTest = defineFeature(function(context is Context, id is Id, definition is map)
precondition
{
}
{
fCuboid(context, id + "plateA", { "corner1" : vector(X0, -Y, 0 * inch), "corner2" : vector(X1, Y, T) });
fCuboid(context, id + "plateB", { "corner1" : vector(X0, -Y, T + GAP), "corner2" : vector(X1, Y, 2 * T + GAP) });
const plateA = qCreatedBy(id + "plateA", EntityType.BODY);
const plateB = qCreatedBy(id + "plateB", EntityType.BODY);
// through both plates: output bearing holes and the corner standoff holes
var both = [];
hole(context, id + "out", 0 * inch, 0 * inch, BEARING_D);
both = append(both, qCreatedBy(id + "out", EntityType.BODY));
for (var i = 0; i < size(STANDOFFS); i += 1)
{
hole(context, id + ("so" ~ i), STANDOFFS[i][0] * inch, STANDOFFS[i][1] * inch, BOLT_D);
both = append(both, qCreatedBy(id + ("so" ~ i), EntityType.BODY));
}
opBoolean(context, id + "cutBoth", { "tools" : qUnion(both), "targets" : qUnion([plateA, plateB]), "operationType" : BooleanOperationType.SUBTRACTION });
// plate A only: the motor's pilot and four bolts on the 2 in circle
var motor = [];
fCylinder(context, id + "pilot", { "topCenter" : vector(CD, 0 * inch, T + 0.1 * inch), "bottomCenter" : vector(CD, 0 * inch, -0.1 * inch), "radius" : PILOT_D / 2 });
motor = append(motor, qCreatedBy(id + "pilot", EntityType.BODY));
for (var k = 0; k < 4; k += 1)
{
const a = k * 90 * degree;
const c = vector(CD + BOLT_CIRCLE / 2 * cos(a), BOLT_CIRCLE / 2 * sin(a), 0 * inch);
fCylinder(context, id + ("mb" ~ k), { "topCenter" : c + vector(0 * inch, 0 * inch, T + 0.1 * inch), "bottomCenter" : c - vector(0 * inch, 0 * inch, 0.1 * inch), "radius" : BOLT_D / 2 });
motor = append(motor, qCreatedBy(id + ("mb" ~ k), EntityType.BODY));
}
opBoolean(context, id + "cutMotor", { "tools" : qUnion(motor), "targets" : plateA, "operationType" : BooleanOperationType.SUBTRACTION });
setProperty(context, { "entities" : plateA, "propertyType" : PropertyType.NAME, "value" : "Gearbox Plate A" });
setProperty(context, { "entities" : plateB, "propertyType" : PropertyType.NAME, "value" : "Gearbox Plate B" });
// layout sketch midway between the plates: the gears' pitch circles
const sk = newSketchOnPlane(context, id + "layout", { "sketchPlane" : plane(vector(0, 0, 1) * (T + GAP / 2), vector(0, 0, 1), vector(1, 0, 0)) });
skCircle(sk, "out60", { "center" : vector(0, 0) * inch, "radius" : 1.5 * inch });
skCircle(sk, "pin14", { "center" : vector(CD, 0 * inch), "radius" : 0.35 * inch });
skSolve(sk);
const vol = evVolume(context, { "entities" : qUnion([plateA, plateB]) });
println("CX gearbox plates=2 volume_in3=" ~ toString(roundToPrecision(vol / (inch ^ 3), 4)) ~ " cd_in=" ~ toString(CD / inch));
});
