"""Field markers: games/<id>/field/markers.yaml names each target, pickup point and standing place once, at kickoff.

A target marker says where a piece must end up and how it may arrive, never where a robot must put it: every score
is a release and a flight, however short (lead, 2026-11-21). A marker is one pack entry measured on the field CAD:
`use` (target, pickup, or place: where robots stand for one of the
game's tests), `kind`, the `piece` it takes, optionally `align` (the piece dimension, a key in
pieces.yaml, whose axis must lie along the entry direction as the piece arrives), optionally `expect` (the cited
pack entries its size should agree with) and a `value` in the field CAD's frame:

- opening: `position` (centre of the rim), `entry` (unit direction a piece travels as it goes in), `outline` (rim)
- peg: `position` (the tip), `entry` (unit direction a piece slides on, along the peg), `length` (how far a sleeve
  slides before the peg bends or something blocks it; the base is position + length x entry) and `radius`
- point: `position` (on a surface: a floor spot, a shelf) and `entry` (unit direction a piece or robot arrives);
  a pickup point may add `centre`, the centre of a piece the field CAD stages there (a piece seated on a field
  element: ALGAE between two BRANCHES). Its position is where it touches the element and its entry points from the
  centre to there; no approach is checked (the piece is taken where it sits, touching what holds it)

`measure` reads a marker off the mesh from a rough point and direction; `check` confirms markers against the mesh
and against the manual, one line each.
"""
from collections import Counter
from pathlib import Path

import numpy as np
import yaml

from cortex.concept import pack, units

FILE = "field/markers.yaml"
HEADER = ("# Field markers: targets and pickup points, in the field CAD's frame.\n"
          "# Written by `poe mark` and `poe mark-copy` (measured on the field mesh); `poe field` checks each one.\n")
KINDS = ("opening", "peg", "point")
USES = ("target", "pickup", "place")
KEYS = ("use", "kind", "piece", "align", "expect")     # what a marker carries besides its measured entry
RAYS = 360              # directions an opening's rim is measured in
SLAB_M = (-0.02, -0.01, 0.0, 0.01, 0.02)   # planes along the entry direction each direction is tried in
APPROACH_M = 0.5        # the stretch before the marker that must be clear
NEAR_M = 0.015          # a marker point this close to the field mesh is "on" it
FLAT_M = 0.045          # an outline this flat (along the entry direction) is square to it
SLEEVE_M = 0.01         # a peg's usable length is where a sleeve this much bigger than the peg still slides
AGREE = {"angle": np.radians(2.0)}   # measured and cited agree within this (SI); lengths within AGREE_M
AGREE_M = 0.025
DEFAULT_RADIUS_M = 0.02


def load(game: str, root: Path = pack.GAMES) -> dict:
    """{name: {use, kind, piece, expect, position, entry, ...}} in SI; {} when the game has no markers file."""
    if not (root / game / FILE).exists():
        return {}
    out = {}
    for name, m in (pack.load(game, FILE, root).get("markers") or {}).items():
        value = {k: np.array(v, float) for k, v in units.to_si(m["value"], m["unit"]).items()}
        value["entry"] = value["entry"] / max(np.linalg.norm(value["entry"]), 1e-9)
        seed = np.array(m["measured_from"].get("seed", value["position"]), float)   # where it was measured from
        out[name] = ({k: m.get(k) for k in KEYS[:-1]} | {"expect": m.get("expect") or {}, "seed": seed}
                     | value)
    return out


def save(game: str, new: dict, root: Path = pack.GAMES) -> Path:
    """Add or replace markers ({name: marker}) in the game's markers file."""
    path = root / game / FILE
    doc = (yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else None) or {"markers": {}}
    doc["markers"] |= new
    rows = [yaml.safe_dump({k: v}, sort_keys=False, default_flow_style=True, width=10 ** 6).strip()[1:-1]
            for k, v in doc["markers"].items()]                      # one marker per line: a copy is a one-line diff
    path.write_text(HEADER + "\n".join(["markers:"] + [f"  {row}" for row in rows]) + "\n", encoding="utf-8")
    return path


def _frame(entry):
    """The entry direction as a unit vector, and two unit vectors square to it and to each other."""
    entry = np.asarray(entry, float) / np.linalg.norm(entry)
    u = np.cross(entry, [0, 0, 1] if abs(entry[2]) < 0.9 else [1, 0, 0])
    u /= np.linalg.norm(u)
    return entry, u, np.cross(u, entry)     # v points up whenever the entry direction is not vertical


def _ring(n, u, v):
    a = np.arange(n) * 2 * np.pi / n
    return a, np.outer(np.cos(a), u) + np.outer(np.sin(a), v)


def _simplify(xy: np.ndarray, tol: float = 0.008) -> list[int]:
    """Indices of a closed 2D outline's points, without those on the straight line between their neighbours."""
    keep = list(range(len(xy)))
    i = 0
    while len(keep) > 3 and i < len(keep):
        a, b, c = (xy[keep[(i + k) % len(keep)]] for k in (-1, 0, 1))
        (dx, dy), (ex, ey) = c - a, b - a
        if abs(dx * ey - dy * ex) / max(np.hypot(dx, dy), 1e-9) < tol:
            keep.pop(i)
        else:
            i += 1
    return keep


def _opening(field, seed, entry, reach):
    """Rays go out from the seed, square to the entry direction; the rim is where they first meet the field. Each
    direction is tried in a few planes either side of the seed, nearest hit wins, so the rim is found when the
    direction given is a degree or two off."""
    entry, u, v = _frame(entry)
    angles, dirs = _ring(RAYS, u, v)
    t, solid = field.cast(seed + np.outer(np.tile(SLAB_M, RAYS), entry), np.repeat(dirs, len(SLAB_M), axis=0))
    best = t.reshape(RAYS, -1).argmin(1) + np.arange(RAYS) * len(SLAB_M)
    t, solid, lift = t[best], solid[best], np.tile(SLAB_M, RAYS)[best]
    ok = t <= reach
    notes = [f"rim not found within {reach} m in {RAYS - ok.sum()} of {RAYS} directions"] if ok.sum() < RAYS else []
    if ok.sum() < 3:
        raise ValueError(f"no opening around {np.round(seed, 3).tolist()}: {notes[0]}")
    a, b = t[ok] * np.cos(angles[ok]), t[ok] * np.sin(angles[ok])       # rim in the opening's plane
    cross = a * np.roll(b, -1) - np.roll(a, -1) * b
    ca, cb = ((a + np.roll(a, -1)) * cross).sum(), ((b + np.roll(b, -1)) * cross).sum()
    centre = seed + (ca * u + cb * v) / (3 * cross.sum()) + lift[ok].mean() * entry   # centroid of the rim
    rim = (seed + np.outer(a, u) + np.outer(b, v) + np.outer(lift[ok], entry))[_simplify(np.column_stack([a, b]))]
    return {"position": centre, "entry": entry, "outline": rim}, solid[ok], notes


def _point(field, seed, entry, reach):
    """The first surface along the entry direction from the seed."""
    entry = _frame(entry)[0]
    t, solid = field.cast([seed], [entry])
    if not t[0] <= reach:
        raise ValueError(f"no surface within {reach} m of {np.round(seed, 3).tolist()} along the entry direction")
    return {"position": seed + t[0] * entry, "entry": entry}, solid, []


def _across(field, at, u, v, out=0.08):
    """Centre and radius of the peg where it crosses the plane through `at`: rays inward from a ring around it."""
    _, dirs = _ring(16, u, v)
    t, solid = field.cast(at + out * dirs, -dirs)
    hit = at + (out - t)[:, None] * dirs
    return hit[np.isfinite(t)].mean(0), float(np.median(out - t)), solid


def _peg(field, seed, entry, reach):
    """The tip is the first thing met along the entry direction near the seed. The axis is then measured from the
    peg's own centre line, and the usable length is how far a sleeve slides along it."""
    entry, u, v = _frame(entry)
    grid = np.arange(-0.06, 0.0601, 0.005)
    a, b = (g.ravel() for g in np.meshgrid(grid, grid))
    origins = seed - 0.3 * entry + np.outer(a, u) + np.outer(b, v)
    t, _ = field.cast(origins, np.tile(entry, (len(a), 1)))
    if not t.min() <= 0.3 + reach:
        raise ValueError(f"no peg within {reach} m of {np.round(seed, 3).tolist()} along the entry direction")
    tip = (origins + t[:, None] * entry)[t <= t.min() + 0.005].mean(0)
    axis = entry
    for _ in range(2):                                   # the second pass looks square to the first pass's axis
        c1, _, _ = _across(field, tip + 0.02 * axis, u, v)
        c2, _, _ = _across(field, c1 + 0.06 * axis, u, v)
        if not np.isfinite(c1 + c2).all() or np.allclose(c1, c2):
            raise ValueError(f"nothing peg-like at {np.round(tip, 3).tolist()}: no wall found around the axis")
        axis, u, v = _frame(c2 - c1)
    tip = c1 + ((tip - c1) @ axis) * axis
    _, radius, solid = _across(field, tip + 0.02 * axis, u, v)
    s = np.arange(0.01, reach, 0.005)
    line = tip + np.outer(s, axis)
    sleeve = (line[:, None, :] + (radius + SLEEVE_M) * _ring(12, u, v)[1]).reshape(-1, 3)
    good = (field.distance(line) <= radius + 0.004) & (field.distance(sleeve).reshape(len(s), -1).min(1) > 0.003)
    length = float(s[np.argmin(good)] - 0.005) if not good.all() else float(s[-1])
    return {"position": tip, "entry": axis, "length": length, "radius": radius}, solid[solid >= 0], []


def measure(field, kind: str, seed, entry, reach: float = 1.5, note: str = "") -> tuple[dict, list[str]]:
    """Measure a marker of this kind on the mesh from a rough point and direction. Returns the marker's pack entry
    (value, unit, measured_from) and notes about anything odd."""
    seed = np.asarray(seed, float)
    value, solids, notes = {"opening": _opening, "peg": _peg, "point": _point}[kind](field, seed, entry, reach)
    parts = Counter(str(field.names[i]).split("/")[-1] or f"solid {i}" for i in solids)
    how = f"`poe mark` {kind} from the seed point (metres) on the field mesh. {note}".strip()
    return {"value": {k: np.round(v, 4).tolist() for k, v in value.items()}, "unit": "m",
            "measured_from": {"instance": "; ".join(n for n, _ in parts.most_common(3)),
                              "seed": np.round(seed, 4).tolist(), "note": how}}, notes


def measured(marker: dict) -> dict:
    """What a marker measures, in SI, by the names `expect` uses: across / along (an opening's extent; across is
    horizontal unless the entry is vertical), bottom / top (lowest and highest point), length and diameter (a peg)
    and angle (the entry direction's angle from level)."""
    entry, u, v = _frame(marker["entry"])
    pts = marker.get("outline", marker["position"][None])
    out = {"bottom": float(pts[:, 2].min()), "top": float(pts[:, 2].max()),
           "angle": float(np.arcsin(abs(entry[2])))}
    if "outline" in marker:
        out |= {"across": float(np.ptp(pts @ u)), "along": float(np.ptp(pts @ v))}
    if "length" in marker:
        out |= {"length": float(marker["length"]), "diameter": 2 * float(marker["radius"])}
    return out


def cited(game: str, markers: dict, root: Path = pack.GAMES) -> dict:
    """{marker: {quantity: (SI value, where)}} for every `expect`. A where may end in a member of the entry's value
    ("field/field.yaml:dimensions.opening.width"). An unknown where gives (None, where)."""
    found = {e.where: e for e in pack.entries(game, root)[0]}
    out = {}
    for name, m in markers.items():
        for quantity, where in m["expect"].items():
            head, _, member = where.rpartition(".")
            value = None
            if where in found and not isinstance(found[where].si, dict):
                value = found[where].si
            elif head in found and isinstance(found[head].si, dict):
                value = found[head].si.get(member)
            out.setdefault(name, {})[quantity] = (value, where)
    return out


def _fmt(quantity, value):
    return f"{np.degrees(value):.1f} deg" if quantity == "angle" else f"{value / units.IN:.2f} in."


def check(field, markers: dict, radius: dict | None = None, expected: dict | None = None) -> list[tuple[bool, str]]:
    """One (ok, line) per marker. Against the mesh: the marker sits on field geometry and a ball of `radius[piece]`
    passes along the last APPROACH_M before it (after it, for an opening a piece comes out of).
    Against the manual: every `expect` quantity agrees with its cited
    pack entry (`expected` from `cited`)."""
    lines = []
    for name, m in markers.items():
        r = (radius or {}).get(m["piece"], DEFAULT_RADIUS_M)
        entry, u, v = _frame(m["entry"])
        start, bad, good = 0.0, [], []
        if m["kind"] == "opening":
            off = field.distance(m["outline"]) if len(m["outline"]) else np.array([np.inf])
            tilt = np.abs((m["outline"] - m["position"]) @ entry).max(initial=0)
            if len(m["outline"]) < 3:
                bad.append("outline has fewer than 3 points")
            if off.max() > NEAR_M:
                bad.append(f"{(off > NEAR_M).sum()} of {len(off)} outline points are off the field, "
                           f"up to {off.max():.3f} m")
            if tilt > FLAT_M:
                bad.append(f"outline is not square to the entry direction (up to {tilt:.3f} m out of plane)")
            good.append(f"{len(off)} outline points on the field")
        elif m["kind"] == "peg":
            r = float(m["radius"]) + SLEEVE_M
            start = r + 0.005
            s = np.arange(0.01, max(float(m["length"]), 0.011), 0.01)
            line = m["position"] + np.outer(s, entry)
            sleeve = (line[:, None, :] + r * _ring(12, u, v)[1]).reshape(-1, 3)
            if m["length"] < 0.02:
                bad.append(f"usable length is {m['length']:.3f} m")
            if field.distance(line).max() > m["radius"] + NEAR_M:
                bad.append("no peg along the marked axis")
            elif field.touching(sleeve, 0.002).any():
                bad.append("something blocks a sleeve along the marked length")
            good.append(f"peg {m['length'] / units.IN:.1f} in. long")
        elif m["kind"] == "point":
            gap = float(field.distance(m["position"])[0])
            start = r + 0.005
            if gap > NEAR_M:
                bad.append(f"position is {gap:.3f} m off the field")
            good.append("on the field")
            if "centre" in m:
                seat = float(np.linalg.norm(m["centre"] - m["position"]))
                if abs(seat - r) > NEAR_M:
                    bad.append(f"its centre is {seat:.3f} m from where it touches, not the piece's radius {r:.3f} m")
                good.append("a seated piece's centre one radius off it (no approach: taken where it sits)")
                start = None
        else:
            bad.append(f"unknown kind {m['kind']!r} (one of {', '.join(KINDS)})")
        steps = np.linspace(start or 0.0, APPROACH_M, 26)
        out = m["kind"] == "opening" and m["use"] == "pickup"     # a piece comes out of a pickup opening: clear after
        blocked = [] if start is None else np.flatnonzero(
            field.touching(m["position"] + np.outer(steps if out else -steps, entry), r))
        if len(blocked):
            bad.append(f"blocked {steps[blocked[0]]:.2f} m {'after' if out else 'before'} it (ball radius {r:.3f} m)")
        got = measured(m)
        for quantity, (want, where) in (expected or {}).get(name, {}).items():
            if want is None or quantity not in got:
                bad.append(f"expect {quantity}: nothing to compare with at {where}")
            elif abs(got[quantity] - want) > AGREE.get(quantity, AGREE_M):
                bad.append(f"{quantity} {_fmt(quantity, got[quantity])} but the manual says {_fmt(quantity, want)}")
            else:
                good.append(f"{quantity} {_fmt(quantity, got[quantity])} (manual {_fmt(quantity, want)})")
        text = "WARNING " + "; ".join(bad) if bad else "ok: clear approach, " + ", ".join(good)
        lines.append((not bad, f"{name} ({m['use']} {m['kind']}): {text}"))
    return lines


def moved(marker: dict, mirror: str = "", rotate_deg: float = 0.0, about=(0.0, 0.0), shift=(0.0, 0.0, 0.0)) -> tuple:
    """Where a copy of a marker should be measured from: the original's seed point and entry direction after
    mirroring a coordinate ("x", "y" or "xy"), turning about a vertical axis through `about`, then shifting. The
    copy is measured again there, never assumed."""
    flip = np.array([-1.0 if c in mirror else 1.0 for c in "xyz"])
    a = np.radians(rotate_deg)
    turn = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    centre = np.array([about[0], about[1], 0.0])
    entry = turn @ (marker["entry"] * flip)
    return turn @ (marker["seed"] * flip - centre) + centre + np.asarray(shift, float), entry


def differences(a: dict, b: dict) -> list[str]:
    """What two markers that should be the same size disagree on."""
    ma, mb = measured(a), measured(b)
    return [f"{q} {_fmt(q, mb[q])} against {_fmt(q, ma[q])} on the original" for q in ma
            if q in mb and abs(ma[q] - mb[q]) > AGREE.get(q, AGREE_M)]


def _section(field, centre, normal, span):
    """The line segments where the plane through `centre` cuts the field's triangles within `span` of it."""
    tri = field.V[field.T]
    tri = tri[np.all(np.abs(tri - centre).max(1) < span, axis=1)]
    d = (tri - centre) @ normal
    nxt, dn = np.roll(tri, -1, axis=1), np.roll(d, -1, axis=1)
    cut = (d * dn) < 0                                    # edges that cross the plane
    two = cut.sum(1) == 2
    w = (d / np.where(cut, d - dn, 1))[..., None]
    return (tri + w * (nxt - tri))[two][cut[two]].reshape(-1, 2, 3)


def picture(field, marker: dict, path: Path, title: str = "", span: float = 1.2) -> Path:
    """Two sections of the field through the marker with the marker drawn on them: a side view (cut along the
    entry direction, floor at the bottom) and the view a piece has as it goes in."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    entry, u, v = _frame(marker["entry"])
    c = marker["position"]
    up = np.array([0.0, 0.0, 1.0])
    normal = np.cross(entry, up) if abs(entry[2]) < 0.999 else np.array([0.0, 1.0, 0.0])
    normal /= np.linalg.norm(normal)
    views = (("side view", normal, np.cross(normal, up), up), ("along the entry direction", entry, u, v))
    shape = marker.get("outline", c + np.outer([0, float(marker.get("length", 0))], entry))
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.5))
    for ax, (label, normal, ax1, ax2) in zip(axes, views):
        seg = _section(field, c, normal, span) - c
        ax.plot((seg @ ax1).T, (seg @ ax2).T, color="0.3", lw=0.6)
        rim = np.vstack([shape, shape[:1]]) - c
        ax.plot(rim @ ax1, rim @ ax2, "o-", color="tab:red", ms=3, lw=1, label=marker["kind"])
        ax.plot(0, 0, "+", color="tab:red", ms=14, label="position")
        if label == "side view":
            tail = -APPROACH_M * entry
            ax.annotate("", (0, 0), (tail @ ax1, tail @ ax2),
                        arrowprops={"arrowstyle": "->", "color": "tab:blue", "lw": 2})
            ax.plot([], [], color="tab:blue", label="entry")
        ax.set(aspect="equal", xlim=(-span, span), ylim=(-span, span), xlabel="m from the marker",
               ylabel="up, m" if label == "side view" else "", title=f"{title}: {label}")
    axes[0].legend(loc="lower left")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=110)
    plt.close(fig)
    return path
