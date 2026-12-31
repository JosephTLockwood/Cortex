#!/usr/bin/env python3
"""Draw the 2D sketch that a robot starts from: side and top view, at real size. Python 3.8 or later, no packages.

  python sketch.py sketch.json robot/sketch.html

The user reviews this page before anything is made in 3D. sketch.json holds real sizes in mm. In the side view a point is
[Y, Z], with the front to the right and the carpet at 0. In the top view it is [X, Y], with the front up.

{
  "title": "Cargo robot", "why": "One line on why this layout",
  "frame": [685.8, 685.8],                      width (X), length (Y), without bumpers
  "bumper": {"z": [63, 190], "thick": 85},      leave out if there is none
  "limits": {"height": 1219, "reach": 304.8, "source": "Manual 2019, R4 and R5"},
  "positions": ["Load", "Eject"],               buttons. A shape with "in" shows only in those
  "shapes": [
    {"view": "side", "name": "Bottom roller, spins", "kind": "moving", "circle": [190, 490], "d": 101.6},
    {"view": "side", "name": "Uprights", "kind": "frame", "line": [[89, 95], [89, 880]], "wide": 50.8},
    {"view": "side", "name": "Cargo, 13 in", "kind": "piece", "circle": [20, 760], "d": 330, "in": ["Load"]},
    {"view": "top", "name": "Battery", "kind": "electronics", "box": [0, 0], "size": [167, 181]},
    {"view": "side", "name": "Low port", "kind": "field", "line": [[460, 495], [460, 902]]}
  ],
  "dims": [{"view": "side", "from": [190, 0], "to": [190, 490]}],
  "facts": [["Roller speed", "2.5 m/s at the ball"], ["Not sure yet", "Compression, 1 in assumed"]]
}

kind sets the color: frame, moving, fixed, piece, field, electronics, motor.
"""
import html
import json
import math
import sys
from pathlib import Path

COLOR = {"frame": "#7d858d", "moving": "#1f6feb", "fixed": "#3b4249", "piece": "#e8720c", "field": "#a24bc4",
         "electronics": "#2a9d62", "motor": "#c8202a"}


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    s = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    w, l = s["frame"]
    b, lim = s.get("bumper") or {}, s.get("limits") or {}
    t = b.get("thick", 0)
    names = s.get("positions") or []
    shapes = list(s.get("shapes") or [])
    e = lambda v: html.escape(str(v), quote=True)
    problems = []

    def points(o):
        if "circle" in o:
            (x, y), r = o["circle"], o["d"] / 2
            return [(x - r, y - r), (x + r, y + r)]
        if "box" in o:
            (x, y), (a, c) = o["box"], o["size"]
            return [(x - a / 2, y - c / 2), (x + a / 2, y + c / 2)]
        r = o.get("wide", 6) / 2
        return [(x + d, y + d) for x, y in o["line"] for d in (-r, r)]

    def view(kind):
        half = (l if kind == "side" else w) / 2
        mine = [o for o in shapes if o["view"] == kind]
        every = [p for o in mine for p in points(o)]
        every += [(-half - t, 0), (half + t, 0)]
        if kind == "side":
            every += [(0, lim.get("height", 0)), (half + lim.get("reach", 0), 0), (-half - lim.get("reach", 0), 0)]
        else:
            every += [(0, -l / 2 - t), (0, l / 2 + t)]
        x0, x1 = min(p[0] for p in every) - 60, max(p[0] for p in every) + 60
        y0, y1 = min(p[1] for p in every) - 50, max(p[1] for p in every) + 60
        font = max(20.0, (x1 - x0) / 46)
        f = lambda x, y: "%.1f %.1f" % (x, -y)
        g = []

        def rect(cx, cy, a, c, style, r=0):
            g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%g" %s/>' % (cx - a / 2, -cy - c / 2, a, c, r, style))
        dash = 'fill="none" stroke="#d1242f" stroke-width="2.5" stroke-dasharray="14 9"'
        if kind == "side":
            g.append('<path d="M%s L%s" stroke="#444" stroke-width="3"/>' % (f(x0, 0), f(x1, 0)))
            if lim.get("height"):
                r = half + lim.get("reach", 0)
                g.append('<path d="M%s L%s L%s L%s" %s/>' % (f(-r, 0), f(-r, lim["height"]), f(r, lim["height"]), f(r, 0), dash))
                g.append('<text x="%.0f" y="%.0f" class="r">Limit: %.1f in high%s</text>' % (-r + 8, -lim["height"] + 1.3 * font, lim["height"] / 25.4,
                         ", %.1f in past the frame" % (lim["reach"] / 25.4) if lim.get("reach") else ""))
            for y in (-half + 79.4, half - 79.4):  # MK5n wheel
                g.append('<circle cx="%.1f" cy="-50.8" r="50.8" fill="#d8dde2" stroke="#666" stroke-width="2"/>' % y)
            rect(0, 69.85, l, 50.8, 'fill="#c3c9cf" stroke="#555" stroke-width="2"')
            if b:
                z0, z1 = b["z"]
                for q in (-1, 1):
                    rect(q * (half + t / 2), (z0 + z1) / 2, t, z1 - z0, 'fill="#1b4fd1" fill-opacity=".8"', 14)
        else:
            if b:
                rect(0, 0, w + 2 * t, l + 2 * t, 'fill="#1b4fd1" fill-opacity=".8"', 30)
                rect(0, 0, w, l, 'fill="#fff"')
            rect(0, 0, w - 25.4, l - 25.4, 'fill="none" stroke="#c3c9cf" stroke-width="25.4"')
            for x in (-1, 1):
                for y in (-1, 1):
                    rect(x * (w / 2 - 79.4), y * (l / 2 - 79.4), 158.8, 158.8, 'fill="#d8dde2" stroke="#666" stroke-width="2"', 8)
            g.append('<text x="0" y="%.0f" text-anchor="middle">Front</text>' % (-l / 2 - t - 14))
        for o in mine:
            c = COLOR.get(o.get("kind"), "#3b4249")
            tag = ' class="p" data-in="%s"' % e("|".join(o["in"])) if o.get("in") else ""
            tip = "<title>%s</title>" % e(o.get("name", ""))
            dashed = ' stroke-dasharray="10 7"' if o.get("kind") == "field" else ""
            if "circle" in o:
                x, y = o["circle"]
                g.append('<g%s>%s<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" fill-opacity=".22" stroke="%s" stroke-width="3"%s/>'
                         '<circle cx="%.1f" cy="%.1f" r="4" fill="%s"/></g>' % (tag, tip, x, -y, o["d"] / 2, c, c, dashed, x, -y, c))
            elif "box" in o:
                (x, y), (a, d) = o["box"], o["size"]
                g.append('<g%s>%s<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="5" fill="%s" fill-opacity=".22" stroke="%s" stroke-width="3"%s/></g>'
                         % (tag, tip, x - a / 2, -y - d / 2, a, d, c, c, dashed))
            else:
                d = "M" + " L".join(f(*p) for p in o["line"])
                g.append('<g%s>%s<path d="%s" fill="none" stroke="%s" stroke-opacity="%s" stroke-width="%.1f" stroke-linejoin="round"%s/></g>'
                         % (tag, tip, d, c, ".45" if o.get("wide", 6) > 12 else "1", o.get("wide", 6), dashed))
            if kind == "side" and o.get("kind") not in ("field", "piece"):
                for x, y in points(o):
                    if lim.get("height") and y > lim["height"] + .5:
                        problems.append("%s is %.0f mm above the height limit" % (o.get("name", "A shape"), y - lim["height"]))
                        break
                    if lim.get("reach") and abs(x) > half + lim["reach"] + .5:
                        problems.append("%s reaches %.0f mm too far" % (o.get("name", "A shape"), abs(x) - half - lim["reach"]))
                        break
        seen = []
        for o in mine:  # labels, moved apart when they would sit on each other
            if not o.get("name"):
                continue
            q = points(o)
            x, y = max(p[0] for p in q) + 10, (min(p[1] for p in q) + max(p[1] for p in q)) / 2
            long = len(o["name"]) * .56 * font
            if x + long > x1:
                x = min(p[0] for p in q) - 10 - long
            while any(abs(y - v) < 1.2 * font and x < u + m and u < x + long for u, v, m in seen):
                y -= 1.2 * font
            seen.append((x, y, long))
            tag = ' class="p" data-in="%s"' % e("|".join(o["in"])) if o.get("in") else ""
            g.append('<text x="%.1f" y="%.1f" fill="%s"%s>%s</text>' % (x, -y + .35 * font, COLOR.get(o.get("kind"), "#3b4249"), tag, e(o["name"])))
        for o in s.get("dims") or []:
            if o["view"] != kind:
                continue
            p, q = o["from"], o["to"]
            n = math.hypot(q[0] - p[0], q[1] - p[1])
            g.append('<path d="M%s L%s" stroke="#111" stroke-width="1.6" marker-start="url(#a)" marker-end="url(#a)"/>' % (f(*p), f(*q)))
            g.append('<text x="%.1f" y="%.1f" class="d">%s</text>' % ((p[0] + q[0]) / 2 + 6, -(p[1] + q[1]) / 2 - 5,
                     e(o.get("text") or "%.2f in" % (n / 25.4))))
        return '<svg font-size="%.0f" viewBox="%.0f %.0f %.0f %.0f">%s</svg>' % (font, x0, -y1, x1 - x0, y1 - y0, "".join(g))
    side, top = view("side"), view("top")
    facts = [["Frame", "%.4g x %.4g in" % (w / 25.4, l / 25.4)]] + (s.get("facts") or [])
    if lim.get("source"):
        facts.append(["Limits from", lim["source"]])
    page = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s</title><style>body{font:16px/1.45 system-ui,sans-serif;margin:0;padding:24px;color:#1c2024;background:#fff}
h1{font-size:24px;margin:0 0 4px}h2{font-size:15px;margin:0 0 8px;color:#59636e}p{margin:0 0 16px;color:#59636e}
.v{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%%,460px),1fr));gap:24px}svg{width:100%%;height:auto;max-height:78vh}
text{font-family:system-ui,sans-serif}.d{fill:#111}.r{fill:#d1242f}
button{font:inherit;padding:8px 16px;margin:0 8px 16px 0;border:1px solid #ccd3da;border-radius:99px;background:#fff;cursor:pointer}
button[aria-pressed=true]{background:#1c2024;color:#fff}table{border-collapse:collapse;margin-top:16px}
td{padding:6px 24px 6px 0;border-top:1px solid #e4e8ec;vertical-align:top}</style>
<svg width="0" height="0" style="position:absolute"><marker id="a" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="6" markerHeight="6"><circle cx="5" cy="5" r="4"/></marker></svg>
<h1>%s</h1><p>%s</p><div>%s</div><div class="v"><section><h2>Side view, front to the right</h2>%s</section><section><h2>Top view</h2>%s</section></div>
<table>%s</table><script>
const b=[...document.querySelectorAll('button')],p=[...document.querySelectorAll('.p')];
function show(n){b.forEach(x=>x.setAttribute('aria-pressed',x.textContent===n));p.forEach(x=>x.style.display=x.dataset.in.split('|').includes(n)?'':'none')}
b.forEach(x=>x.onclick=()=>show(x.textContent));if(b.length)show(b[0].textContent)</script></html>""" % (
        e(s["title"]), e(s["title"]), e(s.get("why", "")), "".join("<button>%s</button>" % e(n) for n in names), side, top,
        "".join("<tr><td>%s</td><td>%s</td></tr>" % (e(a), e(c)) for a, c in facts))
    Path(sys.argv[2]).write_text(page, encoding="utf-8", newline="\n")
    print("Wrote %s" % sys.argv[2])
    for q in problems:
        print("FIX " + q)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
