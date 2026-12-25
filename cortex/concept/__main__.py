"""uv run python -m cortex.concept games | brief [--game ID] | validate [--game ID | --all] [--quotes]
| fetch [--game ID] | field [--game ID | --all] [--force]
| mark [--game ID] NAME --use target|pickup|place --kind opening|peg|point --piece P --seed X,Y,Z --entry X,Y,Z
| fly [--game ID] [--target NAME] [--file .cache/cx/latest.txt] [--watch] [--no-reach]
| capability [--game ID] CX_FILE[=LABEL]...
| drawn [--game ID] CX_FILE=CONCEPT_FS...
| verdict [--game ID] --brief BRIEF.md [--file .cache/cx/latest.txt]
| search [--game ID] [--targets L,...] [--families S-P,P-S-P,...] [--approach DEG] [--tilts DEG,...]
  [--top N] [--profiles FILE | --record FILE] [--json] [--draft]
| draft [--file .cache/cx/latest.txt]

`fly` reads the CX lines the concept FeatureScript printed (posted by cx.watch() to tools/fs_serve.py) and prints one
line each: every lane as it stands, the FeatureScript's own flight against this one, and where else it scores from (the
reach search), each a gravity arc (geometry: no air, no scatter); `capability` prints what each concept can do, a column
per target and pickup the pack names, front and back, with no ranking; `drawn` writes into each concept's FeatureScript
the targets and pickups its poses reach (robot frame) and the pieces' colours, which its Part Studio draws see-through;
`search` sweeps chains of pivots and slides (an arm, an elevator with an arm, a pivot with a telescope and a wrist...)
in the robot's side plane against the pack's targets, rules and the field, and prints the best ones as the concept keys
a concept file sets (run it before building a concept); with `--draft` each shape's best is also modelled on this
computer and its moves checked link against link, before Onshape; `draft` does that for a concept's CX lines.
Needs: uv sync --extra concept."""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from cortex import paths
from cortex.concept import pack, quotes

LATEST = paths.WORK / ".cache" / "cx" / "latest.txt"
CODES = ("MISS", "BLOCKED", "RIM", "CLEAN")
IN = 0.0254


def _field(args) -> int:
    from cortex.concept import field  # slow imports (CAD kernel, mesh queries): only for these commands
    for game in pack.game_ids() if args.all else [pack.choose(args.game)]:
        try:
            info = field.mesh.build(game, force=args.force)
        except FileNotFoundError as e:
            print(f"{game}: no field ({e})")
            continue
        mesh, dropped = field.load(game)
        print(f"{game}: {info['step']} -> {info['triangles']:,} triangles, {info['solids']:,} solids, "
              + ("cached" if info["cached"] else f"{info['seconds']} s"))
        print(f"{game}: staged pieces dropped: " + (", ".join(f"{len(v)} {k}" for k, v in dropped.items()) or "none"))
        marks = field.markers.load(game)
        lines = field.markers.check(mesh, marks, field.radii(game), field.markers.cited(game, marks))
        for _, line in lines:
            print(f"{game}: {line}")
        print(f"{game}: {len(marks)} markers, {sum(not ok for ok, _ in lines)} warnings")
    return 0


def _mark(args) -> int:
    """Measure one marker on the field mesh from a rough point and direction (metres, field frame) and save it."""
    from cortex.concept import field
    game = pack.choose(args.game)
    mesh, _ = field.load(game)
    vec = [float(v) for v in args.seed.split(",")], [float(v) for v in args.entry.split(",")]
    entry, notes = field.markers.measure(mesh, args.kind, *vec, note=args.note)
    head = {"use": args.use, "kind": args.kind, "piece": args.piece} | ({"align": args.align} if args.align else {})
    path = field.markers.save(game, {args.name: head | entry})
    print(f"{game}: {args.name} {args.kind} at {entry['value']['position']} -> {path}")
    for n in notes:
        print(f"{game}: {args.name}: {n}")
    print(f"check it: python -m cortex.concept field --game {game}")
    return 0


def assess(concept, field, marks: dict, name: str, game: str, cap: float | None = None) -> dict:
    """The reach search at one target: {found, firm (it scores), line, top (the best release)}. `cap`: the fastest
    exit speed a shooter may plan (m/s, air margin in), default the pack's (reach.speed_cap)."""
    from cortex.concept.flight import reach
    cap = reach.speed_cap(game) if cap is None else cap
    found = reach.search(concept, field, marks[name], game, top=reach.arc_top(cap))
    firm, line, top = reach.describe(found, name)
    if cap is not None:
        line += f" (planned exit speeds up to {cap / 0.3048:.0f} ft/s)"
    return {"found": found, "firm": firm, "line": line, "top": top}


def judge(text: str, game: str, target: str | None, field, reach_too: bool = True) -> list[str]:
    """The lines `fly` prints for one set of CX lines."""
    from cortex.concept import cx
    from cortex.concept.field import markers
    from cortex.concept.flight import reach
    from cortex.concept.flight.fly import CLEAN, WHY, fly, piece
    try:
        concept = cx.parse(text)
    except ValueError as e:
        return [f"no concept: {e}"]
    marks = markers.load(game)
    targets = [n for n, m in marks.items() if m["use"] == "target"]
    name = target or targets[0]
    mark = marks[name]
    pc = piece(game, mark["piece"])
    # the FeatureScript's own drawn arcs, by (setting, lane); "CX arch ..." lines are not arcs
    arcs = {(f.get("setting", "nominal"), int(f["lane"])): f
            for f in (dict(re.findall(r"(\w+):(\S+)", ln)) for ln in concept.lines if ln.startswith("CX arc "))}
    drawn = {s for s, _ in arcs}
    out = []
    for ex in concept.settings.values():
        if ex.speed is None:
            continue
        ex = reach.held(ex, pc)
        S = np.full(len(ex.p), ex.speed)
        ax = ex.d if ex.a is None else ex.a
        free = fly(None, pc, ex.p, S[:, None] * ex.d, ax, mark)
        real = fly(field, pc, ex.p, S[:, None] * ex.d, ax, mark)
        many = len(concept.settings) > 1
        tag = f"{ex.setting} " if many else ""
        # with many settings, every lane only for the one the FeatureScript drew (the pose's); one line for the rest
        if not many or ex.setting in drawn or (not drawn and ex.setting == "nominal"):
            for i, lane in enumerate(ex.lanes):
                line = f"{tag}lane {lane}: {CODES[real['code'][i]]}"
                line += f" ({WHY[real['why'][i]]})" if real["why"][i] else ""
                line += f" at {name}, {ex.speed:.2f} m/s as it stands"
                arc = arcs.get((ex.setting, lane)) or (None if many else arcs.get(("nominal", lane)))
                if arc:
                    diff = abs(float(arc["closest_m"]) - free["closest"][i]) / IN
                    line += (f"; FeatureScript's flight {'agrees' if diff < 0.5 else 'DISAGREES'} "
                             f"({diff:.2f} in apart)")
                out.append(line)
        clean = bool((real["code"] == CLEAN).all())
        out.append(f"{tag}all {len(ex.lanes)} lanes: {'go in' if clean else 'do not go in'} as it stands "
                   "(gravity arc, no air)")
    if reach_too:
        out.append(assess(concept, field, marks, name, game)["line"])
    return out


def mismatch(text: str, game: str) -> str | None:
    """Why these CX lines are not this game's (their rule limits differ from the pack's), else None. Only an
    elevator or arm concept prints a 'CX limits' line; lines with no 'CX concept' line at all are refused."""
    from cortex.concept.search import rules
    if not re.search(r"^CX concept ", text, re.M):
        return "no 'CX concept' line (not a concept's lines?)"
    m = re.search(r"^CX limits .*$", text, re.M)
    if not m:
        return None
    got = dict(re.findall(r"(\w+):(\S+)", m.group(0)))
    r = rules(game)
    for key, want in (("start_height_max_in", r.start), ("extension_max_in", r.ext)):
        if key in got and got[key] != "none" and abs(float(got[key]) - want) > 0.5:
            return f"its {key} is {got[key]}, {game}'s is {want:g}"
    return None


def _header(path: Path, text: str) -> str:
    """Which concept and how old: '<file>: <concept name>, written 3 min ago'."""
    name = re.search(r"^CX concept .*?name:(.*)$", text, re.M)
    age = (time.time() - path.stat().st_mtime) / 60
    when = f"{age:.0f} min" if age < 120 else f"{age / 60:.0f} h" if age < 72 * 60 else f"{age / 1440:.0f} days"
    return f"{path}: {name.group(1).strip() if name else '(no concept name)'}, written {when} ago"


def _fly(args) -> int:
    from cortex.concept import field
    game = pack.choose(args.game)
    t0 = time.perf_counter()
    mesh, _ = field.load(game)
    print(f"{game}: field loaded in {time.perf_counter() - t0:.1f} s", flush=True)
    seen = None
    while True:
        stamp = args.file.stat().st_mtime if args.file.exists() else None
        if stamp is not None and stamp != seen:
            seen = stamp
            t1 = time.perf_counter()
            text = args.file.read_text(encoding="utf-8")
            print(_header(args.file, text), flush=True)
            why = mismatch(text, game)
            if why:
                print(f"not {game}'s lines: {why}. Build the concept (cx.run posts its lines) or pass --file.")
                if not args.watch:
                    return 1
            else:
                lines = judge(text, game, args.target, mesh, not getattr(args, "no_reach", False))
                print(f"--- {time.strftime('%H:%M:%S')} ({time.perf_counter() - t1:.1f} s)\n" + "\n".join(lines),
                      flush=True)
        if not args.watch:
            if seen is None:
                print(f"no {args.file}")
                return 1
            return 0
        time.sleep(0.5)


def _verdict(args) -> int:
    from cortex.concept import field, verdict
    game = pack.choose(args.game)
    want = verdict.goals(Path(args.brief).read_text(encoding="utf-8"))
    if not want:
        print(f"{args.brief}: no '## Goals' section with a goal in it (docs/brief_template.md)")
        return 1
    if not args.file.exists():
        print(f"no {args.file}: build the concept first (cx.run posts its lines)")
        return 1
    text = args.file.read_text(encoding="utf-8")
    print(_header(args.file, text))
    why = mismatch(text, game)
    if why:
        print(f"not {game}'s lines: {why}. Build the concept or pass --file.")
        return 1
    lines = verdict.judge(text, game, want, field.load(game)[0])
    for ln in lines:
        print(ln)
    print(verdict.summary(lines, verdict.facts(text)["warnings"]))
    return 0 if all(ln.state in (verdict.MET, verdict.UNCHECKED) for ln in lines) else 1


def _shooter(args) -> int:
    import time

    from cortex.concept import capability, field, shot
    from cortex.concept import search as rig_search
    from cortex.concept.field import markers
    game = pack.choose(args.game)
    marks = markers.load(game)
    cols = {c["label"]: c for c in capability.columns(marks) if c["use"] == "target"}
    name = args.target or next(iter(cols), None)
    if name in cols:
        name = cols[name]["marker"]
    if name not in marks or marks[name]["use"] != "target":
        print(f"no target '{args.target}' (have: {', '.join(cols)})")
        return 1
    from cortex.concept.flight import reach
    cap = args.speed_max * 0.3048 if args.speed_max else reach.speed_cap(game)
    r = rig_search.rules(game)
    height = args.height if args.height is not None else (r.height or r.start)
    print(f"shooter search: {name} ({marks[name]['piece']}), roof {height:g} in, axle {args.axle_x:g} in from centre, "
          f"{args.wheel:g} in wheel, {args.lanes} lane{'s' * (args.lanes > 1)} (the outer ones flown); "
          + "gravity arcs, no air (geometry); "
          + f"planned exit speed up to {cap / 0.3048:.0f} ft/s"
          + ("" if args.speed_max or reach.has_cap(game) else " (no exit_speed_max in the pack: the default)"))
    t0 = time.time()
    hoods = None
    if args.hood_range:
        lo, hi = (float(v) for v in args.hood_range.split(","))
        hoods = list(np.arange(lo, hi + 1e-9, shot.HOOD_STEP_DEG))
    cells = shot.sweep(game, field.load(game)[0], marks[name], args.axle_x, args.wheel, height, lanes=args.lanes,
                       hoods=hoods, top=reach.arc_top(cap), kind=args.kind, reach_in=args.reach,
                       progress=lambda z, n, w: print(f"  axle {z:.1f} in: {n} hood angles fit, widest window "
                                                      f"{w * 0.25 / 0.3048:.1f} ft/s ({time.time() - t0:.0f} s)",
                                                      flush=True))
    ft = 0.25 / 0.3048
    from cortex.concept.flight.fly import piece as piece_of
    pc = piece_of(game, marks[name]["piece"])
    thick = round(shot.thick_in(pc), 3) if pc.shape == "torus" else None
    best = shot.fixed(cells, args.top)
    if not best:
        near = max(cells, key=lambda c: c.clean, default=None)
        print("none goes in" + (f"; most clean releases: axle {near.axle_z:.1f} in, hood {near.deg:g} deg "
                                        f"({near.clean})" if near and near.clean else ""))
        return 1
    print(f"fixed hood (one angle): of those going in from at least {shot.COVER_SHARE:.0%} of the most distances, "
          "the flattest first (apex: its highest scoring arc's top), then most distances (speed run: how much of "
          "the opening is spare):")
    for k, c in enumerate(best, 1):
        dists = sorted(c.goes_in)
        print(f"  {k}. axle {c.axle_z:.1f} in, hood {c.deg:g} deg: goes in from {dists[0]:.0f} to {dists[-1]:.0f} "
              f"in ({len(dists)} distances); speed run {c.window * ft:.1f} ft/s at {c.best[0]:.0f} in, "
              f"{c.best[1] / 0.3048:.1f} ft/s, apex {shot.apex_in(c) / 12:.1f} ft")
    adj = shot.adjustable(cells, args.span, args.top)
    print(f"adjustable hood (a range up to {args.span:g} deg), most distances first:")
    for k, a in enumerate(adj, 1):
        ds = sorted(a["distances"])
        worst = min(v[0] for v in a["distances"].values())
        print(f"  {k}. axle {a['axle_z']:.1f} in, hood {a['lo']:g} to {a['hi']:g} deg: goes in from {ds[0]:.0f} to "
              f"{ds[-1]:.0f} in ({len(ds)} distances), narrowest speed run {worst * ft:.1f} ft/s")
    c = best[0]
    print("concept keys, over cxConceptDefaults(), for the best fixed hood:")
    for line in shot.keys(c, args.wheel, args.axle_x, kind=args.kind, reach_in=args.reach, thick=thick):
        print("  " + line)
    rng = next((a for a in adj if a["axle_z"] == c.axle_z), None)
    if rng:
        print(f"or an adjustable hood at the same axle ({rng['lo']:g} to {rng['hi']:g} deg):")
        for line in shot.keys(c, args.wheel, args.axle_x, rng, kind=args.kind, reach_in=args.reach, thick=thick):
            print("  " + line)
    return 0


def _search(args) -> int:
    from cortex.concept import search
    from cortex.concept.field import markers
    game = pack.choose(args.game)
    marks = markers.load(game)
    picks = [t for t in (args.targets or "").split(",") if t]
    gs = search.goals(game, marks, picks, bearing=args.approach)
    if args.profiles:
        saved = search.recorded(args.profiles)
        missing = [g.name for g in gs if g.name not in saved]
        if missing:
            print(f"{args.profiles} has no slice for {', '.join(missing)}")
            return 1
        profiles = {g.name: saved[g.name][0] for g in gs}
        for g in gs:
            g.bearing = np.array(saved[g.name][1])
    else:
        from cortex.concept import field
        mesh = field.load(game)[0]
        frame = search.team_frame()
        profiles = {g.name: search.profile(mesh, g, frame) for g in gs}
        if args.record:
            search.record(args.record, profiles, gs)
            print(f"slices written to {args.record}")
    fams = [f for f in (args.families or "").split(",") if f] or None
    bad = []
    for f in fams or []:
        try:
            search.shape_of(f)
        except ValueError:
            bad.append(f)
    if bad:
        print(f"no chain {', '.join(bad)} (have: {', '.join(search.SHAPES)}; aliases {', '.join(search.ALIASES)})")
        return 1
    try:
        tilts = tuple(float(t) for t in args.tilts.split(",") if t.strip()) if args.tilts else search.TILTS
    except ValueError:
        print(f"--tilts takes degrees, comma separated (got {args.tilts!r})")
        return 1
    outcomes, frame, rl = search.search(game, gs, profiles, fams, top=args.top, tilts=tilts or (0.0,))
    drafts = {}
    if args.draft:
        from cortex.concept import draft
        drafts = {r.family: _drafted(draft.from_result(r, frame, rl), f"{k}_{r.family}")
                  for k, r in enumerate(search.ranked(outcomes), 1)}
    if args.json:
        data = json.loads(search.as_json(outcomes, frame, rl))
        for shape in data:
            if shape["family"] in drafts:
                shape["draft"] = drafts[shape["family"]]
        print(json.dumps(data, indent=1))
    else:
        print("\n".join(search.lines(outcomes, gs, frame, rl)))
        for k, (family, found) in enumerate(drafts.items(), 1):
            print("\n".join([f"{k}. {family} ({search.describe(family)}), drafted from its keys:", *found]))
    return 0 if any(o.results for o in outcomes) else 1


def _drafted(rig, name: str) -> list[str]:
    """A rig's moves checked, and its model and pictures where SolidCraft is installed."""
    from cortex.concept import draft, launch
    out = draft.lines(rig)
    cli = launch.solidcraft()
    if cli is None:
        return [*out, "  no pictures: SolidCraft is not installed (the checks above don't need it)"]
    folder = paths.WORK / ".cache" / "draft"
    try:
        shots = draft.pictures(rig, folder, name, cli)
        model = draft.save(rig, folder, name, cli)
    except (RuntimeError, ValueError, OSError, subprocess.TimeoutExpired) as e:
        return [*out, f"  no pictures: {e}"]
    return [*out, f"  model {model}, pictures {', '.join(p.name for p in shots)}"]


def _draft(args) -> int:
    from cortex.concept import rig
    r = rig.parse([ln.strip() for ln in args.file.read_text(encoding="utf-8").splitlines()])
    if r is None:
        print(f"{args.file}: no CX joint lines, so nothing moves and there is nothing to check (a fixed shooter)")
        return 1
    print(f"{args.file.name}, its moves checked again from its joints and boxes:")
    print("\n".join(_drafted(r, args.file.stem.removesuffix("_cx"))))
    return 0


# options whose value may start with a minus (argparse reads "-15,0" as an option and stops): glued to them
NEGATIVE_OK = ("--tilts", "--approach", "--axle-x", "--hood-range")


def _glued(argv: list[str]) -> list[str]:
    """`--tilts -15,0` as `--tilts=-15,0`: argparse takes a value starting with '-' for an option unless it is
    glued on (C1R: the docs' leans were all positive, so nobody had hit it)."""
    out, i = [], 0
    while i < len(argv):
        if argv[i] in NEGATIVE_OK and i + 1 < len(argv) and argv[i + 1].startswith("-") and argv[i + 1][1:2] != "-":
            out.append(f"{argv[i]}={argv[i + 1]}")
            i += 2
            continue
        out.append(argv[i])
        i += 1
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m cortex.concept")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("games", help="list the game packs")
    p = sub.add_parser("brief", help="what a design needs from a pack on one screen: rules, pieces, scoring, markers")
    p.add_argument("--game")
    for name, text in (("validate", "check a pack: every number cited, estimated or measured"),
                       ("fetch", "download the manual at its pinned checksum (ask first: it is a download)")):
        p = sub.add_parser(name, help=text)
        p.add_argument("--game")
        p.add_argument("--all", action="store_true")
        if name == "validate":
            p.add_argument("--quotes", action="store_true", help="also find every quote on its manual page")
    p = sub.add_parser("field", help="field STEP to mesh, drop the staged pieces, check the markers")
    p.add_argument("--game")
    p.add_argument("--all", action="store_true")
    p.add_argument("--force", action="store_true", help="convert even if the STEP is unchanged")
    p = sub.add_parser("mark", help="measure a marker on the field mesh from a rough point and direction, save it")
    p.add_argument("--game")
    p.add_argument("name")
    p.add_argument("--use", required=True, choices=("target", "pickup", "place"))
    p.add_argument("--kind", required=True, choices=("opening", "peg", "point"))
    p.add_argument("--piece", required=True, help="a piece in pieces.yaml")
    p.add_argument("--align", help="the piece dimension whose axis lies along the entry direction")
    p.add_argument("--seed", required=True, help="rough point, metres, field frame: x,y,z")
    p.add_argument("--entry", required=True, help="rough direction a piece arrives: x,y,z")
    p.add_argument("--note", default="")
    p = sub.add_parser("fly", help="fly the concept's CX lines against the field and say where it scores from")
    p.add_argument("--game")
    p.add_argument("--target", help="a target marker (default: the game's first)")
    p.add_argument("--file", type=Path, default=LATEST)
    p.add_argument("--watch", action="store_true", help="again every time the page posts new lines")
    p.add_argument("--no-reach", action="store_true", help="only the shot as it stands (about 1 s, not 10)")
    p = sub.add_parser("capability", help="what each concept can do: a column per target and pickup, front and back")
    p.add_argument("--game")
    p.add_argument("files", nargs="+", help="CX files, each optionally file=Label")
    p = sub.add_parser("verdict", help="the built concept against its brief's goals: met, weak or missed, a line each")
    p.add_argument("--game")
    p.add_argument("--brief", required=True, help="the brief (games/<id>/briefs/<name>.md) with its '## Goals'")
    p.add_argument("--file", type=Path, default=LATEST)
    p = sub.add_parser("drawn", help="write the targets each pose reaches into the concept's FeatureScript (Onshape)")
    p.add_argument("--game")
    p.add_argument("files", nargs="+", help="CX_FILE=CONCEPT_FS pairs")
    p = sub.add_parser("shooter", help="sweep a shooter's axle height and hood angle against a target, as fly flies "
                                       "them as gravity arcs; the most distances as concept keys")
    p.add_argument("--game")
    p.add_argument("--target", help="a target column label or marker (default: the game's first)")
    p.add_argument("--height", type=float, help="in: the lowest roof (a trench; default the pack's height limit)")
    p.add_argument("--axle-x", type=float, default=-8.0, help="in from the robot's centre, + forward (default -8)")
    p.add_argument("--wheel", type=float, default=2.0, help="in: the wheel's radius (default 2)")
    p.add_argument("--lanes", type=int, default=1, help="lanes side by side, a piece apart (as d.lanes; default 1)")
    p.add_argument("--span", type=float, default=40.0, help="deg: the widest hood range for an adjustable hood")
    p.add_argument("--hood-range", help="deg lo,hi: the hood (or roller box) angles swept (default 30,86; rollers "
                   "20,160, past 90 out the back)")
    p.add_argument("--kind", choices=("hood", "rollers"), default="hood",
                   help="hood: a flywheel under a hood; rollers: a top and bottom roller box pivoting at the axle")
    p.add_argument("--reach", type=float, default=7.0, help="in: a roller box's pivot to its nip (default 7)")
    p.add_argument("--top", type=int, default=3, help="results per kind")
    p.add_argument("--speed-max", type=float, help="ft/s: the fastest exit speed the shooter may plan, air margin "
                   "in (default the high end of the pack's exit_speed_max; none in the pack: 49)")
    p = sub.add_parser("search", help="sweep chains of pivots and slides in the side plane against the pack's "
                                      "targets, rules and field; the best as concept keys")
    p.add_argument("--game")
    p.add_argument("--targets", help="column labels (capability's) or markers, comma separated (default: every "
                                     "target of the main piece)")
    p.add_argument("--families", help="comma separated chain shapes, frame out: P pivot, S slide, F fixed effector "
                                      "(P, S-F, S-P, P-P, P-S-F, P-S-P, S-P-P, P-P-P; arm, elevator, elevator_arm "
                                      "are aliases; default: all)")
    p.add_argument("--approach", type=float, help="deg, field frame: the way the robot drives in, for every goal")
    p.add_argument("--tilts", help="deg, comma separated: the leans a slide on the frame is swept over, + forward "
                                   "(default -15 to 15 every 5; 0 alone for an upright elevator)")
    p.add_argument("--top", type=int, default=3, help="results per chain shape")
    p.add_argument("--profiles", type=Path, help="read the field slices from this file (no mesh)")
    p.add_argument("--record", type=Path, help="write the field slices to this file")
    p.add_argument("--json", action="store_true", help="the results as JSON (keys included)")
    p.add_argument("--draft", action="store_true", help="model each shape's best on this computer and check its "
                                                        "moves for collisions (pictures if SolidCraft is installed)")
    p = sub.add_parser("draft", help="a concept's CX lines modelled on this computer, its moves checked for collisions")
    p.add_argument("--file", type=Path, default=LATEST)
    args = ap.parse_args(_glued(sys.argv[1:] if argv is None else list(argv)))
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # manuals print fractions a Windows console cannot

    if args.cmd == "brief":
        from cortex.concept import brief
        print("\n".join(brief.lines(pack.choose(args.game))))
        return 0
    if args.cmd == "games":
        reg = pack.registry()
        for g in pack.game_ids():
            print(f"{'*' if g == reg['active'] else ' '} {g}: {reg['games'].get(g, '')}")
        return 0
    if args.cmd == "field":
        return _field(args)
    if args.cmd == "mark":
        return _mark(args)
    if args.cmd == "fly":
        return _fly(args)
    if args.cmd == "capability":
        from cortex.concept import capability, cx, field
        game = pack.choose(args.game)
        mesh = field.load(game)[0]
        rows = []
        for spec in args.files:
            path, _, label = spec.partition("=")
            rows.append(capability.table(cx.parse(Path(path).read_text(encoding="utf-8")), mesh, game,
                                         label or Path(path).stem))
        print("\n".join(capability.lines(rows)))
        return 0
    if args.cmd == "verdict":
        return _verdict(args)
    if args.cmd == "shooter":
        return _shooter(args)
    if args.cmd == "search":
        return _search(args)
    if args.cmd == "draft":
        return _draft(args)
    if args.cmd == "drawn":
        from cortex.concept import drawn, field
        game = pack.choose(args.game)
        mesh = field.load(game)[0]
        for spec in args.files:
            cx_file, _, fs_file = spec.partition("=")
            print(f"{fs_file}: {drawn.count(drawn.write(Path(cx_file), Path(fs_file), game, mesh))} shapes drawn")
        return 0
    failed = 0
    for g in pack.game_ids() if args.all else [pack.choose(args.game)]:
        if args.cmd == "fetch":
            print(f"{g}: {quotes.fetch(g)}")
            continue
        found, problems = pack.entries(g)
        note = ""
        if args.quotes:
            if quotes.manual_path(g).exists():
                problems += quotes.check(g)
            else:
                note = " (manual not fetched: quotes skipped)"
        n = {k: sum(e.kind == k for e in found) for k in ("cited", "estimated", "measured")}
        print(f"{g}: {n['cited']} cited, {n['estimated']} estimated, {n['measured']} measured, "
              f"{len(problems)} problems{note}")
        for line in problems:
            print(f"  {line}")
        failed += bool(problems)
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, FileNotFoundError) as e:  # a wrong name or path: say so, no traceback
        print(f"error: {e}", file=sys.stderr)
        sys.exit(2)
