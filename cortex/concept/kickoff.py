"""The kickoff page (phase 4b part 2): what each concept can do, side by side, for students at kickoff. One
self-contained HTML file (no server, no script, no download), written to .cache/report/.

    uv run python -m cortex.concept kickoff --game GAME a_cx.txt "b_cx.txt=Label" ...

- **The capability table** at the top: a row per thing the game lets a robot do (every target and pickup its
  markers name, grouped by piece), a column per concept. A cell says from which side, at which pose, how far short
  it lets go and how long the move from its pickup pose takes. Nothing passes, fails or ranks
  (docs/decisions.md, "Capabilities, not requirements"): a concept that doesn't do it gets a grey dash.
- **A card per concept**: what it does in a sentence, stowed height, weight and the slowest move, a bar per pack
  test's cycle (drive, pickup, move, place; the pack's estimates hatched) and **Open in Onshape**, its Part Studio
  (`docs/pins.md` or a `CX onshape url:` line), where the Pose dropdown shows it at each pose. The 2D side views
  went (testers, 2026-12-08): Onshape shows the robot.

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
def to_robot(points_m: np.ndarray, stand) -> np.ndarray:
    """Field points (m) into the robot frame (inches) of a robot standing at (x, y m, heading deg)."""
    x, y, hdg = stand
    return (np.atleast_2d(points_m) - [x, y, 0]) @ _turn(hdg) / IN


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
    """{source stem: Onshape URL} from docs/pins.md's document tables (Cortex Library, each game document): a
    concept's Part Studio when its row names one, else the row's element."""
    if not pins.exists():
        return {}
    text = pins.read_text(encoding="utf-8")
    out = {}
    for doc_m in re.finditer(r'^"[^"]+" \(`(\w{24})`, workspace `(\w{24})`', text, re.M):
        doc, ws = doc_m.groups()
        part = text[doc_m.start():]
        part = part[: part.find("\n## ")] if "\n## " in part else part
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
    row = entry["row"]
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
    return f"""<section class=card id='{entry['id']}'>
<header class=chead><h2>{html.escape(row['label'])}</h2>{link}</header>
<p class=does>{html.escape(summary(row, w))}</p>
<div class=nums>{nums}</div>
<h3>One cycle <small>from the pickup to the target and back; hatched parts are the game pack's estimates</small></h3>
<div class=cycles>{cycle_bars(row, marks, w, scale_s)}</div>
</section>"""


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
.onshape { font-weight: 600; color: #fff; background: #2f5fb3; border-radius: 6px; padding: 5px 12px;
  text-decoration: none; }
.does { margin: 6px 0 12px; font-size: 1.02rem; }
.nums { display: flex; flex-wrap: wrap; gap: 12px; }
.num { background: #f1f3f6; border-radius: 8px; padding: 8px 14px; min-width: 11em; }
.num span { display: block; font-size: .8rem; color: var(--mute); }
.num b { font-size: 1.35rem; }
.num small { display: block; font-size: .75rem; }
h3 { font-size: 1.05rem; margin: 20px 0 8px; }
h3 small { font-weight: 400; font-size: .82rem; }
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
Open a concept in Onshape to see it at each pose (the Pose dropdown above its feature list). Cycle times use the
game pack's drive speed, its pickup and place times (estimates, hatched) and the mechanism's own moves under its
motion limits.</footer>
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
