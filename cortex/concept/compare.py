"""Rough robots of one game side by side: the same views, positions and animations of each, and plain geometry facts
(roadmap S3). The game's field file (side_view.py) has the views and says which facts matter. Without those, as for a
mechanism drawn without its field, the camera fits the robots and the facts are how high and how far out they get. A
robot may hold one game piece, several or none.

    uv run python -m cortex.concept.moves compare FILE.sc FILE.sc [--out FOLDER]

Writes `compare.html` and its pictures. It gives no winner and no score, and no times: the animations show the path.
"""
import html
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from cortex.concept import goals, launch, pack, side_view
from cortex.concept.sc_design import MM, inches, joint_key, run

SIZE = (420, 520)
LEGS = {"in": 12, "up": 20, "out": 12, "rest": 4}      # frames: the same for every robot, so they play in step
UNCHECKED = ["How a game piece behaves: grip, squeeze and flight.",
             "Speed, motors, weight and tipping.",
             "Motors, gears, bearings, wiring and electronics: they aren't drawn.",
             "Driving, and the rest of the field."]
BARE = [("browser.visibility", {"folder": f, "visible": False}) for f in ("sketches", "construction", "joints")]


def pictures(robot, out: Path, views, tag: str) -> dict[tuple[str, str], str]:
    """(spot, view): the picture's file name. `views`: a spot's cameras, by name; `tag`: this
    robot's own, for its files' names."""
    def shot(job: tuple[str, str]) -> tuple[tuple[str, str], str]:
        spot, view = job
        camera = views(spot)[view]
        name = f"{tag}_{spot}_{view}.png"
        script = [{"command": c, "params": p} for c, p in [*BARE, side_view._turn(spot)]]
        todo = out / f"{name}.json"
        launch.script(launch.solidcraft(), "snapshot", script, todo, "--in", str(robot.path), "--out", str(out / name),
                   "--camera", json.dumps(camera), "--width", str(SIZE[0]), "--height", str(SIZE[1]), "--no-axes",
                   "--no-grid")
        todo.unlink()
        return job, name

    with ThreadPoolExecutor(2) as pool:
        return dict(pool.map(shot, [(s, v) for s in robot.spots for v in views(s)]))


def _films(robot) -> dict[str, list[str]]:
    """Each animation's moves. Per target the piece coming in, the way there and the piece going out, or what the robot
    file says instead (`film`: the moves' names, "-" before one that runs backwards). If it has no such moves, one
    animation for each move it has."""
    load, *targets = robot.spots
    if hasattr(robot.module, "film"):
        return {s: robot.module.film(s) for s in targets}
    known = {m.name for m in robot.moves}
    ins, outs = ([f"{p.lower()} {way}" for p in robot.pieces] for way in ("in", "out at"))
    made = {s: [*(n for n in ins if n in known), f"{load} to {s}", *(f"{n} {s}" for n in outs if f"{n} {s}" in known)]
            for s in targets}
    if all(n in known for names in made.values() for n in names):
        return made
    return {m.name: [m.name] for m in robot.moves}


def animations(robot, out: Path, views, tag: str) -> dict[str, str]:
    """A GIF for each of `_films`."""
    load, known, made_of = robot.spots[0], {m.name: m for m in robot.moves}, _films(robot)
    ins = {f"{p.lower()} in" for p in robot.pieces}
    stations = any(robot.fields[s] != robot.fields[load] for s in robot.spots)

    def film(spot: str) -> tuple[str, str]:
        stops, places, step = [], [], 0
        for name in made_of[spot]:
            move = known[name.removeprefix("-")]
            points = move.points[::-1] if name.startswith("-") else move.points
            frames = LEGS["in" if name in ins else "out" if " out at " in name else "up"]
            stops += [(step, points[0])] if not stops else []
            stops += [(step + frames * i / (len(points) - 1), p) for i, p in enumerate(points[1:], 1)]
            places.append({"step": step, "config": move.place or load})
            step += frames
        stops.append((step + LEGS["rest"], stops[-1][1]))
        keys = [{**joint_key(j), "points": [[t, p[j]] for t, p in stops]} for j in stops[0][1]]
        # the part of the field that stands there changes on the way
        study = {"name": "film", "steps": step + LEGS["rest"], "keys": keys}
        study |= {"configs": places} if stations else {}
        name = f"{tag}_{spot.replace(' ', '_')}.gif"
        run([*BARE, ("motion.study", study),
             ("motion.export_animation", {"study": "film", "path": str(out / name), "width": SIZE[0], "height": SIZE[1],
                                          "camera": views(spot)["corner"], "fps": 12, "grid": False,
                                          "axes": False})],
            robot.path)
        return spot, name

    with ThreadPoolExecutor(2) as pool:
        return dict(pool.map(film, made_of))


@dataclass(frozen=True)
class Seen:
    """One position, measured off the solids, inches: the robot without its bumpers, the pieces and the field."""
    top: float
    front: float                                    # past the frame's front, less than 0 inside
    back: float
    bodies: dict[str, tuple[list, list]]            # the robot's: the least and most x, y, z
    pieces: dict[str, dict]                         # `model.faces` of each game piece
    held: dict[str, tuple[list, list]] = field(default_factory=dict)    # their least and most x, y, z, for the camera

    @property
    def piece(self) -> dict:
        """The first of them, for the field files: they know one."""
        return next(iter(self.pieces.values()))


def measure(robot) -> tuple[dict[str, Seen], dict[str, float]]:
    """Every position, and the values of what the field file asks for (`ASK`: a length per name)."""
    d, ask = robot.dims, getattr(robot.field, "ask", lambda spots: {})(robot.spots)
    asked = [("parameters.add", {"name": f"ask_{n}", "expression": f"({e}) / (1 in)", "unit": ""})
             for n, e in ask.items()]
    per = [("occurrence.properties", {"occurrence": f"{p}:1"}) for p in robot.parts]
    holds = [n for n, part in enumerate(robot.parts) if part in robot.pieces.values()]
    look = [("model.faces", {"body": b}) for b in robot.pieces]
    got = run([*asked, ("parameters.list", {"filter": "user"}),
               *(c for s in robot.spots for c in [side_view._turn(s), *per, *look])],
              robot.path)
    at = inches(got[len(asked)])
    size = 1 + len(per) + len(look)
    rows = [got[len(asked) + 1 + i * size:][:size] for i in range(len(robot.spots))]
    seen = {}
    for s, (_, *rest) in zip(robot.spots, rows, strict=True):
        parts, faces = rest[:len(per)], rest[len(per):]
        bodies = {b["name"]: ([v / MM for v in b["bbox"]["min"]], [v / MM for v in b["bbox"]["max"]])
                  for part in parts for b in part["bodies"]}
        held = {b["name"] for n in holds for b in parts[n]["bodies"]}
        reach = [b for n, b in bodies.items() if not n.startswith("Bumper") and n not in held]
        seen[s] = Seen(max(b[1][2] for b in reach), max(b[1][0] for b in reach) - d["frame_front"],
                       -d["frame_front"] - min(b[0][0] for b in reach),
                       {n: b for n, b in bodies.items() if n not in held},
                       dict(zip(robot.pieces, faces, strict=True)), {n: bodies[n] for n in held})
    return seen, {n: at[f"ask_{n}"] for n in ask}


def facts(robot, seen: dict[str, Seen], at: dict[str, float]) -> dict[str, str]:
    """What the drawing says: the frame, then in the field file's words."""
    d = robot.dims
    long, wide = 2 * d["frame_front"], 2 * d.get("frame_side", d["frame_front"])     # square, in older designs
    # what isn't meant to be near the carpet: not the wheels, nor a game piece picked up off it
    low = {n: b[0][2] for v in seen.values() for n, b in v.bodies.items() if not n.startswith(("Wheel", "Bumper"))}
    least = min((min(v.bodies[n][0][2] for v in seen.values()), n) for n in low)
    return {"Frame, front to back x side to side": f"{long:g} x {wide:g} in",
            "Frame perimeter (limit 120 in)": f"{2 * (long + wide):g} in",
            "Lowest part off the carpet, but for the wheels": f"{least[0]:.2f} in, {least[1].lower()}",
            **getattr(robot.field, "facts", _facts)(robot, seen, at)}


def _facts(robot, seen: dict[str, Seen], at: dict[str, float]) -> dict[str, str]:
    """For a field file that has none of its own."""
    tall, out = max(seen, key=lambda s: seen[s].top), max(seen, key=lambda s: max(seen[s].front, seen[s].back))
    return {"Highest point in any position": f"{seen[tall].top:.1f} in, {tall}",
            "Furthest past the frame in any position": f"{max(0, seen[out].front, seen[out].back):.1f} in, {out}"}


def _views(robots: list, seen: list[dict[str, Seen]]):
    """A spot's cameras, the same for every robot: the field file's, else around everything there is; mm and radians."""
    if hasattr(robots[0].field, "view"):
        return robots[0].field.view
    boxes = [b for one in seen for s in one.values() for b in (*s.bodies.values(), *s.held.values())]
    (x0, z0), (x1, z1) = ([f(b[k][i] for b in boxes) for i in (0, 2)] for f, k in ((min, 0), (max, 1)))
    high = 1.25 * max(z1 - z0, (x1 - x0) * SIZE[1] / SIZE[0]) * MM
    at = [(x0 + x1) / 2 * MM, 0, (z0 + z1) / 2 * MM]
    cameras = {"side": {"target": at, "yaw": 0, "pitch": 0, "distance": high / 0.2513, "fov": 0.25},
               "corner": {"target": at, "yaw": -0.7, "pitch": 0.35, "distance": high / 0.4267, "fov": 0.42}}
    return lambda spot: cameras


def _goals(robot, seen: dict[str, Seen]) -> dict[str, str]:
    """The goals of the idea this design was made from: the one of this robot file with the most sizes the same."""
    same = []
    for game in pack.game_ids():
        for path in goals.ideas(game):
            if side_view.yaml_file(path)["robot"] == robot.name:
                try:
                    plan, idea = goals.read(path, game)
                    sizes = goals.worked_out(idea)
                except (KeyError, NameError, SyntaxError, ValueError):      # `validate` says what is wrong with it
                    continue
                same.append((sum(abs(robot.dims.get(n, 1e9) - v) < 0.001 for n, v in sizes.items()), path, plan))
    if not same or [s[0] for s in same].count(max(s[0] for s in same)) > 1:
        return {}
    plan, out = max(same, key=lambda s: s[0])[2], {}
    for g in plan.goals:
        spots = [seen[s] for s in g.at or seen if s in seen]
        value = goals.formula(g.value, robot.dims) if g.value else {
            "top": lambda s=spots: max(v.top for v in s), "out": lambda s=spots: max(max(v.front, v.back) for v in s)
        }.get(g.measure, lambda: None)()
        out[f"Goal: {g.what} (good: {g.good} or {g.want})"] = "not measured here" if value is None else (
            f"{value:.1f} {g.unit}, {'met' if g.left(value, robot.dims) >= 0 else 'not met'}"
            + (" (its positions only)" if g.measure and not g.at else ""))
    return out


def page(robots: list, found: list[list], out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    seen, asked = zip(*map(measure, robots), strict=True)
    views, known = _views(robots, seen), [facts(r, s, a) | _goals(r, s) for r, s, a in zip(robots, seen, asked,
                                                                                         strict=True)]
    shots, films = ([f(r, out, views, f"{i}_{r.name}") for i, r in enumerate(robots, 1)]
                    for f in (pictures, animations))
    names, field = [r.module.TITLE for r in robots], robots[0].field
    if len(set(names)) < len(names):                    # one robot at different sizes
        names = [f"{n} ({r.path.stem})" for n, r in zip(names, robots, strict=True)]
    title = getattr(field, "title", str.capitalize)
    pieces = " and ".join(dict.fromkeys(p.lower() for r in robots for p in r.pieces))
    esc = html.escape
    # every position any of them has, in order
    spots, played = (list(dict.fromkeys(s for r in some for s in r)) for some in ([r.spots[1:] for r in robots], films))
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
            f"<p>{esc(getattr(field, 'SAME', ''))} The animations show the path, not the real speed.</p>"]
    for s in played:
        body += [f"<h2>{esc(title(s))}</h2>", pair([f.get(s) for f in films], f"animation to {s}")]
    head = ["", *map(esc, names)]
    numbers = [[esc(k), *(esc(f.get(k, "")) for f in known)] for k in dict.fromkeys(k for f in known for k in f)]
    by_name = [{f.name: f for f in fs} for fs in found]
    checked = [[esc(m), *(told(fs.get(m)) for fs in by_name)] for m in dict.fromkeys(m for fs in by_name for m in fs)]
    body += ["<h2>The numbers</h2>", table(head, numbers), "<h2>The moves</h2><p>Each move was checked all the way, "
             + (f"with the {pieces}" if pieces else "without a game piece")
             + ". The way back is the same path.</p>", table(head, checked)]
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
    body += ["<h2>Not checked</h2><ul>", *(f"<li>{esc(x)}</li>" for x in getattr(field, "UNCHECKED", UNCHECKED)),
             "</ul><h2>Each position</h2>"]
    for s in [load, *spots]:
        for v in views(s):
            body += [f"<h3>{esc(title(s))}, {v}</h3>", pair([shot.get((s, v)) for shot in shots], f"{s} {v}")]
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
