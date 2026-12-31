#!/usr/bin/env python3
"""Draw a belly pan for this robot, with one even hexagon grid cut out of it. Python 3.8 or later, no packages.

  python pan.py pan.json robot/project/belly_pan.part.txt

Do it last, when the electronics and the wires have their places. pan.json describes this robot's pan (mm, seen from
above, X to the right, Y to the intake side):

{
  "title": "Belly pan",
  "z": 44.45,                                   top of the sheet. Under the rails: the rails' underside
  "thick": 3.175,
  "material": "6061-T6",  "color": "#c4c9ce",
  "outline": [[-341, -145], [-215, -145], ...],  the pan's edge, round the swerve modules
  "holes": [{"at": [330.2, 25.4], "d": 4.9}],    rivets into the rails, screws of the electronics
  "solid": [{"at": [0, 60], "size": [120, 230]}, {"at": [90, 0], "d": 30}],   no pockets here
  "openings": [{"at": [200, 40], "size": [30, 20]}],   for wires and plugs
  "slots": [{"at": [10, 50], "along": "x"}],     tie slots, as printed by wires.py
  "cell": 38.1,  "rib": 6.35,  "border": 15,     hexagon across flats, metal between two, solid edge
}

Only the outline is needed. "z", "thick" and the rest have the defaults above.
"""
import json
import math
import sys
from pathlib import Path


def inside(p, poly):
    x, y = p
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def edge_distance(p, poly):
    best = 1e9
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        dx, dy = x2 - x1, y2 - y1
        t = max(0, min(1, ((p[0] - x1) * dx + (p[1] - y1) * dy) / ((dx * dx + dy * dy) or 1)))
        best = min(best, math.hypot(p[0] - x1 - t * dx, p[1] - y1 - t * dy))
    return best


def area(poly):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))) / 2


def mm(v):
    s = ("%.3f" % (v + 0.0)).rstrip("0").rstrip(".")
    return "0" if s in ("0", "-0") else s + " mm"


def pt(p):
    return "[%s, %s]" % (mm(p[0]), mm(p[1]))


def pts(ps):
    return "[" + ", ".join(pt(p) for p in ps) + "]"


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    s = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    outline = s["outline"]
    cell, rib, border = s.get("cell", 38.1), s.get("rib", 6.35), s.get("border", 15)
    z, thick = s.get("z", 44.45), s.get("thick", 3.175)
    holes, solid, openings, slots = (s.get(k, []) for k in ("holes", "solid", "openings", "slots"))
    pads = [(h["at"], h["d"] / 2 + 6) for h in holes]                       # round: middle, radius
    boxes = []                                                             # square: middle, half sizes
    for a in solid:
        if "d" in a:
            pads.append((a["at"], a["d"] / 2))
        else:
            boxes.append((a["at"], a["size"][0] / 2, a["size"][1] / 2))
    boxes += [(o["at"], o["size"][0] / 2 + 8, o["size"][1] / 2 + 8) for o in openings]
    for t in slots:  # a pad of solid metal under each of the two slots
        h = t.get("half", 6)
        for k in (-h, h):
            c = [t["at"][0], t["at"][1] + k] if t["along"] == "x" else [t["at"][0] + k, t["at"][1]]
            boxes.append((c, 6.5, 6.5))

    def free(p):
        return (inside(p, outline) and edge_distance(p, outline) >= border
                and all(math.hypot(p[0] - c[0], p[1] - c[1]) >= r for c, r in pads)
                and not any(abs(p[0] - c[0]) < w and abs(p[1] - c[1]) < h for c, w, h in boxes))
    # The grid, centred on the pan. A cell stays if most of it is free, so no slivers are left over.
    xs, ys = [p[0] for p in outline], [p[1] for p in outline]
    mx, my = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    step, up, big = cell + rib, (cell + rib) * math.sqrt(3) / 2, cell / math.sqrt(3)
    hexagon = [(big * math.sin(math.radians(60 * k)), big * math.cos(math.radians(60 * k))) for k in range(6)]
    probe = [(big * r * math.cos(a), big * r * math.sin(a)) for r in (.2, .45, .7, .88)
             for a in [math.pi * k / 8 for k in range(16)]]
    rows, cols = int((max(ys) - my) / up) + 2, int((max(xs) - mx) / step) + 2
    cells, cut = [], 0.0
    for j in range(-rows, rows + 1):
        for i in range(-cols, cols + 1):
            c = (mx + (i + (j % 2) / 2) * step, my + j * up)
            part = sum(free((c[0] + a, c[1] + b)) for a, b in probe) / len(probe)
            if part >= .45:
                cells.append(c)
                cut += part * cell * cell * math.sqrt(3) / 2
    out = ["partdown 3", 'part "%s" {' % s.get("title", "Belly pan"),
           "  // Drawn for this robot by pan.py. Change pan.json and run it again: don't edit the cells by hand.",
           '  material "%s"' % s.get("material", "6061-T6"), '  color "%s"' % s.get("color", "#c4c9ce"),
           "  made by cnc_router", "  sketch plan on xy(%s) {" % mm(z), "    blank = polygon(%s, corner: 5 mm)" % pts(outline)]
    shape = "blank"
    if cells:
        out += ["    cell = polygon(%s)" % pts(hexagon), "    grid = repeat(cell, at: %s)" % pts(cells),
                "    field = offset(polygon(%s), %s)" % (pts(outline), mm(-border))]
        keep = ["repeat(circle(d: %s), at: %s)" % (mm(2 * r), pts([c for c, q in pads if q == r])) for r in sorted({q for _, q in pads})]
        sizes = sorted({(w, h) for _, w, h in boxes})
        keep += ["repeat(rect(%s, %s), at: %s)" % (mm(2 * w), mm(2 * h), pts([c for c, a, b in boxes if (a, b) == (w, h)])) for w, h in sizes]
        out += ["    keep%d = %s" % (n, k) for n, k in enumerate(keep)]
        shape = "blank - offset(offset((grid & field)%s, -4 mm), 4 mm)" % "".join(" - keep%d" % n for n in range(len(keep)))
    # Tie slots: two for each tie, 1/8 x 3/16 in, their long way along the wires
    for n, t in enumerate(slots):
        half = t.get("half", 6)
        pair = [(t["at"][0], t["at"][1] + k * half) if t["along"] == "x" else (t["at"][0] + k * half, t["at"][1]) for k in (-1, 1)]
        size = (4.7625, 3.175) if t["along"] == "x" else (3.175, 4.7625)
        shape += " - slot%d" % n
        out.append("    slot%d = repeat(rect(%s, %s, corner: 1.58 mm), at: %s)" % (n, mm(size[0]), mm(size[1]), pts(pair)))
    for n, o in enumerate(openings):
        shape += " - opening%d" % n
        out.append("    opening%d = rect(%s, %s, center: %s, corner: %s)"
                   % (n, mm(o["size"][0]), mm(o["size"][1]), pt(o["at"]), mm(o.get("corner", 4))))
    out += ["    outline = " + shape, "  }", "  pan = extrude(plan, %s, down: true)" % mm(thick)]
    for n, d in enumerate(sorted({h["d"] for h in holes})):
        out.append("  sketch drill%d on xy(%s) { spots = repeat(circle(d: %s), at: %s) }"
                   % (n, mm(z + 1), mm(d), pts([h["at"] for h in holes if h["d"] == d])))
        out.append("  holes%d = cut(drill%d, depth: %s)" % (n, n, mm(thick + 2)))
    out += ["  frame base = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])", "}", ""]
    Path(sys.argv[2]).write_text("\n".join(out), encoding="utf-8", newline="\n")
    full = area(outline) * thick * 2.7e-6
    print("%s: %d cells, about %.2f kg (%.2f lb), %.0f%% lighter than a plain sheet"
          % (sys.argv[2], len(cells), full - cut * thick * 2.7e-6, (full - cut * thick * 2.7e-6) * 2.2046, 100 * cut / area(outline)))


if __name__ == "__main__":
    main()
