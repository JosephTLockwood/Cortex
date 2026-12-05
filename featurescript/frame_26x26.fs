FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");

// The standard 26 x 26 in MK5n frame (CLAUDE.md, SDS MK5n guide "Frame Tube Dimensions"): four
// separate 2x1x1/16 rails on edge, DRIVE BASE - 8.5 in long, centre lines 0.5 in in from the
// outside, not joined at the corners. MAX pattern: #10 (0.196 in) on 0.5 in from 0.25 in, every
// face. 3/16 in chamfer on each end's inboard vertical edge. A mate connector per corner for the
// MK5n (its origin is its corner frame bolt): on the rail top at the corner point, y along the rail
// that starts there (rails run counter-clockwise), z up. Front is +x.
// Front "Raised" (build guide F1, the old Axon chassis, front "raised"): Rail_Front becomes two 2 in stubs
// (SDS's holes 0.25 and 1.75 in from the corner end) and Front_Beam, the same tube 0.5 in short of
// the rail ends at each end, spans above them, its bottom 2.5 in above the rail bottoms (clear of
// the module bolts), standing on 5/16 in spacers on the stubs' two middle top holes.
// Checks print as "CX ..." in FeatureScript notices.

const DRIVE_BASE = 26 * inch;
const RAIL_LEN = DRIVE_BASE - 8.5 * inch;
const C = DRIVE_BASE / 2 - 0.5 * inch;
const W = 1 * inch;
const H = 2 * inch;
const T = 0.0625 * inch;
const PITCH = 0.5 * inch;
const FIRST = 0.25 * inch;
const HOLE_D = 0.196 * inch;
const CHAMFER = 0.1875 * inch;
const Z = vector(0, 0, 1);

const STUB = 2 * inch;
const BEAM_SHORTER = 0.5 * inch;
const BEAM_BOTTOM = 2.5 * inch;

export enum FrontType
{
    annotation { "Name" : "Plain" }
    PLAIN,
    annotation { "Name" : "Raised (stubs + Front_Beam)" }
    RAISED
}

// name, start (centre line, bottom), direction, corner it starts at ("" for none), corner point,
// length, chamfer at start, chamfer at end
const RAILS = [
        ["Rail_Right", vector(-RAIL_LEN / 2, -C, 0 * inch), vector(1, 0, 0), "BR", vector(-C, -C, H), RAIL_LEN, true, true],
        ["Rail_Front", vector(C, -RAIL_LEN / 2, 0 * inch), vector(0, 1, 0), "FR", vector(C, -C, H), RAIL_LEN, true, true],
        ["Rail_Left", vector(RAIL_LEN / 2, C, 0 * inch), vector(-1, 0, 0), "FL", vector(C, C, H), RAIL_LEN, true, true],
        ["Rail_Back", vector(-C, RAIL_LEN / 2, 0 * inch), vector(0, -1, 0), "BL", vector(-C, C, H), RAIL_LEN, true, true]
    ];
const RAILS_RAISED = [
        RAILS[0],
        ["Rail_Front_R", vector(C, -RAIL_LEN / 2, 0 * inch), vector(0, 1, 0), "FR", vector(C, -C, H), STUB, true, false],
        ["Rail_Front_L", vector(C, RAIL_LEN / 2 - STUB, 0 * inch), vector(0, 1, 0), "", vector(C, C, H), STUB, false, true],
        RAILS[2],
        RAILS[3],
        ["Front_Beam", vector(C, -RAIL_LEN / 2 + BEAM_SHORTER, BEAM_BOTTOM), vector(0, 1, 0), "", vector(C, 0 * inch, H), RAIL_LEN - 2 * BEAM_SHORTER, false, false]
    ];

function rail(context is Context, id is Id, start is Vector, dir is Vector, name is string, L is ValueWithUnits, c0 is boolean, c1 is boolean) returns Query
{
fCuboid(context, id + "outer", { "corner1" : vector(0 * inch, -W / 2, 0 * inch), "corner2" : vector(L, W / 2, H) });
fCuboid(context, id + "inner", { "corner1" : vector(-1 * inch, -W / 2 + T, T), "corner2" : vector(L + 1 * inch, W / 2 - T, H - T) });
const body = qCreatedBy(id + "outer", EntityType.BODY);
opBoolean(context, id + "hollow", { "tools" : qCreatedBy(id + "inner", EntityType.BODY), "targets" : body, "operationType" : BooleanOperationType.SUBTRACTION });
const edges = qOwnedByBody(body, EntityType.EDGE);
var ce = [];
if (c0)
ce = append(ce, qContainsPoint(edges, vector(0 * inch, W / 2, H / 2)));
if (c1)
ce = append(ce, qContainsPoint(edges, vector(L, W / 2, H / 2)));
if (size(ce) > 0)
opChamfer(context, id + "chamfer", { "entities" : qUnion(ce), "chamferType" : ChamferType.EQUAL_OFFSETS, "width" : CHAMFER });
const n = floor((L - 2 * FIRST) / PITCH + 1e-6) + 1;
fCylinder(context, id + "v", { "topCenter" : vector(FIRST, 0 * inch, H + 0.1 * inch), "bottomCenter" : vector(FIRST, 0 * inch, -0.1 * inch), "radius" : HOLE_D / 2 });
fCylinder(context, id + "h", { "topCenter" : vector(FIRST, W / 2 + 0.1 * inch, H / 2), "bottomCenter" : vector(FIRST, -W / 2 - 0.1 * inch, H / 2), "radius" : HOLE_D / 2 });
var transforms = [];
var names = [];
for (var k = 1; k < n; k += 1)
{
transforms = append(transforms, transform(vector(k * PITCH, 0 * inch, 0 * inch)));
names = append(names, toString(k));
}
opPattern(context, id + "pv", { "entities" : qCreatedBy(id + "v", EntityType.BODY), "transforms" : transforms, "instanceNames" : names });
opPattern(context, id + "ph", { "entities" : qCreatedBy(id + "h", EntityType.BODY), "transforms" : transforms, "instanceNames" : names });
const tools = qUnion([qCreatedBy(id + "v", EntityType.BODY), qCreatedBy(id + "pv", EntityType.BODY), qCreatedBy(id + "h", EntityType.BODY), qCreatedBy(id + "ph", EntityType.BODY)]);
opBoolean(context, id + "holes", { "tools" : tools, "targets" : body, "operationType" : BooleanOperationType.SUBTRACTION });
opTransform(context, id + "place", { "bodies" : body, "transform" : toWorld(coordSystem(start, dir, Z)) });
setProperty(context, { "entities" : body, "propertyType" : PropertyType.NAME, "value" : name });
return body;
}

// distance from p to the axis of a cylindrical face, if the axis is vertical; else undefined
function verticalAxisDistance(context is Context, face is Query, p is Vector)
{
const cyl = evSurfaceDefinition(context, { "face" : face });
const ax = cyl.coordSystem.zAxis;
if (abs(abs(ax[2]) - 1) > 1e-6)
return undefined;
const v = p - cyl.coordSystem.origin;
return norm(v - dot(v, ax) * ax);
}

annotation { "Feature Type Name" : "Cortex frame 26x26" }
export const cxFrame26 = defineFeature(function(context is Context, id is Id, definition is map)
precondition
{
annotation { "Name" : "Front", "Default" : FrontType.PLAIN }
definition.front is FrontType;
}
{
const raised = definition.front == FrontType.RAISED;
const list = raised ? RAILS_RAISED : RAILS;
var bodies = [];
var connectors = [];
for (var i = 0; i < size(list); i += 1)
{
const r = list[i];
const body = rail(context, id + ("rail" ~ i), r[1], r[2], r[0], r[5], r[6], r[7]);
bodies = append(bodies, body);
if (r[3] == "")
continue;
const y = r[2];
const x = cross(y, Z);
opMateConnector(context, id + ("mc" ~ i), { "coordSystem" : coordSystem(r[4], x, Z), "owner" : body });
connectors = append(connectors, [r[3], r[4], x, y]);
}
const rails = qUnion(bodies);
// checks
const vol = evVolume(context, { "entities" : rails });
const cyls = evaluateQuery(context, qGeometry(qOwnedByBody(rails, EntityType.FACE), GeometryType.CYLINDER));
var onHole = 0;
var missing = [];
for (var c in connectors)
{
for (var p in [c[1] + 4 * inch * c[3], c[1] + 5.5 * inch * c[3], c[1] - 4 * inch * c[2], c[1] - 5.5 * inch * c[2]])
{
var found = false;
for (var f in cyls)
{
const d = verticalAxisDistance(context, f, p);
if (d != undefined && d < 0.001 * inch)
{
found = true;
break;
}
}
if (found)
onHole += 1;
else
missing = append(missing, c[0]);
}
}
var spacerText = "";
if (raised)
{
var aligned = 0;
for (var yy in [-8, -7.5, 7.5, 8])
{
var n = 0;
for (var f in cyls)
{
const d = verticalAxisDistance(context, f, vector(C, yy * inch, 0 * inch));
if (d != undefined && d < 0.001 * inch)
n += 1;
}
if (n >= 4)
aligned += 1;
}
spacerText = " front=raised beam_bottom_in=" ~ toString(roundToPrecision(BEAM_BOTTOM / inch, 4)) ~ " spacer_holes_aligned=" ~ toString(aligned) ~ "/4";
}
println("CX frame rails=" ~ toString(size(evaluateQuery(context, rails))) ~ spacerText ~ " rail_len_in=" ~ toString(roundToPrecision(RAIL_LEN / inch, 4)) ~ " volume_in3=" ~ toString(roundToPrecision(vol / (inch ^ 3), 4)) ~ " hole_faces=" ~ toString(size(cyls)) ~ " module_bolts_on_holes=" ~ toString(onHole) ~ "/16" ~ (size(missing) > 0 ? " MISSING at " ~ toString(missing) : ""));
});
