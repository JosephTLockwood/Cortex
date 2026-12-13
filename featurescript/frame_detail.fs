FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");
// the archetypes (Feature Studio "Archetypes" of "Cortex Library", same document): cxFrameSpec, cxName
export import(path : "261b42bd0af409b257a5db40", version : "e3dbe3d126ef095a11895ee6");
// the intake detail's helpers: named, lbOf, hard (Feature Studio "Intake OTB", same document)
Intake::import(path : "f9d04336228ebb1f2a4869ae", version : "732195a14a04bafd25b112e7");
Fasteners::import(path : "bb56c3afff2a453e9074d140", version : "b83ed1401c571c29413dbaae");

// DETAILED FRAME (2026-12-12): the 26 x 26 in MK5n drive base, from the build guide's frame rules
// (docs/build_guide/frame.md F2 to F6), laser and print first. Replaces frame_26x26.fs (four rails only).
// Inches, floor at z 0, x forward, y left, the frame's centre at x = y = 0.
// - Rails (F2): four 2x1x1/8 6061 tubes on edge, centre lines 0.5 in in from the perimeter, 8.5 in short of it
//   (SDS's MK5n guide: not joined at the corners, the module bolts to both rails), bottoms RAIL_Z0 off the
//   floor. MAX pattern (#10 on 0.5 in from 0.25 in) through every face, 3/16 in chamfer on each end's inboard
//   edge. A mate connector per corner on the rail top at the corner point, named "MK5n FL" ...: the module's
//   origin (its corner frame bolt) goes there in the frame assembly.
// - Belly pan (F3, F4): 1/8 in 6061 under the rails out to the perimeter, laser-cut, the module corners cut
//   out (7 in: the MK5n's L plate sits under the rails, the pan's layer, and its Krakens hang down), pocketed on a 2.75 in grid with 0.5 in webs, a #10 hole at every web crossing so electronics bolt
//   wherever a design puts them (none are placed here: a layout chosen now would narrow the ideas). Riveted
//   to the rails: 3/16 in rivets every 2 in through the rails' bottom MAX holes.
// - Bumpers (F5, F6): 3/4 in plywood backing and 2.5 in of padding (pool noodles, drawn as a block), the
//   front and back segments wrapping the corners. Off without tools: each segment hangs on two 1x1x1/8
//   aluminium angles bolted to its backing, their top legs on the rail tops, a 3/16 in quick-release pin
//   through each into a rail's top MAX hole. Height and depth from cxFrameSpec (the game pack sets the zone).
// - Mass and CG: what's drawn at its material; the MK5n modules, battery and electronics as ESTIMATED lumps.
// Not detailed (each on a "CX frame_detail gap" line): the MK5n modules themselves (the frame assembly), the
// raised front (frame_26x26.fs's F1 option), bumper fabric and numbers, cross members for mechanisms.

const PER = 26.0;                   // frame perimeter side (outside of the rails)
const HALF = PER / 2;
const RAIL_C = HALF - 0.5;          // rail centre lines
const RAIL_LEN = PER - 8.5;         // SDS MK5n guide
const RAIL_H = 2.0;
const RAIL_W = 1.0;
const RAIL_T = 0.125;               // F2: 1/8 wall
const RAIL_Z0 = 1.75;               // rail bottoms off the floor (frame.md); measured: the MK5n's wheel bottom is
                                    // 3.75 in under its origin, the rail top
const PITCH = 0.5;
const FIRST = 0.25;
const HOLE10 = 0.201;               // #10 clearance (and 3/16 in rivets, 3/16 in pins)
const MAX_D = 0.196;
const CHAMFER = 0.1875;
const PAN_T = 0.125;
const CORNER_CUT = 7.0;             // module corners cut out of the pan, from the perimeter: the MK5n (L plate
                                    // below the frame, the Krakens) reaches 6.7 in in (measured in Frame Assembly)
const POCKET = 2.25;
const WEB = 0.5;
const PAN_BORDER = 1.5;             // solid band at the edge (under the rails)
const RIVET_AT = [-5, -3, -1, 1, 3, 5];   // along each rail, on its bottom MAX holes (the pan ends 6 in out)
const BACKING = 0.75;
const ANGLE = 1.0;
const ANGLE_T = 0.125;
const ANGLE_L = 2.0;
const BRACKET_AT = [-4.0, 4.0];     // along each rail, on its top MAX holes
// the MK5n's wheel, measured in the library's Frame Assembly (SDS MK5n, L plate Below Frame)
const WHEEL_IN = 2.625;             // wheel centre plane from each frame edge (2.125 in from the module origin)
const WHEEL_R = 2.0;
const WHEEL_W = 2.25;               // the tread face is 28.274 sq in on a 4 in wheel
// ESTIMATED: masses (lb) and positions not drawn
const MK5N_LB = 6.0;                // one module with its two motors
const BATTERY_LB = 13.0;
const ELEC_LB = 4.0;
const RHO = { "al" : 2.70, "ply" : 0.60, "foam" : 0.03 };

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

// a cylinder from a to b (arrays, in), radius r (in)
function cyl(context is Context, id is Id, a is array, b is array, r is number) returns Query
{
    fCylinder(context, id, { "topCenter" : w(a[0], a[1], a[2]), "bottomCenter" : w(b[0], b[1], b[2]), "radius" : r * inch });
    return qCreatedBy(id, EntityType.BODY);
}

// one rail, built along local x from 0 to L (local y across, z up from its bottom), then placed with its start
// at `start` (bottom centre line) running along `dir`
function rail(context is Context, id is Id, start is Vector, dir is Vector, L is number) returns Query
{
    const body = cub(context, id + "outer", [0, -RAIL_W / 2, 0], [L, RAIL_W / 2, RAIL_H]);
    cut(context, id + "hollow", body, cub(context, id + "inner", [-1, -RAIL_W / 2 + RAIL_T, RAIL_T], [L + 1, RAIL_W / 2 - RAIL_T, RAIL_H - RAIL_T]));
    const edges = qOwnedByBody(body, EntityType.EDGE);
    opChamfer(context, id + "chamfer", { "entities" : qUnion([qContainsPoint(edges, w(0, RAIL_W / 2, RAIL_H / 2)), qContainsPoint(edges, w(L, RAIL_W / 2, RAIL_H / 2))]),
                "chamferType" : ChamferType.EQUAL_OFFSETS, "width" : CHAMFER * inch });
    const n = floor((L - 2 * FIRST) / PITCH + 1e-6) + 1;
    const v = cyl(context, id + "v", [FIRST, 0, RAIL_H + 0.1], [FIRST, 0, -0.1], MAX_D / 2);
    const h = cyl(context, id + "h", [FIRST, RAIL_W / 2 + 0.1, RAIL_H / 2], [FIRST, -RAIL_W / 2 - 0.1, RAIL_H / 2], MAX_D / 2);
    var transforms = [];
    var names = [];
    for (var k = 1; k < n; k += 1)
    {
        transforms = append(transforms, transform(w(k * PITCH, 0, 0)));
        names = append(names, toString(k));
    }
    opPattern(context, id + "pv", { "entities" : v, "transforms" : transforms, "instanceNames" : names });
    opPattern(context, id + "ph", { "entities" : h, "transforms" : transforms, "instanceNames" : names });
    cut(context, id + "holes", body, qUnion([v, h, qCreatedBy(id + "pv", EntityType.BODY), qCreatedBy(id + "ph", EntityType.BODY)]));
    opTransform(context, id + "place", { "bodies" : body, "transform" : toWorld(coordSystem(start, dir, vector(0, 0, 1))) });
    return body;
}

// the (x, y) in inches of every vertical cylinder axis among `faces`, read once
function verticalAxes(context is Context, faces is array) returns array
{
    var out = [];
    for (var f in faces)
    {
        const c = evSurfaceDefinition(context, { "face" : f });
        if (abs(abs(c.coordSystem.zAxis[2]) - 1) < 1e-6)
            out = append(out, [c.coordSystem.origin[0] / inch, c.coordSystem.origin[1] / inch]);
    }
    return out;
}

function holeAt(axes is array, p is Vector) returns boolean
{
    for (var a in axes)
        if (abs(a[0] - p[0] / inch) < 0.001 && abs(a[1] - p[1] / inch) < 0.001)
            return true;
    return false;
}

function clashNames(context is Context, tools is Query, targets is Query) returns number
{
    return Intake::hard(context, tools, targets);
}

function centroidOf(context is Context, q is Query) returns Vector
{
    return evApproximateCentroid(context, { "entities" : q }) / inch;
}

export function cxFrameDetail(context is Context, id is Id, s is map, bumpers is boolean) returns map
{
    const AL = material("Aluminum 6061-T6", RHO.al * gram / centimeter ^ 3);
    const PLY = material("Plywood (birch)", RHO.ply * gram / centimeter ^ 3);
    const FOAM = material("PE foam (pool noodle)", RHO.foam * gram / centimeter ^ 3);
    const zTop = RAIL_Z0 + RAIL_H;
    var lines = [];
    var gaps = [];

    // --- rails, counter-clockwise from the back right corner; each starts at a corner -------------------------
    // [name, start (x, y), direction, corner tag, corner point (x, y)]
    const R = [["Right", [-RAIL_LEN / 2, -RAIL_C], vector(1, 0, 0), "BR", [-RAIL_C, -RAIL_C]],
            ["Front", [RAIL_C, -RAIL_LEN / 2], vector(0, 1, 0), "FR", [RAIL_C, -RAIL_C]],
            ["Left", [RAIL_LEN / 2, RAIL_C], vector(-1, 0, 0), "FL", [RAIL_C, RAIL_C]],
            ["Back", [-RAIL_C, RAIL_LEN / 2], vector(0, -1, 0), "BL", [-RAIL_C, RAIL_C]]];
    var rails = [];
    var corners = [];
    for (var i = 0; i < 4; i += 1)
    {
        const r = R[i];
        const b = rail(context, id + ("rail" ~ i), w(r[1][0], r[1][1], RAIL_Z0), r[2], RAIL_LEN);
        Intake::named(context, b, "Frame Rail " ~ r[0], "5712-27-FRM-01", "2x1x1/8 6061 tube, " ~ RAIL_LEN ~ " in, MAX pattern drilled (#10 on 0.5 in) every face, 3/16 in chamfer at each end's inboard edge", AL);
        rails = append(rails, b);
        const y = r[2];
        const x = cross(y, vector(0, 0, 1));
        const mid = id + ("mc" ~ i);
        opMateConnector(context, mid, { "coordSystem" : coordSystem(w(r[4][0], r[4][1], zTop), x, vector(0, 0, 1)), "owner" : b });
        setProperty(context, { "entities" : qCreatedBy(mid, EntityType.BODY), "propertyType" : PropertyType.NAME, "value" : "MK5n " ~ r[3] });
        corners = append(corners, [r[3], w(r[4][0], r[4][1], zTop), x, y]);
    }
    const railQ = qUnion(rails);
    // the module bolts (SDS: 4 and 5.5 in from the corner along each rail) on the rails' vertical holes
    // the rails' hole axes, read once (only the faces of the vertical holes: their walls are inside the
    // rails' top and bottom walls)
    const cyls = verticalAxes(context, evaluateQuery(context, qGeometry(qOwnedByBody(railQ, EntityType.FACE), GeometryType.CYLINDER)));
    var onHole = 0;
    var missing = [];
    for (var c in corners)
        for (var p in [c[1] + 4 * inch * c[3], c[1] + 5.5 * inch * c[3], c[1] - 4 * inch * c[2], c[1] - 5.5 * inch * c[2]])
        {
            if (holeAt(cyls, p))
                onHole += 1;
            else
                missing = append(missing, c[0]);
        }

    // --- belly pan -------------------------------------------------------------------------------------------
    const pz0 = RAIL_Z0 - PAN_T;
    const pan = cub(context, id + "pan", [-HALF, -HALF, pz0], [HALF, HALF, RAIL_Z0]);
    var tools = [];
    var k = 0;
    for (var sx in [-1, 1])
        for (var sy in [-1, 1])
        {
            tools = append(tools, cub(context, id + ("corner" ~ k), [sx * (HALF + 1), sy * (HALF + 1), pz0 - 1], [sx * (HALF - CORNER_CUT), sy * (HALF - CORNER_CUT), RAIL_Z0 + 1]));
            k += 1;
        }
    // pockets on a grid centred on the frame; a pocket only where it stays PAN_BORDER from the edge and 0.75 in
    // from a corner cut
    const grid = POCKET + WEB;
    const inner = HALF - PAN_BORDER;
    const cornerEdge = HALF - CORNER_CUT - 0.75;
    var pockets = 0;
    for (var i = -4; i < 4; i += 1)
        for (var j = -4; j < 4; j += 1)
        {
            const cx = (i + 0.5) * grid;
            const cy = (j + 0.5) * grid;
            const ex = abs(cx) + POCKET / 2;
            const ey = abs(cy) + POCKET / 2;
            if (ex > inner || ey > inner || (ex > cornerEdge && ey > cornerEdge))
                continue;
            tools = append(tools, cub(context, id + ("pocket" ~ pockets), [cx - POCKET / 2, cy - POCKET / 2, pz0 - 1], [cx + POCKET / 2, cy + POCKET / 2, RAIL_Z0 + 1]));
            pockets += 1;
        }
    // a #10 hole at every web crossing on the pan (not in a corner cut or under a rail)
    var gridHoles = 0;
    for (var i = -4; i <= 4; i += 1)
        for (var j = -4; j <= 4; j += 1)
        {
            const hx = i * grid;
            const hy = j * grid;
            if (abs(hx) > RAIL_C - RAIL_W / 2 - 0.5 || abs(hy) > RAIL_C - RAIL_W / 2 - 0.5)
                continue;
            if (abs(hx) > HALF - CORNER_CUT - 0.3 && abs(hy) > HALF - CORNER_CUT - 0.3)
                continue;
            tools = append(tools, cyl(context, id + ("gh" ~ gridHoles), [hx, hy, RAIL_Z0 + 1], [hx, hy, pz0 - 1], HOLE10 / 2));
            gridHoles += 1;
        }
    // rivet holes under the rails
    var rivets = 0;
    for (var t in RIVET_AT)
        for (var sd in [-1, 1])
        {
            tools = append(tools, cyl(context, id + ("rvx" ~ rivets), [t, sd * RAIL_C, RAIL_Z0 + 1], [t, sd * RAIL_C, pz0 - 1], HOLE10 / 2));
            tools = append(tools, cyl(context, id + ("rvy" ~ rivets), [sd * RAIL_C, t, RAIL_Z0 + 1], [sd * RAIL_C, t, pz0 - 1], HOLE10 / 2));
            rivets += 2;
        }
    cut(context, id + "panCut", pan, qUnion(tools));
    const panLb = Intake::lbOf(context, pan, RHO.al);
    const panSolidLb = (PER * PER - 4 * CORNER_CUT * CORNER_CUT) * PAN_T * 16.387 * RHO.al / 453.592;
    Intake::named(context, pan, "Frame Belly Pan", "5712-27-FRM-02", "1/8 in 6061 plate, laser-cut; " ~ pockets ~ " pockets, " ~ gridHoles
                ~ " #10 mounting holes on a " ~ grid ~ " in grid; riveted to the rails (" ~ rivets ~ " x 3/16 in)", AL);
    // rivet holes land on the rails' bottom MAX holes
    var rivOn = 0;
    for (var t in RIVET_AT)
        for (var sd in [-1, 1])
        {
            if (holeAt(cyls, w(t, sd * RAIL_C, RAIL_Z0)))
                rivOn += 1;
            if (holeAt(cyls, w(sd * RAIL_C, t, RAIL_Z0)))
                rivOn += 1;
        }

    // --- bumpers -----------------------------------------------------------------------------------------------
    var bump = [];
    var bumpParts = [];
    var pads = [];
    var brackets = [];
    var pins = [];
    var jp = [];
    var tp = [];
    const bb0 = s.bumperBottom / inch;
    const bb1 = bb0 + s.bumperHeight / inch;
    const bd = s.bumperDepth / inch;
    const padD = bd - BACKING;
    var bracketOn = 0;
    var bracketN = 0;
    if (bumpers)
    {
        // [name, axis normal (0 x, 1 y), side, backing span along the side (half), padding span (half)]
        const S = [["Front", 0, 1, HALF + BACKING, HALF + bd], ["Back", 0, -1, HALF + BACKING, HALF + bd],
                ["Left", 1, 1, HALF, HALF + BACKING], ["Right", 1, -1, HALF, HALF + BACKING]];
        for (var i = 0; i < 4; i += 1)
        {
            const sg = S[i];
            const n = sg[1];
            const sd = sg[2];
            // a point (in) from "out" (along the normal) and "along" (the other axis)
            const P = function(o, a, z) { return n == 0 ? [sd * o, a, z] : [a, sd * o, z]; };
            const back = cub(context, id + ("backing" ~ i), P(HALF, -sg[3], bb0), P(HALF + BACKING, sg[3], bb1));
            const pad = cub(context, id + ("pad" ~ i), P(HALF + BACKING, -sg[4], bb0), P(HALF + bd, sg[4], bb1));
            var bHoles = [];
            for (var a in BRACKET_AT)
            {
                // the angle: top leg on the rail top (out RAIL_C - 0.5 .. HALF), side leg on the backing's inside
                const g = cub(context, id + ("angT" ~ bracketN), P(HALF - ANGLE, a - ANGLE_L / 2, zTop), P(HALF, a + ANGLE_L / 2, zTop + ANGLE_T));
                const g2 = cub(context, id + ("angS" ~ bracketN), P(HALF - ANGLE_T, a - ANGLE_L / 2, zTop + ANGLE_T), P(HALF, a + ANGLE_L / 2, zTop + ANGLE));
                opBoolean(context, id + ("ang" ~ bracketN), { "tools" : qUnion([g, g2]), "operationType" : BooleanOperationType.UNION });
                const ang = qUnion([g, g2]);
                var gh = [cyl(context, id + ("pinH" ~ bracketN), P(RAIL_C, a, zTop + 1), P(RAIL_C, a, zTop - 0.5), HOLE10 / 2)];
                for (var e in [-0.5, 0.5])
                {
                    const zb = zTop + 0.6;
                    const hid = id + ("bH" ~ bracketN ~ (e > 0 ? "a" : "b"));
                    gh = append(gh, cyl(context, hid, P(HALF - ANGLE_T - 0.2, a + e, zb), P(HALF + BACKING + 0.2, a + e, zb), HOLE10 / 2));
                    bHoles = append(bHoles, cyl(context, id + ("bK" ~ bracketN ~ (e > 0 ? "a" : "b")), P(HALF - 0.2, a + e, zb), P(HALF + BACKING + 0.2, a + e, zb), HOLE10 / 2));
                    // head under the padding on the backing's outside, Nylock on the angle's inside
                    const o = P(HALF + BACKING, a + e, zb);
                    jp = append(jp, { "name" : "bumper" ~ i ~ "_" ~ bracketN ~ (e > 0 ? "a" : "b"), "origin" : w(o[0], o[1], o[2]),
                                "axis" : n == 0 ? vector(-sd, 0, 0) : vector(0, -sd, 0), "head" : "button", "grip" : BACKING + ANGLE_T });
                }
                cut(context, id + ("angHoles" ~ bracketN), ang, qUnion(gh));
                Intake::named(context, ang, "Frame Bumper Bracket", "5712-27-FRM-05", "1x1x1/8 6061 angle, 2 in; 2 x #10 to the backing, a 3/16 in hole over the rail's top MAX hole for the quick-release pin", AL);
                brackets = append(brackets, ang);
                tp = append(tp, [ang, "bracket" ~ bracketN]);
                // the pin: 3/16 in through the angle and the rail's top wall (a stand-in: head 0.5 in, shank 1 in)
                const pinQ = qUnion([cyl(context, id + ("pinS" ~ bracketN), P(RAIL_C, a, zTop + ANGLE_T), P(RAIL_C, a, zTop - 0.75), 0.09),
                            cyl(context, id + ("pinK" ~ bracketN), P(RAIL_C, a, zTop + ANGLE_T + 0.15), P(RAIL_C, a, zTop + ANGLE_T), 0.25)]);
                opBoolean(context, id + ("pin" ~ bracketN), { "tools" : pinQ, "operationType" : BooleanOperationType.UNION });
                const pin = pinQ;
                Intake::named(context, pin, "Frame Bumper Pin", "", "3/16 in quick-release (detent) pin, about 1 in grip, through the bracket into the rail's top MAX hole (stand-in)", undefined);
                pins = append(pins, pin);
                const pc = P(RAIL_C, a, zTop);
                if (holeAt(cyls, w(pc[0], pc[1], pc[2])))
                    bracketOn += 1;
                bracketN += 1;
            }
            cut(context, id + ("backHoles" ~ i), back, qUnion(bHoles));
            Intake::named(context, back, "Frame Bumper Backing " ~ sg[0], n == 0 ? "5712-27-FRM-03" : "5712-27-FRM-04",
                "3/4 in plywood, " ~ r4(2 * sg[3]) ~ " x " ~ r4(bb1 - bb0) ~ " in" ~ (n == 0 ? ", wraps the corners" : ""), PLY);
            Intake::named(context, pad, "Frame Bumper Padding " ~ sg[0], n == 0 ? "5712-27-FRM-06" : "5712-27-FRM-07",
                "pool noodles, " ~ r4(padD) ~ " in deep (drawn as a block), under the bumper fabric", FOAM);
            bumpParts = append(bumpParts, back);
            tp = append(tp, [back, "backing" ~ i]);
            pads = append(pads, pad);
        }
    }
    const fas = Fasteners::cxFasteners(context, id + "fas", jp, tp);

    // --- checks ----------------------------------------------------------------------------------------------
    // the wheels' swept volumes (the measured 4 in x 2.25 in wheel turning about its centre) against the pan,
    // and their clearance to the rails (the rails stop short of the corners for it)
    var sweeps = [];
    k = 0;
    for (var sx in [-1, 1])
        for (var sy in [-1, 1])
        {
            const wx = sx * (HALF - WHEEL_IN);
            const wy = sy * (HALF - WHEEL_IN);
            sweeps = append(sweeps, cyl(context, id + ("sweep" ~ k), [wx, wy, 2 * WHEEL_R], [wx, wy, 0], sqrt(WHEEL_R * WHEEL_R + WHEEL_W * WHEEL_W / 4)));
            k += 1;
        }
    const sweepQ = qUnion(sweeps);
    const wheelPan = clashNames(context, sweepQ, pan);
    const wheelRail = evDistance(context, { "side0" : sweepQ, "side1" : railQ }).distance / inch;
    opDeleteBodies(context, id + "sweepDel", { "entities" : sweepQ });
    // the parts that can meet (the padding is foam over the bolt heads: left out): the frame (rails, pan)
    // against the bumper hardware, the backings against the brackets, the fasteners against everything
    const solid = concatenateArrays([rails, [pan], bumpParts, brackets, pins]);
    const frameQ = qUnion([railQ, pan]);
    const hw = qUnion(concatenateArrays([bumpParts, brackets, pins]));
    var clashes = Intake::hard(context, hw, frameQ) + Intake::hard(context, railQ, pan);
    if (bumpers)
        clashes += Intake::hard(context, qUnion(brackets), qUnion(bumpParts)) + Intake::hard(context, qUnion(pins), qUnion(brackets));
    clashes += Intake::hard(context, fas.bodies, qUnion(solid));
    // corners: a point just outside each corner, mid-height in the bumper zone, inside a padding block
    var covered = 0;
    if (bumpers)
        for (var sx in [-1, 1])
            for (var sy in [-1, 1])
                if (size(evaluateQuery(context, qContainsPoint(qUnion(pads), w(sx * (HALF + bd / 2), sy * (HALF + bd / 2), (bb0 + bb1) / 2)))) > 0)
                    covered += 1;

    // mass and CG: drawn parts at their material, the rest ESTIMATED lumps
    const railLb = Intake::lbOf(context, railQ, RHO.al);
    const bracketLb = Intake::lbOf(context, qUnion(brackets), RHO.al);
    const backLb = Intake::lbOf(context, qUnion(bumpParts), RHO.ply);
    const padLb = Intake::lbOf(context, qUnion(pads), RHO.foam);
    var groups = [[railLb, centroidOf(context, railQ)], [panLb, centroidOf(context, pan)],
            [4 * MK5N_LB, vector(0, 0, RAIL_Z0 + 1)], [BATTERY_LB + ELEC_LB, vector(0, 0, RAIL_Z0 + 1.75)]];
    const baseLb = railLb + panLb + 4 * MK5N_LB + BATTERY_LB + ELEC_LB;
    var cgBase = vector(0, 0, 0);
    for (var g in groups)
        cgBase += g[0] * g[1];
    cgBase = cgBase / baseLb;
    const bumperLb = backLb + padLb + bracketLb;
    var cgAll = cgBase * baseLb;
    if (bumpers)
        cgAll += backLb * centroidOf(context, qUnion(bumpParts)) + padLb * centroidOf(context, qUnion(pads)) + bracketLb * centroidOf(context, qUnion(brackets));
    cgAll = cgAll / (baseLb + bumperLb);
    const all = qUnion(concatenateArrays([solid, pads, [fas.bodies]]));
    const nParts = size(evaluateQuery(context, all));
    const bbAll = evBox3d(context, { "topology" : all, "tight" : true });

    lines = append(lines, "arch frame_detail size_in:" ~ r4(PER) ~ "x" ~ r4(PER) ~ " perimeter_in:" ~ r4(4 * PER) ~ " rails:2x1x" ~ RAIL_T ~ " rail_len_in:" ~ r4(RAIL_LEN)
                ~ " rail_z_in:" ~ r4(RAIL_Z0) ~ ".." ~ r4(zTop) ~ " pan_bottom_in:" ~ r4(pz0) ~ " outside_in:" ~ r4((bbAll.maxCorner[0] - bbAll.minCorner[0]) / inch) ~ "x"
                ~ r4((bbAll.maxCorner[1] - bbAll.minCorner[1]) / inch) ~ " parts:" ~ nParts ~ " detail:yes");
    var wheelNote = " OK (wheel " ~ WHEEL_IN ~ " in from each edge, measured)";
    if (wheelPan > 0)
        wheelNote = " WARNING a wheel sweeps through the pan";
    else if (wheelRail < 0.001)
        wheelNote = " WARNING a wheel sweeps into a rail";
    lines = append(lines, "check frame_detail modules bolts_on_holes:" ~ onHole ~ "/16" ~ (onHole == 16 ? " OK every MK5n bolt on a rail hole" : " WARNING missing at " ~ toString(missing))
                ~ " wheel_sweep_vs_pan:" ~ wheelPan ~ " wheel_sweep_to_rail_in:" ~ r4(wheelRail) ~ wheelNote);
    lines = append(lines, "check frame_detail pan pockets:" ~ pockets ~ " web_in:" ~ WEB ~ " mount_holes:" ~ gridHoles ~ " grid_in:" ~ grid ~ " rivets:" ~ rivets
                ~ " rivets_on_rail_holes:" ~ rivOn ~ "/" ~ rivets ~ " rivet:3/16 grip_in:" ~ r4(PAN_T + RAIL_T) ~ " pan_lb:" ~ r2(panLb) ~ " solid_lb:" ~ r2(panSolidLb)
                ~ (rivOn == rivets ? " OK" : " WARNING a rivet misses a rail hole"));
    if (bumpers)
    {
        lines = append(lines, "check frame_detail bumpers zone_in:" ~ r4(bb0) ~ ".." ~ r4(bb1) ~ " depth_in:" ~ r4(bd) ~ " backing_in:" ~ BACKING ~ " padding_in:" ~ r4(padD)
                    ~ " corners_covered:" ~ covered ~ "/4 brackets:" ~ bracketN ~ " pins_on_rail_holes:" ~ bracketOn ~ "/" ~ bracketN ~ " bumpers_lb:" ~ r2(bumperLb)
                    ~ " spec_lb:" ~ r2(s.bumperLb) ~ ((covered == 4 && bracketOn == bracketN) ? " OK off without tools (pull 8 pins)" : " WARNING"));
    }
    lines = append(lines, "check frame_detail clash parts:" ~ size(solid) ~ " fasteners:" ~ fas.placed ~ " clashes:" ~ clashes ~ " fastener_check:" ~ (fas.ok ? "PASS" : "FAIL")
                ~ (clashes == 0 ? " OK" : " WARNING parts overlap"));
    lines = append(lines, "check frame_detail mass rails_lb:" ~ r2(railLb) ~ " pan_lb:" ~ r2(panLb) ~ " mk5n_lb:" ~ r2(4 * MK5N_LB) ~ " battery_electronics_lb:" ~ r2(BATTERY_LB + ELEC_LB)
                ~ " base_lb:" ~ r2(baseLb) ~ " spec_lb:" ~ r2(s.lb) ~ " with_bumpers_lb:" ~ r2(baseLb + bumperLb) ~ " (ESTIMATED: modules " ~ MK5N_LB ~ " lb each, battery "
                ~ BATTERY_LB ~ ", electronics " ~ ELEC_LB ~ " lb as one lump on the pan, not placed)");
    lines = append(lines, "check frame_detail cg base_in:" ~ r4(cgBase[0]) ~ "," ~ r4(cgBase[1]) ~ "," ~ r4(cgBase[2]) ~ " with_bumpers_in:"
                ~ r4(cgAll[0]) ~ "," ~ r4(cgAll[1]) ~ "," ~ r4(cgAll[2]) ~ " (no mechanisms: each detail adds its own)");
    gaps = ["modules: the four MK5n go in the frame assembly on the \"MK5n\" connectors (layout B at back left), not here",
            "raised front: frame_26x26.fs's F1 option (front rail as stubs, a beam above) isn't carried over; decide with the intake",
            "bumpers: fabric, numbers and the alliance colours; the corner joints of the backing (brackets or glue blocks)",
            "mounts: cross members or gussets for a mechanism's feet (EL5) go with that mechanism"];
    for (var g in gaps)
        lines = append(lines, "frame_detail gap " ~ g);

    const conn = { "top" : zTop, "pan" : RAIL_Z0, "rail" : RAIL_C };
    return { "name" : "frame", "all" : all, "lines" : lines, "conn" : conn, "lb" : baseLb, "bumperLb" : bumperLb };
}

// The detailed frame on its own, with or without bumpers.
annotation { "Feature Type Name" : "Cortex frame detail" }
export const cxFrameDetailFeature = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        annotation { "Name" : "Bumpers", "Default" : true }
        definition.bumpers is boolean;
    }
    {
        const fs = cxFrameSpec(26 * inch, 26 * inch);
        const r = cxFrameDetail(context, id + "frame", fs, definition.bumpers);
        for (var l in r.lines)
            println("CX " ~ l);
    });
