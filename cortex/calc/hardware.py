"""The screws, spacers, bearings and gearboxes we buy, as tables with part numbers, and which length fits. Inches."""
from __future__ import annotations

import itertools

# Part numbers, lengths, head and nut sizes: FRCDesignApp's MIT-licensed fasteners.gen.json (2026-12-23).
SCREWS = {0.25: "WCP-0251", 0.375: "WCP-0252", 0.5: "WCP-0253", 0.625: "WCP-1631", 0.75: "WCP-0135",
          0.875: "WCP-1463", 1.0: "WCP-0255", 1.125: "WCP-2237", 1.25: "WCP-0256", 1.375: "WCP-2238",
          1.5: "WCP-0257", 1.625: "WCP-2239", 1.75: "WCP-0258", 1.875: "WCP-2240", 2.0: "WCP-0259",
          2.25: "WCP-0260", 2.5: "WCP-0261", 2.75: "WCP-0262", 3.0: "WCP-0263", 4.75: "WCP-1656"}
HEAD_D, HEAD_H, SHANK_D = 0.361, 0.101, 0.19            # measured on WCP-0252.step
NUT, NUT_AF, NUT_H = "90631A411", 0.375, 15 / 64
# wcproducts.com/products/aluminum-spacers, read 2026-12-23: 3/8 in OD, 0.196 in ID
SPACERS = {0.125: "WCP-0307", 0.25: "WCP-0308", 0.375: "WCP-0309", 0.4375: "WCP-0329", 0.5: "WCP-0202",
           0.625: "WCP-0203", 0.75: "WCP-0217", 1.0: "WCP-0204", 1.125: "WCP-0226", 1.25: "WCP-0222",
           1.375: "WCP-0388", 1.5: "WCP-0205", 1.75: "WCP-0206", 1.875: "WCP-0387", 2.0: "WCP-0207",
           2.25: "WCP-0310", 2.5: "WCP-0208", 2.75: "WCP-0311", 3.0: "WCP-0209"}
HEX_SPACERS = {1 / 32: "WCP-0786", 1 / 16: "WCP-0787", 0.125: "WCP-0788", 0.25: "WCP-0789", 0.5: "WCP-0790",
               1.0: "WCP-0791", 2.0: "WCP-0792"}         # 1/2 in hex, 3/4 in OD
BEARING, BORE_OD, FLANGE_D, BEARING_W, FLANGE_T = "WCP-0783", 1.125, 1.225, 0.3125, 0.0625  # its .step
# docs.wcproducts.com "Physical Specifications" and "Mounting Kraken X60": 11 #10-32 holes every 30 deg but at the
# bump, on a 2 in circle, 0.250 in of thread. From WCP-0940.STEP (2024-10-18), read 2026-12-23: the holes are drilled
# 0.3175 in deep, the shaft ends 1.471 in from the face, and a port opposite the bump sticks out to 1.279 in.
X60 = {"pn": "WCP-0940", "circle": 2.0, "reach": 0.25, "drilled": 0.3175, "bump": 270, "d": 2.37, "over_bump": 2.50,
       "long": 2.96, "boss": (0.75, 0.1875), "shaft": (0.3128, 1.471), "port": 1.279}
# docs.wcproducts.com, PlanetaryX "General Specs" and "Basic Features" (2026-12-23): 2.5 x 2.0 in, 1.5 in long and
# 0.75 in more per stage; six #10-32 tapped holes on a 2 in circle in the output face; a 1/2 in hex socket 0.5 in deep.
# WCP's PlanetaryX.STEP (read 2026-12-23) has the same sizes, and its holes are tapped 0.68 in deep. The trial still
# puts at most 0.25 in into them.
PX = {"kit": "WCP-1476", "stages": {3: "WCP-1473", 4: "WCP-1474", 5: "WCP-1475"}, "size": (2.5, 2.0), "base": 1.5,
      "stage": 0.75, "circle": 2.0, "holes": (0, 45, 135, 180, 225, 315), "reach": 0.25, "drilled": 0.68, "socket": 0.5}

PITCH, SHOWING = 1 / 32, 2                               # threads past the Nylock's top
MIN_ENGAGE = 0.125                                       # a screw into a tapped hole: at least 4 threads
TOO_LONG = 0.5                                           # a tip further past the nut than this is not a fit


def within(d: float, size: tuple[float, float]) -> bool:
    return size[0] <= d <= size[1]


def stack(length: float, stock: dict[float, str], most: int = 4) -> list[float] | None:
    """The fewest stock lengths that add up to `length` (within 0.002 in), longest first; None if none do."""
    sizes = sorted((s for s in stock if s <= length + 0.002), reverse=True)
    for n in range(1, most + 1):
        for c in itertools.combinations_with_replacement(sizes, n):
            if abs(sum(c) - length) <= 0.002:
                return list(c)
    return None


def through_bolt(grip: float) -> float | None:
    need = grip + NUT_H + SHOWING * PITCH
    return next((s for s in sorted(SCREWS) if s >= need - 1e-6), None)


def motor_bolt(grip: float, reach: float) -> float | None:
    """The longest that goes no further than `reach` into the tapped hole: its usable thread, short of its bottom."""
    fits = [s for s in SCREWS if grip + MIN_ENGAGE - 1e-6 <= s <= grip + reach + 1e-6]
    return max(fits, default=None)
