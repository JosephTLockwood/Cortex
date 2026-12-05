FeatureScript 3132;
// std at Robot shaft's version: it re-exports std 2960, and two std versions in one file clash
import(path : "onshape/std/common.fs", version : "2960.0");
// Robot shaft v3.0.1 (Alex Kempen, FRCDesign), the import its published wrapper uses
import(path : "00dd11dabe44da2db458f898/48772b4e7edf451f48ee2031/b1351a2be9415e873eb0b5a8", version : "6fde858300af0c352e3c04f4");

annotation { "Feature Type Name" : "Cortex shaft test" }
export const cxShaftTest = defineFeature(function(context is Context, id is Id, definition is map)
precondition
{
annotation { "Name" : "Length" }
isLength(definition.length, { (inch) : [1, 6, 48] } as LengthBoundSpec);
}
{
fCuboid(context, id + "anchor", { "corner1" : vector(-0.5, -0.5, -0.5) * inch, "corner2" : vector(0.5, 0.5, 0.5) * inch });
opMateConnector(context, id + "mc", { "coordSystem" : coordSystem(vector(0, 0, 1) * inch, vector(1, 0, 0), vector(0, 0, 1)), "owner" : qCreatedBy(id + "anchor", EntityType.BODY) });
robotShaft(context, id + "shaft", {
"program" : Program.FRC,
"shaftSource" : ShaftSource.CUSTOM,
"presetShaft" : false, "factoryGrooved" : false, "factoryEnd" : false,
"shaftType" : ShaftType.HEX, "hexType" : HexType.ROUNDED_HEX, "hexSize" : HexSize._1_2_IN,
"location" : qCreatedBy(id + "mc", EntityType.BODY),
"endBound" : StockBoundingType.BLIND, "depth" : definition.length, "oppositeDirection" : false,
"startOffset" : false, "symmetric" : false, "hasSecondDirection" : false, "mirrorShaft" : false,
"secondDirectionBound" : StockBoundingType.BLIND, "secondDirectionOppositeDirection" : true,
"modifyFirstEnd" : false, "modifySecondEnd" : false, "symmetricEnds" : false
});
opDeleteBodies(context, id + "clean", { "entities" : qUnion([qCreatedBy(id + "anchor", EntityType.BODY), qCreatedBy(id + "mc", EntityType.BODY)]) });
const shaft = qCreatedBy(id + "shaft", EntityType.BODY)->qBodyType(BodyType.SOLID);
const vol = evVolume(context, { "entities" : shaft });
const bb = evBox3d(context, { "topology" : shaft });
const dims = bb.maxCorner - bb.minCorner;
println("CX shaft bodies=" ~ toString(size(evaluateQuery(context, shaft))) ~ " volume_in3=" ~ toString(roundToPrecision(vol / (inch ^ 3), 4)) ~ " size_in=" ~ toString(roundToPrecision(dims[0] / inch, 4)) ~ "x" ~ toString(roundToPrecision(dims[1] / inch, 4)) ~ "x" ~ toString(roundToPrecision(dims[2] / inch, 4)));
});
