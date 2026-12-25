"""Rough robots of one game side by side: the same views, positions and animations of each, and plain geometry facts
(roadmap S3). The game's field file (side_view.py) has the views and says which facts matter.

    uv run python -m cortex.concept.moves compare FILE.sc FILE.sc [--out FOLDER]

Writes `compare.html` and its pictures. It gives no winner and no score, and no times: the animations show the path.
"""
import html
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from cortex.concept import launch, side_view
from cortex.concept.sc_design import MM, inches, joint_key, run

SIZE = (420, 520)
LEGS = {"in": 12, "up": 20, "out": 12, "rest": 4}      # frames: the same for every robot, so they play in step
BARE = [("browser.visibility", {"folder": f, "visible": False}) for f in ("sketches", "construction", "joints")]


def pictures(robot, out: Path) -> dict[tuple[str, str], str]:
    """(spot, view): the picture's file name."""
    def shot(job: tuple[str, str]) -> tuple[tuple[str, str], str]:
        spot, view = job
        camera = robot.field.view(spot)[view]
        name = f"{robot.name}_{spot}_{view}.png"
        script = [{"command": c, "params": p} for c, p in [*BARE, side_view._turn(spot)]]
        todo = out / f"{name}.json"
        launch.script(launch.solidcraft(), "snapshot", script, todo, "--in", str(robot.path), "--out", str(out / name),
                   "--camera", json.dumps(camera), "--width", str(SIZE[0]), "--height", str(SIZE[1]), "--no-axes",
                   "--no-grid")
        todo.unlink()
        return job, name

    with ThreadPoolExecutor(2) as pool:
        return dict(pool.map(shot, [(s, v) for s in robot.spots for v in robot.field.view(s)]))


def animations(robot, out: Path) -> dict[str, str]:
    """Per target, a GIF of the piece coming in, the way there and the piece going out. A robot file whose way is
    another one says so (`film`: the moves' names, "-" before one that runs backwards)."""
    load, *targets = robot.spots
    known = {m.name: m for m in robot.moves}
    piece = robot.piece.lower()
    made_of = getattr(robot.module, "film",
                      lambda s: [f"{piece} in", f"{load} to {s}", f"{piece} out at {s}"])
    stations = any(robot.fields[s] != robot.fields[load] for s in robot.spots)

    def film(spot: str) -> tuple[str, str]:
        stops, places, step = [], [], 0
        for name in made_of(spot):
            move = known[name.removeprefix("-")]
            points = move.points[::-1] if name.startswith("-") else move.points
            frames = LEGS["in" if name == f"{piece} in" else "out" if " out at " in name else "up"]
            stops += [(step, points[0])] if not stops else []
            stops += [(step + frames * i / (len(points) - 1), p) for i, p in enumerate(points[1:], 1)]
            places.append({"step": step, "config": move.place or load})
            step += frames
        stops.append((step + LEGS["rest"], stops[-1][1]))
        keys = [{**joint_key(j), "points": [[t, p[j]] for t, p in stops]} for j in stops[0][1]]
        # the part of the field that stands there changes on the way
        study = {"name": "film", "steps": step + LEGS["rest"], "keys": keys}
        study |= {"configs": places} if stations else {}
        name = f"{robot.name}_{spot}.gif"
        run([*BARE, ("motion.study", study),
             ("motion.export_animation", {"study": "film", "path": str(out / name), "width": SIZE[0], "height": SIZE[1],
                                          "camera": robot.field.view(spot)["corner"], "fps": 12, "grid": False,
                                          "axes": False})],
            robot.path)
        return spot, name

    with ThreadPoolExecutor(2) as pool:
        return dict(pool.map(film, targets))


@dataclass(frozen=True)
class Seen:
    """One position, measured off the solids, inches: the robot without its bumpers, the piece and the field."""
    top: float
    front: float                                    # past the frame's front, less than 0 inside
    back: float
    bodies: dict[str, tuple[list, list]]            # the robot's: the least and most x, y, z
    piece: dict                                     # `model.faces` of the game piece


def measure(robot) -> tuple[dict[str, Seen], dict[str, float]]:
    """Every position, and the values of what the field file asks for (`ASK`: a length per name)."""
    d, field = robot.dims, robot.field
    asked = [("parameters.add", {"name": f"ask_{n}", "expression": f"({e}) / (1 in)", "unit": ""})
             for n, e in field.ask(robot.spots).items()]
    per = [("occurrence.properties", {"occurrence": f"{p}:1"}) for p in robot.parts]
    own = list(robot.parts).index(field.PIECE_PART)
    got = run([*asked, ("parameters.list", {"filter": "user"}),
               *(c for s in robot.spots for c in [side_view._turn(s), *per, ("model.faces", {"body": robot.piece})])],
              robot.path)
    at = inches(got[len(asked)])
    rows = [got[len(asked) + 1 + i * (len(per) + 2):][:len(per) + 2] for i in range(len(robot.spots))]
    seen = {}
    for s, (_, *parts, faces) in zip(robot.spots, rows, strict=True):
        bodies = {b["name"]: ([v / MM for v in b["bbox"]["min"]], [v / MM for v in b["bbox"]["max"]])
                  for part in parts for b in part["bodies"]}
        held = {b["name"] for b in parts[own]["bodies"]}
        reach = [b for n, b in bodies.items() if not n.startswith("Bumper")]
        seen[s] = Seen(max(b[1][2] for b in reach), max(b[1][0] for b in reach) - d["frame_front"],
                       -d["frame_front"] - min(b[0][0] for b in reach),
                       {n: b for n, b in bodies.items() if n not in held}, faces)
    return seen, {n: at[f"ask_{n}"] for n in field.ask(robot.spots)}


def facts(robot) -> dict[str, str]:
    """What the drawing says: the frame, then in the field file's words."""
    d = robot.dims
    long, wide = 2 * d["frame_front"], 2 * d.get("frame_side", d["frame_front"])     # square, in older designs
    seen, at = measure(robot)
    # what isn't meant to be near the carpet: not the wheels, nor a game piece picked up off it
    low = {n: b[0][2] for v in seen.values() for n, b in v.bodies.items() if not n.startswith(("Wheel", "Bumper"))}
    least = min((min(v.bodies[n][0][2] for v in seen.values()), n) for n in low)
    return {"Frame, front to back x side to side": f"{long:g} x {wide:g} in",
            "Frame perimeter (limit 120 in)": f"{2 * (long + wide):g} in",
            "Lowest part off the carpet, but for the wheels": f"{least[0]:.2f} in, {least[1].lower()}",
            **robot.field.facts(robot, seen, at)}


def page(robots: list, found: list[list], out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    shots, films, known = ([f(r, out) for r in robots] for f in (pictures, animations, lambda r, _: facts(r)))
    names = [r.module.TITLE for r in robots]
    field, piece = robots[0].field, robots[0].piece.lower()
    esc = html.escape
    # every position any of them has, in order
    spots = list(dict.fromkeys(s for r in robots for s in r.spots[1:]))
    load = robots[0].spots[0]

    def table(head: list[str], rows: list[list[str]]) -> str:
        cells = "".join("<tr>" + f"<th>{r[0]}</th>" + "".join(f"<td>{c}</td>" for c in r[1:]) + "</tr>" for r in rows)
        return "<div class=wide><table><tr>" + "".join(f"<th>{h}</th>" for h in head) + f"</tr>{cells}</table></div>"

    def pair(files: list[str | None], what: str) -> str:
        each = (f"<figure><img src='{f}' alt='{esc(n)}, {what}'><figcaption>{esc(n)}</figcaption></figure>" if f else
                f"<figure class=none>Not a position of this robot<figcaption>{esc(n)}</figcaption></figure>"
                for f, n in zip(files, names, strict=True))
        return f"<div class=pair style='--n:{len(names)}'>{''.join(each)}</div>"

    def told(f) -> str:
        if f is None:
            return "not a move of this robot"
        if f.clear:
            return f"clear; smallest gap {esc(str(f.gap))}"
        return "<b>hits</b>: " + "; ".join(
            f"{esc(h.a.lower())} and {esc(h.b.lower())}, {h.start:.0%} to {h.end:.0%} of the way" for h in f.hits)

    body = [f"<h1>{', next to '.join(n if not i else n[0].lower() + n[1:] for i, n in enumerate(names))}</h1>",
            f"<p>{esc(field.SAME)} The animations show the path, not the real speed.</p>"]
    for s in spots:
        body += [f"<h2>{esc(field.title(s))}</h2>", pair([f.get(s) for f in films], f"animation to {s}")]
    head = ["", *map(esc, names)]
    numbers = [[esc(k), *(esc(f.get(k, "")) for f in known)] for k in dict.fromkeys(k for f in known for k in f)]
    by_name = [{f.name: f for f in fs} for fs in found]
    checked = [[esc(m), *(told(fs.get(m)) for fs in by_name)] for m in dict.fromkeys(m for fs in by_name for m in fs)]
    body += ["<h2>The numbers</h2>", table(head, numbers), "<h2>The moves</h2><p>Each move was checked all the way, "
             f"with the {piece}. The way back is the same path.</p>", table(head, checked)]
    left = [{pair: why for f in fs for pair, why in f.left_out.items()} for fs in found]
    body += ["<details><summary>Contacts left out, and why</summary>"]
    for n, pairs in zip(names, left, strict=True):
        items = "".join(f"<li>{esc(pair)}: {esc(why)}</li>" for pair, why in pairs.items())
        body += [f"<h3>{esc(n)}</h3><ul>{items}</ul>"]
    body += ["</details>"]
    if any(todo := [getattr(r.module, "PROTOTYPE", []) for r in robots]):
        body += ["<h2>What to prototype</h2>"
                 "<p>What the drawing can't settle: build a rough copy of each and try it.</p>"]
        for n, tests in zip(names, todo, strict=True):
            rows = [[f"{i}. {esc(what)}", esc(asks)] for i, (what, asks) in enumerate(tests, 1)]
            body += [f"<h3>{esc(n)}</h3>", table(["Build", "What the test should answer"], rows)]
    body += ["<h2>Not checked</h2><ul>", *(f"<li>{esc(x)}</li>" for x in field.UNCHECKED),
             "</ul><h2>Each position</h2>"]
    for s in [load, *spots]:
        for v in field.view(s):
            body += [f"<h3>{esc(field.title(s))}, {v}</h3>", pair([shot.get((s, v)) for shot in shots], f"{s} {v}")]
    file = out / "compare.html"
    head = f"<meta charset=utf-8><meta name=viewport content='width=device-width'><style>{STYLE}</style>"
    file.write_text(f"<!DOCTYPE html><html lang=en>{head}<title>Robots compared</title>"
                    f"<main>{''.join(body)}</main></html>",
                    encoding="utf-8")
    return file


STYLE = """body{font:16px/1.5 system-ui,sans-serif;margin:0;color:#1f2937;background:#fff}
.none{color:#6b7280;text-align:center;padding-top:40%}
main{max-width:1100px;margin:auto;padding:24px 16px}h1{font-size:26px;line-height:1.2}h2{margin-top:36px}
.pair{display:grid;grid-template-columns:repeat(var(--n),1fr);gap:12px}figure{margin:0}img{width:100%;height:auto;display:block}
figcaption{text-align:center;font-weight:600;padding:6px 0}.wide{overflow-x:auto}table{border-collapse:collapse}
th,td{text-align:left;vertical-align:top;padding:8px 10px;border-bottom:1px solid #d1d5db}th{font-weight:600}"""
