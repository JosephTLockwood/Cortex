"""One check for a real mechanism (docs/plan.md, step 7).

    uv run python -m cortex.concept.real_check arm_drive FILE.sc          # after each change
    uv run python -m cortex.concept.real_check arm_drive FILE.sc --full   # before anything is cut

Quick: does every hole have its joint, does every bought part still fit the sizes, chain lengths, loose shafts, screw
heads too close, weight, and what moves against what in each position. Full adds what a quick look leaves out: every
part against every other one, the whole way between the positions, and whether every part is a sound solid.

A mechanism is a module with `build(values)` (a `Kit`), `POSES` (name: sizes to set), `MOVES` (part, joint, from, to)
and `REST` (the sizes it was drawn at). One whose parts all move together from one size, as a 4-bar's do, has
`WAY` instead of moves: (that size, from, to). `LIMITS`, if it has them: how far forward and how high it may ever
reach, and how far forward at the end of its way, where it starts a match. `DRIVE`, if it has it: (motor, how many,
motor turns for one turn of its size), for how fast it can move. `ROLLERS`: (motor, how many, motor turns for one roller
turn, the size that is the roller's diameter). What these say is a note, never a fault: a prototype decides.

`loads(k)`: its load list, the 5 to 10 parts that carry force, as `strength.Load`s worked out from the sizes. Less than
twice as strong as needed is a fault, unless the sum rests on a guess: then it says LOOK and a person decides.
Pockets (`Kit.pocket`): every rib and wall is measured on the plate as it is in the design, nothing may lie over one,
and it says when a size has changed since they were cut.
`wires(k)`: how much slack its wires need at each joint, as `wires.Loop`s. Their room is drawn with `Kit.wire` and
`Kit.wire_loop`, and checked against every part like any other.
"""
from __future__ import annotations

import argparse
import itertools
import math
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from cortex.calc import intake
from cortex.calc.belts import belt_for
from cortex.calc.chains import chain_for
from cortex.concept import gears, kit, side_view, stock
from cortex.concept.kit import Kit, Part, axis_of
from cortex.concept.sc_design import MM, inches, run

PLAY = 0.03                                              # in: free room along a shaft that is not loose yet
SLACK = 0.005                                            # in: how far a chain's centre may be off
WALL = 0.08                                              # in: the least left between holes, and to an edge
SPECK = 0.05                                             # mm3: less shared volume than this is touching
KEEPERS = ("shaft collar", "retaining ring")             # what holds its place on a shaft by itself
SHAFTS = ("1/2 hex shaft", "grooved hex shaft")
SOLID = ("1/2 hex spacer", "shaft collar", "16T sprocket", "24T pulley", "flex wheel")       # and gears
OUT_OF_LINE = 1 / 32                                     # in: this much of a gear's teeth may push on nothing
# lb: wcproducts.com's shop listing (`grams`) and, for the motor, WCP's docs; both read 2026-12-23
WEIGHTS = {"WCP-0940": 1.2, "WCP-1476": 0.917, "WCP-1473": 0.41, "WCP-1474": 0.41, "WCP-1475": 0.41, "WCP-1995": 0.15,
           **gears.POUNDS, "WCP-0941": 0.75, kit.BLOCK["pn"]: 0.075, "WCP-2113": 0.243, "WCP-2072": 0.287,
           "WCP-1810": 0.298}
# lb per cubic inch, for what we draw
DENSITY = {"6061-T6": 0.0975, "steel": 0.284, "polycarbonate": 0.0433, "print": 0.045, "rubber": 0.043}
MADE_OF = {"flex wheel": "rubber", "roller tube": "polycarbonate", "roller plug": "print", **dict.fromkeys((
    "#10 spacer", "1/2 hex spacer", "tube plug", "shaft collar", "1/2 hex shaft", "grooved hex shaft", "24T pulley",
    "12T pulley"), "6061-T6")}                           # any other bought part is steel
AMPS = 40                                                # what a motor's pull is worked out at
STEPS = 52                                               # looks along the whole way of a mechanism with a `WAY`


@dataclass
class Report:
    bad: list[str] = field(default_factory=list)         # a person has to act
    notes: list[str] = field(default_factory=list)
    refit: int = 0                                       # bought parts that no longer fit the sizes
    seconds: float = 0


# ------------------------------------------------------------------------------------------ what needs no SolidCraft
def place(k: Kit, p: Part) -> tuple[float, ...]:
    return tuple(k.num(e) if isinstance(e, str) else e for e in p.at)


def chains(k: Kit) -> list[str]:
    bad = []
    for name, centre, big, small, links in k.chains:
        now, right = k.num(centre), chain_for("#25", small, big, links).center_in
        if abs(now - right) > SLACK:
            way = "far apart" if now > right else "close together"
            bad.append(f"{name}: the sprockets are {abs(now - right):.3f} in too {way} for {links} links")
    return bad


def belts(k: Kit) -> list[str]:
    """Belts whose pulleys, and gears that mesh, are not where their teeth put them."""
    bad = []
    for name, centre, big, small, teeth in k.belts:
        now, right = k.num(centre), belt_for("HTD", small, big, teeth).center_in
        if abs(now - right) > SLACK:
            way = "far apart" if now > right else "close together"
            bad.append(f"{name}: the pulleys are {abs(now - right):.3f} in too {way} for a {teeth}T belt")
    for name, a, b, one, other in k.gears:
        now, right = math.dist([k.num(e) for e in a], [k.num(e) for e in b]), (one + other) / 40
        if not -0.0005 <= now - right <= 2 * SLACK:
            bad.append(f"{name}: {now:.3f} in apart, and {one}T and {other}T gears want {right:.3f} "
                       f"to {right + 0.01:.3f}")
    return bad


def thin(k: Kit) -> list[str]:
    """Flat parts with too little left between two holes, or between a hole and the edge."""
    bad = []
    for body, (axis, rim) in k.flat.items():
        # a slot's cut-out is left out: the widest hex hole is 0.58 in across
        spots = [(key[2:4], key[4] / 2) for key in k.made.get(body, ())
                 if key[1] == axis and (key[0] == "hole" or (key[0] == "cut" and key[4] < 0.6))]
        for (a, r), (b, q) in itertools.combinations(spots, 2):
            wall = math.dist(a, b) - r - q
            if wall < WALL and math.dist(a, b) > 0.001:
                bad.append(f"{body}: {wall:.3f} in between the holes at ({a[0]:.2f}, {a[1]:.2f}) "
                           f"and ({b[0]:.2f}, {b[1]:.2f})")
        for c, r in spots:
            wall = min(kit.to_line(c, *ab) for ab in zip(rim, rim[1:] + rim[:1], strict=True)) - r
            if wall < WALL:
                bad.append(f"{body}: {wall:.3f} in between the hole at ({c[0]:.2f}, {c[1]:.2f}) and the edge")
    return bad


def crowded(k: Kit) -> list[str]:
    """Screw heads side by side that would need the same room."""
    bad, screws = [], [(p, place(k, p)) for p in k.items if p.family == "#10-32 button screw"]
    for (p, a), (q, b) in itertools.combinations(screws, 2):
        if p.way == q.way:
            j = axis_of(p.way)[0]
            apart = math.dist([v for i, v in enumerate(a) if i != j], [v for i, v in enumerate(b) if i != j])
            if apart < stock.HEAD_D and abs(a[j] - b[j]) < stock.HEAD_H:
                bad.append(f"{p.where}: two screw heads {apart:.3f} in apart, and a head is {stock.HEAD_D} in wide")
    return bad


def reach(p: Part) -> tuple[float, float] | None:
    """Where a part is along its own z."""
    if p.family in ("PlanetaryX", "roller tube"):
        return (-p.length, 0) if p.family == "PlanetaryX" else (0, p.length)
    return (0, kit.LONG[p.row]) if p.family == "1/2 hex spacer" else kit.EXTENT.get(p.family)


def lined_up(k: Kit) -> list[tuple[str, list[Part]]]:
    """Gears that should mesh but stand beside each other: each pair's teeth, along their shafts. With the gears."""
    bad = []
    for name, a, b, one, other in k.gears:
        teeth = [[(p, *_along(k, p, gears.face(p.family))) for p in k.items
                  if gears.teeth_of(p.family) == t and _across(p, place(k, p), c) < 0.01]
                 for c, t in (([k.num(e) for e in a], one), ([k.num(e) for e in b], other))]
        if not all(teeth):
            bad.append((f"{name}: no {one if not teeth[0] else other}T gear is on its shaft", []))
            continue
        # how much of the narrower gear has nothing to push on, for the two that come nearest
        miss, p, q = min(((min(b - a, d - c) - (min(b, d) - max(a, c)), p, q)
                          for (p, a, b), (q, c, d) in itertools.product(*teeth)), key=lambda m: m[0])
        if miss > OUT_OF_LINE:
            bad.append((f"{name}: the {one}T and {other}T gears are out of line along their shafts, {miss:.3f} in of "
                        "teeth push on nothing", [p, q]))
    return bad


def _along(k: Kit, p: Part, size: tuple[float, float]) -> tuple[float, float]:
    j, s = axis_of(p.way)
    return tuple(sorted(place(k, p)[j] + s * v for v in size))


def _across(p: Part, at: tuple, c: list[float]) -> float:
    j = axis_of(p.way)[0]
    return math.dist([v for i, v in enumerate(at) if i != j], c)


def knocks(k: Kit) -> list[tuple[str, list[Part]]]:
    """A gear's teeth too close to something on another shaft that they don't mesh with. Gears are drawn without teeth,
    so SolidCraft can't see this."""
    bad, round_ = [], []
    for p in k.items:
        j, at = axis_of(p.way)[0], place(k, p)
        c = [v for i, v in enumerate(at) if i != j]
        if p.family in SHAFTS:
            round_.append((p, j, c, 0.5 / math.sqrt(3), *_along(k, p, (0, p.length))))
        for r, *ends in kit.feet(p.family, p.length or kit.LONG.get(p.row)):
            if not isinstance(r, list):
                round_.append((p, j, c, r, *_along(k, p, tuple(ends))))
    pairs = []
    for _, x, y, t, u in k.gears:
        x, y = ([k.num(e) for e in v] for v in (x, y))
        pairs += [(x, t, y, u), (y, u, x, t)]
    for g, j, c, r, lo, hi in (q for q in round_ if gears.teeth_of(q[0].family)):
        for p, i, d, wide, a, b in round_:
            apart = math.dist(c, d)
            if i != j or p.group != g.group or apart < 0.01 or a > hi - 0.001 or b < lo + 0.001:
                continue
            other = gears.teeth_of(p.family)
            mine = gears.teeth_of(g.family)
            if other and (any((mine, other) == (t, u) and math.dist(c, x) < 0.01 and math.dist(d, y) < 0.01
                              for x, t, y, u in pairs) or (other, p.where) > (mine, g.where)):
                continue                                 # its partner; or the pair is seen from the other gear
            if apart - r - wide < gears.FREE - 0.0005:
                room = apart - r - wide
                bad.append((f"{g.family} ({g.where}): its teeth " + (f"go {-room:.3f} in into" if room < 0 else
                            f"are only {room:.3f} in from") + f" the {p.family} ({p.where})", [g, p]))
    return bad


def loose(k: Kit) -> list[str]:
    """Along every shaft: free room between two things on it, unless each side has its own collar there."""
    bad = []
    for shaft in (p for p in k.items if p.family in SHAFTS):
        ends, on = on_shaft(k, shaft)
        j, c = axis_of(shaft.way)[0], place(k, shaft)
        if not any(one[3] for one in on) and not all(capped(k, j, c, end) for end in ends):
            bad.append(f"{shaft.where}: no collar or ring, so nothing keeps it from sliding out")
        last = None
        for one in on:
            if last and one[0] - last[1] > PLAY and not (one[3] and last[3]):
                bad.append(f"{shaft.where}: {one[0] - last[1]:.3f} in of free room between {last[2]} and {one[2]}")
            last = one if last is None or one[1] > last[1] else last
        solid = [one for one in on if one[2] in SOLID or gears.teeth_of(one[2])]
        for a, b in itertools.pairwise(solid):
            if a[1] - b[0] > 0.002:
                bad.append(f"{shaft.where}: {a[2]} and {b[2]} need the same {a[1] - b[0]:.3f} in")
    return bad


def on_shaft(k: Kit, shaft: Part) -> tuple[list[float], list[tuple[float, float, str, bool]]]:
    """A shaft's two ends, and everything on it in order: from, to, what, whether it holds its place by itself."""
    j, c = axis_of(shaft.way)[0], place(k, shaft)
    ends = sorted((c[j], c[j] + shaft.way[j] * shaft.length))

    def across(q: tuple) -> float:
        return math.dist([v for i, v in enumerate(q) if i != j], [v for i, v in enumerate(c) if i != j])

    on = []                                          # (from, to, what, holds its place by itself)
    for p in k.items:
        size, at = reach(p), place(k, p)
        if size and axis_of(p.way)[0] == j and across(at) < 0.01:
            a, b = sorted(at[j] + p.way[j] * v for v in size)
            if b > ends[0] - 0.01 and a < ends[1] + 0.01:
                on.append((a, b, p.family, p.family in KEEPERS))
    for body, made in k.made.items():
        for key in made:
            spot = list(key[2:4])
            spot.insert(j, 0)
            around = key[4] > stock.BORE_OD + 0.01   # wider than a bearing: it goes round, it holds nothing
            if key[1] == j and not around and across(tuple(spot)) < 0.01 and j in k.spans.get(body, {}):
                a, b = (k.num(e) for e in k.spans[body][j])
                if b > ends[0] - 0.01 and a < ends[1] + 0.01:
                    on.append((a, b, body, False))
    on.sort()
    return ends, on


def capped(k: Kit, axis: int, c: tuple, end: float) -> bool:
    """Whether a plate with no hole there stands right against a shaft's end."""
    spot = tuple(v for i, v in enumerate(c) if i != axis)
    for body, (across, rim) in k.flat.items():
        near = across == axis and min(abs(k.num(e) - end) for e in k.spans[body][axis]) < PLAY
        if near and kit.within(spot, rim) and not any(
                key[1] == axis and math.dist(key[2:4], spot) < key[4] / 2 + 0.25 for key in k.made.get(body, ())):
            return True
    return False


def by_hand(k: Kit) -> list[str]:
    """Everything the kit can tell without SolidCraft."""
    meet = [text for text, _ in (*lined_up(k), *knocks(k))]
    return [*k.problems, *chains(k), *belts(k), *meet, *thin(k), *crowded(k), *loose(k)]


def strong(r: Report, k: Kit, mechanism):
    """The mechanism's load list."""
    if not hasattr(mechanism, "loads"):
        r.notes.append("LOOK: no load list yet, so nothing here says it is strong enough: give the file a loads(k)")
        return
    for load in mechanism.loads(k):
        if load.weak and not load.guess:
            r.bad.append(f"too weak: {load}")
        else:
            r.notes.append(f"{'LOOK, maybe too weak' if load.weak else 'strong enough'}: {load}")


def wired(r: Report, k: Kit, mechanism):
    """The slack its wires need where they cross a joint."""
    if not hasattr(mechanism, "wires"):
        r.notes.append("LOOK: no path for its motors' wires yet: give the file a wires(k)")
        return
    for loop in mechanism.wires(k):
        r.bad += loop.bad()
        r.notes.append(f"wires, {loop}")


LOADS = ("LOOK at the pockets yourself: nothing here knows what loads a plate carries, and no sum here is for a plate "
         "with ribs. A person has to look every pocketed plate over before it is cut")


def lighter(k: Kit, files: dict[str, Path]) -> list[str]:
    """What the pockets save, from the laser files, and always what they don't know."""
    out = []
    for body, path in files.items():
        if q := k.pocketed_as(body):
            _, cut = kit.as_cut(q, path)
            axis = k.flat[q.bodies[0]][0]
            thick = abs(k.num(k.face(q.bodies[0], axis, 1)) - k.num(k.face(q.bodies[0], axis, -1)))
            before, after = (v * thick * DENSITY[k.materials.get(body, "6061-T6")] for v in (cut.before, cut.after))
            w = cut.walls
            if not cut.pockets:
                out.append(f"{body}: too little room for a pocket, left solid ({before:.2f} lb)")
                continue
            out.append(f"{body}, {cut.pockets} pockets: {before:.2f} lb before, {after:.2f} after, "
                       f"{before - after:.2f} less ({1 - after / before:.0%}), times {len(q.bodies)}. "
                       f"Thinnest rib {w['rib']:.3f} in, outer wall {w['edge']:.3f}, wall round a hole {w['hole']:.3f}")
    return [*out, LOADS] if out else []


def windows(r: Report, k: Kit, mechanism, design: Path):
    """The pockets as they really are in the design: their walls, measured on the plate's face, and whether anything
    lies over one. For the second, each pocket gets a block a little thicker than the plate, for this look only."""
    rest = ("parameters.change", {"changes": mechanism.REST})
    with tempfile.TemporaryDirectory() as tmp:
        files, todo = {}, [rest]
        for body in (b for q in k.pocketed.values() for b in q.bodies):
            axis, files[body] = k.flat[body][0], Path(tmp) / f"{len(files)}.dxf"
            at = kit.put_in(axis, k.clear_spot(body), k.num(k.face(body, axis, 1)))
            todo.append(("file.export_face_dxf", {"body": body, "point": [v * MM for v in at],
                                                  "path": str(files[body])}))
        run(todo, design)
        wrong = [f"{body}: {b}" for body, f in files.items() for b in kit.as_cut(k.pocketed_as(body), f)[0]]
        r.bad += wrong
        r.notes += lighter(k, {q.bodies[0]: files[q.bodies[0]] for q in k.pocketed.values()})
    blocks, over = Kit(values=k.v), {}
    for body in files:
        q, axis = k.pocketed_as(body), k.flat[body][0]
        if q.found:
            lo, hi = k.spans[body][axis]
            name = f"Over {body}"
            blocks.windows(name, q.found, tuple(kit.inch(v) for v in q.at), axis,
                           (kit.off(lo, -1, 2 * kit.TOUCH), kit.off(hi, 1, 2 * kit.TOUCH)), operation="new",
                           body_name=name)
            over |= {name if i == 0 else f"{name} ({i + 1})": body for i in range(len(q.found))}
    if over and not wrong:                               # other pockets than ours: no use putting ours in
        got = run([rest, *blocks.todo, ("inspect.interference", {"bodies": sorted(over), "against": "*"})], design)[-1]
        for h in got["interferences"]:
            block, other = (h["a"], h["b"]) if h["a"] in over else (h["b"], h["a"])
            if other not in over and h["volume_mm3"] > SPECK:
                r.bad.append(f"{over[block]}: {other.split('@')[0].strip(chr(34))} lies over one of its pockets: name "
                             "that place in the `keep` of its `pocket`")
        r.bad += [f"{over.get(h['a'], h['a'])}: a pocket could not be checked" for h in got["unchecked"]]


# --------------------------------------------------------------------------------------------- what stands in the file
def standing(tree: dict) -> dict[int, tuple[str, tuple[float, ...]]]:
    """The bought parts really in the design: occurrence: (name, place in inches)."""
    out = {}
    for c in tree["components"]:
        if c["name"].endswith(" hardware"):
            for o in c["children"]:
                m = o["transform"]
                m = [v for row in m for v in row] if isinstance(m[0], list) else m
                out[o["id"]] = o["name"].rsplit(":", 1)[0], tuple(v / MM for v in m[12:15])
    return out


def match(k: Kit, there: dict) -> tuple[dict[int, Part], list[str], list[str]]:
    """Which part each occurrence is; what is missing; what is there and shouldn't be."""
    left, made, missing = dict(there), {}, []
    for p in k.items:
        name, at = f"{p.family} {p.row}", place(k, p)
        hit = next((i for i, (n, q) in left.items() if n == name and math.dist(q, at) < 0.002), None)
        if hit is None:
            missing.append(f"{name} ({p.where})")
        else:
            made[hit] = p
            left.pop(hit)
    return made, missing, [n for n, _ in left.values()]


def named(k: Kit, made: dict[int, Part], h: dict, end: str) -> tuple[str, str]:
    """One end of an overlap: what it is, and the joint it belongs to."""
    p = next((made[i] for i in reversed(h[f"{end}_part"].get("path_ids") or ()) if i in made), None)
    return (p.family, p.where) if p else (h[end].split("@")[0].strip('"'), "")


def overlap(k: Kit, made: dict[int, Part], h: dict) -> str:
    """An overlap in words, or nothing when it is a screw's thread in its own tapped hole."""
    a, b = named(k, made, h, "a"), named(k, made, h, "b")
    if a[0].startswith(kit.WIRE) and b[0].startswith(kit.WIRE):
        return ""                                        # one wire's own pieces
    for screw, other in ((a, b), (b, a)):
        if "screw" in screw[0] and (screw[1], other[0]) in k.threads:
            return ""
    say = " and ".join(sorted(f"{n} ({w})" if w else n for n, w in (a, b)))
    return f"{say} overlap" + (f" by {h['volume_mm3'] / MM**3:.4f} cubic in" if h.get("volume_mm3") else "")


def pounds(k: Kit, made: dict[int, Part], got: dict):
    """Every part that counts: what SolidCraft says of it, its weight in lb and how far that may be off: makers' weights
    within 5 %, what we drew within 15 %. Only bought parts and our own: not the chassis and game piece around them."""
    for o in got["occurrences"]:
        path = o.get("path") or [o["occurrence"]]
        p = next((made[i] for i in reversed(path) if i in made), None)
        if not o["bodies"] or not (p or all(b["name"] in k.numbers for b in o["bodies"])):
            continue
        rows = [r.split(" x ")[::-1] for r in p.row.split(" + ")] if p else [["-"]]
        if all(r[0] in WEIGHTS for r in rows):
            lb = sum(WEIGHTS[r[0]] * (int(r[1]) if len(r) > 1 else 1) for r in rows)
            off = 0.05 * lb
        else:
            bought = p and MADE_OF.get(p.family, "steel")
            each = [(b["volume_mm3"] / MM**3, bought or k.materials.get(b["name"], "6061-T6")) for b in o["bodies"]]
            lb = sum(v * DENSITY[m] for v, m in each)
            off = 0.15 * lb
        yield o, lb, off


def scale(k: Kit, made: dict[int, Part], got: dict) -> tuple[float, float, list[float]]:
    """The weight in lb, how far that may be off, and weight times place."""
    total, off, moment = 0.0, 0.0, [0.0, 0.0, 0.0]
    for o, lb, loose_by in pounds(k, made, got):
        total, off = total + lb, off + loose_by
        moment = [m + lb * c / MM for m, c in zip(moment, o["mass"]["center_of_mass_mm"], strict=True)]
    return total, off, moment


def rollers(k: Kit, drive: tuple[str, int, float, str]) -> str:
    """How fast and how hard its rollers pull."""
    motor, count, ratio, across = drive
    wide = k.num(across)
    speed = intake.roller_speed(motor, ratio, wide)
    return (f"rollers run at {speed:.0f} ft/s with nothing in them: twice as fast as a robot driving "
            f"{intake.keeps_up(speed):.0f} ft/s, after losses. They pull "
            f"{intake.pull(motor, count, ratio, wide, AMPS):.0f} lb in all at {AMPS} A")


def weigh(k: Kit, made: dict[int, Part], got: dict) -> str:
    """The weight and the balance point, as a range."""
    total, off, moment = scale(k, made, got)
    if not total:
        return "nothing of it is drawn yet"
    x, y, z = (m / total for m in moment)
    return (f"weight {total:.1f} lb, likely {total - off:.1f} to {total + off:.1f}; balance point {x:.1f} forward, "
            f"{y:.1f} left, {z:.1f} up")


# ---------------------------------------------------------------------------------------------------- the two checks
def check(mechanism, design: Path, full: bool = False, say=lambda line: None) -> Report:
    start, r = time.time(), Report()
    rest = ("parameters.change", {"changes": mechanism.REST})
    first = ("parameters.change", {"changes": next(iter(mechanism.POSES.values()))})     # to weigh it as it stands
    _, listed, holes, tree, _, mass = run([rest, ("parameters.list", {"filter": "user"}), ("inspect.holes", {}),
                                           ("component.list", {}), first, ("assembly.mass_properties", {})], design)
    k = mechanism.build(inches(listed))
    r.bad += by_hand(k) + k.audit(holes["holes"])
    made, missing, extra = match(k, standing(tree))
    r.refit = len(missing) + len(extra)
    if r.refit:
        r.bad.append(f"the bolts need a refit: {len(missing)} parts missing or the wrong length ("
                     + "; ".join(sorted({*missing})[:4]) + f"), {len(extra)} left over")
    for o in mass["occurrences"]:
        p = made.get((o.get("path") or [o["occurrence"]])[-1])
        if p and len(o["bodies"]) != 1:
            r.bad.append(f"{p.family} ({p.where}) is in {len(o['bodies'])} pieces")
    r.notes.append(weigh(k, made, mass))
    r.notes += k.boxes
    if hasattr(mechanism, "ROLLERS"):
        r.notes.append(rollers(k, mechanism.ROLLERS))
    strong(r, k, mechanism)
    wired(r, k, mechanism)
    if not k.items and not k.numbers:
        r.bad.append("there is nothing to check yet: no bought parts, and none of our own with a part number")
    say(f"parts, holes, chains, shafts, weight: {time.time() - start:.0f} s")

    todo = []
    for pose in mechanism.POSES.values():
        todo += [("parameters.change", {"changes": pose}),
                 ("inspect.clearance", {"skip_within": "component", "min_volume": SPECK})]
    for (name, pose), got in zip(mechanism.POSES.items(), run(todo, design)[1::2], strict=True):
        look(r, k, made, name, pose, got, design)
    say(f"moving parts in {len(mechanism.POSES)} positions: {time.time() - start:.0f} s")
    if k.pocketed:
        windows(r, k, mechanism, design)
        say(f"pockets: {time.time() - start:.0f} s")
    if full:
        where, pose = next(iter(mechanism.POSES.items()))    # not as drawn: that may be a place it can't get to
        looks = [(f"everything, {where}", pose, {"min_volume": SPECK})]
        way = getattr(mechanism, "WAY", None)
        with ThreadPoolExecutor(2) as pool:                  # two SolidCraft processes, never more
            jobs = [pool.submit(at_poses, design, part) for part in [looks, *on_way(k, way)]]
            limits = pool.submit(reaches, r, k, mechanism, design) if way and hasattr(mechanism, "LIMITS") else None
            held = pool.submit(effort, r, k, made, mechanism, design) if way else None
            whole = pool.submit(run, [("inspect.check_body", {})], design)
            for name, pose, got in (one for job in jobs for one in job.result()):
                look(r, k, made, name, pose, got, design)
            for job in (limits, held):
                if job:
                    job.result()
            r.bad += unsound(whole.result()[0])
        say(f"every part against every other{', and all the way in ' + str(STEPS) + ' steps' if way else ''}: "
            f"{time.time() - start:.0f} s")
        for part, joint, first, last in mechanism.MOVES:
            a, b = k.num(first), k.num(last)
            parts = max(1, math.ceil((b - a) / 26))      # one call for the whole way runs into the time limit
            for i in range(parts):
                ends = [a + (b - a) * q / parts for q in (i, i + 1)]
                for p in kit.swing(design, part, joint, *ends):
                    fits = any(p["miss"] < 1e-4 and w in p["b"] + p["a"] for w in ("bearing", "spacer"))
                    if p["miss"] < 1e-4 and not fits:
                        r.bad.append(f"{joint} at {p['at']:.0f}: {p['a']} touches {p['b']}")
            say(f"{joint}, all the way: {time.time() - start:.0f} s")
    r.bad = list(dict.fromkeys(r.bad))
    r.seconds = time.time() - start
    return r


def unsound(got: dict) -> list[str]:
    """Parts that are not a proper closed solid, from SolidCraft's Check Body: their weight and what they touch can't be
    trusted. Its notes (very short edges, as in the belts) are harmless."""
    bad = [f"{b['body']} is not a sound solid ({b['findings'][0]['kind'].replace('_', ' ')}): draw it another way"
           for b in got["bodies"] if b["errors"]]
    return bad if got["complete"] else [*bad, "not every part could be checked for being a sound solid"]


def on_way(k: Kit, way: tuple[str, str, str] | None) -> list[list[tuple[str, dict, dict]]]:
    """The looks along the whole way of a mechanism that one size moves, dealt out over four runs."""
    if not way:
        return []
    name, a, b = way[0], k.num(way[1]), k.num(way[2])
    ats = [a + (b - a) * i / STEPS for i in range(STEPS + 1)]
    return [[(f"{name} {at:.0f}", {name: f"{at:.4f} deg"}, {"skip_within": "component", "min_volume": SPECK})
             for at in ats[i::4]] for i in range(4)]


def reaches(r: Report, k: Kit, mechanism, design: Path, looks: int = 14):
    """The farthest forward, the highest and the lowest any of its parts gets on the whole way."""
    name, a, b = mechanism.WAY[0], k.num(mechanism.WAY[1]), k.num(mechanism.WAY[2])
    todo = [c for i in range(looks) for c in
            (("parameters.change", {"changes": {name: f"{a + (b - a) * i / (looks - 1):.4f} deg"}}),
             ("inspect.measure", {}))]
    each = [[body["bbox"] for body in got["bodies"] if body["name"] in k.numbers
             or body["name"].strip('"').split(" ")[0].split("@")[0] == "P"] for got in run(todo, design)[1::2]]
    boxes = [x for one in each for x in one]
    out, up, low = (max(x["max"][0] for x in boxes) / MM, max(x["max"][2] for x in boxes) / MM,
                    min(x["min"][2] for x in boxes) / MM)
    most, high, start = (k.num(e) for e in mechanism.LIMITS)
    folded = max(x["max"][0] for x in each[-1]) / MM
    r.notes.append(f"reaches {out:.2f} in forward of the robot's middle (limit {most:.2f}) and {up:.2f} in high (limit "
                   f"{high:.2f}); lowest part {low:.2f} in off the floor; folded, {folded:.2f} in forward (limit "
                   f"{start:.2f})")
    front = [max(x["max"][0] for x in one) / MM for one in each[:2]]
    if hasattr(mechanism, "DRIVE"):
        give = (front[0] - front[1]) / math.radians((b - a) / (looks - 1))      # in: how far it gives for a turn
        hold = intake.torque(*mechanism.DRIVE, AMPS)
        r.notes.append(f"a push from the front folds it, from about {hold / give:.0f} lb with the motor holding at "
                       f"{AMPS} A and no friction" if give > 0.1 else
                       "a push from the front does not fold it: the links and stops take all of a hit")
    looks_at = (out, most, "far forward"), (up, high, "high"), (folded, start, "far forward when folded")
    r.bad += [f"it reaches {v - top:.2f} in too {how}" for v, top, how in looks_at if v > top]
    r.bad += ["it goes into the floor"] if low <= 0 else []


def effort(r: Report, k: Kit, made: dict[int, Part], mechanism, design: Path, looks: int = 14):
    """The most it takes to hold it still where its one size turns, anywhere on its way: what its weight rises per turn.
    Nothing for friction, a game piece or a hit."""
    name, a, b = mechanism.WAY[0], k.num(mechanism.WAY[1]), k.num(mechanism.WAY[2])
    ats = [a + (b - a) * i / (looks - 1) for i in range(looks)]
    todo = [c for at in ats for c in
            (("parameters.change", {"changes": {name: f"{at:.4f} deg"}}), ("assembly.mass_properties", {}))]
    looks_at = run(todo, design)[1::2]
    scales = [scale(k, made, got) for got in looks_at]
    up = [moment[2] for *_, moment in scales]                # in-lb: every pound times how high it is
    pull = [(q - p) / math.radians(ats[1] - ats[0]) for p, q in itertools.pairwise(up)]
    worst = max(range(len(pull)), key=lambda i: abs(pull[i]))
    more = 1 + scales[0][1] / scales[0][0]
    if hasattr(mechanism, "DRIVE"):
        r.notes.append(moves(k, made, mechanism.DRIVE, ats, pull, looks_at))
    r.notes.append(f"holding it up takes at most {abs(pull[worst]):.0f} in-lb at {name}, likely under "
                   f"{abs(pull[worst]) * more:.0f}, near {(ats[worst] + ats[worst + 1]) / 2:.0f} deg")


def moves(k: Kit, made: dict[int, Part], drive: tuple[str, int, float], ats: list[float], pull: list[float],
          looks: list[dict]) -> str:
    """How fast its motor can swing it, and how heavy what moves is."""
    where = [{o["occurrence"]: (lb, o) for o, lb, _ in pounds(k, made, got)} for got in looks]
    heavy, moving = [], 0.0
    for a, b in itertools.pairwise(where):
        turn, total, lbs = math.radians(ats[1] - ats[0]), 0.0, 0.0
        for n, (lb, o) in a.items():
            m, q = o["mass"], b[n][1]
            far = math.dist(m["center_of_mass_mm"], q["mass"]["center_of_mass_mm"]) / MM
            spun = math.dist(o["frame"]["x"], q["frame"]["x"])                  # small turns: the angle itself
            own = m["inertia_world_kg_mm2"][1][1] / m["mass_kg"] / MM**2            # in2
            total += lb * ((far / turn) ** 2 + own * (spun / turn) ** 2)
            lbs += lb if far > 1e-3 else 0
        heavy.append(total)
        moving = max(moving, lbs)
    motor, count, ratio = drive
    out, back = (intake.swing(motor, count, ratio, AMPS, *way) for way in
                 ((ats[::-1], heavy[::-1], [-p for p in pull[::-1]]), (ats, heavy, pull)))
    return (f"{moving:.1f} lb of it moves. At {AMPS} A it comes down in {out:.2f} s at best and folds in {back:.2f} s, "
            f"with no friction and without the motor's own rotor")


def at_poses(design: Path, looks: list[tuple[str, dict, dict]]) -> list[tuple[str, dict, dict]]:
    """What touches what in each of these positions: (its name, the sizes that make it, SolidCraft's answer)."""
    todo = [c for _, pose, ask in looks for c in (("parameters.change", {"changes": pose}), ("inspect.clearance", ask))]
    return [(name, pose, got) for (name, pose, _), got in zip(looks, run(todo, design)[1::2], strict=True)]


def look(r: Report, k: Kit, made: dict[int, Part], name: str, pose: dict[str, str], got: dict, design: Path):
    """The fast check only gives bodies, so the pairs it found or could not measure are asked again with their parts."""
    r.bad += [f"{name}: {h['a']} could not be checked" for h in got["unchecked"] if not h.get("b")]
    again = [("inspect.interference", {"bodies": [h["a"]], "against": [h["b"]]})
             for h in (*got["overlaps"], *got["unchecked"]) if h.get("b")]
    for one in run([("parameters.change", {"changes": pose}), *again], design)[1:] if again else ():
        r.bad += [f"{name}: {text}" for h in one["interferences"] if h["volume_mm3"] > SPECK
                  and (text := overlap(k, made, h))]
        r.bad += [f"{name}: {h['a']} with {h['b']} could not be checked" for h in one["unchecked"]]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="real_check", description="A real mechanism, checked")
    p.add_argument("mechanism", help="its file in cortex/concept or in your robots/, such as arm_drive")
    p.add_argument("file", type=Path)
    p.add_argument("--full", action="store_true", help="before cutting: everything against everything, all the way")
    a = p.parse_args(argv)
    r = check(side_view.robot_file(a.mechanism), a.file, a.full, lambda s: print(s, flush=True))
    print("\n".join(dict.fromkeys(r.notes)))
    print("\n".join(f"FIX: {b}" for b in r.bad) or "nothing to fix")
    print(f"{'full' if a.full else 'quick'} check, {r.seconds:.0f} s")
    return 1 if r.bad else 0


if __name__ == "__main__":
    sys.exit(main())
