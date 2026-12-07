FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");

// Cortex concept archetypes (docs/concept_plan.md, step 3, 2026-12-05). One Feature Studio:
//   cxFrame     - swerve frame block (26 x 26 in MK5n by default, any size), deck, bumper envelope
//   cxIntake    - over-the-bumper roller intake on a pivot, poses stow / intake, Kraken X44 roller
//   cxShooter   - hooded flywheel, `lanes` pieces wide, Kraken X60 slot(s), its exits at every hood
//                 setting across its range
//   cxHopper    - hopper / indexer: bin, floor rollers (X60), near-upright feeder (X60) into the shooter;
//                 pieces held (Phase A part 1)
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
// mass and no materials, so every mass stays ESTIMATED.

// --- Krakens (team rule: X60 and X44 only) ----------------------------------------------------
// free_rpm: cortex/calc/motors.py (ReCalc Motor.ts L326-339, L396-409). r: housing radius measured
// on FRCDesignLib's models (motors.fs bench, docs/capabilities.md). lb: X44 0.75 (FRCDesignLib's
// WCP-0941 properties); X60 1.2 ESTIMATED. len (face to back cap) ESTIMATED.
const KRAKEN = {
        "X60" : { "free_rpm" : 6065, "r" : 1.3479, "len" : 2.6, "lb" : 1.2 },
        "X44" : { "free_rpm" : 7757, "r" : 0.9739, "len" : 2.3, "lb" : 0.75 }
    };

// a motor beside a wall, as the detail builds it (Phase C part 2): the wall's 1/4 in plate, a 1 in belt gap, a
// 1/4 in motor plate, the motor, and 1/4 in to the frame perimeter. The bins were sized for a motor flat on
// the wall (0.5 in), which leaves no belt gap: the detailed hopper couldn't fit in 26 in.
const SIDE_DRIVE = 0.25 + 1.0 + 0.25 + 0.25;

// the hood's inside radius from the axle: the wheel's radius plus what is left of the piece after the squeeze
// (Phase C part 2: the archetype had 0.85 piece, a 49 % squeeze on a 4 in wheel; the detail warned)
export function cxHoodR(s is map) returns ValueWithUnits
{
    return s.wheelR + (1 - (s.squeeze == undefined ? 0.2 : s.squeeze)) * s.piece;
}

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

function cxName(context is Context, q is Query, n is string)
{
    setProperty(context, { "entities" : q, "propertyType" : PropertyType.NAME, "value" : n });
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

// --- looks (Phase C part 1, 2026-12-07) -------------------------------------------------------
// What each archetype is drawn as, KrayonCAD's way: rails, modules, rollers, see-through walls,
// flywheels, a hood arc. The envelope bodies still carry every number (mass, centre of mass, boxes,
// connectors are pure math); an archetype returns the envelope bodies its look replaces as `ghost`,
// and the concept deletes them once its lines are printed (cxDropGhosts). Its `look` is everything
// left to see; the concept moves it with the envelope. One appearance per subsystem, in every concept.
// Proportions of the MK5n, battery and roboRIO are ESTIMATED (drawn only; the numbers are the frame's).
const LOOK = {
        "frame" : { "rgb" : [0.74, 0.76, 0.80], "a" : 1, "name" : "silver" },
        "wheel" : { "rgb" : [0.10, 0.10, 0.11], "a" : 1, "name" : "black" },
        "bumper_red" : { "rgb" : [0.85, 0.12, 0.12], "a" : 1, "name" : "red" },
        "bumper_blue" : { "rgb" : [0.12, 0.32, 0.85], "a" : 1, "name" : "blue" },
        "battery" : { "rgb" : [0.25, 0.25, 0.27], "a" : 1, "name" : "dark_grey" },
        "electronics" : { "rgb" : [0.15, 0.55, 0.30], "a" : 1, "name" : "green" },
        "intake" : { "rgb" : [1.00, 0.55, 0.10], "a" : 1, "name" : "orange" },
        "storage" : { "rgb" : [0.20, 0.70, 0.85], "a" : 1, "name" : "teal" },
        "storageWall" : { "rgb" : [0.20, 0.70, 0.85], "a" : 0.25, "name" : "teal_see_through" },
        "shooter" : { "rgb" : [0.55, 0.35, 0.85], "a" : 1, "name" : "violet" },
        "turret" : { "rgb" : [0.95, 0.78, 0.15], "a" : 1, "name" : "yellow" },
        "motor" : { "rgb" : [0.22, 0.22, 0.24], "a" : 1, "name" : "charcoal" },
        "generic" : { "rgb" : [0.95, 0.45, 0.70], "a" : 0.6, "name" : "pink_see_through" }
    };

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
// FRAME. Detail recipe: frame_26x26.fs (rails 2x1 on edge, not joined at the corners) + four SDS
// MK5n from FRCDesignLib (pinned in docs/pins.md) fastened to its corner connectors, layout B at
// back-left (decisions.md); inserted into subsystem assemblies as a sub-assembly. Bumpers by hand.
// s: length, width (frame perimeter), bottom (rail bottom), deck (top everything mounts on),
//    bumperDepth (out from the frame perimeter), bumperBottom, bumperHeight, lb (no bumpers), bumperLb
// Connectors: mount (deck centre), front (front edge of the deck, mid width).
// =============================================================================================
export function cxFrameSpec(length, width) returns map
{
    // bumper: within the pack's limits for REBUILT (rules.yaml: depth <= 4.0 in, zone 2.5 to 5.75 in
    // filled); 2.5 in padding + 3/4 in backing. Masses ESTIMATED: drive base with MK5n, battery and
    // electronics 55 lb, bumpers 14 lb.
    return { "length" : length, "width" : width, "bottom" : 1 * inch, "deck" : 5 * inch,
            "bumperDepth" : 3.25 * inch, "bumperBottom" : 1.5 * inch, "bumperHeight" : 4.5 * inch,
            "lb" : 55, "bumperLb" : 14, "alliance" : "red" };
}

// The frame drawn: four 2x1 rails on edge (frame_26x26.fs: centre lines 0.5 in in, 8.5 in short, not
// joined), a belly pan with the corners cut for the modules, an MK5n block at each corner (top plate on
// the rails, a housing up to the deck, a 4 in wheel), two 2x1 deck rails on the side rails (the level
// the mechanisms stand on), the battery lying flat at the back and the roboRIO at the front on the
// belly pan. ESTIMATED: MK5n wheel 2.625 in in from each frame edge, plate 5.25 in square, housing
// 2 in radius; battery 7.13 x 6.57 x 3.01 in (a 12 V 18 Ah SLA); roboRIO 5.9 x 5.75 x 1.4 in.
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
            fCuboid(context, cid, { "corner1" : vector(sx * L / 2, sy * W / 2, b - inch), "corner2" : vector(sx * (L / 2 - 5.5 * inch), sy * (W / 2 - 5.5 * inch), b + inch) });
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
            wheels = append(wheels, lCyl(context, id + ("wheel" ~ tag), wc - vector(0 * inch, 0.75 * inch, 0 * inch), wc + vector(0 * inch, 0.75 * inch, 0 * inch), 2 * inch,
                        "Concept MK5n " ~ tag ~ " wheel", "wheel"));
        }
    const z = b + 0.125 * inch;
    const battery = lBox(context, id + "battery", vector(-L / 2 + 1.25 * inch, -3.565 * inch, z), vector(-L / 2 + 7.82 * inch, 3.565 * inch, z + 3.01 * inch),
        "Concept battery (12 V)", "battery");
    const rio = lBox(context, id + "rio", vector(L / 2 - 7.15 * inch, -2.875 * inch, z), vector(L / 2 - 1.25 * inch, 2.875 * inch, z + 1.4 * inch),
        "Concept roboRIO", "electronics");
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
// Detail recipe: intake_low_shooter.fs is the pattern (side plates with 1.125 in bearing holes,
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
    // ESTIMATED until calibrated: pivot 1.5 in behind the frame front and 9 in up (Cerebellum's
    // big_shooter), 10 in arm, 2 in roller, 2 in less than the frame's width; 9 lb with motors;
    // roller X44 16T:30T 1.875:1 (low_shooter's measured drive); pivot X60 45:1.
    return { "frontX" : frame.length / 2, "width" : frame.width - 2 * inch, "pivot" : vector(frame.length / 2 - 1.5 * inch, 0 * inch, 9 * inch),
            "reach" : 10 * inch, "rollerD" : 2 * inch, "stowDeg" : 100 * degree, "intakeDeg" : -20 * degree,
            "deck" : frame.deck, "piece" : 5.91 * inch, "handoffBack" : 2 * inch, "lb" : 9,
            "rollerReduction" : 1.875, "pivotReduction" : 45,
            // the side rails under the towers' feet (2x1 on edge, centre lines 0.5 in in: frame_26x26.fs), Phase C part 2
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

export function cxIntake(context is Context, id is Id, s is map, pose is CxPose) returns map
{
    const a = pose == CxPose.INTAKE ? s.intakeDeg : s.stowDeg;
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
    return { "name" : "intake", "parts" : parts, "owner" : towers[1], "conn" : c, "lines" : lines, "clear" : sweep.clear, "stowOut" : stowOut,
            "ghost" : moving, "look" : concatenateArrays([lookMoving, towers, [axle, mRoller.q, mPivot.q]]) };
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
// s: lanes, piece, axle (Vector, y 0), wheelR, squeeze (fraction of the piece; the hood at cxHoodR), hood (pose setting), hoodMin, hoodMax, hoodStep,
//    deck, motors (X60 count), reduction (motor : wheel), lb
// Connectors: mount (on the deck under the axle), pivot (the hood's axis), handoff_in, exit1..n.
// =============================================================================================
export function cxShooterSpec(frame is map, lanes is number) returns map
{
    // inputs. Still big_shooter's (Cerebellum robots/big_shooter/robot.py): the axle 8 in behind
    // 6 lb + 2.5 lb a lane with motors.
    return { "lanes" : lanes, "piece" : 5.91 * inch, "axle" : vector(-8 * inch, 0 * inch, 18.8 * inch), "wheelR" : 2 * inch,
            "hood" : 77 * degree, "hoodMin" : 50 * degree, "hoodMax" : 86 * degree, "hoodStep" : 5 * degree,
            "deck" : frame.deck, "motors" : lanes >= 3 ? 4 : 2, "reduction" : lanes >= 3 ? 1.333 : 1.5, "lb" : 6 + 2.5 * lanes,
            "squeeze" : 0.2 };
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

// one exit per lane at hood angle `hood`, robot frame: { p, d }
export function cxShooterExits(s is map, hood is ValueWithUnits) returns array
{
    const c = cos(hood);
    const sn = sin(hood);
    const out = 3 * inch;
    const up = 0.4 * s.piece;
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
    var c = { "mount" : conn(vector(s.axle[0], 0 * inch, s.deck), vector(1, 0, 0), vector(0, 0, 1)),
        "pivot" : conn(s.axle, vector(cos(s.hood), 0, sin(s.hood)), vector(0, -1, 0)),
        "handoff_in" : conn(s.axle + vector(-r * sqrt(0.5), 0 * inch, -r * sqrt(0.5)), vector(0, 1, 0), vector(-1, 0, 1)) };
    const exits = cxShooterExits(s, s.hood);
    for (var k = 0; k < size(exits); k += 1)
        c["exit" ~ (k + 1)] = conn(exits[k].p, cross(vector(0, 0, 1), exits[k].d), exits[k].d);
    return c;
}

// the hood plate's corners (x-z, robot frame) at angle a: its top for the height check
export function hoodTop(s is map, a is ValueWithUnits) returns ValueWithUnits
{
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
    // about the axle at the envelope plate's radius (cxHoodR), from its exit tangent (hood + 90 deg)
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
// HOPPER / INDEXER (Phase A part 1, 2026-12-05). A bin on the deck between the intake and the
// shooter, open at the front where the intake feeds it; a floor belt carries pieces back to a feeder
// that leans back `lean` from vertical and lifts them, one per lane, into the shooter's handoff_in.
// Capacity is the pack's own method (games/rebuilt_2026/estimates.yaml fuel_per_trip): the bin's
// volume x 0.6 random packing / one piece's volume, plus the pieces standing in the feeder.
// KrayonCAD was looked at for this and not used (docs/krayoncad.md); its Spindexer's inputs (piece,
// count, spacing, heights) are the same idea.
// Detail recipe: bin sides 1/16 in polycarbonate on 1x1 tube; floor of 2 in rollers (or a belt) on
// 1/2 in hex shafts in WCP-0783 bearings (pins.md), driven by the X44 slot through a belt (cxMotor
// places it, FRCShaper belt card); feeder: two 1/4 in side plates at `lean` with stacked 2 in
// rollers or a belt run per lane, X60 at its pilot; cxFasteners for every plate joint. REBUILT
// (rules.yaml): the hopper must empty by hand unpowered, and no pinch points on the piece's path.
// s: piece, lanes, inletX (handoff_in), deck, binW, wall, feederX (piece centre at the feeder's
//    foot), lean, feederLen (foot to top, along the feeder), rollerD, floorReduction,
//    feederReduction, lb, facing (1: inlet at the front; -1: the hopper turned round)
// Connectors: mount (bin floor centre), handoff_in (the inlet, piece moving back), feeder (the
//   feeder's foot, z along it), handoff_out (the feeder's top, piece moving up it).
// =============================================================================================
export function cxHopperSpec(frame is map, lanes is number) returns map
{
    // meets the shooter's handoff_in (feederX, feederLen below are for a hopper on its own).
    // ESTIMATED: inlet 2 in behind the frame front (the intake's handoff_out); bin as wide as the
    // frame less the floor X60 and 1/2 in each side, 10 in walls; feeder X60 3:1; 8 lb.
    return { "piece" : 5.91 * inch, "lanes" : lanes, "inletX" : frame.length / 2 - 2 * inch, "deck" : frame.deck,
            "binW" : frame.width - 2 * (SIDE_DRIVE + KRAKEN.X60.len) * inch, "wall" : 10 * inch,
            "feederX" : -frame.length / 2 + 5.75 * inch, "lean" : 6 * degree, "feederLen" : 7.38 * inch,
            "rollerD" : 2 * inch, "floorReduction" : 3, "feederReduction" : 3, "lb" : 8, "facing" : 1 };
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
// plus whole pieces standing in each lane of the feeder
export function cxHopperHolds(s is map) returns map
{
    const one = PI / 6 * (s.piece / inch) ^ 3;
    const binLen = max((s.inletX - (s.feederX + (s.piece + inch) / 2)) / inch, 0);
    const vol = binLen * (s.binW / inch) * (s.wall / inch);
    const inBin = floor(0.6 * vol / one);
    const inFeeder = s.lanes * floor(s.feederLen / s.piece);
    return { "bin" : inBin, "feeder" : inFeeder, "total" : inBin + inFeeder, "vol" : vol, "binLen" : binLen };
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
    const mFloor = cxMotorBody(context, id + "mFloor", "X60", "hopper floor", vector(back + 2 * inch, hw + t, s.deck + 1.5 * inch), vector(0, 1, 0));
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
            ~ " holds:" ~ h.total ~ " bin_holds:" ~ h.bin ~ " feeder_holds:" ~ h.feeder ~ " facing:" ~ s.facing ~ " mass_lb:" ~ r2(s.lb)];
    lines = append(lines, motorLine("hopper", "floor", "X60", 1, s.floorReduction, s.rollerD / inch));
    lines = append(lines, motorLine("hopper", "feeder", "X60", 1, s.feederReduction, s.rollerD / inch));
    return { "name" : "hopper", "parts" : parts, "owner" : walls[0], "conn" : c, "lines" : lines, "holds" : h,
            "ghost" : [floorQ, feeder], "look" : lk };
}

// =============================================================================================
// GENERIC BLOCK (Phase C part 2, 2026-12-07): any mechanism the library has no archetype for yet (an
// arm, an elevator, a climber, a second intake...). A box per pose and connectors per pose, its mass
// and its motors, so the concept's checks (envelope, mass, centre of mass, hand-offs, rate's motor
// lines, the field flight on the footprint) run on day one; then it becomes an archetype (the guide's
// "add a block": a spec function, a build returning this same map, CX lines, a bench case).
// s: name (one word, its CX name), box ([min, max] robot frame, in), boxAt ({ "SCORE" : [min, max],
//    "STOW" : ..., "INTAKE" : ... }: a moving block's box per pose, falling back to box),
//    conn ({ name : conn(p, x, z) }), connAt ({ pose : { name : conn } }, falling back to conn),
//    lb (ESTIMATED unless said), motors ([{ "role", "kind", "count", "reduction", "outD" }]),
//    travel (optional text: what moves and how far, e.g. "pivot 0..110 deg" or "lift 0..30 in"),
//    note (optional: what it stands for)
// Connectors: whatever s gives; hand-offs to and from them through the concept's `handoffs`.
// =============================================================================================
export function cxEnvelope(context is Context, id is Id, s is map, pose is CxPose) returns map
{
    const key = toString(pose);
    const bx = (s.boxAt != undefined && s.boxAt[key] != undefined) ? s.boxAt[key] : s["box"];
    if (bx == undefined)
        throw regenError("cxEnvelope " ~ s.name ~ ": give box or boxAt." ~ key);
    const cn = (s.connAt != undefined && s.connAt[key] != undefined) ? s.connAt[key] : (s.conn == undefined ? {} : s.conn);
    fCuboid(context, id + "box", { "corner1" : bx[0], "corner2" : bx[1] });
    const q = cxLook(context, qCreatedBy(id + "box", EntityType.BODY), "Generic block " ~ s.name ~ (s.note == undefined ? "" : " (" ~ s.note ~ ")"), "generic");
    const motors = s.motors == undefined ? [] : s.motors;
    var motorLb = 0;
    for (var m in motors)
        motorLb += m.count * KRAKEN[m.kind].lb;
    const parts = cxMass(context, [q], s.lb, s.name);
    var lines = ["arch " ~ s.name ~ " generic:yes pose:" ~ key ~ " box_in:" ~ inV(bx[0]) ~ "," ~ inV(bx[1])
            ~ " size_in:" ~ r4((bx[1][0] - bx[0][0]) / inch) ~ "x" ~ r4((bx[1][1] - bx[0][1]) / inch) ~ "x" ~ r4((bx[1][2] - bx[0][2]) / inch)
            ~ (s.travel == undefined ? "" : " travel:" ~ replace(s.travel, " ", "_"))
            ~ " mass_lb:" ~ r2(s.lb) ~ " (motors " ~ r2(motorLb) ~ " in it) look:" ~ LOOK.generic.name ~ " ESTIMATED"];
    for (var m in motors)
        lines = append(lines, motorLine(s.name, m.role, m.kind, m.count, m.reduction, m.outD == undefined ? 0 : m.outD));
    lines = append(lines, s.name ~ " gap archetype: a generic block (a box, its connectors and its motors); make it an archetype to detail it");
    return { "name" : s.name, "parts" : parts, "owner" : q, "conn" : cn, "lines" : lines, "generic" : true };
}

// the concept's generic blocks and the hand-offs that name them: d.extras ([spec, ...]) built at the pose,
// d.handoffs ([[label, "arch.conn", "arch.conn"], ...]) checked as the archetypes' own (gap half a piece, 45 deg)
function cxExtras(context is Context, id is Id, d is map, archs is array, piece is ValueWithUnits) returns map
{
    var all = archs;
    if (d.extras != undefined)
        for (var i = 0; i < size(d.extras); i += 1)
            all = append(all, cxEnvelope(context, id + ("extra" ~ i), d.extras[i], d.pose));
    var lines = [];
    if (d.handoffs != undefined)
    {
        var byName = {};
        for (var a in all)
            byName[a.name] = a;
        for (var h in d.handoffs)
        {
            const ends = [h[1], h[2]];
            var cs = [];
            for (var e in ends)
            {
                const dot = match(e, "([^.]+)\\.(.+)");
                if (!dot.hasMatch || byName[dot.captures[1]] == undefined || byName[dot.captures[1]].conn[dot.captures[2]] == undefined)
                    throw regenError("handoff " ~ h[0] ~ ": no connector " ~ e);
                cs = append(cs, byName[dot.captures[1]].conn[dot.captures[2]]);
            }
            lines = append(lines, cxHandoff(h[0], cs[0], cs[1], 0.5 * piece, 45 * degree).line);
        }
    }
    return { "archs" : all, "lines" : lines };
}

// =============================================================================================
// TURRET (Phase B part 2b, 2026-12-06). The hooded shooter (1 lane by default) on a ring that turns
// ring on an 8 in bearing, 3.95 in flywheel, 2 X60 28T:42T = 1.5:1, the hood on the flywheel axle,
// an X44 turning the ring. The shooter sits forward of the axis by r / sqrt 2 (r: wheel + half a
// piece) so its handoff_in is ON the axis: the piece comes up the middle of the ring and meets the
// wheel at any yaw. The ring's top is half a piece (and 1/4 in) under that point.
// Yaw: the turret's own angle, 0 firing along the robot's +x, kept within travelMin..travelMax; the
// concept aims it at the target from the stand and warns when the target is outside the travel.
// Detail recipe: the bearing and ring from FRCDesignLib (pin it: docs/pins.md), a 1/4 in plate deck
// on it carrying the shooter's side plates (cxShooter's recipe), the X44 with a VersaPlanetary and
// a 12T pinion on the ring gear (cxMotor), cxFasteners for the deck joints; FRCShaper revolute mate
// with the travel as limits.
// t: axis, ringR, ringT, ringZ (the ring's top), feedZ (handoff_in height), travelMin, travelMax,
//    yawReduction (motor : ring, ESTIMATED), lb (ring, deck, yaw motor; ESTIMATED), shooter (spec)
// Connectors: turret.mount (the ring's top on the axis), turret.axis (z up); the shooter's own, moved
//   with the turret.
// =============================================================================================
export function cxTurretSpec(frame is map, axis is Vector, axleZ is ValueWithUnits) returns map
{
    var ss = cxShooterSpec(frame, 1);
    const off = (ss.wheelR + ss.piece / 2) * sqrt(0.5);
    ss.axle = vector(off, 0 * inch, axleZ);
    const feedZ = axleZ - off;
    ss.deck = feedZ - ss.piece / 2 - 0.25 * inch;
    return { "axis" : vector(axis[0], axis[1], 0 * inch), "ringR" : 5 * inch, "ringT" : 0.5 * inch, "ringZ" : ss.deck, "feedZ" : feedZ,
            "travelMin" : -200 * degree, "travelMax" : 200 * degree, "yawReduction" : 100, "lb" : 3, "shooter" : ss };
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

// the turret angle that points at `want` (its own frame, 0 along the robot's +x) within the travel:
// the one nearest 0 when several are; outside the travel, the nearer end and a warning
export function cxTurretYaw(t is map, want is ValueWithUnits) returns map
{
    var best = undefined;
    for (var k = -2; k <= 2; k += 1)
    {
        const a = want + k * 360 * degree;
        if (a >= t.travelMin - 1e-6 * degree && a <= t.travelMax + 1e-6 * degree && (best == undefined || abs(a) < abs(best)))
            best = a;
    }
    const head = "check turret yaw_deg:";
    const travel = " travel_deg:" ~ r2(t.travelMin / degree) ~ ".." ~ r2(t.travelMax / degree);
    if (best != undefined)
        return { "ok" : true, "yaw" : best, "line" : head ~ r2(best / degree) ~ travel ~ " OK" };
    const toMin = abs(angleGap(want, t.travelMin));
    const toMax = abs(angleGap(want, t.travelMax));
    const yaw = toMin < toMax ? t.travelMin : t.travelMax;
    return { "ok" : false, "yaw" : yaw, "line" : head ~ r2(yaw / degree) ~ travel ~ " WARNING the target is " ~ r2(min(toMin, toMax) / degree)
                ~ " deg outside the travel: the robot must turn to aim" };
}

// ssPose: the shooter spec at this pose (its hood); yaw from cxTurretYaw
export function cxTurret(context is Context, id is Id, t is map, ssPose is map, yaw is ValueWithUnits) returns map
{
    const sh = cxShooter(context, id + "shooter", ssPose);
    var shBodies = [];
    for (var p in sh.parts)
        shBodies = append(shBodies, p.q);
    // how far the turret reaches from its axis as it turns (built on the axis, yaw 0)
    const bb = evBox3d(context, { "topology" : qUnion(shBodies), "tight" : true });
    var swing = 0 * inch;
    for (var x in [bb.minCorner[0], bb.maxCorner[0]])
        for (var y in [bb.minCorner[1], bb.maxCorner[1]])
            swing = max(swing, sqrt(x * x + y * y));
    const Tt = transform(t.axis) * rotationAround(line(vector(0, 0, 0) * inch, vector(0, 0, 1)), yaw);
    opTransform(context, id + "yaw", { "bodies" : qUnion(concatenateArrays([shBodies, lookOf(sh)])), "transform" : Tt });
    const ax = vector(t.axis[0], t.axis[1], t.ringZ);
    fCylinder(context, id + "ring", { "bottomCenter" : ax - vector(0 * inch, 0 * inch, t.ringT), "topCenter" : ax, "radius" : t.ringR + 0.5 * inch });
    const ring = qCreatedBy(id + "ring", EntityType.BODY);
    cxName(context, ring, "Concept turret ring");
    // the yaw X44 under the ring, on the side toward the robot's centre
    var inward = vector(-t.axis[0] / inch, -t.axis[1] / inch, 0);
    inward = norm(inward) < 1e-6 ? vector(1, 0, 0) : normalize(inward);
    const mYaw = cxMotorBody(context, id + "mYaw", "X44", "turret yaw", ax - vector(0 * inch, 0 * inch, t.ringT) + inward * (t.ringR + 1.5 * inch), vector(0, 0, -1));
    const parts = concatenateArrays([cxMass(context, [ring], t.lb - KRAKEN.X44.lb, "turret"), [mYaw]]);
    // the look: the ring (an annulus under the plate), the 1/4 in plate the shooter stands on, the
    // travel drawn as a thin arc on the ring's rim (a whole ring with a tick at each end when it spans
    // 360 deg or more) and a pointer on the plate along the turret's yaw
    const up = vector(0, 0, 1);
    const X = vector(1, 0, 0);
    var lk = [];
    lk = append(lk, lTube(context, id + "lookRing", ax - vector(0 * inch, 0 * inch, t.ringT), ax - vector(0 * inch, 0 * inch, 0.25 * inch), t.ringR + 0.5 * inch, t.ringR - inch,
                "Concept turret ring", "turret"));
    const plateQ = lCyl(context, id + "lookPlate", ax - vector(0 * inch, 0 * inch, 0.25 * inch), ax, t.ringR, "Concept turret plate", "turret");
    lk = append(lk, plateQ);
    const rimZ = ax - vector(0 * inch, 0 * inch, 0.25 * inch);
    lk = append(lk, lSector(context, id + "lookTravel", rimZ, up, X, t.ringR + 0.1 * inch, t.ringR + 0.5 * inch, t.travelMin, t.travelMax, 0.0625 * inch,
                "Concept turret travel " ~ r2(t.travelMin / degree) ~ ".." ~ r2(t.travelMax / degree) ~ " deg", "motor"));
    var ends = [["Min", t.travelMin], ["Max", t.travelMax]];
    for (var e in ends)
    {
        const tq = lBox(context, id + ("lookTick" ~ e[0]), rimZ + vector(t.ringR, -0.125 * inch, 0 * inch), rimZ + vector(t.ringR + 0.5 * inch, 0.125 * inch, 0.25 * inch),
            "Concept turret travel end " ~ r2(e[1] / degree) ~ " deg", "motor");
        opTransform(context, id + ("lookTickTurn" ~ e[0]), { "bodies" : tq, "transform" : rotationAround(line(ax, up), e[1]) });
        lk = append(lk, tq);
    }
    const ptr = lBox(context, id + "lookPointer", ax + vector(0 * inch, -0.125 * inch, 0 * inch), ax + vector(t.ringR, 0.125 * inch, 0.0625 * inch), "Concept turret yaw pointer", "motor");
    opTransform(context, id + "lookPointerTurn", { "bodies" : ptr, "transform" : rotationAround(line(ax, up), yaw) });
    lk = append(lk, ptr);
    lookMass(context, lk, t.lb - KRAKEN.X44.lb, "turret");
    lk = append(lk, mYaw.q);
    var shConn = {};
    for (var n in keys(sh.conn))
        shConn[n] = connAt(Tt, sh.conn[n]);
    var lines = ["arch turret axis_in:" ~ inV(ax) ~ " ring_d_in:" ~ r4(2 * t.ringR / inch) ~ " yaw_deg:" ~ r2(yaw / degree)
            ~ " travel_deg:" ~ r2(t.travelMin / degree) ~ ".." ~ r2(t.travelMax / degree) ~ " feed_in:" ~ inV(vector(t.axis[0], t.axis[1], t.feedZ))
            ~ " swing_r_in:" ~ r4(swing / inch) ~ " mass_lb:" ~ r2(t.lb)];
    lines = append(lines, motorLine("turret", "yaw", "X44", 1, t.yawReduction, 0));
    const shooter = mergeMaps(sh, { "conn" : shConn });
    return { "name" : "turret", "parts" : parts, "owner" : plateQ, "lines" : lines, "shooter" : shooter, "T" : Tt, "swing" : swing,
            "ghost" : [ring], "look" : lk,
            "conn" : { "mount" : conn(ax, vector(1, 0, 0), vector(0, 0, 1)), "axis" : conn(vector(t.axis[0], t.axis[1], t.feedZ), vector(1, 0, 0), vector(0, 0, 1)) } };
}

// storage under a turret: its top must stay under the ring (the turret turns over it)
function underRing(arch is string, top is ValueWithUnits, ringZ is ValueWithUnits) returns map
{
    const room = ringZ - 0.25 * inch - top;
    return { "ok" : room >= -0.001 * inch, "line" : "check " ~ arch ~ " turret_clear_in:" ~ r4(room / inch)
                ~ (room >= -0.001 * inch ? " OK" : " WARNING its top is " ~ r2(-room / inch) ~ " in into the turret's sweep: cut it down near the turret") };
}

// =============================================================================================
// SPINDEXER (Phase B part 2b). A drum on the belly pan under a turret: pieces drop in over its
// front (an opening in the wall where the intake hands off), its floor turns them round to a centre
// column, and a lifter in the column carries them up the turret's axis into the shooter.
// Capacity by the pack's method (estimates.yaml fuel_per_trip): the drum's annulus (outer wall to
// the centre column) x the layer's depth x 0.6 / one piece, plus whole pieces standing in the column.
// Under the TRENCH (22.25 in) the turret's ring sits about 8.8 in up, so the drum's floor has to be
// the belly pan (1.5 in), not the deck (5 in), to hold even one layer.
// Feed: the drum's X44 turns it (ESTIMATED 25:1: about 5 turns a second free); pieces reach the
// column at the drum's speed at one piece out from the column, one at a time (the rate budget's
// `spindexer drum`); the lifter is a feeder (X60 3:1, 2 in rollers, as the hopper's).
// Detail recipe: 1/4 in polycarbonate drum floor on a lazy-Susan bearing, 1/16 in polycarbonate wall,
// the X44 on a belt round the drum's rim (cxMotor, FRCShaper belt card), the column a 1x1 tube cage
// with 2 in rollers on 1/2 in hex (pins.md), cxFasteners throughout. REBUILT: empty by hand.
// R: 2.25 in inside the frame's side, so the drum's X44 (1.95 in across) beside the wall stays inside it
// (at 2 in it stuck 0.17 in out, Phase B part 2b).
// s: piece, centre, R (to the wall), floor, plate, top (wall top), colR, feedZ, inletX, deck,
//    drumReduction, lifterReduction, rollerD, lb
// Connectors: mount (the drum's floor, centre), handoff_in (the inlet, piece moving back), lifter
//   (the column's foot, z up), handoff_out (the column's top, on the turret's axis).
// =============================================================================================
export function cxSpindexerSpec(frame is map, centre is Vector, top is ValueWithUnits, feedZ is ValueWithUnits) returns map
{
    return { "piece" : 5.91 * inch, "centre" : vector(centre[0], centre[1], 0 * inch), "R" : frame.width / 2 - 2.25 * inch, "floor" : 1.5 * inch,
            "plate" : 0.25 * inch, "top" : top, "colR" : (5.91 * inch + 1 * inch) / 2, "feedZ" : feedZ, "inletX" : frame.length / 2 - 2 * inch,
            "deck" : frame.deck, "drumReduction" : 25, "lifterReduction" : 3, "rollerD" : 2 * inch, "lb" : 7 };
}

export function cxSpindexerHolds(s is map) returns map
{
    const one = PI / 6 * (s.piece / inch) ^ 3;
    const layer = max((s.top - s.floor - s.plate) / inch, 0);
    const area = PI * ((s.R / inch) ^ 2 - (s.colR / inch) ^ 2);
    const inDrum = layer * inch >= s.piece ? floor(0.6 * area * layer / one) : 0;
    const inColumn = floor((s.feedZ - s.floor - s.plate) / s.piece);
    return { "drum" : inDrum, "column" : inColumn, "total" : inDrum + inColumn, "layer" : layer, "area" : area };
}

export function cxSpindexerConn(s is map) returns map
{
    const c = s.centre;
    const z0 = s.floor + s.plate;
    return { "mount" : conn(c + vector(0 * inch, 0 * inch, z0), vector(1, 0, 0), vector(0, 0, 1)),
        "handoff_in" : conn(vector(s.inletX, c[1], s.deck + s.piece / 2), vector(0, 1, 0), vector(-1, 0, 0)),
        "lifter" : conn(c + vector(0 * inch, 0 * inch, z0 + s.piece / 2), vector(1, 0, 0), vector(0, 0, 1)),
        "handoff_out" : conn(c + vector(0 * inch, 0 * inch, s.feedZ), vector(1, 0, 0), vector(0, 0, 1)) };
}

export function cxSpindexer(context is Context, id is Id, s is map, ringZ is ValueWithUnits) returns map
{
    const c = s.centre;
    fCylinder(context, id + "floor", { "bottomCenter" : c + vector(0 * inch, 0 * inch, s.floor), "topCenter" : c + vector(0 * inch, 0 * inch, s.floor + s.plate), "radius" : s.R });
    fCylinder(context, id + "wall", { "bottomCenter" : c + vector(0 * inch, 0 * inch, s.floor), "topCenter" : c + vector(0 * inch, 0 * inch, s.top), "radius" : s.R + 0.125 * inch });
    fCylinder(context, id + "hole", { "bottomCenter" : c + vector(0 * inch, 0 * inch, s.floor - inch), "topCenter" : c + vector(0 * inch, 0 * inch, s.top + inch), "radius" : s.R });
    opBoolean(context, id + "shell", { "tools" : qCreatedBy(id + "hole", EntityType.BODY), "targets" : qCreatedBy(id + "wall", EntityType.BODY), "operationType" : BooleanOperationType.SUBTRACTION });
    fCylinder(context, id + "column", { "bottomCenter" : c + vector(0 * inch, 0 * inch, s.floor + s.plate), "topCenter" : c + vector(0 * inch, 0 * inch, s.feedZ), "radius" : s.colR + 0.125 * inch });
    const floorQ = qCreatedBy(id + "floor", EntityType.BODY);
    const wall = qCreatedBy(id + "wall", EntityType.BODY);
    const column = qCreatedBy(id + "column", EntityType.BODY);
    cxName(context, floorQ, "Concept spindexer drum floor");
    cxName(context, wall, "Concept spindexer wall");
    cxName(context, column, "Concept spindexer lifter column");
    // the drum's X44 upright beside its wall (side +y), the lifter's X60 on the column's back
    const mDrum = cxMotorBody(context, id + "mDrum", "X44", "spindexer drum", c + vector(0 * inch, s.R + 0.125 * inch + (KRAKEN.X44.r + 0.05) * inch, s.floor), vector(0, 0, 1));
    const mLift = cxMotorBody(context, id + "mLift", "X60", "spindexer lifter", c + vector(-s.colR - 0.125 * inch, 0 * inch, s.feedZ - 3 * inch), vector(-1, 0, 0));
    const own = [floorQ, wall, column];
    const parts = concatenateArrays([cxMass(context, own, s.lb - KRAKEN.X44.lb - KRAKEN.X60.lb, "spindexer"), [mDrum, mLift]]);
    // the look: the drum's floor and see-through wall stay; four 1.5 in vanes from the column to the
    // wall; the column as a see-through tube with the lifter's rollers (rollerD, every 3 in) up its back
    var lk = [cxLook(context, floorQ, "Concept spindexer drum floor", "storage"), cxLook(context, wall, "Concept spindexer wall", "storageWall")];
    const z0 = s.floor + s.plate;
    for (var k = 0; k < 4; k += 1)
    {
        const vq = lBox(context, id + ("lookVane" ~ k), c + vector(s.colR + 0.125 * inch, -0.125 * inch, z0), c + vector(s.R, 0.125 * inch, z0 + 1.5 * inch),
            "Concept spindexer vane " ~ (k + 1), "storage");
        opTransform(context, id + ("lookVaneTurn" ~ k), { "bodies" : vq, "transform" : rotationAround(line(c, vector(0, 0, 1)), (45 + 90 * k) * degree) });
        lk = append(lk, vq);
    }
    lk = append(lk, lTube(context, id + "lookColumn", c + vector(0 * inch, 0 * inch, z0), c + vector(0 * inch, 0 * inch, s.feedZ), s.colR + 0.125 * inch, s.colR,
                "Concept spindexer lifter column", "storageWall"));
    var n = 0;
    for (var z = z0 + s.piece / 2; z <= s.feedZ - s.rollerD / 2 + 1e-6 * inch; z += 3 * inch)
    {
        lk = append(lk, lCyl(context, id + ("lookLift" ~ n), c + vector(-s.colR + s.rollerD / 2, -s.piece / 2 + inch, z - c[2]), c + vector(-s.colR + s.rollerD / 2, s.piece / 2 - inch, z - c[2]),
                    s.rollerD / 2, "Concept spindexer lifter roller " ~ (n + 1), "storage"));
        n += 1;
    }
    lookMass(context, lk, s.lb - KRAKEN.X44.lb - KRAKEN.X60.lb, "spindexer");
    lk = concatenateArrays([lk, [mDrum.q, mLift.q]]);
    const h = cxSpindexerHolds(s);
    const deep = h.layer * inch >= s.piece;
    var lines = ["arch spindexer centre_in:" ~ inV(c) ~ " drum_d_in:" ~ r4(2 * s.R / inch) ~ " floor_in:" ~ r4(s.floor / inch) ~ " top_in:" ~ r4(s.top / inch)
            ~ " layer_in:" ~ r4(h.layer) ~ " column_d_in:" ~ r4(2 * s.colR / inch) ~ " holds:" ~ h.total ~ " drum_holds:" ~ h.drum ~ " column_holds:" ~ h.column
            ~ " mass_lb:" ~ r2(s.lb)];
    lines = append(lines, motorLine("spindexer", "drum", "X44", 1, s.drumReduction, 2 * (s.colR + s.piece / 2) / inch));
    lines = append(lines, motorLine("spindexer", "lifter", "X60", 1, s.lifterReduction, s.rollerD / inch));
    lines = append(lines, "check spindexer layer_in:" ~ r4(h.layer) ~ " piece_in:" ~ r4(s.piece / inch)
                ~ (deep ? " OK" : " WARNING less than one piece deep: the drum holds none"));
    const clear = underRing("spindexer", s.top, ringZ);
    lines = append(lines, clear.line);
    return { "name" : "spindexer", "parts" : parts, "owner" : floorQ, "conn" : cxSpindexerConn(s), "lines" : lines, "holds" : h, "deep" : deep, "clear" : clear,
            "ghost" : [column], "look" : lk };
}

// =============================================================================================
// running across the robot (width, not length) at the turret's x, which carries them sideways to a
// vertical chute under a corner turret; the chute lifts them up the turret's axis. The floor and
// the belt are on the belly pan (the turret's ring is about 8.8 in up under the TRENCH). Inside it,
// two hand-offs that turn the piece 90 deg (what a cross stage is for: allowed 90, not 45).
// Capacity: the bin (the belt's front to the inlet, wall to wall, floor to wall top) x 0.6 / one
// piece, plus whole pieces on the belt and standing in the chute.
// Detail recipe: as cxHopper's (rollers on 1/2 in hex, WCP-0783 bearings, polycarbonate walls), the
// cross belt a 2 in roller run on its own X44, the chute two 1/4 in plates with rollers and an X60.
// s: piece, inletX, deck, floor, plate, binW, top, crossX, side (+1: the chute at +y), feedY, feedZ,
//    rollerD, floorReduction, crossReduction, feederReduction, lb
// Connectors: mount, handoff_in, floor_out, cross_in, cross_out, feeder, handoff_out (the chute's top,
//   on the turret's axis).
// =============================================================================================
export function cxCrossSpec(frame is map, feed is Vector, feedZ is ValueWithUnits, top is ValueWithUnits) returns map
{
    return { "piece" : 5.91 * inch, "inletX" : frame.length / 2 - 2 * inch, "deck" : frame.deck, "floor" : 1.5 * inch, "plate" : 0.25 * inch,
            "binW" : frame.width - 2 * (SIDE_DRIVE + KRAKEN.X60.len) * inch, "top" : top, "crossX" : feed[0], "side" : feed[1] >= 0 * inch ? 1 : -1,
            "feedY" : feed[1], "feedZ" : feedZ, "rollerD" : 2 * inch, "floorReduction" : 3, "crossReduction" : 3, "feederReduction" : 3, "lb" : 9 };
}

export function cxCrossConn(s is map) returns map
{
    const z = s.floor + s.plate + s.piece / 2;
    const sideV = vector(0, s.side, 0);
    return { "mount" : conn(vector((s.crossX + s.inletX) / 2, 0 * inch, s.floor + s.plate), vector(1, 0, 0), vector(0, 0, 1)),
        "handoff_in" : conn(vector(s.inletX, 0 * inch, s.deck + s.piece / 2), vector(0, 1, 0), vector(-1, 0, 0)),
        "floor_out" : conn(vector(s.crossX, 0 * inch, z), vector(0, 1, 0), vector(-1, 0, 0)),
        "cross_in" : conn(vector(s.crossX, 0 * inch, z), vector(1, 0, 0), sideV),
        "cross_out" : conn(vector(s.crossX, s.feedY, z), vector(1, 0, 0), sideV),
        "feeder" : conn(vector(s.crossX, s.feedY, z), vector(1, 0, 0), vector(0, 0, 1)),
        "handoff_out" : conn(vector(s.crossX, s.feedY, s.feedZ), vector(1, 0, 0), vector(0, 0, 1)) };
}

export function cxCrossHolds(s is map) returns map
{
    const one = PI / 6 * (s.piece / inch) ^ 3;
    const dep = s.piece + inch;
    const binLen = max((s.inletX - (s.crossX + dep / 2)) / inch, 0);
    const layer = max((s.top - s.floor - s.plate) / inch, 0);
    const inBin = floor(0.6 * binLen * (s.binW / inch) * layer / one);
    const onBelt = floor((s.binW / 2 + s.side * s.feedY - dep / 2) / s.piece);
    const inChute = floor((s.feedZ - s.floor - s.plate) / s.piece);
    return { "bin" : inBin, "belt" : onBelt, "chute" : inChute, "total" : inBin + onBelt + inChute, "binLen" : binLen, "layer" : layer };
}

export function cxCrossHopper(context is Context, id is Id, s is map, ringZ is ValueWithUnits) returns map
{
    const hw = s.binW / 2;
    const dep = s.piece + inch;
    const t = 0.25 * inch;
    const back = s.crossX + dep / 2;
    fCuboid(context, id + "floor", { "corner1" : vector(back, -hw, s.floor), "corner2" : vector(s.inletX, hw, s.floor + s.plate) });
    const floorQ = qCreatedBy(id + "floor", EntityType.BODY);
    cxName(context, floorQ, "Concept hopper floor rollers");
    var walls = [];
    for (var side in [-1, 1])
    {
        const sid = side > 0 ? "wallL" : "wallR";
        fCuboid(context, id + sid, { "corner1" : vector(s.crossX - dep / 2, side * hw, s.floor), "corner2" : vector(s.inletX, side * (hw + t), s.top) });
        walls = append(walls, qCreatedBy(id + sid, EntityType.BODY));
        cxName(context, walls[size(walls) - 1], "Concept hopper wall " ~ (side > 0 ? "L" : "R"));
    }
    // the cross belt from the far wall to the chute, and the chute up the turret's axis
    const y0 = -s.side * hw;
    const y1 = s.feedY + s.side * dep / 2;
    fCuboid(context, id + "cross", { "corner1" : vector(s.crossX - dep / 2, min(y0, y1), s.floor), "corner2" : vector(s.crossX + dep / 2, max(y0, y1), s.floor + s.plate) });
    const cross = qCreatedBy(id + "cross", EntityType.BODY);
    cxName(context, cross, "Concept hopper cross belt");
    fCuboid(context, id + "chute", { "corner1" : vector(s.crossX - dep / 2, s.feedY - dep / 2, s.floor), "corner2" : vector(s.crossX + dep / 2, s.feedY + dep / 2, s.feedZ) });
    const chute = qCreatedBy(id + "chute", EntityType.BODY);
    cxName(context, chute, "Concept hopper chute");
    const mFloor = cxMotorBody(context, id + "mFloor", "X60", "hopper floor", vector(back + 2 * inch, -s.side * (hw + t), s.floor + 1.5 * inch), vector(0, -s.side, 0));
    const mCross = cxMotorBody(context, id + "mCross", "X44", "hopper cross", vector(s.crossX, y0 - s.side * t, s.floor + 1.5 * inch), vector(0, -s.side, 0));
    const mFeed = cxMotorBody(context, id + "mFeed", "X60", "hopper feeder", vector(s.crossX + dep / 2, s.feedY, s.feedZ - 3 * inch), vector(1, 0, 0));
    const own = concatenateArrays([[floorQ, cross, chute], walls]);
    const parts = concatenateArrays([cxMass(context, own, s.lb - 2 * KRAKEN.X60.lb - KRAKEN.X44.lb, "hopper"), [mFloor, mCross, mFeed]]);
    // the look: see-through walls; floor rollers across the bin and cross rollers along the belt (rollerD,
    // every 2.5 in, standing on the belly pan: axes at the floor's top would put them 0.75 in through it, bench
    // 2026-12-07); the chute as two see-through plates with a roller every 3 in
    var lk = [];
    for (var i = 0; i < 2; i += 1)
        lk = append(lk, cxLook(context, walls[i], "Concept hopper wall " ~ (i > 0 ? "L" : "R"), "storageWall"));
    const zr = s.floor + s.rollerD / 2;
    var n = 0;
    for (var x = back + 1.25 * inch; x <= s.inletX - 1.25 * inch + 1e-6 * inch; x += 2.5 * inch)
    {
        lk = append(lk, lCyl(context, id + ("lookFloor" ~ n), vector(x, -hw, zr), vector(x, hw, zr), s.rollerD / 2, "Concept hopper floor roller " ~ (n + 1), "storage"));
        n += 1;
    }
    n = 0;
    for (var y = min(y0, y1) + 1.25 * inch; y <= max(y0, y1) - 1.25 * inch + 1e-6 * inch; y += 2.5 * inch)
    {
        lk = append(lk, lCyl(context, id + ("lookCross" ~ n), vector(s.crossX - dep / 2, y, zr), vector(s.crossX + dep / 2, y, zr), s.rollerD / 2,
                    "Concept hopper cross roller " ~ (n + 1), "storage"));
        n += 1;
    }
    for (var e in [-1, 1])
        lk = append(lk, lBox(context, id + ("lookChute" ~ (e > 0 ? "F" : "B")), vector(s.crossX + e * dep / 2, s.feedY - dep / 2, s.floor),
                    vector(s.crossX + e * (dep / 2 - t), s.feedY + dep / 2, s.feedZ), "Concept hopper chute plate " ~ (e > 0 ? "front" : "back"), "storageWall"));
    n = 0;
    for (var z = s.floor + s.plate + s.piece / 2; z <= s.feedZ - s.rollerD / 2 + 1e-6 * inch; z += 3 * inch)
    {
        lk = append(lk, lCyl(context, id + ("lookLift" ~ n), vector(s.crossX - dep / 2 + t + s.rollerD / 2, s.feedY - dep / 2, z),
                    vector(s.crossX - dep / 2 + t + s.rollerD / 2, s.feedY + dep / 2, z), s.rollerD / 2, "Concept hopper chute roller " ~ (n + 1), "storage"));
        n += 1;
    }
    lookMass(context, lk, s.lb - 2 * KRAKEN.X60.lb - KRAKEN.X44.lb, "hopper");
    lk = concatenateArrays([lk, [mFloor.q, mCross.q, mFeed.q]]);
    const c = cxCrossConn(s);
    const h = cxCrossHolds(s);
    var lines = ["arch hopper lanes:1 bin_in:" ~ r4(h.binLen) ~ "x" ~ r4(s.binW / inch) ~ "x" ~ r4(h.layer) ~ " inlet_in:" ~ inV(c.handoff_in.p)
            ~ " cross_x_in:" ~ r4(s.crossX / inch) ~ " chute_in:" ~ inV(c.feeder.p) ~ " floor_in:" ~ r4(s.floor / inch) ~ " top_in:" ~ r4(s.top / inch)
            ~ " holds:" ~ h.total ~ " bin_holds:" ~ h.bin ~ " belt_holds:" ~ h.belt ~ " feeder_holds:" ~ h.chute ~ " mass_lb:" ~ r2(s.lb)];
    lines = append(lines, motorLine("hopper", "floor", "X60", 1, s.floorReduction, s.rollerD / inch));
    lines = append(lines, motorLine("hopper", "cross", "X44", 1, s.crossReduction, s.rollerD / inch));
    lines = append(lines, motorLine("hopper", "feeder", "X60", 1, s.feederReduction, s.rollerD / inch));
    const h1 = cxHandoff("hopper.floor_out->hopper.cross_in", c.floor_out, c.cross_in, 0.5 * s.piece, 90 * degree);
    const h2 = cxHandoff("hopper.cross_out->hopper.feeder", c.cross_out, c.feeder, 0.5 * s.piece, 90 * degree);
    lines = concatenateArrays([lines, [h1.line, h2.line]]);
    const clear = underRing("hopper", s.top, ringZ);
    lines = append(lines, clear.line);
    return { "name" : "hopper", "parts" : parts, "owner" : walls[0], "conn" : c, "lines" : lines, "holds" : h, "inner" : [h1, h2], "clear" : clear,
            "ghost" : [floorQ, cross, chute], "look" : lk };
}

// =============================================================================================
// WEIGHT CHECK (Phase B part 1). The game's limits, as games/rebuilt_2026/rules.yaml quotes them
// (tests/concept/test_archetype_constants.py checks these numbers against the pack):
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
    // 0.01 deg of slack: a 45 deg turn against a 45 deg limit read 45.000001 (bench, 2026-12-05)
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
        // starting_overhang_max 0). Surprise 2026-12-05: big_shooter's piece path round the back of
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
    // moves with the setting; a setting taller than the limit gets no exits (Cerebellum's "own
    // limits": it never offered such a setting to the reach search)
    const rest = evBox3d(context, { "topology" : qSubtraction(robotOnly, shooter.hood), "tight" : true, "cSys" : coordSystem(T * (vector(0, 0, 0) * meter), T.linear * vector(1, 0, 0), vector(0, 0, 1)) });
    var allowed = [];
    for (var a in cxHoodSettings(ss))
    {
        // a detailed shooter measures its own hood at each setting (shooter.topAt, keyed by r2 deg: Phase C part 2)
        const key = r2(a / degree);
        const hTop = (shooter.topAt != undefined && shooter.topAt[key] != undefined) ? shooter.topAt[key] : hoodTop(ss, a);
        const top = max(rest.maxCorner[2], hTop);
        if (top > d.heightMax + 0.001 * inch)
            lines = append(lines, "setting hood_" ~ r2(a / degree) ~ " height_in:" ~ r4(top / inch) ~ " WARNING taller than " ~ r2(d.heightMax / inch) ~ " in: no exits printed");
        else
            allowed = append(allowed, a);
    }
    return { "lines" : lines, "bodies" : bodies, "height" : height, "over" : over, "allowed" : allowed, "lb" : lb };
}

// the shooter spec at a pose: stowed, the hood sits at the setting with the lowest top. Not the
// flattest: the plate reaches back past the axle, so a flat hood lifts its far end highest (bench,
// 2026-12-05)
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

function cxRobot(context is Context, id is Id, d is map, T is Transform) returns map
{
    const fs = cxFrameSpec(d.length, d.width);
    var ins = cxIntakeSpec(fs);
    ins.stowDeg = d.stowDeg;
    ins.intakeDeg = d.intakeDeg;
    var ss = cxShooterSpec(fs, d.lanes);
    ss.hood = d.hood;
    ss.hoodMin = d.hoodMin;
    ss.hoodMax = d.hoodMax;
    ss.hoodStep = d.hoodStep;
    // the axle height as a concept input (Phase B part 1: a robot that drives under the TRENCH)
    if (d.axleZ != undefined)
        ss.axle = vector(ss.axle[0], ss.axle[1], d.axleZ);
    if (d.squeeze != undefined)
        ss.squeeze = d.squeeze;
    const ssPose = cxShooterAtPose(ss, d.pose);
    const shooterHood = ssPose.hood;

    // each block, or a detailed build with the same connectors (d.<name>Build: Phase B part 3, Phase C part 2)
    const frame = d.frameBuild != undefined ? d.frameBuild(context, id + "frame", fs) : cxFrame(context, id + "frame", fs);
    const intake = d.intakeBuild != undefined ? d.intakeBuild(context, id + "intake", ins, d.pose) : cxIntake(context, id + "intake", ins, d.pose);
    var hs = cxHopperMeet(cxHopperSpec(fs, d.lanes), cxShooterConn(ss).handoff_in.p);
    if (d.hopperWall != undefined)
        hs.wall = d.hopperWall;
    const hopper = d.hopperBuild != undefined ? d.hopperBuild(context, id + "hopper", hs) : cxHopper(context, id + "hopper", hs);
    const shooter = d.shooterBuild != undefined ? d.shooterBuild(context, id + "shooter", ssPose) : cxShooter(context, id + "shooter", ssPose);
    // and the concept's generic blocks (d.extras, Phase C part 2)
    const ex = cxExtras(context, id, d, [frame, intake, hopper, shooter], ins.piece);
    const archs = ex.archs;

    var lines = cxRobotConns(context, id, d, T, archs);
    // the hand-offs along the piece's path, the intake at its intake pose whatever pose is shown:
    // intake -> hopper -> shooter (before the hopper, intake -> shooter warned 25.3 in apart)
    const handOut = cxIntakeConn(ins, ins.intakeDeg).handoff_out;
    const ho = cxHandoff("intake.handoff_out->hopper.handoff_in", handOut, hopper.conn.handoff_in, 0.5 * ins.piece, 45 * degree);
    const ho2 = cxHandoff("hopper.handoff_out->shooter.handoff_in", hopper.conn.handoff_out, shooter.conn.handoff_in, 0.5 * hs.piece, 45 * degree);
    lines = append(lines, ho.line);
    lines = append(lines, ho2.line);
    const hk = cxHopperCheck(hopper.holds, d.preload);
    lines = append(lines, hk.line);
    lines = concatenateArrays([lines, ex.lines]);

    const tail = cxRobotTail(context, d, T, fs, frame, archs, shooter, ss);
    lines = concatenateArrays([lines, tail.lines]);
    const bodies = tail.bodies;
    const height = tail.height;
    const over = tail.over;
    const allowed = tail.allowed;
    return { "lines" : lines, "bodies" : bodies, "height" : height, "over" : over, "allowed" : allowed, "stowHood" : shooterHood, "frame" : frame, "intake" : intake, "hopper" : hopper, "shooter" : shooter, "ins" : ins, "hs" : hs, "ss" : ss,
            "handoff" : ho, "handoff2" : ho2, "holdsCheck" : hk, "fs" : fs, "shooterT" : identityTransform(), "archs" : archs };
}

// A TURRET ROBOT (Phase B part 2b): frame, intake, storage (d.storage: "spindexer" under a turret at
// the centre, or "cross": floor rollers and a cross belt to a corner turret), the turret aimed at
// d.yawWant (robot frame). The same CX lines as cxRobot, plus the turret's.
function cxTurretRobot(context is Context, id is Id, d is map, T is Transform) returns map
{
    const fs = cxFrameSpec(d.length, d.width);
    var ins = cxIntakeSpec(fs);
    ins.stowDeg = d.stowDeg;
    ins.intakeDeg = d.intakeDeg;
    var t = cxTurretSpec(fs, d.turretAxis, d.axleZ);
    t.travelMin = d.travelMin;
    t.travelMax = d.travelMax;
    var ss = t.shooter;
    ss.hood = d.hood;
    ss.hoodMin = d.hoodMin;
    ss.hoodMax = d.hoodMax;
    ss.hoodStep = d.hoodStep;
    t.shooter = ss;
    const ssPose = cxShooterAtPose(ss, d.pose);
    const yw = cxTurretYaw(t, d.yawWant);

    const frame = cxFrame(context, id + "frame", fs);
    // the intake: the archetype, or a detailed one with the same connectors (d.intakeBuild, Phase B part 3)
    const intake = d.intakeBuild != undefined ? d.intakeBuild(context, id + "intake", ins, d.pose) : cxIntake(context, id + "intake", ins, d.pose);
    // storage: its top under the ring unless the concept says otherwise
    const top = d.storeTop != undefined ? d.storeTop : t.ringZ - 0.25 * inch;
    var store;
    if (d.storage == "spindexer")
        store = cxSpindexer(context, id + "spindexer", cxSpindexerSpec(fs, t.axis, top, t.feedZ), t.ringZ);
    else
        store = cxCrossHopper(context, id + "hopper", cxCrossSpec(fs, t.axis, t.feedZ, top), t.ringZ);
    const turret = cxTurret(context, id + "turret", t, ssPose, yw.yaw);
    const shooter = turret.shooter;
    const ex = cxExtras(context, id, d, [frame, intake, store, turret, shooter], ins.piece);
    const archs = ex.archs;

    var lines = cxRobotConns(context, id, d, T, archs);
    lines = append(lines, yw.line);
    const handOut = cxIntakeConn(ins, ins.intakeDeg).handoff_out;
    const ho = cxHandoff("intake.handoff_out->" ~ store.name ~ ".handoff_in", handOut, store.conn.handoff_in, 0.5 * ins.piece, 45 * degree);
    const ho2 = cxHandoff(store.name ~ ".handoff_out->shooter.handoff_in", store.conn.handoff_out, shooter.conn.handoff_in, 0.5 * ins.piece, 45 * degree);
    lines = concatenateArrays([lines, [ho.line, ho2.line]]);
    const hk = cxHopperCheck(store.holds, d.preload);
    lines = append(lines, hk.line);
    lines = concatenateArrays([lines, ex.lines]);
    const tail = cxRobotTail(context, d, T, fs, frame, archs, shooter, ss);
    lines = concatenateArrays([lines, tail.lines]);
    return { "lines" : lines, "bodies" : tail.bodies, "height" : tail.height, "over" : tail.over, "allowed" : tail.allowed, "stowHood" : ssPose.hood,
            "frame" : frame, "intake" : intake, "store" : store, "turret" : turret, "shooter" : shooter, "ins" : ins, "ss" : ss, "t" : t, "yaw" : yw,
            "handoff" : ho, "handoff2" : ho2, "holdsCheck" : hk, "fs" : fs, "lb" : tail.lb, "shooterT" : turret.T, "archs" : archs };
}

const X_BOUNDS = { (meter) : [-8.2, -4.645, 8.2] } as LengthBoundSpec;
const Y_BOUNDS = { (meter) : [-4.0, 0.2252, 4.0] } as LengthBoundSpec;
const HEADING_BOUNDS = { (degree) : [-180, 0, 180] } as AngleBoundSpec;
const FRAME_BOUNDS = { (inch) : [15, 26, 40] } as LengthBoundSpec;
const HOOD_BOUNDS = { (degree) : [10, 73, 89] } as AngleBoundSpec;
const HOOD_MIN_BOUNDS = { (degree) : [10, 45, 89] } as AngleBoundSpec;
const HOOD_MAX_BOUNDS = { (degree) : [10, 86, 89] } as AngleBoundSpec;
const HOOD_STEP_BOUNDS = { (degree) : [1, 5, 30] } as AngleBoundSpec;
const STOW_BOUNDS = { (degree) : [0, 100, 150] } as AngleBoundSpec;
const DOWN_BOUNDS = { (degree) : [-90, -20, 45] } as AngleBoundSpec;
const SPEED_BOUNDS = { (unitless) : [0.5, 6.25, 20] } as RealBoundSpec;
const LANE_BOUNDS = { (unitless) : [1, 3, 6] } as IntegerBoundSpec;

// The concept's game, for the drawn arcs only (Python flies the real checks on the field mesh):
// REBUILT's FUEL and air as Cerebellum's pack has them, and its red_hub marker (field frame, m).
const BALL = 5.91 * inch;
const BALL_KG = 0.227;
const CD = 0.5;
const RHO = 1.18;
const G = 9.80665;
const DT = 0.02;
const TMAX = 4.0;
const HUB = vector(-3.6449, 0.0, 1.825);
// its rules (games/rebuilt_2026/rules.yaml: starting_height_max R105 30 in, extension_max 12 in)
const HEIGHT_MAX = 30 * inch;
const EXT_MAX = 12 * inch;
// rules.yaml fuel_preload_max: 8 FUEL may be preloaded in each robot (the hopper should hold them)
const PRELOAD = 8;
const WALL_BOUNDS = { (inch) : [1, 10, 20] } as LengthBoundSpec;

// spike_concept.fs's flight (Cerebellum's update, 0.02 s): metres and m/s in, points out
function fly(p0 is Vector, v0 is Vector) returns map
{
    const dd = BALL / meter;
    const k = 0.5 * RHO * CD * (PI / 4 * dd * dd) / BALL_KG;
    var p = p0;
    var v = v0;
    var t = 0;
    var pts = [p0 * meter];
    var closest = inf;
    var apex = p0[2];
    while (t <= TMAX)
    {
        const sp = norm(v);
        const a = vector(-k * sp * v[0], -k * sp * v[1], -k * sp * v[2] - G);
        const np = p + v * DT + a * (0.5 * DT * DT);
        v = v + a * DT;
        t += DT;
        closest = min(closest, norm(np - HUB));
        apex = max(apex, np[2]);
        pts = append(pts, np * meter);
        if ((p[2] > HUB[2] && np[2] <= HUB[2]) || np[2] < -0.5)
            break;
        p = np;
    }
    return { "pts" : pts, "closest" : closest, "apex" : apex, "t" : t };
}

function robotInputs(definition is map) returns map
{
    return { "pose" : definition.pose, "length" : definition.length, "width" : definition.width, "lanes" : definition.lanes,
            "hood" : definition.hood, "hoodMin" : definition.hoodMin, "hoodMax" : definition.hoodMax, "hoodStep" : definition.hoodStep,
            "stowDeg" : definition.stowDeg, "intakeDeg" : definition.intakeDeg, "heightMax" : HEIGHT_MAX, "extMax" : EXT_MAX,
            "hopperWall" : definition.hopperWall, "preload" : PRELOAD, "axleZ" : definition.axleZ,
            "intakeBuild" : definition.intakeBuild, "frameBuild" : definition.frameBuild, "hopperBuild" : definition.hopperBuild,
            "shooterBuild" : definition.shooterBuild, "extras" : definition.extras, "handoffs" : definition.handoffs,
            "squeeze" : definition.squeeze };
}

// A concept's inputs: the calibrated defaults (the bounds' defaults above; Phase A part 3). A short
// concept file (featurescript/concepts/*.fs) merges its own numbers over these and calls cxConceptBuild.
// axleZ undefined: the shooter spec's measured 18.8 in.
export function cxConceptDefaults() returns map
{
    return { "pose" : CxPose.SCORE, "standX" : -4.645 * meter, "standY" : 0.2252 * meter, "heading" : 0 * degree,
            "length" : 26 * inch, "width" : 26 * inch, "lanes" : 3, "hood" : 73 * degree, "hoodMin" : 45 * degree,
            "hoodMax" : 86 * degree, "hoodStep" : 5 * degree, "stowDeg" : 100 * degree, "intakeDeg" : -20 * degree,
            "speed" : 6.25, "hopperWall" : 10 * inch, "axleZ" : undefined };
}

// A turret concept's inputs over cxConceptDefaults() (Phase B part 2b): 1 lane, the axle low enough
// that the stowed hood clears the TRENCH (15.5 in: its top 21.35 in, under 22.25), travel +-200 deg
// (the lead, 2026-12-06), the hood 45..86 (the turret aims, the hood sets the distance). Storage
export function cxTurretDefaults(storage is string) returns map
{
    const corner = vector(-7.5, 7.5) * inch;   // back-left: the 10 in ring 0.5 in inside the frame
    return mergeMaps(cxConceptDefaults(), { "turret" : true, "storage" : storage, "lanes" : 1,
                "turretAxis" : storage == "spindexer" ? vector(0, 0) * inch : corner, "axleZ" : 15.5 * inch,
                "travelMin" : -200 * degree, "travelMax" : 200 * degree, "storeTop" : undefined,
                "hood" : 60 * degree, "hoodMin" : 45 * degree, "hoodMax" : 86 * degree });
}

// The robot at its stand in the field frame, its CX lines printed, the shot drawn. `name` goes on the
// first line.
export function cxConceptBuild(context is Context, id is Id, definition is map, name is string)
{
    const at = vector(definition.standX, definition.standY, 0 * meter);
    const fwd = vector(cos(definition.heading), sin(definition.heading), 0);
    const T = toWorld(coordSystem(at, fwd, vector(0, 0, 1)));
    var r;
    if (definition.turret == true)
    {
        // aim the turret at the HUB from the stand (exits fire along the turret's +x)
        const hub = inverse(T) * (HUB * meter);
        const ax = definition.turretAxis;
        r = cxTurretRobot(context, id + "robot", mergeMaps(robotInputs(definition), {
                        "storage" : definition.storage, "turretAxis" : ax, "axleZ" : definition.axleZ, "travelMin" : definition.travelMin,
                        "travelMax" : definition.travelMax, "storeTop" : definition.storeTop, "lanes" : 1,
                        "yawWant" : atan2(hub[1] - ax[1], hub[0] - ax[0]) }), T);
    }
    else
        r = cxRobot(context, id + "robot", robotInputs(definition), T);
    const TS = T * r.shooterT;
    println("CX concept stand:" ~ r4(definition.standX / meter) ~ "," ~ r4(definition.standY / meter) ~ " heading_deg:" ~ r4(definition.heading / degree)
            ~ " pose:" ~ toString(definition.pose) ~ " hood_deg:" ~ r4(definition.hood / degree) ~ " speed:" ~ r4(definition.speed) ~ " lanes:" ~ (definition.turret == true ? 1 : definition.lanes)
            ~ " name:" ~ name);
    for (var l in r.lines)
        println("CX " ~ l);
    println("CX " ~ cxLookLine(r.fs.alliance));
    // every line is printed: the envelope bodies the looks replace go (Phase C part 1)
    cxDropGhosts(context, id + "ghosts", r.archs);
    // the exits at every hood setting, field frame (m): what the reach search tries
    for (var a in r.allowed)
    {
        const ex = cxShooterExits(r.ss, a);
        for (var k = 0; k < size(ex); k += 1)
            println("CX exit lane:" ~ (k + 1) ~ " p:" ~ mV(TS * ex[k].p) ~ " d:" ~ dV(TS.linear * ex[k].d) ~ " speed:" ~ r4(definition.speed) ~ " setting:hood_" ~ r2(a / degree));
    }
    // the shot as set (score hood, this speed) drawn as 3D curves
    const shot = cxShooterExits(r.ss, definition.hood);
    for (var k = 0; k < size(shot); k += 1)
    {
        const p = (TS * shot[k].p) / meter;
        const dd = TS.linear * shot[k].d;
        const f = fly(p, dd * definition.speed);
        opFitSpline(context, id + ("arc" ~ k), { "points" : f.pts });
        println("CX arc lane:" ~ (k + 1) ~ " closest_m:" ~ r4(f.closest) ~ " apex_m:" ~ r4(f.apex) ~ " t_s:" ~ r4(f.t) ~ " points:" ~ size(f.pts) ~ " setting:hood_" ~ r2(definition.hood / degree));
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

annotation { "Feature Type Name" : "Cortex archetype bench" }
export const cxArchetypeBench = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
    }
    {
        var out = [];
        var pass = 0;
        const d = { "pose" : CxPose.STOW, "length" : 28 * inch, "width" : 24 * inch, "lanes" : 3, "hood" : 77 * degree,
                "hoodMin" : 50 * degree, "hoodMax" : 86 * degree, "hoodStep" : 5 * degree, "stowDeg" : 100 * degree, "intakeDeg" : -20 * degree, "heightMax" : HEIGHT_MAX, "extMax" : EXT_MAX,
                "preload" : PRELOAD };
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
        // 4.2 in (0.10668 m) lower since the axle went from 23 to 18.8 in (Phase A part 3)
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
        // Surprise 2026-12-05: stowing at the flattest setting (50 deg) left it 30.52 in tall (26.32
        // since the axle came down 4.2 in, Phase A part 3)
        cases = append(cases, ["stow_hood", "hood_deg:" ~ r2(r.stowHood / degree) ~ " height_in:" ~ r4(r.height / inch) ~ " top_at_50_in:" ~ r4(hoodTop(r.ss, 50 * degree) / inch),
                    abs(r.stowHood / degree - 86) < 1e-6 && r.height <= 30 * inch, "86 deg, height <= 30 (50 deg: 26.32)"]);
        // 10 stowed overhang: the shooter's back plates (axle 8 in back, path R + piece behind it)
        // reach 16.41 in back of centre, 2.41 in past a 28 in frame: the stow check must warn
        cases = append(cases, ["stow_overhang", "over_in:" ~ r4(r.over / inch), abs(r.over / inch - 2.41) < 0.001, "2.41 (a WARNING in the concept)"]);
        // 9 a 45 deg turn against a 45 deg limit is OK (floating point read it 45.000001 and warned)
        const h4 = cxHandoff("at_limit", o, conn(w(-1, 0, 1), vector(0, 1, 0), vector(-1, 0, 1)), 3 * inch, 45 * degree);
        cases = append(cases, ["handoff_at_limit", h4.line, h4.ok, "OK (45 deg allowed)"]);
        // 11 hopper / indexer (Phase A part 1). Near: on the bench robot the intake's handoff_out is
        // the hopper's inlet, and (since Phase A part 3, cxHopperMeet) the feeder's top is the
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
        // floor slot), 0.6 x 3431.3 / 108.08 = 19.05 -> 19 at the old 19.8 in bin, 16 at 17.3 in (the side drives, Phase C part 2); the feeder 7.38 in long holds 1 a lane x 3
        const hh = r.hopper.holds;
        cases = append(cases, ["hopper_capacity", "holds:" ~ hh.total ~ " bin:" ~ hh.bin ~ " feeder:" ~ hh.feeder ~ " " ~ r.holdsCheck.line,
                    hh.bin == 16 && hh.feeder == 3 && r.holdsCheck.ok, "19 (bin 16 + feeder 3), >= preload 8"]);
        // capacity below the preload: a 1 in wall and one lane hold 1 + 1 = 2: the check must warn
        var hsLow = r.hs;
        hsLow.wall = 1 * inch;
        hsLow.lanes = 1;
        const hl = cxHopperCheck(cxHopperHolds(hsLow), PRELOAD);
        cases = append(cases, ["hopper_below_preload", hl.line, !hl.ok && cxHopperHolds(hsLow).total == 2, "2, WARNING under 8"]);
        // 12 weight (Phase B part 1): the bench robot, 99.5 lb with bumpers, weighs 99.5 - 14 - 13.01 = 72.49
        // by R103 (margin 42.51), OK; 133 lb with 14 of bumpers weighs 105.99, 9.01 under 115: a WARNING
        const mOk = cxMassCheck(lb, r.fs.bumperLb);
        cases = append(cases, ["mass_check", mOk.line, mOk.ok && abs(mOk.robot - 72.49) < 0.01, "OK (72.49 lb, 42.51 under 115)"]);
        const mNear = cxMassCheck(133, 14);
        cases = append(cases, ["mass_check_near", mNear.line, !mNear.ok && abs(mNear.margin - 9.01) < 0.01, "WARNING (105.99 lb, 9.01 under 115)"]);
        // 13 turrets (Phase B part 2b). A spindexer turret robot, 26 x 26 at STOW, 6 m off the other
        // side: axle 15.5 in, so the feed point is 15.5 - 4.955 / sqrt 2 = 11.9963 in up on the axis, the
        // ring's top 8.7913, the drum's wall 8.5413
        const td = mergeMaps(d, { "length" : 26 * inch, "width" : 26 * inch, "lanes" : 1, "hood" : 60 * degree, "hoodMin" : 45 * degree, "hoodMax" : 86 * degree,
                    "storage" : "spindexer", "turretAxis" : vector(0, 0) * inch, "axleZ" : 15.5 * inch, "travelMin" : -200 * degree, "travelMax" : 200 * degree,
                    "storeTop" : undefined, "yawWant" : 190 * degree });
        const tr = cxTurretRobot(context, id + "turretRobot", td, transform(vector(0, -6, 0) * meter));
        // the yaw nearest 0 within +-200: 190 is also -170
        cases = append(cases, ["turret_yaw", tr.yaw.line, tr.yaw.ok && abs(tr.yaw.yaw / degree + 170) < 1e-6, "-170 OK (190 is -170)"]);
        var tNarrow = tr.t;
        tNarrow.travelMin = -90 * degree;
        tNarrow.travelMax = 90 * degree;
        const yOut = cxTurretYaw(tNarrow, 150 * degree);
        cases = append(cases, ["turret_yaw_outside", yOut.line, !yOut.ok && abs(yOut.yaw / degree - 90) < 1e-6, "WARNING, 90 (60 deg outside)"]);
        // the shooter's handoff_in stays on the axis whatever the yaw
        var drift = 0 * inch;
        for (var a in [0, 137, -200])
        {
            const Tt = transform(tr.t.axis) * rotationAround(line(vector(0, 0, 0) * inch, vector(0, 0, 1)), a * degree);
            drift = max(drift, norm((Tt * cxShooterConn(tr.ss).handoff_in.p) - vector(0 * inch, 0 * inch, tr.t.feedZ)));
        }
        cases = append(cases, ["turret_feed_on_axis", "drift_in:" ~ r4(drift / inch) ~ " feed_z_in:" ~ r4(tr.t.feedZ / inch), drift < 0.001 * inch && abs(tr.t.feedZ / inch - 11.9963) < 0.0001,
                    "0 at yaw 0/137/-200, 11.9963 in up"]);
        cases = append(cases, ["spindexer_handoffs", tr.handoff.line ~ " | " ~ tr.handoff2.line, tr.handoff.ok && tr.handoff2.ok && tr.handoff2.dist < 0.001 * inch && abs(tr.handoff2.turn / degree - 45) < 0.01,
                    "both OK (0 in; the lifter turns 45 into the wheel)"]);
        // capacity: annulus pi (10.75^2 - 3.455^2) x 6.7913 x 0.6 / 108.084 = 12.27 -> 12, and 1 in the column
        const sh = tr.store.holds;
        cases = append(cases, ["spindexer_capacity", "holds:" ~ sh.total ~ " drum:" ~ sh.drum ~ " column:" ~ sh.column ~ " layer_in:" ~ r4(sh.layer),
                    sh.drum == 12 && sh.column == 1 && tr.store.deep && tr.store.clear.ok, "13 (drum 12 + column 1), 6.7913 in deep, under the ring"]);
        var spLow = cxSpindexerSpec(tr.fs, tr.t.axis, 6 * inch, tr.t.feedZ);
        const hLow = cxSpindexerHolds(spLow);
        cases = append(cases, ["spindexer_shallow", "drum:" ~ hLow.drum ~ " layer_in:" ~ r4(hLow.layer), hLow.drum == 0 && hLow.layer < 5.91, "0 (4.25 in: less than one piece)"]);
        // under the TRENCH (field.yaml trench_clearance 22.25 in) stowed: the hood at 86, 21.4646 in (21.3457 before the hood squeezed 20 %, Phase C part 2)
        cases = append(cases, ["turret_trench_fit", "hood_deg:" ~ r2(tr.stowHood / degree) ~ " height_in:" ~ r4(tr.height / inch),
                    abs(tr.stowHood / degree - 86) < 1e-6 && abs(tr.height / inch - 21.4646) < 0.001, "86 deg, 21.4646 in (< 22.25)"]);
        // the corner turret's cross hopper at back-left (-7.5, 7.5): bin 15.045 x 17.3 (the side drives) x 6.7913 x 0.6 /
        // 108.084 = 9.8 -> 9 (11 at the old 19.8), 2 on the belt, 1 in the chute; the two inner hand-offs turn 90, allowed
        const cs = cxCrossSpec(tr.fs, vector(-7.5, 7.5, 0) * inch, tr.t.feedZ, tr.t.ringZ - 0.25 * inch);
        const ch = cxCrossHolds(cs);
        const cc = cxCrossConn(cs);
        const c1 = cxHandoff("floor->cross", cc.floor_out, cc.cross_in, 0.5 * cs.piece, 90 * degree);
        const c2 = cxHandoff("cross->feeder", cc.cross_out, cc.feeder, 0.5 * cs.piece, 90 * degree);
        cases = append(cases, ["cross_capacity", "holds:" ~ ch.total ~ " bin:" ~ ch.bin ~ " belt:" ~ ch.belt ~ " chute:" ~ ch.chute, ch.bin == 9 && ch.belt == 2 && ch.chute == 1,
                    "12 (bin 9 + belt 2 + chute 1)"]);
        cases = append(cases, ["cross_inner_handoffs", c1.line ~ " | " ~ c2.line, c1.ok && c2.ok && abs(c1.turn / degree - 90) < 0.01 && abs(c2.turn / degree - 90) < 0.01, "both OK (0 in, 90 deg)"]);
        // walls 12 in tall reach 3.4587 in into the turret's sweep (ring 8.7913, 1/4 in clear)
        const tall = underRing("hopper", 12 * inch, tr.t.ringZ);
        cases = append(cases, ["turret_clear", tall.line, !tall.ok, "WARNING 3.4587 in into the sweep"]);
        // 14 looks (Phase C part 1): each archetype's look stays on its envelope (within 0.5 in; the
        // frame's wheels reach the carpet), and no connector is owned by a body the concept deletes, so
        // every connector is still there once the envelopes are gone
        const crossA = cxCrossHopper(context, id + "cross", cs, tr.t.ringZ);
        const lookArchs = [[r.frame, "frame"], [r.intake, "intake"], [r.hopper, "hopper"], [r.shooter, "shooter"], [tr.turret, "turret"],
                [tr.shooter, "turret_shooter"], [tr.store, "spindexer"], [crossA, "cross_hopper"]];
        for (var la in lookArchs)
        {
            const lo = lookOut(context, la[0], la[1] == "frame");
            cases = append(cases, ["look_on_envelope_" ~ la[1], "out_in:" ~ r4(lo / inch), lo <= 0.5 * inch, "<= 0.5"]);
        }
        const robots = [[r, id + "robot", "ghostsRobot"], [tr, id + "turretRobot", "ghostsTurret"]];
        var onGhost = 0;
        var connLines = 0;
        for (var rb in robots)
        {
            var g = [];
            for (var a in rb[0].archs)
                g = concatenateArrays([g, a.ghost == undefined ? [] : a.ghost]);
            onGhost += size(evaluateQuery(context, qMateConnectorsOfParts(qUnion(g))));
            for (var l in rb[0].lines)
                if (match(l, "conn .*").hasMatch)
                    connLines += 1;
            cxDropGhosts(context, id + rb[2], rb[0].archs);
        }
        cxDropGhosts(context, id + "crossGhosts", [crossA]);
        var left = 0;
        for (var rb in robots)
            left += size(evaluateQuery(context, qBodyType(qCreatedBy(rb[1], EntityType.BODY), BodyType.MATE_CONNECTOR)));
        cases = append(cases, ["look_connectors_kept", "on_deleted:" ~ onGhost ~ " connectors:" ~ left ~ " conn_lines:" ~ connLines,
                    onGhost == 0 && left == connLines && connLines > 0, "0 on deleted bodies, one per conn line"]);
        // Phase C part 2: the block fixes. The hood squeezes the piece by 20 % by default; a bin leaves room
        // for a wall plate, a belt gap, a motor plate and an X60 on each side, inside the frame
        const sq = (cxHoodR(r.ss) - r.ss.wheelR) / r.ss.piece;
        cases = append(cases, ["hood_squeeze", "hood_r_in:" ~ r4(cxHoodR(r.ss) / inch) ~ " left_of_piece:" ~ r4(sq), abs(sq - 0.8) < 1e-9, "0.8 (20 % squeeze)"]);
        const sideOut = r.hs.binW / 2 + (SIDE_DRIVE + KRAKEN.X60.len) * inch;
        cases = append(cases, ["hopper_side_drive", "bin_w_in:" ~ r4(r.hs.binW / inch) ~ " drive_out_to_in:" ~ r4(sideOut / inch),
                    abs(sideOut - d.width / 2) < 1e-6 * inch, "drive ends at the frame side (12)"]);
        // the generic block: its box at each pose, its connectors at each pose, a hand-off through it
        const arm = { "name" : "arm", "lb" : 9, "travel" : "pivot 0..110 deg", "note" : "bench arm",
                "boxAt" : { "STOW" : [w(-6, -3, 5), w(6, 3, 20)], "SCORE" : [w(-6, -3, 5), w(20, 3, 30)] },
                "connAt" : { "STOW" : { "out" : conn(w(0, 0, 20), vector(0, 1, 0), vector(0, 0, 1)) },
                    "SCORE" : { "out" : r.shooter.conn.handoff_in } },
                "motors" : [{ "role" : "pivot", "kind" : "X60", "count" : 2, "reduction" : 100 }] };
        var boxesOk = true;
        var poseTxt = "";
        for (var pz in [CxPose.STOW, CxPose.SCORE])
        {
            const g = cxEnvelope(context, id + ("generic" ~ toString(pz)), arm, pz);
            const gb = evBox3d(context, { "topology" : g.owner, "tight" : true });
            const want = arm.boxAt[toString(pz)];
            boxesOk = boxesOk && norm(gb.minCorner - want[0]) < 1e-6 * inch && norm(gb.maxCorner - want[1]) < 1e-6 * inch;
            poseTxt ~= toString(pz) ~ ":" ~ r4(gb.maxCorner[0] / inch) ~ "," ~ r4(gb.maxCorner[2] / inch) ~ " ";
        }
        cases = append(cases, ["generic_box_per_pose", poseTxt, boxesOk, "STOW:6,20 SCORE:20,30"]);
        const exG = cxExtras(context, id + "genericRobot", { "pose" : CxPose.SCORE, "extras" : [arm],
                        "handoffs" : [["arm.out->shooter.handoff_in", "arm.out", "shooter.handoff_in"]] }, [r.shooter], r.ins.piece);
        const ln = exG.lines[0];
        var gLine = "";
        for (var l in exG.archs[1].lines)
            if (match(l, "arch arm .*").hasMatch)
                gLine = l;
        cases = append(cases, ["generic_handoff", ln, match(ln, ".* OK$").hasMatch && size(exG.archs) == 2 && match(gLine, ".*generic:yes.*").hasMatch,
                    "the arm's connector on the shooter's handoff_in: OK, and its arch line says generic:yes"]);
        for (var c in cases)
        {
            out = append(out, benchLine(c[0], c[1], c[2], c[3]));
            if (c[2])
                pass += 1;
        }
        println("CX bench archetypes cases_pass:" ~ pass ~ "/" ~ size(cases));
        for (var l in out)
            println("CX " ~ l);
        for (var l in r.lines)
            println("CX bench robot " ~ l);
    });
