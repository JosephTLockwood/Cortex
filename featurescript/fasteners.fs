FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");
// Cortex fasteners (2026-12-05): the shared placer for the fasteners of holes our features make, from
// the bench test fastener_test.fs (Route A, docs/capabilities.md "Fastener decision"). A subsystem
// feature imports this Feature Studio and calls cxFasteners once with every joint it made.
//
// A joint is a map:
//   "name"   : string, used on the CX line
//   "origin" : Vector (length), on the hole's axis at the head's seat: under a button head, or the
//              countersunk face a flat head sits flush with
//   "axis"   : unit Vector, from the head into the stack (the way the shank points)
//   "head"   : "button" (WCP, black) or "flat" (McMaster, zinc: WCP sells no #10-32 flat head)
//   "grip"   : number, inches from the seat to the far face (plates and spacers between)
//   "tapped" : optional Query: the body with the tapped hole beyond the grip (a motor face). Without
//              it the joint is a through bolt with a Nylock on the far face.
//   "tappedLabel" : the label that body has in `targets` (its thread there is a nominal contact)
// targets: [[Query, label], ...] the parts to check clashes against (plates, spacers, motor, frame).
// Returns { "bodies" : Query, "placed" : number, "ok" : boolean, "worst" : number, "clashes" : number }.
// Nuts go in first and are measured; tapped holes are measured by a ray; then the screws, each the
// stock length the grip needs. CX lines: "CX fastener <name> ...", "CX fastener summary ...".

Screw::import(path : "77461d97ef7c9d816f0c7351/9dc50e5092e6c52392b34c02/33a58862fedc0f265077f7dd", version : "9751848c2174835e93950214");
Nut::import(path : "77461d97ef7c9d816f0c7351/9dc50e5092e6c52392b34c02/7ea1af35e52d2ba86db5870a", version : "c85b276c6012033f00c20052");

// #10-32
const P = 1 / 32;              // thread pitch
const MIN_SHOWING = 2;         // threads past a Nylock's top
const MIN_ENGAGE = 1.5 * 0.19; // thread engagement in a tapped hole (1.5 D): reported, not required
const BOTTOM_CLEAR = 0.03;     // screw tip short of a blind hole's bottom
const R_THREAD = [0.07, 0.1];  // radius range of a #10 thread, tapped hole or shank cylinder
// stock lengths (FRCDesign's fastener tables): WCP #10-32 button head, and the flat head set
const STOCK_BUTTON = [0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0, 1.125, 1.25, 1.375, 1.5, 1.625, 1.75, 1.875, 2.0, 2.25, 2.5, 2.75, 3.0];
const STOCK_FLAT = [0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0, 1.125, 1.25, 1.375, 1.5, 1.625, 1.75, 2.0, 2.25, 2.5, 3.0];
const NUT_CONF = { "size" : Nut::size_conf.NO_10_32, "type" : Nut::type_conf.NYLOCK };

function lengthConf(L is number)
{
    const t = [[0.25, Screw::length_conf.IN_0_25], [0.375, Screw::length_conf.IN_0_375], [0.5, Screw::length_conf.IN_0_5],
            [0.625, Screw::length_conf.IN_0_625], [0.75, Screw::length_conf.IN_0_75], [0.875, Screw::length_conf.IN_0_875],
            [1.0, Screw::length_conf.IN_1], [1.125, Screw::length_conf.IN_1_125], [1.25, Screw::length_conf.IN_1_25],
            [1.375, Screw::length_conf.IN_1_375], [1.5, Screw::length_conf.IN_1_5], [1.625, Screw::length_conf.IN_1_625],
            [1.75, Screw::length_conf.IN_1_75], [1.875, Screw::length_conf.IN_1_875], [2.0, Screw::length_conf.IN_2],
            [2.25, Screw::length_conf.IN_2_25], [2.5, Screw::length_conf.IN_2_5], [2.75, Screw::length_conf.IN_2_75], [3.0, Screw::length_conf.IN_3]];
    for (var r in t)
        if (abs(r[0] - L) < 1e-6)
            return r[1];
    throw regenError("no length option " ~ L);
}

function screwConf(head is string, L is number) returns map
{
    const flat = head == "flat";
    return { "vendor" : flat ? Screw::vendor_conf.MCMASTER : Screw::vendor_conf.WCP, "size" : Screw::size_conf.NO_10_32,
            "head" : flat ? Screw::head_conf.FLAT : Screw::head_conf.BUTTON,
            "finish" : flat ? Screw::finish_conf.ZINC_PLATED : Screw::finish_conf.BLACK, "length" : lengthConf(L) };
}

// shortest stock length >= need (through bolt), or longest <= limit (tapped hole)
function atLeast(stock is array, need is number)
{
    for (var L in stock)
        if (L >= need - 1e-6)
            return L;
    return undefined;
}

function atMost(stock is array, limit is number)
{
    var best = undefined;
    for (var L in stock)
        if (L <= limit + 1e-6)
            best = L;
    return best;
}

function r4(v) returns string
{
    return toString(roundToPrecision(v, 4));
}

// library fasteners have their axis on local z: a screw's head side toward +z (shank toward -z), a
// nut's bearing face at z 0 with its body toward +z
function frameAt(o is Vector, z is Vector) returns Transform
{
    return toWorld(coordSystem(o, perpendicularVector(z), z));
}

// [min, max] of a body along the axis, inches from the joint's origin
function span(context is Context, body is Query, o is Vector, a is Vector) returns array
{
    const bb = evBox3d(context, { "topology" : body, "cSys" : coordSystem(o, perpendicularVector(a), a), "tight" : true });
    return [bb.minCorner[2] / inch, bb.maxCorner[2] / inch];
}

// distance (in) from the joint's axis to the nearest cylinder of radius r0..r1 parallel to it
function axisOff(context is Context, body is Query, o is Vector, a is Vector, r0 is number, r1 is number) returns number
{
    var best = 1e9;
    for (var f in evaluateQuery(context, qGeometry(qOwnedByBody(body, EntityType.FACE), GeometryType.CYLINDER)))
    {
        const c = evSurfaceDefinition(context, { "face" : f });
        const r = c.radius / inch;
        if (r < r0 || r > r1 || abs(abs(dot(c.coordSystem.zAxis, a)) - 1) > 1e-6)
            continue;
        const d = c.coordSystem.origin - o;
        best = min(best, norm(d - dot(d, a) * a) / inch);
    }
    return best;
}

// labels of the targets that `tool` overlaps (abutting faces are not clashes)
function clashLabels(context is Context, tool is Query, targets is array, skip is string) returns array
{
    var out = [];
    for (var t in targets)
    {
        if (t[1] == skip)
            continue;
        for (var c in evCollision(context, { "tools" : tool, "targets" : t[0] }))
        {
            if (!match(toString(c["type"]), "ABUT.*").hasMatch)
            {
                out = append(out, t[1]);
                break;
            }
        }
    }
    return out;
}

export function cxFasteners(context is Context, id is Id, joints is array, targets is array) returns map
{
    const n = size(joints);
    // 1) nuts on the far face of every through joint
    const i1 = newInstantiator(id + "nuts");
    var nutQ = makeArray(n);
    var anyNut = false;
    for (var i = 0; i < n; i += 1)
    {
        const j = joints[i];
        if (j.tapped != undefined)
            continue;
        nutQ[i] = addInstance(i1, Nut::build, { "configuration" : NUT_CONF, "transform" : frameAt(j.origin + j.axis * j.grip * inch, j.axis) });
        anyNut = true;
    }
    if (anyNut)
        instantiate(context, i1);

    // 2) lengths: through bolts from the grip and the nut as placed, tapped holes from their depth
    var lens = makeArray(n);
    var fit = makeArray(n);
    for (var i = 0; i < n; i += 1)
    {
        const j = joints[i];
        const stock = j.head == "flat" ? STOCK_FLAT : STOCK_BUTTON;
        if (j.tapped == undefined)
        {
            const s = span(context, nutQ[i]->qBodyType(BodyType.SOLID), j.origin, j.axis);
            const h = s[1] - s[0];
            lens[i] = atLeast(stock, j.grip + h + MIN_SHOWING * P);
            fit[i] = { "nut" : h, "nutSpan" : s };
        }
        else
        {
            // the tapped body must have a hole on our axis; a ray from just inside the grip finds its bottom
            const off = axisOff(context, j.tapped, j.origin, j.axis, R_THREAD[0], R_THREAD[1]);
            const hits = evRaycast(context, { "entities" : j.tapped, "ray" : line(j.origin + j.axis * (j.grip - 0.01) * inch, j.axis) });
            const depth = size(hits) > 0 ? hits[0].distance / inch - 0.01 : 0;
            lens[i] = off < 0.002 ? atMost(stock, j.grip + depth - BOTTOM_CLEAR) : undefined;
            fit[i] = { "holeOff" : off, "depth" : depth };
        }
    }

    // 3) screws, head side away from the stack
    const i2 = newInstantiator(id + "screws");
    var scrQ = makeArray(n);
    var anyScrew = false;
    for (var i = 0; i < n; i += 1)
    {
        if (lens[i] == undefined)
            continue;
        scrQ[i] = addInstance(i2, Screw::build, { "configuration" : screwConf(joints[i].head, lens[i]), "transform" : frameAt(joints[i].origin, -joints[i].axis) });
        anyScrew = true;
    }
    if (anyScrew)
        instantiate(context, i2);
    // FRCDesignLib V124 gives McMaster's #10-32 flat heads the part number "null": a marked placeholder
    // until a person looks the number up (getProperty can't read it during regeneration)
    for (var i = 0; i < n; i += 1)
        if (scrQ[i] != undefined && joints[i].head == "flat")
            setProperty(context, { "entities" : scrQ[i]->qBodyType(BodyType.SOLID), "propertyType" : PropertyType.PART_NUMBER,
                        "value" : "TBD: McMaster #10-32 x " ~ lens[i] ~ " in flat head (FRCDesignLib has none)" });

    // 4) checks: on the axis, the tip (or a flat head's top) where the length says, threads past the nut
    //    or short of the hole's bottom, and no clash except a thread in its own nut or tapped hole
    var all = [];
    var tg = targets;
    for (var i = 0; i < n; i += 1)
    {
        if (nutQ[i] != undefined)
        {
            all = append(all, nutQ[i]->qBodyType(BodyType.SOLID));
            tg = append(tg, [nutQ[i]->qBodyType(BodyType.SOLID), joints[i].name ~ "_nut"]);
        }
        if (scrQ[i] != undefined)
        {
            all = append(all, scrQ[i]->qBodyType(BodyType.SOLID));
            tg = append(tg, [scrQ[i]->qBodyType(BodyType.SOLID), joints[i].name]);
        }
    }
    var worst = 0;
    var nClash = 0;
    var placed = 0;
    var lensOk = 0;
    for (var i = 0; i < n; i += 1)
    {
        const j = joints[i];
        if (scrQ[i] == undefined)
        {
            println("CX fastener " ~ j.name ~ " NO_FASTENER" ~ (j.tapped == undefined ? " no stock length" : " hole_off=" ~ r4(fit[i].holeOff) ~ " depth=" ~ r4(fit[i].depth)));
            continue;
        }
        placed += 1;
        const b = scrQ[i]->qBodyType(BodyType.SOLID);
        const L = lens[i];
        const s = span(context, b, j.origin, j.axis);
        const off = axisOff(context, b, j.origin, j.axis, R_THREAD[0], R_THREAD[1]);
        // a flat head's top is flush at the origin (s[0] = 0); a button head stands above it (s[0] < 0)
        const err = max(off, max(abs(s[1] - L), j.head == "flat" ? abs(s[0]) : 0));
        var txt = "CX fastener " ~ j.name ~ " " ~ j.head ~ " L=" ~ L ~ " axis_off=" ~ r4(off) ~ " tip_err=" ~ r4(abs(s[1] - L)) ~ " head_above_seat=" ~ r4(-s[0]);
        var ok = false;
        var skip = "";
        if (j.tapped == undefined)
        {
            const nb = nutQ[i]->qBodyType(BodyType.SOLID);
            const nOff = axisOff(context, nb, j.origin, j.axis, R_THREAD[0], R_THREAD[1]);
            const faceErr = abs(fit[i].nutSpan[0] - j.grip);
            const show = (L - j.grip - fit[i].nut) / P;
            ok = show >= MIN_SHOWING - 1e-6;
            txt ~= " grip=" ~ r4(j.grip) ~ " nylock=" ~ r4(fit[i].nut) ~ " nut_off=" ~ r4(max(nOff, faceErr)) ~ " showing_threads=" ~ r4(show);
            worst = max(worst, max(nOff, faceErr));
            var nc = [];
            for (var t in clashLabels(context, nb, tg, j.name ~ "_nut"))
                if (t != j.name)
                    nc = append(nc, t);
            nClash += size(nc);
            if (size(nc) > 0)
                txt ~= " nut_clash=" ~ toString(nc);
            skip = j.name ~ "_nut";
        }
        else
        {
            const eng = L - j.grip;
            ok = fit[i].depth - eng >= BOTTOM_CLEAR - 1e-6;
            txt ~= " hole_off=" ~ r4(fit[i].holeOff) ~ " depth=" ~ r4(fit[i].depth) ~ " engage=" ~ r4(eng) ~ " bottom_clear=" ~ r4(fit[i].depth - eng)
                    ~ (eng < MIN_ENGAGE ? " (under 1.5 D)" : "");
            skip = j.tappedLabel;
        }
        var c = [];
        for (var t in clashLabels(context, b, tg, j.name))
            if (t != skip)
                c = append(c, t);
        nClash += size(c);
        worst = max(worst, err);
        if (ok)
            lensOk += 1;
        println(txt ~ (ok ? " LEN_OK" : " LEN_BAD") ~ " clash=" ~ toString(c));
    }
    const pass = placed == n && lensOk == n && nClash == 0 && worst < 0.001;
    println("CX fastener summary joints=" ~ n ~ " placed=" ~ placed ~ " lengths_ok=" ~ lensOk ~ "/" ~ n ~ " worst_err_in=" ~ r4(worst)
                ~ " clashes=" ~ nClash ~ (pass ? " PASS" : " FAIL"));
    return { "bodies" : qUnion(all), "placed" : placed, "ok" : pass, "worst" : worst, "clashes" : nClash };
}
