FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");
// the archetypes (Feature Studio "Archetypes" of "Cortex Library", same document): cxElevatorSpec, the frame
export import(path : "261b42bd0af409b257a5db40", version : "e3dbe3d126ef095a11895ee6");
// the intake detail's plate, shaft, spacer and pulley helpers (Feature Studio "Intake OTB", same document)
Intake::import(path : "f9d04336228ebb1f2a4869ae", version : "732195a14a04bafd25b112e7");
Motors::import(path : "5526c4e36e073c2673ef42ee", version : "6dd45663b895e875daba1285");
Fasteners::import(path : "bb56c3afff2a453e9074d140", version : "b83ed1401c571c29413dbaae");
Belts::import(path : "381dbcb0cff9222e5973c2dc", version : "96864d34c48f2fb3381dbebe");
// the pinned flanged bearing (WCP-0783), as intake_otb.fs has it
Bearing::import(path : "836cd26e60025118646fa104/012dfd9839386d9ff4af51d2/9fe8615fbcd734feb310f8f1", version : "0eacb182c42f76b9e916c0f1");

// DETAILED CASCADE ELEVATOR (2026-12-12): the archetype cxElevator made real at the spec's own numbers
// (cxElevatorSpec: 2 stages, tube length, carriage size, travel, ratio, pulley), so its connectors (mount, carriage)
// are the same. cxElevatorDetail(context, id, s, travel) returns its lines, parts and connectors. A worked example
// of detail, from the build guide's elevator rules (docs/build_guide/elevators.md, EL1 to EL7), laser and print
// first.
//
// Mast frame, inches: x forward, y left, z up from the deck at the mast base; built there, then moved to the
// spec's base and tilt. W = carriage width / 2. Across, from the centre out:
// - carriage: two 1/4 in side plates (y W-0.5 .. W-0.25), two 1x1 crossbars behind; a printed roller block at
//   its top and bottom each side, rolling on stage 2's front and back faces (the inner half of the tube);
// - stage 2: 2x1x1/16 uprights (y W+0.25 .. W+1.25, 2 in along x), 1x1 crossbars behind at the bottom and top;
//   printed roller blocks at its bottom rolling on stage 1;
// - 1/4 in gap; stage 1: 2x1x1/16 uprights (y W+1.5 .. W+2.5, from the deck); printed roller blocks at its top
//   rolling on stage 2's outer half; a 1x1 crossbar behind at the bottom, and one further back at the top
//   (behind the stage 2 belt's top pulley);
// - outboard of stage 1, bottom and top: a 1/4 in bearing plate on the tube, 1 in standoffs (WCP-0204), a 1/4 in
//   plate; between them the lift pulley (28T HTD) on a 1/2 in hex shaft. At the bottom the shaft crosses the
//   mast behind everything and the outer plate carries an X60 (body inboard), 12T:60T on a 75T belt outboard.
// Rigging, cascade (EL3: belt; stage 1's beside the tubes, stage 2's inside them):
// - stage 1 to stage 2: an open HTD 5 mm belt round the lift pulleys outboard each side, its front strand
//   clamped to stage 2 (a 3/16 in plate in the stage gap and a printed clamp behind stage 1's tube);
// - stage 2 to the carriage: belt in tube (WCP style), an open belt inside each stage 2 upright round 18T idlers
//   at its ends; the carriage's clamp reaches in through a slot in the upright's inboard wall to the front strand,
//   stage 1's anchor through a slot in its outboard wall to the rear strand. The mast's centre stays clear (a claw
//   on the carriage swings back over it: arm_detail.fs). Was: one belt on the centre line behind the mast.
// Stops (EL6): at the bottom the crossbars rest on each other; at the top printed stop blocks (stage 2's bottom
// block meets one on stage 1, the carriage's top block one on stage 2).
// Not detailed (each on a "CX elevator_detail gap" line): tube plugs and the crossbar joints, the roller blocks'
// bolts and bearings (rollers are stand-ins), the idlers' axles and the clamps' bolts, the mast's mount and
// braces to the frame (EL5), the cable chain (EL7), shaft collars.

const PT = 0.25;
const TUBE = [2.0, 1.0, 0.0625];   // 2x1x1/16: along x, along y, wall
const BAR = 1.0;                    // 1x1x1/16 crossbars
const BAR_WALL = 0.0625;
const GAP_STAGE = 0.25;             // between stage tubes (6328 "25D")
const ROLLER_R = 0.375;             // 3/4 in roller stand-ins
const ROLLER_W = 0.4;
const BLOCK_H = 1.5;
const BLOCK_X = 2.0;                // a block reaches this far in front of and behind the tube's centre
const CLEAR = 0.03;
const BELT_C = 3.5171;              // 12T:60T on a 75T HTD 9 mm (cortex.calc belt_for, beltCentreIn)
const T_MOTOR = 12;
const T_SHAFT = 60;
const T_BELT = 75;
const T_LIFT = 28;                  // lift pulley: pitch diameter 1.7545 in (the spec's 22T #25 sprocket is 1.757)
const T_IDLER = 18;
const SHAFT_X = -4.5;               // the lift shafts, behind the mast
const SHAFT_Z = 2.5;                // the bottom one above the deck
const SLOT_W = 0.5;                 // the belt-in-tube slots in stage 2's walls, along x
const W_PULLEY = 0.5625;
const BELT_T = 0.14;                // HTD 5 mm belt thickness
const BELT_W = 0.354;               // 9 mm
const HOLE10 = 0.201;
const BEARING_D = 1.125;
const RHO = { "al" : 2.70, "petg" : 1.27, "steel" : 7.85, "rubber" : 1.2 };
const PRINT_FILL = 0.5;             // ESTIMATED: printed parts at half the solid's mass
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

function cub(context is Context, id is Id, c1 is array, c2 is array) returns Query
{
    fCuboid(context, id, { "corner1" : w(min(c1[0], c2[0]), min(c1[1], c2[1]), min(c1[2], c2[2])),
                "corner2" : w(max(c1[0], c2[0]), max(c1[1], c2[1]), max(c1[2], c2[2])) });
    return qCreatedBy(id, EntityType.BODY);
}

function cut(context is Context, id is Id, target is Query, tools is Query)
{
    opBoolean(context, id, { "tools" : tools, "targets" : target, "operationType" : BooleanOperationType.SUBTRACTION });
}

// a hollow tube from c1 to c2, along axis ax (0 x, 1 y, 2 z), `wall` thick
function hollow(context is Context, id is Id, c1 is array, c2 is array, wall is number, ax is number) returns Query
{
    const q = cub(context, id + "o", c1, c2);
    var a = [0, 0, 0];
    var b = [0, 0, 0];
    for (var i = 0; i < 3; i += 1)
    {
        const lo = min(c1[i], c2[i]);
        const hi = max(c1[i], c2[i]);
        a[i] = i == ax ? lo - 0.1 : lo + wall;
        b[i] = i == ax ? hi + 0.1 : hi - wall;
    }
    cut(context, id + "cut", q, cub(context, id + "i", a, b));
    return q;
}

// a cylinder along y through (x, z), from y0 to y1
function cylY(context is Context, id is Id, x is number, z is number, y0 is number, y1 is number, r is number) returns Query
{
    fCylinder(context, id, { "topCenter" : w(x, max(y0, y1), z), "bottomCenter" : w(x, min(y0, y1), z), "radius" : r * inch });
    return qCreatedBy(id, EntityType.BODY);
}

// an open belt drawn as a loop round two pulleys on one vertical line (x, z0 .. z1), radii ri .. ro, centred on yc
function beltLoop(context is Context, id is Id, x is number, z0 is number, z1 is number, ri is number, ro is number, yc is number) returns Query
{
    const sk = newSketchOnPlane(context, id + "sk", { "sketchPlane" : plane(w(0, yc + BELT_W / 2, 0), vector(0, -1, 0), vector(1, 0, 0)) });
    for (var k = 0; k < 2; k += 1)
    {
        const r = k == 0 ? ro : ri;
        const n = k == 0 ? "o" : "i";
        skLineSegment(sk, n ~ "r", { "start" : vector(x + r, z0) * inch, "end" : vector(x + r, z1) * inch });
        skArc(sk, n ~ "t", { "start" : vector(x + r, z1) * inch, "mid" : vector(x, z1 + r) * inch, "end" : vector(x - r, z1) * inch });
        skLineSegment(sk, n ~ "l", { "start" : vector(x - r, z1) * inch, "end" : vector(x - r, z0) * inch });
        skArc(sk, n ~ "b", { "start" : vector(x - r, z0) * inch, "mid" : vector(x, z0 - r) * inch, "end" : vector(x + r, z0) * inch });
    }
    skSolve(sk);
    opExtrude(context, id + "ex", { "entities" : qSketchRegion(id + "sk", true), "direction" : vector(0, -1, 0), "endBound" : BoundingType.BLIND, "endDepth" : BELT_W * inch });
    opDeleteBodies(context, id + "del", { "entities" : qCreatedBy(id + "sk") });
    return qCreatedBy(id + "ex", EntityType.BODY);
}

// a printed roller block: a box BLOCK_X either side of the tube's centre, y ya .. yb, z z0 .. z0 + BLOCK_H, cut
// round the tube it rolls on (y ry0 .. ry1), with a roller on that tube's front and back faces, y ty0 .. ty1
function rollerBlock(context is Context, id is Id, ya is number, yb is number, z0 is number, ry0 is number, ry1 is number, ty0 is number, ty1 is number) returns map
{
    const b = cub(context, id + "b", [-BLOCK_X, ya, z0], [BLOCK_X, yb, z0 + BLOCK_H]);
    cut(context, id + "tube", b, cub(context, id + "tc", [-TUBE[0] / 2 - CLEAR, max(ya, ry0 - CLEAR) - 0.01, z0 - 0.1], [TUBE[0] / 2 + CLEAR, min(yb, ry1 + CLEAR) + 0.01, z0 + BLOCK_H + 0.1]));
    const zc = z0 + BLOCK_H / 2;
    var rollers = [];
    var pockets = [];
    for (var sx in [1, -1])
    {
        const x = sx * (TUBE[0] / 2 + ROLLER_R);
        const n = sx > 0 ? "F" : "B";
        rollers = append(rollers, cylY(context, id + ("r" ~ n), x, zc, ty0, ty1, ROLLER_R));
        pockets = append(pockets, cylY(context, id + ("p" ~ n), x, zc, ty0 - CLEAR, ty1 + CLEAR, ROLLER_R + 0.045));
    }
    cut(context, id + "pockets", b, qUnion(pockets));
    return { "block" : b, "rollers" : qUnion(rollers) };
}

// a WCP-0204 standoff along y through (x, z), y0 > y1
function standoff(context is Context, id is Id, x is number, z is number, y0 is number, y1 is number) returns Query
{
    const o = cylY(context, id + "o", x, z, y0, y1, 0.1875);
    cut(context, id + "cut", o, cylY(context, id + "i", x, z, y0 + 0.1, y1 - 0.1, 0.098));
    return o;
}

// the hard contacts between tools and targets, each as the two bodies' boxes (mast frame, in; names are set
// only when the feature ends, so they can't be read here)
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
        if (!match(toString(c["type"]), "ABUT.*").hasMatch && size(out) < 8)
            out = append(out, bodyAt(context, c.toolBody) ~ " x " ~ bodyAt(context, c.targetBody));
    return out;
}

function lbOf(context is Context, q is Query, rho is number) returns number
{
    return Intake::lbOf(context, q, rho);
}

export function cxElevatorDetail(context is Context, id is Id, s is map, travel is number) returns map
{
    if (s.stages != 2 || s.rigging != "cascade")
        throw regenError("elevator detail: a 2-stage cascade only (the spec has " ~ s.stages ~ " stages, " ~ s.rigging ~ ")");
    const W = s.carriageW / inch / 2;
    const L = s.tubeLen / inch;
    const T = s.travel / inch;
    const H = s.carriageH / inch;
    const AL = material("Aluminum 6061-T6", RHO.al * gram / centimeter ^ 3);
    const PETG = material("PETG (printed)", RHO.petg * PRINT_FILL * gram / centimeter ^ 3);
    // across (y, left side; the right is the mirror)
    const cpIn = W - 0.5;               // carriage plate, inboard face
    const cpOut = W - 0.25;
    const s2In = W + 0.25;              // stage 2 tube
    const s2Out = s2In + TUBE[1];
    const s1In = s2Out + GAP_STAGE;     // stage 1 tube
    const s1Out = s1In + TUBE[1];
    const aOut = s1Out + PT;            // bearing plate A (bottom), A' (top)
    const bIn = aOut + 1.0;             // standoffs, then plate B / B'
    const bOut = bIn + PT;
    const liftY = aOut + 0.125;         // lift pulley's inboard face
    const liftPlane = liftY + W_PULLEY / 2;
    const bigY = bOut + 0.125;          // 60T's inboard face, the 12T's too
    const drivePlane = bigY + W_PULLEY / 2;
    const shaftEnd = bigY + W_PULLEY + 0.0625;
    const s2Mid = (s2In + s2Out) / 2;
    // along z (stage 1 from the deck, stage 2 one inch up, the carriage on stage 2's bottom crossbar)
    const z2 = 1.0;
    const zc0 = 2.0;
    const zc1 = zc0 + H;
    const idlerZ = L - 1.5;             // the top lift pulley
    const bZ = z2 + 0.75;               // stage 2's idlers, inside its uprights, bottom and top
    const tZ = z2 + L - 0.75;
    const rLift = T_LIFT * Belts::HTD_PITCH_IN / PI / 2;
    const rIdler = T_IDLER * Belts::HTD_PITCH_IN / PI / 2;
    const clampZ = 4.0;                 // the stage 2 lift clamp, above plate A
    const motorX = SHAFT_X - BELT_C;
    const s2Up = T / 2;                 // cascade: stage 2 at half the carriage's travel
    // the mechanism's bolt holes in the carriage plates, at x +-0.5: the middle and 1.1 in clear of each roller block
    const carriageHoleZ = [zc0 + H / 2, zc0 + BLOCK_H + 1.1, zc1 - BLOCK_H - 1.1];

    var g1 = [];   // stage 1 and everything on it (static)
    var g2 = [];   // stage 2
    var g3 = [];   // the carriage
    var al = [];
    var printed = [];
    var tp = [];   // fastener targets
    var jp = [];   // fastener joints

    const tubeBoltsB = [[0.5, 0.5], [-0.5, 0.5], [0.5, 1.5], [-0.5, 1.5]];
    const tubeBoltsT = [[0.5, L - 3.25], [-0.5, L - 3.25], [0.5, L - 2.25], [-0.5, L - 2.25]];

    // --- tubes and crossbars -------------------------------------------------------------------------
    var s1 = [];
    var s2 = [];
    for (var sd in [1, -1])
    {
        const n = sd > 0 ? "L" : "R";
        const t1 = hollow(context, id + ("s1" ~ n), [-1, sd * s1In, 0], [1, sd * s1Out, L], TUBE[2], 2);
        var holes = [];
        for (var b in concatenateArrays([tubeBoltsB, tubeBoltsT]))
            holes = append(holes, cylY(context, id + ("s1h" ~ n ~ size(holes)), b[0], b[1], sd * (s1In - 0.1), sd * (s1Out + 0.1), HOLE10 / 2));
        cut(context, id + ("s1holes" ~ n), t1, qUnion(holes));
        Intake::named(context, t1, "Elevator Stage 1 Upright", "5712-27-ELV-01", "2x1x1/16 6061 tube, cut to " ~ r4(L) ~ " in, drilled", AL);
        const t2 = hollow(context, id + ("s2" ~ n), [-1, sd * s2In, z2], [1, sd * s2Out, z2 + L], TUBE[2], 2);
        // belt in tube: a slot in the inboard wall over the front strand (the carriage's clamp), one in the outboard
        // wall over the rear strand (stage 1's anchor), the idlers' axle holes
        const fS = rIdler - 0.02 + BELT_T / 2;
        const slots = [cub(context, id + ("s2slotI" ~ n), [fS - SLOT_W / 2, sd * (s2In - 0.1), z2 + 1.2], [fS + SLOT_W / 2, sd * (s2In + 0.2), z2 + L - 1.2]),
                cub(context, id + ("s2slotO" ~ n), [-fS - SLOT_W / 2, sd * (s2Out - 0.2), z2 + 1.2], [-fS + SLOT_W / 2, sd * (s2Out + 0.1), z2 + L - 1.2]),
                cylY(context, id + ("s2axB" ~ n), 0, bZ, sd * (s2In - 0.1), sd * (s2Out + 0.1), HOLE10 / 2),
                cylY(context, id + ("s2axT" ~ n), 0, tZ, sd * (s2In - 0.1), sd * (s2Out + 0.1), HOLE10 / 2)];
        cut(context, id + ("s2slots" ~ n), t2, qUnion(slots));
        Intake::named(context, t2, "Elevator Stage 2 Upright", "5712-27-ELV-02", "2x1x1/16 6061 tube, cut to " ~ r4(L) ~ " in, drilled; belt slots " ~ r4(SLOT_W) ~ " in wide in both walls", AL);
        s1 = append(s1, t1);
        s2 = append(s2, t2);
        tp = concatenateArrays([tp, [[t1, "stage1_" ~ n]]]);
    }
    const bar1B = hollow(context, id + "bar1B", [-2, -s1Out, 0], [-1, s1Out, BAR], BAR_WALL, 1);
    Intake::named(context, bar1B, "Elevator Stage 1 Bottom Crossbar", "5712-27-ELV-03", "1x1x1/16 6061 tube, cut to " ~ r4(2 * s1Out) ~ " in", AL);
    const bar1T = hollow(context, id + "bar1T", [-4.75, -s1Out, L - 1], [-3.75, s1Out, L], BAR_WALL, 1);
    Intake::named(context, bar1T, "Elevator Stage 1 Top Crossbar", "5712-27-ELV-04", "1x1x1/16 6061 tube, cut to " ~ r4(2 * s1Out) ~ " in (behind the top idler)", AL);
    const bar2B = hollow(context, id + "bar2B", [-2, -s2Out, z2], [-1, s2Out, z2 + BAR], BAR_WALL, 1);
    const bar2T = hollow(context, id + "bar2T", [-2, -s2Out, z2 + L - BAR], [-1, s2Out, z2 + L], BAR_WALL, 1);
    Intake::named(context, qUnion([bar2B, bar2T]), "Elevator Stage 2 Crossbar", "5712-27-ELV-05", "1x1x1/16 6061 tube, cut to " ~ r4(2 * s2Out) ~ " in", AL);
    g1 = concatenateArrays([g1, s1, [bar1B, bar1T]]);
    g2 = concatenateArrays([g2, s2, [bar2B, bar2T]]);
    al = concatenateArrays([al, s1, s2, [bar1B, bar1T, bar2B, bar2T]]);

    // --- the carriage ----------------------------------------------------------------------------------
    var cps = [];
    for (var sd in [1, -1])
    {
        const n = sd > 0 ? "L" : "R";
        var ch = [];
        for (var hz in carriageHoleZ)
            for (var hx in [0.5, -0.5])
                ch = append(ch, [[hx, hz], HOLE10]);
        const p = Intake::plateXZ(context, id + ("cp" ~ n), sd > 0 ? cpOut : -cpIn, [[-1, zc0], [1, zc0], [1, zc1], [-1, zc1]], ch);
        Intake::named(context, p, "Elevator Carriage Plate", "5712-27-ELV-10", "1/4 in 6061 plate, laser or router" ~ (sd > 0 ? "" : " (same part as L, turned over)") ~ "; the mechanism bolts to the six holes between the roller blocks", AL);
        g3 = append(g3, p);
        al = append(al, p);
        cps = append(cps, p);
    }
    const cbB = hollow(context, id + "cbB", [-1, -cpIn, zc0], [0, cpIn, zc0 + BAR], BAR_WALL, 1);
    const cbT = hollow(context, id + "cbT", [-1, -cpIn, zc1 - BAR], [0, cpIn, zc1], BAR_WALL, 1);
    Intake::named(context, qUnion([cbB, cbT]), "Elevator Carriage Crossbar", "5712-27-ELV-11", "1x1x1/16 6061 tube, cut to " ~ r4(2 * cpIn) ~ " in", AL);
    g3 = concatenateArrays([g3, [cbB, cbT]]);
    al = concatenateArrays([al, [cbB, cbT]]);

    // --- roller blocks ---------------------------------------------------------------------------------
    var rollers = [];
    const blockPair = function(tag is string, pn is string, what is string, ya is number, yb is number, z0 is number, ry0 is number, ry1 is number, ty0 is number, ty1 is number) returns map
        {
            var out = [];
            var bl = [];
            var ro = [];
            for (var sd in [1, -1])
            {
                const n = sd > 0 ? "L" : "R";
                const r = rollerBlock(context, id + (tag ~ n), sd > 0 ? ya : -yb, sd > 0 ? yb : -ya, z0, sd > 0 ? ry0 : -ry1, sd > 0 ? ry1 : -ry0, sd > 0 ? ty0 : -ty1, sd > 0 ? ty1 : -ty0);
                Intake::named(context, r.block, "Elevator Roller Block, " ~ what, pn, "PETG, printed" ~ (sd > 0 ? "" : " (mirror)") ~ "; two 3/4 in rollers on #10 shoulder bolts (stand-ins)", PETG);
                Intake::named(context, r.rollers, "Roller (stand-in)", "", "3/4 in OD x " ~ r2(ROLLER_W) ~ " in roller on a bearing: pick at kickoff (WCP, SDS or TTB block rollers)", undefined);
                ro = append(ro, r.rollers);
                bl = append(bl, r.block);
                out = concatenateArrays([out, [r.block, r.rollers]]);
            }
            return { "all" : out, "blocks" : bl, "rollers" : ro };
        };

    // the carriage rolls on stage 2's inner half; stage 1's top block on its outer half; stage 2 on stage 1
    const ty = [s2In + 0.05, s2Mid - 0.05];
    const tyOut = [s2Mid + 0.07, s2Out - 0.03];
    const s2BlkZ = z2 + BAR;
    const pc = [blockPair("cBlkB", "5712-27-ELV-12", "carriage", cpOut, s2Mid - 0.03, zc0, s2In, s2Out, ty[0], ty[1]),
            blockPair("cBlkT", "5712-27-ELV-12", "carriage", cpOut, s2Mid - 0.03, zc1 - BLOCK_H, s2In, s2Out, ty[0], ty[1])];
    const p1 = blockPair("s1Blk", "5712-27-ELV-13", "stage 1 top", s2Mid + 0.03, s1In, L - BLOCK_H, s2In, s2Out, tyOut[0], tyOut[1]);
    const p2 = blockPair("s2Blk", "5712-27-ELV-14", "stage 2 bottom", s2Out, s1In + 0.5, s2BlkZ, s1In, s1Out, s1In + 0.05, s1In + 0.45);
    for (var p in concatenateArrays([pc, [p1, p2]]))
    {
        rollers = concatenateArrays([rollers, p.rollers]);
        printed = concatenateArrays([printed, p.blocks]);
    }
    g3 = concatenateArrays([g3, pc[0].all, pc[1].all]);
    g1 = concatenateArrays([g1, p1.all]);
    g2 = concatenateArrays([g2, p2.all]);

    // --- stops (EL6): printed blocks the moving blocks meet at full travel -------------------------------
    var stops = [];
    for (var sd in [1, -1])
    {
        const n = sd > 0 ? "L" : "R";
        const z = s2BlkZ + BLOCK_H + s2Up;
        const st1 = cub(context, id + ("stop1" ~ n), [0.55, sd * (s2Out + 0.02), z], [1.0, sd * s1In, z + 1.5]);
        Intake::named(context, st1, "Elevator Stage 2 Top Stop", "5712-27-ELV-20", "PETG, printed; on stage 1's tube, meets stage 2's bottom block", PETG);
        const zs = zc1 + s2Up;
        const st2 = cub(context, id + ("stop2" ~ n), [-1, sd * (cpOut + 0.25), zs], [1, sd * s2In, zs + 1.0]);
        Intake::named(context, st2, "Elevator Carriage Top Stop", "5712-27-ELV-21", "PETG, printed; on stage 2's tube, meets the carriage's top block", PETG);
        g1 = append(g1, st1);
        g2 = append(g2, st2);
        printed = concatenateArrays([printed, [st1, st2]]);
        stops = concatenateArrays([stops, [st1, st2]]);
    }

    // --- bearing plates, standoffs, motor plates ----------------------------------------------------
    const standB = [[-5.6, 0.4], [-2.6, 0.5], [-2.0, 3.4]];
    const standT = [[-5.6, L + 0.1], [-2.4, L + 0.1], [-2.4, L - 3.6]];
    var plates = [];
    var motors = [];
    var bearingsAt = [];   // [y origin, z axis sign, x, z] for the instantiator
    for (var sd in [1, -1])
    {
        const n = sd > 0 ? "L" : "R";
        var hA = [[[SHAFT_X, SHAFT_Z], BEARING_D]];
        for (var b in concatenateArrays([tubeBoltsB, standB]))
            hA = append(hA, [b, HOLE10]);
        const pA = Intake::plateXZ(context, id + ("pA" ~ n), sd > 0 ? aOut : -s1Out, [[-6.0, 0], [1.0, 0], [1.0, 3.9], [-6.0, 3.9]], hA);
        Intake::named(context, pA, "Elevator Bearing Plate, Bottom", "5712-27-ELV-06", "1/4 in 6061 plate, laser or router" ~ (sd > 0 ? "" : " (same part as L, turned over)"), AL);
        var hB = [[[SHAFT_X, SHAFT_Z], BEARING_D]];
        for (var h in Motors::motorPlateHoles(w(motorX, sd * bIn, SHAFT_Z), vector(0, sd, 0), vector(1, 0, 0), ["X60"]))
            hB = append(hB, [[h[0][0] / inch, h[0][2] / inch], h[1]]);
        for (var b in standB)
            hB = append(hB, [b, HOLE10]);
        const pB = Intake::plateXZ(context, id + ("pB" ~ n), sd > 0 ? bOut : -bIn, [[motorX - 1.6, 0], [-1.6, 0], [-1.6, 4.6], [motorX - 1.6, 4.6]], hB);
        Intake::named(context, pB, "Elevator Motor Plate", "5712-27-ELV-07", "1/4 in 6061 plate, laser or router" ~ (sd > 0 ? "" : " (same part as L, turned over)"), AL);
        var hA2 = [[[SHAFT_X, idlerZ], BEARING_D]];
        for (var b in concatenateArrays([tubeBoltsT, standT]))
            hA2 = append(hA2, [b, HOLE10]);
        const pA2 = Intake::plateXZ(context, id + ("pAT" ~ n), sd > 0 ? aOut : -s1Out, [[-6.0, L - 4], [1.0, L - 4], [1.0, L + 0.5], [-6.0, L + 0.5]], hA2);
        Intake::named(context, pA2, "Elevator Bearing Plate, Top", "5712-27-ELV-08", "1/4 in 6061 plate, laser or router" ~ (sd > 0 ? "" : " (same part as L, turned over)"), AL);
        var hB2 = [[[SHAFT_X, idlerZ], BEARING_D]];
        for (var b in standT)
            hB2 = append(hB2, [b, HOLE10]);
        const pB2 = Intake::plateXZ(context, id + ("pBT" ~ n), sd > 0 ? bOut : -bIn, [[-6.0, L - 4], [-1.9, L - 4], [-1.9, L + 0.5], [-6.0, L + 0.5]], hB2);
        Intake::named(context, pB2, "Elevator Idler Plate, Top", "5712-27-ELV-09", "1/4 in 6061 plate, laser or router" ~ (sd > 0 ? "" : " (same part as L, turned over)"), AL);
        plates = concatenateArrays([plates, [pA, pB, pA2, pB2]]);
        tp = concatenateArrays([tp, [[pA, "plateA_" ~ n], [pB, "plateB_" ~ n], [pA2, "plateA2_" ~ n], [pB2, "plateB2_" ~ n]]]);
        // standoffs: bolt heads on B's outboard face, Nylocks on A's inboard face (clear of the drive belt)
        var i = 0;
        for (var b in concatenateArrays([standB, standT]))
        {
            const so = standoff(context, id + ("so" ~ n ~ i), b[0], b[1], sd > 0 ? bIn : -aOut, sd > 0 ? aOut : -bIn);
            Intake::named(context, so, ".196 in ID x 3/8 in OD x 1 in Aluminum Spacer", "WCP-0204", "", AL);
            g1 = append(g1, so);
            al = append(al, so);
            tp = append(tp, [so, "standoff" ~ n ~ i]);
            jp = append(jp, { "name" : "standoff" ~ n ~ i, "origin" : w(b[0], sd * bOut, b[1]), "axis" : vector(0, -sd, 0), "head" : "button", "grip" : PT + 1.0 + PT });
            i += 1;
        }
        // the plates on stage 1's tube: through bolts, button heads in the stage gap (0.10 in high) and Nylocks on
        // the plate (a Nylock and its thread tail, about 0.3 in, don't fit the 1/4 in gap: the screw reached stage 2)
        i = 0;
        for (var b in concatenateArrays([tubeBoltsB, tubeBoltsT]))
        {
            jp = append(jp, { "name" : "tube" ~ n ~ i, "origin" : w(b[0], sd * s1In, b[1]), "axis" : vector(0, sd, 0), "head" : "button", "grip" : PT + TUBE[1] });
            i += 1;
        }
        // the X60: face on B's inboard face, shaft outboard through it, body inboard behind the mast
        const origin = w(motorX, sd * bIn, SHAFT_Z);
        const bolts = Motors::motorBolts(origin, vector(0, sd, 0), vector(1, 0, 0), "X60");
        const m = Motors::cxMotor(context, id + ("x60" ~ n), { "name" : "elevator_" ~ n, "kind" : "X60", "origin" : origin, "axis" : vector(0, sd, 0), "bolts" : bolts });
        motors = append(motors, m);
        for (var k = 0; k < size(bolts); k += 1)
            jp = append(jp, { "name" : "x60" ~ n ~ k, "origin" : bolts[k] + w(0, sd * PT, 0), "axis" : vector(0, -sd, 0), "head" : "button", "grip" : PT, "tapped" : m.body, "tappedLabel" : "x60_" ~ n });
        tp = append(tp, [m.body, "x60_" ~ n]);
        bearingsAt = concatenateArrays([bearingsAt, [[sd * s1Out, sd, SHAFT_Z], [sd * bOut, -sd, SHAFT_Z], [sd * s1Out, sd, idlerZ], [sd * bOut, -sd, idlerZ]]]);
    }
    g1 = concatenateArrays([g1, plates]);
    al = concatenateArrays([al, plates]);

    // --- shafts, spacers, pulleys (FRCDesign), bearings ----------------------------------------------
    fCuboid(context, id + "anchor", { "corner1" : w(-1, -1, -1), "corner2" : w(0, 0, 0) });
    const anchor = qCreatedBy(id + "anchor", EntityType.BODY);
    var mcs = new box([]);
    const mc = function(n is string, x is number, y is number, z is number, sg is number) returns Query
        {
            const q = Intake::axisMc(context, id + ("mc" ~ n), anchor, x, y, z, sg);
            mcs[] = append(mcs[], q);
            return q;
        };
    var steel = [];
    const shaft = Intake::hexShaft(context, id + "shaft", mc("shaft", SHAFT_X, shaftEnd, SHAFT_Z, -1), 2 * shaftEnd);
    Intake::named(context, shaft, "Elevator Lift Shaft", "", "1/2 in rounded hex, cut to " ~ r4(2 * shaftEnd) ~ " in", undefined);
    var hw = [shaft];
    var pulleys = [];
    var idlers = [];
    for (var sd in [1, -1])
    {
        const n = sd > 0 ? "L" : "R";
        const shT = Intake::hexShaft(context, id + ("shT" ~ n), mc("shT" ~ n, SHAFT_X, sd * (bOut + 0.0625), idlerZ, -sd), bOut + 0.0625 - s1Out);
        hw = append(hw, shT);
        hw = append(hw, Intake::hexSpacer(context, id + ("spB" ~ n), mc("spB" ~ n, SHAFT_X, sd * (liftY + W_PULLEY), SHAFT_Z, sd), bIn - 0.0625 - liftY - W_PULLEY));
        hw = append(hw, Intake::hexSpacer(context, id + ("spO" ~ n), mc("spO" ~ n, SHAFT_X, sd * bOut, SHAFT_Z, sd), bigY - bOut));
        pulleys = append(pulleys, Intake::pulley(context, id + ("lift" ~ n), mc("lift" ~ n, SHAFT_X, sd * liftY, SHAFT_Z, sd), T_LIFT, true));
        pulleys = append(pulleys, Intake::pulley(context, id + ("idl" ~ n), mc("idl" ~ n, SHAFT_X, sd * liftY, idlerZ, sd), T_LIFT, true));
        pulleys = append(pulleys, Intake::pulley(context, id + ("big" ~ n), mc("big" ~ n, SHAFT_X, sd * bigY, SHAFT_Z, sd), T_SHAFT, true));
        pulleys = append(pulleys, Intake::pulley(context, id + ("pin" ~ n), mc("pin" ~ n, motorX, sd * bigY, SHAFT_Z, sd), T_MOTOR, false));
    }
    // stage 2's idlers inside its uprights (printed, on a #10 axle through the tube's walls)
    for (var sd in [1, -1])
        for (var zz in [bZ, tZ])
            idlers = append(idlers, Intake::pulley(context, id + ("idl" ~ size(idlers)), mc("idl" ~ size(idlers), 0, sd * s2Mid + W_PULLEY / 2, zz, -1), T_IDLER, false));
    Intake::named(context, qUnion(idlers), "Elevator Stage 2 Idler (stand-in)", "", "18T HTD 5 mm, printed, on a bearing and a #10 shoulder bolt through the tube (not placed)", undefined);
    opDeleteBodies(context, id + "anchorDel", { "entities" : qUnion(append(mcs[], anchor)) });
    const inst = newInstantiator(id + "inst");
    const BCONF = { "List_ov2tlpSsgPV0v3" : Bearing::List_ov2tlpSsgPV0v3_conf.West_Coast_Products,
            "List_RoqEXBA4BSMIR1" : Bearing::List_RoqEXBA4BSMIR1_conf._0_375__ID_x_1_125__OD_x_0_375__WD };
    var bq = [];
    for (var b in bearingsAt)
        bq = append(bq, addInstance(inst, Bearing::build, { "configuration" : BCONF, "transform" : toWorld(coordSystem(w(SHAFT_X, b[0], b[2]), vector(1, 0, 0), vector(0, b[1], 0))) }));
    instantiate(context, inst);
    const bearings = qUnion(bq)->qBodyType(BodyType.SOLID);
    g1 = concatenateArrays([g1, hw, pulleys, [bearings]]);
    steel = concatenateArrays([steel, hw, [bearings]]);
    for (var m in motors)
        g1 = append(g1, m.body);

    // --- belts: the drive (cxBelt, WCP closed belts) and the rigging (open belts, cut to length) ---------
    fCuboid(context, id + "beltAnchor", { "corner1" : w(SHAFT_X - 0.1, -0.1, SHAFT_Z - 0.1), "corner2" : w(SHAFT_X, 0, SHAFT_Z) });
    const bAnchor = qCreatedBy(id + "beltAnchor", EntityType.BODY);
    var belts = [];
    var bmc = [bAnchor];
    for (var sd in [1, -1])
    {
        const n = sd > 0 ? "L" : "R";
        const a = Intake::axisMc(context, id + ("mcBA" ~ n), bAnchor, SHAFT_X, sd * drivePlane, SHAFT_Z, 1);
        const b = Intake::axisMc(context, id + ("mcBB" ~ n), bAnchor, motorX, sd * drivePlane, SHAFT_Z, 1);
        bmc = concatenateArrays([bmc, [a, b]]);
        belts = append(belts, Belts::cxBelt(context, id + ("belt" ~ n), { "name" : "elevator_drive_" ~ n, "a" : a, "b" : b, "teethA" : T_SHAFT, "teethB" : T_MOTOR, "beltTeeth" : T_BELT }));
    }
    opDeleteBodies(context, id + "beltAnchorDel", { "entities" : qUnion(bmc) });
    for (var b in belts)
        g1 = append(g1, b.body);
    var rig = [];
    for (var sd in [1, -1])
    {
        const lift = beltLoop(context, id + ("rig1" ~ (sd > 0 ? "L" : "R")), SHAFT_X, SHAFT_Z, idlerZ, rLift - 0.02, rLift - 0.02 + BELT_T, sd * liftPlane);
        g1 = append(g1, lift);
        rig = append(rig, lift);
    }
    var rig2 = [];
    for (var sd in [1, -1])
        rig2 = append(rig2, beltLoop(context, id + ("rig2" ~ (sd > 0 ? "L" : "R")), 0, bZ, tZ, rIdler - 0.02, rIdler - 0.02 + BELT_T, sd * s2Mid));
    Intake::named(context, qUnion(concatenateArrays([rig, rig2])), "Elevator Rigging Belt (open)", "", "HTD 5 mm x 9 mm open belt, cut to length, clamped both ends", undefined);
    g2 = concatenateArrays([g2, rig2]);

    // --- clamps and the stage 1 anchors ----------------------------------------------------------------
    const frontLift = SHAFT_X + rLift - 0.02;   // the lift belt's front strand, inner face
    for (var sd in [1, -1])
    {
        const n = sd > 0 ? "L" : "R";
        const cpl = cub(context, id + ("clampPl" ~ n), [-3.95, sd * s2Out, clampZ], [0.5, sd * (s2Out + 0.1875), clampZ + 1.5]);
        Intake::named(context, cpl, "Elevator Lift Clamp Plate", "5712-27-ELV-15", "3/16 in 6061 plate, laser or router; bolts through stage 2's tube" ~ (sd > 0 ? "" : " (same part as L, turned over)"), AL);
        const cbl = cub(context, id + ("clampBl" ~ n), [-3.95, sd * (s2Out + 0.1875), clampZ], [-1.03, sd * (bIn - 0.15), clampZ + 1.5]);
        cut(context, id + ("clampSlot" ~ n), cbl, cub(context, id + ("clampS" ~ n), [frontLift - 0.06, sd * (liftPlane - 0.25), clampZ - 0.1], [frontLift + BELT_T + 0.06, sd * (liftPlane + 0.25), clampZ + 1.6]));
        Intake::named(context, cbl, "Elevator Lift Belt Clamp", "5712-27-ELV-16", "PETG, printed" ~ (sd > 0 ? "" : " (mirror)") ~ "; grips the lift belt's front strand", PETG);
        g2 = concatenateArrays([g2, [cpl, cbl]]);
        al = append(al, cpl);
        printed = append(printed, cbl);
    }
    // stage 2's belts in its uprights: the carriage grips the front strand through the inboard slot, stage 1 the
    // rear strand through the outboard slot
    const front2 = rIdler - 0.02;               // front strand, inner face (x)
    const rear2 = -rIdler + 0.02 - BELT_T;      // rear strand, outer face
    const fS = front2 + BELT_T / 2;
    for (var sd in [1, -1])
    {
        const n = sd > 0 ? "L" : "R";
        // carriage: a printed block on the carriage plate's outboard face, between the bottom roller block and the
        // mechanism's bolts, its tongue through the slot
        const cz = [zc0 + BLOCK_H + 0.05, zc0 + BLOCK_H + 0.85];
        const cb = cub(context, id + ("cclampB" ~ n), [fS - 0.3, sd * cpOut, cz[0]], [fS + 0.3, sd * (s2Mid + 0.3), cz[1]]);
        cut(context, id + ("cclampSlot" ~ n), cb, qUnion([cub(context, id + ("cclampS" ~ n), [front2 - 0.06, sd * (s2Mid - 0.25), zc0], [front2 + BELT_T + 0.06, sd * (s2Mid + 0.25), zc0 + 6]),
                    cub(context, id + ("cclampN1" ~ n), [fS - 0.4, sd * (s2In - 0.05), zc0], [fS - 0.2, sd * (s2Mid + 0.4), zc0 + 6]),
                    cub(context, id + ("cclampN2" ~ n), [fS + 0.2, sd * (s2In - 0.05), zc0], [fS + 0.4, sd * (s2Mid + 0.4), zc0 + 6])]));
        Intake::named(context, cb, "Elevator Carriage Belt Clamp", "5712-27-ELV-17", "PETG, printed" ~ (sd > 0 ? "" : " (mirror)") ~ "; on the carriage plate, reaches into stage 2's upright, grips its belt's front strand", PETG);
        g3 = append(g3, cb);
        printed = append(printed, cb);
        // stage 1: a printed block on the tube's inboard face below the top roller block, its tongue through the slot
        const ab = cub(context, id + ("anchB" ~ n), [-fS - 0.35, sd * (s2Mid - 0.3), L - 5], [-fS + 0.35, sd * s1In, L - 2]);
        cut(context, id + ("anchSlot" ~ n), ab, qUnion([cub(context, id + ("anchS" ~ n), [rear2 - 0.06, sd * (s2Mid - 0.25), L - 5.1], [rear2 + BELT_T + 0.06, sd * (s2Mid + 0.25), L - 1.9]),
                    cub(context, id + ("anchN1" ~ n), [-fS - 0.45, sd * (s2Mid - 0.4), L - 5.1], [-fS - 0.2, sd * (s2Out + 0.03), L - 1.9]),
                    cub(context, id + ("anchN2" ~ n), [-fS + 0.2, sd * (s2Mid - 0.4), L - 5.1], [-fS + 0.45, sd * (s2Out + 0.03), L - 1.9])]));
        Intake::named(context, ab, "Elevator Stage 2 Belt Anchor", "5712-27-ELV-18", "PETG, printed" ~ (sd > 0 ? "" : " (mirror)") ~ "; on stage 1's upright, reaches into stage 2's, grips its belt's rear strand", PETG);
        g1 = append(g1, ab);
        printed = append(printed, ab);
    }

    // --- fasteners -------------------------------------------------------------------------------------
    const fas = Fasteners::cxFasteners(context, id + "fas", jp, tp);
    g1 = append(g1, fas.bodies);

    // --- sweep: stage 2 at half the carriage's travel, every quarter of the travel -----------------------
    const G1 = qUnion(g1);
    const G2 = qUnion(g2);
    const G3 = qUnion(g3);
    const move = function(name is string, q is Query, dz is number)
        {
            if (abs(dz) > 1e-9)
                opTransform(context, id + name, { "bodies" : q, "transform" : transform(vector(0, 0, dz) * inch) });
        };
    var clashes = [];
    var firstPairs = [];
    var cur = 0;
    for (var i = 0; i <= 4; i += 1)
    {
        const q = T * i / 4;
        move("sw2_" ~ i, G2, (q - cur) / 2);
        move("sw3_" ~ i, G3, q - cur);
        cur = q;
        const c21 = Intake::hard(context, G2, G1);
        const c31 = Intake::hard(context, G3, G1);
        const c32 = Intake::hard(context, G3, G2);
        if (c21 + c31 + c32 > 0)
        {
            clashes = append(clashes, r2(q) ~ "in:" ~ c21 ~ "/" ~ c31 ~ "/" ~ c32);
            if (size(firstPairs) == 0)
                firstPairs = concatenateArrays([clashNames(context, G2, G1), clashNames(context, G3, G1), clashNames(context, G3, G2)]);
        }
    }
    // overlap at the top, from the bodies
    const top1 = evBox3d(context, { "topology" : qUnion(s1), "tight" : true });
    const box2 = evBox3d(context, { "topology" : qUnion(s2), "tight" : true });
    const boxC = evBox3d(context, { "topology" : qUnion(g3), "tight" : true });
    const overlap = (top1.maxCorner[2] - box2.minCorner[2]) / inch;
    const carriageTop = boxC.maxCorner[2] / inch;
    const room = (box2.maxCorner[2] / inch - BAR) - carriageTop;
    move("back2", G2, -cur / 2);
    move("back3", G3, -cur);
    // the carriage's front at home, against the spec's connector
    const pb = evBox3d(context, { "topology" : qUnion(cps), "tight" : true });
    const plateMid = vector(pb.maxCorner[0], (pb.minCorner[1] + pb.maxCorner[1]) / 2, (pb.minCorner[2] + pb.maxCorner[2]) / 2);
    const connOff = norm(plateMid - vector(1 * inch, 0 * inch, (s.stages + H / 2) * inch)) / inch;
    // the pose asked for
    const tr = max(0, min(travel, T));
    move("pose2", G2, tr / 2);
    move("pose3", G3, tr);

    // --- checks ----------------------------------------------------------------------------------------
    const lbAl = lbOf(context, qUnion(al), RHO.al);
    const lbPr = lbOf(context, qUnion(printed), RHO.petg) * PRINT_FILL;
    const lbSteel = lbOf(context, qUnion(concatenateArrays([steel, [fas.bodies]])), RHO.steel);
    const lbRollers = lbOf(context, qUnion(rollers), RHO.rubber);
    const lb = lbAl + lbPr + lbSteel + lbRollers + 2 * X60_LB;
    const lbOfQ = function(q is Query) returns number
        {
            return lbOf(context, qIntersection([q, qUnion(al)]), RHO.al) + lbOf(context, qIntersection([q, qUnion(printed)]), RHO.petg) * PRINT_FILL
                + lbOf(context, qIntersection([q, qUnion(rollers)]), RHO.rubber);
        };
    const lb2 = lbOfQ(G2);
    const lb3 = lbOfQ(G3);
    var sd2 = s;
    sd2.stageLb = lb2;
    sd2.carriageLb = lb3;
    sd2.baseLb = lb - lb2 - lb3 - 2 * X60_LB;
    sd2.pd = 2 * rLift * inch;
    sd2.ratio = T_SHAFT / T_MOTOR;
    const hold = cxElevatorHold(sd2);
    const up = cxElevatorTime(sd2, 0, T);
    const reduction = T_SHAFT / T_MOTOR;
    const lead = reduction / (2 * rLift);
    const leadSpec = s.ratio / (s.pd / inch);
    const leadOff = abs(lead / leadSpec - 1) * 100;
    const rig1Len = 2 * (idlerZ - SHAFT_Z) + PI * 2 * rLift;
    const rig2Len = 2 * (tZ - bZ) + PI * 2 * rIdler;
    const all = qUnion([G1, G2, G3]);
    const bb = evBox3d(context, { "topology" : all, "tight" : true });
    const nParts = size(evaluateQuery(context, all));
    const cConn = cxElevatorConn(s);
    const anchorOk = L - 5 > bZ + s2Up + rIdler + 0.1 && L - 2 < tZ - rIdler - 0.1;
    const clampOk = clampZ + 1.5 + s2Up < idlerZ - rLift - BELT_T;

    var lines = ["arch elevator_detail stages:2 rigging:cascade tube_in:" ~ r4(L) ~ " travel_in:" ~ r4(T) ~ " carriage_in:" ~ r4(2 * W) ~ "x" ~ r4(H)
                ~ " width_in:" ~ r4(bb.maxCorner[1] / inch - bb.minCorner[1] / inch) ~ " depth_in:" ~ r4(bb.maxCorner[0] / inch - bb.minCorner[0] / inch)
                ~ " shown_travel_in:" ~ r4(tr) ~ " mass_lb:" ~ r2(lb) ~ " detail:yes"];
    lines = append(lines, motorLine("elevator", "lift", "X60", 2, reduction, 2 * rLift));
    lines = append(lines, "check elevator_detail conn carriage_off_in:" ~ r4(connOff) ~ (connOff < 0.001 ? " OK the carriage connector holds" : " WARNING the carriage's front moved off the spec's connector"));
    lines = append(lines, "check elevator_detail drive teeth:" ~ T_MOTOR ~ "T:" ~ T_SHAFT ~ "T lift_pulley:" ~ T_LIFT ~ "T pd_in:" ~ r4(2 * rLift) ~ " in_per_motor_rev:" ~ r4(PI / lead)
                ~ " spec_in_per_motor_rev:" ~ r4(PI / leadSpec) ~ " off_pct:" ~ r2(leadOff) ~ (leadOff < 1 ? " OK" : " WARNING the drive isn't the spec's (over 1 %)"));
    lines = append(lines, "check elevator_detail sweep steps:5 clashes:" ~ size(clashes) ~ (size(clashes) == 0 ? " OK nothing hits from 0 to " ~ r2(T) ~ " in"
                : " WARNING at " ~ toString(clashes) ~ " (stage2/stage1, carriage/stage1, carriage/stage2); first: " ~ toString(firstPairs)));
    lines = append(lines, "check elevator_detail overlap stage_overlap_in:" ~ r4(overlap) ~ " min_in:" ~ r4(s.overlapMin / inch) ~ " carriage_room_in:" ~ r4(room)
                ~ ((overlap >= s.overlapMin / inch && room >= 0) ? " OK" : " WARNING at full travel"));
    lines = append(lines, "check elevator_detail rigging anchor:" ~ (anchorOk ? "OK" : "WARNING stage 2's idlers reach the anchor") ~ " clamp:" ~ (clampOk ? "OK" : "WARNING the lift clamp reaches the top pulley")
                ~ " lift_belt_in:" ~ r4(rig1Len) ~ " stage2_belt_in:" ~ r4(rig2Len) ~ " (two, in the uprights; pitch length; add the clamp lengths)");
    lines = append(lines, hold.line ~ " (detail masses: stage " ~ r2(lb2) ~ " lb, carriage " ~ r2(lb3) ~ " lb)");
    lines = append(lines, "check elevator_detail time full_travel_s:" ~ (up.ok ? r2(up.t) : "never") ~ " (up, payload " ~ r2(s.payloadLb) ~ " lb, motor curve only)");
    lines = append(lines, "check elevator_detail hardware motors:" ~ ((motors[0].ok && motors[1].ok) ? "OK" : "NO_FIT") ~ " fasteners:" ~ fas.placed
                ~ " fastener_check:" ~ (fas.ok ? "PASS" : "FAIL") ~ " parts:" ~ nParts ~ " mass_lb:" ~ r2(lb) ~ " (al " ~ r2(lbAl) ~ ", printed " ~ r2(lbPr)
                ~ " ESTIMATED at " ~ r2(PRINT_FILL * 100) ~ " % fill, steel " ~ r2(lbSteel) ~ ", rollers " ~ r2(lbRollers) ~ ", motors " ~ r2(2 * X60_LB) ~ ") spec_lb:"
                ~ r2(s.baseLb + s.carriageLb + (s.stages - 1) * s.stageLb + s.motors * X60_LB));
    lines = append(lines, "check elevator_detail stack carriage_plate_y:" ~ r4(cpIn) ~ ".." ~ r4(cpOut) ~ " stage2_y:" ~ r4(s2In) ~ ".." ~ r4(s2Out) ~ " stage1_y:" ~ r4(s1In) ~ ".." ~ r4(s1Out)
                ~ " plateA_y:" ~ r4(s1Out) ~ ".." ~ r4(aOut) ~ " plateB_y:" ~ r4(bIn) ~ ".." ~ r4(bOut) ~ " lift_plane_y:" ~ r4(liftPlane) ~ " drive_plane_y:" ~ r4(drivePlane)
                ~ " motor_in:" ~ r4(motorX) ~ ",+-" ~ r4(bIn) ~ "," ~ r4(SHAFT_Z) ~ " mount_between_plates_in:" ~ r4(2 * cpIn));
    for (var b in belts)
        lines = append(lines, b.line);
    lines = append(lines, "elevator_detail gap mount: the mast's feet and braces to the frame (EL5: gussets, a cross tube, tube plugs where bolts load the tube)");
    lines = append(lines, "elevator_detail gap joints: the crossbars' ends (tube plugs and bolts), the roller blocks' and clamps' bolts, the idlers' axles and bearings");
    lines = append(lines, "elevator_detail gap cables: the carriage's cable chain (EL7, WCP cable carrier)");
    lines = append(lines, "elevator_detail gap small: rollers are stand-ins (pick the bearing), shaft collars, the X60s' 12T spline pulleys (check WCP's)");

    // where the carriage is, for a mechanism built on it (arm_detail.fs): mast frame, in, at travel 0
    const geom = { "cpIn" : cpIn, "cpOut" : cpOut, "zc0" : zc0, "zc1" : zc1, "front" : 1.0, "holeZ" : carriageHoleZ, "holeX" : [0.5, -0.5],
            "s2In" : s2In, "s2Mid" : s2Mid, "s1In" : s1In, "s1Out" : s1Out, "blockX" : BLOCK_X, "barX" : [-1.0, 0.0], "travel" : T, "shown" : tr };
    return { "name" : "elevator", "stage1" : G1, "stage2" : G2, "carriage" : G3, "all" : all, "lines" : lines, "lb" : lb, "conn" : cConn, "geom" : geom };
}

// The detailed elevator alone on a 26 x 26 concept frame, at the spec's defaults, the carriage at `travel`.
annotation { "Feature Type Name" : "Cortex elevator detail" }
export const cxElevatorDetailFeature = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        annotation { "Name" : "Carriage travel" }
        isLength(definition.travel, { (inch) : [0, 0, 60] } as LengthBoundSpec);
    }
    {
        const fs = cxFrameSpec(26 * inch, 26 * inch);
        cxFrame(context, id + "frame", fs);
        const es = cxElevatorSpec(fs);
        const r = cxElevatorDetail(context, id + "elev", es, definition.travel / inch);
        // built in the mast's frame at the origin: move it to the spec's base and tilt
        const T = rotationAround(line(es.base, vector(0, 1, 0)), es.tilt) * transform(es.base);
        opTransform(context, id + "place", { "bodies" : r.all, "transform" : T });
        for (var l in r.lines)
            println("CX " ~ l);
    });
