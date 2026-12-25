"""Stock hardware: the tables of parts teams buy, and choosing, placing and checking them in the holes of a gearbox
drawn in SolidCraft. Our own rules, written from FRCShaper's public guides, never its code
(docs/research/solidcraft_shaper_plan.md).

A design holds the student's plates and one part called "Hardware" that is ours: every run deletes it and makes it
again, so nothing is doubled or left behind. Lengths are inches. Only plates stacked along z, for now.
"""
from __future__ import annotations

import itertools
import math
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from cortex.concept.sc_design import MM, run

HARDWARE = "Hardware"

# ---------------------------------------------------------------------------------------------- the parts, as tables
# Part numbers and lengths: FRCDesignApp's MIT-licensed fasteners.gen.json (2026-12-23), the same lengths as
# featurescript/fasteners.fs. Head and nut sizes: the same file and docs/pins.md.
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
               1.0: "WCP-0791", 2.0: "WCP-0792"}         # 1/2 in hex, 3/4 in OD: docs/capabilities.md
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
MOTOR_CIRCLES = {2.0: X60, 1.375: None}                  # 1.375 in is a Kraken X44: known, not drawn in the trial

# ------------------------------------------------------------------------------------------------------- the rules
PITCH, SHOWING = 1 / 32, 2                               # threads past the Nylock's top
MIN_ENGAGE = 0.125                                       # a screw into a tapped hole: at least 4 threads
TOO_LONG = 0.5                                           # a tip further past the nut than this is not a fit
TEN, BEARING_HOLE, PILOT = (0.189, 0.206), (1.1245, 1.128), (0.749, 0.785)   # hole diameters each part takes
ON_AXIS = 0.003                                          # holes closer than this line up
COLORS = {"#10-32 button screw": "#2b2b2b", "#10-32 Nylock": "#3f6fb5", "#10 spacer": "#d98a2b",
          "1/2 hex bearing": "#c9b037", "1/2 hex shaft": "#8d9299", "1/2 hex spacer": "#5aa469",
          "Kraken X60": "#3a3d42", "PlanetaryX": "#7b5ea7"}


@dataclass(frozen=True)
class Item:
    """One part to place. Its own z = 0 is its seat; `up` False turns it over about x."""
    family: str                                          # the library file
    row: str                                             # the part number, or a length to cut
    at: tuple[float, float, float]
    up: bool = True
    turn: float = 0.0                                    # degrees about its own z
    site: str = ""                                       # the joint it belongs to, for messages
    length: float | None = None                          # cut or built to this length, not a row of the table


@dataclass
class Plan:
    items: list[Item] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)    # a person has to act
    notes: list[str] = field(default_factory=list)       # worth knowing


@dataclass(frozen=True)
class GearPair:
    """Two 20 DP gears: which motor and which shaft (x, y), their teeth, and how far off the plate they start."""
    motor: tuple[float, float]
    shaft: tuple[float, float]
    pinion: int
    gear: int
    offset: float = 0.25
    width: float = 0.5


@dataclass(frozen=True)
class Planetary:
    """A PlanetaryX with a Kraken X60 on it, by its output shaft (x, y), and its stages from the motor to the output."""
    at: tuple[float, float]
    stages: tuple[int, ...]


def i(*v: float) -> list[str]:
    return [f"{x:.6f} in" for x in v]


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


# ----------------------------------------------------------------------------------------------------- the library
def cyl(d, h: str | float, z: str | float, op: str, x=0.0, y=0.0) -> tuple[str, dict]:
    say = [v if isinstance(v, str) else f"{v:.6f} in" for v in (h, z)]
    p = {"diameter": f"{d} in", "height": say[0], "base": [*i(x, y), say[1]], "axis": [0, 0, 1], "operation": op}
    return "solid.cylinder", {**p, **({"body_name": "P"} if op == "new" else {"targets": ["P"]})}


def hexagon(af: float, h: str | float, z: str | float, op: str, name: str) -> list[tuple[str, dict]]:
    r = af * MM / math.sqrt(3)
    pts = [[r * math.cos(math.radians(60 * k + 30)), r * math.sin(math.radians(60 * k + 30))] for k in range(6)]
    say = [v if isinstance(v, str) else f"{v:.6f} in" for v in (h, z)]
    p = {"sketch": name, "distance": say[0], "start_offset": say[1], "operation": op}
    return [("sketch.create", {"plane": "XY", "name": name}),
            ("sketch.line", {"points": pts, "closed": True}), ("sketch.finish", {}),
            ("solid.extrude", {**p, **({"body_name": "P"} if op == "new" else {"targets": ["P"]})})]


def family(name: str) -> tuple[list, dict[str, float]]:
    """The commands that draw a family with a `length`, and its rows: part number to length."""
    if name == "#10-32 button screw":
        return [cyl(HEAD_D, HEAD_H, 0, "new"), cyl(SHANK_D, "length", "-length", "join")], _rows(SCREWS)
    if name == "#10 spacer":
        return [cyl(0.375, "length", 0, "new"), cyl(0.196, "length", 0, "cut")], _rows(SPACERS)
    if name == "1/2 hex spacer":
        return [cyl(0.75, "length", 0, "new"), *hexagon(0.5, "length", 0, "cut", "Bore")], _rows(HEX_SPACERS)
    if name == "1/2 hex shaft":
        return hexagon(0.498, "length", 0, "new", "Hex"), {}
    if name == "#10-32 Nylock":                          # drawn clear of the thread, like the screw's plain shank
        return [*hexagon(NUT_AF, NUT_H, 0, "new", "Hex"), cyl(0.196, NUT_H, 0, "cut")], {NUT: 0}
    if name == "1/2 hex bearing":                        # the seat is the flange's underside
        body = BEARING_W - FLANGE_T
        return [cyl(FLANGE_D, FLANGE_T, 0, "new"), cyl(BORE_OD, body, -body, "join"),
                *hexagon(0.5, BEARING_W, -body, "cut", "Bore")], {BEARING: 0}
    if name == "PlanetaryX":                             # the seat is the output face; one plain bore for the motor
        (x, y), r = PX["size"], PX["circle"] / 2
        return [("solid.box", {"corner": [*i(-x / 2, -y / 2), "-length"], "length": f"{x} in", "width": f"{y} in",
                               "height": "length", "operation": "new", "body_name": "P"}),
                cyl(0.76, X60["shaft"][1] + 0.05, "-length", "cut"),
                *hexagon(0.502, PX["socket"], -PX["socket"], "cut", "Socket"),
                *(cyl(0.196, PX["drilled"], -PX["drilled"], "cut", r * math.cos(math.radians(a)),
                      r * math.sin(math.radians(a))) for a in PX["holes"])], {}
    if name == "Kraken X60":
        m = X60
        r = m["over_bump"] - m["d"] / 2
        bump = [("solid.box", {"corner": i(-0.35, -r, -m["long"]), "length": "0.7 in", "width": "0.5 in",
                               "height": f"{m['long']} in", "operation": "join", "targets": ["P"]}),
                ("solid.box", {"corner": i(-0.2, 1, -2.02), "length": "0.4 in", "width": f"{m['port'] - 1} in",
                               "height": "1.38 in", "operation": "join", "targets": ["P"]})]
        holes = [cyl(0.196, m["drilled"], -m["drilled"], "cut", m["circle"] / 2 * math.cos(math.radians(a)),
                     m["circle"] / 2 * math.sin(math.radians(a))) for a in range(0, 360, 30) if a != m["bump"]]
        return [cyl(m["d"], m["long"], -m["long"], "new"), *bump, *holes, cyl(m["boss"][0], m["boss"][1], 0, "join"),
                cyl(m["shaft"][0], m["shaft"][1], 0, "join")], {m["pn"]: 0}
    raise KeyError(name)


def _rows(stock: dict[float, str]) -> dict[str, float]:
    return {pn: length for length, pn in stock.items()}


def library(folder: Path, name: str, family=family, colors=COLORS) -> Path:
    """One file per family. A part number is a row of its configuration table, so the parts list names it by itself."""
    f = folder / (name.replace("/", "_").replace(" ", "_").replace("#", "no") + ".sc")
    if f.exists():
        return f
    folder.mkdir(parents=True, exist_ok=True)
    draw, rows = family(name)
    first = next(iter(rows), "CUT")
    c = [("parameters.add", {"name": "length", "expression": f"{rows.get(first) or 1} in"}),
         ("parameters.add", {"name": "pn", "expression": first, "unit": "text"}), *draw]
    if rows:
        c += [("config.configure", {"params": ["length", "pn"]})]
        c += [("config.row", {"name": pn, "values": {"length": f"{length or 1} in", "pn": pn}, "reply": "short"})
              for pn, length in rows.items()]
    run([*c, ("appearance.assign", {"bodies": ["P"], "color": colors[name]}),
         ("document.metadata.set", {"values": {"part_number_expression": "pn", "description": name}})], None, f)
    return f


def gear_file(folder: Path, teeth: int, width: float, bore: str) -> Path:
    f = folder / f"gear_20dp_{teeth}t_{bore}.sc"
    if f.exists():
        return f
    folder.mkdir(parents=True, exist_ok=True)
    g = {"module": 1.27, "teeth": teeth, "pressure_angle": 14.5, "face_width": width * MM, "backlash": 0.05,
         "name": "Gear", **({"bore_diameter": 8.0} if bore == "8mm" else {})}
    c = [("gear.insert", g)]
    if bore == "hex":
        c += hexagon(0.5, width, 0, "cut", "Bore")
        c[-1][1].pop("targets")
        c[-1][1]["all_bodies_touched"] = True
    pn = f"20 DP {teeth}T {'1/2 hex' if bore == 'hex' else 'SplineXS'} (WCP number to pick)"
    run([*c, ("document.metadata.set", {"values": {"part_number": pn}})], None, f)
    return f


# ---------------------------------------------------------------------------------------------------- the choosing
def layers(holes: list[dict]) -> dict[tuple[float, float], list[dict]]:
    """Holes along z, by axis: {(x, y): [{body, d, lo, hi, through}, ...] from the bottom up}."""
    axes: dict[tuple[float, float], list[dict]] = {}
    for h in holes:
        c, a = [v / MM for v in h["center"]], h["axis"]
        z = sorted((c[2], c[2] + a[2] * h["depth"] / MM))
        flat = abs(abs(a[2]) - 1) < 1e-6
        one = {"body": h["body"], "d": h["diameter"] / MM, "lo": z[0], "hi": z[1], "flat": flat,
               "plain": h["through"] and not any(h.get(k) for k in ("thread", "counterbore", "countersink"))}
        key = next((k for k in axes if math.dist(k, c[:2]) < ON_AXIS), (round(c[0], 5), round(c[1], 5)))
        axes.setdefault(key, []).append(one)
    return {k: sorted(v, key=lambda h: h["lo"]) for k, v in axes.items()}


def at(k: tuple[float, float]) -> str:
    return f"({k[0]:g}, {k[1]:g})"


def choose(holes: list[dict], gears: tuple[GearPair, ...] = (), planetaries: tuple[Planetary, ...] = ()) -> Plan:
    """What goes in every hole. A hole that gets nothing is always a problem with its place and the reason."""
    plan, axes = Plan(), layers(holes)
    span = [min(h["lo"] for v in axes.values() for h in v), max(h["hi"] for v in axes.values() for h in v)]
    done: set = set()
    for k, v in axes.items():
        odd = next((h for h in v if not h["flat"] or not h["plain"]), None)
        if odd:
            plan.problems.append(f"hole at {at(k)} in {odd['body']}: tilted, blind, tapped or countersunk; not handled")
            done.add(k)
    motors = {k: v[0] for k, v in axes.items() if k not in done and within(v[0]["d"], PILOT) and len(v) == 1}
    for k, h in motors.items():
        done |= {k, *_motor(plan, k, h, axes, span)}
    boxed = {}
    for g in planetaries:
        k = next((k for k in axes if k not in done and math.dist(k, g.at) < ON_AXIS), None)
        if k is None:
            plan.problems.append(f"PlanetaryX at {at(g.at)}: no hole for its shaft there; left empty")
            continue
        ring, boxed[k] = _planetary(plan, g, k, axes)
        done |= ring
    turned = {g.shaft: g for g in gears}
    for k, v in axes.items():
        if k in done:
            continue
        d = v[0]["d"]
        kind = next((n for n, size in (("bolt", TEN), ("bearing", BEARING_HOLE)) if within(d, size)), None)
        where = f"{kind or 'hole'} at {at(k)}"
        if not kind:
            plan.problems.append(f"{where} in {v[0]['body']}: {d:.3f} in is not a size it knows; left empty")
        elif any(abs(h["d"] - d) > 0.02 for h in v):
            sizes = ", ".join(f"{h['d']:.3f} in {h['body']}" for h in v)
            plan.problems.append(f"{where}: the holes on this axis have different sizes ({sizes}); left empty")
        elif len(v) < 2 and boxed.get(k):
            plan.problems.append(f"{where}: only {v[0]['body']} carries the PlanetaryX's output shaft, so its length "
                                 "is not known; bearing and shaft left out")
        elif len(v) < 2:
            plan.problems.append(f"{where}: only {v[0]['body']} has this hole{_near(k, v[0], axes)}; left empty")
        elif kind == "bolt":
            _bolt(plan, k, v, where)
        else:
            _shaft(plan, k, v, where, turned.get(next((s for s in turned if math.dist(s, k) < ON_AXIS), None)),
                   boxed.get(k, ""))
    for g in gears:
        _pinion(plan, g, axes)
    return plan


def _near(k, h, axes) -> str:
    """The same size of hole in another plate, nearly in line: a hole that was moved in one plate only."""
    for o, v in axes.items():
        if o != k and len(v) == 1 and v[0]["body"] != h["body"] and abs(v[0]["d"] - h["d"]) < 0.02 \
                and math.dist(o, k) < 0.5:
            return f" (the nearest in {v[0]['body']} is {math.dist(o, k):.3f} in off)"
    return ""


def _bolt(plan: Plan, k, v, where: str) -> None:
    grip = v[-1]["hi"] - v[0]["lo"]
    length = through_bolt(grip)
    need = grip + NUT_H + SHOWING * PITCH
    if length is None or length - grip - NUT_H > TOO_LONG:
        plan.problems.append(f"{where}: needs a {need:.3f} in screw and no stock button head fits; left empty")
        return
    parts = [Item("#10-32 button screw", SCREWS[length], (*k, v[-1]["hi"]), site=where),
             Item("#10-32 Nylock", NUT, (*k, v[0]["lo"]), up=False, site=where)]
    for a, b in itertools.pairwise(v):
        gap, z = b["lo"] - a["hi"], a["hi"]
        if gap < 0.002:
            continue
        fit = stack(gap, SPACERS)
        if fit is None:
            plan.notes.append(f"{where}: no stock spacers make {gap:.4f} in; one is drawn to be cut or printed")
            parts.append(Item("#10 spacer", f"CUT {gap:.4f}", (*k, z), site=where, length=gap))
        for s in fit or ():
            parts.append(Item("#10 spacer", SPACERS[s], (*k, z), site=where))
            z += s
    plan.items += parts


def _shaft(plan: Plan, k, v, where: str, gear: GearPair | None, box: str = "") -> None:
    """Two bearings and a hex shaft. `box`: "below" or "above", the side a planetary drives it from; there the
    bearing's flange is on the inside and the shaft goes into the planetary's socket."""
    lo, hi, body = v[0]["lo"], v[-1]["hi"], BEARING_W - FLANGE_T
    if len(v) > 2:
        plan.problems.append(f"{where}: {len(v)} plates carry this shaft, and it only knows two; left empty")
        return
    for thin in [h for h in v if h["hi"] - h["lo"] < body - 0.002]:
        out = body - thin["hi"] + thin["lo"]
        if box and thin is v[0 if box == "below" else 1]:
            plan.problems.append(f"{where}: the bearing would go {out:.3f} in into the PlanetaryX, {thin['body']} is "
                                 "too thin; bearings and shaft left out")
            return
        plan.notes.append(f"{where}: the bearing sticks {out:.3f} in out of the inside of {thin['body']}")
    low = Item("1/2 hex bearing", BEARING, (*k, v[0]["hi"] if box == "below" else lo), up=box == "below", site=where)
    high = Item("1/2 hex bearing", BEARING, (*k, v[1]["lo"] if box == "above" else hi), up=box != "above", site=where)
    foot = lo - (PX["socket"] if box == "below" else FLANGE_T)
    long = hi + (PX["socket"] if box == "above" else FLANGE_T) - foot
    plan.items += [high, low, Item("1/2 hex shaft", f"CUT {long:.4f}", (*k, foot), site=where, length=long)]
    if gear:
        inside, top = max(v[0]["hi"], lo + BEARING_W - FLANGE_T), min(v[1]["lo"], hi - BEARING_W + FLANGE_T)
        z0 = v[0]["hi"] + gear.offset
        plan.items.append(Item(f"gear {gear.gear}", "", (*k, z0), site=where))
        for a, b in ((inside, z0), (z0 + gear.width, top)):
            fit, z = stack(b - a, HEX_SPACERS), a
            if fit is None:
                plan.notes.append(f"{where}: no stock hex spacers make {b - a:.4f} in beside the gear; left open")
            for s in fit or ():
                plan.items.append(Item("1/2 hex spacer", HEX_SPACERS[s], (*k, z), site=where))
                z += s


def _motor(plan: Plan, k, h, axes, span) -> set:
    """A Kraken on the outside of the plate its pilot hole is in, turned so a tapped hole is behind every bolt."""
    where = f"motor at {at(k)}"
    for circle in MOTOR_CIRCLES:
        ring = [o for o, v in axes.items() if abs(math.dist(o, k) - circle / 2) < 0.005 and within(v[0]["d"], TEN)
                and [x["body"] for x in v] == [h["body"]]]
        if len(ring) >= 2:
            break
    else:
        plan.problems.append(f"{where}: a pilot hole with no 2 in or 1.375 in bolt circle round it; left empty")
        return set()
    m = MOTOR_CIRCLES[circle]
    if m is None:
        plan.problems.append(f"{where}: a Kraken X44's bolt circle, not in the trial's parts; left empty")
        return set(ring)
    below = h["lo"] - span[0] <= span[1] - h["hi"]                    # the outer side; the shaft points inward
    s = 1 if below else -1
    angles = [math.degrees(math.atan2(s * (o[1] - k[1]), o[0] - k[0])) for o in ring]
    turns = [t for t in (_wrap(angles[0] - 30 * n) for n in range(12)) if all(_tapped(a - t, m) for a in angles)]
    if not turns:
        plan.problems.append(f"{where}: no turn of the {m['pn']} puts a tapped hole behind every bolt hole; left empty")
        return set(ring)
    face, inner, thick = (h["lo"], h["hi"], h["hi"] - h["lo"]) if below else (h["hi"], h["lo"], h["hi"] - h["lo"])
    length = motor_bolt(thick, m["reach"])
    plan.items.append(Item("Kraken X60", m["pn"], (*k, face), up=below, turn=min(turns, key=abs), site=where))
    if length is None:
        plan.problems.append(f"{where}: no stock screw goes {MIN_ENGAGE} to {m['reach']} in into the motor through "
                             f"{thick:.4f} in; motor drawn, bolts left out")
        return set(ring)
    if len(ring) < 4:
        plan.notes.append(f"{where}: only {len(ring)} bolt holes")
    grip = length - thick
    plan.notes.append(f"{where}: {length} in screws go {grip:.4f} in into the motor, {m['drilled'] - grip:.4f} in "
                      "short of the bottom")
    plan.items += [Item("#10-32 button screw", SCREWS[length], (*o, inner), up=below, site=f"{where}, screw at {at(o)}")
                   for o in ring]
    return set(ring)


def _planetary(plan: Plan, g: Planetary, k, axes) -> tuple[set, str]:
    """A PlanetaryX bolted by its output face to the outside of a plate, and its Kraken: the bolt holes it used, and
    which side it is on. The screws that hold the motor and the stages come in its kits, so they are not placed."""
    where, v = f"PlanetaryX at {at(k)}", axes[k]
    rings = {h["body"]: [o for o, w in axes.items() if abs(math.dist(o, k) - PX["circle"] / 2) < 0.005
                         and within(w[0]["d"], TEN) and [x["body"] for x in w] == [h["body"]]] for h in v}
    h = max(v, key=lambda h: len(rings[h["body"]]))
    ring = rings[h["body"]]
    if len(ring) < 2 or not set(g.stages) <= set(PX["stages"]) or not 1 <= len(g.stages) <= 3:
        why = "no #10 holes on a 2 in circle round its shaft" if len(ring) < 2 else \
            f"stages {g.stages}: it comes with one to three of 3, 4 and 5:1"
        plan.problems.append(f"{where}: {why}; left empty")
        return set(ring), ""
    below = h is v[0]
    s, thick = 1 if below else -1, h["hi"] - h["lo"]
    face, inner = (h["lo"], h["hi"]) if below else (h["hi"], h["lo"])
    angles = [math.degrees(math.atan2(s * (o[1] - k[1]), o[0] - k[0])) for o in ring]
    turns = [t for t in (_wrap(angles[0] - a) for a in PX["holes"])
             if all(min(abs(_wrap(x - t - a)) for a in PX["holes"]) < 0.15 for x in angles)]
    if not turns:
        plan.problems.append(f"{where}: no turn of it puts a tapped hole behind every bolt hole; left empty")
        return set(ring), ""
    turn = min(turns, key=lambda t: (round(abs(t), 3), t))
    long = PX["base"] + PX["stage"] * len(g.stages)
    pn = " ".join([PX["kit"], *(PX["stages"][n] for n in g.stages)])
    plan.items += [Item("PlanetaryX", pn, (*k, face), up=below, turn=turn, site=where, length=long),
                   Item("Kraken X60", X60["pn"], (*k, face - s * long), up=below, turn=turn, site=where)]
    length = motor_bolt(thick, PX["reach"])
    if length is None:
        plan.problems.append(f"{where}: no stock screw goes {MIN_ENGAGE} to {PX['reach']} in into it through "
                             f"{thick:.4f} in; bolts left out")
        return set(ring), "below" if below else "above"
    plan.notes.append(f"{where}: {math.prod(g.stages)}:1, {length} in screws go {length - thick:.4f} in into it")
    plan.items += [Item("#10-32 button screw", SCREWS[length], (*o, inner), up=below, site=where) for o in ring]
    return set(ring), "below" if below else "above"


def _wrap(a: float) -> float:
    return (a + 180) % 360 - 180


def _tapped(a: float, m: dict) -> bool:
    return abs(_wrap(a - 30 * round(a / 30))) < 0.15 and abs(_wrap(30 * round(a / 30) - m["bump"])) > 1


def _pinion(plan: Plan, g: GearPair, axes) -> None:
    where = f"gears at {at(g.motor)} and {at(g.shaft)}"
    motor, big = (next((x for x in plan.items if x.family == name and math.dist(x.at[:2], k) < ON_AXIS), None)
                  for name, k in (("Kraken X60", g.motor), (f"gear {g.gear}", g.shaft)))
    off = math.dist(g.motor, g.shaft) - (g.pinion + g.gear) / 40
    if not motor or not big or abs(off) > 0.005:
        why = "a motor or a shaft is missing" if not motor or not big else f"the centres are {off:+.4f} in off"
        plan.problems.append(f"{where}: {why}; no gears placed")
        plan.items = [x for x in plan.items if x is not big]
        return
    reach = max(abs(z - motor.at[2]) for z in (big.at[2], big.at[2] + g.width))
    if reach > X60["shaft"][1]:
        plan.problems.append(f"{where}: the pinion's far side is {reach:.3f} in from the motor's face and its shaft is "
                             f"{X60['shaft'][1]} in long; pinion drawn, but it is not on the shaft")
    # a tooth of the pinion goes into the gap of the gear that faces it; the gear stays square to its hex
    a = math.degrees(math.atan2(g.shaft[1] - g.motor[1], g.shaft[0] - g.motor[0]))
    turn = a + ((a + 180) * g.gear / 360 % 1 + 0.5) * 360 / g.pinion
    plan.items.append(Item(f"pinion {g.pinion}", "", (*g.motor, big.at[2]), turn=turn, site=where))


# ------------------------------------------------------------------------------------------------ placing, checking
def matrix(x: Item) -> list:
    c, s, u = math.cos(math.radians(x.turn)), math.sin(math.radians(x.turn)), 1 if x.up else -1
    px, py, pz = i(*x.at)
    return [c, -s, 0, px, u * s, u * c, 0, py, 0, 0, u, pz]      # turned about its own z, then over about x


def inserts(items: list[Item], lib: Path, gears: tuple[GearPair, ...] = ()) -> list[tuple[str, dict]]:
    seen, c = set(), []
    for x in items:
        kind, _, teeth = x.family.partition(" ")
        if kind in ("gear", "pinion"):
            width = next(g.width for g in gears)
            how = {"path": str(gear_file(lib, int(teeth), width, "hex" if kind == "gear" else "8mm"))}
        else:
            how = {"path": str(library(lib, x.family))}
            if x.length:
                how["parameters"] = {"length": f"{x.length:.4f} in", "pn": x.row}
            else:
                how["configuration"] = x.row
        again = (x.family, x.row) in seen
        seen.add((x.family, x.row))
        c.append(("component.insert_design", {**how, "parent": HARDWARE, "name": f"{x.family} {x.row}".strip(),
                                              "matrix": matrix(x), **({"reuse": True} if again else {})}))
    return c


def clear_old(design: Path) -> list[tuple[str, dict]]:
    names = [c["name"] for c in run([("component.list", {"compact": True})], design)[0]["components"]]
    return [("component.delete", {"component": HARDWARE})] if HARDWARE in names else []


def fill(design: Path, out: Path, lib: Path, gears: tuple[GearPair, ...] = (), extra: tuple = (),
         planetaries: tuple[Planetary, ...] = ()) -> dict:
    """Read, choose, place, check, save. A joint that hits something of the student's is left out and named.
    `extra`: more commands to run on the finished design; their replies come back in "extra"."""
    old = clear_old(design)
    plan = choose(run([*old, ("inspect.holes", {})], design)[-1]["holes"], gears, planetaries)
    items = plan.items
    while True:                                                       # twice at most: taking parts out adds no overlap
        todo = [*old, ("component.create", {"name": HARDWARE, "parent": "root", "activate": False}),
                *inserts(items, lib, gears)]
        got = run([*todo, ("inspect.clearance", {}), ("assembly.bom", {}), *extra], design, out)
        made = {r["occurrence"]: x for r, x in zip(got[len(old) + 1:], items, strict=False)}
        check = got[len(todo)]
        hits = clashes(overlaps(out, check), made)
        blocked = {h.site: h.what for h in hits if h.site and h.theirs}
        if not blocked:
            break
        plan.problems += [f"{site}: {what}; left empty" for site, what in blocked.items()]
        items = [x for x in items if x.site not in blocked]
    plan.problems += [f"{h.site or 'your own parts'}: {h.what}" for h in hits]
    if check["unchecked_count"] or check["truncated"]:
        plan.problems.append(f"the clash check is not complete: {check['unchecked_count']} pairs were not compared "
                             f"{check['unchecked'][:2]}")
    bom = {r["part_number"] or r["definition"]: r["count"] for r in got[len(todo) + 1]["rows"]}
    return {"items": items, "problems": plan.problems, "notes": plan.notes, "bom": bom, "check": check,
            "extra": got[len(todo) + 2:]}


@dataclass(frozen=True)
class Hit:
    site: str                                            # the joint; "" when neither part is ours
    what: str
    theirs: bool                                         # one of the two is the student's


def overlaps(design: Path, check: dict) -> list[dict]:
    """`inspect.clearance` finds overlaps 13 times faster than `inspect.interference` (8 s for 118 s on 30 bodies), but
    does not say which copy of a part it means. So the slow one looks again, at those pairs only."""
    pairs = [("inspect.interference", {"bodies": [h["a"]], "against": [h["b"]]}) for h in check["overlaps"]]
    return [h for r in run(pairs, design) for h in r["interferences"]] if pairs else []


def clashes(found: list[dict], made: dict[int, Item]) -> list[Hit]:
    out = []
    for h in found:
        ends = [(made.get(p["path_ids"][-1]) if p["path_ids"] else None, name)
                for p, name in ((h["a_part"], h["a"]), (h["b_part"], h["b"]))]
        (x, first), (other, name) = sorted(ends, key=lambda e: e[0] is None)
        name = f"{other.family} of {other.site}" if other else name
        out.append(Hit(x.site if x else "", f"{x.family if x else first} runs into {name} "
                                            f"({h['volume_mm3'] / MM**3:.5f} cubic in)", other is None))
    return out


def check_placed(design: Path) -> list[str]:
    """Is the hardware already in the design still right for its plates? Reads what is there, changes nothing."""
    parts, bom = run([("component.list", {}), ("assembly.bom", {})], design)
    pn = {c: r["part_number"] for r in bom["rows"] for c in r["components"]}
    long = {**_rows(SCREWS), **_rows(SPACERS)}
    placed = defaultdict(list)
    top = next((c for c in parts["components"] if c["name"] == HARDWARE), None)
    for o in top["children"] if top else ():
        m = o["transform"]
        placed[pn[o["component"]]].append(([v / MM for v in m[3][:3]], round(m[2][2])))
    axes = layers(run([*clear_old(design), ("inspect.holes", {})], design)[-1]["holes"])
    found = []
    nuts = placed.pop(NUT, [])
    for number, places in placed.items():
        if number not in SCREWS.values():
            continue
        for (x, y, z), up in places:
            k = next((k for k in axes if math.dist(k, (x, y)) < ON_AXIS), None)
            where = f"{number} at {at((round(x, 4), round(y, 4)))}"
            if k is None:
                found.append(f"{where}: no hole there any more")
                continue
            seat = axes[k][-1]["hi"] if up > 0 else axes[k][0]["lo"]
            if abs(seat - z) > 0.002:
                found.append(f"{where}: its head is {abs(seat - z):.4f} in off the plate")
            nut = next((n for n, _ in nuts if math.dist(n[:2], (x, y)) < ON_AXIS), None)
            if nut:
                grip = axes[k][-1]["hi"] - axes[k][0]["lo"]
                showing = (long[number] - grip - NUT_H) / PITCH
                if showing < SHOWING - 0.01:
                    found.append(f"{where}: too short, {showing:.1f} threads past the nut and it needs {SHOWING}")
    return found
