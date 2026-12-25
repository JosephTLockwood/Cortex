"""uv run python -m cortex.concept games | brief [--game ID] | validate [--game ID | --all] [--quotes]
| fetch [--game ID] | field [--game ID | --all] [--force]
| mark [--game ID] NAME --use target|pickup|place --kind opening|peg|point --piece P --seed X,Y,Z --entry X,Y,Z
Needs: uv sync --extra concept."""
import argparse
import sys

from cortex.concept import guesses, pack, quotes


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
    if args.cmd == "mark":
        return _mark(args)
    failed = 0
    for g in pack.game_ids() if args.all else [pack.choose(args.game)]:
        if args.cmd == "fetch":
            print(f"{g}: {quotes.fetch(g)}")
            continue
        found, problems = pack.entries(g)
        problems += guesses.check(g)
        note = ""
        if args.quotes:
            if quotes.manual_path(g).exists():
                problems += quotes.check(g)
            else:
                note = " (manual not fetched: quotes skipped)"
        n = {k: sum(e.kind == k for e in found) for k in ("cited", "estimated", "measured", "tested")}
        print(f"{g}: {n['cited']} cited, {n['estimated']} estimated, {n['measured']} measured, "
              f"{n['tested']} tested, {len(problems)} problems{note}")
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
