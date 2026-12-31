#!/usr/bin/env python3
"""Lay a robot's wires in shared straight lanes. Python 3.8 or later, no packages.

  python wires.py wires.json robot/project

Give it the list of cables and a few lanes. It routes every cable port, lane, lane, port, puts the cables of a lane
side by side, sets the bends, adds a tie every 90 mm, and writes one part for each conductor plus wires.asm.txt.
It prints each cable's length, the tie slots to cut in the pan (paste them into pan.json) and what doesn't fit.

{
  "lanes": {
    "spine": {"from": [0, -250, 47], "to": [0, 250, 47]},     along X or Y, at the height of the surface it lies on
    "left":  {"from": [-300, 60, 47], "to": [300, 60, 47], "ties": false}
  },
  "cables": [
    {"name": "FL drive", "kind": "power", "awg": 12, "breaker": 40,
     "from": {"at": [40, 100, 70], "out": [1, 0, 0]},          a port and the way the wire leaves it
     "lanes": ["spine", "left"],                               in the order the cable uses them
     "to": {"at": [-280, 260, 90], "out": [0, -1, 0]}},
    {"name": "CAN 1", "kind": "can", "from": {...}, "lanes": ["left"], "to": {...}},
    {"name": "Battery plus", "kind": "plus", "awg": 6, "from": {...}, "to": {...}}   one wire alone: plus or minus
  ]
}

"from" and "to" can also name a mounting point of the design, such as "electronics.pdh.right_3". places.py then works out
where it is. Take each port's place from the manufacturer's part, never by eye. Millimetres, Z up. The
red wire goes on the side that the first plug's x points to. {"port": "electronics.pdh.right_3", "swap": true} turns it round.
"""
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import places

# wire: (outside diameter with its insulation, usual bend radius, least bend radius, grams a metre)
AWG = {4: (8.4, 32, 28, 240), 6: (7.0, 28, 24, 155), 10: (4.6, 14, 9.5, 62), 12: (3.9, 12, 7.8, 40), 14: (3.3, 10, 6.6, 26),
       16: (2.7, 9, 5.4, 18), 18: (2.1, 8, 4.2, 12), 22: (1.6, 7, 3, 6)}
COLORS = {"power": (("plus", "#c8202a"), ("minus", "#17181a")), "can": (("high", "#e8c81e"), ("low", "#2f9e44")),
          "plus": (("plus", "#c8202a"),), "minus": (("minus", "#17181a"),)}


def sub(a, b): return [x - y for x, y in zip(a, b)]
def add(a, b, k=1.0): return [x + k * y for x, y in zip(a, b)]
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def size(a): return math.sqrt(dot(a, a))
def unit(a): return [x / (size(a) or 1) for x in a]
def cross(a, b): return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def tidy(path):
    """Without doubled points and points in the middle of a straight."""
    out = []
    for p in path:
        if out and size(sub(p, out[-1])) < .05:
            continue
        out.append(p)
        while len(out) > 2 and size(cross(unit(sub(out[-2], out[-3])), unit(sub(out[-1], out[-2])))) < 1e-4:
            del out[-2]
    return out


def side_by_side(path, off):
    """The path moved sideways, for the second wire of a pair."""
    path, sides = tidy(path), []
    for a, b in zip(path, path[1:]):
        s = cross(unit(sub(b, a)), [0, 0, 1])
        sides.append(unit(s) if size(s) > .3 else None)
    for i, s in enumerate(sides):  # a wire that goes straight up keeps the side of its neighbour
        if s is None:
            sides[i] = next((t for t in sides[i + 1:] if t), None) if not i or sides[i - 1] is None else sides[i - 1]
    if not any(sides):
        sides = [[1, 0, 0]] * len(sides)
    out = [add(path[0], sides[0], off)]
    for i in range(1, len(path) - 1):
        m = add(sides[i - 1], sides[i])
        k = 1 + dot(sides[i - 1], sides[i])
        out.append(add(path[i], [x / max(k, .3) for x in m], off))
    return out + [add(path[-1], sides[-1], off)]


def bend(path, usual, least):
    """The largest bend up to the usual one that every corner has room for."""
    room = 1e9
    for i in range(1, len(path) - 1):
        a, b = sub(path[i], path[i - 1]), sub(path[i + 1], path[i])
        turn = math.acos(max(-1, min(1, dot(unit(a), unit(b)))))
        if turn < .01:
            continue
        la = size(a) * (1 if i == 1 else .5)
        lb = size(b) * (1 if i == len(path) - 2 else .5)
        room = min(room, .97 * min(la, lb) / math.tan(turn / 2))
    return min(usual, room), room >= least


def ease(path, usual, least):
    """Take out short jogs, so that every corner has room for a real bend. Both ends still leave their plugs straight."""
    path = tidy(path)
    while len(path) > 4:
        now = bend(path, 99, least)[0]
        if now >= 1.15 * usual:
            break
        tries = [path[:i] + path[i + 1:] for i in range(2, len(path) - 2)]
        tries += [path[:i] + [[(a + b) / 2 for a, b in zip(path[i], path[i + 1])]] + path[i + 2:] for i in range(2, len(path) - 3)]
        best = max(tries, key=lambda p: bend(p, 99, least)[0], default=None)
        if best is None or bend(best, 99, least)[0] <= now + .05:
            break
        path = tidy(best)
    return path


def route(c, lanes, slot, layer, stub=1.0, over=0.0):
    """Port, straight out, over to the lane, down into its slot, along it, and so on to the other port."""
    d, usual, least, _ = AWG[c["awg"]]
    out = max(usual * 1.6, 15) * stub
    a, b = c["from"], c["to"]
    pa, pb = add(a["at"], unit(a["out"]), out), add(b["at"], unit(b["out"]), out)
    path = [a["at"], pa]
    names = c.get("lanes", [])
    here = pa
    runs = []
    # A plug that points up needs room to turn round: go over to the lane first, then down onto it
    up_a = names and unit(a["out"])[2] > .7 and pa[2] > lanes[names[0]]["from"][2] + 2 * least
    up_b = names and unit(b["out"])[2] > .7 and pb[2] > lanes[names[-1]]["from"][2] + 2 * least
    for n, name in enumerate(names):
        L = lanes[name]
        k = 0 if L["along"] == "x" else 1
        q = 1 - k
        line = L["from"][q] + slot[c["name"], name]
        z = L["from"][2] + d / 2 + .3
        top = z + layer
        enter = [0, 0, top]
        enter[q], enter[k] = line, here[k]
        # Straight above the lane there is no room to turn across it, so turn along it
        arch, last = 3 * usual, n + 1 == len(names)
        if n == 0 and up_a and abs(line - here[q]) < arch:
            far = pb[k] if last else lanes[names[1]]["from"][k] if lanes[names[1]]["along"] != L["along"] else pb[k]
            enter[k] += arch if far > here[k] else -arch
        if n == 0:
            path.append([enter[0], enter[1], pa[2]] if up_a else [here[0], here[1], top])
        path.append(enter)
        # leave where the next lane, or the port, is
        if n + 1 < len(names):
            M = lanes[names[n + 1]]
            leave = M["from"][k] + slot[c["name"], names[n + 1]] if M["along"] != L["along"] else (L["from"][k] + L["to"][k]) / 2
        else:
            leave = pb[k]
            if up_b and abs(line - pb[q]) < arch:
                leave -= arch if pb[k] > enter[k] else -arch
        run = leave - enter[k]
        w = 1 if run > 0 else -1
        r1 = usual * 2.1
        if abs(run) > 2 * r1 + 2 * layer + 2 * usual:  # room to come down onto the surface, at 45 degrees
            for t, h in ((r1, top), (r1 + layer, z)):
                p = list(enter); p[k] += w * t; p[2] = h; path.append(p)
            for t, h in ((r1 + layer, z), (r1, top)):
                p = list(enter); p[k] = leave - w * t; p[2] = h; path.append(p)
            runs.append((name, enter[k] + w * (r1 + layer), leave - w * (r1 + layer)))
        end = list(enter); end[k] = leave; path.append(end)
        here = end
    if not names and over:  # no lane: up and over what is in the way
        high = max(pa[2], pb[2]) + over
        path += [[pa[0], pa[1], high], [pb[0], pb[1], high]]
    if names:
        path.append([path[-1][0], path[-1][1], pb[2]] if up_b else [pb[0], pb[1], path[-1][2]])
    path += [pb, b["at"]]
    return ease(path, usual, least), runs


def gap(a, b, c, d):
    """Least distance between the straight pieces ab and cd."""
    u, v, w = sub(b, a), sub(d, c), sub(a, c)
    A, B, C, D, E = dot(u, u), dot(u, v), dot(v, v), dot(u, w), dot(v, w)
    den = A * C - B * B
    s = max(0, min(1, (B * E - C * D) / den)) if den > 1e-9 else 0
    t = (B * s + E) / C if C > 1e-9 else 0
    if t < 0 or t > 1:
        t = max(0, min(1, t))
        s = max(0, min(1, (B * t - D) / A)) if A > 1e-9 else 0
    return size(sub(add(a, u, s), add(c, v, t)))


BOXES = {}


def boxes(p):
    """The box round a path and round each of its straight pieces, worked out once. Holding the path keeps its id its own."""
    if id(p) not in BOXES:
        each = [([min(u, v) for u, v in zip(a, b)], [max(u, v) for u, v in zip(a, b)], a, b) for a, b in zip(p, p[1:])]
        whole = [min(c) for c in zip(*p)], [max(c) for c in zip(*p)]
        BOXES[id(p)] = p, whole, each
    return BOXES[id(p)][1:]


def apart(s, t, far):
    """The boxes alone show that these two are further apart than `far`."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz), (dx, dy, dz) = s[0], s[1], t[0], t[1]
    return cx - bx > far or ax - dx > far or cy - by > far or ay - dy > far or cz - bz > far or az - dz > far


def touching(paths, laid):
    """Names of the cables already laid that these conductors run into."""
    hit = set()
    for p, d in paths:
        whole, each = boxes(p)
        for name, q, e in laid:
            if name in hit:
                continue
            far = (d + e) / 2 - .05
            other, pieces = boxes(q)
            if apart(whole, other, far + 1e-6):
                continue
            if any(gap(s[2], s[3], t[2], t[3]) < far for s in each if not apart(s, other, far + 1e-6)
                   for t in pieces if not apart(s, t, far + 1e-6)):
                hit.add(name)
    return hit


def options(c, lanes, slot):
    """The ways to lay one cable, best first: low before high, and short straight pieces at the plugs before long ones."""
    d, usual, least, _ = AWG[c["awg"]]
    flip = 1
    if c["from"].get("x"):  # plus goes on the side that the plug's x points to
        flip = -1 if dot(cross(unit(c["from"]["out"]), [0, 0, 1]), c["from"]["x"]) > .3 else 1
    if c["from"].get("swap"):
        flip = -flip
    found = []
    for level in range(6):
        for stub in (1.0, 1.5, .75, 2.1, 2.8):
            path, runs = route(c, lanes, slot, max(1.35 * d, 5) + level * 4.6, stub, level * 1.2 * usual)
            pair = [path] if len(COLORS[c["kind"]]) == 1 else [side_by_side(path, flip * k * (d / 2 + .15)) for k in (-1, 1)]
            tight = sum(not bend(p, usual, least)[1] for p in pair)
            if len(pair) == 2 and touching([(pair[0], d)], [("", pair[1], d)]):
                tight += 1
            found.append((tight, len(found), runs, pair))
    return sorted(found, key=lambda o: o[:2])


def choose(cables, lanes, slot):
    """Lay every cable. Those that end up in each other's way are laid first in the next try."""
    ways = {c["name"]: options(c, lanes, slot) for c in cables}
    line, best = [c["name"] for c in cables], None
    d = {c["name"]: AWG[c["awg"]][0] for c in cables}
    for _ in range(12):
        laid, now = [], {}
        for n in line:
            pick = None
            for tight, _, runs, pair in ways[n]:
                hit = touching([(p, d[n]) for p in pair], laid)
                score = tight * 3 + len(hit)
                if pick is None or score < pick[0]:
                    pick = (score, hit, runs, pair)
                if not score:
                    break
            now[n] = pick[1:]
            laid += [(n, p, d[n]) for p in pick[3]]
        bad = [n for n in line if now[n][0]]
        if best is None or len(bad) < best[0]:
            best = (len(bad), now)
        if not bad:
            break
        line = bad + [n for n in line if n not in bad]
    return best[1]


def mm(v):
    s = ("%.2f" % (v + 0.0)).rstrip("0").rstrip(".")
    return "0" if s in ("0", "-0") else s + " mm"


def vec(p):
    return "[" + ", ".join(mm(v) for v in p) + "]"


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    s, folder = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), Path(sys.argv[2])
    lanes, cables, faults = s["lanes"], s["cables"], []
    for n, L in lanes.items():
        d = sub(L["to"], L["from"])
        L["along"] = "x" if abs(d[0]) >= abs(d[1]) else "y"
        if min(abs(d[0]), abs(d[1])) > .01 or abs(d[2]) > .01:
            sys.exit("Lane %s has to run along X or Y at one height" % n)
    design = places.Design(folder)
    for c in cables:
        for end in ("from", "to"):
            if isinstance(c[end], str):
                c[end] = design.port(c[end])
            elif "port" in c[end]:
                c[end].update(design.port(c[end]["port"]))
        c.setdefault("awg", 22 if c["kind"] == "can" else 12)
        c["wide"] = len(COLORS[c["kind"]]) * AWG[c["awg"]][0] + 1.2
    # Slots: cables that turn off to the same side lie on that side, the first to leave outermost
    slot, wide = {}, {}
    for n, L in lanes.items():
        k = 0 if L["along"] == "x" else 1
        q = 1 - k

        def order(c):
            side = sum(1 if c[e]["at"][q] > L["from"][q] else -1 for e in ("from", "to"))
            reach = abs(c["to"]["at"][k] - c["from"]["at"][k])
            return (side, -reach if side >= 0 else reach, c["name"])
        def span(c):
            """The stretch of the lane that a cable takes, with room for its turns."""
            i, names = c["lanes"].index(n), c["lanes"]
            a = lanes[names[i - 1]]["from"][k] if i else c["from"]["at"][k]
            b = lanes[names[i + 1]]["from"][k] if i + 1 < len(names) else c["to"]["at"][k]
            return min(a, b) - 20, max(a, b) + 20
        users = sorted((c for c in cables if n in c.get("lanes", [])), key=order)
        placed = []  # (from, to, far edge): cables that never pass each other share a slot
        for c in users:
            lo, hi = span(c)
            x = max((e for a, b, e in placed if a < hi and b > lo), default=0.0)
            slot[c["name"], n] = x + c["wide"] / 2
            placed.append((lo, hi, x + c["wide"]))
        wide[n] = max((e for _, _, e in placed), default=0.0)
        for c in users:
            slot[c["name"], n] -= wide[n] / 2
    ties, rows, parts, total = {}, [], [], 0.0
    for old in list(folder.glob("wire_*.part.txt")):
        old.unlink()
    chosen = choose(cables, lanes, slot)
    for c in cables:
        d, usual, least, grams = AWG[c["awg"]]
        hit, runs, pair = chosen[c["name"]]
        for other in sorted(hit):
            faults.append("%s runs into %s. Swap their terminals, move a lane, or give one of them another lane" % (c["name"], other))
        for name, a, b in runs:
            ties.setdefault(name, []).append((min(a, b), max(a, b)))
        both = []
        for j, (what, color) in enumerate(COLORS[c["kind"]]):
            p = pair[j]
            r, fits = bend(p, usual, least)
            if not fits:
                faults.append("%s: a bend of %.1f mm, under the least of %.1f mm. Move the port or the lane" % (c["name"], r, least))
            n = "wire_" + re.sub(r"[^a-z0-9]+", "_", c["name"].lower()).strip("_") + "_" + what
            along = sum(size(sub(b, a)) for a, b in zip(p, p[1:]))
            both.append(along)
            total += along * grams / 1000
            text = ["partdown 3", 'part "WIRE - %s, %s" {' % (c["name"].replace('"', ""), what), "  // Laid by wires.py from wires.json",
                    '  material "Wire" (density: %d kg/m3)' % round(grams / 1000 / (math.pi * d * d / 4 * 1e-6)), '  color "%s"' % color,
                    "  wire = tube(along: [%s], d: %s, bend: %s)" % (", ".join(map(vec, p)), mm(d), mm(max(r, d * .55))), "}", ""]
            (folder / (n + ".part.txt")).write_text("\n".join(text), encoding="utf-8", newline="\n")
            parts.append(n)
        rows.append((c["name"], c["kind"], c["awg"], c.get("breaker", ""), sum(both) / len(both)))
    # A tie every 90 mm where a lane has cables in it, with two slots in the sheet under it
    slots, rings = [], []
    everything = [(n, p, AWG[c["awg"]][0]) for c in cables for n in (c["name"],) for p in chosen[n][2]]
    for name, spans in ties.items():
        L = lanes[name]
        if L.get("ties") is False:
            continue
        k = 0 if L["along"] == "x" else 1
        lo, hi = min(a for a, _ in spans), max(b for _, b in spans)
        n = max(1, math.ceil((hi - lo) / 90))
        w, z = wide[name] / 2 + 2.4, L["from"][2]
        tall = max(AWG[c["awg"]][0] for c in cables if name in c.get("lanes", [])) + 1.6
        low, step = z - L.get("sheet", 3.175) - 1.3, (hi - lo) / n
        for i in range(n):
            best = None
            for shift in (0, .1, -.1, .2, -.2, .3, -.3, .4, -.4):  # beside a cable that climbs or crosses, not through it
                t = lo + (i + .5 + shift) * step
                if not any(a <= t <= b for a, b in spans):
                    continue
                ring = [(-w, low), (w, low), (w, z + tall), (-w, z + tall), (-w, low)]
                m = L["from"][1 - k]
                ring = [[t, m + a, b] if k == 0 else [m + a, t, b] for a, b in ring]
                hit = len(touching([(ring, 2.4)], everything))
                if best is None or hit < best[0]:
                    best = (hit, t, ring)
            if best is None:
                continue
            t, ring = best[1:]
            at = [0.0, 0.0]
            at[k], at[1 - k] = t, L["from"][1 - k]
            slots.append({"at": [round(v, 1) for v in at], "along": L["along"], "half": round(wide[name] / 2 + 2.4, 1)})
            rings.append("  tie%d = tube(along: [%s], d: 2.4 mm, bend: 0)" % (len(rings), ", ".join(map(vec, ring))))
    if rings:
        (folder / "wire_ties.part.txt").write_text("\n".join(
            ["partdown 3", 'part "WIRE - zip ties" {', "  bought", '  material "PA12"', '  color "#101112"'] + rings + ["}", ""]),
            encoding="utf-8", newline="\n")
        parts.append("wire_ties")
    asm = ["partdown 3", "// Every wire, laid by wires.py. Off until show_wires is 1. The viewer has a button for it.", 'assembly "WIRES" {',
           "  param show_wires: count = 0 in 0..1"]
    asm += ['  use %s = part("%s.part", copies: show_wires)' % (p, p) for p in parts]
    (folder / "wires.asm.txt").write_text("\n".join(asm + ["}", ""]), encoding="utf-8", newline="\n")
    for r in rows:
        print("%-22s %-6s %2s AWG  %-4s %5.0f mm" % (r[0], r[1], r[2], "%s A" % r[3] if r[3] else "", r[4]))
    print("%d cables, %d ties, %.2f kg (%.2f lb) of wire" % (len(rows), len(slots), total / 1000, total / 1000 * 2.2046))
    print('"slots": ' + json.dumps(slots))
    for f in faults:
        print("FIX " + f)
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main())
