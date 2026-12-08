"""The comparison page: several concepts' CX files judged on the same game tests, one row each, one plain HTML file
(no framework, no build step). Every number comes from `assess`, the same function `fly` and `rate` print from.

    uv run python -m cortex.concept report --game GAME --target TARGET a_cx.txt "b_cx.txt=Label" ...
"""
import html
import re
from itertools import groupby
from pathlib import Path

from cortex.concept import pack
from cortex.concept import rig as rig_mod

OUT = pack.GAMES.parent / ".cache" / "report"
IN, FT = 0.0254, 0.3048
PAIR = re.compile(r"(\w+):(\S+)")


def assess(concept, field, marks: dict, name: str, game: str) -> dict:
    """The reach search at one target, the rate budget at its best release and every test: {found, firm, line, top,
    numbers, tests, problems}."""
    from cortex.concept.flight import reach
    from cortex.concept.flight.fly import piece
    from cortex.concept.rate import budget, tests
    mark = marks[name]
    found = reach.search(concept, field, mark, game)
    firm, line, top = reach.describe(found, name)
    speed = top[1] if top else next(ex.speed for ex in concept.settings.values() if ex.speed)
    numbers = budget.Budget(concept, game, piece(game, mark["piece"]), name).numbers(speed, top[3] if top else None)
    done, problems = tests.results(concept, field, marks, game, {name: found})
    return {"found": found, "firm": firm, "line": line, "top": top, "numbers": numbers, "tests": done,
            "problems": problems}


def _cx(lines: list[str], head: str) -> dict:
    line = next((x for x in lines if x.startswith(head + " ")), None)
    return dict(PAIR.findall(line)) if line else {}


def row(label: str, text: str, game: str, target: str, field) -> dict:
    """One concept's results as numbers (None where its CX lines don't say)."""
    from cortex.concept import cx
    from cortex.concept.field import markers
    from cortex.concept.flight import reach
    concept = cx.parse(text)
    a = assess(concept, field, markers.load(game), target, game)
    lines = concept.lines
    summed = reach.band(a["found"])
    out = {"label": label, "assess": a, "robust": None, "clean_only": None, "best": None}
    if summed:
        key, hits, top, _ = summed
        dists = [h[0] / IN for h in hits]
        out["robust" if key == "robust" else "clean_only"] = (min(dists), max(dists))
        out["best"] = (top[0] / IN, top[1] / FT)
    env, foot = _cx(lines, "CX envelope"), concept.box
    out["height"] = float(env["height_in"]) if "height_in" in env else (foot[5] / IN if foot else None)
    out["piece"] = a["found"]["piece"].name
    out["rig"] = out["tips"] = None
    shooter = _cx(lines, "CX arch shooter")
    if concept.rig is not None:   # every pose prints an envelope: the tallest, and stowed at the first pose
        envs = [dict(PAIR.findall(x)) for x in lines if x.startswith("CX envelope ")]
        tops = {e["pose"]: float(e["height_in"]) for e in envs if "height_in" in e and "pose" in e}
        if tops:
            out["height"] = max(tops.values())
            out["stowed"] = tops.get(concept.rig.poses[0])
        out["rig"] = rig_mod.summary(concept.rig)
        out["tips"] = tips(concept, a)
    elif "hood_top_in" in shooter:   # stowed: the hood at its lowest top; the intake and hopper as they are
        tops = [float(shooter["hood_top_in"].split("..")[0])]
        tops += [float(_cx(lines, f"CX arch {k}").get("top_in", 0)) for k in ("intake", "hopper")]
        out["stowed"] = max(tops)
    else:
        out["stowed"] = None
    hands = [x for x in lines if x.startswith("CX handoff ")]
    out["handoffs"] = (sum(x.endswith(" OK") for x in hands), len(hands)) if hands else None
    mass, check = _cx(lines, "CX mass"), _cx(lines, "CX check mass")
    out["mass"] = float(mass["total_lb"]) if "total_lb" in mass else None
    out["r103_margin"] = float(check["margin_lb"]) if "margin_lb" in check else None
    n = a["numbers"]
    out["firing"], out["binding"] = n["firing"], n["binding"]
    out["tests"] = {t["name"]: t for t in a["tests"]}
    return out


def tips(concept, a: dict) -> list[dict]:
    """Each placing exit's tip (the held piece's leading end) in the robot frame at its pose, how far it reaches past
    the bumpers, and the game's tests that place from it."""
    rig = concept.rig
    front = max((lk.hi[0] for lk in rig.links.values() if "bumper" in lk.name), default=None)
    out = []
    for ex in concept.settings.values():
        pose = rig.pose_of(ex.setting)
        if pose is None:
            continue
        p = ex.local_p[0] / IN
        used = [t for t in a["tests"] if t.get("setting") == ex.setting]
        out.append({"setting": ex.setting, "pose": pose, "x": p[0], "y": p[1], "z": p[2],
                    "past": p[0] - front if front is not None else None, "tests": used})
    return out


# columns: key -> (group, heading, unit, value for marking the best, which way is better)
def _width(r):
    return r["robust"][1] - r["robust"][0] if r["robust"] else None


def _gap(r):
    g = (r.get("rig") or {}).get("least_gap")
    return g[0] if g else None


def _slowest(r):
    s = (r.get("rig") or {}).get("slowest")
    return s["calc"]["t_s"] if s else None


COLUMNS = {"robust": ("Scoring", "Robust band", "in", _width, max),
           "best": ("Scoring", "Best shot", "in @ ft/s", None, None),
           "height": ("Size", "Height", "in", lambda r: r["height"], min),
           "stowed": ("Size", "Stowed", "in", lambda r: r["stowed"], min),
           "firing": ("Rate", "Fires", "per s", lambda r: r["firing"], max),
           "handoffs": ("Build", "Hand-offs", "", None, None),
           "mass": ("Build", "Mass", "lb est.", lambda r: r["r103_margin"], max),
           "sweeps": ("Joints", "Sweeps", "OK of moves", None, None),
           "gap": ("Joints", "Least gap", "in, moving", _gap, max),
           "slowest": ("Joints", "Slowest move", "s", _slowest, min)}
NONE = "<span class=none>&ndash;</span>"


def _short(test: str) -> str:
    """goal_from_pickup_at_place -> "pickup @ place": the column head (the full name is its hover text)."""
    return test.split("_from_", 1)[-1].replace("_at_", " @ ").replace("_floor", "").replace("_", " ")


def _tip(text: str) -> str:
    return f" title='{html.escape(text, quote=True)}'"


def _cell(key: str, r: dict) -> str:
    if key == "robust":
        if r["robust"]:
            lo, hi = r["robust"]
            return f"{lo:.0f}&ndash;{hi:.0f}" if hi - lo >= 0.5 else f"{lo:.0f}"
        if r["clean_only"]:
            return f"<span class=bad{_tip('clean, but not robust: ' + r['assess']['line'])}>not robust</span>"
        return f"<span class=bad{_tip(r['assess']['line'])}>nowhere</span>"
    if key == "best":
        return f"{r['best'][0]:.0f} <small>@</small> {r['best'][1]:.1f}" if r["best"] else NONE
    if key in ("height", "stowed"):
        return f"{r[key]:.1f}" if r[key] is not None else NONE
    if key == "handoffs":
        if not r["handoffs"]:
            return NONE
        ok, n = r["handoffs"]
        return "<span class=ok>&#10003;</span>" if ok == n else f"<span class=bad>{ok}/{n}</span>"
    if key == "mass":
        if r["mass"] is None:
            return NONE
        tip = f"R103: {r['r103_margin']:.1f} lb under the limit" if r["r103_margin"] is not None else "no mass check"
        return f"<span{_tip(tip)}>{r['mass']:.0f}</span>"
    if key == "firing":
        return f"<span{_tip(r['binding'] + ' limits it')}>{r['firing']:.1f}</span>"
    rig = r.get("rig")
    if key in ("sweeps", "gap", "slowest") and not rig:
        return NONE
    if key == "sweeps":
        ok, n = rig["sweeps_ok"]
        bad = "; ".join(f"{m['from']} to {m['to']}: {m['sweep']['why']}" for m in rig["moves"]
                        if m["sweep"] and not m["sweep"]["ok"])
        return (f"<span class=ok>{ok}/{n}</span>" if ok == n else f"<span class=bad{_tip(bad)}>{ok}/{n}</span>")
    if key == "gap":
        g = rig["least_gap"]
        if not g:
            return NONE
        sw = g[1]["sweep"]
        tip = f"{sw['pair']}, {g[1]['from']} to {g[1]['to']} at step {sw['link_at']} of {sw['steps']}"
        return f"<span{' class=bad' if g[0] < 0 else ''}{_tip(tip)}>{g[0]:.2f}</span>"
    if key == "slowest":
        m = rig["slowest"]
        blk = m["block"]
        tip = (f"{m['from']} to {m['to']}, {m['calc']['slowest']} slowest (cortex.calc on its motor line)"
               + (f"; the block's own: {blk['t_s']:.2f} s" if blk else ""))
        return f"<span{_tip(tip)}>{m['calc']['t_s']:.2f}</span>"
    raise KeyError(key)


def _test_cell(t: dict | None) -> str:
    """FUEL a second over the test's cycle (what it carries / the cycle's time): a small hopper's short cycle is not a
    fast one. The cycle and its parts are the hover text."""
    if t is None:
        return NONE
    if t["cycle"] is None:
        return f"<span class=bad{_tip(t['text'])}>&times;</span>"
    c = t["cycle"]
    tip = (f"{c['pieces']} a trip in a {c['total']:.1f} s cycle, from {t['distance'] / IN:.0f} in at "
           f"{t['speed'] / FT:.1f} ft/s: drive 2 x {c['leg']:.1f} s, pick {c['pick_s']:.1f} s, "
           f"release {c['release_s']:.1f} s")
    if not t["firm"]:
        return f"<span class=soft{_tip('clean, not robust; ' + tip)}>{c['per_s']:.2f}*</span>"
    return f"<span{_tip(tip)}>{c['per_s']:.2f}</span>"


def _best(values: list, better) -> set[int]:
    have = [(i, v) for i, v in enumerate(values) if v is not None]
    if len(have) < 2:
        return set()
    top = better(v for _, v in have)
    return {i for i, v in have if abs(v - top) < 1e-6}


def decides(rows: list[dict], test_names: list[str]) -> list[str]:
    """Two short lines on what decides between the concepts: a test only some complete robustly, then the most FUEL a
    second on the first test, and why."""
    out = []
    what = (rows[0].get("piece") or "pieces").upper() if rows else "pieces"
    firm = {n: [r["label"] for r in rows if (t := r["tests"].get(n)) and t["cycle"] and t["firm"]] for n in test_names}
    split = [n for n in test_names if 0 < len(firm[n]) < len(rows)]
    if split:   # the test that splits them most: the fewest robust
        name = min(split, key=lambda n: len(firm[n]))
        if len(firm[name]) * 2 <= len(rows):
            out.append(f"Only {_and(firm[name])} score{'s' * (len(firm[name]) == 1)} robustly on {_short(name)}.")
        else:
            rest = [r["label"] for r in rows if r["label"] not in firm[name]]
            out.append(f"All but {_and(rest)} score robustly on {_short(name)}.")
    for name in test_names:
        got = sorted(((r, t) for r in rows if (t := r["tests"].get(name)) and t["cycle"] and t["firm"]),
                     key=lambda g: -g[1]["cycle"]["per_s"])
        if len(got) > 1:
            (a, ta), (b, tb) = got[0], got[1]
            ca, cb = ta["cycle"], tb["cycle"]
            why = (f"it carries {ca['pieces']} a trip against {cb['pieces']}" if ca["pieces"] > cb["pieces"] else
                   f"its cycle is {cb['total'] - ca['total']:.1f} s shorter" if ca["total"] < cb["total"] else
                   "it fires faster")
            out.append(f"Most {what} a second on {_short(name)}: {a['label']}, {ca['per_s']:.2f} "
                       f"({b['label']} {cb['per_s']:.2f}); {why}.")
            break
    return out or ["No test is completed robustly by two concepts."]


def _and(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


CSS = """
:root { --ink:#1d2330; --mute:#6b7385; --line:#e6e8ee; --bg:#f6f7fa; --good:#1f8a4c; --goodbg:#e4f5ea;
        --bad:#c0392b; --soft:#b7791f; --accent:#3b5bdb; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink);
       font: 14px/1.5 "Segoe UI", system-ui, -apple-system, sans-serif; }
main { max-width: 1100px; margin: 0 auto; padding: 32px 24px 48px; }
header h1 { font-size: 22px; margin: 0; letter-spacing: -.01em; }
header p { margin: 4px 0 0; color: var(--mute); }
.verdict { margin: 20px 0; padding: 14px 18px; background: #fff; border-left: 4px solid var(--accent);
           border-radius: 8px; box-shadow: 0 1px 2px rgba(0,0,0,.05); }
.verdict p { margin: 2px 0; font-size: 15px; }
.card { background: #fff; border-radius: 10px; box-shadow: 0 1px 3px rgba(0,0,0,.06); overflow-x: auto; }
table { border-collapse: collapse; width: 100%; font-variant-numeric: tabular-nums; }
th, td { padding: 10px 12px; text-align: right; white-space: nowrap; }
th:first-child, td:first-child { text-align: left; }
thead tr.group th { font-size: 11px; text-transform: uppercase; letter-spacing: .06em; color: var(--mute);
                    font-weight: 600; padding-bottom: 0; border-bottom: none; }
thead tr.group th:not(:empty) { border-bottom: 2px solid var(--line); }
thead tr.head th { font-weight: 600; font-size: 13px; border-bottom: 1px solid var(--line); vertical-align: bottom; }
thead small { display: block; font-weight: 400; color: var(--mute); font-size: 11px; }
tbody tr + tr td, tbody tr + tr th { border-top: 1px solid var(--line); }
tbody th { font-weight: 600; }
tbody tr:hover { background: #fafbfd; }
td.best span, td.best { color: var(--good); font-weight: 700; }
td.best { background: var(--goodbg); }
.ok { color: var(--good); font-weight: 700; }
.bad { color: var(--bad); font-weight: 600; }
.soft { color: var(--soft); }
.none { color: #c3c7d1; }
[title] { cursor: help; }
td small { color: var(--mute); }
.legend { color: var(--mute); font-size: 12px; margin: 10px 2px 0; }
details { margin-top: 24px; color: var(--mute); }
h2 { font-size: 16px; margin: 28px 0 8px; }
h2 + .card, .card + .card { margin-top: 10px; }
td.wrap { white-space: normal; text-align: left; max-width: 360px; }
details summary { cursor: pointer; font-weight: 600; }
details li { margin: 4px 0; font-size: 13px; }
"""


def _f(v, fmt=".2f", bad_below=None) -> str:
    x = rig_mod._num(v) if not isinstance(v, (int, float)) else v
    if x is None:
        return NONE
    return f"<span class=bad>{x:{fmt}}</span>" if bad_below is not None and x < bad_below else f"{x:{fmt}}"


MOVE_HEADS = (("Move", ""), ("Sweep", ""), ("Steps", ""), ("Least link gap", "in, pair @ step"), ("Frame", "in"),
              ("Bumper", "in"), ("Floor", "in"), ("Height", "in, most"), ("Extension", "in, most"),
              ("Time", "s, motor lines"), ("Block's time", "s"))


def joints(r: dict) -> str:
    """One concept's joints: every move with its sweep (the FeatureScript's `CX sweep`) and its time from the motor
    lines (cortex.calc) beside the block's own; each joint's longest move; each placing tip's reach."""
    rig = r["rig"]
    moves = []
    for m in rig["moves"]:
        sw, calc, blk = m["sweep"] or {}, m["calc"], m["block"]
        each = "; ".join(f"{n}: {t:.3f} s ({how})" if t is not None else f"{n}: {how}"
                         for n, (t, how) in calc["joints"].items())
        ok = (NONE if not sw else "<span class=ok>OK</span>" if sw["ok"] else
              f"<span class=bad{_tip(sw['why'])}>WARNING</span>")
        gap = (NONE if not sw or sw.get("pair") in (None, "none") else
               f"{_f(sw.get('link_clear_in'), bad_below=0)} <small>{html.escape(sw['pair'])} @ {sw['link_at']}</small>")
        moves.append(
            f"<tr><th scope=row>{html.escape(m['from'])} &rarr; {html.escape(m['to'])}</th><td>{ok}</td>"
            f"<td>{sw.get('steps', '')}</td><td>{gap}</td><td>{_f(sw.get('frame_clear_in'), bad_below=0)}</td>"
            f"<td>{_f(sw.get('bumper_clear_in'), bad_below=0)}</td><td>{_f(sw.get('floor_clear_in'), bad_below=0)}</td>"
            f"<td>{_f(sw.get('height_in'), '.1f')}</td><td>{_f(sw.get('extension_in'), '.1f')}</td>"
            f"<td{_tip(each)}>{calc['t_s']:.2f} <small>{html.escape(calc['slowest'] or '')}</small></td>"
            f"<td>{_f(blk['t_s']) if blk else NONE}</td></tr>")
    js = []
    for name, j in rig["joints"].items():
        jt = j["joint"]
        vals = ", ".join(f"{p} {v:g}" for p, v in jt.values.items())
        mv = j["move"]
        js.append(f"<tr><th scope=row>{html.escape(name)}</th><td>{jt.kind}</td>"
                  f"<td>{jt.range[0]:g}..{jt.range[1]:g} {jt.unit}</td><td class=wrap>{html.escape(vals)}</td>"
                  f"<td{_tip(j['how'])}>{j['longest_s']:.2f}"
                  f" <small>{html.escape(mv['from'] + ' to ' + mv['to']) if mv else ''}</small></td></tr>")
    tp = []
    for t in r["tips"] or []:
        used = "; ".join(f"{x['name']}: " + (f"{'robust' if x['firm'] else 'clean only'} from "
                                             f"{x['distance'] / IN:.0f} in" if x["cycle"] else "nowhere")
                         for x in t["tests"])
        tp.append(f"<tr><th scope=row>{html.escape(t['setting'])}</th><td>{t['x']:.1f}, {t['z']:.1f}</td>"
                  f"<td>{_f(t['past'], '.1f')}</td><td class=wrap>{html.escape(used) or NONE}</td></tr>")
    head = "".join(f"<th>{h}<small>{u}</small></th>" if u else f"<th>{h}</th>" for h, u in MOVE_HEADS)
    return f"""<h2>{html.escape(r['label'])}: joints</h2>
<div class=card><table><thead><tr class=head>{head}</tr></thead><tbody>{"".join(moves)}</tbody></table></div>
<div class=card><table><thead><tr class=head><th>Joint</th><th>Kind</th><th>Range</th><th>Per pose</th>
<th>Longest move<small>s</small></th></tr></thead><tbody>{"".join(js)}</tbody></table></div>
<div class=card><table><thead><tr class=head><th>Placing tip</th><th>Tip x, z<small>in, robot frame</small></th>
<th>Past the bumpers<small>in</small></th><th>The game's tests from it</th></tr></thead>
<tbody>{"".join(tp)}</tbody></table></div>
"""


def page(rows: list[dict], game: str, target: str) -> str:
    test_names = list(dict.fromkeys(n for r in rows for n in r["tests"]))
    marks = {k: _best([c[3](r) for r in rows], c[4]) for k, c in COLUMNS.items() if c[3]}
    marks |= {n: _best([(t := r["tests"].get(n)) and t["cycle"] and t["firm"] and t["cycle"]["per_s"] or None
                        for r in rows], max) for n in test_names}
    what = (rows[0].get("piece") or "pieces").upper() if rows else "pieces"
    names = [c[0] for c in COLUMNS.values()] + [f"{what} a second over a cycle"] * len(test_names)
    groups = "<th></th>" + "".join(f"<th colspan={len(list(n))}>{g}</th>" for g, n in groupby(names))
    heads = "".join(f"<th>{h}<small>{u or '&nbsp;'}</small></th>" for _, h, u, _, _ in COLUMNS.values())
    heads += "".join(f"<th{_tip(n)}>{html.escape(_short(n))}<small>per s</small></th>" for n in test_names)
    body = []
    for i, r in enumerate(rows):
        cells = [f"<th scope=row>{html.escape(r['label'])}</th>"]
        cells += [f"<td{' class=best' if i in marks.get(k, ()) else ''}>{_cell(k, r)}</td>" for k in COLUMNS]
        cells += [f"<td{' class=best' if i in marks.get(n, ()) else ''}>{_test_cell(r['tests'].get(n))}</td>"
                  for n in test_names]
        body.append("<tr>" + "".join(cells) + "</tr>")
    verdict = "".join(f"<p>{html.escape(x)}</p>" for x in decides(rows, test_names))
    notes = "".join(f"<li><b>{html.escape(r['label'])}</b>: {html.escape(r['assess']['line'])}</li>" for r in rows)
    return f"""<!DOCTYPE html>
<html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>Concepts at {html.escape(target)}</title><style>{CSS}</style></head><body><main>
<header><h1>Concepts at {html.escape(target)}</h1><p>{html.escape(game)} &middot; {len(rows)} concepts &middot;
the game's {len(test_names)} tests</p></header>
<section class=verdict>{verdict}</section>
<div class=card><table><thead><tr class=group>{groups}</tr><tr class=head><th>Concept</th>{heads}</tr></thead>
<tbody>{"".join(body)}</tbody></table></div>
<p class=legend>Green: best in its column. * clean but not robust. &times; can't score there. Hover any number for
how it was found.</p>
{"".join(joints(r) for r in rows if r.get("rig"))}
<details><summary>Reach search, as <code>fly</code> prints it</summary><ul>{notes}</ul></details>
</main></body></html>
"""


def write(paths: list, game: str, target: str | None, field, out: Path = OUT) -> tuple[Path, list[dict]]:
    from cortex.concept.field import markers
    marks = markers.load(game)
    target = target or next(n for n, m in marks.items() if m["use"] == "target")
    rows = []
    for spec in paths:   # a file, or file=Label
        path, _, label = str(spec).partition("=")
        rows.append(row(label or _label(Path(path)), Path(path).read_text(encoding="utf-8"), game, target, field))
    out.mkdir(parents=True, exist_ok=True)
    dest = out / f"{game}_{target}.html"
    dest.write_text(page(rows, game, target), encoding="utf-8")
    return dest, rows


def _label(path: Path) -> str:
    """The concept's own name (CX concept name:...), else the file's."""
    m = re.search(r"^CX concept .*?\bname:(.+)$", path.read_text(encoding="utf-8"), re.M)
    return m.group(1).strip() if m else path.stem.removesuffix("_cx")
