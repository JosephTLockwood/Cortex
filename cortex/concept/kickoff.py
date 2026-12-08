"""The kickoff page (phase 4b part 2): what each concept can do, side by side, for students at kickoff. One
self-contained HTML file (no server, no script, no download), written to .cache/report/.

    uv run python -m cortex.concept kickoff --game GAME a_cx.txt "b_cx.txt=Label" ...

- **The capability table** at the top: a row per thing the game lets a robot do (every target and pickup its
  markers name, grouped by piece), a column per concept. A cell says from which side, at which pose, how far short
  it lets go and how long the move from its pickup pose takes. Nothing passes, fails or ranks
  (docs/decisions.md, "Capabilities, not requirements"): a concept that doesn't do it gets a grey dash.
- **A card per concept**: a side view per pose, drawn from its `CX link` boxes through the rig (cortex.concept.rig),
  with the floor, the frame perimeter and, where the pose scores or picks up, the field cut through the robot's
  middle where it stands, the target drawn in; a bar per pack test's cycle (drive, pickup, move, place; the pack's
  estimates hatched); stow height, weight and the slowest move; a link to its Onshape tab when `docs/pins.md` or a
  `CX onshape url:` line knows it.

Every number is `cortex.concept.capability.table`'s; this module only draws. How the page names things is the
pack's (`words:` in its game.yaml)."""
import html
import re
from pathlib import Path

import numpy as np

from cortex.concept import capability, pack
from cortex.concept.cx import _turn

OUT = pack.GAMES.parent / ".cache" / "report"
PINS = pack.GAMES.parent / "docs" / "pins.md"
IN = 0.0254
X_IN, Z_IN = (-66.0, 66.0), (0.0, 100.0)      # each side view's window, robot frame (front to the right)
NEAR_M = 2.5                                   # field triangles further than this from the stand are not cut
COLOURS = ("#5b6478", "#3f6fb5", "#8a5cc2", "#c27a2c", "#2f8f9d", "#b0527a", "#6d8a3a")   # by subsystem, in order
NONE = "<span class=no>&mdash;</span>"


# ---- words -------------------------------------------------------------------------------------------------------
def words(game: str, root: Path = pack.GAMES) -> dict:
    """{pieces: {name: word}, columns: {label: words}} from the pack's game.yaml (empty where it says nothing)."""
    w = pack.load(game, "game.yaml", root).get("words") or {}
    return {"pieces": w.get("pieces") or {}, "columns": w.get("columns") or {}}


def piece_word(name: str, w: dict) -> str:
    return w["pieces"].get(name, name.upper())


def column_word(col: dict, w: dict) -> str:
    return w["columns"].get(col["label"], col["label"].replace("_", " ").upper())


# ---- drawing helpers ---------------------------------------------------------------------------------------------
def hull(pts: np.ndarray) -> np.ndarray:
    """The convex hull of 2-D points (monotone chain), counter-clockwise."""
    p = sorted({(round(float(x), 3), round(float(y), 3)) for x, y in pts})
    if len(p) < 3:
        return np.array(p)

    def half(seq):
        out = []
        for q in seq:
            while len(out) >= 2 and ((out[-1][0] - out[-2][0]) * (q[1] - out[-2][1])
                                     - (out[-1][1] - out[-2][1]) * (q[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(q)
        return out
    lo, hi = half(p), half(p[::-1])
    return np.array(lo[:-1] + hi[:-1])


def to_robot(points_m: np.ndarray, stand) -> np.ndarray:
    """Field points (m) into the robot frame (inches) of a robot standing at (x, y m, heading deg)."""
    x, y, hdg = stand
    return (np.atleast_2d(points_m) - [x, y, 0]) @ _turn(hdg) / IN


def section(field, stand, y0_in: float) -> np.ndarray:
    """The field cut by the robot's vertical plane y = y0 (robot frame) where it stands: segments (n, 4: x1, z1, x2,
    z2, inches) inside the side view's window."""
    near = np.hypot(field.V[:, 0] - stand[0], field.V[:, 1] - stand[1]) < NEAR_M
    tri = field.T[near[field.T].all(1)]
    if not len(tri):
        return np.zeros((0, 4))
    used, inv = np.unique(tri, return_inverse=True)
    V = to_robot(field.V[used], stand)
    P = V[inv.reshape(tri.shape)]                      # (n, 3 corners, xyz)
    d = P[:, :, 1] - (y0_in + 1e-4)
    cross = (d.min(1) < 0) & (d.max(1) > 0)
    P, d = P[cross], d[cross]
    pts, ok = [], []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        da, db = d[:, a], d[:, b]
        good = da * db < 0
        t = np.where(good, da / np.where(good, da - db, 1), 0)[:, None]
        pts.append(P[:, a] + t * (P[:, b] - P[:, a]))
        ok.append(good)
    pts, ok = np.stack(pts, 1), np.stack(ok, 1)        # (n, 3 edges, xyz), (n, 3)
    first = ok.argmax(1)
    second = 2 - ok[:, ::-1].argmax(1)
    rows = np.arange(len(pts))
    a, b = pts[rows, first], pts[rows, second]
    seg = np.c_[a[:, 0], a[:, 2], b[:, 0], b[:, 2]]
    inside = ((seg[:, [0, 2]].max(1) > X_IN[0]) & (seg[:, [0, 2]].min(1) < X_IN[1])
              & (seg[:, [1, 3]].max(1) > Z_IN[0] - 1) & (seg[:, [1, 3]].min(1) < Z_IN[1]))
    seg = np.unique(seg[inside].round(1), axis=0)
    return seg[np.hypot(seg[:, 2] - seg[:, 0], seg[:, 3] - seg[:, 1]) > 0.05]


def polylines(seg: np.ndarray, tol: float = 0.3) -> list[np.ndarray]:
    """A cut's segments (n, 4) joined end to end into polylines (points on a 0.1 in grid), each simplified to within
    `tol` inches (Douglas-Peucker): the same drawing in far fewer points."""
    ends = {}
    pts = [((round(a, 1), round(b, 1)), (round(c, 1), round(d, 1))) for a, b, c, d in seg]
    for i, (p, q) in enumerate(pts):
        ends.setdefault(p, []).append(i)
        ends.setdefault(q, []).append(i)
    used = np.zeros(len(pts), bool)
    out = []
    for i in range(len(pts)):
        if used[i]:
            continue
        used[i] = True
        line = list(pts[i])
        for tail in (True, False):   # extend from the tail, then from the head
            while True:
                at = line[-1] if tail else line[0]
                nxt = next((j for j in ends.get(at, []) if not used[j]), None)
                if nxt is None:
                    break
                used[nxt] = True
                p, q = pts[nxt]
                far = q if p == at else p
                if tail:
                    line.append(far)
                else:
                    line.insert(0, far)
        out.append(_simplify(np.array(line), tol))
    return out


def _simplify(p: np.ndarray, tol: float) -> np.ndarray:
    if len(p) < 3:
        return p
    a, b = p[0], p[-1]
    ab = b - a
    n = np.hypot(*ab)
    d = (np.abs(ab[0] * (p[:, 1] - a[1]) - ab[1] * (p[:, 0] - a[0])) / n if n > 1e-9
         else np.hypot(*(p - a).T))
    k = int(d.argmax())
    if d[k] <= tol:
        return p[[0, -1]]
    return np.vstack([_simplify(p[: k + 1], tol)[:-1], _simplify(p[k:], tol)])


def _y(z: float) -> float:
    """SVG y of a height (inches; the SVG's units are inches, y down from the window's top)."""
    return Z_IN[1] - z


def _pts(xz) -> str:
    return " ".join(f"{x:.1f},{_y(z):.1f}" for x, z in xz)


def marker_svg(mark: dict, stand, radius_in: float) -> str:
    """The target or pickup marker drawn in the robot's frame: a peg as its length, an opening as its outline, a
    point (or a seated piece) as the piece's circle."""
    if mark["kind"] == "peg":
        a = to_robot(mark["position"], stand)[0]
        b = to_robot(mark["position"] + mark["entry"] * mark["length"], stand)[0]
        return (f"<line class=target x1={a[0]:.1f} y1={_y(a[2]):.1f} x2={b[0]:.1f} y2={_y(b[2]):.1f} "
                f"stroke-width={max(2 * mark.get('radius', 0.02) / IN, 1.5):.1f} />")
    if mark["kind"] == "opening" and "outline" in mark:
        o = to_robot(mark["outline"], stand)
        return f"<polygon class=target-o points='{_pts(o[:, [0, 2]])}' />"
    c = to_robot(mark.get("centre", mark["position"] + [0, 0, radius_in * IN]), stand)[0]
    return f"<circle class=target-o cx={c[0]:.1f} cy={_y(c[2]):.1f} r={max(radius_in, 1.5):.1f} />"


def held_svg(h: capability.Held, radius_in: float) -> str:
    """The piece held at a pose: a tube as its length (its diameter wide), a ball as its circle."""
    if h.length > 0:
        a, b = h.front, h.front - h.length * h.way
        w = 2 * radius_in
        return (f"<line class=piece-edge x1={a[0]:.1f} y1={_y(a[2]):.1f} x2={b[0]:.1f} y2={_y(b[2]):.1f} "
                f"stroke-width={w + 0.8:.1f} /><line class=piece x1={a[0]:.1f} y1={_y(a[2]):.1f} x2={b[0]:.1f} "
                f"y2={_y(b[2]):.1f} stroke-width={w - 0.6:.1f} />")
    return f"<circle class='piece ball' cx={h.front[0]:.1f} cy={_y(h.front[2]):.1f} r={radius_in:.1f} />"


def arch_colours(rig) -> dict:
    order = list(dict.fromkeys(lk.name.split(".")[0] for lk in rig.links.values()))
    return {a: COLOURS[i % len(COLOURS)] for i, a in enumerate(order)}


def side_view(concept, pose: str, held: list, use: dict | None, field, marks: dict, radii: dict) -> str:
    """One pose's side view (SVG, inches): the field cut where it stands (when the pose does something), the floor,
    the frame perimeter, every link's box and the piece it holds."""
    rig = concept.rig
    v = rig.pose_values(pose)
    out = []
    for z in (24, 48, 72, 96):
        out.append(f"<line class=grid x1={X_IN[0]} y1={_y(z)} x2={X_IN[1]} y2={_y(z)} />"
                   f"<text class=gl x={X_IN[0] + 1} y={_y(z) - 1}>{z} in</text>")
    frame = [lk for lk in rig.links.values() if lk.joint == "robot" and lk.name.split(".")[0] == "frame"
             and "bumper" not in lk.name]
    if frame:
        for x in (min(lk.lo[0] for lk in frame), max(lk.hi[0] for lk in frame)):
            out.append(f"<line class=perimeter x1={x:g} y1={_y(0)} x2={x:g} y2={_y(Z_IN[1])} />")
    if use and use.get("stand") and field is not None:
        y0 = float(np.mean([h.front[1] for h in held])) if held else 0.0
        seg = section(field, use["stand"], y0)
        if len(seg):
            d = "".join("M" + "L".join(f"{x:.1f} {_y(z):.1f}" for x, z in line) for line in polylines(seg))
            out.append(f"<path class=field d='{d}' />")
        mark = marks[use["marker"]]
        out.append(marker_svg(mark, use["stand"], radii.get(mark["piece"], 0.0) / IN))
    out.append(f"<line class=floor x1={X_IN[0]} y1={_y(0)} x2={X_IN[1]} y2={_y(0)} />")
    colour = arch_colours(rig)
    links = sorted(rig.links.values(), key=lambda lk: lk.joint != "robot")
    for lk in links:
        c = rig.corners(lk.name, v)
        arch = lk.name.split(".")[0]
        cls = "bumper" if "bumper" in lk.name else "link"
        out.append(f"<polygon class={cls} style='fill:{colour[arch]}' points='{_pts(hull(c[:, [0, 2]]))}'>"
                   f"<title>{html.escape(lk.name)}</title></polygon>")
    for h in held:
        out.append(held_svg(h, radii.get(h.piece, 0.0) / IN))
    w, ht = X_IN[1] - X_IN[0], Z_IN[1] - Z_IN[0]
    return (f"<svg viewBox='{X_IN[0]} -2 {w} {ht + 4}' role=img aria-label='side view at {html.escape(pose)}'>"
            + "".join(out) + "</svg>")


# ---- what the table and the cards say ------------------------------------------------------------------------
def uses_by_pose(row: dict) -> dict:
    """{pose: [use]}: what each pose does (a use: {col, side, cell, marker, stand}), targets before pickups."""
    out = {}
    for col in row["columns"]:
        for side in ("front", "back"):
            cell = row["cells"].get(col["label"], {}).get(side)
            if not cell or not cell.get("ok", True):
                continue
            out.setdefault(cell["pose"], []).append({"col": col, "side": side, "cell": cell,
                                                     "marker": col["marker"], "stand": cell.get("stand")})
    return out


def pose_order(rig, uses: dict, row: dict) -> list[str]:
    """Stow (the first pose), then the poses that pick up, then those that score, then the rest: block order."""
    picks = [p for p in rig.poses if any(u["col"]["use"] == "pickup" for u in uses.get(p, []))]
    scores = [p for p in rig.poses if p not in picks and p in uses]
    first = rig.poses[:1]
    rest = [p for p in rig.poses if p not in first + picks + scores]
    return list(dict.fromkeys(first + picks + scores + rest))


def detail(cell: dict, use: str) -> str:
    """A cell's short detail: the pose, how far short it lets go, the move from the pickup pose."""
    bits = [f"at <b>{html.escape(cell['pose'])}</b>"]
    if cell.get("end") == "back":
        bits.append("by the piece's other end")
    if use == "target" and cell["short_in"] >= 0.5:
        bits.append(f"lets go {cell['short_in']:.0f} in short")
    if "move_s" in cell:
        bits.append(f"{cell['move_s']:.2f} s move" if cell["move_s"] > 0.005 else "no move")
    return " &middot; ".join(bits)


def table_cell(cells: dict, use: str) -> str:
    out = []
    for side in ("front", "back"):
        c = cells.get(side)
        if not c or not c.get("ok", True):
            continue
        exact = use == "target" and c["how"] != "robust"
        mark = "&#9675;" if exact else "&#9679;"
        out.append(f"<div class=can><span class=mk>{mark}</span> <span class=side>{side}</span>"
                   f"{' <span class=exact>exact aim only</span>' if exact else ''}"
                   f"<small>{detail(c, use)}</small></div>")
    return "".join(out) or NONE


def summary(row: dict, w: dict) -> str:
    """One plain sentence: what the concept does, in the game's words."""
    can = []
    for col in row["columns"]:
        sides = [s for s, c in row["cells"].get(col["label"], {}).items() if c and c.get("ok", True)]
        if sides:
            how = " and ".join(sides)
            can.append(f"{column_word(col, w)} (from the {how})")
    return ("It does: " + "; ".join(can) + ".") if can else "It does none of the game's tasks yet."


# ---- the cycle bars ----------------------------------------------------------------------------------------------
def cycle_parts(test: dict) -> list[tuple[str, float, bool]]:
    """(part, seconds, an estimate) for one test's cycle: drive there and back, pick up, the mechanism's moves, the
    place. The pack's pickup and place times are estimates."""
    c = test["cycle"]
    put = c.get("placing")
    move = (put["there"]["t_s"] + put["back"]["t_s"]) if put else 0.0
    parts = [("drive", 2 * c["leg"], False), ("pick up", c["pick_s"], bool(c.get("pick_key")))]
    if put:
        parts += [("move", move, False), ("place", c["release_s"] - move, True)]
    else:
        parts += [("release", c["release_s"], False)]
    if c.get("late_s"):
        parts.append(("wait", c["late_s"], False))
    return [p for p in parts if p[1] > 1e-6]


def cycle_bars(row: dict, marks: dict, w: dict, scale_s: float) -> str:
    bars = []
    for t in row.get("tests") or []:
        col = next((c for c in row["columns"] if c["label"] == capability._label(t["target"])), None)
        name = column_word(col, w) if col else t["name"]
        pick = next((c for c in row["columns"] if c["label"] == capability._label(t["pickup"])), None)
        frm = f" from {column_word(pick, w).split(' from ')[-1]}" if pick else ""
        if t["cycle"] is None:
            bars.append(f"<div class=cyc><div class=cname>{html.escape(name)}</div>"
                        f"<div class=cbar>{NONE} <small class=mute>doesn't do it</small></div></div>")
            continue
        segs = []
        for part, s, est in cycle_parts(t):
            label = f"{part} {s:.1f} s" + (" (estimate)" if est else "")
            segs.append(f"<span class='seg {part.replace(' ', '')}{' est' if est else ''}' "
                        f"style='width:{100 * s / scale_s:.2f}%' title='{html.escape(label)}'>"
                        f"<i>{part} {s:.1f}</i></span>")
        pose = (t["cycle"].get("placing") or {}).get("pose")
        bars.append(f"<div class=cyc><div class=cname>{html.escape(name)}"
                    f"<small>{html.escape(frm.strip())}{f' &middot; at {html.escape(pose)}' if pose else ''}"
                    f"</small></div><div class=cbar>{''.join(segs)}<b class=tot>{t['cycle']['total']:.1f} s</b>"
                    f"</div></div>")
    return "".join(bars) or "<p class=mute>The game pack has no test cycles.</p>"


# ---- Onshape links -----------------------------------------------------------------------------------------------
def onshape_links(pins: Path = PINS) -> dict:
    """{source stem: Onshape URL} from docs/pins.md's Cortex Library table: a concept's Part Studio when its row
    names one, else the row's element."""
    if not pins.exists():
        return {}
    text = pins.read_text(encoding="utf-8")
    lib = re.search(r'"Cortex Library" \(`(\w+)`, workspace `(\w+)`', text)
    if not lib:
        return {}
    doc, ws = lib.groups()
    part = text[lib.start():]
    part = part[: part.find("\n## ", 1)] if "\n## " in part[1:] else part
    out = {}
    for line in part.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3:
            continue
        desc, src, elem = cells[:3]
        stems = [Path(s).stem for s in re.findall(r"[\w/]+\.fs", src)]
        studios = re.findall(r'Part Studio "[^"]+" `(\w{24})`', desc)
        elems = re.findall(r"`(\w{24})`", elem)
        if len(stems) == 1 and studios:
            ids = studios[:1]
        elif len(elems) >= len(stems):
            ids = elems[: len(stems)]
        else:
            continue
        for s, i in zip(stems, ids, strict=False):
            out.setdefault(s, f"https://cad.onshape.com/documents/{doc}/w/{ws}/e/{i}")
    return out


def onshape_url(path: Path, lines: list[str], links: dict) -> str | None:
    """The concept's own `CX onshape url:` line, else docs/pins.md's row for its source (the CX file's name)."""
    for ln in lines:
        m = re.match(r"CX onshape .*?\burl:(\S+)", ln)
        if m:
            return m.group(1)
    return links.get(path.stem.removesuffix("_cx"))


# ---- the page ----------------------------------------------------------------------------------------------------
def card(entry: dict, field, marks: dict, radii: dict, w: dict, scale_s: float, game: str,
         root: Path = pack.GAMES) -> str:
    concept, row = entry["concept"], entry["row"]
    rig = concept.rig
    slow = row["slowest"]
    heads = [("Stowed height", f"{row['stow_in']:.1f} in" if row["stow_in"] is not None else "&mdash;", ""),
             ("Weight", f"{row['weight_lb']:.0f} lb" if row["weight_lb"] is not None else "&mdash;",
              "without battery and bumpers, estimated"),
             ("Slowest move", f"{slow['t_s']:.2f} s" if slow else "&mdash;",
              f"{slow['from']} to {slow['to']}" if slow else "")]
    nums = "".join(f"<div class=num><span>{k}</span><b>{v}</b><small>{html.escape(s)}</small></div>"
                   for k, v, s in heads)
    link = (f"<a class=onshape href='{html.escape(entry['url'], quote=True)}' target=_blank rel=noopener>"
            f"Open in Onshape &#8599;</a>" if entry["url"] else "")
    views = ""
    if rig is not None:
        uses = uses_by_pose(row)
        held = capability.held(concept, game, marks, root)
        heights = _heights(concept)
        tiles = []
        for pose in pose_order(rig, uses, row):
            us = uses.get(pose, [])
            what = "; ".join(f"{html.escape(column_word(u['col'], w))}, {u['side']}" for u in us)
            if pose == rig.poses[0] and not what:
                what = "stowed: how it starts and drives"
            first = next((u for u in us if u["stand"]), None)
            hs = [h for h in held if h.pose == pose]
            tall = heights.get(pose)
            tiles.append(f"<figure>{side_view(concept, pose, hs, first, field, marks, radii)}<figcaption>"
                         f"<b>{html.escape(pose)}</b>{f' <span class=mute>{tall:.0f} in tall</span>' if tall else ''}"
                         f"<span class=what>{what or '<span class=mute>no game task at this pose</span>'}</span>"
                         f"</figcaption></figure>")
        views = f"<div class=views>{''.join(tiles)}</div>"
    return f"""<section class=card id='{entry['id']}'>
<header class=chead><h2>{html.escape(row['label'])}</h2>{link}</header>
<p class=does>{html.escape(summary(row, w))}</p>
<div class=nums>{nums}</div>
<h3>At each pose <small>side view, front to the right; grey: the field cut through the robot's middle where it
stands; orange: the target</small></h3>
{views}
<h3>One cycle <small>from the pickup to the target and back; hatched parts are the game pack's estimates</small></h3>
<div class=cycles>{cycle_bars(row, marks, w, scale_s)}</div>
</section>"""


def _heights(concept) -> dict:
    out = {}
    for ln in concept.lines:
        m = re.match(r"CX envelope pose:(\S+) .*?\bheight_in:([\d.]+)", ln)
        if m:
            out[m.group(1)] = float(m.group(2))
    return out


def table(entries: list[dict], w: dict) -> str:
    rows = [e["row"] for e in entries]
    cols = rows[0]["columns"] if rows else []
    pieces = list(dict.fromkeys(c["piece"] for c in cols))
    head = "".join(f"<th scope=col><a href='#{e['id']}'>{html.escape(e['row']['label'])}</a></th>" for e in entries)
    body = []
    for piece in pieces:
        body.append(f"<tr class=group><th colspan={len(entries) + 1}>{html.escape(piece_word(piece, w))}</th></tr>")
        for col in (c for c in cols if c["piece"] == piece):
            cells = "".join(f"<td>{table_cell(r['cells'].get(col['label'], {}), col['use'])}</td>" for r in rows)
            body.append(f"<tr><th scope=row>{html.escape(column_word(col, w))}"
                        f"<small>{'scores' if col['use'] == 'target' else 'picks up'}</small></th>{cells}</tr>")
    body.append(f"<tr class=group><th colspan={len(entries) + 1}>The robot</th></tr>")

    def line(name, sub, f):
        tds = "".join(f"<td>{f(r)}</td>" for r in rows)
        return f"<tr><th scope=row>{name}<small>{sub}</small></th>{tds}</tr>"
    body.append(line("Stowed height", "in", lambda r: f"{r['stow_in']:.1f} in" if r["stow_in"] is not None else NONE))
    body.append(line("Weight", "without battery and bumpers",
                     lambda r: f"{r['weight_lb']:.0f} lb" if r["weight_lb"] is not None else NONE))
    body.append(line("Slowest move", "between two of its poses", lambda r: (
        f"{r['slowest']['t_s']:.2f} s<small>{html.escape(r['slowest']['from'])} to "
        f"{html.escape(r['slowest']['to'])}</small>" if r["slowest"] else NONE)))
    names = list(dict.fromkeys(t["name"] for r in rows for t in r.get("tests") or []))
    for n in names:
        t0 = next(t for r in rows for t in r.get("tests") or [] if t["name"] == n)
        col = next((c for c in cols if c["label"] == capability._label(t0["target"])), None)
        what = column_word(col, w) if col else n

        def cyc(r, n=n):
            t = next((t for t in r.get("tests") or [] if t["name"] == n), None)
            return f"{t['cycle']['total']:.1f} s" if t and t["cycle"] else NONE
        body.append(line(f"One cycle: {html.escape(what)}", "drive, pick up, move, place", cyc))
    return (f"<div class=tablewrap><table class=cap><thead><tr><th scope=col>What it can do</th>{head}</tr></thead>"
            f"<tbody>{''.join(body)}</tbody></table></div>")


CSS = """
:root { --ink:#1b2130; --mute:#667085; --line:#e3e6ec; --bg:#f5f6f8; --card:#fff; --target:#e8890c;
        --field:#97a0b3; --piece:#f3efe2; }
* { box-sizing: border-box; }
html { font-size: 17px; }
body { margin: 0; background: var(--bg); color: var(--ink); font: 1rem/1.45 "Segoe UI", system-ui, sans-serif; }
main { max-width: 1500px; margin: 0 auto; padding: 28px 24px 60px; }
h1 { font-size: 1.7rem; margin: 0 0 4px; }
.lead { margin: 0 0 6px; font-size: 1.05rem; max-width: 70ch; }
.mute, small { color: var(--mute); }
.key { display: flex; flex-wrap: wrap; gap: 6px 22px; margin: 10px 0 18px; color: var(--mute); font-size: .9rem; }
.key b { color: var(--ink); }
.tablewrap { overflow-x: auto; background: var(--card); border-radius: 10px; box-shadow: 0 1px 3px rgba(0,0,0,.07); }
table.cap { border-collapse: collapse; width: 100%; }
.cap th, .cap td { padding: 9px 12px; text-align: left; vertical-align: top; border-top: 1px solid var(--line); }
.cap thead th { font-size: 1.05rem; border-top: none; border-bottom: 2px solid var(--line); white-space: nowrap; }
.cap thead a { color: var(--ink); text-decoration: none; border-bottom: 2px dotted #b8bfcc; }
.cap tbody th { font-weight: 600; min-width: 15em; }
.cap tbody th small, .cap td small { display: block; font-weight: 400; font-size: .8rem; }
.cap tr.group th { background: #eef0f4; font-size: .8rem; letter-spacing: .08em; text-transform: uppercase;
                   color: #4a5266; padding: 6px 12px; }
.cap td { min-width: 11em; }
.can { margin: 0 0 6px; }
.can:last-child { margin: 0; }
.mk { font-size: 1.1rem; line-height: 1; }
.side { font-weight: 600; }
.exact { font-size: .8rem; color: var(--mute); }
.no { color: #c2c7d0; font-size: 1.2rem; }
.card { background: var(--card); border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,.07); margin: 28px 0 0;
        padding: 18px 22px 22px; }
.chead { display: flex; align-items: baseline; gap: 18px; flex-wrap: wrap; }
.chead h2 { margin: 0; font-size: 1.45rem; }
.onshape { font-weight: 600; color: #2f5fb3; }
.does { margin: 6px 0 12px; font-size: 1.02rem; }
.nums { display: flex; flex-wrap: wrap; gap: 12px; }
.num { background: #f1f3f6; border-radius: 8px; padding: 8px 14px; min-width: 11em; }
.num span { display: block; font-size: .8rem; color: var(--mute); }
.num b { font-size: 1.35rem; }
.num small { display: block; font-size: .75rem; }
h3 { font-size: 1.05rem; margin: 20px 0 8px; }
h3 small { font-weight: 400; font-size: .82rem; }
.views { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 12px; }
figure { margin: 0; border: 1px solid var(--line); border-radius: 8px; padding: 6px 6px 8px; background: #fcfcfd; }
figure svg { width: 100%; height: auto; display: block; }
figcaption { font-size: .9rem; padding: 4px 4px 0; }
figcaption b { font-size: 1rem; margin-right: 6px; }
figcaption .what { display: block; }
svg .grid { stroke: #e7e9ee; stroke-width: .4; }
svg .gl { font-size: 4.2px; fill: #9aa1ae; }
svg .floor { stroke: #3b4150; stroke-width: 1.2; }
svg .perimeter { stroke: #9aa1ae; stroke-width: .5; stroke-dasharray: 2 2; }
svg .field { stroke: var(--field); stroke-width: .7; fill: none; stroke-linecap: round; }
svg .target { stroke: var(--target); stroke-linecap: round; fill: none; }
svg .target-o { stroke: var(--target); stroke-width: 1.4; fill: rgba(232,137,12,.15); }
svg .link { stroke: rgba(0,0,0,.45); stroke-width: .35; fill-opacity: .82; }
svg .bumper { stroke: rgba(0,0,0,.5); stroke-width: .35; fill-opacity: .95; }
svg .piece { stroke: var(--piece); stroke-linecap: butt; }
svg .piece-edge { stroke: #5c5646; stroke-linecap: butt; }
svg .ball { fill: #59b3a9; stroke: #2d6b64; stroke-width: .6; }
.cycles { display: grid; gap: 8px; }
.cyc { display: grid; grid-template-columns: minmax(12em, 18em) 1fr; gap: 12px; align-items: center; }
.cname { font-weight: 600; font-size: .95rem; }
.cname small { display: block; font-weight: 400; font-size: .78rem; }
.cbar { display: flex; align-items: center; min-height: 34px; }
.seg { display: inline-flex; align-items: center; justify-content: center; height: 30px; overflow: hidden;
       font-size: .75rem; color: #fff; border-right: 2px solid #fff; white-space: nowrap; }
.seg i { font-style: normal; padding: 0 4px; }
.seg.drive { background: #59627a; }
.seg.move { background: #3f6fb5; }
.seg.release, .seg.wait { background: #7d8597; }
.seg.est { color: #2b3140; background-color: #e9edf3;
           background-image: repeating-linear-gradient(135deg, rgba(60,70,90,.28) 0 3px, transparent 3px 8px); }
.tot { margin-left: 10px; font-size: 1rem; }
footer { margin-top: 30px; color: var(--mute); font-size: .85rem; max-width: 90ch; }
@media (max-width: 700px) { html { font-size: 15px; } .cyc { grid-template-columns: 1fr; } }
"""


def page(entries: list[dict], game: str, field, marks: dict, radii: dict, w: dict, root: Path = pack.GAMES) -> str:
    name = pack.load(game, "game.yaml", root).get("name", game)
    totals = [t["cycle"]["total"] for e in entries for t in e["row"].get("tests") or [] if t["cycle"]]
    scale = max(totals, default=1.0) * 1.08
    cards = "".join(card(e, field, marks, radii, w, scale, game, root) for e in entries)
    return f"""<!DOCTYPE html>
<html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>What each concept can do: {html.escape(name)}</title><style>{CSS}</style></head><body><main>
<h1>What each concept can do</h1>
<p class=lead>{html.escape(name)} &middot; {len(entries)} concepts. Each column is one concept; each row is something
the game lets a robot do. Everything is measured on the field's CAD. Nothing here is a score: a dash only means
the concept doesn't do that as it is drawn today.</p>
<div class=key><span><b>&#9679;</b> it does it, even with normal aiming error</span>
<span><b>&#9675;</b> only when lined up exactly</span><span><b>front / back</b> which side of the robot</span>
<span><b>at l4</b> the pose it uses</span><span><b>lets go 3 in short</b> the piece is released before the target and
travels the rest</span><span><b>0.58 s move</b> from its pickup pose</span></div>
{table(entries, w)}
{cards}
<footer>Made by <code>python -m cortex.concept kickoff</code> from each concept's CX lines (its blocks in Onshape).
Side views are the blocks' boxes, not the real parts. Cycle times use the game pack's drive speed, its pickup and
place times (estimates, hatched) and the mechanism's own moves under its motion limits.</footer>
</main></body></html>
"""


def build(paths: list, game: str, field, root: Path = pack.GAMES, cycles: bool = True,
          pins: Path = PINS) -> list[dict]:
    """Each CX file (`file` or `file=Label`) as {id, concept, row (capability.table), url}."""
    from cortex.concept import cx
    from cortex.concept.report import _label
    links = onshape_links(pins)
    out = []
    for i, spec in enumerate(paths):
        path, _, label = str(spec).partition("=")
        path = Path(path)
        concept = cx.parse(path.read_text(encoding="utf-8"))
        row = capability.table(concept, field, game, label or _label(path), root, cycles=cycles)
        out.append({"id": f"c{i}", "concept": concept, "row": row, "url": onshape_url(path, concept.lines, links)})
    return out


def write(paths: list, game: str, field, out: Path = OUT, root: Path = pack.GAMES,
          cycles: bool = True) -> tuple[Path, list[dict]]:
    from cortex.concept.field import markers, radii
    entries = build(paths, game, field, root, cycles)
    out.mkdir(parents=True, exist_ok=True)
    dest = out / f"{game}_kickoff.html"
    dest.write_text(page(entries, game, field, markers.load(game, root), radii(game, root), words(game, root), root),
                    encoding="utf-8")
    return dest, entries
