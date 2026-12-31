"""The usual color of each kind of FRC part, from the manufacturers' product photos.

Many manufacturers' CAD files have no color, or the CAD program's default grey-blue. fits.json holds the colors for
every file in the catalog that needed them. This is what they were set from, and what a file gets that nobody has looked
at yet: a part you add yourself, or one that the manufacturer has changed.
"""
import re

SILVER = "#c9cdd2"      # bare or clear anodized aluminum
STEEL = "#a9aeb4"       # bare or zinc plated steel, bearings
BLACK = "#26282b"       # black anodized aluminum, black oxide steel, black plastic
RUBBER = "#1f2123"      # tires, belts, black treads and flaps
GREY = "#7d8186"        # REV's grey treads and rollers
DARK = "#45484c"        # REV's dark grey nylon
TAN = "#c8bd9a"         # WCP's coated aluminum gears
WHITE = "#f1f1ee"       # white plastic
NATURAL = "#e6e4d8"     # plain nylon and acetal
BRONZE = "#b98d4f"      # bronze bushings
BRASS = "#cfa94e"       # brass inserts
ORANGE = "#e2581c"      # REV's servo parts, Wago plugs
RED, BLUE, GREEN = "#c5282c", "#1f5fc4", "#2fa84f"
LIGHT = "#d3d6d8"       # valves and other light grey housings
BATTERY = "#a3a8ad"     # grey battery case
SPRING = "#bfae8a"      # spring steel strip
VISE = "#5d6166"        # hardened steel that is dark, not black

# (words in the name, manufacturer or None for any, color). The first line that fits wins.
RULES = [
    (r"bronze|stepped bushing", None, BRONZE),
    (r"\bbrass\b|heat-set insert|expanding insert", None, BRASS),
    (r"constant force spring", None, SPRING),
    (r"drill bushing|lantern pinion shaft", None, VISE),
    (r"carbon fiber|polycarbonate|plastic", None, BLACK),
    (r"battery, ", None, BATTERY),
    (r"nylon spacer", "REV", DARK),
    (r"nylon|acetal", "AndyMark", NATURAL),
    (r"spark max", None, WHITE),
    (r"servo (?:horn|arm)|servo arm|servo shaft adapter.*aluminum", "REV", ORANGE),
    (r"valve|manifold|air cylinder,|pancake", None, LIGHT),

    # West Coast Products
    (r"^(?:10|20) dp gear, .*(?: in hex|splinexl)", "West Coast", TAN),
    (r"tapped", "West Coast", SILVER),
    (r"box tube|aluminum tube plug|tube plug, |gusset|gear rack|nut strip|motor spacer|universal motor|bumper|breaker mount|battery mount|mounting bracket",
     "West Coast", SILVER),
    (r"wheel|bearing block|bearing retention|bearing plate", "West Coast", BLACK),
    (r"bearing|blind rivet|magnet|master link|rod end", "West Coast", STEEL),
    (r"", "West Coast", BLACK),

    # REV
    (r"maxtube(?!.*(?:endcap|support))|dead axle tube|max pattern plate|maxspline bracket|bracket, bent|vortex shaft|bumper", "REV", SILVER),
    (r"input coupler|rod end|(?:eccentric|concentric) bushing|pressure sensor|socket head screw|rivet|needle bearing,|(?:flanged|radial) bearing|bearing, |pinion, 12t, 550",
     "REV", STEEL),
    (r"corner bracket, 1 in, inside", "REV", WHITE),
    (r"", "REV", BLACK),

    # AndyMark
    (r"e-clip|energy chain|polybelt|hex shaft spacer|pulley|sensor|servo|encoder", "AndyMark", BLACK),
    (r"-green\b", "AndyMark", GREEN),
    (r"-blue\b|blue nitrile", "AndyMark", BLUE),
    (r"-red\b", "AndyMark", RED),
    (r"aluminum wheel|performance wheel", "AndyMark", SILVER),
    (r"wheel|star|roller, ", "AndyMark", BLACK),
    (r"bearing(?! (?:bore|block|.*(?:bracket|plate|mount)))|3d print|adapter|shear pin|ballast|screw|rivet", "AndyMark", STEEL),
    (r"", "AndyMark", SILVER),

    # The Thrifty Bot
    (r"sprocket|hub", "Thrifty", BLACK),
    (r"box tube|gusset|hook|sds mk4|bracket, 90", "Thrifty", SILVER),
    (r"bearing(?! (?:retention|megaplate))(?!.*block)|(?:keyed|output) .*shaft|output shaft|shaft, 8 mm keyed|11t, .*8 mm keyed", "Thrifty", STEEL),
    (r"", "Thrifty", BLACK),

    (r"tube|gusset|plate|bracket", None, SILVER),
    (r"bearing|screw|bolt|nut|washer|rivet|steel|ring\b|chain|spring|pin\b", None, STEEL),
    (r"", None, BLACK),
]


def usual(title, by=""):
    """The usual color of a part with this name, from this manufacturer."""
    words, by = title.lower(), (by or "").lower()
    for pattern, brand, color in RULES:
        if (brand is None or brand.lower() in by) and re.search(pattern, words):
            return color
    return BLACK
