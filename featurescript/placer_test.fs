FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");
// Placer bench test (2026-12-05): can our code put a shaft stack's COTS where it computed, with no
// API calls? Route A: FRCDesign's generators called from here (each namespaced: they import
// different std versions). Route B: FRCDesignLib Part Studios placed by Onshape's instantiator.
// Numbers copied from intake_low_shooter.fs (removed 2026-12-07; in git history).
// Robot shaft v3.0.1, Robot spacer v0.4.0, Robot pulley v1.1.1: the imports their published
// wrappers in "Alex's FeatureScripts" use.
Shaft::import(path : "00dd11dabe44da2db458f898/48772b4e7edf451f48ee2031/b1351a2be9415e873eb0b5a8", version : "6fde858300af0c352e3c04f4");
Spacer::import(path : "00dd11dabe44da2db458f898/7a9ea83c213dbac23f1b3651/18825381b1e4a193b5448a79", version : "15d0ef12158c58ca43e46a89");
Pulley::import(path : "00dd11dabe44da2db458f898/7a861538f7c1a0fb91068b76/6ee1babe7f56dc1439271f45", version : "ec2d8e8f66f35503a8487821");
// FRCDesignLib Part Studios at the team's pins (catalog/wcp_bearing_half_hex.yaml, kraken_x44.yaml),
// imported through the Feature Studio's import dialog (it gives the microversion)
Bearing::import(path : "836cd26e60025118646fa104/012dfd9839386d9ff4af51d2/9fe8615fbcd734feb310f8f1", version : "0eacb182c42f76b9e916c0f1");
X44::import(path : "15710549e439233462c28b22/d30a4e26d86f871b72651e91/a34a21b2bfa0e199c0b98c91", version : "6adf3538bca1b04a38578014");

const PT = 0.25;
const SIDE_IN = 6.375;          // left side plate's inboard face (y); outboard face 6.625
const ROLLER = [10.75, 1.0];    // (x, z) of the roller axis
const BEARING_D = 1.125;
const BELT_C = 2.6207;
const TILT = 20;
const MOTOR = [ROLLER[0] - BELT_C * sin(TILT * degree), ROLLER[1] + BELT_C * cos(TILT * degree)];
const SHAFT_CLEAR_D = 0.75;
const SIDE_OUTLINE = [[11.95, 0.75], [11.95, 4.5], [8.25, 4.5], [8.25, 1.85], [10.0, 0.25], [11.45, 0.25]];
// the stack-up (intake_low_shooter.fs, git history): 1/4 in hex spacer against the left bearing, the 30T
// (WCP-0565, 9/16 in wide), ..., 1/8 in hex spacer against the right bearing
const PULLEY_SPACER = 0.25;
const W_30T = 0.5625;
const END_SPACER = 0.125;

function w(x is number, y is number, z is number) returns Vector
{
    return vector(x * inch, y * inch, z * inch);
}

function r4(v) returns string
{
    return toString(roundToPrecision(v, 4));
}

// a mate connector on the roller axis at y, z along +y (s = 1) or -y (s = -1), owned by `owner`
function axisMc(context is Context, id is Id, owner is Query, y is number, s is number) returns Query
{
    opMateConnector(context, id, { "coordSystem" : coordSystem(w(ROLLER[0], y, ROLLER[1]), vector(1, 0, 0), vector(0, s, 0)), "owner" : owner });
    return qCreatedBy(id, EntityType.BODY);
}

// Onshape refuses getProperty during regeneration ("Cannot get properties during feature
// regeneration"): properties are read from the Parts list / BOM instead
function props(context is Context, body is Query) returns string
{
    return "";
}

// one line per body: properties, y range against the expected one, radial offset from the axis
function report(context is Context, tag is string, body is Query, expect) returns number
{
    const bb = evBox3d(context, { "topology" : body, "tight" : true });
    const y0 = bb.minCorner[1] / inch;
    const y1 = bb.maxCorner[1] / inch;
    const cx = (bb.minCorner[0] + bb.maxCorner[0]) / 2 / inch;
    const cz = (bb.minCorner[2] + bb.maxCorner[2]) / 2 / inch;
    var line = "CX placer " ~ tag ~ props(context, body) ~ " y=" ~ r4(y0) ~ ".." ~ r4(y1) ~ " axis_off=" ~ r4(sqrt((cx - ROLLER[0]) ^ 2 + (cz - ROLLER[1]) ^ 2));
    var err = 0;
    if (expect != undefined)
    {
        err = max(abs(y0 - expect[0]), abs(y1 - expect[1]));
        line ~= " expect=" ~ r4(expect[0]) ~ ".." ~ r4(expect[1]) ~ " err=" ~ r4(err);
    }
    println(line);
    return err;
}

annotation { "Feature Type Name" : "Cortex placer test" }
export const cxPlacerTest = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        annotation { "Name" : "Route A (FRCDesign generators)", "Default" : true }
        definition.routeA is boolean;
        annotation { "Name" : "Route B (instantiator)", "Default" : false }
        definition.routeB is boolean;
    }
    {
        // the intake's left side plate (y 6.375..6.625) with the bearing and X44 shaft holes
        const pl = plane(w(0, SIDE_IN + PT, 0), vector(0, -1, 0), vector(1, 0, 0));
        const sk = newSketchOnPlane(context, id + "sk", { "sketchPlane" : pl });
        var pts = [];
        for (var v in append(SIDE_OUTLINE, SIDE_OUTLINE[0]))
            pts = append(pts, vector(v[0], v[1]) * inch);
        skPolyline(sk, "outline", { "points" : pts });
        skCircle(sk, "bearing", { "center" : vector(ROLLER[0], ROLLER[1]) * inch, "radius" : BEARING_D / 2 * inch });
        skCircle(sk, "motor", { "center" : vector(MOTOR[0], MOTOR[1]) * inch, "radius" : SHAFT_CLEAR_D / 2 * inch });
        skSolve(sk);
        opExtrude(context, id + "plate", { "entities" : qSketchRegion(id + "sk", true), "direction" : vector(0, -1, 0), "endBound" : BoundingType.BLIND, "endDepth" : PT * inch });
        opDeleteBodies(context, id + "skDel", { "entities" : qCreatedBy(id + "sk") });
        const plate = qCreatedBy(id + "plate", EntityType.BODY);
        setProperty(context, { "entities" : plate, "propertyType" : PropertyType.NAME, "value" : "Intake Side Plate L" });

        var placed = [];
        var worst = 0;
        if (definition.routeA)
        {
            // helper body to own the location connectors; deleted at the end
            fCuboid(context, id + "anchor", { "corner1" : w(-1, -1, -1), "corner2" : w(0, 0, 0) });
            const anchor = qCreatedBy(id + "anchor", EntityType.BODY);

            // 1/4 in hex spacer: y 6.375 -> 6.125
            Spacer::robotSpacer(context, id + "sp14", {
                "unitSystem" : Spacer::UnitSystem.IMPERIAL,
                "location" : axisMc(context, id + "mcSp14", anchor, SIDE_IN, -1),
                "spacerType" : Spacer::SpacerType.HEX, "hexSize" : Spacer::HexSize._1_2_IN,
                "snapOn" : false, "addProfileOffset" : false, "customWall" : false,
                "endBound" : Spacer::SMExtrudeBoundingType.BLIND, "depth" : PULLEY_SPACER * inch, "oppositeDirection" : false,
                "startOffset" : false, "symmetric" : false, "hasSecondDirection" : false,
                "secondDirectionBound" : Spacer::SMExtrudeBoundingType.BLIND, "secondDirectionOppositeDirection" : true
            });
            // 30T HTD 9 mm, 1/2 in hex bore: its face on the spacer (y 6.125), running inboard
            Pulley::robotPulley(context, id + "p30", {
                "unitSystem" : Pulley::UnitSystem.IMPERIAL,
                "creationMethod" : Pulley::CreationMethod.MANUAL,
                "locations" : axisMc(context, id + "mcP30", anchor, SIDE_IN - PULLEY_SPACER, -1),
                "beltType" : Pulley::BeltType.HTD, "htdBeltWidth" : Pulley::HtdBeltWidth._9_MM,
                "pulleyTeeth" : 30,
                "startOffset" : false,
                "addFlanges" : false,
                "addBore" : true, "boreType" : Pulley::BoreType.HEX, "hexWidth" : 0.5 * inch,
                "offsetBoreProfile" : false, "entranceChamfer" : false,
                "twoBelts" : false, "offsetProfile" : false, "oppositeDirection" : false,
                "addMateConnectors" : false, "index" : 0
            });
            // 1/8 in hex spacer against the right bearing: y -6.375 -> -6.25
            Spacer::robotSpacer(context, id + "sp18", {
                "unitSystem" : Spacer::UnitSystem.IMPERIAL,
                "location" : axisMc(context, id + "mcSp18", anchor, -SIDE_IN, 1),
                "spacerType" : Spacer::SpacerType.HEX, "hexSize" : Spacer::HexSize._1_2_IN,
                "snapOn" : false, "addProfileOffset" : false, "customWall" : false,
                "endBound" : Spacer::SMExtrudeBoundingType.BLIND, "depth" : END_SPACER * inch, "oppositeDirection" : false,
                "startOffset" : false, "symmetric" : false, "hasSecondDirection" : false,
                "secondDirectionBound" : Spacer::SMExtrudeBoundingType.BLIND, "secondDirectionOppositeDirection" : true
            });
            // a short 1/2 in rounded hex shaft: y 6.75 -> 4.75
            Shaft::robotShaft(context, id + "shaft", {
                "program" : Shaft::Program.FRC,
                "shaftSource" : Shaft::ShaftSource.CUSTOM,
                "presetShaft" : false, "factoryGrooved" : false, "factoryEnd" : false,
                "shaftType" : Shaft::ShaftType.HEX, "hexType" : Shaft::HexType.ROUNDED_HEX, "hexSize" : Shaft::HexSize._1_2_IN,
                "location" : axisMc(context, id + "mcShaft", anchor, 6.75, -1),
                "endBound" : Shaft::StockBoundingType.BLIND, "depth" : 2 * inch, "oppositeDirection" : false,
                "startOffset" : false, "symmetric" : false, "hasSecondDirection" : false, "mirrorShaft" : false,
                "secondDirectionBound" : Shaft::StockBoundingType.BLIND, "secondDirectionOppositeDirection" : true,
                "modifyFirstEnd" : false, "modifySecondEnd" : false, "symmetricEnds" : false
            });
            opDeleteBodies(context, id + "anchorDel", { "entities" : qUnion([anchor, qCreatedBy(id + "mcSp14", EntityType.BODY),
                    qCreatedBy(id + "mcP30", EntityType.BODY), qCreatedBy(id + "mcSp18", EntityType.BODY), qCreatedBy(id + "mcShaft", EntityType.BODY)]) });

            for (var c in [["sp14", "spacer_1/4", [6.125, 6.375]], ["p30", "pulley_30T", [6.125 - W_30T, 6.125]],
                           ["sp18", "spacer_1/8", [-6.375, -6.25]], ["shaft", "shaft", [4.75, 6.75]]])
            {
                const bodies = evaluateQuery(context, qCreatedBy(id + c[0], EntityType.BODY)->qBodyType(BodyType.SOLID));
                println("CX placer A " ~ c[1] ~ " bodies=" ~ size(bodies));
                for (var b in bodies)
                {
                    const e = report(context, "A " ~ c[1], b, c[2]);
                    // the 30T's width is the generator's, not WCP's: its own line says how far off
                    if (c[0] != "p30")
                        worst = max(worst, e);
                    placed = append(placed, b);
                }
            }
        }
        if (definition.routeB)
        {
            // part frames (catalog, from the STEP): bearing body z 0..0.25 in, flange face ("seat") at
            // z 0.25 facing -z; X44 face at z 0, shaft along +z. Both go with local z along +y:
            // the bearing's flange on the plate's outboard face (y 6.625), the X44 face on "MC X44 face"
            // (motor plate inboard face, y 5.125), its shaft through the plate toward the side plate.
            const inst = newInstantiator(id + "inst");
            const qb = addInstance(inst, Bearing::build, {
                "configuration" : { "List_ov2tlpSsgPV0v3" : Bearing::List_ov2tlpSsgPV0v3_conf.West_Coast_Products,
                                    "List_RoqEXBA4BSMIR1" : Bearing::List_RoqEXBA4BSMIR1_conf._0_375__ID_x_1_125__OD_x_0_375__WD },
                "transform" : toWorld(coordSystem(w(ROLLER[0], SIDE_IN, ROLLER[1]), vector(1, 0, 0), vector(0, 1, 0))) });
            const qx = addInstance(inst, X44::build, {
                "configuration" : { "Include_Back_Cap" : true, "Simplified_Model" : true },
                "transform" : toWorld(coordSystem(w(MOTOR[0], 5.125, MOTOR[1]), vector(1, 0, 0), vector(0, 1, 0))) });
            instantiate(context, inst);
            for (var c in [[qb, "bearing", [6.375, 6.6875], ROLLER, 1.125 / 2], [qx, "x44", undefined, MOTOR, 0.375]])
            {
                const bodies = evaluateQuery(context, c[0]->qBodyType(BodyType.SOLID));
                println("CX placer B " ~ c[1] ~ " bodies=" ~ size(bodies) ~ " all=" ~ size(evaluateQuery(context, c[0])));
                for (var b in bodies)
                {
                    report(context, "B " ~ c[1], b, c[2]);
                    placed = append(placed, b);
                }
                // landing: the cylinder of the given radius (bearing OD, X44 pilot) against the axis
                for (var f in evaluateQuery(context, qGeometry(qOwnedByBody(c[0]->qBodyType(BodyType.SOLID), EntityType.FACE), GeometryType.CYLINDER)))
                {
                    const cyl = evSurfaceDefinition(context, { "face" : f });
                    if (abs(cyl.radius / inch - c[4]) > 0.002)
                        continue;
                    const o = cyl.coordSystem.origin / inch;
                    const a = cyl.coordSystem.zAxis;
                    println("CX placer B " ~ c[1] ~ " cyl r=" ~ r4(cyl.radius / inch) ~ " axis_y=" ~ r4(abs(a[1])) ~ " off=" ~ r4(sqrt((o[0] - c[3][0]) ^ 2 + (o[2] - c[3][1]) ^ 2)));
                    break;
                }
            }
        }

        var clashes = [];
        if (size(placed) > 0)
            for (var c in evCollision(context, { "tools" : qUnion(placed), "targets" : plate }))
                clashes = append(clashes, toString(c["type"]));
        println("CX placer summary bodies=" ~ size(evaluateQuery(context, qAllModifiableSolidBodies())) ~ " placed=" ~ size(placed) ~ " worst_err_in=" ~ r4(worst) ~ " collisions=" ~ size(clashes) ~ " " ~ toString(clashes));
    });
