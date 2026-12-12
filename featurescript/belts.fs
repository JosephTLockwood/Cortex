FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");
// FRCDesign's Robot belt (frcBeltCalculator), pinned in docs/pins.md
Belt::import(path : "00dd11dabe44da2db458f898/7f2dddafcafb4b68dc203f99/8fce00629c71b941d2d87732", version : "916503bd82be603e21704257");

// BELTS BY CODE (Phase C part 0, 2026-12-06): cxBelt puts a WCP HTD belt round two pulleys from their mate
// connectors, with FRCDesign's Robot belt ("Simple" mode, each pulley's centre and teeth given), so no belt is picked
// by hand and FRCShaper's belt card (bug 9: no card for generated pulleys) isn't needed.
//   cxBelt(context, id, { "name", "a", "b", "teethA", "teethB", "beltTeeth", "widthMm" (9 or 15) })
//     a, b: mate connectors on the BELT'S MID-PLANE at each pulley's axis, z along the axis.
//   returns { "body", "ok", "centreIn", "idealIn", "offIn", "pn", "line" }
//   line: "belt <name> teeth:<n> pulleys:<a>T/<b>T centre_in:<measured> ideal_in:<from the teeth> off_in:<e>
//          plane_off_in:<p> pn:<WCP-xxxx> OK"   (WARNING when off > 0.005 in or the planes differ)
// The ideal centre is ReCalc's formula (cortex/calc belts.calculate_distance): its Python twin is the test.

export const HTD_PITCH_IN = 5 / 25.4;
// WCP's HTD belts by teeth (cortex/calc/data/wcp.json, ReCalc's WCP table; the first SKU where there are two)
export const WCP_HTD_9MM = {
        30 : "WCP-0160", 35 : "WCP-0612", 40 : "WCP-0613", 41 : "WCP-2707", 43 : "WCP-0511", 44 : "WCP-2433",
        45 : "WCP-0162", 47 : "WCP-2708", 50 : "WCP-0615", 53 : "WCP-0512", 55 : "WCP-0164", 57 : "WCP-1635",
        60 : "WCP-0617", 64 : "WCP-1757", 65 : "WCP-0618", 70 : "WCP-0619", 75 : "WCP-0620", 80 : "WCP-0621",
        85 : "WCP-0622", 90 : "WCP-0623", 95 : "WCP-0624", 100 : "WCP-0625", 104 : "WCP-0626", 105 : "WCP-0627",
        110 : "WCP-0628", 115 : "WCP-0629", 120 : "WCP-0630", 125 : "WCP-0631", 130 : "WCP-0632", 135 : "WCP-0633",
        140 : "WCP-0634", 145 : "WCP-0635", 150 : "WCP-0636", 155 : "WCP-1758", 160 : "WCP-0637", 165 : "WCP-1759",
        170 : "WCP-0638", 175 : "WCP-1760", 180 : "WCP-0639", 185 : "WCP-1761", 190 : "WCP-0640", 195 : "WCP-1762",
        200 : "WCP-0641", 210 : "WCP-1763", 220 : "WCP-1764", 225 : "WCP-0642", 230 : "WCP-1765", 240 : "WCP-1766",
        250 : "WCP-0643", 260 : "WCP-1767", 270 : "WCP-1768", 280 : "WCP-1769", 290 : "WCP-1770", 300 : "WCP-1771"
    };
export const WCP_HTD_15MM = {
        30 : "WCP-0161", 35 : "WCP-0525", 40 : "WCP-0526", 44 : "WCP-2434", 45 : "WCP-0163", 50 : "WCP-0527",
        55 : "WCP-0165", 60 : "WCP-0644", 64 : "WCP-1779", 65 : "WCP-0528", 70 : "WCP-0645", 75 : "WCP-0529",
        80 : "WCP-0646", 85 : "WCP-0530", 90 : "WCP-0647", 95 : "WCP-0531", 100 : "WCP-0648", 104 : "WCP-0649",
        105 : "WCP-0532", 110 : "WCP-0650", 115 : "WCP-0533", 120 : "WCP-0651", 125 : "WCP-0534", 130 : "WCP-0652",
        135 : "WCP-0535", 140 : "WCP-0653", 145 : "WCP-0536", 150 : "WCP-0654", 155 : "WCP-1780", 160 : "WCP-0655",
        165 : "WCP-1781", 170 : "WCP-0656", 175 : "WCP-1782", 180 : "WCP-0657", 185 : "WCP-1783", 190 : "WCP-0537",
        195 : "WCP-1784", 200 : "WCP-0658", 210 : "WCP-1785", 220 : "WCP-1786", 225 : "WCP-0659", 230 : "WCP-1787",
        240 : "WCP-1788", 250 : "WCP-0660", 260 : "WCP-1789", 270 : "WCP-1790", 280 : "WCP-1791", 290 : "WCP-1792",
        300 : "WCP-1793"
    };

// the WCP sizes FRCDesign's Robot belt can draw (its robotBeltTables "5mm HTD" WCP lists): 41T, 44T, 47T and 57T
// (9 mm) and 44T (15 mm) are WCP belts it has no entry for, and its calculator throws on them (arm detail,
// 2026-12-12). cxBelt draws no body for those and says so.
export const FRCDESIGN_WCP_HTD = {
        9 : [30, 35, 40, 43, 45, 50, 53, 55, 60, 64, 65, 70, 75, 80, 85, 90, 95, 100, 104, 105, 110, 115, 120, 125, 130,
            135, 140, 145, 150, 155, 160, 165, 170, 175, 180, 185, 190, 195, 200, 210, 220, 225, 230, 240, 250, 260, 270,
            280, 290, 300],
        15 : [30, 35, 40, 45, 50, 55, 60, 64, 65, 70, 75, 80, 85, 90, 95, 100, 104, 105, 110, 115, 120, 125, 130, 135, 140,
            145, 150, 155, 160, 165, 170, 175, 180, 185, 190, 195, 200, 210, 220, 225, 230, 240, 250, 260, 270, 280, 290, 300]
    };

// centre distance (in) for an HTD belt of n teeth on t1 and t2 pulleys; -1 if it can't wrap them
export function beltCentreIn(t1 is number, t2 is number, n is number) returns number
{
    const p = HTD_PITCH_IN;
    const d1 = p * t1 / PI;
    const d2 = p * t2 / PI;
    const b = 2 * n * p - PI * (d1 + d2);
    const diff = abs(d1 - d2);
    const s = b * b - 8 * diff * diff;
    if (b <= 0 || s < 0)
        return -1;
    const c = (b + sqrt(s)) / 8;
    return c < (d1 + d2) / 2 ? -1 : c;
}

function r4(x is number) returns string
{
    return toString(round(x * 10000) / 10000);
}

export function cxBelt(context is Context, id is Id, def is map) returns map
{
    const wmm = def.widthMm == undefined ? 9 : def.widthMm;
    const table = wmm == 15 ? WCP_HTD_15MM : WCP_HTD_9MM;
    const pn = table[def.beltTeeth] == undefined ? "" : table[def.beltTeeth];
    const ca = evMateConnector(context, { "mateConnector" : def.a });
    const cb = evMateConnector(context, { "mateConnector" : def.b });
    const v = cb.origin - ca.origin;
    const along = dot(v, ca.zAxis);
    const measured = norm(v - along * ca.zAxis) / inch;
    const ideal = beltCentreIn(def.teethA, def.teethB, def.beltTeeth);
    const off = ideal < 0 ? 1e9 : abs(measured - ideal);
    // no WCP belt or no wrap: say so without modelling one (FRCDesign's table has no path for it)
    const body = qCreatedBy(id, EntityType.BODY)->qBodyType(BodyType.SOLID);
    const drawn = isIn(def.beltTeeth, FRCDESIGN_WCP_HTD[wmm]);
    if (pn != "" && ideal > 0 && drawn)
    {
        Belt::frcBeltCalculator(context, id, {
                    "unitSystem" : Belt::UnitSystem.IMPERIAL, "beltMode" : Belt::BeltMode.SIMPLE, "isStandaloneBelt" : false,
                    "pulleyOneSelection" : def.a, "pulleyOneSelectionType" : Belt::SelectionType.GEOMETRY, "pulleyOneTeeth" : def.teethA,
                    "pulleyTwoSelection" : def.b, "pulleyTwoSelectionType" : Belt::SelectionType.GEOMETRY, "pulleyTwoTeeth" : def.teethB,
                    "startOffset" : false,
                    "beltPath" : { "beltType" : "5mm HTD", "width" : wmm ~ " mm", "supplier" : "WCP", "teeth" : def.beltTeeth ~ "T" } as LookupTablePath,
                    // set by the dialog's editing logic, which a call from code skips (published v1.0.1, not in .cache)
                    "isCustomBeltWidth" : false,
                    "beltTeeth" : def.beltTeeth, "modelBeltTeeth" : false, "addMateConnectors" : false,
                    "centerToCenterAdjustment" : 0 * inch, "disableBeltValidation" : false });
        const desc = def.beltTeeth ~ "T x " ~ wmm ~ "mm HTD Timing Belt";
        setProperty(context, { "entities" : body, "propertyType" : PropertyType.NAME, "value" : desc });
        setProperty(context, { "entities" : body, "propertyType" : PropertyType.PART_NUMBER, "value" : pn });
        setProperty(context, { "entities" : body, "propertyType" : PropertyType.DESCRIPTION, "value" : desc });
    }
    const ok = off <= 0.005 && abs(along) < 0.001 * inch && pn != "" && drawn;
    const line = "belt " ~ def.name ~ " teeth:" ~ def.beltTeeth ~ " pulleys:" ~ def.teethA ~ "T/" ~ def.teethB ~ "T centre_in:" ~ r4(measured)
        ~ " ideal_in:" ~ r4(ideal) ~ " off_in:" ~ r4(off) ~ " plane_off_in:" ~ r4(abs(along) / inch) ~ " pn:" ~ (pn == "" ? "none" : pn)
        ~ (ok ? " OK" : (ideal < 0 ? " WARNING the belt can't wrap the pulleys" : (pn == "" ? " WARNING no WCP belt of that size"
                    : (off > 0.005 ? " WARNING the centres aren't the belt's (" ~ r4(ideal) ~ " in)"
                    : (!drawn ? " WARNING FRCDesign's Robot belt has no " ~ def.beltTeeth ~ "T: no belt drawn (pick a size it has)" : " WARNING the pulleys aren't in one plane")))));
    return { "body" : body, "ok" : ok, "centreIn" : measured, "idealIn" : ideal, "offIn" : off, "pn" : pn, "line" : line };
}

// two connectors c in apart along x, both z along +y (the intake's axes), the second dy in along the axis
function benchPair(context is Context, id is Id, x0 is number, c is number, dy is number) returns array
{
    fCuboid(context, id + "anchor", { "corner1" : vector(x0 - 0.1, -0.1, -0.1) * inch, "corner2" : vector(x0, 0, 0) * inch });
    const owner = qCreatedBy(id + "anchor", EntityType.BODY);
    opMateConnector(context, id + "a", { "coordSystem" : coordSystem(vector(x0, 0, 0) * inch, vector(1, 0, 0), vector(0, 1, 0)), "owner" : owner });
    opMateConnector(context, id + "b", { "coordSystem" : coordSystem(vector(x0 + c, dy, 0) * inch, vector(1, 0, 0), vector(0, 1, 0)), "owner" : owner });
    return [qCreatedBy(id + "a", EntityType.BODY), qCreatedBy(id + "b", EntityType.BODY), owner];
}

// Every surprise is a case: name, pulleys, belt, centre offset from ideal, axial offset, expected OK[, text the
// line must hold]
const BELT_CASES = [
        ["intake_16_30_50T", 16, 30, 50, 0, 0, true],
        ["off_0.05", 16, 30, 50, 0.05, 0, false],
        ["not_coplanar", 16, 30, 50, 0, 0.1, false],
        ["no_wcp_51T", 16, 30, 51, 0, 0, false],
        ["equal_24_24_70T", 24, 24, 70, 0, 0, true],
        ["no_frcdesign_57T", 15, 48, 57, 0, 0, false, "Robot belt has no 57T"]
    ];

annotation { "Feature Type Name" : "Cortex belt bench" }
export const cxBeltBench = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
    }
    {
        var pass = 0;
        for (var i = 0; i < size(BELT_CASES); i += 1)
        {
            const k = BELT_CASES[i];
            const ideal = beltCentreIn(k[1], k[2], k[3]);
            const pr = benchPair(context, id + ("p" ~ i), 10 * i, ideal + k[4], k[5]);
            var r = { "ok" : false, "line" : "belt " ~ k[0] ~ " threw" };
            try
            {
                r = cxBelt(context, id + ("belt" ~ i), { "name" : k[0], "a" : pr[0], "b" : pr[1], "teethA" : k[1], "teethB" : k[2], "beltTeeth" : k[3] });
            }
            catch (e)
            {
                r = { "ok" : false, "line" : "belt " ~ k[0] ~ " threw " ~ toString(e) };
            }
            const good = r.ok == k[6] && (size(k) < 8 || match(r.line, ".*" ~ k[7] ~ ".*").hasMatch);
            if (good)
                pass += 1;
            println("CX bench " ~ r.line ~ " expect:" ~ (k[6] ? "OK" : "WARNING") ~ (good ? " PASS" : " FAIL"));
            opDeleteBodies(context, id + ("del" ~ i), { "entities" : qUnion([pr[0], pr[1], pr[2]]) });
        }
        println("CX bench belt cases_pass:" ~ pass ~ "/" ~ size(BELT_CASES));
    });
