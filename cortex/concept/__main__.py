"""uv run python -m cortex.concept games | brief [--game ID] | validate [--game ID | --all] [--quotes]
| fetch [--game ID] | field [--game ID | --all] [--force]
| fly [--game ID] [--target NAME] [--file .cache/cx/latest.txt] [--watch] [--no-reach]
| rate [--game ID] [--target NAME] [--file .cache/cx/latest.txt] [--watch]
| report [--game ID] [--target NAME] CX_FILE[=LABEL]...
| capability [--game ID] [--no-cycles] CX_FILE[=LABEL]...
| kickoff [--game ID] [--no-cycles] CX_FILE[=LABEL]...
| drawn [--game ID] CX_FILE=CONCEPT_FS...

`fly` reads the CX lines the concept FeatureScript printed (posted by cx.watch() to tools/fs_serve.py) and prints
one line each: every lane as it stands, the FeatureScript's own flight against this one, and where else it scores
from (the reach search), then the rate budget (Kraken curves) and a cycle for each of the game's tests; `rate`
prints only those; `capability` prints what each concept can do, a column per target and pickup the pack names,
front and back, with no ranking; `kickoff` writes that table as the page students compare concepts on at
kickoff (a card per concept: its numbers, a cycle bar, Open in Onshape; .cache/report/<game>_kickoff.html); `report`
writes one HTML page comparing several CX files on the same numbers
(.cache/report/); `drawn` writes into each concept's FeatureScript the targets and pickups its poses reach (robot
frame) and the pieces' colours, which its Part Studio draws see-through. Needs: uv sync --extra concept."""
import argparse
import re
import sys
import time
from pathlib import Path

import numpy as np

from cortex.concept import pack, quotes

LATEST = pack.GAMES.parent / ".cache" / "cx" / "latest.txt"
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


def judge(text: str, game: str, target: str | None, field, reach_too: bool = True,
          only_rate: bool = False) -> list[str]:
    """The lines `fly` prints for one set of CX lines (`rate`: only the rate budget and the tests)."""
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
    err = reach.scatter(game)
    # the FeatureScript's own drawn arcs, by (setting, lane); "CX arch ..." lines are not arcs
    arcs = {(f.get("setting", "nominal"), int(f["lane"])): f
            for f in (dict(re.findall(r"(\w+):(\S+)", ln)) for ln in concept.lines if ln.startswith("CX arc "))}
    drawn = {s for s, _ in arcs}
    out = []
    for ex in ([] if only_rate else concept.settings.values()):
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
        firm = clean and bool(reach.robust(field, pc, mark, ex.p, ex.d, ax, np.array([ex.speed]), err)[0])
        out.append(f"{tag}all {len(ex.lanes)} lanes: {'clean' if clean else 'not clean'}, "
                   f"{'robust' if firm else 'not robust'} as it stands")
    if reach_too or only_rate:
        from cortex.concept.rate import tests
        from cortex.concept.report import assess
        # the reach search, the rate budget at the best release's speed (else the concept's own), a cycle per test
        a = assess(concept, field, marks, name, game)
        if not only_rate:
            out.append(a["line"])
        out += [text for _, text in a["numbers"]["lines"]]
        out += tests.lines(a["tests"], a["problems"])
    return out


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
            lines = judge(args.file.read_text(encoding="utf-8"), game, args.target, mesh,
                          not getattr(args, "no_reach", False), args.cmd == "rate")
            print(f"--- {time.strftime('%H:%M:%S')} ({time.perf_counter() - t1:.1f} s)\n" + "\n".join(lines),
                  flush=True)
        if not args.watch:
            if seen is None:
                print(f"no {args.file}")
                return 1
            return 0
        time.sleep(0.5)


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
    p = sub.add_parser("fly", help="fly the concept's CX lines against the field and say where it scores from")
    p.add_argument("--game")
    p.add_argument("--target", help="a target marker (default: the game's first)")
    p.add_argument("--file", type=Path, default=LATEST)
    p.add_argument("--watch", action="store_true", help="again every time the page posts new lines")
    p.add_argument("--no-reach", action="store_true", help="only the shot as it stands (about 1 s, not 10)")
    p = sub.add_parser("rate", help="the rate budget (Kraken curves) and a cycle for each of the game's tests")
    p.add_argument("--game")
    p.add_argument("--target", help="a target marker (default: the game's first)")
    p.add_argument("--file", type=Path, default=LATEST)
    p.add_argument("--watch", action="store_true", help="again every time the page posts new lines")
    p = sub.add_parser("report", help="compare several concepts' CX files on the game's tests: one HTML page")
    p.add_argument("--game")
    p.add_argument("--target", help="a target marker (default: the game's first)")
    p.add_argument("files", nargs="+", help="CX files, each optionally file=Label")
    p = sub.add_parser("capability", help="what each concept can do: a column per target and pickup, front and back")
    p.add_argument("--game")
    p.add_argument("--no-cycles", action="store_true", help="leave out the pack tests' cycles (the slow part)")
    p.add_argument("files", nargs="+", help="CX files, each optionally file=Label")
    p = sub.add_parser("drawn", help="write the targets each pose reaches into the concept's FeatureScript (Onshape)")
    p.add_argument("--game")
    p.add_argument("files", nargs="+", help="CX_FILE=CONCEPT_FS pairs")
    p = sub.add_parser("kickoff", help="the kickoff page: the capability table, a card per concept (one HTML file)")
    p.add_argument("--game")
    p.add_argument("--no-cycles", action="store_true", help="leave out the cycle bars (the slow part)")
    p.add_argument("files", nargs="+", help="CX files, each optionally file=Label")
    args = ap.parse_args(argv)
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
    if args.cmd in ("fly", "rate"):
        return _fly(args)
    if args.cmd == "capability":
        from cortex.concept import capability, cx, field
        game = pack.choose(args.game)
        mesh = field.load(game)[0]
        rows = []
        for spec in args.files:
            path, _, label = spec.partition("=")
            rows.append(capability.table(cx.parse(Path(path).read_text(encoding="utf-8")), mesh, game,
                                         label or Path(path).stem, cycles=not args.no_cycles))
        print("\n".join(capability.lines(rows)))
        return 0
    if args.cmd == "drawn":
        from cortex.concept import drawn, field
        game = pack.choose(args.game)
        mesh = field.load(game)[0]
        for spec in args.files:
            cx_file, _, fs_file = spec.partition("=")
            print(f"{fs_file}: {drawn.count(drawn.write(Path(cx_file), Path(fs_file), game, mesh))} shapes drawn")
        return 0
    if args.cmd == "kickoff":
        from cortex.concept import field, kickoff
        game = pack.choose(args.game)
        dest, entries = kickoff.write(args.files, game, field.load(game)[0], cycles=not args.no_cycles)
        for e in entries:
            print(f"{e['row']['label']}: {kickoff.summary(e['row'], kickoff.words(game))}"
                  + (f" ({e['url']})" if e["url"] else ""))
        print(f"wrote {dest}")
        return 0
    if args.cmd == "report":
        from cortex.concept import field, report
        game = pack.choose(args.game)
        dest, rows = report.write(args.files, game, args.target, field.load(game)[0])
        for r in rows:
            print(f"{r['label']}: {r['assess']['line']}")
        print(f"wrote {dest}")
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
    sys.exit(main())
