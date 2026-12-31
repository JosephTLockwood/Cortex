"""What a design session needs from a game pack, on one screen: the size rules, the pieces, what scores, the
estimates it has, the field dimensions it cites, and the field markers grouped so that 72 pegs are 3 lines. A peg or
opening is shown at its tip or rim; a point (a piece set down or picked up) at the piece's centre, which is what a
concept aims at, with where it touches."""
from pathlib import Path

import numpy as np

from cortex.game import pack, units
from cortex.game.field import markers

SIZE_RULES = ("starting_perimeter_length_max", "starting_height_max", "height_max", "extension_max")


def _prefix(names: list[str]) -> str:
    differ = (i for i, chars in enumerate(zip(*names, strict=False)) if len(set(chars)) > 1)
    return names[0][:next(differ, min(map(len, names)))]


def _common(names: list[str]) -> str:
    """The longest piece of text every name contains."""
    tail = names[0][::-1][:len(_prefix([n[::-1] for n in names]))][::-1]     # what every name ends with, if anything
    if len(tail) > 1 or len(_prefix(names)) > 1:
        return max(tail, _prefix(names), key=len)
    first = min(names, key=len)
    for size in range(len(first), 1, -1):
        for i in range(len(first) - size + 1):
            if all(first[i:i + size] in n for n in names):
                return first[i:i + size]
    return ""


def centre(m: dict, r: float) -> np.ndarray:
    """A point marker's piece centre (metres): the `centre` the field CAD staged, else one radius back from where it
    touches, against its way in (as the search and capability aim at it)."""
    if "centre" in m:
        return np.asarray(m["centre"], float)
    e = np.asarray(m["entry"], float)
    return np.asarray(m["position"], float) - r * e / np.linalg.norm(e)


def lines(game: str, root: Path = pack.GAMES) -> list[str]:
    found = {e.where: e for e in pack.entries(game, root)[0]}
    out = [f"{game}: size rules (rules.yaml:rules.<key>, inches): " + ", ".join(
        f"{k} {found['rules.yaml:rules.' + k].si / units.IN:g}" if "rules.yaml:rules." + k in found else f"{k} none"
        for k in SIZE_RULES)]
    for name, p in pack.load(game, "pieces/pieces.yaml", root)["pieces"].items():
        dims = ", ".join(f"{k} {v['value']:g} {v['unit']}" for k, v in p["dimensions"].items()
                         if isinstance(v.get("value"), (int, float)))
        limit = found.get(f"rules.yaml:rules.{name}_controlled_max")
        hold = f"; a robot may hold {limit.si:g}" if limit else ""
        out.append(f"{game}: piece {name} ({p['shape']}): {dims}{hold}")
    for key, a in pack.load(game, "scoring.yaml", root)["actions"].items():
        if a.get("piece"):
            out.append(f"{game}: scores {key}: {a['piece']} at {a.get('target_kind')}, points {a.get('points')}")
    out.append(f"{game}: estimates.yaml has: " + ", ".join(sorted(
        k.rsplit(".", 1)[1] for k in found if k.startswith("estimates.yaml:"))))
    def shown(e):
        v = e.data.get("value")
        body = "{" + ", ".join(f"{k} {x:g}" for k, x in v.items()) + "}" if isinstance(v, dict) else f"{v:g}"
        return f"{body} {e.data['unit']}"
    out.append(f"{game}: field/field.yaml:dimensions.<key> (value(GAME, ...) gives SI; a {{...}} one gives a dict): "
               + "; ".join(sorted(f"{k.split('dimensions.', 1)[1]} {shown(e)}" for k, e in found.items()
                                  if k.startswith("field/field.yaml:dimensions.")
                                  and isinstance(e.data.get("value"), (int, float, dict)) and "apriltag" not in k)))
    groups = {}
    from cortex.game.field import radii
    rad = radii(game, root)
    for name, m in markers.load(game, root).items():
        tilt = round(float(np.degrees(np.arcsin(-m["entry"][2]))) / 5) * 5
        groups.setdefault((m["use"], m["kind"], m["piece"], round(m["position"][2] / 0.05), tilt), []).append((name, m))
    for (use, kind, piece, _, tilt), group in groups.items():
        names = [n for n, _ in group]
        z = np.mean([m["position"][2] for _, m in group]) / units.IN
        way = ("straight down" if tilt == 90 else "level" if tilt == 0
               else f"{abs(tilt)} deg {'down' if tilt > 0 else 'up'}")
        label = f'names contain "{_common(names)}"' if len(names) > 1 and _common(names) else ", ".join(names[:4])
        where = f"{z:.0f} in. up"
        if kind == "point":   # the marker is where the piece touches; a concept aims at its centre (C1F)
            c = np.mean([centre(m, rad.get(piece, 0.0))[2] for _, m in group]) / units.IN
            where = f"centre {c:.1f} in. up (touches at {z:.1f} in.)"
        out.append(f"{game}: {use} {kind} for {piece}: {len(names)} marker{'s' * (len(names) > 1)}, {label}, "
                   f"{where}, a piece goes in {way} (e.g. {names[0]})")
    return out
