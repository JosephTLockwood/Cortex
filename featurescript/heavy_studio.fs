FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");

// A test feature for tools/onshape_page.js (C3): a Part Studio with hundreds of parts, which Onshape draws
// slowly ("Parts (n)" shows before "Features (n)" and its rows). cx.run on it must read the feature that is
// there, never insert a second copy. Not part of any robot; the run is in tests/concept/data/c3_page_helper_cx.txt.
annotation { "Feature Type Name" : "Cortex heavy studio" }
export const cxHeavyStudio = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        annotation { "Name" : "Cubes" }
        isInteger(definition.count, { (unitless) : [1, 600, 2000] } as IntegerBoundSpec);
    }
    {
        // a row-by-row grid of 1 in cubes, 1.5 in apart, 30 to a row
        for (var i = 0; i < definition.count; i += 1)
        {
            const c = vector(1.5 * (i % 30), 1.5 * floor(i / 30), 0) * inch;
            fCuboid(context, id + ("cube" ~ i), { "corner1" : c, "corner2" : c + vector(1, 1, 1) * inch });
        }
        println("CX heavy studio: " ~ definition.count ~ " cubes OK");
    });
