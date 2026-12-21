FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");

// Cortex concept archetypes. One Feature Studio:
//   cxFrame     - swerve frame block (26 x 26 in MK5n by default, any size), deck, bumper envelope
//   cxIntake    - over-the-bumper roller intake on a pivot, poses stow / intake, Kraken X44 roller
//   cxShooter   - hooded flywheel, `lanes` pieces wide, Kraken X60 slot(s), its exits at every hood
//                 setting across its range
//   cxHopper    - hopper / indexer: bin, floor rollers (X60), near-upright feeder (X60) into the shooter;
//                 pieces held
//   cxHandoff   - does one archetype's handoff_out meet the next one's handoff_in (a warning)
// and two features: "Cortex concept" (the robot at a stand in the FIELD FRAME, its CX lines read by
// `uv run python -m cortex.concept fly`) and "Cortex archetype bench" (cases with PASS/FAIL lines).
//
// The contract every archetype keeps (the plan's "Archetypes, done better"):
//   - envelope geometry from a few numbers, built in the ROBOT FRAME: origin on the carpet under the
//     frame centre, +x forward, +z up; the concept moves the whole robot to its stand;
//   - named connectors, the same names its detailed version keeps: mount, pivot, mouth, handoff_out,
//     handoff_in, exit<n> ({ p, x, z }: z is the direction a piece moves, or the axis of a pivot);
//   - the pose as a parameter (CxPose), every check printed at that pose;
//   - a mass estimate (lb) carried by the bodies' materials: an envelope is mostly air, so each
//     archetype's material has the density that makes Onshape's mass properties read the estimate;
//   - Kraken slots (X60 / X44 only, team rule) with the reduction, as envelope bodies;
//   - "CX ..." report lines (returned as text; the feature prints them);
//   - a detail recipe in its header: how the real one is built (placer, fasteners, FRCShaper).
// Every number marked ESTIMATED is a placeholder until it is calibrated. Masses are always ESTIMATED.

// --- Krakens (team rule: X60 and X44 only) ----------------------------------------------------
// free_rpm: cortex/calc/motors.py (ReCalc Motor.ts L326-339, L396-409). r: housing radius measured
// on FRCDesignLib's models (motors.fs bench, docs/capabilities.md). lb: X44 0.75 (FRCDesignLib's
// WCP-0941 properties); X60 1.2 ESTIMATED. len (face to back cap) ESTIMATED.
// stall_nm / stall_a: CTRE's dyno stall row (cortex/calc/motors.py, non-FOC), for the joints' torque checks
// and move times (the stator current limit makes kT x limit the most a motor gives: STATOR_A, ReCalc's default).
export const KRAKEN = {
        "X60" : { "free_rpm" : 6065, "r" : 1.3479, "len" : 2.6, "lb" : 1.2, "stall_nm" : 7.157, "stall_a" : 374.38 },
        "X44" : { "free_rpm" : 7757, "r" : 0.9739, "len" : 2.3, "lb" : 0.75, "stall_nm" : 4.113, "stall_a" : 279.10 }
    };
const STATOR_A = 80;

// a motor beside a bin wall: the wall's 1/4 in plate, a 1 in belt gap, a 1/4 in motor plate, the motor, and
// 1/4 in to the frame perimeter (2026-12-07; the bins were sized for a motor flat on the wall, 0.5 in, which
// leaves no belt gap)
const SIDE_DRIVE = 0.25 + 1.0 + 0.25 + 0.25;

export enum CxPose
{
    annotation { "Name" : "Score" }
    SCORE,
    annotation { "Name" : "Intake" }
    INTAKE,
    annotation { "Name" : "Stow" }
    STOW
}

// --- small helpers ----------------------------------------------------------------------------
// a CX line: printed (the notices panel) and kept in the studio's `cxLines` variable, so one REST call reads
// every line back (tools/onshape_rest.js, cx.cxLines). Later features append to what earlier ones kept.
export function cxSay(context is Context, s is string)
{
    var prev = try silent(getVariable(context, "cxLines"));
    if (prev == undefined)
        prev = [];
    println("CX " ~ s);
    setVariable(context, "cxLines", append(prev, "CX " ~ s));
}

function w(x is number, y is number, z is number) returns Vector
{
    return vector(x, y, z) * inch;
}

function r4(x is number) returns string
{
    return toString(roundToPrecision(x, 4));
}

function r2(x is number) returns string
{
    return toString(roundToPrecision(x, 2));
}

function inV(v is Vector) returns string
{
    return r4(v[0] / inch) ~ "," ~ r4(v[1] / inch) ~ "," ~ r4(v[2] / inch);
}

function mV(v is Vector) returns string
{
    return r4(v[0] / meter) ~ "," ~ r4(v[1] / meter) ~ "," ~ r4(v[2] / meter);
}

function dV(v is Vector) returns string
{
    return r4(v[0]) ~ "," ~ r4(v[1]) ~ "," ~ r4(v[2]);
}

function cl(x, lo, hi)
{
    return min(max(x, lo), hi);
}

// a part's name in the Parts list: "Concept " dropped, a block's link named in words ("tele.stage2_l" -> "tele stage 2
// left")
function cxName(context is Context, q is Query, n is string)
{
    setProperty(context, { "entities" : q, "propertyType" : PropertyType.NAME, "value" : cxPartName(n) });
}

export function cxPartName(n is string) returns string
{
    var s = n;
    const m = match(s, "Concept (.*)");
    if (m.hasMatch)
        s = m.captures[1];
    s = replace(s, "[.]", " ");
    s = replace(s, "_l$", " left");
    s = replace(s, "_r$", " right");
    s = replace(s, "stage([0-9])", "stage $1");
    return s;
}

// One material for these bodies: the density that spreads `lb` over their volume. Returns
// [{ q, lb }] per body (for the centre of mass).
export function cxMass(context is Context, bodies is array, lb is number, label is string) returns array
{
    var vol = 0 * meter ^ 3;
    var vols = [];
    for (var b in bodies)
    {
        const v = evVolume(context, { "entities" : b });
        vols = append(vols, v);
        vol += v;
    }
    const rho = lb * pound / vol;
    const mat = material("Concept " ~ label ~ " (" ~ r2(lb) ~ " lb, estimated)", rho);
    var out = [];
    for (var i = 0; i < size(bodies); i += 1)
    {
        setProperty(context, { "entities" : bodies[i], "propertyType" : PropertyType.MATERIAL, "value" : mat });
        out = append(out, { "q" : bodies[i], "lb" : (rho * vols[i]) / pound });
    }
    return out;
}

export function conn(p is Vector, x is Vector, z is Vector) returns map
{
    return { "p" : p, "x" : normalize(x), "z" : normalize(z) };
}

export function connLine(arch is string, n is string, c is map) returns string
{
    return "conn " ~ arch ~ "." ~ n ~ " p_in:" ~ inV(c.p) ~ " d:" ~ dV(c.z);
}

// A Kraken slot as an envelope cylinder: face centre, axis from the face into the motor body.
function cxMotorBody(context is Context, id is Id, kind is string, role is string, face is Vector, axis is Vector) returns map
{
    const k = KRAKEN[kind];
    fCylinder(context, id, { "bottomCenter" : face, "topCenter" : face + normalize(axis) * k.len * inch, "radius" : k.r * inch });
    const q = qCreatedBy(id, EntityType.BODY);
    cxLook(context, q, "Kraken " ~ kind ~ " slot (" ~ role ~ ")", "motor");
    return cxMass(context, [q], k.lb, "Kraken " ~ kind)[0];
}

// --- looks -------------------------------------------------------
// What each archetype is drawn as: rails, modules, rollers, see-through walls,
// flywheels, a hood arc. The envelope bodies still carry every number (mass, centre of mass, boxes,
// connectors are pure math); an archetype returns the envelope bodies its look replaces as `ghost`,
// and the concept deletes them once its lines are printed (cxDropGhosts). Its `look` is everything
// left to see; the concept moves it with the envelope. One appearance per subsystem, in every concept.
// Proportions of the MK5n, battery and controller are ESTIMATED (drawn only; the numbers are the frame's).
// Frame and drive dark grey, elevator and telescope tubes
// aluminium, arm and wrist one accent, motors black, bumpers the alliance's; pieces in the pack's colours (DRAWN).
const LOOK = {
        "frame" : { "rgb" : [0.24, 0.25, 0.27], "a" : 1, "name" : "dark_grey" },
        "wheel" : { "rgb" : [0.06, 0.06, 0.07], "a" : 1, "name" : "black" },
        "bumper_red" : { "rgb" : [0.85, 0.12, 0.12], "a" : 1, "name" : "red" },
        "bumper_blue" : { "rgb" : [0.12, 0.32, 0.85], "a" : 1, "name" : "blue" },
        "battery" : { "rgb" : [0.10, 0.10, 0.11], "a" : 1, "name" : "black" },
        "electronics" : { "rgb" : [0.15, 0.55, 0.30], "a" : 1, "name" : "green" },
        "intake" : { "rgb" : [1.00, 0.55, 0.10], "a" : 1, "name" : "orange" },
        "storage" : { "rgb" : [0.20, 0.70, 0.85], "a" : 1, "name" : "teal" },
        "storageWall" : { "rgb" : [0.20, 0.70, 0.85], "a" : 0.25, "name" : "teal_see_through" },
        "shooter" : { "rgb" : [0.55, 0.35, 0.85], "a" : 1, "name" : "violet" },
        "turret" : { "rgb" : [0.95, 0.78, 0.15], "a" : 1, "name" : "yellow" },
        "elevator" : { "rgb" : [0.80, 0.82, 0.85], "a" : 1, "name" : "aluminium" },
        "arm" : { "rgb" : [1.00, 0.60, 0.05], "a" : 1, "name" : "orange" },
        "wrist" : { "rgb" : [1.00, 0.60, 0.05], "a" : 1, "name" : "orange" },
        "motor" : { "rgb" : [0.04, 0.04, 0.05], "a" : 1, "name" : "black" },
        "target" : { "rgb" : [0.72, 0.52, 0.95], "a" : 0.35, "name" : "lilac_see_through" },
        "custom" : { "rgb" : [0.55, 0.75, 0.95], "a" : 0.6, "name" : "light_blue_see_through" },
        "polycarb" : { "rgb" : [0.80, 0.88, 0.95], "a" : 0.55, "name" : "clear" },
        "aluminum" : { "rgb" : [0.80, 0.82, 0.85], "a" : 1, "name" : "aluminium" },
        "plywood" : { "rgb" : [0.82, 0.66, 0.45], "a" : 1, "name" : "plywood" },
        "roller" : { "rgb" : [0.20, 0.55, 0.30], "a" : 1, "name" : "green" }
    };

// sheet stock for rough plates, lb per cubic inch (ESTIMATED from catalogue densities: polycarbonate 1.20 g/cc,
// 6061 2.70, birch plywood 0.60)
const SHEET_LB_IN3 = { "polycarb" : 0.0433, "aluminum" : 0.0975, "plywood" : 0.0217 };

// "All": one tint per pose (see-through copies of the moving links), in pose order after the first
const POSE_TINTS = [[0.15, 0.45, 1.00], [0.10, 0.80, 0.30], [0.95, 0.20, 0.70], [0.00, 0.80, 0.85], [0.95, 0.85, 0.10],
        [0.60, 0.30, 0.95], [0.95, 0.40, 0.20], [0.40, 0.65, 0.20], [0.30, 0.30, 0.90], [0.85, 0.55, 0.75], [0.20, 0.55, 0.55],
        [0.75, 0.75, 0.30], [0.55, 0.35, 0.20], [0.50, 0.85, 0.95], [0.95, 0.65, 0.55]];
const GHOST_A = 0.18;

// the legend, printed once per concept ("CX look ...")
export function cxLookLine(alliance is string) returns string
{
    return "look frame:" ~ LOOK.frame.name ~ " wheels:" ~ LOOK.wheel.name ~ " bumpers:" ~ LOOK["bumper_" ~ alliance].name
        ~ " battery:" ~ LOOK.battery.name ~ " electronics:" ~ LOOK.electronics.name ~ " intake:" ~ LOOK.intake.name
        ~ " storage:" ~ LOOK.storage.name ~ " storage_walls:" ~ LOOK.storageWall.name ~ " shooter:" ~ LOOK.shooter.name
        ~ " turret:" ~ LOOK.turret.name ~ " motors:" ~ LOOK.motor.name;
}

function cxLook(context is Context, q is Query, n is string, kind is string) returns Query
{
    cxName(context, q, n);
    const c = LOOK[kind];
    setProperty(context, { "entities" : q, "propertyType" : PropertyType.APPEARANCE, "value" : color(c.rgb[0], c.rgb[1], c.rgb[2], c.a) });
    return q;
}

function lBox(context is Context, id is Id, c1 is Vector, c2 is Vector, n is string, kind is string) returns Query
{
    fCuboid(context, id, { "corner1" : c1, "corner2" : c2 });
    return cxLook(context, qCreatedBy(id, EntityType.BODY), n, kind);
}

function lCyl(context is Context, id is Id, a is Vector, b is Vector, r is ValueWithUnits, n is string, kind is string) returns Query
{
    fCylinder(context, id, { "bottomCenter" : a, "topCenter" : b, "radius" : r });
    return cxLook(context, qCreatedBy(id, EntityType.BODY), n, kind);
}

// a tube from a to b, radii ro (outside) and ri (inside)
function lTube(context is Context, id is Id, a is Vector, b is Vector, ro is ValueWithUnits, ri is ValueWithUnits, n is string, kind is string) returns Query
{
    const d = normalize(b - a) * 0.1 * inch;
    fCylinder(context, id + "o", { "bottomCenter" : a, "topCenter" : b, "radius" : ro });
    fCylinder(context, id + "i", { "bottomCenter" : a - d, "topCenter" : b + d, "radius" : ri });
    opBoolean(context, id + "cut", { "tools" : qCreatedBy(id + "i", EntityType.BODY), "targets" : qCreatedBy(id + "o", EntityType.BODY), "operationType" : BooleanOperationType.SUBTRACTION });
    return cxLook(context, qCreatedBy(id + "o", EntityType.BODY), n, kind);
}

// an annular sector, radii r0..r1, angles a0..a1 in the plane (from xDir toward normal x xDir), centred
// on `origin` and `t` thick along `normal`; a whole ring when it spans 360 deg or more
function lSector(context is Context, id is Id, origin is Vector, normal is Vector, xDir is Vector, r0 is ValueWithUnits, r1 is ValueWithUnits,
    a0 is ValueWithUnits, a1 is ValueWithUnits, t is ValueWithUnits, n is string, kind is string) returns Query
{
    const sk = newSketchOnPlane(context, id + "sk", { "sketchPlane" : plane(origin, normal, xDir) });
    const zero = vector(0, 0) * inch;
    if (abs(a1 - a0) >= 359.99 * degree)
    {
        skCircle(sk, "o", { "center" : zero, "radius" : r1 });
        skCircle(sk, "i", { "center" : zero, "radius" : r0 });
    }
    else
    {
        const am = (a0 + a1) / 2;
        skArc(sk, "o", { "start" : vector(r1 * cos(a0), r1 * sin(a0)), "mid" : vector(r1 * cos(am), r1 * sin(am)), "end" : vector(r1 * cos(a1), r1 * sin(a1)) });
        skLineSegment(sk, "e1", { "start" : vector(r1 * cos(a1), r1 * sin(a1)), "end" : vector(r0 * cos(a1), r0 * sin(a1)) });
        skArc(sk, "i", { "start" : vector(r0 * cos(a1), r0 * sin(a1)), "mid" : vector(r0 * cos(am), r0 * sin(am)), "end" : vector(r0 * cos(a0), r0 * sin(a0)) });
        skLineSegment(sk, "e0", { "start" : vector(r0 * cos(a0), r0 * sin(a0)), "end" : vector(r1 * cos(a0), r1 * sin(a0)) });
    }
    skSolve(sk);
    opExtrude(context, id + "x", { "entities" : qSketchRegion(id + "sk", true), "direction" : normal, "endBound" : BoundingType.BLIND, "endDepth" : t });
    opDeleteBodies(context, id + "del", { "entities" : qCreatedBy(id + "sk", EntityType.BODY) });
    return cxLook(context, qCreatedBy(id + "x", EntityType.BODY), n, kind);
}

// the look's own material: `lb` spread over its bodies (the motors keep theirs), so Onshape's mass
// properties still read the estimate once the envelope is gone
function lookMass(context is Context, bodies is array, lb is number, label is string)
{
    if (size(bodies) > 0 && lb > 0)
        cxMass(context, bodies, lb, label);
}

// the envelope bodies a look replaces, deleted once every line is printed
export function cxDropGhosts(context is Context, id is Id, archs is array)
{
    var g = [];
    for (var a in archs)
        if (a.ghost != undefined)
            g = concatenateArrays([g, a.ghost]);
    if (size(g) > 0)
        opDeleteBodies(context, id, { "entities" : qUnion(g) });
}

export function lookOf(a is map) returns array
{
    return a.look == undefined ? [] : a.look;
}

// One line per motor role: what the rate budget (cortex/calc's Kraken curves) and the detail stage read.
// outD: the driven roller's or wheel's diameter (in), or 0.
export function motorLine(arch is string, role is string, kind is string, count is number, reduction is number, outD is number) returns string
{
    const rpm = KRAKEN[kind].free_rpm / reduction;
    var s = "motor arch:" ~ arch ~ " role:" ~ role ~ " kind:" ~ kind ~ " count:" ~ count ~ " reduction:" ~ r4(reduction) ~ " out_free_rpm:" ~ r2(rpm);
    if (outD > 0)
        s ~= " out_d_in:" ~ r4(outD) ~ " surface_free_ftps:" ~ r2(rpm / 60 * PI * outD / 12);
    return s;
}

// =============================================================================================
// FRAME. Detail recipe: frame_detail.fs (rails 2x1 on edge, not joined at the corners) + four SDS
// MK5n from FRCDesignLib (pinned in docs/pins.md) fastened to its corner connectors, layout B at
// back-left (decisions.md); inserted into subsystem assemblies as a sub-assembly. Bumpers drawn there too.
// s: length, width (frame perimeter), bottom (rail bottom), deck (top everything mounts on),
//    bumperDepth (out from the frame perimeter), bumperBottom, bumperHeight, lb (no bumpers), bumperLb
// Connectors: mount (deck centre), front (front edge of the deck, mid width).
// =============================================================================================
export function cxFrameSpec(length, width) returns map
{
    // bumper: within the game pack's limits (depth <= 4.0 in, zone 2.5 to 5.75 in filled); 2.5 in padding
    // + 3/4 in backing. Masses ESTIMATED: drive base with MK5n, battery and electronics 55 lb, bumpers
    // 14 lb. piece: the game piece's size, read by the intake, hopper and shooter (a concept sets it).
    return { "length" : length, "width" : width, "bottom" : 1.75 * inch, "deck" : 5 * inch, "piece" : 5.91 * inch,
            "bumperDepth" : 3.25 * inch, "bumperBottom" : 1.5 * inch, "bumperHeight" : 4.5 * inch,
            "lb" : 55, "bumperLb" : 14, "alliance" : "red" };
}

// The frame drawn: four 2x1 rails on edge (frame_detail.fs: centre lines 0.5 in in, 8.5 in short, not
// joined), a belly pan with the corners cut 7 in for the modules, an MK5n block at each corner (top plate on
// the rails, a housing up to the deck, a 4 x 2.25 in wheel), two 2x1 deck rails on the side rails (the level
// the mechanisms stand on), the battery lying flat at the back and the controller (SystemCore) at the
// front on the belly pan. Measured on the MK5n: rails 1.75 in off the floor, wheel 2.625 in in from each
// frame edge. ESTIMATED: plate 5.25 in square, housing 2 in radius; battery 7.13 x 6.57 x 3.01 in (a 12 V 18 Ah SLA); controller drawn 5.9 x 5.75 x 1.4 in.
function frameLook(context is Context, id is Id, s is map) returns map
{
    const L = s.length;
    const W = s.width;
    const b = s.bottom;
    const top = b + 2 * inch;
    const gap = 4.25 * inch;
    var metal = [];
    var wheels = [];
    for (var sx in [-1, 1])
        metal = append(metal, lBox(context, id + ("railX" ~ (sx > 0 ? "F" : "B")), vector(sx * L / 2, -(W / 2 - gap), b), vector(sx * (L / 2 - inch), W / 2 - gap, top),
                    "Concept frame rail " ~ (sx > 0 ? "front" : "back"), "frame"));
    for (var sy in [-1, 1])
    {
        metal = append(metal, lBox(context, id + ("railY" ~ (sy > 0 ? "L" : "R")), vector(-(L / 2 - gap), sy * W / 2, b), vector(L / 2 - gap, sy * (W / 2 - inch), top),
                    "Concept frame rail " ~ (sy > 0 ? "left" : "right"), "frame"));
        metal = append(metal, lBox(context, id + ("deck" ~ (sy > 0 ? "L" : "R")), vector(-(L / 2 - 5.5 * inch), sy * W / 2, top), vector(L / 2 - 5.5 * inch, sy * (W / 2 - inch), s.deck),
                    "Concept deck rail " ~ (sy > 0 ? "left" : "right"), "frame"));
    }
    // belly pan inside the rails, the module corners cut out
    fCuboid(context, id + "pan", { "corner1" : vector(-(L / 2 - inch), -(W / 2 - inch), b), "corner2" : vector(L / 2 - inch, W / 2 - inch, b + 0.125 * inch) });
    var cuts = [];
    for (var sx in [-1, 1])
        for (var sy in [-1, 1])
        {
            const cid = id + ("panCut" ~ (sx > 0 ? "F" : "B") ~ (sy > 0 ? "L" : "R"));
            fCuboid(context, cid, { "corner1" : vector(sx * L / 2, sy * W / 2, b - inch), "corner2" : vector(sx * (L / 2 - 7 * inch), sy * (W / 2 - 7 * inch), b + inch) });
            cuts = append(cuts, qCreatedBy(cid, EntityType.BODY));
        }
    opBoolean(context, id + "panCut", { "tools" : qUnion(cuts), "targets" : qCreatedBy(id + "pan", EntityType.BODY), "operationType" : BooleanOperationType.SUBTRACTION });
    metal = append(metal, cxLook(context, qCreatedBy(id + "pan", EntityType.BODY), "Concept belly pan", "frame"));
    // MK5n at the corners
    for (var sx in [-1, 1])
        for (var sy in [-1, 1])
        {
            const tag = (sx > 0 ? "F" : "B") ~ (sy > 0 ? "L" : "R");
            const wc = vector(sx * (L / 2 - 2.625 * inch), sy * (W / 2 - 2.625 * inch), 2 * inch);
            metal = append(metal, lBox(context, id + ("plate" ~ tag), vector(sx * L / 2, sy * W / 2, top), vector(sx * (L / 2 - 5.25 * inch), sy * (W / 2 - 5.25 * inch), top + 0.25 * inch),
                        "Concept MK5n " ~ tag ~ " plate", "frame"));
            metal = append(metal, lCyl(context, id + ("housing" ~ tag), vector(wc[0], wc[1], top + 0.25 * inch), vector(wc[0], wc[1], s.deck), 2 * inch,
                        "Concept MK5n " ~ tag ~ " housing", "frame"));
            wheels = append(wheels, lCyl(context, id + ("wheel" ~ tag), wc - vector(0 * inch, 1.125 * inch, 0 * inch), wc + vector(0 * inch, 1.125 * inch, 0 * inch), 2 * inch,
                        "Concept MK5n " ~ tag ~ " wheel", "wheel"));
        }
    const z = b + 0.125 * inch;
    const battery = lBox(context, id + "battery", vector(-L / 2 + 1.25 * inch, -3.565 * inch, z), vector(-L / 2 + 7.82 * inch, 3.565 * inch, z + 3.01 * inch),
        "Concept battery (12 V)", "battery");
    const rio = lBox(context, id + "rio", vector(L / 2 - 7.15 * inch, -2.875 * inch, z), vector(L / 2 - 1.25 * inch, 2.875 * inch, z + 1.4 * inch),
        "Concept controller (SystemCore)", "electronics");
    lookMass(context, concatenateArrays([metal, wheels, [rio]]), s.lb - BATTERY_LB, "frame");
    lookMass(context, [battery], BATTERY_LB, "battery");
    return { "owner" : metal[0], "bodies" : concatenateArrays([metal, wheels, [battery, rio]]) };
}

export function cxFrame(context is Context, id is Id, s is map) returns map
{
    const L = s.length;
    const W = s.width;
    const bd = s.bumperDepth;
    const z0 = s.bumperBottom;
    const z1 = s.bumperBottom + s.bumperHeight;
    fCuboid(context, id + "drive", { "corner1" : vector(-L / 2, -W / 2, s.bottom), "corner2" : vector(L / 2, W / 2, s.deck) });
    fCuboid(context, id + "bOut", { "corner1" : vector(-L / 2 - bd, -W / 2 - bd, z0), "corner2" : vector(L / 2 + bd, W / 2 + bd, z1) });
    fCuboid(context, id + "bIn", { "corner1" : vector(-L / 2, -W / 2, z0 - inch), "corner2" : vector(L / 2, W / 2, z1 + inch) });
    opBoolean(context, id + "bCut", { "tools" : qCreatedBy(id + "bIn", EntityType.BODY), "targets" : qCreatedBy(id + "bOut", EntityType.BODY), "operationType" : BooleanOperationType.SUBTRACTION });
    const drive = qCreatedBy(id + "drive", EntityType.BODY);
    const bumper = qCreatedBy(id + "bOut", EntityType.BODY);
    cxName(context, drive, "Concept frame (" ~ r2(L / inch) ~ " x " ~ r2(W / inch) ~ " in, MK5n)");
    cxName(context, bumper, "Concept bumpers");
    const parts = concatenateArrays([cxMass(context, [drive], s.lb, "frame"), cxMass(context, [bumper], s.bumperLb, "bumpers")]);
    cxLook(context, bumper, "Concept bumpers", "bumper_" ~ s.alliance);
    const lk = frameLook(context, id + "look", s);
    const X = vector(1, 0, 0);
    const Z = vector(0, 0, 1);
    const c = { "mount" : conn(vector(0 * inch, 0 * inch, s.deck), X, Z), "front" : conn(vector(L / 2, 0 * inch, s.deck), X, Z) };
    const lines = ["arch frame size_in:" ~ r4(L / inch) ~ "x" ~ r4(W / inch) ~ " perimeter_in:" ~ r4(2 * (L + W) / inch)
            ~ " deck_in:" ~ r4(s.deck / inch) ~ " bumper_in:" ~ r4(bd / inch) ~ " bumper_z_in:" ~ r4(z0 / inch) ~ ".." ~ r4(z1 / inch)
            ~ " outside_bumpers_in:" ~ r4((L + 2 * bd) / inch) ~ "x" ~ r4((W + 2 * bd) / inch) ~ " mass_lb:" ~ r2(s.lb) ~ " bumpers_lb:" ~ r2(s.bumperLb)];
    return { "name" : "frame", "parts" : parts, "owner" : lk.owner, "bumper" : bumper, "conn" : c, "lines" : lines,
            "ghost" : [drive], "look" : append(lk.bodies, bumper),
            "perimeter" : 2 * (L + W), "outside" : [L + 2 * bd, W + 2 * bd] };
}

// =============================================================================================
// OVER-THE-BUMPER ROLLER INTAKE. Two arms on a pivot carry a roller across the front; in `intake`
// the roller is out past the bumper near the floor, in `stow` it is folded inside the frame.
// Detail recipe: intake_otb.fs is the worked example; the low_shooter intake was the pattern (side plates with 1.125 in bearing holes,
// 1/2 in hex shaft and 2 in roller tube, stack-up filled with stock spacers); cxMotor (motors.fs)
// places the X44 at the motor plate's pilot; cxFasteners (fasteners.fs) bolts every joint;
// FRCShaper: belt card for the roller drive, a revolute for the pivot, shift+L to check.
// s: frontX (frame front), width (roller length), pivot (Vector, y 0), reach (pivot to roller
//    centre), rollerD, stowDeg / intakeDeg (arm angle above level, forward), deck, piece (its
//    width), handoffBack (handoff_out behind the frame front), lb, rollerReduction, pivotReduction
// Connectors: mount (tower base, on the deck), pivot (axis -y... see z), mouth (moves with the arm),
//   handoff_out (fixed: where the piece leaves the intake, into the robot).
// =============================================================================================
export function cxIntakeSpec(frame is map) returns map
{
    // ESTIMATED until calibrated: pivot 1.5 in behind the frame front and 9 in up,
    // 10 in arm, 2 in roller, 2 in less than the frame's width; 9 lb with motors;
    // roller X44 16T:30T 1.875:1; pivot X60 45:1.
    return { "frontX" : frame.length / 2, "width" : frame.width - 2 * inch, "pivot" : vector(frame.length / 2 - 1.5 * inch, 0 * inch, 9 * inch),
            "reach" : 10 * inch, "rollerD" : 2 * inch, "stowDeg" : 100 * degree, "intakeDeg" : -20 * degree,
            "deck" : frame.deck, "piece" : frame.piece, "handoffBack" : 2 * inch, "lb" : 9,
            "rollerReduction" : 1.875, "pivotReduction" : 45,
            // the side rails under the towers' feet (2x1 on edge, centre lines 0.5 in in: frame_detail.fs)
            "railTop" : frame.bottom + 2 * inch, "railY" : frame.width / 2 - 0.5 * inch,
            "bumper" : { "x0" : frame.length / 2, "x1" : frame.length / 2 + frame.bumperDepth, "z0" : frame.bumperBottom, "z1" : frame.bumperBottom + frame.bumperHeight } };
}

function armTurn(s is map, a is ValueWithUnits) returns Transform
{
    return rotationAround(line(s.pivot, vector(0, -1, 0)), a);
}

// The intake's connectors at arm angle a (pure math: the hand-off check uses it at `intake`
// whatever the pose shown).
export function cxIntakeConn(s is map, a is ValueWithUnits) returns map
{
    const Ta = armTurn(s, a);
    const Ti = armTurn(s, s.intakeDeg);
    const rollerI = Ti * (s.pivot + vector(s.reach, 0 * inch, 0 * inch));
    const back = inverse(Ti);
    const mouthLevel = back * vector(rollerI[0], 0 * inch, s.piece / 2);
    const mouthDir = back.linear * vector(-1, 0, 0);
    return { "mount" : conn(vector(s.pivot[0], 0 * inch, s.deck), vector(1, 0, 0), vector(0, 0, 1)),
            "pivot" : conn(s.pivot, Ta.linear * vector(1, 0, 0), vector(0, -1, 0)),
            "mouth" : conn(Ta * mouthLevel, vector(0, 1, 0), Ta.linear * mouthDir),
            "handoff_out" : conn(vector(s.frontX - s.handoffBack, 0 * inch, s.deck + s.piece / 2), vector(0, 1, 0), vector(-1, 0, 0)) };
}

// distance (in) from a point in the x-z plane to the bumper's cross-section (negative: inside it)
function toBumper(s is map, p is Vector) returns number
{
    const b = s.bumper;
    const qx = cl(p[0], b.x0, b.x1);
    const qz = cl(p[2], b.z0, b.z1);
    const d = sqrt((p[0] - qx) ^ 2 + (p[2] - qz) ^ 2);
    return d / inch;
}

// The roller and the arm's underside swept from stow to intake, 2.5 deg steps: least clearance to
// the bumper (in). The arm is 1 in deep, so its underside is 0.5 in below its centre line.
function bumperSweep(s is map) returns map
{
    var best = inf;
    var at = s.stowDeg;
    const steps = ceil(abs((s.stowDeg - s.intakeDeg) / degree) / 2.5);
    for (var i = 0; i <= steps; i += 1)
    {
        const a = s.stowDeg + (s.intakeDeg - s.stowDeg) * i / steps;
        const T = armTurn(s, a);
        var d = toBumper(s, T * (s.pivot + vector(s.reach, 0 * inch, 0 * inch))) - s.rollerD / 2 / inch;
        for (var k = 1; k <= 4; k += 1)
            d = min(d, toBumper(s, T * (s.pivot + vector(s.reach * k / 5, 0 * inch, 0 * inch))) - 0.5);
        if (d < best)
        {
            best = d;
            at = a;
        }
    }
    return { "clear" : best, "at" : at };
}

// The intake as a rig piece (pieces plan step 2): its pivot joint "intake.pivot" (revolute about -y at s.pivot, deg
// above level, + lifts the roller), a value per pose from s.values (undefined: intakeDeg at s.intakePoses, else
// ["intake"], stowDeg at every other pose of `poses`).
export function cxIntakeValues(s is map, poses is array) returns map
{
    if (s.values != undefined)
        return s.values;
    const at = s.intakePoses == undefined ? ["intake"] : s.intakePoses;
    var v = {};
    for (var p in poses)
        v[p] = isIn(p, at) ? s.intakeDeg / degree : s.stowDeg / degree;
    return v;
}

export function cxIntakeJoints(s is map, poses is array) returns array
{
    const vals = cxIntakeValues(s, poses);
    var lo = min(s.stowDeg, s.intakeDeg) / degree;
    var hi = max(s.stowDeg, s.intakeDeg) / degree;
    for (var k, v in vals)
    {
        lo = min(lo, v);
        hi = max(hi, v);
    }
    return [cxJoint("intake", "pivot", "revolute", "intake.mount", "robot", vector(0, -1, 0), s.pivot, [lo, hi], [lo - 5, hi + 5], vals)];
}

// the poses the intake takes a piece at: its values' lowest angle (intakeDeg when values were made from it)
export function cxIntakePoses(s is map, poses is array) returns array
{
    const vals = cxIntakeValues(s, poses);
    var out = [];
    for (var p in poses)
        if (vals[p] != undefined && abs(vals[p] - s.intakeDeg / degree) < 1e-6)
            out = append(out, p);
    return out;
}

// the hold at its mouth, on the pivot (home frame): the floor point under the roller at intakeDeg, the piece moving in
// (-x at intakeDeg). A ball (length 0), taken at the intake poses; it leaves at no speed (an intake places nothing)
export function cxIntakeHold(s is map, poses is array) returns map
{
    const m = cxIntakeConn(s, 0 * degree).mouth;
    return cxHoldOn("intake.pivot", s.holdPiece, m.p, m.z, 0 * inch, "front", 0, cxIntakePoses(s, poses));
}

// its links at home (arm level): the arms, the roller and the X44 on the pivot; the towers and the X60 fixed. lbs: the
// parts' (the envelope bodies' share of s.lb, the motors' own), in the order cxIntake builds them
function intakeLinks(s is map, lbs is array) returns array
{
    const P = s.pivot;
    const hw = s.width / 2;
    const r = s.rollerD / 2;
    const x44 = KRAKEN.X44;
    const x60 = KRAKEN.X60;
    var out = [cxLink("intake.arm_r", "intake.pivot", P + vector(-0.5 * inch, -hw, -0.5 * inch), P + vector(s.reach, -hw + inch, 0.5 * inch), lbs[0]),
               cxLink("intake.arm_l", "intake.pivot", P + vector(-0.5 * inch, hw - inch, -0.5 * inch), P + vector(s.reach, hw, 0.5 * inch), lbs[1]),
               cxLink("intake.roller", "intake.pivot", P + vector(s.reach - r, -hw + inch, -r), P + vector(s.reach + r, hw - inch, r), lbs[2])];
    for (var i = 0; i < 2; i += 1)
    {
        const side = i == 0 ? -1 : 1;
        const b = boundsOf([vector(P[0] - 1.5 * inch, side * hw, s.deck), vector(P[0] + inch, side * (hw + 0.25 * inch), P[2] + inch)]);
        out = append(out, cxLink("intake.tower_" ~ (side > 0 ? "l" : "r"), "robot", b[0], b[1], lbs[3 + i]));
    }
    const fr = P + vector(0.4 * s.reach, hw - inch, 0 * inch);
    out = append(out, cxLink("intake.motor_roller", "intake.pivot", fr + vector(-x44.r, -x44.len, -x44.r) * inch, fr + vector(x44.r, 0, x44.r) * inch, lbs[5]));
    const fp = vector(P[0] - 0.25 * inch, hw, P[2] - 2.5 * inch);
    out = append(out, cxLink("intake.motor_pivot", "robot", fp + vector(-x60.r, -x60.len, -x60.r) * inch, fp + vector(x60.r, 0, x60.r) * inch, lbs[6]));
    return out;
}

// pose: a CxPose (the shooter template: built turned to it) or "home" (a rig piece: built level, its parts on their
// joints, cxRigRobot turns them). Either way it returns its joints, links and mouth hold (poses: s.rigPoses, else
// stow / intake).
export function cxIntake(context is Context, id is Id, s is map, pose) returns map
{
    const home = pose == "home";
    const a = home ? 0 * degree : (pose == CxPose.INTAKE ? s.intakeDeg : s.stowDeg);
    const P = s.pivot;
    const hw = s.width / 2;
    // the arms and the roller, built level, then turned to the pose
    var moving = [];
    for (var side in [-1, 1])
    {
        const sid = side > 0 ? "armL" : "armR";
        fCuboid(context, id + sid, { "corner1" : P + vector(-0.5 * inch, side * (hw - inch), -0.5 * inch), "corner2" : P + vector(s.reach, side * hw, 0.5 * inch) });
        moving = append(moving, qCreatedBy(id + sid, EntityType.BODY));
    }
    fCylinder(context, id + "roller", { "bottomCenter" : P + vector(s.reach, -hw + inch, 0 * inch), "topCenter" : P + vector(s.reach, hw - inch, 0 * inch), "radius" : s.rollerD / 2 });
    const roller = qCreatedBy(id + "roller", EntityType.BODY);
    cxName(context, roller, "Concept intake roller (" ~ r2(s.rollerD / inch) ~ " in)");
    cxName(context, moving[0], "Concept intake arm R");
    cxName(context, moving[1], "Concept intake arm L");
    moving = append(moving, roller);
    // roller X44 on the left arm's inside face, 40 % out from the pivot, turning with the arm
    const mRoller = cxMotorBody(context, id + "mRoller", "X44", "intake roller", P + vector(0.4 * s.reach, hw - inch, 0 * inch), vector(0, -1, 0));
    // the look: two 1/4 in arm plates (the X44 on the left one's inside face) and the roller as a tube
    var lookMoving = [];
    for (var side in [-1, 1])
        lookMoving = append(lookMoving, lBox(context, id + ("lookArm" ~ (side > 0 ? "L" : "R")), P + vector(-0.75 * inch, side * (hw - inch), -0.75 * inch),
                    P + vector(s.reach + 0.75 * inch, side * (hw - 0.75 * inch), 0.75 * inch), "Concept intake arm plate " ~ (side > 0 ? "L" : "R"), "intake"));
    lookMoving = append(lookMoving, lTube(context, id + "lookRoller", P + vector(s.reach, -hw + inch, 0 * inch), P + vector(s.reach, hw - inch, 0 * inch),
                s.rollerD / 2, s.rollerD / 2 - 0.0625 * inch, "Concept intake roller tube (" ~ r2(s.rollerD / inch) ~ " in)", "intake"));
    opTransform(context, id + "turn", { "bodies" : qUnion(concatenateArrays([moving, [mRoller.q], lookMoving])), "transform" : armTurn(s, a) });
    // fixed towers carry the pivot; the pivot X60 on the left tower's inside face, below the pivot
    var towers = [];
    for (var side in [-1, 1])
    {
        const sid = side > 0 ? "towerL" : "towerR";
        fCuboid(context, id + sid, { "corner1" : vector(P[0] - 1.5 * inch, side * hw, s.deck), "corner2" : vector(P[0] + inch, side * (hw + 0.25 * inch), P[2] + inch) });
        towers = append(towers, qCreatedBy(id + sid, EntityType.BODY));
        cxName(context, towers[size(towers) - 1], "Concept intake tower " ~ (side > 0 ? "L" : "R"));
    }
    const mPivot = cxMotorBody(context, id + "mPivot", "X60", "intake pivot", vector(P[0] - 0.25 * inch, hw, P[2] - 2.5 * inch), vector(0, -1, 0));
    const motorLb = KRAKEN.X44.lb + KRAKEN.X60.lb;
    const parts = concatenateArrays([cxMass(context, concatenateArrays([moving, towers]), s.lb - motorLb, "intake"), [mRoller, mPivot]]);
    // the towers are plates already: they stay, coloured; the pivot axle (1/2 in) through them
    for (var i = 0; i < 2; i += 1)
        cxLook(context, towers[i], "Concept intake tower " ~ (i > 0 ? "L" : "R"), "intake");
    const axle = lCyl(context, id + "lookAxle", P + vector(0 * inch, -hw - 0.25 * inch, 0 * inch), P + vector(0 * inch, hw + 0.25 * inch, 0 * inch), 0.25 * inch,
        "Concept intake pivot axle", "intake");
    lookMass(context, concatenateArrays([lookMoving, towers, [axle]]), s.lb - motorLb, "intake");

    const c = cxIntakeConn(s, a);
    const all = qUnion(concatenateArrays([moving, towers, [mRoller.q, mPivot.q]]));
    const bb = evBox3d(context, { "topology" : all, "tight" : true });
    const rollerI = armTurn(s, s.intakeDeg) * (P + vector(s.reach, 0 * inch, 0 * inch));
    const rollerS = armTurn(s, s.stowDeg) * (P + vector(s.reach, 0 * inch, 0 * inch));
    const sweep = bumperSweep(s);
    const stowOut = (rollerS[0] + s.rollerD / 2 - s.frontX) / inch;
    var lines = ["arch intake pose:" ~ toString(pose) ~ " width_in:" ~ r4(s.width / inch) ~ " reach_in:" ~ r4(s.reach / inch)
            ~ " pivot_in:" ~ inV(P) ~ " travel_deg:" ~ r2(s.stowDeg / degree) ~ ".." ~ r2(s.intakeDeg / degree)
            ~ " roller_at_intake_in:" ~ r4(rollerI[0] / inch) ~ ",0," ~ r4(rollerI[2] / inch)
            ~ " beyond_frame_in:" ~ r4((rollerI[0] + s.rollerD / 2 - s.frontX) / inch)
            ~ " top_in:" ~ r4(bb.maxCorner[2] / inch) ~ " mass_lb:" ~ r2(s.lb)];
    lines = append(lines, "check intake bumper_clear_in:" ~ r4(sweep.clear) ~ " at_deg:" ~ r2(sweep.at / degree) ~ (sweep.clear < 0 ? " WARNING the arm or roller passes through the bumper" : " OK"));
    lines = append(lines, "check intake stow_beyond_frame_in:" ~ r4(stowOut) ~ (stowOut > 0 ? " WARNING stowed roller outside the frame perimeter" : " OK"));
    lines = append(lines, motorLine("intake", "roller", "X44", 1, s.rollerReduction, s.rollerD / inch));
    lines = append(lines, motorLine("intake", "pivot", "X60", 1, s.pivotReduction, 0));
    // as a rig piece: each part on its joint (the arms, the roller and the X44 turn with the pivot); built at home,
    // the moving look rides the pivot as parts of no mass (before the envelopes, so they own the joint's connector)
    const poses = s.rigPoses == undefined ? ["stow", "intake"] : s.rigPoses;
    var lbs = [];
    for (var p in parts)
        lbs = append(lbs, p.lb);
    var tagged = [];
    var look = concatenateArrays([lookMoving, towers, [axle, mRoller.q, mPivot.q]]);
    if (home)
    {
        tagged = [{ "q" : qUnion(concatenateArrays([lookMoving, [axle]])), "lb" : 0, "joint" : "intake.pivot", "c" : P }];
        look = [];
    }
    for (var i = 0; i < size(parts); i += 1)
    {
        const j = (i < 3 || i == 5) ? "intake.pivot" : "robot";
        tagged = append(tagged, mergeMaps(parts[i], { "joint" : j, "c" : evApproximateCentroid(context, { "entities" : parts[i].q }) }));
    }
    return { "name" : "intake", "parts" : tagged, "owner" : towers[1], "conn" : c, "lines" : lines, "clear" : sweep.clear, "stowOut" : stowOut,
            "ghost" : moving, "look" : look, "joints" : cxIntakeJoints(s, poses), "links" : intakeLinks(s, lbs), "hold" : cxIntakeHold(s, poses),
            "spec" : s };
}

// =============================================================================================
// HOODED FLYWHEEL SHOOTER. One flywheel `lanes` pieces wide; the hood turns about the axle, `hood`
// above level; the piece enters at the back-bottom of the wheel (handoff_in), wraps up the back and
// leaves along the hood. Its exits are printed at every hood setting across the range, so the
// reach search (cortex/concept/flight/reach.py) can choose one per place to stand.
// Detail recipe: two 1/4 in side plates with 1.125 in bearing holes on the axle, a 1/2 in hex or
// dead axle with the flywheel stack (stock spacers, the bench's stack-up), cxMotor for the X60s at
// their pilots, a hood plate on a pivot at the axle with its own X44 and sector (later archetype
// "pivot"), cxFasteners for the plate joints; FRCShaper belt cards, shift+L.
// s: lanes, piece, axle (Vector, y 0), wheelR, hood (pose setting), hoodMin, hoodMax, hoodStep,
//    deck, motors (X60 count), reduction (motor : wheel), lb
// Connectors: mount (on the deck under the axle), pivot (the hood's axis), handoff_in, exit1..n.
// =============================================================================================
export function cxShooterSpec(frame is map, lanes is number) returns map
{
    // Defaults: axle 18.8 in up, 4 in wheel. Flywheel drive: 3 lanes or more, 4 X60, 18T:24T belts = 1.333:1;
    // fewer lanes, 2 X60, 28T:42T gears = 1.5:1. The hood range is the concept's input. The axle 8 in behind
    // centre, the exit 3 in out along the hood and 0.4 piece above it. Mass ESTIMATED 6 lb + 2.5 lb a lane
    // with motors.
    return { "lanes" : lanes, "piece" : frame.piece, "axle" : vector(-8 * inch, 0 * inch, 18.8 * inch), "wheelR" : 2 * inch,
            "hood" : 77 * degree, "hoodMin" : 50 * degree, "hoodMax" : 86 * degree, "hoodStep" : 5 * degree,
            "deck" : frame.deck, "motors" : lanes >= 3 ? 4 : 2, "reduction" : lanes >= 3 ? 1.333 : 1.5, "lb" : 6 + 2.5 * lanes,
            "kind" : "hood", "reach" : 7 * inch };
}

// ROLLERS: the other shooter kind (s.kind "rollers"), the usual 2024 NOTE shooter. A top and a bottom roller
// squeeze the piece and fire it straight out between them; the whole box pivots about s.axle (the pivot, on
// the piece's path, where the indexer feeds it), so `hood` is the box's angle above level and the exit leaves
// along it. Past 90 deg it fires out the back over the robot. In the box's own axes (u along the shot, n
// across it, up at angle 0): the nip `reach` along u, the rollers' surfaces 0.85 piece apart (wheelR each; a
// ring goes through flat, so its thickness, s.thick, from the concept's pieceThick),
// side plates from 1 in behind the pivot to 1 in past the rollers. Detail recipe: two 1/4 in side plates on a
// 1/2 in dead axle at the pivot, 4 in rollers on 1/2 in hex in WCP-0783 bearings (pins.md), an X60 on each
// roller (top and bottom spin apart; or one X60 and a belt crossed to the other), an X44 and a sector or
// belt on the pivot; cxFasteners for the plate joints. Mass ESTIMATED 5 lb + 2 lb a lane with motors.
function rollerGap(s is map) returns ValueWithUnits
{
    return 0.425 * (s.thick == undefined ? s.piece : s.thick) + s.wheelR;
}

function rollerHalf(s is map) returns ValueWithUnits
{
    return rollerGap(s) + s.wheelR + 0.25 * inch;
}

// the box's corners (u, n) at angle 0
function rollerCorners(s is map) returns array
{
    var out = [];
    for (var u in [-1 * inch, s.reach + s.wheelR + 1 * inch])
        for (var n in [-rollerHalf(s), rollerHalf(s)])
            out = append(out, [u, n]);
    return out;
}

function rollerTop(s is map, a is ValueWithUnits) returns ValueWithUnits
{
    var top = -inf * inch;
    for (var c in rollerCorners(s))
        top = max(top, s.axle[2] + c[0] * sin(a) + c[1] * cos(a));
    return top;
}

function cxRollerShooter(context is Context, id is Id, s is map) returns map
{
    const across = s.lanes * s.piece;
    const A = s.axle;
    const R = s.wheelR;
    const half = rollerHalf(s);
    var bodies = [];
    // built level (u = +x, n = +z) about the pivot, then turned to s.hood
    for (var side in [-1, 1])
    {
        const sid = side > 0 ? "plateL" : "plateR";
        fCuboid(context, id + sid, { "corner1" : A + vector(-1 * inch, side * across / 2, -half), "corner2" : A + vector(s.reach + R + 1 * inch, side * (across / 2 + 0.25 * inch), half) });
        bodies = append(bodies, qCreatedBy(id + sid, EntityType.BODY));
        cxName(context, bodies[size(bodies) - 1], "Concept shooter side plate " ~ (side > 0 ? "L" : "R"));
    }
    for (var side in [-1, 1])
    {
        const rid = side > 0 ? "rollTop" : "rollBottom";
        const c = A + vector(s.reach, 0 * inch, side * rollerGap(s));
        fCylinder(context, id + rid, { "bottomCenter" : c + vector(0 * inch, -across / 2, 0 * inch), "topCenter" : c + vector(0 * inch, across / 2, 0 * inch), "radius" : R });
        bodies = append(bodies, qCreatedBy(id + rid, EntityType.BODY));
        cxName(context, bodies[size(bodies) - 1], "Concept shooter roller " ~ (side > 0 ? "top" : "bottom") ~ " (" ~ s.lanes ~ " lanes)");
    }
    var motors = [];
    for (var side in [-1, 1])
        motors = append(motors, cxMotorBody(context, id + (side > 0 ? "mTop" : "mBottom"), "X60", side > 0 ? "top roller" : "bottom roller",
                    A + vector(s.reach, side * (across / 2 + 0.25 * inch), side * rollerGap(s)), vector(0, side, 0)));
    var all = bodies;
    for (var m in motors)
        all = append(all, m.q);
    opTransform(context, id + "turn", { "bodies" : qUnion(all), "transform" : rotationAround(line(A, vector(0, -1, 0)), s.hood) });
    const lb = 5 + 2 * s.lanes;
    const parts = concatenateArrays([cxMass(context, bodies, lb - 2 * KRAKEN.X60.lb, "shooter"), motors]);
    var lk = [];
    for (var b in bodies)
        lk = append(lk, cxLook(context, b, "Concept shooter " ~ (size(lk) < 2 ? "side plate" : "roller"), "shooter"));
    for (var m in motors)
        lk = append(lk, m.q);

    var sc = s;
    if (s.scoreHood != undefined)
        sc.hood = s.scoreHood;
    const settings = cxHoodSettings(sc);
    var tops = [];
    for (var a in settings)
        tops = append(tops, rollerTop(s, a) / inch);
    var lines = ["arch shooter kind:rollers lanes:" ~ s.lanes ~ " width_in:" ~ r4((across + 0.5 * inch) / inch) ~ " pivot_in:" ~ inV(A)
            ~ " roller_d_in:" ~ r4(2 * R / inch) ~ " reach_in:" ~ r4(s.reach / inch) ~ " hood_deg:" ~ r2(s.hood / degree)
            ~ " hood_range_deg:" ~ r2(s.hoodMin / degree) ~ ".." ~ r2(s.hoodMax / degree)
            ~ " settings:" ~ size(settings) ~ " hood_top_in:" ~ r4(min(tops)) ~ ".." ~ r4(max(tops)) ~ " mass_lb:" ~ r2(lb)];
    lines = append(lines, motorLine("shooter", "rollers", "X60", 2, 1, 2 * R / inch));
    return { "name" : "shooter", "parts" : parts, "owner" : bodies[0], "hood" : qUnion(all), "conn" : cxShooterConn(s), "lines" : lines,
            "settings" : settings, "look" : lk };
}

// hood settings: from hoodMin every hoodStep, hoodMax, and the pose's own setting
export function cxHoodSettings(s is map) returns array
{
    var out = [];
    for (var a = s.hoodMin; a < s.hoodMax - 0.01 * degree; a += s.hoodStep)
        out = append(out, a);
    out = append(out, s.hoodMax);
    var seen = false;
    for (var a in out)
        if (abs(a - s.hood) < 0.01 * degree)
            seen = true;
    if (!seen)
        out = append(out, s.hood);
    return sort(out, function(a, b)
        {
            return (a - b) / degree;
        });
}

// the hood plate's distance from the axle: 0.85 piece over a 4 in wheel, growing with the wheel
export function cxHoodR(s is map) returns ValueWithUnits
{
    return 0.85 * s.piece + s.wheelR - 2 * inch;
}

// one exit per lane at hood angle `hood`, robot frame: { p, d }
export function cxShooterExits(s is map, hood is ValueWithUnits) returns array
{
    const c = cos(hood);
    const sn = sin(hood);
    const out = s.kind == "rollers" ? s.reach + 3 * inch : 3 * inch;
    const up = s.kind == "rollers" ? 0 * inch : 0.4 * s.piece + s.wheelR - 2 * inch;
    var exits = [];
    for (var k = 0; k < s.lanes; k += 1)
    {
        const off = (k - (s.lanes - 1) / 2) * s.piece;
        exits = append(exits, { "p" : s.axle + vector(out * c - up * sn, off, out * sn + up * c), "d" : vector(c, 0, sn) });
    }
    return exits;
}

export function cxShooterConn(s is map) returns map
{
    const r = s.wheelR + s.piece / 2;
    const u = vector(cos(s.hood), 0, sin(s.hood));
    var c = { "mount" : conn(vector(s.axle[0], 0 * inch, s.deck), vector(1, 0, 0), vector(0, 0, 1)),
        "pivot" : conn(s.axle, u, vector(0, -1, 0)),
        "handoff_in" : conn(s.axle + vector(-r * sqrt(0.5), 0 * inch, -r * sqrt(0.5)), vector(0, 1, 0), vector(-1, 0, 1)) };
    // rollers: the piece comes in at the pivot moving along the shot
    if (s.kind == "rollers")
        c.handoff_in = conn(s.axle, vector(0, 1, 0), u);
    const exits = cxShooterExits(s, s.hood);
    for (var k = 0; k < size(exits); k += 1)
        c["exit" ~ (k + 1)] = conn(exits[k].p, cross(vector(0, 0, 1), exits[k].d), exits[k].d);
    return c;
}

// the hood plate's corners (x-z, robot frame) at angle a: its top for the height check
export function hoodTop(s is map, a is ValueWithUnits) returns ValueWithUnits
{
    if (s.kind == "rollers")
        return rollerTop(s, a);
    var top = -inf * inch;
    for (var hx in [-1.5, 5.5])
        for (var cz in [-0.125, 0.125])
        {
            const x = hx * inch;
            const z = cxHoodR(s) + cz * inch;
            top = max(top, s.axle[2] + x * sin(a) + z * cos(a));
        }
    return top;
}

export function cxShooter(context is Context, id is Id, s is map) returns map
{
    if (s.kind == "rollers")
        return cxRollerShooter(context, id, s);
    const across = s.lanes * s.piece;
    const A = s.axle;
    const R = s.wheelR;
    fCylinder(context, id + "wheel", { "bottomCenter" : A + vector(0 * inch, -across / 2, 0 * inch), "topCenter" : A + vector(0 * inch, across / 2, 0 * inch), "radius" : R });
    const plate = vector(2 * inch, 0 * inch, cxHoodR(s));
    fCuboid(context, id + "hood", { "corner1" : A + plate + vector(-3.5 * inch, -across / 2, -0.125 * inch), "corner2" : A + plate + vector(3.5 * inch, across / 2, 0.125 * inch) });
    opTransform(context, id + "turn", { "bodies" : qCreatedBy(id + "hood", EntityType.BODY), "transform" : rotationAround(line(A, vector(0, -1, 0)), s.hood) });
    const wheel = qCreatedBy(id + "wheel", EntityType.BODY);
    const hood = qCreatedBy(id + "hood", EntityType.BODY);
    cxName(context, wheel, "Concept shooter flywheel (" ~ s.lanes ~ " lanes)");
    cxName(context, hood, "Concept shooter hood");
    // side plates from the deck to above the wheel, just outside the lanes
    var plates = [];
    for (var side in [-1, 1])
    {
        const sid = side > 0 ? "plateL" : "plateR";
        fCuboid(context, id + sid, { "corner1" : vector(A[0] - R - s.piece - 0.5 * inch, side * across / 2, s.deck), "corner2" : vector(A[0] + R + 2 * inch, side * (across / 2 + 0.25 * inch), A[2] + R + inch) });
        plates = append(plates, qCreatedBy(id + sid, EntityType.BODY));
        cxName(context, plates[size(plates) - 1], "Concept shooter side plate " ~ (side > 0 ? "L" : "R"));
    }
    // X60s in front of and below the axle (clear of the piece's path up the back), belted to it
    var motors = [];
    for (var i = 0; i < s.motors; i += 1)
    {
        const y = (i - (s.motors - 1) / 2) * across / max(s.motors, 1);
        const ax = y < 0 * inch ? vector(0, -1, 0) : vector(0, 1, 0);
        motors = append(motors, cxMotorBody(context, id + ("m" ~ i), "X60", "flywheel " ~ (i + 1), A + vector(R + 1.5 * inch, y, -(R + 1.5 * inch)), ax));
    }
    const parts = concatenateArrays([cxMass(context, concatenateArrays([[wheel, hood], plates]), s.lb - s.motors * KRAKEN.X60.lb, "shooter"), motors]);
    // the look: the side plates stay; a 2 in wide flywheel per lane on a 1/2 in axle; the hood as an arc
    // about the axle at the envelope plate's radius (0.85 piece), from its exit tangent (hood + 90 deg)
    // back round to 212 deg, and its flat lip 5.5 in along the hood; a 1.5 in feeder roller at the
    // handoff_in, behind and below the wheel (225 deg)
    var lk = [];
    for (var i = 0; i < 2; i += 1)
        lk = append(lk, cxLook(context, plates[i], "Concept shooter side plate " ~ (i > 0 ? "L" : "R"), "shooter"));
    for (var k = 0; k < s.lanes; k += 1)
    {
        const y = (k - (s.lanes - 1) / 2) * s.piece;
        lk = append(lk, lCyl(context, id + ("lookWheel" ~ k), A + vector(0 * inch, y - inch, 0 * inch), A + vector(0 * inch, y + inch, 0 * inch), R,
                    "Concept shooter flywheel lane " ~ (k + 1), "shooter"));
    }
    lk = append(lk, lCyl(context, id + "lookAxle", A + vector(0 * inch, -across / 2 - 0.25 * inch, 0 * inch), A + vector(0 * inch, across / 2 + 0.25 * inch, 0 * inch), 0.25 * inch,
                "Concept shooter axle", "shooter"));
    const hr = cxHoodR(s);
    lk = append(lk, lSector(context, id + "lookHood", vector(A[0], across / 2, A[2]), vector(0, -1, 0), vector(1, 0, 0), hr - 0.125 * inch, hr + 0.125 * inch,
                s.hood + 90 * degree, 212 * degree, across, "Concept shooter hood arc (" ~ r2(s.hood / degree) ~ " deg)", "shooter"));
    const lip = lBox(context, id + "lookLip", A + vector(0 * inch, -across / 2, hr - 0.125 * inch), A + vector(5.5 * inch, across / 2, hr + 0.125 * inch), "Concept shooter hood lip", "shooter");
    opTransform(context, id + "lipTurn", { "bodies" : lip, "transform" : rotationAround(line(A, vector(0, -1, 0)), s.hood) });
    lk = append(lk, lip);
    const fr = (hr + 0.75 * inch) * sqrt(0.5);
    lk = append(lk, lCyl(context, id + "lookFeed", A + vector(-fr, -across / 2, -fr), A + vector(-fr, across / 2, -fr), 0.75 * inch, "Concept shooter feeder roller", "shooter"));
    lookMass(context, lk, s.lb - s.motors * KRAKEN.X60.lb, "shooter");
    for (var m in motors)
        lk = append(lk, m.q);

    var sc = s;
    if (s.scoreHood != undefined)
        sc.hood = s.scoreHood;
    const settings = cxHoodSettings(sc);
    var tops = [];
    for (var a in settings)
        tops = append(tops, hoodTop(s, a) / inch);
    var lines = ["arch shooter lanes:" ~ s.lanes ~ " width_in:" ~ r4((across + 0.5 * inch) / inch) ~ " axle_in:" ~ inV(A)
            ~ " wheel_d_in:" ~ r4(2 * R / inch) ~ " hood_deg:" ~ r2(s.hood / degree) ~ " hood_range_deg:" ~ r2(s.hoodMin / degree) ~ ".." ~ r2(s.hoodMax / degree)
            ~ " settings:" ~ size(settings) ~ " hood_top_in:" ~ r4(min(tops)) ~ ".." ~ r4(max(tops)) ~ " mass_lb:" ~ r2(s.lb)];
    lines = append(lines, motorLine("shooter", "flywheel", "X60", s.motors, s.reduction, 2 * R / inch));
    return { "name" : "shooter", "parts" : parts, "owner" : plates[0], "hood" : hood, "conn" : cxShooterConn(s), "lines" : lines, "settings" : settings,
            "ghost" : [wheel, hood], "look" : lk };
}

// =============================================================================================
// HOPPER / INDEXER. A bin on the deck between the intake and the
// shooter, open at the front where the intake feeds it; a floor belt carries pieces back to a feeder
// that leans back `lean` from vertical and lifts them, one per lane, into the shooter's handoff_in.
// Capacity is the pack's own method (estimates.yaml, pieces per trip): the bin's
// volume x 0.6 random packing / one piece's volume, plus the pieces standing in the feeder.
// Detail recipe: bin sides 1/16 in polycarbonate on 1x1 tube; floor of 2 in rollers (or a belt) on
// 1/2 in hex shafts in WCP-0783 bearings (pins.md), driven by the X44 slot through a belt (cxMotor
// places it, FRCShaper belt card); feeder: two 1/4 in side plates at `lean` with stacked 2 in
// rollers or a belt run per lane, X60 at its pilot; cxFasteners for every plate joint. Check the
// game's rules for emptying by hand and pinch points on the piece's path.
// s: piece, lanes, inletX (handoff_in), deck, binW, wall, feederX (piece centre at the feeder's
//    foot), lean, feederLen (foot to top, along the feeder), rollerD, floorReduction,
//    feederReduction, lb, facing (1: inlet at the front; -1: the hopper turned round), extend (how far the
//    bin's front wall slides out with the intake: an extending hopper, drawn see-through; 0 none),
//    motorUnder (the floor X60 under the floor, so the bin can be as wide as the frame)
// Connectors: mount (bin floor centre), handoff_in (the inlet, piece moving back), feeder (the
//   feeder's foot, z along it), handoff_out (the feeder's top, piece moving up it).
// =============================================================================================
export function cxHopperSpec(frame is map, lanes is number) returns map
{
    // Defaults: a roller floor, an X60 12T:36T (3:1) belted 1:1 to 2 in flex wheels (17.6 ft/s free); the
    // feeder near upright, 6 deg. cxRobot places the feeder so its top
    // meets the shooter's handoff_in (feederX, feederLen below are for a hopper on its own).
    // ESTIMATED: inlet 2 in behind the frame front (the intake's handoff_out); bin as wide as the
    // frame less the floor X60 and 1/2 in each side, 10 in walls; feeder X60 3:1; 8 lb.
    return { "piece" : frame.piece, "lanes" : lanes, "inletX" : frame.length / 2 - 2 * inch, "deck" : frame.deck,
            "binW" : frame.width - 2 * (SIDE_DRIVE + KRAKEN.X60.len) * inch, "wall" : 10 * inch,
            "feederX" : -frame.length / 2 + 5.75 * inch, "lean" : 6 * degree, "feederLen" : 7.38 * inch,
            "rollerD" : 2 * inch, "floorReduction" : 3, "feederReduction" : 3, "lb" : 8, "facing" : 1,
            "extend" : 0 * inch, "motorUnder" : false };
}

// the feeder placed so its top is the shooter's handoff_in (robot frame, hopper facing forward)
export function cxHopperMeet(s is map, handoffIn is Vector) returns map
{
    var out = s;
    const zc = s.deck + s.piece / 2;
    out.feederLen = (handoffIn[2] - zc) / cos(s.lean);
    out.feederX = handoffIn[0] + sin(s.lean) * out.feederLen;
    return out;
}

function hopperTurn(s is map) returns Transform
{
    if (s.facing < 0)
        return rotationAround(line(vector(0, 0, 0) * inch, vector(0, 0, 1)), 180 * degree);
    return identityTransform();
}

// the feeder's direction (up it), robot frame before `facing`
function hopperUp(s is map) returns Vector
{
    return vector(-sin(s.lean), 0, cos(s.lean));
}

export function cxHopperConn(s is map) returns map
{
    const T = hopperTurn(s);
    const zc = s.deck + s.piece / 2;
    const foot = vector(s.feederX, 0 * inch, zc);
    const up = hopperUp(s);
    const back = s.feederX + (s.piece + inch) / 2;
    const c = { "mount" : conn(vector((back + s.inletX) / 2, 0 * inch, s.deck), vector(1, 0, 0), vector(0, 0, 1)),
        "handoff_in" : conn(vector(s.inletX, 0 * inch, zc), vector(0, 1, 0), vector(-1, 0, 0)),
        "feeder" : conn(foot, vector(0, 1, 0), up),
        "handoff_out" : conn(foot + up * s.feederLen, vector(0, 1, 0), up) };
    var out = {};
    for (var n in keys(c))
        out[n] = { "p" : T * c[n].p, "x" : T.linear * c[n].x, "z" : T.linear * c[n].z };
    return out;
}

// pieces held: the bin (from the feeder's front face to the inlet, wall high) x 0.6 / one piece,
// plus whole pieces standing in each lane of the feeder. A piece longer or wider than the bin's floor
// holds 0 there, whatever the volume says (C1F: a 16.25 in ball in a 16.1 in bin counted 3); one taller
// than the wall still sits on the floor, proud of it
export function cxHopperHolds(s is map) returns map
{
    const one = PI / 6 * (s.piece / inch) ^ 3;
    const binLen = max((s.inletX - (s.feederX + (s.piece + inch) / 2)) / inch, 0);
    const vol = binLen * (s.binW / inch) * (s.wall / inch);
    const p = s.piece / inch;
    const inBin = (p > binLen || p > s.binW / inch) ? 0 : floor(0.6 * vol / one);
    const inFeeder = s.lanes * floor(s.feederLen / s.piece);
    // an extending hopper: the bin longer by `extend` with the intake out
    const ext = s.extend == undefined ? 0 : s.extend / inch;
    const outBin = (p > binLen + ext || p > s.binW / inch) ? 0
        : floor(0.6 * (binLen + ext) * (s.binW / inch) * (s.wall / inch) / one);
    return { "bin" : inBin, "feeder" : inFeeder, "total" : inBin + inFeeder, "vol" : vol, "binLen" : binLen,
            "out" : outBin + inFeeder, "binOut" : outBin };
}

// fewer than the game's preload is a warning (the preload comes from the concept: rules are data)
export function cxHopperCheck(h is map, preload is number) returns map
{
    const ok = h.total >= preload;
    return { "ok" : ok, "line" : "check hopper holds:" ~ h.total ~ " preload:" ~ preload
                ~ (ok ? " OK" : " WARNING holds fewer than the " ~ preload ~ " pieces a robot may preload") };
}

export function cxHopper(context is Context, id is Id, s is map) returns map
{
    const hw = s.binW / 2;
    const dep = s.piece + inch;
    const back = s.feederX + dep / 2;
    const zc = s.deck + s.piece / 2;
    const t = 0.25 * inch;
    const across = s.lanes * s.piece;
    // the bin: floor belt and two side walls, open at the front (the intake) and the back (the feeder)
    fCuboid(context, id + "floor", { "corner1" : vector(back, -hw, s.deck), "corner2" : vector(s.inletX, hw, s.deck + t) });
    const floorQ = qCreatedBy(id + "floor", EntityType.BODY);
    cxName(context, floorQ, "Concept hopper floor belt");
    var walls = [];
    for (var side in [-1, 1])
    {
        const sid = side > 0 ? "wallL" : "wallR";
        fCuboid(context, id + sid, { "corner1" : vector(back, side * hw, s.deck), "corner2" : vector(s.inletX, side * (hw + t), s.deck + s.wall) });
        walls = append(walls, qCreatedBy(id + sid, EntityType.BODY));
        cxName(context, walls[size(walls) - 1], "Concept hopper wall " ~ (side > 0 ? "L" : "R"));
    }
    // floor X60 outside the left wall near the back, face on the wall, body outward
    // (motorUnder: under the floor at the back, across the robot, so the bin can be frame wide)
    const mFloor = s.motorUnder == true
        ? cxMotorBody(context, id + "mFloor", "X60", "hopper floor", vector(back + 2 * inch, -KRAKEN.X60.len * inch / 2, s.deck - 1.5 * inch), vector(0, 1, 0))
        : cxMotorBody(context, id + "mFloor", "X60", "hopper floor", vector(back + 2 * inch, hw + t, s.deck + 1.5 * inch), vector(0, 1, 0));
    // the feeder, built upright about its foot and leaned back; its X60 inside it, near the foot
    fCuboid(context, id + "feeder", { "corner1" : vector(s.feederX - dep / 2, -across / 2, s.deck), "corner2" : vector(s.feederX + dep / 2, across / 2, zc + s.feederLen) });
    const feeder = qCreatedBy(id + "feeder", EntityType.BODY);
    cxName(context, feeder, "Concept hopper feeder (" ~ s.lanes ~ " lanes)");
    const mFeeder = cxMotorBody(context, id + "mFeeder", "X60", "hopper feeder", vector(s.feederX, -across / 2, zc + 2 * inch), vector(0, 1, 0));
    // the look: the walls stay, see-through; floor rollers (rollerD, every 2.5 in, their axes at the floor's
    // top); the feeder as two see-through plates with a roller every 3 in up its back
    var lk = [];
    for (var i = 0; i < 2; i += 1)
        lk = append(lk, cxLook(context, walls[i], "Concept hopper wall " ~ (i > 0 ? "L" : "R"), "storageWall"));
    var n = 0;
    for (var x = back + 1.25 * inch; x <= s.inletX - 1.25 * inch + 1e-6 * inch; x += 2.5 * inch)
    {
        lk = append(lk, lCyl(context, id + ("lookFloor" ~ n), vector(x, -hw, s.deck + t), vector(x, hw, s.deck + t), s.rollerD / 2, "Concept hopper floor roller " ~ (n + 1), "storage"));
        n += 1;
    }
    var feedLook = [];
    for (var side in [-1, 1])
        feedLook = append(feedLook, lBox(context, id + ("lookFeedPlate" ~ (side > 0 ? "L" : "R")), vector(s.feederX - dep / 2, side * across / 2, s.deck),
                    vector(s.feederX + dep / 2, side * (across / 2 + t), zc + s.feederLen), "Concept hopper feeder plate " ~ (side > 0 ? "L" : "R"), "storageWall"));
    n = 0;
    for (var z = zc; z <= zc + s.feederLen - s.rollerD / 2 + 1e-6 * inch; z += 3 * inch)
    {
        feedLook = append(feedLook, lCyl(context, id + ("lookFeedRoller" ~ n), vector(s.feederX + dep / 2 - s.rollerD / 2, -across / 2, z),
                    vector(s.feederX + dep / 2 - s.rollerD / 2, across / 2, z), s.rollerD / 2, "Concept hopper feeder roller " ~ (n + 1), "storage"));
        n += 1;
    }
    opTransform(context, id + "lean", { "bodies" : qUnion(concatenateArrays([[feeder, mFeeder.q], feedLook])), "transform" : rotationAround(line(vector(s.feederX, 0 * inch, zc), vector(0, -1, 0)), s.lean) });
    lk = concatenateArrays([lk, feedLook]);
    if (s.extend != undefined && s.extend > 0.01 * inch)
        lk = append(lk, lBox(context, id + "lookExtend", vector(s.inletX, -hw, s.deck), vector(s.inletX + s.extend, hw, s.deck + s.wall),
                    "Concept hopper extension (out with the intake)", "storageWall"));
    const own = concatenateArrays([[floorQ], walls, [feeder]]);
    if (s.facing < 0)
        opTransform(context, id + "face", { "bodies" : qUnion(concatenateArrays([own, [mFloor.q, mFeeder.q], lk])), "transform" : hopperTurn(s) });
    const parts = concatenateArrays([cxMass(context, own, s.lb - 2 * KRAKEN.X60.lb, "hopper"), [mFloor, mFeeder]]);
    lookMass(context, lk, s.lb - 2 * KRAKEN.X60.lb, "hopper");
    lk = concatenateArrays([lk, [mFloor.q, mFeeder.q]]);

    const c = cxHopperConn(s);
    const h = cxHopperHolds(s);
    const bb = evBox3d(context, { "topology" : qUnion(concatenateArrays([own, [mFloor.q, mFeeder.q]])), "tight" : true });
    var lines = ["arch hopper lanes:" ~ s.lanes ~ " bin_in:" ~ r4(h.binLen) ~ "x" ~ r4(s.binW / inch) ~ "x" ~ r4(s.wall / inch)
            ~ " inlet_in:" ~ inV(c.handoff_in.p) ~ " feeder_foot_in:" ~ inV(c.feeder.p) ~ " lean_deg:" ~ r2(s.lean / degree)
            ~ " feeder_len_in:" ~ r4(s.feederLen / inch) ~ " top_in:" ~ r4(bb.maxCorner[2] / inch)
            ~ " holds:" ~ h.total ~ " bin_holds:" ~ h.bin ~ " feeder_holds:" ~ h.feeder ~ " facing:" ~ s.facing ~ " mass_lb:" ~ r2(s.lb)
            ~ (s.extend != undefined && s.extend > 0.01 * inch ? " extend_in:" ~ r4(s.extend / inch) ~ " holds_out:" ~ h.out : "")];
    lines = append(lines, motorLine("hopper", "floor", "X60", 1, s.floorReduction, s.rollerD / inch));
    lines = append(lines, motorLine("hopper", "feeder", "X60", 1, s.feederReduction, s.rollerD / inch));
    // as a rig piece: every part fixed ("robot"), and its links: the bin (floor and walls), the leaned feeder, the floor X60
    var tagged = [];
    for (var p in parts)
        tagged = append(tagged, mergeMaps(p, { "joint" : "robot", "c" : evApproximateCentroid(context, { "entities" : p.q }) }));
    return { "name" : "hopper", "parts" : tagged, "owner" : walls[0], "conn" : c, "lines" : lines, "holds" : h,
            "ghost" : [floorQ, feeder], "look" : lk, "links" : hopperLinks(context, s, parts, mFloor), "spec" : s };
}

// the hopper's fixed links, robot frame: boxes round its bodies as built (turned round when facing -1). The bin is open:
// its floor and walls each a box, so what hangs over it (an intake's motor stowed) is not inside a link
function hopperLinks(context is Context, s is map, parts is array, mFloor is map) returns array
{
    var out = [];
    const names = [["hopper.floor", parts[0].q, parts[0].lb], ["hopper.wall_r", parts[1].q, parts[1].lb], ["hopper.wall_l", parts[2].q, parts[2].lb],
                   ["hopper.feeder", parts[3].q, parts[3].lb + parts[5].lb], ["hopper.motor_floor", mFloor.q, parts[4].lb]];
    for (var n in names)
    {
        const bb = evBox3d(context, { "topology" : n[1], "tight" : true });
        out = append(out, cxLink(n[0], "robot", bb.minCorner, bb.maxCorner, n[2]));
    }
    return out;
}

// =============================================================================================
// TURRET. The shooter on a ring that turns about a vertical axis
// through its handoff_in (the piece is fed up the axis, so the hand-offs are made at yaw 0). Yaw 0 fires along
// the robot's +x; at `score` the turret aims at the target within its travel, at the other poses it sits at 0.
// The yaw it needs at the concept's stand is a check; the reach search (cortex/concept/flight/reach.py) turns
// the exits about the axis within the travel at every other stand. Detail recipe: a turntable bearing (or
// WCP's), the shooter plates on its top plate, the X44 on a pinion to the ring gear (cxMotor), a hard stop at
// each end of the travel; FRCShaper revolute.
// t: axis (x, y), travelMin, travelMax, yawReduction (X44 : ring), lb (ring and yaw motor), ringR
// =============================================================================================
export function cxTurretSpec(ss is map) returns map
{
    // ESTIMATED: travel +-200 deg, X44 at 100:1, 3 lb, an 8 in ring
    const h = cxShooterConn(ss).handoff_in.p;
    return { "axis" : vector(h[0], h[1], 0 * inch), "travelMin" : -200 * degree, "travelMax" : 200 * degree, "yawReduction" : 100, "lb" : 3,
            "ringR" : 4 * inch };
}

export function cxPoseName(p is CxPose) returns string
{
    return p == CxPose.SCORE ? "score" : (p == CxPose.INTAKE ? "intake" : "stow");
}

// the shortest way round from a to b, degrees in (-180, 180]
function angleGap(a is ValueWithUnits, b is ValueWithUnits) returns ValueWithUnits
{
    var g = b - a;
    while (g > 180 * degree)
        g -= 360 * degree;
    while (g <= -180 * degree)
        g += 360 * degree;
    return g;
}

// the turret angle that points at `want` (0 along the robot's +x) within the travel: the one nearest 0 when
// several are; outside the travel, the nearer end and a warning
export function cxTurretYaw(t is map, want is ValueWithUnits) returns map
{
    var best = undefined;
    for (var k = -2; k <= 2; k += 1)
    {
        const a = want + k * 360 * degree;
        if (a >= t.travelMin - 1e-6 * degree && a <= t.travelMax + 1e-6 * degree && (best == undefined || abs(a) < abs(best)))
            best = a;
    }
    const head = "check turret need_deg:" ~ r2(angleGap(0 * degree, want) / degree) ~ " yaw_deg:";
    const travel = " travel_deg:" ~ r2(t.travelMin / degree) ~ ".." ~ r2(t.travelMax / degree);
    if (best != undefined)
        return { "ok" : true, "yaw" : best, "line" : head ~ r2(best / degree) ~ travel ~ " OK" };
    const toMin = abs(angleGap(want, t.travelMin));
    const toMax = abs(angleGap(want, t.travelMax));
    const yaw = toMin < toMax ? t.travelMin : t.travelMax;
    return { "ok" : false, "yaw" : yaw, "out" : min(toMin, toMax), "line" : head ~ r2(yaw / degree) ~ travel ~ " WARNING the target is " ~ r2(min(toMin, toMax) / degree)
                ~ " deg outside the travel: the robot must turn to aim" };
}

export function cxTurretJoint(t is map, deck is ValueWithUnits, yaw is ValueWithUnits) returns map
{
    return cxJoint("shooter", "turret", "revolute", "frame.mount", "robot", vector(0, 0, 1), vector(t.axis[0], t.axis[1], deck),
        [t.travelMin / degree, t.travelMax / degree], [t.travelMin / degree - 5, t.travelMax / degree + 5], { "stow" : 0, "intake" : 0, "score" : yaw / degree });
}

// the shooter (built at yaw 0) turned to its yaw at this pose; the ring and the yaw X44 added
export function cxTurret(context is Context, id is Id, t is map, shooter is map, pose is string, want is ValueWithUnits, deck is ValueWithUnits) returns map
{
    const yw = cxTurretYaw(t, want);
    const ax = vector(t.axis[0], t.axis[1], deck);
    const Z = vector(0, 0, 1);
    var sb = [];
    var lb = 0;
    for (var p in shooter.parts)
    {
        sb = append(sb, p.q);
        lb += p.lb;
    }
    const bb = evBox3d(context, { "topology" : qUnion(sb), "tight" : true });
    const ring = lSector(context, id + "ring", ax - vector(0, 0, 0.25) * inch, Z, vector(1, 0, 0), t.ringR - 0.5 * inch, t.ringR, 0 * degree, 360 * degree,
        0.25 * inch, "Concept turret ring", "turret");
    const m = cxMotorBody(context, id + "mYaw", "X44", "turret yaw", ax + vector(t.ringR + 1.25 * inch, 0 * inch, -0.25 * inch), vector(0, 0, -1));
    const parts = concatenateArrays([cxMass(context, [ring], t.lb - KRAKEN.X44.lb, "turret"), [m]]);
    const j = cxTurretJoint(t, deck, yw.yaw);
    const yaw = j.values[pose] * degree;
    const T = rotationAround(line(ax, Z), yaw);
    opTransform(context, id + "yaw", { "bodies" : qUnion(concatenateArrays([sb, shooter.look])), "transform" : T });
    var c = {};
    for (var n in keys(shooter.conn))
        c[n] = { "p" : T * shooter.conn[n].p, "x" : T.linear * shooter.conn[n].x, "z" : T.linear * shooter.conn[n].z };
    const rig = cxRigAdd(cxRig(), j);
    const poses = ["stow", "intake", "score"];
    const lines = ["arch turret axis_in:" ~ inV(ax) ~ " ring_d_in:" ~ r4(2 * t.ringR / inch) ~ " yaw_deg:" ~ r2(yaw / degree)
                ~ " travel_deg:" ~ r2(t.travelMin / degree) ~ ".." ~ r2(t.travelMax / degree) ~ " pose:" ~ pose ~ " mass_lb:" ~ r2(t.lb),
            yw.line,
            "poses list:stow,intake,score shown:" ~ pose,
            cxJointLine(j, poses),
            cxLinkLine(rig, cxLink("shooter.body", j.name, bb.minCorner, bb.maxCorner, lb)),
            motorLine("turret", "yaw", "X44", 1, t.yawReduction, 0)];
    return { "conn" : c, "parts" : parts, "look" : [ring, m.q], "lines" : lines, "T" : T, "yaw" : yaw, "check" : yw, "joint" : j };
}

// =============================================================================================
// WEIGHT CHECK. The game's limits, as the pack's rules.yaml quotes them:
//   weight_max (R103): "The ROBOT weight must not exceed 115.0lb", without BUMPERS and the battery
//   with its half of the Anderson connector (R103 A-B);
//   weight_with_bumpers_max (R408): the ROBOT "(as described in R103) with BUMPERS must not exceed
//   135.0lb", so still without the battery.
// The frame's 55 lb estimate carries the battery: estimates.yaml battery_mass 5.9 kg = 13.01 lb.
// A warning when either margin is under 10 lb (the concept's masses are ESTIMATED).
// =============================================================================================
const WEIGHT_MAX_LB = 115.0;
const WEIGHT_WITH_BUMPERS_MAX_LB = 135.0;
const BATTERY_LB = 13.01;
const WEIGHT_MARGIN_LB = 10;

// lb: everything the concept carries, bumpers and battery included; bumperLb: the bumpers' share
export function cxMassCheck(lb is number, bumperLb is number) returns map
{
    const robot = lb - bumperLb - BATTERY_LB;
    const withB = robot + bumperLb;
    const m1 = WEIGHT_MAX_LB - robot;
    const m2 = WEIGHT_WITH_BUMPERS_MAX_LB - withB;
    const s = "check mass r103_lb:" ~ r2(robot) ~ " limit_lb:" ~ r2(WEIGHT_MAX_LB) ~ " margin_lb:" ~ r2(m1)
            ~ " r408_lb:" ~ r2(withB) ~ " r408_limit_lb:" ~ r2(WEIGHT_WITH_BUMPERS_MAX_LB) ~ " r408_margin_lb:" ~ r2(m2)
            ~ " battery_lb:" ~ r2(BATTERY_LB) ~ " (left out, R103 B)";
    var why = [];
    if (m1 < WEIGHT_MARGIN_LB)
        why = append(why, "within " ~ r2(WEIGHT_MARGIN_LB) ~ " lb of the " ~ r2(WEIGHT_MAX_LB) ~ " lb robot limit (R103)");
    if (m2 < WEIGHT_MARGIN_LB)
        why = append(why, "within " ~ r2(WEIGHT_MARGIN_LB) ~ " lb of the " ~ r2(WEIGHT_WITH_BUMPERS_MAX_LB) ~ " lb limit with bumpers (R408)");
    var t = "";
    for (var i = 0; i < size(why); i += 1)
        t ~= (i > 0 ? "; " : "") ~ why[i];
    return { "ok" : size(why) == 0, "robot" : robot, "margin" : m1, "line" : s ~ (size(why) == 0 ? " OK" : " WARNING " ~ t) };
}

// =============================================================================================
// HAND-OFF CHECK: a piece leaving `out` should arrive at `inn`: their points within `gap`, their
// directions within `turn`. Geometry only, a warning, never a gate (decisions.md).
// =============================================================================================
export function cxHandoff(label is string, out is map, inn is map, gap is ValueWithUnits, turn is ValueWithUnits) returns map
{
    const d = inn.p - out.p;
    const dist = norm(d);
    const ang = acos(cl(dot(out.z, inn.z), -1, 1));
    var s = "handoff " ~ label ~ " gap_in:" ~ r4(dist / inch) ~ " dx_in:" ~ r4(d[0] / inch) ~ " dy_in:" ~ r4(d[1] / inch) ~ " dz_in:" ~ r4(d[2] / inch) ~ " turn_deg:" ~ r2(ang / degree);
    // 0.01 deg of slack: a 45 deg turn against a 45 deg limit read 45.000001
    const res = { "dist" : dist, "turn" : ang, "far" : dist > gap, "turned" : ang > turn + 0.01 * degree };
    if (!res.far && !res.turned)
        return mergeMaps(res, { "ok" : true, "line" : s ~ " OK" });
    var why = [];
    if (dist > gap)
        why = append(why, "the points are " ~ r2(dist / inch) ~ " in apart (allowed " ~ r2(gap / inch) ~ "): something must carry the piece between them");
    if (res.turned)
        why = append(why, "the piece turns " ~ r2(ang / degree) ~ " deg (allowed " ~ r2(turn / degree) ~ ")");
    var t = "";
    for (var i = 0; i < size(why); i += 1)
        t ~= (i > 0 ? "; " : "") ~ why[i];
    return mergeMaps(res, { "ok" : false, "line" : s ~ " WARNING " ~ t });
}

// =============================================================================================
// A ROBOT from the three archetypes, in the robot frame, moved by T. Returns everything built, the
// lines (without "CX "), and the connectors in the robot frame.
// =============================================================================================
function connAt(T is Transform, c is map) returns map
{
    return { "p" : T * c.p, "x" : T.linear * c.x, "z" : T.linear * c.z };
}

// every archetype's bodies moved to the stand, and a mate connector and a CX line per connector
function cxRobotConns(context is Context, id is Id, d is map, T is Transform, archs is array) returns array
{
    var bodies = [];
    for (var a in archs)
    {
        for (var p in a.parts)
            bodies = append(bodies, p.q);
        bodies = concatenateArrays([bodies, lookOf(a)]);
    }
    opTransform(context, id + "stand", { "bodies" : qUnion(bodies), "transform" : T });

    var lines = [];
    for (var a in archs)
        lines = concatenateArrays([lines, a.lines]);
    // connectors: a mate connector each (owned by the archetype, named "<arch> <name>") and a line
    for (var a in archs)
        for (var n in keys(a.conn))
        {
            const c = connAt(T, a.conn[n]);
            const mid = id + ("mc" ~ a.name ~ size(lines));
            opMateConnector(context, mid, { "coordSystem" : coordSystem(c.p, c.x, c.z), "owner" : a.owner });
            try silent
            {
                cxName(context, qCreatedBy(mid, EntityType.BODY), a.name ~ " " ~ n);
            }
            lines = append(lines, connLine(a.name, n, a.conn[n]) ~ " pose:" ~ toString(d.pose));
        }
    return lines;
}

// mass, envelope, footprint and the hood settings the robot may take: the same for every layout
function cxRobotTail(context is Context, d is map, T is Transform, fs is map, frame is map, archs is array, shooter is map, ss is map) returns map
{
    var bodies = [];
    var parts = [];
    for (var a in archs)
        for (var p in a.parts)
        {
            bodies = append(bodies, p.q);
            parts = append(parts, p);
        }
    var lines = [];
    // mass and centre of mass (robot frame), from the estimates on the bodies
    var lb = 0;
    var m = vector(0, 0, 0) * inch;
    for (var p in parts)
    {
        lb += p.lb;
        m += p.lb * evApproximateCentroid(context, { "entities" : p.q });
    }
    const cg = inverse(T) * (m / lb);
    lines = append(lines, "mass total_lb:" ~ r2(lb - fs.bumperLb) ~ " with_bumpers_lb:" ~ r2(lb) ~ " cg_in:" ~ inV(cg) ~ " pose:" ~ toString(d.pose));
    lines = append(lines, cxMassCheck(lb, fs.bumperLb).line);
    // envelope at this pose, robot frame: height and how far past the frame perimeter
    // envelope at this pose without the bumpers, measured in the robot's own axes at its stand
    const robotOnly = qSubtraction(qUnion(bodies), frame.bumper);
    const bb = evBox3d(context, { "topology" : robotOnly, "tight" : true, "cSys" : coordSystem(T * (vector(0, 0, 0) * meter), T.linear * vector(1, 0, 0), vector(0, 0, 1)) });
    const height = bb.maxCorner[2];
    var env = "envelope pose:" ~ toString(d.pose) ~ " height_in:" ~ r4(height / inch) ~ " front_past_frame_in:" ~ r4((bb.maxCorner[0] - d.length / 2) / inch)
            ~ " back_past_frame_in:" ~ r4((-bb.minCorner[0] - d.length / 2) / inch) ~ " side_past_frame_in:" ~ r4((max(bb.maxCorner[1], -bb.minCorner[1]) - d.width / 2) / inch);
    const over = max(max(bb.maxCorner[0] - d.length / 2, -bb.minCorner[0] - d.length / 2), max(bb.maxCorner[1], -bb.minCorner[1]) - d.width / 2);
    if (d.pose == CxPose.STOW)
    {
        env ~= (height > d.heightMax ? " WARNING taller than " ~ r2(d.heightMax / inch) ~ " in stowed (starting height)" : " start_height OK");
        // starting configuration: nothing but bumpers outside the frame perimeter (rules.yaml
        // starting_overhang_max 0). The piece path round the back of
        // the wheel (axle 8 in back) runs 2.41 in past a 28 in frame, 3.41 in past 26 in
        env ~= (over > 0.01 * inch ? " WARNING sticks " ~ r2(over / inch) ~ " in out of the frame perimeter stowed (starting overhang)" : " start_overhang OK");
    }
    else
        env ~= ((bb.maxCorner[0] - d.length / 2) > d.extMax ? " WARNING reaches past " ~ r2(d.extMax / inch) ~ " in out of the frame" : " extension OK");
    lines = append(lines, env);
    // the whole robot with bumpers as a box, robot frame: the reach search stands it on the field mesh
    const all = evBox3d(context, { "topology" : qUnion(bodies), "tight" : true, "cSys" : coordSystem(T * (vector(0, 0, 0) * meter), T.linear * vector(1, 0, 0), vector(0, 0, 1)) });
    lines = append(lines, "footprint box_in:" ~ inV(all.minCorner) ~ "," ~ inV(all.maxCorner) ~ " pose:" ~ toString(d.pose));
    // the hood settings the robot may take: everything but the hood stays as posed, the hood's top
    // moves with the setting; a setting taller than the limit gets no exits (never offered to
    // the reach search)
    const rest = evBox3d(context, { "topology" : qSubtraction(robotOnly, shooter.hood), "tight" : true, "cSys" : coordSystem(T * (vector(0, 0, 0) * meter), T.linear * vector(1, 0, 0), vector(0, 0, 1)) });
    var allowed = [];
    for (var a in cxHoodSettings(ss))
    {
        const top = max(rest.maxCorner[2], hoodTop(ss, a));
        if (top > d.heightMax + 0.001 * inch)
            lines = append(lines, "setting hood_" ~ r2(a / degree) ~ " height_in:" ~ r4(top / inch) ~ " WARNING taller than " ~ r2(d.heightMax / inch) ~ " in: no exits printed");
        else
            allowed = append(allowed, a);
    }
    return { "lines" : lines, "bodies" : bodies, "height" : height, "over" : over, "allowed" : allowed, "lb" : lb };
}

// the shooter spec at a pose: stowed, the hood sits at the setting with the lowest top. Not the
// flattest: the plate reaches back past the axle, so a flat hood lifts its far end highest
function cxShooterAtPose(ss is map, pose is CxPose) returns map
{
    var hood = ss.hood;
    if (pose == CxPose.STOW)
    {
        for (var a in cxHoodSettings(ss))
            if (hoodTop(ss, a) < hoodTop(ss, hood))
                hood = a;
    }
    var out = ss;
    out.hood = hood;
    out.scoreHood = ss.hood;
    return out;
}

// The shooter template's keys (cxConceptDefaults, robotInputs) as each piece's spec, so a rig concept builds its
// intake and hopper from the same keys as the template (pieces plan step 2): the frame spec (d.piece), the intake
// (stowDeg, intakeDeg, intakeReach, intakeRollerD, intakeWidth), the shooter (lanes, hood range, axleX/Z, wheelR,
// shooter, rollerReach, pieceThick) and the hopper (lanes, hopperWall, hopperFull, hopperWidth, hopperExtend), its
// feeder's top placed at `handoffIn` (the next piece's entry, robot frame)
export function cxFrameKeys(d is map) returns map
{
    var fs = cxFrameSpec(d.length, d.width);
    if (d.piece != undefined)
        fs.piece = d.piece;
    return fs;
}

export function cxIntakeKeys(fs is map, d is map) returns map
{
    var ins = cxIntakeSpec(fs);
    ins.stowDeg = d.stowDeg;
    ins.intakeDeg = d.intakeDeg;
    if (d.intakeReach != undefined)
        ins.reach = d.intakeReach;
    if (d.intakeRollerD != undefined)
        ins.rollerD = d.intakeRollerD;
    if (d.intakeWidth != undefined)
        ins.width = d.intakeWidth;
    return ins;
}

export function cxShooterKeys(fs is map, d is map) returns map
{
    var ss = cxShooterSpec(fs, d.lanes);
    ss.hood = d.hood;
    ss.hoodMin = d.hoodMin;
    ss.hoodMax = d.hoodMax;
    ss.hoodStep = d.hoodStep;
    // the axle's place and the wheel as concept inputs
    if (d.axleZ != undefined)
        ss.axle = vector(ss.axle[0], ss.axle[1], d.axleZ);
    if (d.axleX != undefined)
        ss.axle = vector(d.axleX, ss.axle[1], ss.axle[2]);
    if (d.wheelR != undefined)
        ss.wheelR = d.wheelR;
    if (d.shooter != undefined)
        ss.kind = d.shooter;
    if (d.rollerReach != undefined)
        ss.reach = d.rollerReach;
    if (d.pieceThick != undefined)
        ss.thick = d.pieceThick;
    return ss;
}

export function cxHopperKeys(fs is map, d is map, handoffIn is Vector) returns map
{
    var hs = cxHopperMeet(cxHopperSpec(fs, d.lanes), handoffIn);
    if (d.hopperWall != undefined)
        hs.wall = d.hopperWall;
    // hopperFull: the bin across the frame inside its 1 in rails (the floor motor under it), walls up to the
    // lowest roof less 1/2 in (a net or a lid); hopperWidth still wins, hopperWall does not
    if (d.hopperFull == true)
    {
        hs.binW = fs.width - 2 * inch;
        hs.motorUnder = true;
        if (d.heightMax != undefined)
            hs.wall = d.heightMax - fs.deck - 0.5 * inch;
    }
    if (d.hopperWall != undefined && d.hopperFull != true)
        hs.wall = d.hopperWall;
    if (d.hopperWidth != undefined)
    {
        hs.binW = d.hopperWidth;
        hs.motorUnder = hs.motorUnder || d.hopperWidth > fs.width - 2 * (SIDE_DRIVE + KRAKEN.X60.len) * inch + 0.01 * inch;
    }
    if (d.hopperExtend != undefined)
        hs.extend = d.hopperExtend;
    return hs;
}

function cxRobot(context is Context, id is Id, d is map, T is Transform) returns map
{
    const fs = cxFrameKeys(d);
    const ins = cxIntakeKeys(fs, d);
    const ss = cxShooterKeys(fs, d);
    const ssPose = cxShooterAtPose(ss, d.pose);
    const shooterHood = ssPose.hood;

    const frame = cxFrame(context, id + "frame", fs);
    const intake = cxIntake(context, id + "intake", ins, d.pose);
    const hs = cxHopperKeys(fs, d, cxShooterConn(ss).handoff_in.p);
    const hopper = cxHopper(context, id + "hopper", hs);
    var shooter = cxShooter(context, id + "shooter", ssPose);
    // the turret: a yaw joint under the shooter; the hand-offs are made at its home (yaw 0)
    const feedConn = shooter.conn;
    var tr = undefined;
    if (d.turret != undefined)
    {
        tr = cxTurret(context, id + "turret", d.turret, shooter, cxPoseName(d.pose), d.yawWant, fs.deck);
        shooter.conn = tr.conn;
        shooter.parts = concatenateArrays([shooter.parts, tr.parts]);
        shooter.look = concatenateArrays([shooter.look, tr.look]);
    }
    const archs = [frame, intake, hopper, shooter];

    var lines = cxRobotConns(context, id, d, T, archs);
    if (tr != undefined)
        lines = concatenateArrays([lines, tr.lines]);
    // the hand-offs along the piece's path, the intake at its intake pose whatever pose is shown:
    // intake -> hopper -> shooter (before the hopper, intake -> shooter warned 25.3 in apart)
    const handOut = cxIntakeConn(ins, ins.intakeDeg).handoff_out;
    const ho = cxHandoff("intake.handoff_out->hopper.handoff_in", handOut, hopper.conn.handoff_in, 0.5 * ins.piece, 45 * degree);
    const ho2 = cxHandoff("hopper.handoff_out->shooter.handoff_in", hopper.conn.handoff_out, feedConn.handoff_in, 0.5 * hs.piece, 45 * degree);
    lines = append(lines, ho.line);
    lines = append(lines, ho2.line);
    const hk = cxHopperCheck(hopper.holds, d.preload);
    lines = append(lines, hk.line);
    // the extended bin's front against the rule's extension past the frame
    if (hs.extend > 0.01 * inch)
    {
        const past = hs.inletX + hs.extend - fs.length / 2;
        lines = append(lines, "check hopper_extend past_frame_in:" ~ r4(past / inch) ~ " limit_in:" ~ r4(d.extMax / inch)
                    ~ (past > d.extMax + 0.001 * inch ? " WARNING the extended hopper reaches past the extension limit" : " OK"));
    }

    const tail = cxRobotTail(context, d, T, fs, frame, archs, shooter, ss);
    lines = concatenateArrays([lines, tail.lines]);
    const bodies = tail.bodies;
    const height = tail.height;
    const over = tail.over;
    const allowed = tail.allowed;
    return { "lines" : lines, "bodies" : bodies, "height" : height, "over" : over, "allowed" : allowed, "stowHood" : shooterHood, "frame" : frame, "intake" : intake, "hopper" : hopper, "shooter" : shooter, "ins" : ins, "hs" : hs, "ss" : ss,
            "handoff" : ho, "handoff2" : ho2, "holdsCheck" : hk, "fs" : fs, "archs" : archs, "turret" : tr,
            "turretT" : tr == undefined ? identityTransform() : tr.T };
}

const X_BOUNDS = { (meter) : [-8.2, -4.645, 8.2] } as LengthBoundSpec;
const Y_BOUNDS = { (meter) : [-4.0, 0.2252, 4.0] } as LengthBoundSpec;
const HEADING_BOUNDS = { (degree) : [-180, 0, 180] } as AngleBoundSpec;
const FRAME_BOUNDS = { (inch) : [15, 26, 40] } as LengthBoundSpec;
// defaults: a hood at 73 deg, range 45 to 86
const HOOD_BOUNDS = { (degree) : [10, 73, 89] } as AngleBoundSpec;
const HOOD_MIN_BOUNDS = { (degree) : [10, 45, 89] } as AngleBoundSpec;
const HOOD_MAX_BOUNDS = { (degree) : [10, 86, 89] } as AngleBoundSpec;
const HOOD_STEP_BOUNDS = { (degree) : [1, 5, 30] } as AngleBoundSpec;
const STOW_BOUNDS = { (degree) : [0, 100, 150] } as AngleBoundSpec;
const DOWN_BOUNDS = { (degree) : [-90, -20, 45] } as AngleBoundSpec;
const SPEED_BOUNDS = { (unitless) : [0.5, 6.25, 20] } as RealBoundSpec;
// 3 lanes: 4 put the outer lanes 8.9 in off centre, and they missed
const LANE_BOUNDS = { (unitless) : [1, 3, 6] } as IntegerBoundSpec;

const WALL_BOUNDS = { (inch) : [1, 10, 20] } as LengthBoundSpec;

// the flight step, for the drawn arcs only (Python flies the real checks on the field mesh)
const G = 9.80665;
const DT = 0.02;
const TMAX = 4.0;

// a piece's flight, a gravity arc (no air: kickoff is geometry), 0.02 s steps: metres and m/s in, points out; g: the
// concept's game keys
function fly(p0 is Vector, v0 is Vector, g is map) returns map
{
    const aim = g.target;
    var p = p0;
    var v = v0;
    var t = 0;
    var pts = [p0 * meter];
    var closest = inf;
    var apex = p0[2];
    while (t <= TMAX)
    {
        const a = vector(0, 0, -G);
        const np = p + v * DT + a * (0.5 * DT * DT);
        v = v + a * DT;
        t += DT;
        closest = min(closest, norm(np - aim));
        apex = max(apex, np[2]);
        pts = append(pts, np * meter);
        if ((p[2] > aim[2] && np[2] <= aim[2]) || np[2] < -0.5)
            break;
        p = np;
    }
    return { "pts" : pts, "closest" : closest, "apex" : apex, "t" : t };
}

function robotInputs(definition is map) returns map
{
    return { "pose" : definition.pose, "length" : definition.length, "width" : definition.width, "lanes" : definition.lanes,
            "hood" : definition.hood, "hoodMin" : definition.hoodMin, "hoodMax" : definition.hoodMax, "hoodStep" : definition.hoodStep,
            "stowDeg" : definition.stowDeg, "intakeDeg" : definition.intakeDeg, "heightMax" : definition.heightMax, "extMax" : definition.extMax,
            "hopperWall" : definition.hopperWall, "preload" : definition.preload, "axleZ" : definition.axleZ, "turret" : definition.turret,
            "piece" : definition.piece, "axleX" : definition.axleX, "wheelR" : definition.wheelR, "hopperWidth" : definition.hopperWidth,
            "hopperFull" : definition.hopperFull, "hopperExtend" : definition.hopperExtend,
            "intakeReach" : definition.intakeReach, "intakeRollerD" : definition.intakeRollerD, "intakeWidth" : definition.intakeWidth,
            "shooter" : definition.shooter, "rollerReach" : definition.rollerReach, "pieceThick" : definition.pieceThick };
}

// A concept's inputs (the bounds' defaults above). A short concept file (featurescript/concepts/*.fs)
// merges its own numbers over these and calls cxConceptBuild. Undefined keys take the block's own: axleZ 18.8 in,
// axleX -8 in (behind centre), wheelR 2 in, hopperWidth the frame less the floor motors (hopperFull: the frame
// inside its rails and walls to heightMax, as the 2026 robots that held 80), hopperExtend none (how far the bin
// slides out with the intake, inside extMax), intakeReach 10 in,
// intakeRollerD 2 in, intakeWidth the frame less 2 in, shooter "hood" (or "rollers": a top and bottom roller
// box pivoting at axleX/axleZ, hood its angle, past 90 deg out the back; rollerReach 7 in pivot to nip, wheelR
// the rollers' radius; pieceThick a ring's thickness, what the rollers squeeze: default the piece). heightMax is the lowest roof the robot must fit under at
// every pose and hood setting: the starting height, or lower for a trench or tunnel the robot drives under.
// The game, set from its pack at kickoff: target (the marker the arcs aim at, field frame, m), the piece
// (diameter), and the rules: starting height, extension past the frame, preload.
export function cxConceptDefaults() returns map
{
    return { "pose" : CxPose.SCORE, "standX" : -4.645 * meter, "standY" : 0.2252 * meter, "heading" : 0 * degree,
            "length" : 26 * inch, "width" : 26 * inch, "lanes" : 3, "hood" : 73 * degree, "hoodMin" : 45 * degree,
            "hoodMax" : 86 * degree, "hoodStep" : 5 * degree, "stowDeg" : 100 * degree, "intakeDeg" : -20 * degree,
            "speed" : 6.25, "hopperWall" : 10 * inch, "axleZ" : undefined, "turret" : undefined,
            "axleX" : undefined, "wheelR" : undefined, "hopperWidth" : undefined, "hopperFull" : false, "hopperExtend" : undefined,
            "intakeReach" : undefined, "intakeRollerD" : undefined, "intakeWidth" : undefined,
            "shooter" : "hood", "rollerReach" : undefined, "pieceThick" : undefined,
            "target" : vector(-3.6449, 0.0, 1.825), "piece" : 5.91 * inch,
            "heightMax" : 30 * inch, "extMax" : 12 * inch, "preload" : 8 };
}

// The robot at its stand in the field frame, its CX lines printed, the shot drawn. `name` goes on the
// first line. Keys the definition leaves out come from cxConceptDefaults().
export function cxConceptBuild(context is Context, id is Id, def is map, name is string)
{
    const definition = mergeMaps(cxConceptDefaults(), def);
    const at = vector(definition.standX, definition.standY, 0 * meter);
    const fwd = vector(cos(definition.heading), sin(definition.heading), 0);
    const T = toWorld(coordSystem(at, fwd, vector(0, 0, 1)));
    var ins = robotInputs(definition);
    if (definition.turret != undefined)
    {
        // the yaw the turret needs: from its axis to the target, in the robot frame
        const hub = inverse(T) * (definition.target * meter);
        const ax = definition.turret.axis;
        ins.yawWant = atan2(hub[1] - ax[1], hub[0] - ax[0]);
    }
    const r = cxRobot(context, id + "robot", ins, T);
    const TS = T * r.turretT;
    cxSay(context, "concept stand:" ~ r4(definition.standX / meter) ~ "," ~ r4(definition.standY / meter) ~ " heading_deg:" ~ r4(definition.heading / degree)
            ~ " pose:" ~ toString(definition.pose) ~ " hood_deg:" ~ r4(definition.hood / degree) ~ " speed:" ~ r4(definition.speed) ~ " lanes:" ~ definition.lanes
            ~ " name:" ~ name);
    for (var l in r.lines)
        cxSay(context, l);
    cxSay(context, cxLookLine(r.fs.alliance));
    // every line is printed: the envelope bodies the looks replace go
    cxDropGhosts(context, id + "ghosts", r.archs);
    // the exits at every hood setting, field frame (m): what the reach search tries
    for (var a in r.allowed)
    {
        const ex = cxShooterExits(r.ss, a);
        for (var k = 0; k < size(ex); k += 1)
            cxSay(context, "exit lane:" ~ (k + 1) ~ " p:" ~ mV(TS * ex[k].p) ~ " d:" ~ dV(TS.linear * ex[k].d) ~ " speed:" ~ r4(definition.speed) ~ " setting:hood_" ~ r2(a / degree));
    }
    // the shot as set (score hood, this speed) drawn as 3D curves
    const shot = cxShooterExits(r.ss, definition.hood);
    for (var k = 0; k < size(shot); k += 1)
    {
        const p = (TS * shot[k].p) / meter;
        const dd = TS.linear * shot[k].d;
        const f = fly(p, dd * definition.speed, definition);
        opFitSpline(context, id + ("arc" ~ k), { "points" : f.pts });
        cxSay(context, "arc lane:" ~ (k + 1) ~ " closest_m:" ~ r4(f.closest) ~ " apex_m:" ~ r4(f.apex) ~ " t_s:" ~ r4(f.t) ~ " points:" ~ size(f.pts) ~ " setting:hood_" ~ r2(definition.hood / degree));
    }
}

annotation { "Feature Type Name" : "Cortex concept" }
export const cxConcept = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        annotation { "Name" : "Pose", "Default" : CxPose.SCORE }
        definition.pose is CxPose;
        annotation { "Name" : "Stand x (field frame)" }
        isLength(definition.standX, X_BOUNDS);
        annotation { "Name" : "Stand y (field frame)" }
        isLength(definition.standY, Y_BOUNDS);
        annotation { "Name" : "Heading (0 = facing +x, blue)" }
        isAngle(definition.heading, HEADING_BOUNDS);
        annotation { "Name" : "Frame length" }
        isLength(definition.length, FRAME_BOUNDS);
        annotation { "Name" : "Frame width" }
        isLength(definition.width, FRAME_BOUNDS);
        annotation { "Name" : "Lanes" }
        isInteger(definition.lanes, LANE_BOUNDS);
        annotation { "Name" : "Hood (score pose)" }
        isAngle(definition.hood, HOOD_BOUNDS);
        annotation { "Name" : "Hood lowest" }
        isAngle(definition.hoodMin, HOOD_MIN_BOUNDS);
        annotation { "Name" : "Hood highest" }
        isAngle(definition.hoodMax, HOOD_MAX_BOUNDS);
        annotation { "Name" : "Hood step (exits printed)" }
        isAngle(definition.hoodStep, HOOD_STEP_BOUNDS);
        annotation { "Name" : "Intake stowed (above level)" }
        isAngle(definition.stowDeg, STOW_BOUNDS);
        annotation { "Name" : "Intake down (above level)" }
        isAngle(definition.intakeDeg, DOWN_BOUNDS);
        annotation { "Name" : "Exit speed (m/s)" }
        isReal(definition.speed, SPEED_BOUNDS);
        annotation { "Name" : "Hopper wall height" }
        isLength(definition.hopperWall, WALL_BOUNDS);
    }
    {
        cxConceptBuild(context, id, definition, "Cortex concept");
    });

// =============================================================================================
// JOINTS. One revolute or prismatic joint on a parent connector, with a range, hard
// stops and a value per pose; the poses are a list of names per concept. The line format is fixed in
// docs/cx_format.md: Python rebuilds the chain from it without the CAD.
// Values are plain numbers: degrees for a revolute, inches for a prismatic. A rig is the joints in chain
// order, { order, j }; home is every joint at 0; a link is a box at home (robot frame) moved by its joint.
// =============================================================================================
export function cxJoint(arch is string, n is string, kind is string, parent is string, parentJoint is string, axis is Vector,
    origin is Vector, range is array, stops is array, values is map) returns map
{
    return { "name" : arch ~ "." ~ n, "kind" : kind, "parent" : parent, "parentJoint" : parentJoint, "axis" : normalize(axis),
            "origin" : origin, "range" : range, "stops" : stops, "values" : values };
}

// an intake's own joint on the frame, for d.joints: "pivot" (revolute about the robot's y, deg, + lifts the front up)
// at `origin`, or "slide" (prismatic along +x, in, + slides out the front) from `origin`; values: pose -> deg or in.
// Its name is "intake.pivot" or "intake.slide": give it as the joint of the intake's plates and rollers
export function cxIntakeJoint(kind is string, origin is Vector, values is map) returns map
{
    var lo = inf;
    var hi = -inf;
    for (var k, v in values)
    {
        lo = min(lo, v);
        hi = max(hi, v);
    }
    const pad = kind == "pivot" ? 5 : 0.5;
    return cxJoint("intake", kind, kind == "pivot" ? "revolute" : "prismatic", "frame.mount", "robot",
        kind == "pivot" ? vector(0, -1, 0) : vector(1, 0, 0), origin, [lo, hi], [lo - pad, hi + pad], values);
}

// piecewise linear in a table [[q, v], ...] (q rising), held at the ends
export function cxInterp(t is array, q is number) returns number
{
    if (q <= t[0][0])
        return t[0][1];
    for (var i = 1; i < size(t); i += 1)
        if (q <= t[i][0])
            return t[i - 1][1] + (t[i][1] - t[i - 1][1]) * (q - t[i - 1][0]) / (t[i][0] - t[i - 1][0]);
    return t[size(t) - 1][1];
}

// a joint that isn't driven: its value is `table` at the driver's value; range, stops and values from the table
export function cxFollower(arch is string, n is string, kind is string, parent is string, parentJoint is string, axis is Vector,
    origin is Vector, driver is map, table is array) returns map
{
    var lo = inf;
    var hi = -inf;
    for (var r in table)
    {
        lo = min(lo, r[1]);
        hi = max(hi, r[1]);
    }
    var vals = {};
    for (var p in keys(driver.values))
        vals[p] = cxInterp(table, driver.values[p]);
    var j = cxJoint(arch, n, kind, parent, parentJoint, axis, origin, [lo, hi], [lo, hi], vals);
    j.follows = driver.name;
    j.table = table;
    return j;
}

export function cxRig() returns map
{
    return { "order" : [], "j" : {} };
}

export function cxRigAdd(rig is map, j is map) returns map
{
    var out = rig;
    out.order = append(out.order, j.name);
    out.j[j.name] = j;
    return out;
}

// every joint's value (followers from their drivers) for these driven values (missing: 0)
export function cxRigValues(rig is map, driven is map) returns map
{
    var v = {};
    for (var n in rig.order)
    {
        const j = rig.j[n];
        if (j.follows != undefined)
            v[n] = cxInterp(j.table, v[j.follows]);
        else
            v[n] = driven[n] == undefined ? 0 : driven[n];
    }
    return v;
}

// the values at a pose
export function cxRigAt(rig is map, pose is string) returns map
{
    var d = {};
    for (var n in rig.order)
    {
        const v = rig.j[n].values[pose];
        d[n] = v == undefined ? 0 : v;
    }
    return cxRigValues(rig, d);
}

export function cxScrew(j is map, v is number) returns Transform
{
    if (j.kind == "revolute")
        return rotationAround(line(j.origin, j.axis), v * degree);
    return transform(j.axis * v * inch);
}

// where a joint's frame has moved to (robot frame): the product of exponentials at home
export function cxRigPlace(rig is map, vals is map, name is string) returns Transform
{
    if (name == "robot")
        return identityTransform();
    const j = rig.j[name];
    return cxRigPlace(rig, vals, j.parentJoint) * cxScrew(j, vals[name]);
}

// the most steps a move is checked in (the lead: sweeps in FeatureScript, rebuilds kept fast)
const SWEEP_MAX = 24;

// the value maps from pose a to pose b: every driven joint linearly, together, in 2.5 deg / 0.5 in steps, at most
// SWEEP_MAX of them (a longer move takes longer steps)
export function cxRigSweep(rig is map, a is string, b is string) returns array
{
    const va = cxRigAt(rig, a);
    const vb = cxRigAt(rig, b);
    var steps = 1;
    for (var n in rig.order)
        if (rig.j[n].follows == undefined)
            steps = max(steps, ceil(abs(vb[n] - va[n]) / (rig.j[n].kind == "revolute" ? 2.5 : 0.5)));
    steps = min(steps, SWEEP_MAX);
    var out = [];
    for (var i = 0; i <= steps; i += 1)
    {
        var d = {};
        for (var n in rig.order)
            d[n] = va[n] + (vb[n] - va[n]) * i / steps;
        out = append(out, cxRigValues(rig, d));
    }
    return out;
}

function rng(a is array) returns string
{
    return r4(a[0]) ~ ".." ~ r4(a[1]);
}

export function cxJointLine(j is map, poses is array) returns string
{
    var s = "joint name:" ~ j.name ~ " kind:" ~ j.kind ~ " parent:" ~ j.parent ~ " parent_joint:" ~ j.parentJoint ~ " axis:" ~ dV(j.axis)
        ~ " origin_in:" ~ inV(j.origin) ~ " range:" ~ rng(j.range) ~ " stops:" ~ rng(j.stops) ~ " value:";
    for (var i = 0; i < size(poses); i += 1)
        s ~= (i > 0 ? "," : "") ~ poses[i] ~ "=" ~ r4(j.values[poses[i]] == undefined ? 0 : j.values[poses[i]]);
    // the joint's motion profile caps (deg/s^2 and deg/s, or in/s^2 and in/s) when its block was given them; none: the
    // pack's default (`cortex.concept.capability`)
    if (j.accel != undefined)
        s ~= " accel:" ~ r4(j.accel);
    if (j.vel != undefined)
        s ~= " vel:" ~ r4(j.vel);
    if (j.follows != undefined)
    {
        s ~= " follows:" ~ j.follows ~ " table:";
        for (var i = 0; i < size(j.table); i += 1)
            s ~= (i > 0 ? "," : "") ~ r4(j.table[i][0]) ~ ":" ~ r4(j.table[i][1]);
    }
    return s;
}

// a link: a box at home, corners c1 < c2 in the robot frame, moved by `joint` ("robot": fixed)
export function cxLink(name is string, joint is string, c1 is Vector, c2 is Vector, lb is number) returns map
{
    return { "name" : name, "joint" : joint, "c1" : c1, "c2" : c2, "lb" : lb };
}

export function cxLinkLine(rig is map, l is map) returns string
{
    const o = l.joint == "robot" ? vector(0, 0, 0) * inch : rig.j[l.joint].origin;
    return "link name:" ~ l.name ~ " joint:" ~ l.joint ~ " box_in:" ~ inV(l.c1 - o) ~ "," ~ inV(l.c2 - o) ~ (l.lb > 0 ? " lb:" ~ r2(l.lb) : "");
}

function corners(c1 is Vector, c2 is Vector) returns array
{
    var out = [];
    for (var x in [c1[0], c2[0]])
        for (var y in [c1[1], c2[1]])
            for (var z in [c1[2], c2[2]])
                out = append(out, vector(x, y, z));
    return out;
}

// points on a link for clearance: its corners and its four long edges every 2 in
function linkSamples(l is map) returns array
{
    const d = l.c2 - l.c1;
    var k = 0;
    for (var i = 1; i < 3; i += 1)
        if (d[i] > d[k])
            k = i;
    const n = max(1, ceil(d[k] / (2 * inch)));
    const a = (k + 1) % 3;
    const b = (k + 2) % 3;
    var out = [];
    for (var i = 0; i <= n; i += 1)
        for (var u in [l.c1[a], l.c2[a]])
            for (var v in [l.c1[b], l.c2[b]])
            {
                var p = [0 * inch, 0 * inch, 0 * inch];
                p[k] = l.c1[k] + d[k] * i / n;
                p[a] = u;
                p[b] = v;
                out = append(out, vector(p[0], p[1], p[2]));
            }
    return out;
}

// signed distance (in) from a point to a box: negative inside
function boxDist(p is Vector, lo is Vector, hi is Vector) returns number
{
    var out = 0;
    var inside = inf;
    for (var i = 0; i < 3; i += 1)
    {
        const e = max(max(lo[i] - p[i], p[i] - hi[i]), 0 * inch) / inch;
        out += e * e;
        inside = min(inside, min(p[i] - lo[i], hi[i] - p[i]) / inch);
    }
    return out > 0 ? sqrt(out) : -inside;
}

// distance (in) between two boxes (0 when they touch or overlap): a lower bound for any point of one
function boxGap(alo is Vector, ahi is Vector, blo is Vector, bhi is Vector) returns number
{
    var out = 0;
    for (var i = 0; i < 3; i += 1)
    {
        const e = max(max(blo[i] - ahi[i], alo[i] - bhi[i]), 0 * inch) / inch;
        out += e * e;
    }
    return sqrt(out);
}

function boundsOf(pts is array) returns array
{
    var lo = pts[0];
    var hi = pts[0];
    for (var p in pts)
    {
        lo = vector(min(lo[0], p[0]), min(lo[1], p[1]), min(lo[2], p[2]));
        hi = vector(max(hi[0], p[0]), max(hi[1], p[1]), max(hi[2], p[2]));
    }
    return [lo, hi];
}

// what a robot's links run into: the frame up to the deck, the four bumpers (robot frame boxes), the floor
export function cxObstacles(fs is map) returns map
{
    const L = fs.length / 2;
    const W = fs.width / 2;
    const bd = fs.bumperDepth;
    const z0 = fs.bumperBottom;
    const z1 = fs.bumperBottom + fs.bumperHeight;
    return { "frame" : [[vector(-L, -W, fs.bottom), vector(L, W, fs.deck)]],
            "bumper" : [[vector(L, -W - bd, z0), vector(L + bd, W + bd, z1)], [vector(-L - bd, -W - bd, z0), vector(-L, W + bd, z1)],
                    [vector(-L, W, z0), vector(L, W + bd, z1)], [vector(-L, -W - bd, z0), vector(L, -W, z1)]],
            "L" : L, "W" : W };
}

// links at a list of value maps: their top, how far past the frame perimeter (front, back, side), and the least
// clearance to the frame, the bumpers and the floor (in), each with the step it happened at
export function cxReach(rig is map, links is array, steps is array, ob is map) returns map
{
    var res = { "top" : -inf, "front" : -inf, "back" : -inf, "side" : -inf, "frame" : inf, "bumper" : inf, "floor" : inf };
    var samples = [];
    for (var l in links)
        samples = append(samples, linkSamples(l));
    for (var vals in steps)
        for (var li = 0; li < size(links); li += 1)
        {
            const l = links[li];
            const T = cxRigPlace(rig, vals, l.joint);
            var cs = [];
            for (var c in corners(l.c1, l.c2))
                cs = append(cs, T * c);
            const bb = boundsOf(cs);
            res.top = max(res.top, bb[1][2] / inch);
            res.front = max(res.front, (bb[1][0] / inch) - ob.L / inch);
            res.back = max(res.back, (-bb[0][0] / inch) - ob.L / inch);
            res.side = max(res.side, max(bb[1][1], -bb[0][1]) / inch - ob.W / inch);
            res.floor = min(res.floor, bb[0][2] / inch);
            for (var kind in ["frame", "bumper"])
                for (var o in ob[kind])
                    if (boxGap(bb[0], bb[1], o[0], o[1]) < res[kind])
                        for (var p in samples[li])
                            res[kind] = min(res[kind], boxDist(T * p, o[0], o[1]));
        }
    return res;
}

function reachText(r is map) returns string
{
    return "top_in:" ~ r4(r.top) ~ " front_past_frame_in:" ~ r4(r.front) ~ " back_past_frame_in:" ~ r4(r.back) ~ " side_past_frame_in:" ~ r4(r.side)
        ~ " clear_frame_in:" ~ r4(r.frame) ~ " clear_bumper_in:" ~ r4(r.bumper) ~ " clear_floor_in:" ~ r4(r.floor);
}

// a moving link's clearance is a warning below 0 (it passes through), and to the bumpers below `gap` (the rig's
// bumperGap: the boxes are rough, the drawn hardware reaches past them, bumpers flex); extension past the limit is
// a warning
function reachVerdict(r is map, extMax is ValueWithUnits, gap is ValueWithUnits) returns string
{
    var why = [];
    if (r.frame < 0)
        why = append(why, "passes " ~ r2(-r.frame) ~ " in into the frame");
    if (r.bumper < 0)
        why = append(why, "passes " ~ r2(-r.bumper) ~ " in into a bumper");
    else if (r.bumper < gap / inch)
        why = append(why, "comes within " ~ r2(r.bumper) ~ " in of a bumper (gap " ~ r2(gap / inch) ~ " in)");
    if (r.floor < 0)
        why = append(why, "goes " ~ r2(-r.floor) ~ " in below the floor");
    const ext = max(max(r.front, r.back), r.side);
    if (ext > extMax / inch + 0.001)
        why = append(why, "reaches " ~ r2(ext) ~ " in past the frame (limit " ~ r2(extMax / inch) ~ ")");
    var t = "";
    for (var i = 0; i < size(why); i += 1)
        t ~= (i > 0 ? "; " : "") ~ why[i];
    return size(why) == 0 ? " OK" : " WARNING " ~ t;
}

// --- a move swept ----------------------------------------------------------
// The moves are the poses in their list's order and back from the last to the first. At each step of a move:
// every joint inside its range and stops; the least clearance between links (a link and its own joint's, or
// its parent joint's, skipped: a fixed link counts as a parent only for its own block, an elevator's base under
// its stages), and from the moving links to the frame (up to the deck), the bumpers and the floor; the robot's
// height and extension past the frame (bumpers apart). One line per move: the worst of each and its step.
function archOf(name is string) returns string
{
    const m = match(name, "([^.]*)\\..*");
    return m.hasMatch ? m.captures[1] : name;
}

function linkParent(rig is map, child is map, parent is map) returns boolean
{
    if (child.joint == "robot")
        return false;
    const pj = rig.j[child.joint].parentJoint;
    if (pj != parent.joint)
        return false;
    return pj != "robot" || archOf(child.joint) == archOf(parent.name);
}

// a block's own sliding parts (an elevator's base, stages and carriage: one block, no revolute joint) nest by
// construction and their overlap is the block's own check; skipped too, or their fixed 0.25 in gaps hide the rest
function linkArch(l is map) returns string
{
    return archOf(l.joint == "robot" ? l.name : l.joint);
}

function linkSlides(rig is map, l is map) returns boolean
{
    return l.joint == "robot" || rig.j[l.joint].kind == "prismatic";
}

export function cxSkipPair(rig is map, a is map, b is map) returns boolean
{
    return a.joint == b.joint || linkParent(rig, a, b) || linkParent(rig, b, a)
        || (linkArch(a) == linkArch(b) && linkSlides(rig, a) && linkSlides(rig, b));
}

// least signed distance (in) from link a's sample points to link b's box, both placed
function pairClear(a is map, Ta is Transform, sa is array, b is map, Tbi is Transform, best is number) returns number
{
    var out = best;
    for (var p in sa)
        out = min(out, boxDist(Tbi * (Ta * p), b.c1, b.c2));
    return out;
}

// links: the robot's links (frame and bumpers included: they are the obstacles in `ob`, not link partners)
export function cxSweepMove(rig is map, links is array, a is string, b is string, ob is map, extMax is ValueWithUnits, heightMax) returns map
{
    const steps = cxRigSweep(rig, a, b);
    var body = [];
    for (var l in links)
        if (!match(l.name, "frame\\..*").hasMatch)
            body = append(body, l);
    var samples = [];
    for (var l in body)
        samples = append(samples, linkSamples(l));
    var res = { "link" : inf, "linkAt" : -1, "pair" : "none", "frame" : inf, "frameAt" : -1, "bumper" : inf, "bumperAt" : -1, "floor" : inf, "floorAt" : -1,
        "height" : -inf, "heightAt" : -1, "ext" : -inf, "extAt" : -1, "joint" : "OK", "jointOk" : true };
    for (var k = 0; k < size(steps); k += 1)
    {
        const vals = steps[k];
        for (var n in rig.order)
        {
            const j = rig.j[n];
            const v = vals[n];
            if (res.jointOk && (v < j.range[0] - 1e-6 || v > j.range[1] + 1e-6))
            {
                res.jointOk = false;
                res.joint = n ~ ":" ~ r2(v) ~ "@" ~ k ~ ((v < j.stops[0] - 1e-6 || v > j.stops[1] + 1e-6) ? "(past_stops)" : "(past_range)");
            }
        }
        var T = [];
        var Ti = [];
        var bb = [];
        for (var l in body)
        {
            const t = cxRigPlace(rig, vals, l.joint);
            T = append(T, t);
            Ti = append(Ti, inverse(t));
            var cs = [];
            for (var c in corners(l.c1, l.c2))
                cs = append(cs, t * c);
            bb = append(bb, boundsOf(cs));
        }
        var top = -inf;
        var ext = -inf;
        for (var i = 0; i < size(body); i += 1)
        {
            top = max(top, bb[i][1][2] / inch);
            ext = max(ext, max(max(bb[i][1][0], -bb[i][0][0]) - ob.L, max(bb[i][1][1], -bb[i][0][1]) - ob.W) / inch);
        }
        if (top > res.height)
        {
            res.height = top;
            res.heightAt = k;
        }
        if (ext > res.ext)
        {
            res.ext = ext;
            res.extAt = k;
        }
        for (var i = 0; i < size(body); i += 1)
        {
            const li = body[i];
            if (li.joint == "robot")
                continue;
            // to the frame, the bumpers, the floor
            if (bb[i][0][2] / inch < res.floor)
            {
                res.floor = bb[i][0][2] / inch;
                res.floorAt = k;
            }
            for (var kind in ["frame", "bumper"])
                for (var o in ob[kind])
                    if (boxGap(bb[i][0], bb[i][1], o[0], o[1]) < res[kind])
                    {
                        var d = res[kind];
                        for (var p in samples[i])
                            d = min(d, boxDist(T[i] * p, o[0], o[1]));
                        if (d < res[kind])
                        {
                            res[kind] = d;
                            res[kind ~ "At"] = k;
                        }
                    }
            // to every other link it may hit
            for (var j = 0; j < size(body); j += 1)
            {
                const lj = body[j];
                if (j == i || (lj.joint != "robot" && j < i) || cxSkipPair(rig, li, lj))
                    continue;
                if (boxGap(bb[i][0], bb[i][1], bb[j][0], bb[j][1]) >= res.link)
                    continue;
                const d = min(pairClear(li, T[i], samples[i], lj, Ti[j], inf), pairClear(lj, T[j], samples[j], li, Ti[i], inf));
                if (d < res.link)
                {
                    res.link = d;
                    res.linkAt = k;
                    res.pair = li.name ~ "/" ~ lj.name;
                }
            }
        }
    }
    var why = [];
    if (!res.jointOk)
        why = append(why, "a joint leaves its range (" ~ res.joint ~ ")");
    if (res.link < 0)
        why = append(why, res.pair ~ " pass " ~ r2(-res.link) ~ " in into each other at step " ~ res.linkAt);
    if (res.frame < 0)
        why = append(why, "a link passes " ~ r2(-res.frame) ~ " in into the frame at step " ~ res.frameAt);
    if (res.bumper < 0)
        why = append(why, "a link passes " ~ r2(-res.bumper) ~ " in into a bumper at step " ~ res.bumperAt);
    if (res.floor < 0)
        why = append(why, "a link goes " ~ r2(-res.floor) ~ " in below the floor at step " ~ res.floorAt);
    if (res.ext > extMax / inch + 0.001)
        why = append(why, "reaches " ~ r2(res.ext) ~ " in past the frame at step " ~ res.extAt ~ " (limit " ~ r2(extMax / inch) ~ ")");
    if (heightMax != undefined && res.height > heightMax / inch + 0.001)
        why = append(why, "taller than " ~ r2(heightMax / inch) ~ " in at step " ~ res.heightAt);
    var t = "";
    for (var i = 0; i < size(why); i += 1)
        t ~= (i > 0 ? "; " : "") ~ why[i];
    const nn = function(x)
        {
            return x < inf ? r4(x) : "none";
        };
    res.ok = size(why) == 0;
    res.steps = size(steps) - 1;
    res.sweep = steps;
    res.line = "sweep from:" ~ a ~ " to:" ~ b ~ " steps:" ~ res.steps ~ " joints:" ~ res.joint
        ~ " link_clear_in:" ~ nn(res.link) ~ " link_at:" ~ res.linkAt ~ " pair:" ~ res.pair
        ~ " frame_clear_in:" ~ nn(res.frame) ~ " frame_at:" ~ res.frameAt ~ " bumper_clear_in:" ~ nn(res.bumper) ~ " bumper_at:" ~ res.bumperAt
        ~ " floor_clear_in:" ~ nn(res.floor) ~ " floor_at:" ~ res.floorAt ~ " height_in:" ~ r4(res.height) ~ " height_at:" ~ res.heightAt
        ~ " extension_in:" ~ r4(res.ext) ~ " extension_at:" ~ res.extAt ~ (res.ok ? " OK" : " WARNING " ~ t);
    return res;
}

// the moves of a pose list: each pose to the next, and the last back to the first
export function cxMoves(poses is array) returns array
{
    var out = [];
    for (var i = 0; i + 1 < size(poses); i += 1)
        out = append(out, [poses[i], poses[i + 1]]);
    if (size(poses) > 2)
        out = append(out, [poses[size(poses) - 1], poses[0]]);
    return out;
}

// --- motors on a joint -------------------------------------------------------------------------
// The most a motor gives held at the stator limit (kT x STATOR_A), and its free speed (rad/s)
function motorCap(kind is string) returns number
{
    return KRAKEN[kind].stall_nm / KRAKEN[kind].stall_a * STATOR_A;
}

function motorFree(kind is string) returns number
{
    return KRAKEN[kind].free_rpm * PI / 30;
}

// Time (s) to move `dist` (m or rad) with a drive giving min(stall (1 - v / free), cap) less `load` (N or N*m,
// against the move), inertia `m` (kg or kg*m^2): Euler at 2 ms to the midpoint, doubled (a symmetric
// profile, no controller). ESTIMATED: cortex.calc's closed-loop simulation (ReCalc) is the reference.
export function cxMoveTime(dist is number, m is number, stall is number, cap is number, free is number, load is number) returns map
{
    if (dist <= 1e-9)
        return { "t" : 0, "ok" : true };
    var x = 0;
    var v = 0;
    var t = 0;
    const dt = 0.002;
    while (x < dist / 2)
    {
        const f = min(stall * (1 - v / free), cap) - load;
        if (f <= 0 && v <= 1e-9)
            return { "t" : inf, "ok" : false };
        v = max(v + f / m * dt, 0);
        x += v * dt;
        t += dt;
        if (t > 10)
            return { "t" : inf, "ok" : false };
    }
    return { "t" : 2 * t, "ok" : true };
}

const LB_KG = 0.45359237;
const IN_M = 0.0254;
const G_SI = 9.80665;
const LBF_N = 4.4482216;
// holding and torque margins under this are a warning (ESTIMATED: twice the load, as a rule of thumb)
const MARGIN_MIN = 2;

// =============================================================================================
// ELEVATOR. WCP's GreyT Elevator (Cascade) V4 by default (2x1 tube 1/16 in
// wall, each stage's top 1 in above the one it sits in, carriage at least 8 in wide, the first stage on #25H
// chain from 22T sprockets, any gearbox with a 1/2 in hex output: the Single Stage at 5:1 with X60s).
// `stages` counts what moves, the carriage included: 1 is a carriage on a fixed mast, 2 one moving stage and
// the carriage. Cascade: every stage moves together, stage k of n at k/n of the carriage; the carriage at n x
// the chain's speed, the chain carrying n x the load. Continuous: the carriage runs to the top of its stage
// first, then the stages rise, top one first; carriage speed = rope speed, load about 1x (general FRC
// practice, not WCP's).
// Detail recipe: elevator_detail.fs is the worked example (2 stages, cascade): 2x1x1/16 tube with a 1/4 in gap
// between stages, printed roller blocks, two X60s on a cross shaft behind the mast through a 12:60 belt, open HTD
// belt rigging, printed top stops, cxFasteners for every bolt; build guide EL1-EL6.
// s: name, base (mast base centre on the deck, robot frame), tilt (from vertical, top forward), stages,
//    rigging ("cascade" | "continuous"), tubeLen, carriageW, carriageH, travel (carriage, at the top),
//    overlapMin, payloadLb (what the carriage carries), motors, kind, ratio, pd (sprocket pitch diameter),
//    baseLb, stageLb (a moving stage), carriageLb, values (pose -> carriage travel, in)
// Connectors: mount (the base, on the deck), carriage (moves: its front face centre).
// A TELESCOPE is the same block on an arm: parentJoint (default "robot") names the arm's joint, and
// base and tilt place it at home in the robot frame (tilt 90 deg: along an arm at 0 deg, the +x). Its stages and
// carriage then turn with the arm. Gravity along it changes with the arm's angle: its hold and its time take the
// worst, the whole load along it (ESTIMATED). Put its spec in the rig robot's `arms`, in chain order (the arm it
// rides on before it, a wrist on its `carriage` after it).
// =============================================================================================
export function cxElevatorSpec(frame is map) returns map
{
    // ESTIMATED until calibrated: mast 4 in ahead of centre, 2 stages, 34 in tubes, 10 in carriage 8 in tall,
    // 6 in overlap, 46 in travel; 4 lb base, 3.5 lb a moving stage, 2 lb carriage (motors apart), 10 lb payload
    return { "name" : "elevator", "base" : vector(4 * inch, 0 * inch, frame.deck), "tilt" : 0 * degree, "stages" : 2, "rigging" : "cascade",
            "tubeLen" : 34 * inch, "carriageW" : 10 * inch, "carriageH" : 8 * inch, "travel" : 46 * inch, "overlapMin" : 6 * inch,
            "payloadLb" : 10, "motors" : 2, "kind" : "X60", "ratio" : 5, "pd" : 1.757 * inch,
            "baseLb" : 4, "stageLb" : 3.5, "carriageLb" : 2, "values" : { "stow" : 0 }, "parentJoint" : "robot", "accel" : undefined, "vel" : undefined };
}

// a telescope rides on an arm; an elevator stands on the robot
function elevOnArm(s is map) returns boolean
{
    return s.parentJoint != undefined && s.parentJoint != "robot";
}

function elevParentJoint(s is map) returns string
{
    return elevOnArm(s) ? s.parentJoint : "robot";
}

// rigging factor: carriage speed over chain speed (and the chain's load over the carriage's)
function elevFactor(s is map) returns number
{
    return s.rigging == "cascade" ? s.stages : 1;
}

// the moving stages' tables: stage k (1 .. stages - 1, the lowest first) against the carriage's travel
export function cxElevatorTables(s is map) returns array
{
    const n = s.stages;
    const T = s.travel / inch;
    var out = [];
    for (var k = 1; k < n; k += 1)
    {
        if (s.rigging == "cascade")
            out = append(out, [[0, 0], [T, T * k / n]]);
        else
        {
            const S = T / n;
            var t = [];
            for (var i = 0; i <= n; i += 1)
            {
                const q = i * S;
                var v = 0;
                for (var j = 1; j <= k; j += 1)
                    v += cl(q - (n - j) * S, 0, S);
                t = append(t, [q, v]);
            }
            out = append(out, t);
        }
    }
    return out;
}

// the drive at the carriage: free speed (in/s), the most force (lbf, at the stator limit), and the stall force
export function cxElevatorDrive(s is map) returns map
{
    const f = elevFactor(s);
    const r = s.pd / 2 / meter;
    const chainFree = KRAKEN[s.kind].free_rpm / s.ratio * PI * s.pd / inch / 60;
    const cap = s.motors * motorCap(s.kind) * s.ratio / r / f;
    const stall = s.motors * KRAKEN[s.kind].stall_nm * s.ratio / r / f;
    // the load at the carriage: payload and carriage, and each moving stage at its share of the carriage's travel
    var w = s.payloadLb + s.carriageLb;
    var m = s.payloadLb + s.carriageLb;
    for (var k = 1; k < s.stages; k += 1)
    {
        const share = s.rigging == "cascade" ? k / s.stages : 1;
        w += s.stageLb * share;
        m += s.stageLb * share * share;
    }
    // on an arm the slide can point straight up: the whole load along it (ESTIMATED worst case)
    return { "chainFree" : chainFree, "free" : chainFree * f, "capN" : cap, "stallN" : stall, "loadLb" : elevOnArm(s) ? w : w * cos(s.tilt), "massKg" : m * LB_KG };
}

// stage k's (0: the base) uprights and the carriage, mast-local (x forward, z up from the base), at home
function elevParts(s is map) returns array
{
    const n = s.stages;
    var out = [];
    for (var k = 0; k < n; k += 1)
    {
        const yc = s.carriageW / 2 + 0.75 * inch + (n - 1 - k) * 1.25 * inch;
        for (var side in [-1, 1])
            out = append(out, { "stage" : k, "side" : side, "c1" : vector(-1 * inch, side * yc - 0.5 * inch, k * inch),
                        "c2" : vector(1 * inch, side * yc + 0.5 * inch, k * inch + s.tubeLen) });
    }
    const z0 = (n - 1) * inch + inch;
    out = append(out, { "stage" : n, "side" : 0, "c1" : vector(-1 * inch, -s.carriageW / 2, z0), "c2" : vector(1 * inch, s.carriageW / 2, z0 + s.carriageH) });
    return out;
}

// the mast's turn (tilt) about its base and the home box (robot frame) a mast-local box takes
function elevTurn(s is map) returns Transform
{
    return rotationAround(line(s.base, vector(0, 1, 0)), s.tilt);
}

function elevBox(s is map, c1 is Vector, c2 is Vector) returns array
{
    const T = elevTurn(s);
    var pts = [];
    for (var c in corners(c1, c2))
        pts = append(pts, T * (s.base + c));
    return boundsOf(pts);
}

export function cxElevatorJoints(s is map) returns array
{
    const ax = elevTurn(s).linear * vector(0, 0, 1);
    const T = s.travel / inch;
    const pj = elevParentJoint(s);
    var lift = cxJoint(s.name, "lift", "prismatic", s.name ~ ".mount", pj, ax, s.base, [0, T], [-0.25, T + 0.25], s.values);
    lift.accel = s.accel;
    lift.vel = s.vel;
    var out = [lift];
    const tabs = cxElevatorTables(s);
    for (var k = 1; k < s.stages; k += 1)
        out = append(out, cxFollower(s.name, "stage" ~ (k + 1), "prismatic", s.name ~ ".mount", pj, ax, s.base, lift, tabs[k - 1]));
    return out;
}

export function cxElevatorConn(s is map) returns map
{
    const T = elevTurn(s);
    const z0 = s.stages * inch;
    return { "mount" : conn(s.base, vector(1, 0, 0), vector(0, 0, 1)),
            "carriage" : conn(T * (s.base + vector(1 * inch, 0 * inch, z0 + s.carriageH / 2)), T.linear * vector(0, 0, 1), T.linear * vector(1, 0, 0)) };
}

// relative travel at the top: each moving stage over the one it sits in, and the carriage over its stage
export function cxElevatorOverlap(s is map) returns map
{
    const rel = s.travel / s.stages;
    const stage = s.stages > 1 ? s.tubeLen - inch - rel : inf * inch;
    const carriage = s.tubeLen - inch - s.carriageH - rel;
    const ok = stage >= s.overlapMin && carriage >= 0 * inch;
    var t = "check " ~ s.name ~ " overlap stage_overlap_in:" ~ (s.stages > 1 ? r4(stage / inch) : "none") ~ " min_in:" ~ r4(s.overlapMin / inch)
        ~ " carriage_room_in:" ~ r4(carriage / inch) ~ " rel_travel_in:" ~ r4(rel / inch) ~ " (min ESTIMATED)";
    if (ok)
        t ~= " OK";
    else
    {
        var why = [];
        if (stage < s.overlapMin)
            why = append(why, "a stage overlaps the one below by " ~ r2(stage / inch) ~ " in at the top (min " ~ r2(s.overlapMin / inch) ~ ")");
        if (carriage < 0 * inch)
            why = append(why, "the carriage runs " ~ r2(-carriage / inch) ~ " in off its stage");
        t ~= " WARNING " ~ why[0] ~ (size(why) > 1 ? "; " ~ why[1] : "");
    }
    return { "ok" : ok, "stage" : stage, "carriage" : carriage, "line" : t };
}

export function cxElevatorHold(s is map) returns map
{
    const d = cxElevatorDrive(s);
    const hold = d.capN / LBF_N;
    const margin = hold / d.loadLb;
    const ok = margin >= MARGIN_MIN;
    return { "ok" : ok, "margin" : margin, "hold" : hold, "line" : "check " ~ s.name ~ " hold force_lb:" ~ r2(hold) ~ " load_lb:" ~ r2(d.loadLb)
                ~ " rigging:" ~ s.rigging ~ " factor:" ~ elevFactor(s) ~ " margin:" ~ r2(margin)
                ~ (elevOnArm(s) ? " along:worst" : "")
                ~ (ok ? " OK" : " WARNING under " ~ MARGIN_MIN ~ "x the load at " ~ STATOR_A ~ " A stator (ESTIMATED margin)") };
}

// the time to move the carriage from one travel to another (in); gravity against an upward move, with a downward one
export function cxElevatorTime(s is map, from is number, to is number) returns map
{
    const d = cxElevatorDrive(s);
    const r = s.pd / 2 / meter;
    const f = elevFactor(s);
    const free = motorFree(s.kind) / s.ratio * r * f;
    const load = (to > from ? 1 : -1) * d.loadLb * LBF_N;
    return cxMoveTime(abs(to - from) * IN_M, d.massKg, d.stallN, d.capN, free, load);
}

// Builds the elevator at home (bodies: the uprights, the carriage, the X60s behind the base). Returns its
// joints, links, parts (each with its joint and home centroid), connectors (home) and lines.
// ---- drawn as built: rough "Crayola CAD", no fasteners; geometry only -------------
function mastBox(context is Context, id is Id, s is map, c1 is Vector, c2 is Vector, n is string, kind is string) returns Query
{
    fCuboid(context, id, { "corner1" : s.base + c1, "corner2" : s.base + c2 });
    const q = qCreatedBy(id, EntityType.BODY);
    opTransform(context, id + "tilt", { "bodies" : q, "transform" : elevTurn(s) });
    return cxLook(context, q, n, kind);
}

function mastCyl(context is Context, id is Id, s is map, a is Vector, b is Vector, r is ValueWithUnits, n is string, kind is string) returns Query
{
    fCylinder(context, id, { "bottomCenter" : s.base + a, "topCenter" : s.base + b, "radius" : r });
    const q = qCreatedBy(id, EntityType.BODY);
    opTransform(context, id + "tilt", { "bodies" : q, "transform" : elevTurn(s) });
    return cxLook(context, q, n, kind);
}

// one of elevParts' boxes drawn: a stage's upright (its tube; the left one also carries the stage's crossbars behind,
// its bearing blocks to the stage outside it, and on the base the gearbox, sprockets and chain), or the carriage
// as a small frame riding on bearing blocks
function elevLook(context is Context, id is Id, s is map, pp is map) returns array
{
    const n = s.stages;
    const k = pp.stage;
    const I = inch;
    const nm = s.name ~ (k == n ? " carriage" : " stage " ~ (k + 1));
    if (k == n)
    {
        const W = s.carriageW / 2;
        const z0 = pp.c1[2];
        const z1 = pp.c2[2];
        var out = [];
        for (var sd in [-1, 1])
        {
            const tag = sd > 0 ? "left" : "right";
            out = append(out, mastBox(context, id + ("plate" ~ tag), s, vector(-1 * I, sd * (W - 0.25 * I), z0), vector(1 * I, sd * W, z1), nm ~ " plate " ~ tag, "elevator"));
            for (var zb in [z0 + 0.25 * I, z1 - 1.75 * I])
                out = append(out, mastBox(context, id + ("brg" ~ tag ~ (zb == z0 + 0.25 * I ? "B" : "T")), s, vector(-0.75 * I, sd * W, zb),
                            vector(0.75 * I, sd * (W + 0.25 * I), zb + 1.5 * I), nm ~ " bearing block", "motor"));
        }
        for (var zc in [z0, z1 - 1 * I])
            out = append(out, mastBox(context, id + ("bar" ~ (zc == z0 ? "B" : "T")), s, vector(0 * I, -(W - 0.25 * I), zc), vector(1 * I, W - 0.25 * I, zc + 1 * I),
                        nm ~ " crossbar", "elevator"));
        return out;
    }
    var out = [mastBox(context, id + "tube", s, pp.c1, pp.c2, nm ~ (pp.side > 0 ? " tube left" : " tube right"), "elevator")];
    if (pp.side < 0)
        return out;
    const yc = (pp.c1[1] + pp.c2[1]) / 2;
    const z0 = pp.c1[2];
    const z1 = pp.c2[2];
    // crossbars behind the tubes, bottom and top
    for (var zc in [z0, z1 - 1 * I])
        out = append(out, mastBox(context, id + ("bar" ~ (zc == z0 ? "B" : "T")), s, vector(-1.75 * I, -(yc + 0.5 * I), zc), vector(-1 * I, yc + 0.5 * I, zc + 1 * I),
                    nm ~ " crossbar", "elevator"));
    // bearing blocks to the stage outside, at the bottom of this one (each side)
    if (k > 0)
        for (var sd in [-1, 1])
            out = append(out, mastBox(context, id + ("brg" ~ (sd > 0 ? "L" : "R")), s, vector(-0.75 * I, sd * (yc + 0.5 * I), z0 + 0.25 * I),
                        vector(0.75 * I, sd * (yc + 0.75 * I), z0 + 1.75 * I), nm ~ " bearing block", "motor"));
    if (k == 0)
    {
        // the gearbox the motors face into, a sprocket at the bottom and top, the chain between (both strands)
        const zt = (1.5 + 2.9 * (s.motors - 1)) * I + KRAKEN[s.kind].r * I + 0.25 * I;
        out = append(out, mastBox(context, id + "gearbox", s, vector(-1.9 * I, -2.25 * I, 0 * I), vector(-1.0 * I, 2.25 * I, zt), s.name ~ " gearbox", "motor"));
        for (var zs in [1.5 * I, z1 - 1.5 * I])
            out = append(out, mastCyl(context, id + ("spr" ~ (zs == 1.5 * I ? "B" : "T")), s, vector(-0.3 * I, -0.15 * I, zs), vector(-0.3 * I, 0.15 * I, zs),
                        0.75 * I, s.name ~ " sprocket", "wheel"));
        for (var xs in [-1.05, 0.45])
            out = append(out, mastCyl(context, id + ("chain" ~ (xs < 0 ? "B" : "F")), s, vector(xs * I, 0 * I, 1.5 * I), vector(xs * I, 0 * I, z1 - 1.5 * I),
                        0.12 * I, s.name ~ " chain", "wheel"));
    }
    return out;
}

// side plates with rollers between them, filling the box x0..x1 (beam frame from the pivot), w wide, h high
function rollerBox(context is Context, id is Id, s is map, x0 is ValueWithUnits, x1 is ValueWithUnits, w is ValueWithUnits, h is ValueWithUnits,
    n is string, kind is string) returns array
{
    const P = s.pivot;
    const I = inch;
    var out = [];
    for (var sd in [-1, 1])
        out = append(out, lBox(context, id + ("plate" ~ (sd > 0 ? "L" : "R")), P + vector(x0, sd * (w / 2 - 0.25 * I), -h / 2), P + vector(x1, sd * w / 2, h / 2),
                    n ~ " side plate " ~ (sd > 0 ? "left" : "right"), kind));
    const r = min(1 * I, h / 6);
    var xs = [(x0 + x1) / 2];
    if (x1 - x0 > 3.5 * I)
        xs = [x0 + r + 0.4 * I, x1 - r - 0.4 * I];
    var i = 0;
    for (var x in xs)
        for (var zs in [-1, 1])
        {
            const z = zs * (h / 2 - r - 0.25 * I);
            out = append(out, lCyl(context, id + ("roller" ~ i), P + vector(x, -(w / 2 - 0.25 * I), z), P + vector(x, w / 2 - 0.25 * I, z), r, n ~ " roller", "wheel"));
            i += 1;
        }
    return out;
}

// an arm link drawn: an effector or a wide beam with no effector (an intake on a wrist) as rollers between side
// plates; a beam as one tube (up to 2.5 in wide) or two tubes with a crossbar, from a hub on the pivot to the
// effector, with the driven sprocket on the hub
function armLook(context is Context, id is Id, s is map, l is map, kind is string) returns array
{
    const P = s.pivot;
    const I = inch;
    const nm = s.name;
    if (match(l.name, ".*effector").hasMatch)
        return rollerBox(context, id, s, s.length - s.effLen, s.length, s.effW, s.effH, nm ~ " effector", kind);
    if (s.effLen <= 0 * I && s.width >= 4 * I)
        return rollerBox(context, id, s, -1 * I, s.length, s.width, s.depth, nm ~ " intake", kind);
    const x1 = s.length - s.effLen;
    const w = s.width;
    const d = min(s.depth, 2 * I);
    var out = [lCyl(context, id + "hub", P + vector(0 * I, -w / 2, 0 * I), P + vector(0 * I, w / 2, 0 * I), max(d / 2 + 0.25 * I, 0.75 * I), nm ~ " hub", kind),
            lCyl(context, id + "sprocket", P + vector(0 * I, -(w / 2 + 0.75 * I), 0 * I), P + vector(0 * I, -(w / 2 + 0.6 * I), 0 * I), 1.75 * I, nm ~ " sprocket", "wheel")];
    // all effector (a wrist whose effector starts at the pivot): no tube to draw (a zero-length box failed)
    if (x1 < 0.5 * I)
        return out;
    if (w <= 2.5 * I)
        return append(out, lBox(context, id + "tube", P + vector(0 * I, -w / 2, -d / 2), P + vector(x1, w / 2, d / 2), nm ~ " tube", kind));
    for (var sd in [-1, 1])
        out = append(out, lBox(context, id + ("tube" ~ (sd > 0 ? "L" : "R")), P + vector(0 * I, sd * (w / 2 - 1 * I), -d / 2), P + vector(x1, sd * w / 2, d / 2),
                    nm ~ " tube " ~ (sd > 0 ? "left" : "right"), kind));
    const xm = x1 / 2;
    return append(out, lBox(context, id + "bar", P + vector(xm - 0.5 * I, -(w / 2 - 1 * I), -d / 2), P + vector(xm + 0.5 * I, w / 2 - 1 * I, d / 2), nm ~ " crossbar", kind));
}

// what holds an arm on its parent: a dead shaft through the pivot, bracket plates either side, a gearbox the motor
// faces into (the motor moved out by the gearbox's thickness: drawn only, its numbers stay) and a belt to the sprocket
function armMountLook(context is Context, id is Id, s is map, motor is Query) returns array
{
    const P = s.pivot;
    const I = inch;
    const w = s.width;
    const nm = s.name ~ " pivot";
    const r = KRAKEN[s.kind].r * I;
    var out = [lCyl(context, id + "shaft", P + vector(0 * I, -(w / 2 + 1 * I), 0 * I), P + vector(0 * I, w / 2 + 1 * I, 0 * I), 0.25 * I, nm ~ " shaft", "frame")];
    for (var sd in [-1, 1])
        out = append(out, lBox(context, id + ("bracket" ~ (sd > 0 ? "L" : "R")), P + vector(-1.25 * I, sd * (w / 2 + 0.25 * I), -4 * I),
                    P + vector(1.25 * I, sd * (w / 2 + 0.5 * I), 1.25 * I), nm ~ " bracket " ~ (sd > 0 ? "left" : "right"), "frame"));
    // an arm on the frame pivots on a tower: two uprights from the deck to the pivot (an arm on the frame floated)
    if (s.parentJoint == "robot" && P[2] > 6 * I)
        for (var sd in [-1, 1])
            out = append(out, lBox(context, id + ("tower" ~ (sd > 0 ? "L" : "R")), vector(P[0] - 1 * I, sd * (w / 2 + 0.5 * I), 3 * I),
                        vector(P[0] + 1 * I, sd * (w / 2 + 1.5 * I), P[2] + 1 * I), nm ~ " tower " ~ (sd > 0 ? "left" : "right"), "frame"));
    const g = P + vector(-2 * I, 0 * I, -2 * I);
    out = append(out, lBox(context, id + "gearbox", g + vector(-r - 0.25 * I, -(w / 2 + 1.5 * I), -r - 0.25 * I), g + vector(r + 0.25 * I, -(w / 2 + 0.5 * I), r + 0.25 * I),
                nm ~ " gearbox", "motor"));
    opTransform(context, id + "motorOut", { "bodies" : motor, "transform" : transform(vector(0 * I, -1.25 * I, 0 * I)) });
    out = append(out, lCyl(context, id + "belt", vector(g[0], -(w / 2 + 0.7 * I), g[2]), vector(P[0], -(w / 2 + 0.7 * I), P[2]), 0.15 * I, nm ~ " belt", "wheel"));
    return out;
}

export function cxElevator(context is Context, id is Id, s is map) returns map
{
    const joints = cxElevatorJoints(s);
    const turn = elevTurn(s);
    const pj = elevParentJoint(s);
    var links = [];
    var parts = [];
    var bodies = [];
    var n = 0;
    for (var pp in elevParts(s))
    {
        const k = pp.stage;
        const joint = k == 0 ? pj : (k == s.stages ? s.name ~ ".lift" : s.name ~ ".stage" ~ (k + 1));
        const nm = k == s.stages ? s.name ~ ".carriage" : s.name ~ ".stage" ~ (k + 1) ~ (pp.side > 0 ? "_l" : "_r");
        const bid = id + ("b" ~ n);
        fCuboid(context, bid, { "corner1" : s.base + pp.c1, "corner2" : s.base + pp.c2 });
        const q = qCreatedBy(bid, EntityType.BODY);
        opTransform(context, bid + "tilt", { "bodies" : q, "transform" : turn });
        cxLook(context, q, "Concept " ~ nm, "elevator");
        const lb = k == 0 ? s.baseLb / 2 : (k == s.stages ? s.carriageLb : s.stageLb / 2);
        const bb = elevBox(s, pp.c1, pp.c2);
        links = append(links, cxLink(nm, joint, bb[0], bb[1], lb));
        bodies = append(bodies, { "q" : q, "lb" : lb, "joint" : joint, "label" : nm });
        n += 1;
    }
    // the X60s behind the base, faces on the gearbox plate, stacked
    var motors = [];
    for (var i = 0; i < s.motors; i += 1)
    {
        const face = s.base + vector(-1.25 * inch, 0 * inch, (1.5 + 2.9 * i) * inch);
        const m = cxMotorBody(context, id + ("m" ~ i), s.kind, s.name ~ " " ~ (i + 1), face, vector(-1, 0, 0));
        opTransform(context, id + ("m" ~ i ~ "tilt"), { "bodies" : m.q, "transform" : turn });
        motors = append(motors, m);
    }
    const mb = elevBox(s, vector(-1.25 * inch - KRAKEN[s.kind].len * inch, -KRAKEN[s.kind].r * inch, (1.5 - KRAKEN[s.kind].r) * inch),
        vector(-1.25 * inch, KRAKEN[s.kind].r * inch, (1.5 + 2.9 * (s.motors - 1) + KRAKEN[s.kind].r) * inch));
    links = append(links, cxLink(s.name ~ ".motors", pj, mb[0], mb[1], s.motors * KRAKEN[s.kind].lb));
    for (var b in bodies)
    {
        const p = cxMass(context, [b.q], b.lb, b.label)[0];
        parts = append(parts, mergeMaps(p, { "joint" : b.joint, "c" : evApproximateCentroid(context, { "entities" : b.q }) }));
    }
    for (var m in motors)
        parts = append(parts, mergeMaps(m, { "joint" : pj, "c" : evApproximateCentroid(context, { "entities" : m.q }) }));
    // drawn as built: the numbers above came from
    // the envelope boxes; each is now swapped for its look (same joint, mass and centre)
    var pi = 0;
    for (var pp in elevParts(s))
    {
        // a look that fails leaves its envelope box drawn (printed), never the concept failed
        var look = [];
        try silent
        {
            look = elevLook(context, id + ("look" ~ pi), s, pp);
        }
        catch (e)
        {
            cxSay(context, "drawn look_error " ~ bodies[pi].label ~ " (its box stays)");
            opDeleteBodies(context, id + ("lookX" ~ pi), { "entities" : qCreatedBy(id + ("look" ~ pi), EntityType.BODY) });
            look = [];
        }
        if (size(look) > 0)
        {
            opDeleteBodies(context, id + ("env" ~ pi), { "entities" : parts[pi].q });
            cxMass(context, look, parts[pi].lb, bodies[pi].label);
            parts[pi].q = qUnion(look);
        }
        pi += 1;
    }
    const d = cxElevatorDrive(s);
    const ov = cxElevatorOverlap(s);
    const hold = cxElevatorHold(s);
    var lb = s.baseLb + s.carriageLb + (s.stages - 1) * s.stageLb + s.motors * KRAKEN[s.kind].lb;
    const lines = ["arch " ~ s.name ~ " kind:elevator stages:" ~ s.stages ~ " rigging:" ~ s.rigging ~ " tube_in:" ~ r4(s.tubeLen / inch)
                ~ " travel_in:" ~ r4(s.travel / inch) ~ " carriage_in:" ~ r4(s.carriageW / inch) ~ "x" ~ r4(s.carriageH / inch)
                ~ " base_in:" ~ inV(s.base) ~ " tilt_deg:" ~ r2(s.tilt / degree) ~ " chain_free_in_s:" ~ r2(d.chainFree) ~ " carriage_free_in_s:" ~ r2(d.free)
                ~ " payload_lb:" ~ r2(s.payloadLb) ~ " mass_lb:" ~ r2(lb) ~ (elevOnArm(s) ? " on_joint:" ~ s.parentJoint : ""),
            ov.line, hold.line,
            motorLine(s.name, "lift", s.kind, s.motors, s.ratio, s.pd / inch)];
    return { "name" : s.name, "joints" : joints, "links" : links, "parts" : parts, "conn" : cxElevatorConn(s), "lines" : lines,
            "owner" : qNthElement(parts[0].q, 0), "look" : [], "overlap" : ov, "hold" : hold, "drive" : d, "lb" : lb, "spec" : s };
}

// =============================================================================================
// ARM. A beam on a pivot: on the frame, on an elevator's `carriage`, or on another arm's `tip` (a
// wrist). At 0 deg it points along the robot's +x, level; its value turns it about -y (up for a forward arm)
// relative to its parent. WCP: the Rotation SS gearbox (4:1 to 24.17:1) times a chain or sector stage, a
// friction brake to hold; build guide PV1 to PV3: a hard stop on every pivot (it homes the encoder), a large
// sector or sprocket, a dead pivot shaft clamped between plates.
// Detail recipe: two plates or a 2x1 beam on a dead 1/2 in hex shaft, the SS gearbox and sector by cxMotor and
// cxBelt (or a chain), hard stops as plates with bumpers, cxFasteners; FRCShaper revolute for the pivot.
// s: name, parent (connector), parentJoint, pivot (home, robot frame), length (pivot to tip), width, depth,
//    effLen, effW, effH (end effector box, ending at the tip; 0: none), range, stops ([lo, hi] deg),
//    values (pose -> deg), kind, motors, ratio (gearbox x sector), lb (beam), effLb, tipLb (carried at the
//    tip: a wrist and what it holds), exitPoses (poses whose tip is a place), placeSpeed (m/s), pieceDeg (the held
//    piece's axis, turned from the beam about the pivot axis; undefined: along the beam and no `axis:` printed),
//    releaseGap (how far short of its target the piece may be let go, ejected along its axis: the place check takes
//    the target off the piece's path that far ahead of the tip), accel, vel (the joint's motion profile caps, deg/s^2
//    and deg/s; undefined: the pack's default), holds (what the effector holds, an array of cxHold maps; undefined:
//    one hold from pieceDeg, exitPoses and placeSpeed)
// Connectors: pivot (fixed to the parent), tip (moves: the end of the beam, z along it).
// =============================================================================================
export function cxArmSpec(name is string, parent is string, parentJoint is string, pivot is Vector) returns map
{
    // ESTIMATED until calibrated: a 20 in 2x1 beam, 4 lb; an X60 through the SS gearbox at 20:1 and a 12T:36T
    // chain stage (60:1); no effector; range -60..120 deg, the stops 5 deg outside
    return { "name" : name, "parent" : parent, "parentJoint" : parentJoint, "pivot" : pivot, "length" : 20 * inch, "width" : 1 * inch, "depth" : 2 * inch,
            "effLen" : 0 * inch, "effW" : 0 * inch, "effH" : 0 * inch, "range" : [-60, 120], "stops" : [-65, 125], "values" : { "stow" : 90 },
            "kind" : "X60", "motors" : 1, "ratio" : 60, "lb" : 4, "effLb" : 0, "tipLb" : 0, "exitPoses" : [], "placeSpeed" : 1.0, "pieceDeg" : undefined,
            "releaseGap" : 0 * inch, "accel" : undefined, "vel" : undefined, "holds" : undefined };
}

// One thing an arm's effector holds, for the capability table: piece (the pack's name; undefined: the
// game's main piece), at (where it is held, beam frame from the pivot: x along the beam, z square to it in the
// arm's plane; a tube's leading end, a ball's centre), deg (the way it leaves, turned from the beam about the pivot
// axis), len (a tube's length back from `at` against that way; undefined: the pack's, 0: a ball), ends ("front", or
// "both" when it passes through and may leave or come in by its other end), speed (m/s it leaves at, at most),
// poses (where it is held: pickups and places alike)
export function cxHold(piece, at is Vector, deg is number, len, ends is string, speed is number, poses is array) returns map
{
    return { "piece" : piece, "at" : at, "deg" : deg, "len" : len, "ends" : ends, "speed" : speed, "poses" : poses };
}

// the last arm's holds: its own, or the ones its pieceDeg makes (none without a pieceDeg and an exit pose). The piece
// leaves downward at every exit pose (cxPieceAxis), so an exit pose where the beam points up gets the piece the other
// way round: one hold per way, the other poses held as at the first exit pose
export function cxRigHolds(rig is map, s is map, poses is array) returns array
{
    if (s.holds != undefined)
        return s.holds;
    if (s.pieceDeg == undefined || size(s.exitPoses) == 0)
        return [];
    const q = s.pieceDeg * degree;
    var flip = {};
    for (var e in s.exitPoses)
        flip[e] = (cxRigPlace(rig, cxRigAt(rig, e), s.name ~ ".pivot").linear * vector(cos(q), 0, sin(q)))[2] > 1e-9;
    const first = flip[s.exitPoses[0]];
    var same = [];
    var other = [];
    for (var p in poses)
    {
        if (flip[p] == undefined || flip[p] == first)
            same = append(same, p);
        else
            other = append(other, p);
    }
    const at = vector(s.length, 0 * inch, 0 * inch);
    var out = [cxHold(undefined, at, first ? s.pieceDeg + 180 : s.pieceDeg, undefined, "front", s.placeSpeed, same)];
    if (size(other) > 0)
        out = append(out, cxHold(undefined, at, first ? s.pieceDeg : s.pieceDeg + 180, undefined, "front", s.placeSpeed, other));
    return out;
}

export function cxHoldLines(rig is map, s is map, poses is array) returns array
{
    return cxHoldLinesDrop(rig, s, poses, undefined);
}

// the same, a hold split where its poses' drop tolerances differ (drop: pose -> deg, d.dropTol): a pose with one
// prints `tilt_max_deg`, the most its piece may arrive tilted off the target and still settle (ESTIMATED)
export function cxHoldLinesDrop(rig is map, s is map, poses is array, drop) returns array
{
    var holds = [];
    for (var h0 in cxRigHolds(rig, s, poses))
    {
        var groups = {};
        var order = [];
        for (var p in h0.poses)
        {
            const k = (drop == undefined || drop[p] == undefined) ? "none" : toString(drop[p]);
            if (groups[k] == undefined)
            {
                groups[k] = [];
                order = append(order, k);
            }
            groups[k] = append(groups[k], p);
        }
        for (var k in order)
        {
            var h = h0;
            h.poses = groups[k];
            h.tilt = k == "none" ? undefined : drop[groups[k][0]];
            holds = append(holds, h);
        }
    }
    var out = [];
    for (var h in holds)
    {
        const q = h.deg * degree;
        var g = cxHoldOn(s.name ~ ".pivot", h.piece, s.pivot + h.at, vector(cos(q), 0, sin(q)), h.len, h.ends, h.speed, h.poses);
        g.tilt = h.tilt;
        out = append(out, cxHoldLine(s.name, g));
    }
    return out;
}

export function cxHoldOn(joint is string, piece, at is Vector, dir is Vector, len, ends is string, speed is number, poses is array) returns map
{
    return { "joint" : joint, "piece" : piece, "at" : at, "dir" : dir, "len" : len, "ends" : ends, "speed" : speed, "poses" : poses };
}

// one `hold` line (the capability table's): h from cxHoldOn, plus optional tilt (deg) and kind ("shot" | "place")
export function cxHoldLine(arch is string, h is map) returns string
{
    var l = "hold arch:" ~ arch ~ " joint:" ~ h.joint ~ (h.piece == undefined ? "" : " piece:" ~ h.piece)
        ~ " at_in:" ~ inV(h.at) ~ " dir:" ~ dV(normalize(h.dir));
    if (h.len != undefined)
        l ~= " length_in:" ~ r4(h.len / inch);
    l ~= " ends:" ~ h.ends ~ " speed:" ~ r4(h.speed) ~ " poses:";
    for (var i = 0; i < size(h.poses); i += 1)
        l ~= (i > 0 ? "," : "") ~ h.poses[i];
    if (h.tilt != undefined)
        l ~= " tilt_max_deg:" ~ r2(h.tilt);
    if (h.kind != undefined)
        l ~= " kind:" ~ h.kind;
    return l;
}

// faster than this (m/s) an exit shoots (`kind:shot`, judged by its arcs); slower, it places. ESTIMATED: a claw lets
// go at about 1 m/s, the slowest flywheel shot is several
const EXIT_SHOT_MS = 2.5;

// A release point on any joint's link (pieces plan step 1): a piece leaves at `at` along `dir` (home, robot frame, on
// the link `joint` moves) at up to `speed` m/s. `lanes` exits side by side, `pitch` (length) apart, across the robot.
// `poses`: where it releases. `aim`: undefined, or { joint, values } a joint swept through those values inside each
// pose (a hood, a roller box's angle): one setting per value, `<name>_<pose>@<v>`, never a pose of its own (no sweeps
// run between them). Settings are not checked against the limits yet: the poses' sweeps are.
export function cxExit(name is string, joint is string, at is Vector, dir is Vector, speed is number, lanes is number, pitch, poses is array, aim) returns map
{
    return { "name" : name, "joint" : joint, "at" : at, "dir" : dir, "speed" : speed, "lanes" : lanes,
            "pitch" : pitch == undefined ? 0 * inch : pitch, "poses" : poses, "aim" : aim };
}

// an exit's settings: [{ setting, pose, ps (a point per lane), d (unit way out) }], home robot frame
export function cxExitSettings(rig is map, e is map) returns array
{
    var out = [];
    for (var pose in e.poses)
    {
        const base = cxRigAt(rig, pose);
        const vals = e.aim == undefined ? [undefined] : e.aim.values;
        for (var a in vals)
        {
            var v = base;
            var setting = e.name ~ "_" ~ pose;
            if (a != undefined)
            {
                var dr = base;
                dr[e.aim.joint] = a;
                v = cxRigValues(rig, dr);
                setting ~= "@" ~ r2(a);
            }
            const Tp = placeOn(rig, v, e.joint);
            const p = Tp * e.at;
            const d = normalize(Tp.linear * e.dir);
            // lanes across the link: its y (the robot's, turned with the link: a turret turns its lanes) made square to
            // the way out (y itself for a shot along x)
            const ly = Tp.linear * vector(0, 1, 0);
            var side = ly - dot(ly, d) * d;
            side = norm(side) < 1e-6 ? vector(1, 0, 0) : normalize(side);
            var ps = [];
            for (var k = 0; k < e.lanes; k += 1)
                ps = append(ps, p + side * (e.pitch * (k - (e.lanes - 1) / 2)));
            out = append(out, { "setting" : setting, "pose" : pose, "ps" : ps, "d" : d });
        }
    }
    return out;
}

// an exit's home-frame lines: the marker `verdict` keys on and its hold for the capability table
export function cxExitLines(e is map) returns array
{
    const kind = e.speed > EXIT_SHOT_MS ? "shot" : "place";
    var h = cxHoldOn(e.joint, undefined, e.at, e.dir, 0 * inch, "front", e.speed, e.poses);
    h.kind = kind;
    return ["arch exit name:" ~ e.name ~ " joint:" ~ e.joint ~ " lanes:" ~ e.lanes ~ " aim:" ~ (e.aim == undefined ? "none" : e.aim.joint),
            cxHoldLine(e.name, h)];
}

export function cxArmJoint(s is map) returns map
{
    var j = cxJoint(s.name, "pivot", "revolute", s.parent, s.parentJoint, vector(0, -1, 0), s.pivot, s.range, s.stops, s.values);
    j.accel = s.accel;
    j.vel = s.vel;
    return j;
}

export function cxArmLinks(s is map) returns array
{
    const P = s.pivot;
    const j = s.name ~ ".pivot";
    var out = [cxLink(s.name ~ ".beam", j, P + vector(-1 * inch, -s.width / 2, -s.depth / 2), P + vector(s.length, s.width / 2, s.depth / 2), s.lb)];
    if (s.effLen > 0 * inch)
        out = append(out, cxLink(s.name ~ ".effector", j, P + vector(s.length - s.effLen, -s.effW / 2, -s.effH / 2), P + vector(s.length, s.effW / 2, s.effH / 2), s.effLb));
    return out;
}

// the arm's connectors at home
export function cxArmConn(s is map) returns map
{
    return { "pivot" : conn(s.pivot, vector(1, 0, 0), vector(0, -1, 0)), "tip" : conn(s.pivot + vector(s.length, 0 * inch, 0 * inch), vector(0, 0, 1), vector(1, 0, 0)) };
}

// gravity about the pivot (N*m) when the beam's horizontal share is `h` (1: level)
function armGravity(s is map, h is number) returns number
{
    const L = s.length / meter;
    const e = (s.length - s.effLen / 2) / meter;
    return G_SI * LB_KG * (s.lb * L / 2 + s.effLb * e + s.tipLb * L) * h;
}

function armInertia(s is map) returns number
{
    const L = s.length / meter;
    const e = (s.length - s.effLen / 2) / meter;
    return LB_KG * (s.lb * L * L / 3 + s.effLb * e * e + s.tipLb * L * L);
}

// the beam's horizontal share at these values (its direction in the robot frame)
function armLevel(rig is map, s is map, vals is map) returns number
{
    const d = cxRigPlace(rig, vals, s.name ~ ".pivot").linear * vector(1, 0, 0);
    return sqrt(d[0] * d[0] + d[1] * d[1]);
}

// does a link ride on this arm through a sliding joint (a telescope's stages, its carriage, what hangs on it)?
// Those move out and in along the arm, so they count where they are; a wrist straight on the arm's tip stays
// the arm's own `tipLb`, as before
function slidesOnArm(rig is map, armJoint is string, linkJoint is string) returns boolean
{
    var n = linkJoint;
    var slid = false;
    while (n != "robot" && n != armJoint)
    {
        if (rig.j[n].kind == "prismatic")
            slid = true;
        n = rig.j[n].parentJoint;
    }
    return n == armJoint && slid;
}

// does a link count in the arm's carried load: through a slide (above), or fixed on the arm's own joint but not one
// of the arm's own parts (a telescope's base rails and lift motors: found left out in a dry run)
function ridesOnArm(rig is map, s is map, l is map) returns boolean
{
    const armJoint = s.name ~ ".pivot";
    return slidesOnArm(rig, armJoint, l.joint) || (l.joint == armJoint && !match(l.name, s.name ~ "\\..*").hasMatch);
}

// gravity about the pivot (N*m, its sign along the pivot's axis) and the inertia (kg m^2) of the links riding on
// the arm (ridesOnArm), at these values
function armCarried(rig is map, s is map, vals is map, links is array) returns map
{
    const P = cxRigPlace(rig, vals, s.name ~ ".pivot");
    const o = P * s.pivot;
    const ax = normalize(P.linear * vector(0, -1, 0));
    var tq = 0;
    var J = 0;
    for (var l in links)
        if (l.lb > 0 && ridesOnArm(rig, s, l))
        {
            const r = (cxRigPlace(rig, vals, l.joint) * ((l.c1 + l.c2) / 2) - o) / meter;
            tq += dot(cross(r, vector(0, 0, -G_SI * LB_KG * l.lb)), ax);
            const rp = r - dot(r, ax) * ax;
            J += LB_KG * l.lb * dot(rp, rp);
        }
    return { "tq" : tq, "J" : J };
}

// the arm's own gravity (beam, effector, tipLb) with its sign along the pivot's axis, at these values
function armOwn(rig is map, s is map, vals is map) returns number
{
    const T = cxRigPlace(rig, vals, s.name ~ ".pivot");
    const d = T.linear * vector(1, 0, 0);
    const sg = dot(cross(d, vector(0, 0, -1)), normalize(T.linear * vector(0, -1, 0)));
    return (sg < 0 ? -1 : 1) * armGravity(s, sqrt(d[0] * d[0] + d[1] * d[1]));
}

// gravity at the worst place a list of sweeps takes the beam, against the motors at the stator limit
export function cxArmTorque(rig is map, s is map, sweeps is array) returns map
{
    return cxArmTorqueCarrying(rig, s, sweeps, []);
}

// the same, counting the links that ride on the arm through a slide (a telescope) where they are
export function cxArmTorqueCarrying(rig is map, s is map, sweeps is array, links is array) returns map
{
    var h = 0;
    var at = 0;
    var tq = 0;
    for (var sw in sweeps)
        for (var vals in sw)
        {
            const tt = abs(armOwn(rig, s, vals) + armCarried(rig, s, vals, links).tq);
            if (tt > tq + 1e-12 || (tq == 0 && armLevel(rig, s, vals) > h))
            {
                tq = tt;
                h = armLevel(rig, s, vals);
                at = vals[s.name ~ ".pivot"];
            }
        }
    const hold = s.motors * motorCap(s.kind) * s.ratio;
    const margin = tq > 0 ? hold / tq : inf;
    const ok = margin >= MARGIN_MIN;
    return { "ok" : ok, "torque" : tq, "hold" : hold, "margin" : margin, "line" : "check " ~ s.name ~ " torque gravity_nm:" ~ r2(tq) ~ " at_deg:" ~ r2(at)
                ~ " level_share:" ~ r4(h) ~ " hold_nm:" ~ r2(hold) ~ " margin:" ~ r2(margin)
                ~ (ok ? " OK" : " WARNING under " ~ MARGIN_MIN ~ "x gravity at " ~ STATOR_A ~ " A stator (ESTIMATED margin)") };
}

// the time to turn from one angle to another: the worse end's gravity against the whole move (ESTIMATED), with
// the links riding on it through a slide where they are at the worse end (more gravity, more inertia: a
// telescope extended)
export function cxArmTimeCarrying(rig is map, s is map, va is map, vb is map, links is array) returns map
{
    const n = s.name ~ ".pivot";
    const ca = armCarried(rig, s, va, links);
    const cb = armCarried(rig, s, vb, links);
    const load = max(abs(armOwn(rig, s, va) + ca.tq), abs(armOwn(rig, s, vb) + cb.tq));
    return cxMoveTime(abs(vb[n] - va[n]) * PI / 180, armInertia(s) + max(ca.J, cb.J), s.motors * KRAKEN[s.kind].stall_nm * s.ratio,
        s.motors * motorCap(s.kind) * s.ratio, motorFree(s.kind) / s.ratio, load);
}

// the pose's angle against the range and the stops
export function cxArmAngle(s is map, pose is string) returns map
{
    const a = s.values[pose] == undefined ? 0 : s.values[pose];
    const inRange = a >= s.range[0] - 1e-6 && a <= s.range[1] + 1e-6;
    const inStops = a >= s.stops[0] - 1e-6 && a <= s.stops[1] + 1e-6;
    return { "ok" : inRange, "line" : "check " ~ s.name ~ " pose:" ~ pose ~ " angle_deg:" ~ r2(a) ~ " range:" ~ rng(s.range) ~ " stops:" ~ rng(s.stops)
                ~ (inRange ? " OK" : (inStops ? " WARNING outside the range" : " WARNING past the hard stops")) };
}

// Builds the arm at home: the beam (and effector) and its motor at the pivot
export function cxArm(context is Context, id is Id, s is map) returns map
{
    const kindLook = s.parentJoint == "robot" || match(s.parent, ".*carriage").hasMatch ? "arm" : "wrist";
    const joint = s.name ~ ".pivot";
    const links = cxArmLinks(s);
    var parts = [];
    var owner = undefined;
    var n = 0;
    for (var l in links)
    {
        const bid = id + ("b" ~ n);
        fCuboid(context, bid, { "corner1" : l.c1, "corner2" : l.c2 });
        const q = qCreatedBy(bid, EntityType.BODY);
        cxLook(context, q, "Concept " ~ l.name, kindLook);
        const p = cxMass(context, [q], l.lb, l.name)[0];
        const c = evApproximateCentroid(context, { "entities" : q });
        // drawn as built: the envelope box swapped for its look, same joint, mass and centre
        // (the envelope pinned to its body first: qCreatedBy(bid) would also take the look, made under bid)
        const env = qUnion(evaluateQuery(context, q));
        // a look that fails leaves its envelope box drawn (printed), never the concept failed
        var look = [];
        try silent
        {
            look = armLook(context, bid + "look", s, l, kindLook);
        }
        catch (e)
        {
            cxSay(context, "drawn look_error " ~ l.name ~ " (its box stays)");
            opDeleteBodies(context, bid + "lookX", { "entities" : qCreatedBy(bid + "look", EntityType.BODY) });
            look = [];
        }
        if (size(look) > 0)
        {
            opDeleteBodies(context, bid + "env", { "entities" : env });
            cxMass(context, look, l.lb, l.name);
            parts = append(parts, mergeMaps(p, { "q" : qUnion(look), "joint" : joint, "c" : c }));
        }
        else
            parts = append(parts, mergeMaps(p, { "q" : env, "joint" : joint, "c" : c }));
        if (owner == undefined)
            owner = size(look) > 0 ? look[0] : env;
        n += 1;
    }
    // the motor beside the pivot on the parent's side (fixed with the parent), axis along the pivot
    const face = s.pivot + vector(-2 * inch, -s.width / 2 - 0.25 * inch, -2 * inch);
    const m = cxMotorBody(context, id + "m", s.kind, s.name ~ " pivot", face, vector(0, -1, 0));
    const mr = KRAKEN[s.kind].r * inch;
    const ml = cxLink(s.name ~ ".motor", s.parentJoint, face + vector(-mr, -KRAKEN[s.kind].len * inch, -mr), face + vector(mr, 0 * inch, mr), KRAKEN[s.kind].lb);
    parts = append(parts, mergeMaps(m, { "joint" : s.parentJoint, "c" : evApproximateCentroid(context, { "entities" : m.q }) }));
    // drawn: the motor on a gearbox at the pivot, a dead shaft through a bracket on the parent, a belt to the arm's
    // sprocket (all with the motor's part: they stay with the parent)
    try silent
    {
        const mount = armMountLook(context, id + "mount", s, m.q);
        parts[size(parts) - 1].q = qUnion(append(mount, m.q));
    }
    catch (e)
    {
        cxSay(context, "drawn look_error " ~ s.name ~ " pivot mount (left out)");
        opDeleteBodies(context, id + "mountX", { "entities" : qCreatedBy(id + "mount", EntityType.BODY) });
    }
    const lines = ["arch " ~ s.name ~ " kind:arm parent:" ~ s.parent ~ " pivot_in:" ~ inV(s.pivot) ~ " length_in:" ~ r4(s.length / inch)
                ~ " effector_in:" ~ r4(s.effLen / inch) ~ "x" ~ r4(s.effW / inch) ~ "x" ~ r4(s.effH / inch) ~ " range:" ~ rng(s.range) ~ " stops:" ~ rng(s.stops)
                ~ " free_deg_s:" ~ r2(KRAKEN[s.kind].free_rpm / s.ratio * 6) ~ " mass_lb:" ~ r2(s.lb + s.effLb + s.motors * KRAKEN[s.kind].lb),
            motorLine(s.name, "pivot", s.kind, s.motors, s.ratio, 0)];
    return { "name" : s.name, "joints" : [cxArmJoint(s)], "links" : links, "motorLink" : ml, "parts" : parts, "conn" : cxArmConn(s), "lines" : lines,
            "owner" : owner, "look" : [], "motorJoint" : s.parentJoint, "spec" : s, "lb" : s.lb + s.effLb + s.motors * KRAKEN[s.kind].lb };
}

// ESTIMATED: how far a held piece's axis may be off a peg's slope and still go on. The peg's tip need only enter
// the bore; then gravity lines the piece up. A piece's slack on its peg (11.2 deg for CORAL) is how far it leans
// once seated, not the angle it must arrive at. `fly` holds the same limit (PEG_TILT_MAX_DEG).
export const PIECE_DEG_TOL = 25;

// a piece let go `gap` short of its target: it travels on from the tip along `dir` (its exit direction) up
// to `gap`; {along: how far it travels before it is nearest the target, off: how far from the target it passes}.
// gap 0: the tip itself
export function cxReleaseOff(tip is Vector, dir is Vector, target is Vector, gap is ValueWithUnits) returns map
{
    const along = clamp(dot(target - tip, dir) / inch, 0, gap / inch) * inch;
    return { "along" : along, "off" : norm(tip + along * dir - target) };
}

export function cxPieceAngleOk(below is number, want is number, tol is number) returns boolean
{
    return abs(below - want) <= tol;
}

// =============================================================================================
// A RIG ROBOT: the frame, an elevator (or none) and a chain of arms (an arm, then a wrist on its
// tip...), with a list of poses. Every check at every pose and swept between every two poses; the CX joint /
// CX link lines; the tip of the last arm at its exit poses as `CX exit` lines. Built at home, then moved to
// the shown pose and the stand.
// d: length, width, poses (names), shown, elevator (spec or undefined), arms (specs, chain order; an elevator
//    spec among them is a telescope on the arm before it),
//    heightMax (undefined: none), extMax, startMax (checked at startPose: undefined, "stow" or the first pose),
//    bumperGap (the least clearance a pose may leave to the bumpers, a warning under it; undefined: 0), targets (pose -> Vector, robot frame: where the tip
//    should be, a warning past `targetTol`), targetTol, targetDeg (pose -> deg below level the held piece's axis
//    should be at, e.g. a peg's slope), targetDegTol (deg, ESTIMATED: PIECE_DEG_TOL), alliance
// =============================================================================================
export function cxRigLookLine(alliance is string) returns string
{
    return "look frame:" ~ LOOK.frame.name ~ " wheels:" ~ LOOK.wheel.name ~ " bumpers:" ~ LOOK["bumper_" ~ alliance].name
        ~ " battery:" ~ LOOK.battery.name ~ " electronics:" ~ LOOK.electronics.name ~ " elevator:" ~ LOOK.elevator.name
        ~ " arm:" ~ LOOK.arm.name ~ " wrist:" ~ LOOK.wrist.name ~ " motors:" ~ LOOK.motor.name;
}

function partAt(rig is map, vals is map, p is map) returns Vector
{
    return cxRigPlace(rig, vals, p.joint) * p.c;
}

// the held piece's axis (a unit vector, robot frame) at an arm's placement Tp: turned `pieceDeg` from the beam about
// the pivot axis, pointing downward (a placed piece is let go down onto its peg; level: the way the beam points)
export function cxPieceAxis(Tp is Transform, pieceDeg is number) returns Vector
{
    const q = pieceDeg * degree;
    const a = Tp.linear * vector(cos(q), 0, sin(q));
    return a[2] > 1e-9 ? -a : a;
}

// ---- drawn only: what a student sees in Onshape, no number reads it -----------------
// The held piece at the shown pose (the last arm's holds, in the pack's colour: d.drawn.pieces); with shown "all" the
// moving links at every other pose as see-through copies, one tint per pose (POSE_TINTS), and their pieces; the
// targets and pickups each drawn pose reaches (d.drawn.poses, robot frame, from `python -m cortex.concept drawn`),
// light and see-through. Every body here carries no mass.
function drawnLook(context is Context, q is Query, n is string, rgb is array, a is number)
{
    cxName(context, q, n);
    setProperty(context, { "entities" : q, "propertyType" : PropertyType.APPEARANCE, "value" : color(rgb[0], rgb[1], rgb[2], a) });
    setProperty(context, { "entities" : q, "propertyType" : PropertyType.MATERIAL, "value" : material("Drawn only (no mass)", 1e-6 * kilogram / meter ^ 3) });
}

// a ball: a half disc revolved about the vertical through its centre (fSphere threw "Execution error" here)
function lBall(context is Context, id is Id, c is Vector, r is ValueWithUnits) returns Query
{
    const sk = newSketchOnPlane(context, id + "sk", { "sketchPlane" : plane(c, vector(0, 1, 0), vector(1, 0, 0)) });
    skArc(sk, "a", { "start" : vector(0 * inch, -r), "mid" : vector(r, 0 * inch), "end" : vector(0 * inch, r) });
    skLineSegment(sk, "l", { "start" : vector(0 * inch, r), "end" : vector(0 * inch, -r) });
    skSolve(sk);
    opRevolve(context, id + "rev", { "entities" : qSketchRegion(id + "sk"), "axis" : line(c, vector(0, 0, 1)), "angleForward" : 360 * degree });
    opDeleteBodies(context, id + "del", { "entities" : qCreatedBy(id + "sk", EntityType.BODY) });
    return qCreatedBy(id + "rev", EntityType.BODY);
}

// one held piece at home (the last arm's frame at its home placement): a tube back from its leading end, or a ball
function drawPiece(context is Context, id is Id, s is map, h is map, piece is map) returns Query
{
    const at = s.pivot + h.at;
    const q = h.deg * degree;
    const dir = vector(cos(q), 0, sin(q));
    const len = h.len != undefined ? h.len : (piece.len == undefined ? 0 * inch : piece.len);
    if (len > 0.01 * inch)
    {
        fCylinder(context, id + "o", { "bottomCenter" : at - dir * len, "topCenter" : at, "radius" : piece.r });
        fCylinder(context, id + "i", { "bottomCenter" : at - dir * (len + 0.1 * inch), "topCenter" : at + dir * 0.1 * inch, "radius" : piece.r * 0.89 });
        opBoolean(context, id + "cut", { "tools" : qCreatedBy(id + "i", EntityType.BODY), "targets" : qCreatedBy(id + "o", EntityType.BODY),
                    "operationType" : BooleanOperationType.SUBTRACTION });
        return qCreatedBy(id + "o", EntityType.BODY);
    }
    return lBall(context, id + "o", at, piece.r);
}

// one target or pickup (robot frame): a peg as its axis, an opening as a 1 in plate on its outline, a point as a ball
function drawShape(context is Context, id is Id, sh is map) returns Query
{
    if (sh.kind == "peg")
    {
        fCylinder(context, id, { "bottomCenter" : sh.b, "topCenter" : sh.a, "radius" : sh.r * inch });
        return qCreatedBy(id, EntityType.BODY);
    }
    if (sh.kind == "point")
    {
        return lBall(context, id, sh.p, sh.r * inch);
    }
    var o = vector(0, 0, 0) * inch;
    for (var p in sh.pts)
        o += p / size(sh.pts);
    const n = normalize(sh.n);
    const x = abs(n[2]) < 0.9 ? normalize(cross(vector(0, 0, 1), n)) : normalize(cross(vector(1, 0, 0), n));
    const y = cross(n, x);
    var uv = [];
    for (var p in sh.pts)
    {
        const u = vector(dot(p - o, x), dot(p - o, y));
        if (size(uv) == 0 || norm(u - uv[size(uv) - 1]) > 0.05 * inch)
            uv = append(uv, u);
    }
    if (size(uv) > 2 && norm(uv[0] - uv[size(uv) - 1]) < 0.05 * inch)
        uv = resize(uv, size(uv) - 1);
    const sk = newSketchOnPlane(context, id + "sk", { "sketchPlane" : plane(o, n, x) });
    for (var i = 0; i < size(uv); i += 1)
        skLineSegment(sk, "l" ~ i, { "start" : uv[i], "end" : uv[(i + 1) % size(uv)] });
    skSolve(sk);
    opExtrude(context, id + "x", { "entities" : qSketchRegion(id + "sk", true), "direction" : n, "endBound" : BoundingType.BLIND, "endDepth" : 1 * inch });
    opDeleteBodies(context, id + "del", { "entities" : qCreatedBy(id + "sk", EntityType.BODY) });
    return qCreatedBy(id + "x", EntityType.BODY);
}

// the drawn bodies, robot frame (the caller moves them to the stand with the robot)
export function cxDrawExtras(context is Context, id is Id, rig is map, s is map, parts is array, d is map, shownPose is string, all is boolean) returns array
{
    var out = [];
    const drawn = d.drawn == undefined ? { "pieces" : {}, "poses" : {} } : d.drawn;
    const holds = cxRigHolds(rig, s, d.poses);
    const shown = cxRigAt(rig, shownPose);
    var k = 0;
    for (var i = 0; i < size(d.poses); i += 1)
    {
        const pose = d.poses[i];
        if (!all && pose != shownPose)
            continue;
        const ghost = pose != shownPose;
        // "All" draws the scoring poses only (the last arm's exit poses): every pose was a tangle
        if (ghost && !isIn(pose, s.exitPoses))
            continue;
        const tint = POSE_TINTS[(i - 1 + size(POSE_TINTS)) % size(POSE_TINTS)];
        const v = cxRigAt(rig, pose);
        // the moving links, copied from the shown pose to this one, a joint at a time
        if (ghost)
        {
            // each moving part's largest body only (its tube or plate): the small ones' edges made "All" a tangle
            var byJoint = {};
            for (var p in parts)
                if (p.joint != "robot")
                {
                    var big = undefined;
                    var vol = 0 * meter ^ 3;
                    for (var b in evaluateQuery(context, p.q))
                    {
                        const v = evVolume(context, { "entities" : b });
                        if (v > vol)
                        {
                            vol = v;
                            big = b;
                        }
                    }
                    if (big != undefined)
                        byJoint[p.joint] = append(byJoint[p.joint] == undefined ? [] : byJoint[p.joint], big);
                }
            var copies = [];
            for (var jn in keys(byJoint))
            {
                const gid = id + ("ghost" ~ k);
                k += 1;
                const M = cxRigPlace(rig, v, jn) * inverse(cxRigPlace(rig, shown, jn));
                opPattern(context, gid, { "entities" : qUnion(byJoint[jn]), "transforms" : [M], "instanceNames" : ["1"] });
                copies = append(copies, qCreatedBy(gid, EntityType.BODY));
            }
            if (size(copies) > 0)
            {
                drawnLook(context, qUnion(copies), "pose " ~ pose ~ " (see-through)", tint, GHOST_A);
                out = concatenateArrays([out, copies]);
            }
        }
        // the piece held at this pose
        for (var h in holds)
        {
            const name = h.piece == undefined ? drawn.main : h.piece;
            const piece = name == undefined ? undefined : drawn.pieces[name];
            if (piece == undefined || !isIn(pose, h.poses))
                continue;
            const pid = id + ("piece" ~ k);
            k += 1;
            const q = drawPiece(context, pid, s, h, piece);
            opTransform(context, pid + "at", { "bodies" : q, "transform" : cxRigPlace(rig, v, s.name ~ ".pivot") });
            drawnLook(context, q, name ~ " held (" ~ pose ~ ")", piece.rgb, ghost ? 0.45 : 1);
            out = append(out, q);
        }
        // what this pose reaches
        const shapes = drawn.poses[pose];
        if (shapes != undefined)
            for (var sh in shapes)
            {
                const tid = id + ("target" ~ k);
                k += 1;
                try silent
                {
                    const q = drawShape(context, tid, sh);
                    drawnLook(context, q, "target " ~ pose ~ " (" ~ sh.kind ~ ")", ghost ? tint : LOOK.target.rgb, LOOK.target.a);
                    out = append(out, q);
                }
            }
    }
    return out;
}

// a polygon's area (shoelace), [[x, y], ...] in any one unit, that unit squared
function polyArea(pts is array) returns number
{
    var a = 0;
    for (var i = 0; i < size(pts); i += 1)
    {
        const q = pts[(i + 1) % size(pts)];
        a += pts[i][0] * q[1] - q[0] * pts[i][1];
    }
    return abs(a) / 2;
}

// A plate's corners at home, robot frame: its outline ([[x, y], ...] inches in its plane) from `origin` along `xDir`
// and normal x xDir, both faces (the plate is `thick` in along `normal`)
function plateCorners(pl is map) returns array
{
    const yDir = cross(pl.normal, pl.xDir);
    var out = [];
    for (var v in pl.outline)
        for (var t in [0, pl.thick])
            out = append(out, pl.origin + (pl.xDir * v[0] + yDir * v[1] + pl.normal * t) * inch);
    return out;
}

// A roller stack: two side plates, square to `side` (the axles' direction, unit), `width` in apart (inner faces)
// about `origin`, and a roller per [x, z, dia] (inches along `fwd` and `up`, unit, in the side plates' plane) between
// them. The side plates are the rollers' box with `margin` in round it, so the stack reads as one connected part.
// Returns { plates, rollers } for d.plates and d.rollers.
export function cxRollerStack(name is string, joint is string, origin is Vector, fwd is Vector, up is Vector, width is number,
    rollers is array, margin is number, thick is number, material is string) returns map
{
    var lo = [inf, inf];
    var hi = [-inf, -inf];
    for (var r in rollers)
    {
        lo = [min(lo[0], r[0] - r[2] / 2), min(lo[1], r[1] - r[2] / 2)];
        hi = [max(hi[0], r[0] + r[2] / 2), max(hi[1], r[1] + r[2] / 2)];
    }
    const outline = [[lo[0] - margin, lo[1] - margin], [hi[0] + margin, lo[1] - margin], [hi[0] + margin, hi[1] + margin],
            [lo[0] - margin, hi[1] + margin]];
    const side = cross(up, fwd);                  // left, for fwd x up z
    var plates = [];
    for (var k in [-1, 1])
        plates = append(plates, { "name" : name ~ (k < 0 ? "_right" : "_left"), "joint" : joint,
                    "origin" : origin + side * (k * width / 2 + (k < 0 ? -thick : 0)) * inch, "xDir" : fwd, "normal" : side,
                    "outline" : outline, "thick" : thick, "material" : material });
    var rs = [];
    for (var i = 0; i < size(rollers); i += 1)
    {
        const c = origin + (fwd * rollers[i][0] + up * rollers[i][1]) * inch;
        rs = append(rs, { "name" : name ~ "_roller" ~ (i + 1), "joint" : joint, "a" : c - side * width / 2 * inch,
                    "b" : c + side * width / 2 * inch, "dia" : rollers[i][2], "lb" : undefined });
    }
    return { "plates" : plates, "rollers" : rs };
}

// =============================================================================================
// SHOOTER RECIPES (pieces plan step 3): a shooter put together from rig pieces, not a block. Each returns
// { name, joints, links, rollers, plates, exits, entry, lines } for d.recipes (cxRigRecipes adds them to d.joints,
// d.extras, d.rollers, d.plates and d.exits; `entry` is where the piece comes in, for d.hopper.meet or a d.handoffs).
// Both take the template's shooter spec (cxShooterSpec or cxShooterKeys: axle, wheelR, piece, thick, lanes, reach,
// hood, hoodMin, hoodMax, hoodStep, motors, reduction, lb, deck) and print the template's exits for the same keys:
// one setting per hood value (cxHoodSettings), `<name>_<pose>@<deg>` at each of `poses`, aimed by a real joint. The
// hood values are aim values, never poses: no sweeps run between them (the rebuild stays as fast).
// - cxHoodShooter: a flywheel roller on `parentJoint` ("robot", a carriage, a turret: fixed or on a joint), a hood
//   plate on "<name>.hood", a revolute joint about the axle (deg above level, + lifts the shot); the exit 3 in out
//   along the hood and 0.4 piece + wheelR - 2 in above it; the entry behind and below the wheel (fixed with it).
// - cxRollerBox: a top and a bottom roller (cxRollerStack) on "<name>.pivot", a revolute joint at the axle (the box's
//   angle above level; past 90 deg it shoots out the back); the exit reach + 3 in out along the box; the entry at the
//   pivot, moving along the shot (it turns with the box).
// - A turret is cxTurretOn (a joint about z with aim "yaw") under either: the shooter's parentJoint is the turret's
//   joint. The rig prints the template's `arch turret` line for it, which the reach search reads.
// `values`: pose -> deg of the aim joint (cxHoodValues gives the template's: the score hood, stowed at the lowest top).
// Mass: the template's estimate (ss.lb, or 5 + 2 a lane for rollers) with its X60s as their own links. ESTIMATED.
// =============================================================================================
// a motor as a box link (d.extras): its face at `face`, its body along `axis` (one of the axes), on `joint`
function recipeMotor(name is string, joint is string, face is Vector, axis is Vector, kind is string) returns map
{
    const r = KRAKEN[kind].r * inch;
    const back = face + axis * KRAKEN[kind].len * inch;
    var c1 = [];
    var c2 = [];
    for (var i = 0; i < 3; i += 1)
    {
        const pad = abs(axis[i]) > 0.5 ? 0 * inch : r;
        c1 = append(c1, min(face[i], back[i]) - pad);
        c2 = append(c2, max(face[i], back[i]) + pad);
    }
    return { "name" : name, "joint" : joint, "c1" : vector(c1), "c2" : vector(c2), "lb" : KRAKEN[kind].lb };
}

// the hood settings as aim values (plain degrees)
function hoodAim(ss is map) returns array
{
    var out = [];
    for (var a in cxHoodSettings(ss))
        out = append(out, a / degree);
    return out;
}

// the template's hood per pose: the score hood (ss.hood), and at "stow" the setting with the lowest top (cxShooterAtPose)
export function cxHoodValues(ss is map, poses is array) returns map
{
    var low = ss.hood;
    for (var a in cxHoodSettings(ss))
        if (hoodTop(ss, a) < hoodTop(ss, low))
            low = a;
    var v = {};
    for (var p in poses)
        v[p] = (p == "stow" ? low : ss.hood) / degree;
    return v;
}

// a turret: a revolute joint about z at `axis` (its x, y; z the deck it turns on) on `parentJoint`, `travel` [lo, hi]
// deg, a value per pose (deg, 0 along the robot's +x); hard stops 5 deg outside the travel
export function cxTurretOn(name is string, parentJoint is string, axis is Vector, travel is array, values is map) returns map
{
    var j = cxJoint(name, "turret", "revolute", parentJoint == "robot" ? "frame.mount" : parentJoint, parentJoint, vector(0, 0, 1), axis,
        travel, [travel[0] - 5, travel[1] + 5], values);
    j.aim = "yaw";
    return j;
}

export function cxHoodShooter(name is string, parentJoint is string, ss is map, values is map, speed is number, poses is array) returns map
{
    const A = ss.axle;
    const R = ss.wheelR;
    const across = ss.lanes * ss.piece;
    const settings = hoodAim(ss);
    var lo = inf;
    var hi = -inf;
    for (var a in settings)
    {
        lo = min(lo, a);
        hi = max(hi, a);
    }
    const hoodJ = cxJoint(name, "hood", "revolute", name ~ ".wheel", parentJoint, vector(0, -1, 0), A, [lo, hi], [lo - 2, hi + 2], values);
    // the side plates (fixed with the wheel), the template's: from the deck (on the robot) or a piece under the wheel,
    // to 1 in over it; from a piece behind the wheel to 2 in ahead of it; just outside the lanes
    const base = parentJoint == "robot" ? ss.deck : A[2] - R - ss.piece;
    const x0 = (A[0] - R - ss.piece - 0.5 * inch) / inch;
    const x1 = (A[0] + R + 2 * inch) / inch;
    const z0 = base / inch;
    const z1 = (A[2] + R + inch) / inch;
    const sideOutline = [[x0, z0], [x1, z0], [x1, z1], [x0, z1]];
    var motors = [];
    for (var i = 0; i < ss.motors; i += 1)
    {
        const y = (i - (ss.motors - 1) / 2) * across / max(ss.motors, 1);
        const ax = y < 0 * inch ? vector(0, -1, 0) : vector(0, 1, 0);
        motors = append(motors, recipeMotor(name ~ "_motor" ~ (i + 1), parentJoint, A + vector(R + 1.5 * inch, y, -(R + 1.5 * inch)), ax, "X60"));
    }
    const rest = ss.lb - ss.motors * KRAKEN.X60.lb;
    // plates in the x-z plane: normal -y puts the outline's second number up; thickness 1/4 in toward -y
    const plates = [{ "name" : name ~ "_side_left", "joint" : parentJoint, "origin" : vector(0 * inch, across / 2 + 0.25 * inch, 0 * inch),
                "xDir" : vector(1, 0, 0), "normal" : vector(0, -1, 0), "outline" : sideOutline, "thick" : 0.25, "material" : "aluminum", "lb" : 0.2 * rest },
            { "name" : name ~ "_side_right", "joint" : parentJoint, "origin" : vector(0 * inch, -across / 2, 0 * inch),
                "xDir" : vector(1, 0, 0), "normal" : vector(0, -1, 0), "outline" : sideOutline, "thick" : 0.25, "material" : "aluminum", "lb" : 0.2 * rest },
            // the hood plate (the template's envelope plate): 1.5 in behind to 5.5 in ahead of the axle, cxHoodR above it
            { "name" : name ~ "_hood", "joint" : hoodJ.name, "origin" : A + vector(0 * inch, 0 * inch, cxHoodR(ss) - 0.125 * inch),
                "xDir" : vector(1, 0, 0), "normal" : vector(0, 0, 1),
                "outline" : [[-1.5, -across / 2 / inch], [5.5, -across / 2 / inch], [5.5, across / 2 / inch], [-1.5, across / 2 / inch]],
                "thick" : 0.25, "material" : "polycarb", "lb" : 0.1 * rest }];
    const wheel = { "name" : name ~ "_flywheel", "joint" : parentJoint, "a" : A - vector(0 * inch, across / 2, 0 * inch),
            "b" : A + vector(0 * inch, across / 2, 0 * inch), "dia" : 2 * R / inch, "lb" : 0.5 * rest };
    const up = 0.4 * ss.piece + R - 2 * inch;
    const ex = cxExit(name, hoodJ.name, A + vector(3 * inch, 0 * inch, up), vector(1, 0, 0), speed, ss.lanes, ss.piece, poses,
        { "joint" : hoodJ.name, "values" : settings });
    // the entry: the template's handoff_in, behind and below the wheel, the piece moving up and back round it
    const r = R + ss.piece / 2;
    const entry = { "name" : name ~ ".handoff_in", "joint" : parentJoint, "p" : A + vector(-r * sqrt(0.5), 0 * inch, -r * sqrt(0.5)),
            "z" : normalize(vector(-1, 0, 1)) };
    var lines = ["recipe name:" ~ name ~ " kind:hood on_joint:" ~ parentJoint ~ " aim:" ~ hoodJ.name ~ " lanes:" ~ ss.lanes
                ~ " width_in:" ~ r4((across + 0.5 * inch) / inch) ~ " axle_in:" ~ inV(A) ~ " wheel_d_in:" ~ r4(2 * R / inch)
                ~ " hood_range_deg:" ~ r2(lo) ~ ".." ~ r2(hi) ~ " settings:" ~ size(settings) ~ " entry_in:" ~ inV(entry.p) ~ " mass_lb:" ~ r2(ss.lb),
            motorLine(name, "flywheel", "X60", ss.motors, ss.reduction, 2 * R / inch)];
    return { "name" : name, "kind" : "hood", "joints" : [hoodJ], "links" : motors, "rollers" : [wheel], "plates" : plates, "exits" : [ex],
            "entry" : entry, "lines" : lines, "settings" : settings };
}

export function cxRollerBox(name is string, parentJoint is string, ss is map, values is map, speed is number, poses is array) returns map
{
    const A = ss.axle;
    const R = ss.wheelR;
    const across = ss.lanes * ss.piece;
    const settings = hoodAim(ss);
    var lo = inf;
    var hi = -inf;
    for (var a in settings)
    {
        lo = min(lo, a);
        hi = max(hi, a);
    }
    const pivot = cxJoint(name, "pivot", "revolute", parentJoint == "robot" ? "frame.mount" : parentJoint, parentJoint, vector(0, -1, 0), A,
        [lo, hi], [lo - 2, hi + 2], values);
    const gap = rollerGap(ss) / inch;
    const half = rollerHalf(ss) / inch;
    const reach = ss.reach / inch;
    var st = cxRollerStack(name, pivot.name, A, vector(1, 0, 0), vector(0, 0, 1), across / inch,
        [[reach, gap, 2 * R / inch], [reach, -gap, 2 * R / inch]], 1, 0.25, "aluminum");
    // the side plates run back to 1 in behind the pivot, where the piece comes in (the template's box)
    const lb = 5 + 2 * ss.lanes;
    const rest = lb - 2 * KRAKEN.X60.lb;
    var plates = [];
    for (var pl in st.plates)
    {
        var p2 = pl;
        p2.outline = [[-1, -half], [reach + R / inch + 1, -half], [reach + R / inch + 1, half], [-1, half]];
        p2.lb = 0.25 * rest;
        plates = append(plates, p2);
    }
    var rollers = [];
    for (var ro in st.rollers)
    {
        var r2m = ro;
        r2m.lb = 0.25 * rest;
        rollers = append(rollers, r2m);
    }
    // an X60 on each roller, outside the side plates
    var motors = [];
    for (var side in [-1, 1])
        motors = append(motors, recipeMotor(name ~ (side > 0 ? "_motor_top" : "_motor_bottom"), pivot.name,
                    A + vector(ss.reach, side * (across / 2 + 0.25 * inch), side * rollerGap(ss)), vector(0, side, 0), "X60"));
    const ex = cxExit(name, pivot.name, A + vector(ss.reach + 3 * inch, 0 * inch, 0 * inch), vector(1, 0, 0), speed, ss.lanes, ss.piece, poses,
        { "joint" : pivot.name, "values" : settings });
    const entry = { "name" : name ~ ".handoff_in", "joint" : pivot.name, "p" : A, "z" : vector(1, 0, 0) };
    var lines = ["recipe name:" ~ name ~ " kind:rollers on_joint:" ~ parentJoint ~ " aim:" ~ pivot.name ~ " lanes:" ~ ss.lanes
                ~ " width_in:" ~ r4((across + 0.5 * inch) / inch) ~ " pivot_in:" ~ inV(A) ~ " roller_d_in:" ~ r4(2 * R / inch)
                ~ " reach_in:" ~ r4(reach) ~ " angle_range_deg:" ~ r2(lo) ~ ".." ~ r2(hi) ~ " settings:" ~ size(settings) ~ " mass_lb:" ~ r2(lb),
            motorLine(name, "rollers", "X60", 2, 1, 2 * R / inch)];
    return { "name" : name, "kind" : "rollers", "joints" : [pivot], "links" : motors, "rollers" : rollers, "plates" : plates, "exits" : [ex],
            "entry" : entry, "lines" : lines, "settings" : settings };
}

// a concept's recipes (d.recipes) added to its own joints, extras, rollers, plates and exits; their lines in d.recipeLines
export function cxRigRecipes(d is map) returns map
{
    if (d.recipes == undefined)
        return d;
    var out = d;
    var lines = [];
    for (var rc in d.recipes)
    {
        for (var k in [["joints", "joints"], ["links", "extras"], ["rollers", "rollers"], ["plates", "plates"], ["exits", "exits"]])
            if (rc[k[0]] != undefined)
                out[k[1]] = concatenateArrays([out[k[1]] == undefined ? [] : out[k[1]], rc[k[0]]]);
        if (rc.lines != undefined)
            lines = concatenateArrays([lines, rc.lines]);
    }
    out.recipeLines = lines;
    return out;
}

// is joint `jn` on the chain from `from` down to the robot?
function onChain(rig is map, from is string, jn is string) returns boolean
{
    var at = from;
    while (at != "robot" && rig.j[at] != undefined)
    {
        if (at == jn)
            return true;
        at = rig.j[at].parentJoint;
    }
    return false;
}

// the template's `arch turret` line for each turret joint (aim "yaw"), at the yaw of the first pose an exit riding it
// releases at (the yaw its exits are printed at), else the shown pose: the reach search turns the exits about it
export function cxTurretLines(rig is map, exits is array, shownPose is string) returns array
{
    var out = [];
    for (var n in rig.order)
    {
        const j = rig.j[n];
        if (j.aim != "yaw")
            continue;
        var pose = shownPose;
        for (var e in exits)
            if (onChain(rig, e.joint, n) && size(e.poses) > 0)
            {
                pose = e.poses[0];
                break;
            }
        out = append(out, "arch turret axis_in:" ~ inV(j.origin) ~ " yaw_deg:" ~ r2(cxRigAt(rig, pose)[n]) ~ " travel_deg:" ~ r2(j.range[0]) ~ ".."
                    ~ r2(j.range[1]) ~ " joint:" ~ n ~ " pose:" ~ pose);
    }
    return out;
}

// the most a placed piece may arrive off the target's angle at a pose: the concept's drop tolerance there (a piece let
// go above a peg that gravity settles onto it, ESTIMATED: to prototype), else targetDegTol
function degTol(d is map, pose is string) returns number
{
    return (d.dropTol != undefined && d.dropTol[pose] != undefined) ? d.dropTol[pose] : d.targetDegTol;
}

function placeOn(rig is map, v is map, joint is string) returns Transform
{
    return joint == "robot" ? identityTransform() : cxRigPlace(rig, v, joint);
}

// the least clearance a pose may leave to the bumpers (in): d.bumperGap, 0 when not given. ESTIMATED default 1 in in
// cxRigDefaults: a concept's boxes are rough and bumpers flex
function rigBumperGap(d is map) returns ValueWithUnits
{
    return d.bumperGap == undefined ? 0 * inch : d.bumperGap;
}

// a body of the parts riding joint `jn` ("robot": the frame's owner), to own that joint's mate connector
function ownerOn(parts is array, jn is string, frameOwner) returns Query
{
    if (jn == "robot")
        return frameOwner;
    for (var p in parts)
        if (p.joint == jn)
            return qNthElement(p.q, 0);
    return qNothing();
}

export function cxRigRobot(context is Context, id is Id, d0 is map, T is Transform) returns map
{
    // shooter recipes (d.recipes: cxHoodShooter, cxRollerBox) are joints, links, rollers, plates and exits like any other
    const d = cxRigRecipes(d0);
    var fs = cxFrameSpec(d.length, d.width);
    if (d.alliance != undefined)
        fs.alliance = d.alliance;
    const frame = cxFrame(context, id + "frame", fs);
    const ob = cxObstacles(fs);
    var rig = cxRig();
    var blocks = [];
    var elev = undefined;
    var elevs = [];
    if (d.elevator != undefined)
    {
        elev = cxElevator(context, id + "elevator", d.elevator);
        for (var j in elev.joints)
            rig = cxRigAdd(rig, j);
        blocks = append(blocks, elev);
        elevs = append(elevs, elev);
    }
    var arms = [];
    for (var i = 0; i < size(d.arms); i += 1)
    {
        // an elevator's spec in the chain is a telescope on the arm before it
        if (d.arms[i].stages != undefined)
        {
            const t = cxElevator(context, id + ("arm" ~ i), d.arms[i]);
            for (var tj in t.joints)
                rig = cxRigAdd(rig, tj);
            blocks = append(blocks, t);
            elevs = append(elevs, t);
        }
        else
        {
            const a = cxArm(context, id + ("arm" ~ i), d.arms[i]);
            rig = cxRigAdd(rig, a.joints[0]);
            arms = append(arms, a);
            blocks = append(blocks, a);
        }
    }
    // a concept's own joints (d.joints): an intake's pivot or slide on the frame, made with cxIntakeJoint or cxJoint,
    // with a value at every pose (stowed inside the frame at the start pose, out at the pickup). Plates, rollers and
    // extras ride one by naming it as their joint, and are swept and checked with it
    if (d.joints != undefined)
        for (var j in d.joints)
            rig = cxRigAdd(rig, j);
    // the bought parts as rig pieces (pieces plan step 2). d.intake: a cxIntakeSpec (or cxIntakeKeys, the template's
    // keys) on its own pivot "intake.pivot", a value per pose (cxIntakeValues), a hold at its mouth at the intake poses.
    // d.hopper: a cxHopperSpec (or cxHopperKeys), fixed; d.hopper.meet = { name, joint, p, z, pose } (the next piece's
    // entry, home frame on `joint`, placed at `pose`) puts its feeder's top there and checks that hand-off
    var pcIntake = undefined;
    var pcHopper = undefined;
    var pcMeet = undefined;
    if (d.intake != undefined)
    {
        var pcIns = d.intake;
        pcIns.rigPoses = d.poses;
        pcIntake = cxIntake(context, id + "intake", pcIns, "home");
        for (var j in pcIntake.joints)
            rig = cxRigAdd(rig, j);
        blocks = append(blocks, pcIntake);
    }
    if (d.hopper != undefined)
    {
        var pcHs = d.hopper;
        if (pcHs.meet != undefined)
        {
            const Tm = placeOn(rig, cxRigAt(rig, pcHs.meet.pose == undefined ? d.poses[0] : pcHs.meet.pose), pcHs.meet.joint);
            pcMeet = { "name" : pcHs.meet.name, "p" : Tm * pcHs.meet.p, "x" : vector(1, 0, 0), "z" : normalize(Tm.linear * pcHs.meet.z) };
            pcHs = cxHopperMeet(pcHs, pcMeet.p);
        }
        pcHopper = cxHopper(context, id + "hopper", pcHs);
        blocks = append(blocks, pcHopper);
    }
    var fixedLinks = [cxLink("frame.drive", "robot", vector(-fs.length / 2, -fs.width / 2, fs.bottom), vector(fs.length / 2, fs.width / 2, fs.deck), fs.lb)];
    const bumperNames = ["front", "back", "left", "right"];
    for (var i = 0; i < 4; i += 1)
        fixedLinks = append(fixedLinks, cxLink("frame.bumper_" ~ bumperNames[i], "robot", ob.bumper[i][0], ob.bumper[i][1], i == 0 ? fs.bumperLb : 0));
    var links = fixedLinks;
    for (var b in blocks)
    {
        links = concatenateArrays([links, b.links]);
        if (b.motorLink != undefined)
            links = append(links, b.motorLink);
    }

    // rough custom shapes (d.extras: a funnel, a roller stack, a cradle...): a box each, { name, joint ("robot": fixed,
    // else the joint it rides), c1, c2 (corners at home, robot frame), lb (ESTIMATED) }, drawn, weighed and swept
    // like any link
    var extras = [];
    if (d.extras != undefined)
        for (var i = 0; i < size(d.extras); i += 1)
        {
            const e = d.extras[i];
            const eid = id + ("extra" ~ i);
            fCuboid(context, eid, { "corner1" : e.c1, "corner2" : e.c2 });
            const q = qCreatedBy(eid, EntityType.BODY);
            cxLook(context, q, e.name, "custom");
            if (e.lb > 0)
                cxMass(context, [q], e.lb, e.name);
            links = append(links, cxLink("custom." ~ e.name, e.joint, e.c1, e.c2, e.lb));
            extras = append(extras, { "q" : q, "lb" : e.lb, "joint" : e.joint, "c" : (e.c1 + e.c2) / 2 });
        }

    // rough plates (d.plates: sheet a laser cuts, at any angle): { name, joint, origin (home, robot frame), xDir and
    // normal (unit), outline ([[x, y], ...] in, in the plate's plane along xDir and normal x xDir), thick (in),
    // material ("polycarb", "aluminum", "plywood"), lb (undefined: from the area, ESTIMATED) }. Each prints a `plate`
    // line with its flat size, so it can be cut. Rollers (d.rollers): { name, joint, a, b (the axle's ends), dia (in),
    // lb (undefined: 0.3 lb per inch of 2 in roller, ESTIMATED, by its area) }. cxRollerStack makes both.
    var plateLines = [];
    if (d.plates != undefined)
        for (var i = 0; i < size(d.plates); i += 1)
        {
            const pl = d.plates[i];
            const pid = id + ("plate" ~ i);
            var pts = [];
            for (var v in append(pl.outline, pl.outline[0]))
                pts = append(pts, vector(v[0], v[1]) * inch);
            const sk = newSketchOnPlane(context, pid + "sk", { "sketchPlane" : plane(pl.origin, pl.normal, pl.xDir) });
            skPolyline(sk, "outline", { "points" : pts });
            skSolve(sk);
            opExtrude(context, pid + "ex", { "entities" : qSketchRegion(pid + "sk", false), "direction" : pl.normal,
                        "endBound" : BoundingType.BLIND, "endDepth" : pl.thick * inch });
            opDeleteBodies(context, pid + "del", { "entities" : qCreatedBy(pid + "sk") });
            const q = qCreatedBy(pid + "ex", EntityType.BODY);
            const area = polyArea(pl.outline);
            const lb = pl.lb != undefined ? pl.lb : area * pl.thick * SHEET_LB_IN3[pl.material];
            cxLook(context, q, pl.name, pl.material);
            if (lb > 0)
                cxMass(context, [q], lb, pl.name);
            const b = boundsOf(plateCorners(pl));
            links = append(links, cxLink("plate." ~ pl.name, pl.joint, b[0], b[1], lb));
            extras = append(extras, { "q" : q, "lb" : lb, "joint" : pl.joint, "c" : (b[0] + b[1]) / 2 });
            var lo = [inf, inf];
            var hi = [-inf, -inf];
            for (var v in pl.outline)
            {
                lo = [min(lo[0], v[0]), min(lo[1], v[1])];
                hi = [max(hi[0], v[0]), max(hi[1], v[1])];
            }
            plateLines = append(plateLines, "plate name:" ~ pl.name ~ " joint:" ~ pl.joint ~ " material:" ~ pl.material
                        ~ " thick_in:" ~ r4(pl.thick) ~ " flat_in:" ~ r2(hi[0] - lo[0]) ~ "x" ~ r2(hi[1] - lo[1])
                        ~ " area_in2:" ~ r2(area) ~ " lb:" ~ r2(lb) ~ (pl.lb == undefined ? " (ESTIMATED from the area)" : ""));
        }
    if (d.rollers != undefined)
        for (var i = 0; i < size(d.rollers); i += 1)
        {
            const ro = d.rollers[i];
            const rid = id + ("roller" ~ i);
            fCylinder(context, rid, { "bottomCenter" : ro.a, "topCenter" : ro.b, "radius" : ro.dia / 2 * inch });
            const q = qCreatedBy(rid, EntityType.BODY);
            const len = norm(ro.b - ro.a) / inch;
            const lb = ro.lb != undefined ? ro.lb : 0.3 * len * (ro.dia / 2) * (ro.dia / 2);
            cxLook(context, q, ro.name, "roller");
            if (lb > 0)
                cxMass(context, [q], lb, ro.name);
            // the cylinder's own box: its radius round the axle, none along it (each axis gets R * sqrt(1 - u_i^2))
            const u = normalize(ro.b - ro.a);
            const r = vector(sqrt(max(0, 1 - u[0] * u[0])), sqrt(max(0, 1 - u[1] * u[1])), sqrt(max(0, 1 - u[2] * u[2]))) * ro.dia / 2 * inch;
            const b = boundsOf([ro.a - r, ro.a + r, ro.b - r, ro.b + r]);
            links = append(links, cxLink("roller." ~ ro.name, ro.joint, b[0], b[1], lb));
            extras = append(extras, { "q" : q, "lb" : lb, "joint" : ro.joint, "c" : (ro.a + ro.b) / 2 });
        }

    // drawn only: an arm riding a lift with its pivot past the carriage (a telescope's wrist at the inner tube's end)
    // gets a bar from the carriage's top to its pivot, so it doesn't float; no mass, no link, no line
    var bars = [];
    for (var el in elevs)
        for (var a in arms)
            if (a.spec.parentJoint == (el.spec.name ~ ".lift"))
            {
                const es = el.spec;
                const top = elevTurn(es) * (es.base + vector(0 * inch, 0 * inch, es.stages * inch + es.carriageH));
                if (norm(a.spec.pivot - top) > inch)
                try
                {
                    const bid = id + ("mountBar" ~ a.name);
                    fCylinder(context, bid, { "bottomCenter" : top, "topCenter" : a.spec.pivot, "radius" : 0.75 * inch });
                    const q = qCreatedBy(bid, EntityType.BODY);
                    cxLook(context, q, a.name ~ " mount on " ~ es.name, "elevator");
                    setProperty(context, { "entities" : q, "propertyType" : PropertyType.MATERIAL, "value" : material("Drawn only (no mass)", 1e-6 * kilogram / meter ^ 3) });
                    bars = append(bars, { "q" : q, "lb" : 0, "joint" : es.name ~ ".lift", "c" : (top + a.spec.pivot) / 2 });
                }
                catch (e)
                {
                    cxSay(context, "drawn mount_bar error " ~ toString(e));
                }
            }
    // move everything to the shown pose ("all": the first, the others as see-through copies, cxDrawExtras)
    const all = d.shown == "all";
    const shownPose = all ? d.poses[0] : d.shown;
    const shown = cxRigAt(rig, shownPose);
    var framed = [];
    for (var p in frame.parts)
        framed = append(framed, mergeMaps(p, { "joint" : "robot", "c" : evApproximateCentroid(context, { "entities" : p.q }) }));
    var parts = framed;
    var k = 0;
    for (var b in blocks)
        for (var p in b.parts)
        {
            parts = append(parts, p);
            if (p.joint != "robot")
            {
                opTransform(context, id + ("pose" ~ k), { "bodies" : p.q, "transform" : cxRigPlace(rig, shown, p.joint) });
                k += 1;
            }
        }
    for (var p in bars)
    {
        parts = append(parts, p);
        opTransform(context, id + ("pose" ~ k), { "bodies" : p.q, "transform" : cxRigPlace(rig, shown, p.joint) });
        k += 1;
    }
    for (var p in extras)
    {
        parts = append(parts, p);
        if (p.joint != "robot")
        {
            opTransform(context, id + ("pose" ~ k), { "bodies" : p.q, "transform" : cxRigPlace(rig, shown, p.joint) });
            k += 1;
        }
    }

    var lines = [];
    var poseList = "";
    for (var i = 0; i < size(d.poses); i += 1)
        poseList ~= (i > 0 ? "," : "") ~ d.poses[i];
    lines = append(lines, "poses list:" ~ poseList ~ " shown:" ~ d.shown);
    lines = append(lines, "limits height_max_in:" ~ (d.heightMax == undefined ? "none" : r4(d.heightMax / inch)) ~ " extension_max_in:" ~ r4(d.extMax / inch)
                ~ " start_height_max_in:" ~ r4(d.startMax / inch) ~ " bumper_gap_in:" ~ r4(rigBumperGap(d) / inch));
    lines = concatenateArrays([lines, frame.lines]);
    for (var b in blocks)
        lines = concatenateArrays([lines, b.lines]);
    if (d.recipeLines != undefined)
        lines = concatenateArrays([lines, d.recipeLines]);
    for (var n in rig.order)
        lines = append(lines, cxJointLine(rig.j[n], d.poses));
    for (var l in links)
        lines = append(lines, cxLinkLine(rig, l));

    // the moves: each pose to the next and back to the first, swept (cxSweepMove); none in view mode (d.view: the
    // pose drawn fast, the moves' checks and times skipped)
    const pairs = d.view == true ? [] : cxMoves(d.poses);
    var swept = [];
    var sweeps = [];
    for (var pr in pairs)
    {
        const sm = cxSweepMove(rig, links, pr[0], pr[1], ob, d.extMax, d.heightMax);
        swept = append(swept, sm);
        sweeps = append(sweeps, sm.sweep);
    }

    // each elevator's (and telescope's) own checks at each pose: travel in range, the top stage and the carriage
    for (var el in elevs)
    {
        const es = el.spec;
        var stageLinks = [];
        var carLinks = [];
        for (var l in el.links)
            if (l.joint != "robot")
            {
                if (l.joint == (es.name ~ ".lift"))
                    carLinks = append(carLinks, l);
                else
                    stageLinks = append(stageLinks, l);
            }
        for (var pose in d.poses)
        {
            const v = cxRigAt(rig, pose);
            const q = v[es.name ~ ".lift"];
            const ok = q >= -1e-6 && q <= es.travel / inch + 1e-6;
            const rs = size(stageLinks) > 0 ? cxReach(rig, stageLinks, [v], ob) : { "top" : (es.tubeLen + es.base[2]) / inch };
            const rc = cxReach(rig, carLinks, [v], ob);
            const re = cxReach(rig, el.links, [v], ob);
            // a telescope's base turns with its arm: its tubes' top is where its links are, not base + tube length
            const stageTop = elevOnArm(es) ? cxReach(rig, el.links, [v], ob).top : max(rs.top, (es.base[2] + es.tubeLen) / inch);
            lines = append(lines, "check " ~ es.name ~ " pose:" ~ pose ~ " travel_in:" ~ r4(q) ~ " range:0.." ~ r4(es.travel / inch)
                        ~ " stage_top_in:" ~ r4(stageTop) ~ " carriage_top_in:" ~ r4(rc.top)
                        ~ " front_past_frame_in:" ~ r4(re.front) ~ " back_past_frame_in:" ~ r4(re.back)
                        ~ (ok ? " OK" : " WARNING travel outside 0.." ~ r2(es.travel / inch)));
        }
    }
    // each arm: angle, tip and reach at each pose, swept between poses, gravity
    for (var a in arms)
    {
        const s = a.spec;
        for (var pose in d.poses)
        {
            const v = cxRigAt(rig, pose);
            const tip = cxRigPlace(rig, v, s.name ~ ".pivot") * (s.pivot + vector(s.length, 0 * inch, 0 * inch));
            const r = cxReach(rig, a.links, [v], ob);
            lines = append(lines, cxArmAngle(s, pose).line);
            lines = append(lines, "check " ~ s.name ~ " pose:" ~ pose ~ " tip_in:" ~ inV(tip) ~ " " ~ reachText(r) ~ reachVerdict(r, d.extMax, rigBumperGap(d)));
        }
        var at = sweeps;
        for (var pose in d.poses)
            at = append(at, [cxRigAt(rig, pose)]);
        lines = append(lines, cxArmTorqueCarrying(rig, s, at, links).line);
    }
    // the robot at each pose and swept: height and extension (the bumpers apart), the game's limits
    var moving = [];
    var still = [];
    for (var l in links)
        if (!match(l.name, "frame\\.bumper.*").hasMatch)
        {
            if (l.joint == "robot")
                still = append(still, l);
            else
                moving = append(moving, l);
        }
    const body = concatenateArrays([still, moving]);
    // the starting checks at the pose it starts in: d.startPose, else "stow", else the first pose (found in a dry run:
    // a concept with no "stow" pose got no start-height check at all)
    var startPose = d.startPose;
    if (startPose == undefined)
        startPose = isIn("stow", d.poses) ? "stow" : d.poses[0];
    for (var pose in d.poses)
    {
        const r = cxReach(rig, body, [cxRigAt(rig, pose)], ob);
        const ext = max(max(r.front, r.back), r.side);
        var e = "envelope pose:" ~ pose ~ " height_in:" ~ r4(r.top) ~ " front_past_frame_in:" ~ r4(r.front) ~ " back_past_frame_in:" ~ r4(r.back)
            ~ " side_past_frame_in:" ~ r4(r.side);
        if (pose == startPose)
        {
            e ~= r.top > d.startMax / inch + 0.001 ? " WARNING taller than " ~ r2(d.startMax / inch) ~ " in stowed (starting height)" : " start_height OK";
            e ~= ext > 0.01 ? " WARNING sticks " ~ r2(ext) ~ " in out of the frame perimeter stowed (starting overhang)" : " start_overhang OK";
        }
        else
            e ~= ext > d.extMax / inch + 0.001 ? " WARNING reaches " ~ r2(ext) ~ " in past the frame (limit " ~ r2(d.extMax / inch) ~ ")" : " extension OK";
        if (d.heightMax != undefined)
            e ~= r.top > d.heightMax / inch + 0.001 ? " WARNING taller than " ~ r2(d.heightMax / inch) ~ " in" : " height OK";
        lines = append(lines, e);
    }
    for (var sm in swept)
        lines = append(lines, sm.line);
    // the move times: each move, the slowest joint
    for (var pr in pairs)
        for (var dir in [pr])
        {
            const va = cxRigAt(rig, dir[0]);
            const vb = cxRigAt(rig, dir[1]);
            var t = 0;
            var slow = "none";
            var each = "";
            for (var el in elevs)
            {
                const n = el.spec.name ~ ".lift";
                const m = cxElevatorTime(el.spec, va[n], vb[n]);
                each ~= " " ~ n ~ ":" ~ (m.ok ? r4(m.t) : "stalls");
                if (m.t > t)
                {
                    t = m.t;
                    slow = n;
                }
            }
            for (var a in arms)
            {
                const n = a.spec.name ~ ".pivot";
                const m = cxArmTimeCarrying(rig, a.spec, va, vb, links);
                each ~= " " ~ n ~ ":" ~ (m.ok ? r4(m.t) : "stalls");
                if (m.t > t)
                {
                    t = m.t;
                    slow = n;
                }
            }
            lines = append(lines, "move from:" ~ dir[0] ~ " to:" ~ dir[1] ~ " t_s:" ~ (t < inf ? r4(t) : "stalls") ~ " slowest:" ~ slow ~ each
                        ~ " (no controller, " ~ STATOR_A ~ " A stator: ESTIMATED)" ~ (t < inf ? "" : " WARNING a joint can't move against gravity"));
        }
    // mass and centre of mass at each pose
    var lb = 0;
    for (var p in parts)
        lb += p.lb;
    for (var pose in d.poses)
    {
        const v = cxRigAt(rig, pose);
        var m = vector(0, 0, 0) * inch;
        for (var p in parts)
            m += p.lb * partAt(rig, v, p);
        lines = append(lines, "mass pose:" ~ pose ~ " total_lb:" ~ r2(lb - fs.bumperLb) ~ " with_bumpers_lb:" ~ r2(lb) ~ " cg_in:" ~ inV(m / lb));
    }
    lines = append(lines, cxMassCheck(lb, fs.bumperLb).line);
    // the tip at the poses that place, against the concept's targets
    var tips = {};
    if (size(arms) > 0)
    {
        const s = arms[size(arms) - 1].spec;
        for (var pose in d.poses)
        {
            const v = cxRigAt(rig, pose);
            const Tp = cxRigPlace(rig, v, s.name ~ ".pivot");
            var tip = { "p" : Tp * (s.pivot + vector(s.length, 0 * inch, 0 * inch)), "d" : Tp.linear * vector(1, 0, 0) };
            // the held piece's axis, let go downward: the exit's direction and its `axis:` (the tip is its leading end)
            var pieceText = "";
            var angleOk = true;
            if (s.pieceDeg != undefined)
            {
                const a = cxPieceAxis(Tp, s.pieceDeg);
                tip.a = a;
                tip.d = a;
                const below = asin(max(-1, min(1, -a[2]))) / degree;   // a piece held straight down rounds past 1
                pieceText = " piece_below_level_deg:" ~ r2(below);
                if (d.targetDeg != undefined && d.targetDeg[pose] != undefined)
                {
                    angleOk = cxPieceAngleOk(below, d.targetDeg[pose], degTol(d, pose));
                    pieceText = pieceText ~ " want_deg:" ~ r2(d.targetDeg[pose]);
                    if (degTol(d, pose) != d.targetDegTol)
                        pieceText = pieceText ~ " drop_tol_deg:" ~ r2(degTol(d, pose));
                }
            }
            tips[pose] = tip;
            if (d.targets != undefined && d.targets[pose] != undefined)
            {
                // a piece let go short (releaseGap): the target is judged against its path, the tip to releaseGap ahead
                const rel = cxReleaseOff(tips[pose].p, tips[pose].d, d.targets[pose], s.releaseGap == undefined ? 0 * inch : s.releaseGap);
                const off = rel.off;
                var gapText = "";
                if (s.releaseGap != undefined && s.releaseGap > 0 * inch)
                    gapText = " released_short_in:" ~ r4(rel.along / inch) ~ " release_gap_in:" ~ r4(s.releaseGap / inch);
                var why = "";
                if (off > d.targetTol)
                    why = (gapText == "" ? " the tip is " : " the piece's path passes ") ~ r2(off / inch) ~ " in from the target (allowed "
                        ~ r2(d.targetTol / inch) ~ ", ESTIMATED);";
                if (!angleOk)
                    why = why ~ " the piece is more than " ~ r2(degTol(d, pose)) ~ " deg off the target's angle (ESTIMATED);";
                lines = append(lines, "check place pose:" ~ pose ~ " tip_in:" ~ inV(tips[pose].p) ~ " target_in:" ~ inV(d.targets[pose]) ~ " off_in:" ~ r4(off / inch)
                            ~ gapText ~ pieceText ~ (why == "" ? " OK" : " WARNING" ~ why));
            }
        }
        lines = concatenateArrays([lines, cxHoldLinesDrop(rig, s, d.poses, d.dropTol)]);
    }
    // held points and release points on any joint (d.holds: cxHoldOn maps; d.exits: cxExit maps)
    if (d.holds != undefined)
        for (var h in d.holds)
        {
            lines = append(lines, cxHoldLine(h.joint == "robot" ? "robot" : archOf(h.joint), h));
        }
    var exits = [];
    if (d.exits != undefined)
        for (var e in d.exits)
        {
            lines = concatenateArrays([lines, cxExitLines(e)]);
            exits = append(exits, { "e" : e, "settings" : cxExitSettings(rig, e) });
        }
    lines = concatenateArrays([lines, cxTurretLines(rig, d.exits == undefined ? [] : d.exits, shownPose)]);
    // the intake's mouth hold, and the piece path through the bought parts, printed as the shooter template prints it
    // (cxRobot): intake -> hopper with the intake at its intake angle, hopper -> the next piece, then the hopper's count
    var pcHand = [];
    if (pcIntake != undefined)
        lines = append(lines, cxHoldLine("intake", pcIntake.hold));
    if (pcIntake != undefined && pcHopper != undefined)
        pcHand = append(pcHand, cxHandoff("intake.handoff_out->hopper.handoff_in", cxIntakeConn(pcIntake.spec, pcIntake.spec.intakeDeg).handoff_out,
                    pcHopper.conn.handoff_in, 0.5 * pcIntake.spec.piece, 45 * degree));
    if (pcHopper != undefined && pcMeet != undefined)
        pcHand = append(pcHand, cxHandoff("hopper.handoff_out->" ~ pcMeet.name, pcHopper.conn.handoff_out, pcMeet, 0.5 * pcHopper.spec.piece, 45 * degree));
    for (var h in pcHand)
        lines = append(lines, h.line);
    var pcCheck = undefined;
    if (pcHopper != undefined && d.preload != undefined)
    {
        pcCheck = cxHopperCheck(pcHopper.holds, d.preload);
        lines = append(lines, pcCheck.line);
    }
    lines = concatenateArrays([lines, plateLines]);
    // the piece path (d.handoffs): where the piece leaves one part and enters the next, each a point and the way the
    // piece moves, on a joint ("robot": fixed; home frame, robot coordinates), checked at a pose:
    // { name, from: { joint, p, z }, to: { joint, p, z }, pose, gap (length), deg }
    if (d.handoffs != undefined)
        for (var h in d.handoffs)
        {
            const v = cxRigAt(rig, h.pose);
            const Ta = placeOn(rig, v, h.from.joint);
            const Tb = placeOn(rig, v, h.to.joint);
            const a = { "p" : Ta * h.from.p, "x" : vector(1, 0, 0), "z" : normalize(Ta.linear * h.from.z) };
            const b = { "p" : Tb * h.to.p, "x" : vector(1, 0, 0), "z" : normalize(Tb.linear * h.to.z) };
            lines = append(lines, cxHandoff(h.name ~ " pose:" ~ h.pose, a, b, h.gap, h.deg * degree).line);
        }
    // connectors at the shown pose: a mate connector each and a line
    var bodies = [];
    for (var p in parts)
        bodies = append(bodies, p.q);
    bodies = concatenateArrays([bodies, frame.look]);
    for (var b in blocks)
        bodies = concatenateArrays([bodies, lookOf(b)]);
    // what is drawn only: the held piece, the other poses ("all"), the targets the poses reach
    if (size(arms) > 0)
        bodies = concatenateArrays([bodies, cxDrawExtras(context, id + "drawn", rig, arms[size(arms) - 1].spec, parts, d, shownPose, all)]);
    opTransform(context, id + "stand", { "bodies" : qUnion(bodies), "transform" : T });
    var conns = [["frame", frame.conn, "robot", frame.owner]];
    for (var b in blocks)
    {
        var c = {};
        for (var n in keys(b.conn))
            c[n] = b.conn[n];
        conns = append(conns, [b.name, c, "", b.owner]);
    }
    var ci = 0;
    for (var cc in conns)
        for (var n in keys(cc[1]))
        {
            // a connector moves with its block's joint: carriage and tip move, mount and pivot stay with the parent
            var jn = "robot";
            if (n == "carriage")
                jn = cc[0] ~ ".lift";
            else if (n == "tip" || (n == "mouth" && cc[0] == "intake"))
                jn = cc[0] ~ ".pivot";
            else if (n == "pivot")
                for (var a in arms)
                    if (a.name == cc[0])
                        jn = a.spec.parentJoint;
            else if (n == "mount")
                for (var eb in elevs)
                    if (eb.name == cc[0])
                        jn = elevParentJoint(eb.spec);
            const P = cxRigPlace(rig, shown, jn);
            const c0 = cc[1][n];
            const c = { "p" : P * c0.p, "x" : P.linear * c0.x, "z" : P.linear * c0.z };
            const mid = id + ("mc" ~ ci);
            ci += 1;
            // the mate connectors only when asked (d.connectors): students don't need them, and they clutter the view
            if (d.connectors == true)
            {
                opMateConnector(context, mid, { "coordSystem" : coordSystem(T * c.p, T.linear * c.x, T.linear * c.z), "owner" : cc[3] });
                try silent
                {
                    cxName(context, qCreatedBy(mid, EntityType.BODY), cc[0] ~ " " ~ n);
                }
            }
            lines = append(lines, connLine(cc[0], n, c) ~ " pose:" ~ shownPose);
        }
    // a pair of mate connectors at every joint, at the shown pose: "<joint> parent" on a part of the link it rides,
    // "<joint> child" on a part it moves, both at its origin with z along its axis. An assembly's Revolute (or Slider)
    // picks the two from the tree (docs/playbook.md, "Rig"). Made always: one pair a joint
    for (var n in rig.order)
    {
        const j = rig.j[n];
        const P = cxRigPlace(rig, shown, j.parentJoint);
        const o = T * (P * j.origin);
        const z = normalize(T.linear * (P.linear * j.axis));
        const x = normalize(abs(z[2]) < 0.9 ? cross(vector(0, 0, 1), z) : cross(vector(1, 0, 0), z));
        var made = "";
        for (var side in [["parent", ownerOn(parts, j.parentJoint, frame.owner)], ["child", ownerOn(parts, n, frame.owner)]])
        {
            const mid = id + ("jmc" ~ ci);
            ci += 1;
            var ok = "none";
            try silent
            {
                if (size(evaluateQuery(context, side[1])) == 1)
                {
                    opMateConnector(context, mid, { "coordSystem" : coordSystem(o, x, z), "owner" : side[1] });
                    ok = "made";
                    cxName(context, qCreatedBy(mid, EntityType.BODY), n ~ " " ~ side[0]);
                    ok = "named";
                }
            }
            made ~= " " ~ side[0] ~ ":" ~ ok;
        }
        lines = append(lines, "mate joint:" ~ n ~ " kind:" ~ j.kind ~ made ~ " pose:" ~ shownPose);
    }
    // the frame's envelope body goes (its look stays)
    cxDropGhosts(context, id + "ghosts", concatenateArrays([[frame], pcIntake == undefined ? [] : [pcIntake], pcHopper == undefined ? [] : [pcHopper]]));
    var cs = [];
    for (var l in links)
        for (var c in corners(l.c1, l.c2))
            cs = append(cs, cxRigPlace(rig, shown, l.joint) * c);
    const fb = boundsOf(cs);
    lines = append(lines, "footprint box_in:" ~ inV(fb[0]) ~ "," ~ inV(fb[1]) ~ " pose:" ~ shownPose);
    return { "lines" : lines, "rig" : rig, "links" : links, "parts" : parts, "tips" : tips, "exits" : exits, "arms" : arms, "elev" : elev, "fs" : fs, "frame" : frame,
            "sweeps" : sweeps, "pairs" : pairs, "swept" : swept, "lb" : lb, "ob" : ob, "intake" : pcIntake, "hopper" : pcHopper, "handoffs" : pcHand,
            "holdsCheck" : pcCheck };
}

// The rig robot at its stand in the field frame, its CX lines printed; the last arm's tip at its exit poses as
// `CX exit` lines (field frame, m), a place being a short toss.
export function cxRigConceptBuild(context is Context, id is Id, d is map, name is string) returns map
{
    const at = vector(d.standX, d.standY, 0 * meter);
    const fwd = vector(cos(d.heading), sin(d.heading), 0);
    const T = toWorld(coordSystem(at, fwd, vector(0, 0, 1)));
    const r = cxRigRobot(context, id + "robot", d, T);
    cxSay(context, "concept stand:" ~ r4(d.standX / meter) ~ "," ~ r4(d.standY / meter) ~ " heading_deg:" ~ r4(d.heading / degree)
            ~ " pose:" ~ d.shown ~ " name:" ~ name);
    if (d.view == true)
        cxSay(context, "view only: the moves are not swept or timed (tick \"Run the checks\" for every line)");
    for (var l in r.lines)
        cxSay(context, l);
    cxSay(context, cxRigLookLine(r.fs.alliance));
    if (size(r.arms) > 0)
    {
        const s = r.arms[size(r.arms) - 1].spec;
        for (var pose in s.exitPoses)
        {
            const t = r.tips[pose];
            cxSay(context, "exit lane:1 p:" ~ mV(T * t.p) ~ " d:" ~ dV(T.linear * t.d) ~ " speed:" ~ r4(s.placeSpeed) ~ " setting:" ~ s.name ~ "_" ~ pose
                    ~ (t.a == undefined ? "" : " axis:" ~ dV(T.linear * t.a)));
        }
    }
    for (var x in r.exits)
        for (var st in x.settings)
            for (var k = 0; k < size(st.ps); k += 1)
                cxSay(context, "exit lane:" ~ (k + 1) ~ " p:" ~ mV(T * st.ps[k]) ~ " d:" ~ dV(T.linear * st.d) ~ " speed:" ~ r4(x.e.speed)
                        ~ " setting:" ~ st.setting);
    return r;
}

// =============================================================================================
// BENCH: the archetypes on cases with known answers, each printed "CX bench <case> ... PASS|FAIL".
// Builds one robot at a non-default size (28 x 24 in, 3 lanes) at STOW, 6 m off the field's side.
// =============================================================================================
// how far an archetype's look reaches past its envelope's box (0 or less: on it); `carpet`: the box
// may reach down to z 0 (the frame's wheels)
function lookOut(context is Context, a is map, carpet is boolean) returns ValueWithUnits
{
    var env = [];
    for (var p in a.parts)
        env = append(env, p.q);
    const e = evBox3d(context, { "topology" : qUnion(env), "tight" : true });
    const l = evBox3d(context, { "topology" : qUnion(lookOf(a)), "tight" : true });
    var out = -inf * inch;
    for (var i = 0; i < 3; i += 1)
    {
        out = max(out, l.maxCorner[i] - e.maxCorner[i]);
        if (!(carpet && i == 2))
            out = max(out, e.minCorner[i] - l.minCorner[i]);
    }
    return out;
}

function benchLine(name is string, got is string, ok is boolean, expect is string) returns string
{
    return "bench " ~ name ~ " got:" ~ got ~ " expect:" ~ expect ~ (ok ? " PASS" : " FAIL");
}

// a recipe's exits (through its rig) against the template's (cxShooterExits) at every hood setting: the worst point gap
// and turn, and whether the settings are named <name>_<pose>@<deg> in the template's order
function recipeVsTemplate(rig is map, rc is map, ss is map) returns map
{
    const st = cxExitSettings(rig, rc.exits[0]);
    const want = cxHoodSettings(ss);
    var worst = 0 * inch;
    var turn = 0;
    var named = size(st) == size(want);
    for (var i = 0; i < min(size(st), size(want)); i += 1)
    {
        const ex = cxShooterExits(ss, want[i]);
        named = named && st[i].setting == (rc.name ~ "_" ~ rc.exits[0].poses[0] ~ "@" ~ r2(want[i] / degree)) && size(st[i].ps) == size(ex);
        for (var k = 0; k < min(size(ex), size(st[i].ps)); k += 1)
        {
            worst = max(worst, norm(st[i].ps[k] - ex[k].p));
            turn = max(turn, acos(cl(dot(st[i].d, ex[k].d), -1, 1)) / degree);
        }
    }
    return { "ok" : named && worst < 1e-6 * inch && turn < 1e-6, "n" : size(st),
            "text" : "settings:" ~ size(st) ~ " named:" ~ named ~ " worst_in:" ~ r4(worst / inch) ~ " worst_deg:" ~ r4(turn) ~ (size(st) > 0 ? " first:" ~ st[0].setting : "") };
}

annotation { "Feature Type Name" : "Cortex archetype bench" }
export const cxArchetypeBench = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
    }
    {
        var out = [];
        var pass = 0;
        const d = { "pose" : CxPose.STOW, "length" : 28 * inch, "width" : 24 * inch, "lanes" : 3, "hood" : 77 * degree,
                "hoodMin" : 50 * degree, "hoodMax" : 86 * degree, "hoodStep" : 5 * degree, "stowDeg" : 100 * degree, "intakeDeg" : -20 * degree, "heightMax" : cxConceptDefaults().heightMax,
                "extMax" : cxConceptDefaults().extMax, "preload" : cxConceptDefaults().preload };
        const T = transform(vector(0, 6, 0) * meter);
        const r = cxRobot(context, id + "robot", d, T);
        var cases = [];
        // 1 a frame of any size: perimeter and the outside of the bumpers
        const f = r.frame;
        cases = append(cases, ["frame_28x24", "perimeter_in:" ~ r4(f.perimeter / inch) ~ " outside_in:" ~ r4(f.outside[0] / inch) ~ "x" ~ r4(f.outside[1] / inch),
                    abs(f.perimeter / inch - 104) < 1e-6 && abs(f.outside[0] / inch - 34.5) < 1e-6 && abs(f.outside[1] / inch - 30.5) < 1e-6, "perimeter 104, outside 34.5x30.5"]);
        // 2 the stowed intake inside the frame perimeter, and clear of the bumper all the way down
        cases = append(cases, ["intake_stow", "stow_beyond_frame_in:" ~ r4(r.intake.stowOut), r.intake.stowOut <= 0, "<= 0"]);
        cases = append(cases, ["intake_sweep", "bumper_clear_in:" ~ r4(r.intake.clear), r.intake.clear > 0, "> 0 from stow to intake"]);
        // 3 an arm too short to clear the bumper: the sweep must say so
        var shortIs = r.ins;
        shortIs.reach = 4 * inch;
        shortIs.intakeDeg = -60 * degree;
        const sw = bumperSweep(shortIs);
        cases = append(cases, ["intake_short_arm", "bumper_clear_in:" ~ r4(sw.clear), sw.clear < 0, "< 0 (a WARNING in the concept)"]);
        // 4 hood settings 50..86 every 5, plus 77
        const st = cxHoodSettings(r.ss);
        var sl = "";
        for (var a in st)
            sl ~= r2(a / degree) ~ "/";
        cases = append(cases, ["hood_settings", sl, size(st) == 10, "50/55/60/65/70/75/77/80/85/86/"]);
        // 5 the exit at hood 77 is spike C0's (field lane 1 -4.8896,0,0.672 m at stand -4.645,0.2252),
        // 4.2 in (0.10668 m) lower since the axle went from 23 to 18.8 in
        var s4 = r.ss;
        s4.lanes = 4;
        const e = cxShooterExits(s4, 77 * degree)[0];
        const spike = vector(-4.8896 + 4.645, -0.2252, 0.672 - 0.10668) * meter;
        cases = append(cases, ["exit_vs_spike", "p_m:" ~ mV(e.p) ~ " d:" ~ dV(e.d), norm(e.p - spike) < 0.0002 * meter, "-0.2446,-0.2252,0.5653 within 0.2 mm"]);
        // 6 hand-off: meets, too far, turned round
        const o = conn(w(0, 0, 0), vector(0, 1, 0), vector(-1, 0, 0));
        const h1 = cxHandoff("near", o, conn(w(-1, 0, 0.5), vector(0, 1, 0), vector(-1, 0, 0.3)), 3 * inch, 45 * degree);
        const h2 = cxHandoff("far", o, conn(w(-20, 0, 12), vector(0, 1, 0), vector(-1, 0, 0.5)), 3 * inch, 45 * degree);
        const h3 = cxHandoff("reversed", o, conn(w(-1, 0, 0), vector(0, 1, 0), vector(1, 0, 0)), 3 * inch, 45 * degree);
        cases = append(cases, ["handoff_near", h1.line, h1.ok, "OK (1.118 in, 16.7 deg)"]);
        cases = append(cases, ["handoff_far", h2.line, !h2.ok && h2.far && !h2.turned, "WARNING apart"]);
        cases = append(cases, ["handoff_reversed", h3.line, !h3.ok && h3.turned && !h3.far, "WARNING turns 180"]);
        // 7 the masses on the bodies add up to the table: frame 55 + bumpers 14 + intake 9 + hopper 8 + shooter 6 + 2.5 x 3
        var lb = 0;
        for (var b in concatenateArrays([r.frame.parts, r.intake.parts, r.hopper.parts, r.shooter.parts]))
            lb += b.lb;
        cases = append(cases, ["mass_table", r2(lb) ~ " lb", abs(lb - 99.5) < 0.01, "99.5 lb with bumpers"]);
        // 8 stowed, the hood goes to its lowest top (86 deg here), and the robot stays under 30 in.
        // Stowing at the flattest setting (50 deg) leaves it 26.32 in tall
        cases = append(cases, ["stow_hood", "hood_deg:" ~ r2(r.stowHood / degree) ~ " height_in:" ~ r4(r.height / inch) ~ " top_at_50_in:" ~ r4(hoodTop(r.ss, 50 * degree) / inch),
                    abs(r.stowHood / degree - 86) < 1e-6 && r.height <= 30 * inch, "86 deg, height <= 30 (50 deg: 26.32)"]);
        // 10 stowed overhang: the shooter's back plates (axle 8 in back, path R + piece behind it)
        // reach 16.41 in back of centre, 2.41 in past a 28 in frame: the stow check must warn
        cases = append(cases, ["stow_overhang", "over_in:" ~ r4(r.over / inch), abs(r.over / inch - 2.41) < 0.001, "2.41 (a WARNING in the concept)"]);
        // 9 a 45 deg turn against a 45 deg limit is OK (floating point read it 45.000001 and warned)
        const h4 = cxHandoff("at_limit", o, conn(w(-1, 0, 1), vector(0, 1, 0), vector(-1, 0, 1)), 3 * inch, 45 * degree);
        cases = append(cases, ["handoff_at_limit", h4.line, h4.ok, "OK (45 deg allowed)"]);
        // 11 hopper / indexer. Near: on the bench robot the intake's handoff_out is
        // the hopper's inlet, and (cxHopperMeet) the feeder's top is the
        // shooter's handoff_in: 0 in, the 6 deg feeder turning 39 deg into the 45 deg entry
        cases = append(cases, ["hopper_in_near", r.handoff.line, r.handoff.ok && r.handoff.dist < 0.001 * inch, "OK (0 in, 0 deg)"]);
        cases = append(cases, ["hopper_out_near", r.handoff2.line, r.handoff2.ok && r.handoff2.dist < 0.001 * inch && abs(r.handoff2.turn / degree - 39) < 0.01,
                    "OK (0 in, 39 deg)"]);
        // far: a feeder 4 in long (7.38 placed) stops 3.38 in short of the shooter
        var hsFar = r.hs;
        hsFar.feederLen = 4 * inch;
        const hf = cxHandoff("hopper_far", cxHopperConn(hsFar).handoff_out, r.shooter.conn.handoff_in, 0.5 * hsFar.piece, 45 * degree);
        cases = append(cases, ["hopper_far", hf.line, !hf.ok && hf.far && !hf.turned && abs(hf.dist / inch - 3.3817) < 0.001, "WARNING apart (3.3817 in)"]);
        // reversed: the hopper turned round (inlet at the back) meets the intake 24 in away, facing it
        var hsRev = r.hs;
        hsRev.facing = -1;
        const hr = cxHandoff("hopper_reversed", cxIntakeConn(r.ins, r.ins.intakeDeg).handoff_out, cxHopperConn(hsRev).handoff_in, 0.5 * hsRev.piece, 45 * degree);
        cases = append(cases, ["hopper_reversed", hr.line, !hr.ok && hr.far && hr.turned && abs(hr.dist / inch - 24) < 0.001, "WARNING 24 in apart, turns 180"]);
        // capacity: 28 x 24 frame, 3 lanes: bin 19.2771 x 17.8 x 10 in (feeder foot -10.7321, X60
        // floor slot), 0.6 x 3431.3 / 108.08 = 19.05 -> 19 at a 19.8 in bin, 16 at 17.3 in (the side drives); the feeder 7.38 in long holds 1 a lane x 3
        const hh = r.hopper.holds;
        cases = append(cases, ["hopper_capacity", "holds:" ~ hh.total ~ " bin:" ~ hh.bin ~ " feeder:" ~ hh.feeder ~ " " ~ r.holdsCheck.line,
                    hh.bin == 16 && hh.feeder == 3 && r.holdsCheck.ok, "19 (bin 16 + feeder 3), >= preload 8"]);
        // capacity below the preload: a 1 in wall and one lane hold 1 + 1 = 2: the check must warn
        var hsLow = r.hs;
        hsLow.wall = 1 * inch;
        hsLow.lanes = 1;
        const hl = cxHopperCheck(cxHopperHolds(hsLow), cxConceptDefaults().preload);
        cases = append(cases, ["hopper_below_preload", hl.line, !hl.ok && cxHopperHolds(hsLow).total == 2, "2, WARNING under 8"]);
        // C1F: a piece wider than the bin's floor holds 0 there (by volume a bin 0.1 in narrower than the piece
        // held some); only the feeder's 3 are left
        var hsWide = r.hs;
        hsWide.binW = hsWide.piece - 0.1 * inch;
        const hw = cxHopperHolds(hsWide);
        cases = append(cases, ["hopper_piece_wider", "bin:" ~ hw.bin ~ " feeder:" ~ hw.feeder ~ " bin_by_volume:" ~ floor(0.6 * hw.vol / (PI / 6 * (hsWide.piece / inch) ^ 3)),
                    hw.bin == 0 && hw.binOut == 0 && hw.feeder == 3, "bin 0, feeder 3"]);
        // 12 weight: the bench robot, 99.5 lb with bumpers, weighs 99.5 - 14 - 13.01 = 72.49
        // by R103 (margin 42.51), OK; 133 lb with 14 of bumpers weighs 105.99, 9.01 under 115: a WARNING
        const mOk = cxMassCheck(lb, r.fs.bumperLb);
        cases = append(cases, ["mass_check", mOk.line, mOk.ok && abs(mOk.robot - 72.49) < 0.01, "OK (72.49 lb, 42.51 under 115)"]);
        const mNear = cxMassCheck(133, 14);
        cases = append(cases, ["mass_check_near", mNear.line, !mNear.ok && abs(mNear.margin - 9.01) < 0.01, "WARNING (105.99 lb, 9.01 under 115)"]);
        // 13 looks: each archetype's look stays on its envelope (within 0.5 in; the
        // frame's wheels reach the carpet), and no connector is owned by a body the concept deletes, so
        // every connector is still there once the envelopes are gone
        const lookArchs = [[r.frame, "frame"], [r.intake, "intake"], [r.hopper, "hopper"], [r.shooter, "shooter"]];
        for (var la in lookArchs)
        {
            const lo = lookOut(context, la[0], la[1] == "frame");
            cases = append(cases, ["look_on_envelope_" ~ la[1], "out_in:" ~ r4(lo / inch), lo <= 0.5 * inch, "<= 0.5"]);
        }
        var g = [];
        for (var a in r.archs)
            g = concatenateArrays([g, a.ghost == undefined ? [] : a.ghost]);
        const onGhost = size(evaluateQuery(context, qMateConnectorsOfParts(qUnion(g))));
        var connLines = 0;
        for (var l in r.lines)
            if (match(l, "conn .*").hasMatch)
                connLines += 1;
        cxDropGhosts(context, id + "ghostsRobot", r.archs);
        const left = size(evaluateQuery(context, qBodyType(qCreatedBy(id + "robot", EntityType.BODY), BodyType.MATE_CONNECTOR)));
        cases = append(cases, ["look_connectors_kept", "on_deleted:" ~ onGhost ~ " connectors:" ~ left ~ " conn_lines:" ~ connLines,
                    onGhost == 0 && left == connLines && connLines > 0, "0 on deleted bodies, one per conn line"]);
        // 14 the intake and hopper as rig pieces (pieces plan step 2), from the bench robot's own keys, 6 m the other side:
        // the same hand-off and hopper count lines as the template robot above, the mouth hold where the template's mouth is
        var pbD = cxRigDefaults();
        const pbFs = cxFrameKeys(d);
        pbD.length = d.length;
        pbD.width = d.width;
        pbD.elevator = undefined;
        pbD.arms = [];
        pbD.poses = ["stow", "intake"];
        pbD.shown = "intake";
        pbD.preload = d.preload;
        pbD.extMax = d.extMax;
        pbD.heightMax = d.heightMax;
        pbD.startMax = d.heightMax;
        pbD.intake = cxIntakeKeys(pbFs, d);
        const pbIn = cxShooterConn(cxShooterKeys(pbFs, d)).handoff_in;
        pbD.hopper = cxHopperKeys(pbFs, d, pbIn.p);
        pbD.hopper.meet = { "name" : "shooter.handoff_in", "joint" : "robot", "p" : pbIn.p, "z" : pbIn.z, "pose" : "intake" };
        const pbR = cxRigRobot(context, id + "pieces", pbD, transform(vector(0, -6, 0) * meter));
        const pbH = pbR.hopper.holds;
        cases = append(cases, ["pieces_hopper_capacity", "holds:" ~ pbH.total ~ " bin:" ~ pbH.bin ~ " feeder:" ~ pbH.feeder ~ " " ~ pbR.holdsCheck.line,
                    pbH.total == hh.total && pbH.bin == hh.bin && pbH.feeder == hh.feeder && pbR.holdsCheck.line == r.holdsCheck.line, "the template's: " ~ hh.total]);
        cases = append(cases, ["pieces_handoff_in", pbR.handoffs[0].line, pbR.handoffs[0].line == r.handoff.line, "the template's line"]);
        cases = append(cases, ["pieces_handoff_out", pbR.handoffs[1].line, pbR.handoffs[1].line == r.handoff2.line, "the template's line"]);
        const pbHold = pbR.intake.hold;
        const pbMouth = cxRigPlace(pbR.rig, cxRigAt(pbR.rig, "intake"), "intake.pivot") * pbHold.at;
        const pbWant = cxIntakeConn(r.ins, r.ins.intakeDeg).mouth.p;
        cases = append(cases, ["pieces_mouth_hold", "at_intake_in:" ~ inV(pbMouth) ~ " poses:" ~ pbHold.poses[0] ~ " links:" ~ size(pbR.links),
                    norm(pbMouth - pbWant) < 1e-6 * inch && size(pbHold.poses) == 1 && pbHold.poses[0] == "intake", "the template's mouth at intake, " ~ inV(pbWant)]);
        // 15 the shooter recipes (pieces plan step 3), from the bench robot's own shooter keys (3 lanes, axle -8,0,18.8,
        // hood 77, 50..86 every 5): the hood shooter's exits through its real hood joint, and a roller box's through its
        // pivot (20..120 every 20, past 90 out the back), equal the template's at every setting, named <exit>_<pose>@<deg>
        const rcSs = r.ss;
        const rcHood = cxHoodShooter("shooter", "robot", rcSs, cxHoodValues(rcSs, ["stow", "score"]), 8, ["score"]);
        const rcCmp = recipeVsTemplate(cxRigAdd(cxRig(), rcHood.joints[0]), rcHood, rcSs);
        cases = append(cases, ["recipe_hood_exits", rcCmp.text, rcCmp.ok && rcCmp.n == size(cxHoodSettings(rcSs)), "10 settings, the template's within 1e-6 in and 1e-6 deg"]);
        const rcEntry = cxShooterConn(rcSs).handoff_in;
        cases = append(cases, ["recipe_hood_entry_stow", "entry_in:" ~ inV(rcHood.entry.p) ~ " stow_hood_deg:" ~ r2(rcHood.joints[0].values.stow)
                    ~ " joint:" ~ rcHood.joints[0].name ~ " links:" ~ size(rcHood.links) ~ " plates:" ~ size(rcHood.plates),
                    norm(rcHood.entry.p - rcEntry.p) < 1e-6 * inch && norm(rcHood.entry.z - rcEntry.z) < 1e-9 && abs(rcHood.joints[0].values.stow - r.stowHood / degree) < 1e-9
                    && rcHood.joints[0].kind == "revolute" && norm(rcHood.joints[0].origin - rcSs.axle) < 1e-9 * inch && size(rcHood.links) == rcSs.motors,
                    "the template's handoff_in; stowed at the template's stow hood (86); the hood a revolute about the axle"]);
        var rbSs = r.ss;
        rbSs.kind = "rollers";
        rbSs.hood = 60 * degree;
        rbSs.hoodMin = 20 * degree;
        rbSs.hoodMax = 120 * degree;
        rbSs.hoodStep = 20 * degree;
        const rbBox = cxRollerBox("box", "robot", rbSs, { "stow" : 20, "score" : 60 }, 8, ["score"]);
        const rbRig = cxRigAdd(cxRig(), rbBox.joints[0]);
        const rbCmp = recipeVsTemplate(rbRig, rbBox, rbSs);
        const rbIn = cxShooterConn(rbSs).handoff_in;
        const rbAt = cxRigPlace(rbRig, cxRigAt(rbRig, "score"), rbBox.entry.joint);
        cases = append(cases, ["recipe_rollers_exits", rbCmp.text ~ " entry_at_score_in:" ~ inV(rbAt * rbBox.entry.p),
                    rbCmp.ok && rbCmp.n == 6 && norm(rbAt * rbBox.entry.p - rbIn.p) < 1e-6 * inch && norm(rbAt.linear * rbBox.entry.z - rbIn.z) < 1e-9,
                    "6 settings (20..120), the roller template's; the entry the template's handoff_in at 60"]);
        // a turret under the hood shooter, 30 deg left at score: every exit turned 30 about the turret's axis, and the
        // template's `arch turret` line printed for the reach search
        const tuJ = cxTurretOn("shooter", "robot", vector(-8 * inch, 0 * inch, rcSs.deck), [-200, 200], { "stow" : 0, "score" : 30 });
        const tuHood = cxHoodShooter("shooter", tuJ.name, rcSs, cxHoodValues(rcSs, ["stow", "score"]), 8, ["score"]);
        const tuRig = cxRigAdd(cxRigAdd(cxRig(), tuJ), tuHood.joints[0]);
        const tuSt = cxExitSettings(tuRig, tuHood.exits[0]);
        const tuRot = rotationAround(line(tuJ.origin, vector(0, 0, 1)), 30 * degree);
        var tuWorst = 0 * inch;
        for (var i = 0; i < size(tuSt); i += 1)
        {
            const ex = cxShooterExits(rcSs, cxHoodSettings(rcSs)[i]);
            for (var k = 0; k < size(ex); k += 1)
                tuWorst = max(tuWorst, norm(tuSt[i].ps[k] - tuRot * ex[k].p) + norm(tuSt[i].d - tuRot.linear * ex[k].d) * inch);
        }
        const tuL = cxTurretLines(tuRig, tuHood.exits, "stow");
        cases = append(cases, ["recipe_turret", "worst_in:" ~ r4(tuWorst / inch) ~ " " ~ (size(tuL) == 1 ? tuL[0] : "lines:" ~ size(tuL)),
                    tuWorst < 1e-6 * inch && size(tuL) == 1 && tuL[0] == "arch turret axis_in:-8,0,5 yaw_deg:30 travel_deg:-200..200 joint:shooter.turret pose:score",
                    "the exits turned 30 deg; arch turret axis_in:-8,0,5 yaw_deg:30 travel_deg:-200..200"]);
        for (var c in cases)
        {
            out = append(out, benchLine(c[0], c[1], c[2], c[3]));
            if (c[2])
                pass += 1;
        }
        cxSay(context, "bench archetypes cases_pass:" ~ pass ~ "/" ~ size(cases));
        for (var l in out)
            cxSay(context, l);
        for (var l in r.lines)
            cxSay(context, "bench robot " ~ l);
        for (var l in pbR.lines)
            cxSay(context, "bench pieces " ~ l);
    });

// =============================================================================================
// A RIG CONCEPT's inputs: a 26 x 26 frame, a two-stage GreyT cascade elevator, an arm on its carriage
// and a wrist on the arm's tip; poses stow, intake, l2, l3, l4. Every number ESTIMATED until a block is
// calibrated. A concept file merges its own numbers (targets, limits, values) over these.
// =============================================================================================
// The rig concept's defaults: a single-stage elevator with a claw on its carriage, on our 26 x 26 frame (an
// example layout for the blocks, not a recorded robot). `intake` is the stowed pose.
// - Elevator: GreyT cascade, one stage and the carriage; 37 in tubes, 2 X60 at 7.75:1 on 22T #25; travel 44.5 in.
// - Claw: on the carriage, 14 in from its pivot to the piece rollers; 1 X60 at 51.2:1 (arm_detail.fs's stock-belt
//   reduction), 6.5 in wide rollers. Detail recipe: featurescript/arm_detail.fs.
// - Poses: the claw's tip on each target; the lift puts the pivot at target - 14 sin(angle).
// ESTIMATED: every mass. Choose new numbers per game: these were sized for one game's targets.
export function cxRigDefaults() returns map
{
    const fs = cxFrameSpec(26 * inch, 26 * inch);
    var e = cxElevatorSpec(fs);
    e.base = vector(3 * inch, 0 * inch, 4 * inch);
    e.tubeLen = 37 * inch;
    e.carriageW = 18 * inch;
    e.carriageH = 13.5 * inch;
    e.travel = 44.5 * inch;
    e.ratio = 7.75;
    e.values = { "stow" : 0, "intake" : 0, "l2" : 26.6936, "l3" : 42.4436, "l4" : 44.025 };
    const car = cxElevatorConn(e).carriage.p;
    // the carriage connector is at (4, 0, 12.75): the claw's pivot 5.5 in ahead of it and 3.65 in up, (9.5, 0, 16.4)
    var arm = cxArmSpec("arm", "elevator.carriage", "elevator.lift", car + vector(5.5 * inch, 0 * inch, 3.65 * inch));
    arm.length = 14 * inch;
    arm.width = 5 * inch;
    arm.depth = 3 * inch;
    arm.effLen = 6 * inch;
    arm.effW = 6.5 * inch;
    arm.effH = 5 * inch;
    arm.lb = 4.1;                       // with effLb, arm_detail.fs's claw (8.1 lb, MEASURED in CAD)
    arm.effLb = 4;
    arm.ratio = 51.2;
    arm.range = [-60, 140];
    arm.stops = [-65, 145];
    arm.values = { "stow" : 136.8, "intake" : 136.8, "l2" : -53.26, "l3" : -53.26, "l4" : 55.77 };
    arm.exitPoses = ["l2", "l3", "l4"];
    // the claw plus its mount on the carriage (towers, gearbox, the X60): 7.87 lb in arm_detail.fs
    e.payloadLb = arm.lb + arm.effLb + 7.87;
    return { "length" : 26 * inch, "width" : 26 * inch, "poses" : ["stow", "intake", "l2", "l3", "l4"], "shown" : "stow", "elevator" : e,
            "arms" : [arm], "heightMax" : undefined, "extMax" : 18 * inch, "startMax" : 42 * inch, "bumperGap" : 1 * inch, "targets" : undefined,
            "targetTol" : 3 * inch, "targetDeg" : undefined, "targetDegTol" : PIECE_DEG_TOL, "alliance" : "red", "standX" : 0 * meter, "standY" : 0 * meter, "heading" : 0 * degree };
}

// the joint bench's rig: an elevator, an arm on its carriage and a wrist on the arm's tip; the bench's
// cases are worked on it, so it stays as it was when the concept defaults moved to the WCP layout
function cxRigFixture() returns map
{
    const fs = cxFrameSpec(26 * inch, 26 * inch);
    var e = cxElevatorSpec(fs);
    e.values = { "stow" : 0, "intake" : 0, "l2" : 10.38, "l3" : 26.13, "l4" : 45.36 };
    const car = cxElevatorConn(e).carriage.p;
    var arm = cxArmSpec("arm", "elevator.carriage", "elevator.lift", car + vector(1 * inch, 0 * inch, 0 * inch));
    arm.length = 16 * inch;
    arm.lb = 3.5;
    arm.values = { "stow" : 90, "intake" : 0, "l2" : 70.55, "l3" : 70.55, "l4" : 77.8 };
    var wrist = cxArmSpec("wrist", "arm.tip", "arm.pivot", arm.pivot + vector(arm.length, 0 * inch, 0 * inch));
    // a short wrist carrying the effector (8 x 6 x 5 in, its roller X44 in it): 1 lb beam, 3.5 lb effector with
    // a piece; X44 through the SS gearbox at 24:1
    wrist.length = 8 * inch;
    wrist.effLen = 8 * inch;
    wrist.effW = 6 * inch;
    wrist.effH = 5 * inch;
    wrist.lb = 1;
    wrist.effLb = 3.5;
    wrist.kind = "X44";
    wrist.ratio = 24;
    wrist.range = [-180, 90];
    wrist.stops = [-185, 95];
    wrist.values = { "stow" : -180, "intake" : -60, "l2" : -105.55, "l3" : -105.55, "l4" : -77.8 };
    wrist.exitPoses = ["l2", "l3", "l4"];
    arm.tipLb = wrist.lb + wrist.effLb + KRAKEN[wrist.kind].lb;
    e.payloadLb = arm.lb + KRAKEN[arm.kind].lb + arm.tipLb;
    return { "length" : 26 * inch, "width" : 26 * inch, "poses" : ["stow", "intake", "l2", "l3", "l4"], "shown" : "stow", "elevator" : e,
            "arms" : [arm, wrist], "heightMax" : undefined, "extMax" : 18 * inch, "startMax" : 42 * inch, "targets" : undefined,
            "targetTol" : 3 * inch, "targetDeg" : undefined, "targetDegTol" : 5, "alliance" : "red", "standX" : 0 * meter, "standY" : 0 * meter, "heading" : 0 * degree };
}

// =============================================================================================
// JOINT BENCH: the joint helper, the elevator, the arm and the turret on cases with known answers
// (worked by hand in the comments), then a rig robot built 6 m off the field's side whose bodies must sit
// where its link lines say. Each case prints "CX bench <case> ... PASS|FAIL".
// =============================================================================================
function near(a is number, b is number, tol is number) returns boolean
{
    return abs(a - b) <= tol;
}

annotation { "Feature Type Name" : "Cortex joint bench" }
export const cxJointBench = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
    }
    {
        var cases = [];
        const Y = vector(0, -1, 0);
        // 1 a chain: a lift on z at (4,0,5), an arm on -y at (6,0,16), a wrist at the arm's tip (26,0,16).
        // Lift 10, arm 90, wrist -90: the arm points up, the wrist forward again: its 8 in tip at (14,0,46)
        var rig = cxRig();
        rig = cxRigAdd(rig, cxJoint("e", "lift", "prismatic", "e.mount", "robot", vector(0, 0, 1), w(4, 0, 5), [0, 46], [-0.25, 46.5], { "a" : 10 }));
        rig = cxRigAdd(rig, cxJoint("arm", "pivot", "revolute", "e.carriage", "e.lift", Y, w(6, 0, 16), [-60, 120], [-65, 125], { "a" : 90 }));
        rig = cxRigAdd(rig, cxJoint("wrist", "pivot", "revolute", "arm.tip", "arm.pivot", Y, w(26, 0, 16), [-180, 90], [-185, 95], { "a" : -90 }));
        const va = cxRigAt(rig, "a");
        const tip = cxRigPlace(rig, va, "wrist.pivot") * w(34, 0, 16);
        const armTip = cxRigPlace(rig, va, "arm.pivot") * w(26, 0, 16);
        cases = append(cases, ["joint_chain_tip", "wrist_tip_in:" ~ inV(tip) ~ " arm_tip_in:" ~ inV(armTip),
                    norm(tip - w(14, 0, 46)) < 1e-6 * inch && norm(armTip - w(6, 0, 46)) < 1e-6 * inch, "14,0,46 and 6,0,46"]);
        // 2 followers. Cascade, 2 stages, 46 in: at 23 the stage is at 11.5. 3 stages, 60 in: at 30, 10 and 20.
        // Continuous, 3 stages, 60 in (20 a stage): at 50 the lower stage has risen 10, the upper 30; at 10, neither
        var e2 = cxElevatorSpec(cxFrameSpec(26 * inch, 26 * inch));
        const t2 = cxElevatorTables(e2);
        var e3 = e2;
        e3.stages = 3;
        e3.travel = 60 * inch;
        const t3 = cxElevatorTables(e3);
        var e3c = e3;
        e3c.rigging = "continuous";
        const t3c = cxElevatorTables(e3c);
        const fv = [cxInterp(t2[0], 23), cxInterp(t3[0], 30), cxInterp(t3[1], 30), cxInterp(t3c[0], 50), cxInterp(t3c[1], 50), cxInterp(t3c[0], 10), cxInterp(t3c[1], 10)];
        var fs = "";
        for (var v in fv)
            fs ~= r4(v) ~ "/";
        cases = append(cases, ["joint_followers", fs, near(fv[0], 11.5, 1e-9) && near(fv[1], 10, 1e-9) && near(fv[2], 20, 1e-9) && near(fv[3], 10, 1e-9)
                        && near(fv[4], 30, 1e-9) && near(fv[5], 0, 1e-9) && near(fv[6], 0, 1e-9), "11.5/10/20/10/30/0/0/"]);
        // 3 the lines as docs/cx_format.md's example prints them
        const ej = cxJoint("elevator", "lift", "prismatic", "elevator.mount", "robot", vector(0, 0, 1), w(-4, 0, 5), [0, 46], [-0.25, 46.5],
            { "stow" : 0, "intake" : 0, "l4" : 46 });
        const jl = cxJointLine(ej, ["stow", "intake", "l4"]);
        const lr = cxRigAdd(cxRig(), ej);
        const ll = cxLinkLine(lr, cxLink("elevator.carriage", "elevator.lift", w(-5, -6, 5), w(-3, 6, 13), 0));
        const sj = cxJointLine(cxFollower("elevator", "stage2", "prismatic", "elevator.mount", "robot", vector(0, 0, 1), w(-4, 0, 5), ej, [[0, 0], [46, 23]]),
            ["stow", "intake", "l4"]);
        cases = append(cases, ["joint_line", jl, jl == "joint name:elevator.lift kind:prismatic parent:elevator.mount parent_joint:robot axis:0,0,1 origin_in:-4,0,5 range:0..46 stops:-0.25..46.5 value:stow=0,intake=0,l4=46",
                    "the plan's example"]);
        cases = append(cases, ["joint_follower_line", sj, sj == "joint name:elevator.stage2 kind:prismatic parent:elevator.mount parent_joint:robot axis:0,0,1 origin_in:-4,0,5 range:0..23 stops:0..23 value:stow=0,intake=0,l4=23 follows:elevator.lift table:0:0,46:23",
                    "the plan's example (stops = range)"]);
        cases = append(cases, ["link_line", ll, ll == "link name:elevator.carriage joint:elevator.lift box_in:-1,-6,0,1,6,8", "box_in:-1,-6,0,1,6,8"]);
        // 4 the sweep: lift 0 -> 10 (20 steps of 0.5 in) with an arm 90 -> 0 (36 of 2.5 deg): capped at 24 steps, together
        var sr = cxRig();
        sr = cxRigAdd(sr, cxJoint("e", "lift", "prismatic", "e.mount", "robot", vector(0, 0, 1), w(0, 0, 5), [0, 46], [0, 46], { "a" : 0, "b" : 10 }));
        sr = cxRigAdd(sr, cxJoint("arm", "pivot", "revolute", "e.carriage", "e.lift", Y, w(0, 0, 10), [-60, 120], [-65, 125], { "a" : 90, "b" : 0 }));
        const sw = cxRigSweep(sr, "a", "b");
        const mid = sw[12];
        cases = append(cases, ["joint_sweep", "steps:" ~ (size(sw) - 1) ~ " mid_lift:" ~ r4(mid["e.lift"]) ~ " mid_arm:" ~ r4(mid["arm.pivot"]),
                    size(sw) == 25 && near(mid["e.lift"], 5, 1e-9) && near(mid["arm.pivot"], 45, 1e-9), "24 steps (capped), 5 in and 45 deg halfway"]);
        // 5 the elevator's drive: X60 at 5:1 on a 22T #25 (PD 1.757 in): 6065 / 5 x pi x 1.757 / 60 = 111.59 in/s at the
        // chain (WCP: 110), 223.18 at a two-stage cascade's carriage
        const dr = cxElevatorDrive(e2);
        cases = append(cases, ["elevator_free_speed", "chain_in_s:" ~ r4(dr.chainFree) ~ " carriage_in_s:" ~ r4(dr.free),
                    near(dr.chainFree, 111.5915, 0.001) && near(dr.free, 223.1830, 0.001), "111.5915 and 223.1830 (WCP: 110 at the chain)"]);
        // 6 overlap: 34 in tubes, 2 stages, 46 in: each moves 23 over the one below: 34 - 1 - 23 = 10 >= 6, the
        // carriage 34 - 1 - 8 - 23 = 2 in of room. At 60 in (30 each): 3 in of overlap and the carriage 5 in off: WARNING
        const o1 = cxElevatorOverlap(e2);
        var eLong = e2;
        eLong.travel = 60 * inch;
        const o2 = cxElevatorOverlap(eLong);
        cases = append(cases, ["elevator_overlap", o1.line, o1.ok && near(o1.stage / inch, 10, 1e-9) && near(o1.carriage / inch, 2, 1e-9), "OK (10, room 2)"]);
        cases = append(cases, ["elevator_overlap_short", o2.line, !o2.ok && near(o2.stage / inch, 3, 1e-9) && near(o2.carriage / inch, -5, 1e-9), "WARNING (3, room -5)"]);
        // 7 holding: 2 X60 x (7.157 / 374.38 x 80 A) x 5 / 0.8785 in / 2 (cascade) = 342.69 N = 77.04 lbf at the
        // carriage against 10 + 2 + 3.5 / 2 = 13.75 lb: 5.60x
        const h1 = cxElevatorHold(e2);
        var eHeavy = e2;
        eHeavy.payloadLb = 40;
        eHeavy.motors = 1;
        const h2 = cxElevatorHold(eHeavy);
        cases = append(cases, ["elevator_hold", h1.line, h1.ok && near(h1.hold, 77.04, 0.01) && near(h1.margin, 5.603, 0.001), "OK (77.04 lbf, 5.603x)"]);
        cases = append(cases, ["elevator_hold_weak", h2.line, !h2.ok, "WARNING (1 X60, 40 lb: 38.52 / 43.75)"]);
        // 8 a move against a constant force and no speed limit: 1 m at 2 m/s^2 takes 2 x sqrt(0.5 / 1) = 1.4142 s
        const mt = cxMoveTime(1, 1, 1e9, 2, 1e9, 0);
        const et = cxElevatorTime(e2, 0, 46);
        cases = append(cases, ["move_time", "t_s:" ~ r4(mt.t) ~ " elevator_0_46_s:" ~ r4(et.t),
                    near(mt.t, 1.4142, 0.01) && et.ok && et.t > 46 / dr.free, "1.4142; the elevator slower than its free speed (0.2061 s)"]);
        // 9 the arm's gravity, level: 20 in beam 4 lb, 6 in effector 3 lb at 17 in: 9.80665 x 0.45359 x (4 x 0.254 +
        // 3 x 0.4318) = 10.28 N*m against 1 X60 x 1.5294 x 60 = 91.76: 8.92x
        const fr = cxFrameSpec(26 * inch, 26 * inch);
        var a1 = cxArmSpec("arm", "frame.mount", "robot", w(0, 0, 30));
        a1.effLen = 6 * inch;
        a1.effW = 4 * inch;
        a1.effH = 4 * inch;
        a1.effLb = 3;
        a1.values = { "a" : 0, "b" : 90 };
        const ar = cxRigAdd(cxRig(), cxArmJoint(a1));
        const aq = cxArmTorque(ar, a1, [cxRigSweep(ar, "a", "b")]);
        cases = append(cases, ["arm_torque", aq.line, aq.ok && near(aq.torque, 10.2816, 0.001) && near(aq.margin, 8.9248, 0.001), "OK (10.2816 N*m, 8.9248x)"]);
        // 10 an arm on the frame at (11,0,8), 10 in, swept from 90 down to -60: its tip ends at (16,0,-0.66), through
        // the front bumper (x 13..16.25, z 1.5..6) and the floor
        const ob = cxObstacles(fr);
        var a2 = cxArmSpec("arm", "frame.mount", "robot", w(11, 0, 8));
        a2.length = 10 * inch;
        a2.values = { "up" : 90, "down" : -60 };
        const ar2 = cxRigAdd(cxRig(), cxArmJoint(a2));
        const r2s = cxReach(ar2, cxArmLinks(a2), cxRigSweep(ar2, "up", "down"), ob);
        cases = append(cases, ["arm_sweep_bumper", reachText(r2s) ~ reachVerdict(r2s, 12 * inch, 0 * inch), r2s.bumper < 0 && r2s.floor < 0, "bumper < 0, floor < 0 (a WARNING)"]);
        // 11 the same arm high up, (10,0,30), 90 -> 0: clear of everything; its beam's corner (10 in out, 1 in off the
        // centre line) reaches 10 + sqrt(10^2 + 1^2) - 13 = 7.05 in past the frame at 5.7 deg (7.0449 at the 7.5 deg step:
        // 90 deg in 24 steps of 3.75)
        var a3 = a2;
        a3.pivot = w(10, 0, 30);
        a3.values = { "up" : 90, "down" : 0 };
        const ar3 = cxRigAdd(cxRig(), cxArmJoint(a3));
        const r3s = cxReach(ar3, cxArmLinks(a3), cxRigSweep(ar3, "up", "down"), ob);
        cases = append(cases, ["arm_sweep_clear", reachText(r3s) ~ reachVerdict(r3s, 12 * inch, 0 * inch), r3s.bumper > 0 && r3s.frame > 0 && r3s.floor > 0 && near(r3s.front, 7.0449, 0.001),
                    "all > 0, front 7.0449 (OK)"]);
        // 12 angles: 122 is past the range (-60..120) but inside the stops (125); 130 is past the stops
        var a4 = a1;
        a4.values = { "p" : 122, "q" : 130, "r" : 45 };
        const g1 = cxArmAngle(a4, "p");
        const g2 = cxArmAngle(a4, "q");
        const g3 = cxArmAngle(a4, "r");
        cases = append(cases, ["arm_angle", g1.line ~ " | " ~ g2.line ~ " | " ~ g3.line, !g1.ok && !g2.ok && g3.ok && match(g1.line, ".*outside the range").hasMatch
                        && match(g2.line, ".*past the hard stops").hasMatch, "122 outside the range, 130 past the stops, 45 OK"]);
        // 13 the turret: the target straight behind (180) is inside +-200 (OK, -180: the first of the two found); with +-90 the nearer end is 90
        // (a tie goes to the upper end) and the target is 90 deg outside; 30 inside +-90
        const tt = { "travelMin" : -200 * degree, "travelMax" : 200 * degree };
        const tn = { "travelMin" : -90 * degree, "travelMax" : 90 * degree };
        const y1 = cxTurretYaw(tt, 180 * degree);
        const y2 = cxTurretYaw(tn, 180 * degree);
        const y3 = cxTurretYaw(tn, 30 * degree);
        cases = append(cases, ["turret_yaw", y1.line ~ " | " ~ y2.line ~ " | " ~ y3.line, y1.ok && near(abs(y1.yaw / degree), 180, 1e-6) && !y2.ok && near(y2.yaw / degree, 90, 1e-6)
                        && y3.ok && near(y3.yaw / degree, 30, 1e-6), "-180 OK; 90 WARNING (90 outside); 30 OK"]);
        // 14 a rig robot built (the bench's rig fixture, at l4): the carriage, the arm's beam and the wrist's effector
        // bodies sit where their links say; the parts' masses add up
        var dd = cxRigFixture();
        dd.shown = "l4";
        const rr = cxRigRobot(context, id + "rig", dd, transform(vector(0, 6, 0) * meter));
        const shown = cxRigAt(rr.rig, "l4");
        var worst = 0 * inch;
        var checked = 0;
        const Tb = transform(vector(0, 6, 0) * meter);
        for (var p in rr.parts)
            if (p.joint != "robot" && p.lb > 0)
            {
                // placement, not size: the centre of the body's box inside the bounds of all its joint's links, 1 in slack
                // (the looks reach past the envelopes; drawn-only parts, lb 0, are skipped)
                const got = evBox3d(context, { "topology" : p.q, "tight" : true });
                var cs = [];
                for (var l in rr.links)
                    if (l.joint == p.joint)
                        for (var c in corners(l.c1, l.c2))
                            cs = append(cs, Tb * (cxRigPlace(rr.rig, shown, l.joint) * c));
                var o = inf * inch;
                if (size(cs) > 0)
                {
                    const want = boundsOf(cs);
                    o = 0 * inch;
                    for (var i = 0; i < 3; i += 1)
                    {
                        const mid = (got.minCorner[i] + got.maxCorner[i]) / 2;
                        o = max(o, max(want[0][i] - 1 * inch - mid, mid - (want[1][i] + 1 * inch)));
                    }
                }
                worst = max(worst, o);
                checked += 1;
            }
        cases = append(cases, ["rig_bodies_on_links", "bodies:" ~ checked ~ " worst_out_in:" ~ r4(worst / inch), checked > 0 && worst < 1e-4 * inch,
                    "every moving body's centre inside its joint's links (1 in slack)"]);
        var lbs = 0;
        for (var p in rr.parts)
            lbs += p.lb;
        // frame 55 + bumpers 14 + elevator 4 + 3.5 + 2 + 2 X60 (2.4) + arm 3.5 + X60 + wrist 1 + 3.5 + X44 (0.75) = 90.85
        cases = append(cases, ["rig_mass", r2(lbs) ~ " lb", near(lbs, 90.85, 0.01), "90.85 lb with bumpers"]);
        var nl = 0;
        for (var l in rr.lines)
            if (match(l, "joint .*").hasMatch)
                nl += 1;
        cases = append(cases, ["rig_joint_lines", "joints:" ~ nl, nl == 4, "4 (lift, stage2, arm, wrist)"]);
        // 15 a robot with a turret, the HUB 30 deg to its left: the shooter turns 30 deg at score and its exits with it;
        // the hopper still meets it (fed at yaw 0)
        var td = { "pose" : CxPose.SCORE, "length" : 26 * inch, "width" : 26 * inch, "lanes" : 1, "hood" : 60 * degree, "hoodMin" : 50 * degree, "hoodMax" : 70 * degree,
            "hoodStep" : 10 * degree, "stowDeg" : 100 * degree, "intakeDeg" : -20 * degree, "heightMax" : cxConceptDefaults().heightMax, "extMax" : cxConceptDefaults().extMax,
            "preload" : cxConceptDefaults().preload };
        var ssT = cxShooterSpec(cxFrameSpec(26 * inch, 26 * inch), 1);
        ssT.axle = vector(ssT.axle[0], ssT.axle[1], 15 * inch);
        td.axleZ = 15 * inch;
        td.turret = cxTurretSpec(ssT);
        td.yawWant = 30 * degree;
        const tr = cxRobot(context, id + "turretRobot", td, transform(vector(0, -6, 0) * meter));
        const ex = cxShooterExits(tr.ss, 60 * degree)[0];
        const dturn = tr.turretT.linear * ex.d;
        const turn = atan2(dturn[1], dturn[0]);
        cases = append(cases, ["turret_exits_turn", "exit_yaw_deg:" ~ r4(turn / degree) ~ " " ~ tr.turret.check.line ~ " " ~ tr.handoff2.line,
                    near(turn / degree, 30, 1e-6) && tr.turret.check.ok && tr.handoff2.ok, "30, OK, the hopper hand-off OK"]);
        // 16 a move swept. A 10 in arm on the frame at (0,0,30) swung from 90 down to -30 past a
        // fixed post (x 5..6, y -1..1, up to z 30): the beam runs into it (a WARNING naming the pair); 120 deg in 24 steps
        // of 5 (not 48 of 2.5)
        var sa = cxArmSpec("arm", "frame.mount", "robot", w(0, 0, 30));
        sa.length = 10 * inch;
        sa.values = { "up" : 90, "down" : -30, "over" : 125 };
        const srig = cxRigAdd(cxRig(), cxArmJoint(sa));
        const post = cxLink("post.p", "robot", w(5, -1, 0), w(6, 1, 30), 0);
        const s1 = cxSweepMove(srig, concatenateArrays([cxArmLinks(sa), [post]]), "up", "down", ob, 18 * inch, undefined);
        cases = append(cases, ["sweep_link_clash", s1.line, !s1.ok && s1.link < 0 && s1.pair == "arm.beam/post.p" && s1.steps == 24, "WARNING arm.beam/post.p < 0, 24 steps"]);
        // the same arm with the post moved out of reach (x 15..16): clear; the beam's 2 in depth tilts a corner out to
        // x 10cos5 + sin5 = 10.0490 at the 5 deg step (17), so 4.9510 in, not 5
        const far = cxLink("post.p", "robot", w(15, -1, 0), w(16, 1, 30), 0);
        const s2 = cxSweepMove(srig, concatenateArrays([cxArmLinks(sa), [far]]), "up", "down", ob, 18 * inch, undefined);
        cases = append(cases, ["sweep_link_clear", s2.line, s2.ok && s2.pair == "arm.beam/post.p" && near(s2.link, 4.951, 0.001) && s2.linkAt == 17, "OK, link clear 4.951 in at step 17"]);
        // a wrist on the arm's tip, overlapping the arm's beam by 1 in, and the arm's own motor block over its pivot:
        // parent and child, both skipped; the least pair left is the wrist to the motor: the wrist's back corner (9 in out,
        // 1 in under) at 50 deg (step 8) is at (6.551, 36.250), 6.228 in from the motor's corner (2, 32)
        var sw2 = cxArmSpec("wrist", "arm.tip", "arm.pivot", w(10, 0, 30));
        sw2.length = 4 * inch;
        sw2.values = { "up" : 0, "down" : 0 };
        const srig2 = cxRigAdd(srig, cxArmJoint(sw2));
        const motor = cxLink("arm.motor", "robot", w(-2, -2, 28), w(2, 2, 32), 0);
        const s3 = cxSweepMove(srig2, concatenateArrays([cxArmLinks(sa), cxArmLinks(sw2), [motor]]), "up", "down", ob, 18 * inch, undefined);
        cases = append(cases, ["sweep_skips_parent", s3.line, s3.pair == "wrist.beam/arm.motor" && s3.ok && near(s3.link, 6.228, 0.001) && s3.linkAt == 8, "OK, pair wrist.beam/arm.motor 6.228 in at step 8"]);
        // an elevator's own stages and carriage nest by construction: skipped; its carriage to an arm on the frame is not
        const se = cxElevatorSpec(fr);
        const serig = cxRigAdd(cxRigAdd(cxRigAdd(cxRig(), cxElevatorJoints(se)[0]), cxElevatorJoints(se)[1]), cxArmJoint(sa));
        const carr = cxLink("elevator.carriage", "elevator.lift", w(0, 0, 0), w(1, 1, 1), 0);
        const st2 = cxLink("elevator.stage2_r", "elevator.stage2", w(0, 0, 0), w(1, 1, 1), 0);
        const basel = cxLink("elevator.base_r", "robot", w(0, 0, 0), w(1, 1, 1), 0);
        const beam = cxArmLinks(sa)[0];
        cases = append(cases, ["sweep_skips_elevator", "stage2/carriage:" ~ cxSkipPair(serig, st2, carr) ~ " base/stage2:" ~ cxSkipPair(serig, basel, st2)
                    ~ " carriage/arm:" ~ cxSkipPair(serig, carr, beam),
                    cxSkipPair(serig, st2, carr) && cxSkipPair(serig, basel, st2) && !cxSkipPair(serig, carr, beam), "true true false"]);
        // 125 deg is past the range (120) but inside the stops (125): the sweep names the joint and the step
        const s4 = cxSweepMove(srig, cxArmLinks(sa), "up", "over", ob, 18 * inch, undefined);
        cases = append(cases, ["sweep_joint_range", s4.line, !s4.ok && !s4.jointOk && match(s4.joint, "arm\\.pivot:.*past_range.*").hasMatch,
                    "WARNING arm.pivot past_range"]);
        // the held piece's axis. An arm on -y at -53.26 deg holding the piece 26.25 deg up from its beam: the
        // piece points 27.01 deg below level, forward. At 55.77 deg the piece would point 82.02 deg above level: let go
        // downward, it points 82.02 deg below level and back (x -cos 82.02 = -0.1388)
        const pr = cxRigAdd(cxRig(), cxJoint("arm", "pivot", "revolute", "frame.mount", "robot", Y, w(0, 0, 20), [-60, 140], [-65, 145],
                    { "low" : -53.26, "high" : 55.77 }));
        const pLow = cxPieceAxis(cxRigPlace(pr, cxRigAt(pr, "low"), "arm.pivot"), 26.25);
        const pHigh = cxPieceAxis(cxRigPlace(pr, cxRigAt(pr, "high"), "arm.pivot"), 26.25);
        const belowLow = asin(max(-1, min(1, -pLow[2]))) / degree;
        const belowHigh = asin(max(-1, min(1, -pHigh[2]))) / degree;
        cases = append(cases, ["place_piece_axis", "low:" ~ dV(pLow) ~ " below_deg:" ~ r2(belowLow) ~ " high:" ~ dV(pHigh) ~ " below_deg:" ~ r2(belowHigh),
                    near(belowLow, 27.01, 0.01) && pLow[0] > 0 && near(belowHigh, 82.02, 0.01) && near(pHigh[0], -0.1388, 0.0005),
                    "27.01 below forward; 82.02 below, x -0.1388"]);
        // a piece let go short: its leading end 2.6 in short along its way and 2.74 in off its
        // line (a placing concept at L2) passes 2.74 in from the target with a 6.7 in gap; with none, the tip is 3.777 in off
        const r0 = cxReleaseOff(w(0, 0, 0), vector(1, 0, 0), w(2.6, 0, -2.74), 0 * inch);
        const r1 = cxReleaseOff(w(0, 0, 0), vector(1, 0, 0), w(2.6, 0, -2.74), 6.7 * inch);
        const r2g = cxReleaseOff(w(0, 0, 0), vector(1, 0, 0), w(9, 0, 0), 6.7 * inch);
        cases = append(cases, ["release_short", "no_gap_off_in:" ~ r4(r0.off / inch) ~ " gap_off_in:" ~ r4(r1.off / inch) ~ " along_in:" ~ r4(r1.along / inch)
                    ~ " past_gap_off_in:" ~ r4(r2g.off / inch),
                    near(r0.off / inch, 3.7773, 0.001) && near(r1.off / inch, 2.74, 0.001) && near(r1.along / inch, 2.6, 0.001) && near(r2g.off / inch, 2.3, 0.001),
                    "3.7773; 2.74 after 2.6; 2.3 past the gap"]);
        // 2 the joint's profile caps on its line; none, no field
        var ja = cxArmSpec("arm", "frame.mount", "robot", w(0, 0, 20));
        ja.values = { "low" : -53.26, "high" : 55.77 };
        const jl0 = cxJointLine(cxArmJoint(ja), ["low", "high"]);
        ja.accel = 600;
        ja.vel = 1000;
        const jl1 = cxJointLine(cxArmJoint(ja), ["low", "high"]);
        cases = append(cases, ["joint_accel", jl1, !match(jl0, ".*accel:.*").hasMatch && match(jl1, ".* accel:600 vel:1000.*").hasMatch,
                    "accel:600 vel:1000 when given, nothing when not"]);
        // 3 the hold the arm's pieceDeg makes: at the place pose (-53.26 deg) the piece leaves 27.01 deg below level, so its
        // way at home is 26.25 deg off the beam, (0.8969, 0, 0.4423), from the tip (20, 0, 20); at 55.77 it would point up,
        // so a hold made there turns half round: (-0.8969, 0, -0.4423)
        ja.length = 20 * inch;
        ja.pieceDeg = 26.25;
        ja.exitPoses = ["low"];
        const hlo = cxHoldLines(pr, ja, ["low", "high"]);
        ja.exitPoses = ["high"];
        const hh = cxHoldLines(pr, ja, ["low", "high"]);
        cases = append(cases, ["hold_line", hlo[0] ~ " | " ~ hh[0], size(hlo) == 1 && match(hlo[0], "hold arch:arm joint:arm\\.pivot at_in:20,0,20 dir:0\\.8969,0,0\\.4423 ends:front speed:1 poses:low,high").hasMatch
                    && match(hh[0], ".* dir:-0\\.8969,0,-0\\.4423 .*").hasMatch, "at_in:20,0,20 dir:0.8969,0,0.4423; turned: -0.8969,0,-0.4423"]);
        // TELESCOPE: a 2-stage cascade slide, 30 in, on a 24 in arm pivoting at (-10,0,12) on the frame,
        // lying along the arm (tilt 90: home axis +x). 1 its joint rides on the arm's: parent_joint arm.pivot, axis +x
        var ta = cxArmSpec("arm", "frame.mount", "robot", w(-10, 0, 12));
        ta.length = 24 * inch;
        ta.lb = 0;
        ta.values = { "a" : 0, "b" : 0, "up" : 90 };
        var tel = cxElevatorSpec(fr);
        tel.name = "tele";
        tel.parentJoint = "arm.pivot";
        tel.base = w(-10, 0, 12);
        tel.tilt = 90 * degree;
        tel.travel = 30 * inch;
        tel.values = { "a" : 0, "b" : 20, "up" : 30 };
        const tj = cxElevatorJoints(tel);
        var trig = cxRigAdd(cxRig(), cxArmJoint(ta));
        for (var tjj in tj)
            trig = cxRigAdd(trig, tjj);
        const tl = cxJointLine(tj[0], ["a", "b", "up"]);
        cases = append(cases, ["tele_joint", tl, match(tl, ".* parent_joint:arm\\.pivot .*").hasMatch && norm(tj[0].axis - vector(1, 0, 0)) < 1e-9
                    && tj[1].parentJoint == "arm.pivot", "parent_joint:arm.pivot axis 1,0,0; its stage on arm.pivot too"]);
        // 2 the arm up (90) and the slide out 30: a point 24 in out along the arm at home (14,0,12) goes to the pivot
        // + (0,0,24 + 30) = (-10,0,66); the stage, at half the travel (cascade), carries a point there to (-10,0,51)
        const tvu = cxRigAt(trig, "up");
        const tp = cxRigPlace(trig, tvu, "tele.lift") * w(14, 0, 12);
        const ts = cxRigPlace(trig, tvu, "tele.stage2") * w(14, 0, 12);
        cases = append(cases, ["tele_place", "carriage_point_in:" ~ inV(tp) ~ " stage_point_in:" ~ inV(ts),
                    norm(tp - w(-10, 0, 66)) < 1e-6 * inch && norm(ts - w(-10, 0, 51)) < 1e-6 * inch, "-10,0,66 and -10,0,51"]);
        // 3 what rides out on the slide counts where it is: 10 lb centred 11 in out (a box (0,-1,11)..(2,1,13)), the arm
        // level. Retracted 10 x 0.45359 x 9.80665 x 0.2794 = 12.43 N*m; out 20 in (31 in): 35.03 N*m; the arm alone 0.
        // On an arm the slide's hold takes its whole load, 10 + 2 + 3.5 / 2 = 13.75 lb (standing on the robot at 90
        // deg it would be about 0)
        const load = cxLink("tele.load", "tele.lift", w(0, -1, 11), w(2, 1, 13), 10);
        const tq0 = cxArmTorqueCarrying(trig, ta, [[cxRigAt(trig, "a")]], [load]);
        const tq1 = cxArmTorqueCarrying(trig, ta, [cxRigSweep(trig, "a", "b")], [load]);
        const tqa = cxArmTorque(trig, ta, [cxRigSweep(trig, "a", "b")]);
        var onRobot = tel;
        onRobot.parentJoint = "robot";
        cases = append(cases, ["tele_arm_torque", "in_nm:" ~ r4(tq0.torque) ~ " out_nm:" ~ r4(tq1.torque) ~ " alone_nm:" ~ r4(tqa.torque)
                    ~ " hold_on_arm_lb:" ~ r4(cxElevatorDrive(tel).loadLb) ~ " on_robot_lb:" ~ r4(cxElevatorDrive(onRobot).loadLb),
                    near(tq0.torque, 12.428, 0.002) && near(tq1.torque, 35.025, 0.002) && near(tqa.torque, 0, 1e-9)
                    && near(cxElevatorDrive(tel).loadLb, 13.75, 1e-9) && near(cxElevatorDrive(onRobot).loadLb, 0, 1e-9),
                    "12.428, 35.025, 0; 13.75 lb on the arm, 0 on the robot"]);
        // 3b what is fixed on the arm's own joint but is not the arm's own part counts too (a telescope's base rails
        // and lift motors; found left out in a dry run): 2 lb of rails centred 17 in out, the arm level,
        // 2 x 0.45359 x 9.80665 x 0.4318 = 3.8415 N*m; the arm's own beam link on the same joint is armOwn's, not twice
        const rail = cxLink("tele.stage1_r", "arm.pivot", w(-10, -1, 11), w(24, 1, 13), 2);
        const ownBeam = cxLink("arm.beam", "arm.pivot", w(-10, -1, 11), w(14, 1, 13), 4);
        const tqb = cxArmTorqueCarrying(trig, ta, [[cxRigAt(trig, "a")]], [rail, ownBeam]);
        cases = append(cases, ["tele_base_on_arm", "rails_nm:" ~ r4(tqb.torque), near(tqb.torque, 3.8415, 0.002),
                    "3.8415 (the rails, not the arm's own beam again)"]);
        // the default tolerance is the arrival limit, not a seated piece's slack: 12 deg off a 35 deg
        // slope (past CORAL's 11.2 deg slack) and 20 off a vertical peg both place; 30 deg off does not
        cases = append(cases, ["place_tol_arrival", "off12:" ~ cxPieceAngleOk(23, 35, PIECE_DEG_TOL) ~ " off20:" ~ cxPieceAngleOk(70, 90, PIECE_DEG_TOL)
                    ~ " off30:" ~ cxPieceAngleOk(60, 90, PIECE_DEG_TOL),
                    cxPieceAngleOk(23, 35, PIECE_DEG_TOL) && cxPieceAngleOk(70, 90, PIECE_DEG_TOL) && !cxPieceAngleOk(60, 90, PIECE_DEG_TOL),
                    "true true false"]);
        // 4 a whole rig robot with the telescope in its arm chain (arms: [arm, telescope]), 12 m off the field's side:
        // its slide's joint and arch ride on arm.pivot, its hold carries the whole load, and nothing fails
        var ta2 = ta;
        ta2.lb = 4;
        ta2.values = { "in" : 0, "out" : 0, "up" : 90 };
        var tel2 = tel;
        tel2.values = { "in" : 0, "out" : 30, "up" : 30 };
        const tdd = { "length" : 26 * inch, "width" : 26 * inch, "poses" : ["in", "out", "up"], "shown" : "up", "elevator" : undefined,
            "arms" : [ta2, tel2], "heightMax" : undefined, "extMax" : 60 * inch, "startMax" : 42 * inch, "targets" : undefined,
            "targetTol" : 3 * inch, "targetDeg" : undefined, "targetDegTol" : PIECE_DEG_TOL, "alliance" : "red", "standX" : 0 * meter,
            "standY" : 0 * meter, "heading" : 0 * degree };
        const trr = cxRigRobot(context, id + "teleRig", tdd, transform(vector(0, 12, 0) * meter));
        var teleJoint = false;
        var teleArch = false;
        var teleHold = false;
        var teleFail = 0;
        for (var l in trr.lines)
        {
            teleJoint = teleJoint || match(l, "joint name:tele\\.lift .*parent_joint:arm\\.pivot .*").hasMatch;
            teleArch = teleArch || match(l, "arch tele .*on_joint:arm\\.pivot.*").hasMatch;
            teleHold = teleHold || match(l, "check tele hold .*along:worst.*").hasMatch;
            if (match(l, ".*\\bFAIL\\b.*").hasMatch)
                teleFail += 1;
        }
        cases = append(cases, ["tele_rig", "lines:" ~ size(trr.lines) ~ " joint:" ~ teleJoint ~ " arch:" ~ teleArch ~ " hold:" ~ teleHold ~ " fail:" ~ teleFail,
                    teleJoint && teleArch && teleHold && teleFail == 0, "the slide's joint and arch on arm.pivot, its hold along:worst, 0 FAIL"]);
        // 5 the holds a pieceDeg makes, one per way the piece leaves: an arm on the robot, the piece along the beam
        // (pieceDeg 0), placing at a (+30: the beam, and so the piece, points up) and b (-30: down). The piece must leave
        // downward, so a is held turned 180 and b as is; the non-exit pose s goes with the first exit pose, a. A drop
        // tolerance at b (40 deg, d.dropTol) prints on b's line only (found in a dry run: every hold had one way)
        var fa = cxArmSpec("fa", "frame.mount", "robot", w(0, 0, 20));
        fa.values = { "s" : 0, "a" : 30, "b" : -30 };
        fa.pieceDeg = 0;
        fa.exitPoses = ["a", "b"];
        const frig = cxRigAdd(cxRig(), cxArmJoint(fa));
        const fh = cxRigHolds(frig, fa, ["s", "a", "b"]);
        const fl = cxHoldLinesDrop(frig, fa, ["s", "a", "b"], { "b" : 40 });
        const flipOk = size(fh) == 2 && fh[0].deg == 180 && fh[0].poses == ["s", "a"] && fh[1].deg == 0 && fh[1].poses == ["b"]
            && size(fl) == 2 && match(fl[0], ".* poses:s,a").hasMatch && match(fl[1], ".* poses:b tilt_max_deg:40").hasMatch;
        cases = append(cases, ["hold_flip", "holds:" ~ size(fh) ~ (size(fh) == 2 ? " deg:" ~ fh[0].deg ~ "/" ~ fh[1].deg : "") ~ " lines:" ~ size(fl),
                    flipOk, "180 for s,a; 0 for b, tilt_max_deg:40 on b only"]);
        // 5b release and held points on any joint (pieces plan step 1): the arm fa with a slide sl.lift beside it. An exit
        // at fa's tip (20 in out), aimed by fa itself through 0 and 90 at pose a: (20,0,20) along x, then (0,0,40) up.
        // An exit on the slide, 6 in up its carriage, 2 lanes 6 in apart, at pose b (the slide at 30): (-8,+-3,40) up,
        // 8 m/s, so a shot. A hold on the slide prints its own joint
        const exRig = cxRigAdd(frig, cxJoint("sl", "lift", "prismatic", "frame.side", "robot", vector(0, 0, 1), w(-8, 0, 4), [0, 30], [0, 30],
                    { "s" : 0, "a" : 10, "b" : 30 }));
        const exTip = cxExit("tip", "fa.pivot", w(20, 0, 20), vector(1, 0, 0), 1, 1, undefined, ["a"], { "joint" : "fa.pivot", "values" : [0, 90] });
        const exTop = cxExit("top", "sl.lift", w(-8, 0, 10), vector(0, 0, 1), 8, 2, 6 * inch, ["b"], undefined);
        const exTs = cxExitSettings(exRig, exTip);
        const exSs = cxExitSettings(exRig, exTop);
        const exTl = cxExitLines(exTop);
        const exHl = cxHoldLine("sl", cxHoldOn("sl.lift", "coral", w(-8, 0, 10), vector(0, 0, 1), undefined, "front", 1, ["b"]));
        const exOk = size(exTs) == 2 && exTs[0].setting == "tip_a@0" && exTs[1].setting == "tip_a@90"
            && norm(exTs[0].ps[0] - w(20, 0, 20)) < 1e-6 * inch && norm(exTs[1].ps[0] - w(0, 0, 40)) < 1e-6 * inch && norm(exTs[1].d - vector(0, 0, 1)) < 1e-9
            && size(exSs) == 1 && exSs[0].setting == "top_b" && size(exSs[0].ps) == 2
            && norm(exSs[0].ps[0] - w(-8, -3, 40)) < 1e-6 * inch && norm(exSs[0].ps[1] - w(-8, 3, 40)) < 1e-6 * inch
            && exTl[0] == "arch exit name:top joint:sl.lift lanes:2 aim:none" && match(exTl[1], "hold arch:top joint:sl\\.lift .* kind:shot").hasMatch
            && match(exHl, "hold arch:sl joint:sl\\.lift piece:coral at_in:-8,0,10 dir:0,0,1 ends:front .*poses:b").hasMatch;
        cases = append(cases, ["exit_any_joint", "tip:" ~ (size(exTs) == 2 ? inV(exTs[0].ps[0]) ~ "/" ~ inV(exTs[1].ps[0]) : "?") ~ " top:"
                    ~ (size(exSs) == 1 ? inV(exSs[0].ps[0]) ~ "/" ~ inV(exSs[0].ps[1]) : "?") ~ " marker:" ~ exTl[0],
                    exOk, "tip 20,0,20 / 0,0,40; top -8,-3,40 / -8,3,40; shot; the slide's hold on sl.lift"]);
        // 6 a concept's own parts and piece path: a 1 lb box fixed on the robot prints its link, and a handoff from a point
        // on the slide (0,0,20) to one fixed at (31,0,20): out (the slide at 30, the arm level) they are 1 in apart (OK
        // within 2), in they are 31 apart (WARNING)
        var xdd = tdd;
        xdd.extras = [{ "name" : "box", "joint" : "robot", "c1" : w(-12, -6, 2), "c2" : w(-8, 6, 6), "lb" : 1 }];
        const hf = { "joint" : "tele.lift", "p" : w(0, 0, 20), "z" : vector(1, 0, 0) };
        const ht = { "joint" : "robot", "p" : w(31, 0, 20), "z" : vector(1, 0, 0) };
        xdd.handoffs = [{ "name" : "feed", "from" : hf, "to" : ht, "pose" : "out", "gap" : 2 * inch, "deg" : 10 },
                        { "name" : "feed", "from" : hf, "to" : ht, "pose" : "in", "gap" : 2 * inch, "deg" : 10 }];
        // 7 sheet parts: a 10 x 5 in, 1/8 in polycarbonate plate tilted 45 deg, 50 in2 x 0.125 x 0.0433 = 0.27 lb; a roller
        // stack (two 2 in rollers 3 in apart, 6 in between its side plates) gives two side plates and two rollers
        const st = cxRollerStack("st", "robot", w(-10, 0, 30), vector(1, 0, 0), vector(0, 0, 1), 6, [[0, 0, 2], [3, 0, 2]], 0.5, 0.25, "aluminum");
        xdd.plates = append(st.plates, { "name" : "chute", "joint" : "robot", "origin" : w(-12, 0, 20), "xDir" : normalize(vector(1, 0, 1)),
                    "normal" : normalize(vector(-1, 0, 1)), "outline" : [[0, -2.5], [10, -2.5], [10, 2.5], [0, 2.5]], "thick" : 0.125, "material" : "polycarb" });
        xdd.rollers = st.rollers;
        const xr = cxRigRobot(context, id + "extraRig", xdd, transform(vector(0, 18, 0) * meter));
        var xLink = false;
        var xOut = false;
        var xIn = false;
        var xStart = false;
        var xPlate = false;
        var xStack = 0;
        var xRollBox = false;
        for (var l in xr.lines)
        {
            xPlate = xPlate || match(l, "plate name:chute joint:robot material:polycarb thick_in:0.125 flat_in:10x5 area_in2:50 lb:0.27 .*").hasMatch;
            if (match(l, "(plate name:st_(left|right) .*flat_in:6x3 .*|link name:roller\\.st_roller[12] .*)").hasMatch)
                xStack += 1;
            // a roller's box is the cylinder's: 2 in round its axle, 6 in along it, not padded at its ends
            xRollBox = xRollBox || match(l, "link name:roller\\.st_roller1 joint:robot box_in:-11,-3,29,-9,3,31 .*").hasMatch;
            xStart = xStart || match(l, "envelope pose:in .*start_height.*").hasMatch;
            xLink = xLink || match(l, "link name:custom\\.box joint:robot .*lb:1").hasMatch;
            xOut = xOut || match(l, "handoff feed pose:out gap_in:1 .* OK").hasMatch;
            xIn = xIn || match(l, "handoff feed pose:in gap_in:31 .*WARNING.*").hasMatch;
        }
        cases = append(cases, ["rig_extras_handoffs", "link:" ~ xLink ~ " out_ok:" ~ xOut ~ " in_warn:" ~ xIn ~ " start_at_in:" ~ xStart,
                    xLink && xOut && xIn && xStart, "the box's link; out 1 in OK; in 31 in WARNING; no stow pose: the start checks at in"]);
        cases = append(cases, ["rig_roller_box", "st_roller1 box -11,-3,29,-9,3,31:" ~ xRollBox, xRollBox, "true (the axle's ends not padded)"]);
        cases = append(cases, ["rig_plates", "chute:" ~ xPlate ~ " stack_lines:" ~ xStack ~ " side_plates_in:" ~ inV(st.plates[0].origin) ~ "/" ~ inV(st.plates[1].origin),
                    xPlate && xStack == 4 && norm(st.plates[0].origin - w(-10, -3.25, 30)) < 1e-6 * inch && norm(st.plates[1].origin - w(-10, 3, 30)) < 1e-6 * inch,
                    "chute 10x5, 50 in2, 0.27 lb; 2 side plates 6x3 (rollers 5 x 2 + 0.5 round) and 2 roller links; plates from y -3.25 and 3"]);
        var out = [];
        var pass = 0;
        for (var c in cases)
        {
            out = append(out, benchLine(c[0], c[1], c[2], c[3]));
            if (c[2])
                pass += 1;
        }
        cxSay(context, "bench joints cases_pass:" ~ pass ~ "/" ~ size(cases));
        for (var l in out)
            cxSay(context, l);
        for (var l in rr.lines)
            cxSay(context, "bench rig " ~ l);
        for (var l in tr.lines)
            if (match(l, "(arch turret|check turret|joint|link|poses).*").hasMatch)
                cxSay(context, "bench turret " ~ l);
        for (var l in trr.lines)
            cxSay(context, "bench tele " ~ l);
    });
