FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");

// Browser-route test feature (docs/onshape-browser.md): a 2x1 x 0.0625 in box tube that
// prints its own measurements to FeatureScript notices. Expected at 20 in: 7.1875 in^3.
annotation { "Feature Type Name" : "Cortex box tube" }
export const cxBoxTube = defineFeature(function(context is Context, id is Id, definition is map)
precondition
{
annotation { "Name" : "Length" }
isLength(definition.length, { (inch) : [1, 20, 120] } as LengthBoundSpec);
}
{
const w = 2 * inch;
const h = 1 * inch;
const t = 0.0625 * inch;
const L = definition.length;
fCuboid(context, id + "outer", { "corner1" : vector(0 * inch, -w / 2, -h / 2), "corner2" : vector(L, w / 2, h / 2) });
fCuboid(context, id + "inner", { "corner1" : vector(-1 * inch, -w / 2 + t, -h / 2 + t), "corner2" : vector(L + 1 * inch, w / 2 - t, h / 2 - t) });
opBoolean(context, id + "hollow", { "tools" : qCreatedBy(id + "inner", EntityType.BODY), "targets" : qCreatedBy(id + "outer", EntityType.BODY), "operationType" : BooleanOperationType.SUBTRACTION });
const tube = qCreatedBy(id + "outer", EntityType.BODY);
const vol = evVolume(context, { "entities" : tube });
const bb = evBox3d(context, { "topology" : tube });
const dims = bb.maxCorner - bb.minCorner;
const nBodies = size(evaluateQuery(context, qCreatedBy(id, EntityType.BODY)));
println("CX volume_in3=" ~ toString(roundToPrecision(vol / (inch ^ 3), 4)) ~ " size_in=" ~ toString(roundToPrecision(dims[0] / inch, 4)) ~ "x" ~ toString(roundToPrecision(dims[1] / inch, 4)) ~ "x" ~ toString(roundToPrecision(dims[2] / inch, 4)) ~ " bodies=" ~ toString(nBodies));
});
