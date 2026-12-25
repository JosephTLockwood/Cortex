"""A robot idea drawn as a 2D side view in SolidCraft, and a rough 3D model that follows it (roadmap S1 and S2).

    uv run python -m cortex.concept.side_view build --game <id> --idea lift_shooter [--out FILE.sc]
    uv run python -m cortex.concept.side_view change FILE.sc tilt="30 deg" lift_low="21 in" [--show l4]
    uv run python -m cortex.concept.side_view check FILE.sc
    uv run python -m cortex.concept.side_view pictures FILE.sc

An idea is `games/<id>/<idea>.yaml`: its dimensions, its positions ("spots") and which robot file draws it. The pieces:

- `sc_design.py`: SolidCraft commands, for all of them.
- a robot file (lift_arm.py, low_arm.py, ...; the idea file names it), here or in `robots/` in the work folder, with
  `FOLLOWS`, the 3D body that has to lie on the sketch line named after each spot; `formulas`, where the joints go;
  `sketch`, the side view; `parts`, the 3D shapes and joints; `FIELD`, its game's field file. For moves.py: `DRIVES`,
  `CONTACTS`, `close`, `moves`.
- a field file per game (reef_shapes.py, note_field.py), which knows the targets and the game piece and no robot:
  `PIECE` and `PIECE_PART`, the piece's body and part, or `PIECES` for several, of one or more kinds (see `pieces`);
  `PARTS`, the field's; `parts` draws it; for compare.py `view`, `title`, `facts`, `ask`, `SAME`, `UNCHECKED`. A robot
  with a longer way round names its animation's moves in `film`, and lists what the drawing can't settle in
  `PROTOTYPE`: (what to build, what the test should answer).
- `station` (sc_design.py): a part of the field that stands there only at some positions: see note_field.py and
  hoarder.py. A field drawn in every position stands in an intake that is down.
- several pieces (hoarder.py holds twelve): `PIECES` in the robot file; `gone(spot)`, which of them have left the robot
  after scoring there; `Move.skip`, two parts a move doesn't compare, and why; `Move.place`, the position whose field
  stands there during a move. A held piece only touches its rollers in a position: `SQUEEZED` counts on moves alone.
- a size may use only sizes written above it. Made of plain counts only (`rows * lanes`), it is a count too.
- robot_shapes.py: the frame and other shapes robots share.
- moves.py checks the moves, compare.py puts robots side by side (roadmap S3).
- this file: builds, changes, measures and draws any of them.

Dimensions can also be typed into SolidCraft's own window. The joints read `formulas`, worked out from the dimensions,
because a joint that reads a sketch's measured value stays one change behind without a warning. The sketch solves the
same positions a second way, and `change` and `check` measure the 3D against it. A target out of reach is refused by
rules saved in the design (`Design.keep`), in the window too.
"""
import argparse
import importlib
import math
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from cortex import concept, paths
from cortex.concept import launch, pack
from cortex.concept.sc_design import MM, Design, Failed, count, inches, run, values

TOL = 0.01                                           # in: the 3D against the sketch
RULE = re.compile(r"rule `(.+?)` restricts")         # how SolidCraft reports one of our rules


class Refused(Exception):
    """The change can't be made; the design file is as it was."""


def robot_file(name: str):
    """A robot or field file: one of Cortex's, else one of the person's own in `robots/` in their work folder. Theirs
    are imported as part of `cortex.concept` too, so a copy of one of Cortex's works as it is under a new name."""
    own = paths.WORK / "robots"
    if str(own) not in concept.__path__:
        concept.__path__.append(str(own))               # after Cortex's own folder, so those names stay Cortex's
    importlib.invalidate_caches()                        # the file may have been written a moment ago
    whole = f"cortex.concept.{name}"
    try:
        return importlib.import_module(whole)
    except ModuleNotFoundError as e:
        if e.name != whole:                              # the file is there; something it imports isn't
            raise
        raise Refused(f"There is no robot file {name}.py: not in Cortex, and not in {own}.") from None


@dataclass(frozen=True)
class Spot:
    """One position as measured, in inches and degrees (x forward, z up): both ends of the held part."""
    name: str
    sketch: tuple[tuple[float, float], tuple[float, float]]    # the sketch line's start and end
    model: tuple[tuple[float, float], tuple[float, float]]     # the same two points on the 3D body

    @property
    def miss(self) -> float:
        return max(math.dist(a, b) for a, b in zip(self.sketch, self.model, strict=True))

    @property
    def angle(self) -> float:
        """The line's angle above level."""
        (x0, z0), (x1, z1) = self.sketch
        return math.degrees(math.atan2(z1 - z0, x1 - x0))


# --- building ------------------------------------------------------------------------------------------------------
@dataclass
class Idea:
    robot: str
    field: str | None           # None: drawn without its field
    dims: dict[str, str]
    spots: dict[str, dict]
    notes: dict[str, str]
    favorites: list[str]


def pieces(module) -> dict[str, str]:
    """The game pieces a robot holds, body: the part it is in. A robot file's or its field's `PIECES`, else the field's
    one `PIECE`; none is fine too."""
    for where in (module, module.FIELD):
        if hasattr(where, "PIECES"):
            return dict(where.PIECES)
    return {module.FIELD.PIECE: module.FIELD.PIECE_PART} if hasattr(module.FIELD, "PIECE") else {}


def yaml_file(path: Path) -> dict:
    import yaml
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _entry(found: dict[str, pack.Entry], text: str) -> tuple[pack.Entry, str]:
    """The pack's entry, or the entry with several numbers and which of them ("...:dimensions.amp_pocket.depth")."""
    if text in found:
        return found[text], ""
    whole, _, part = text.rpartition(".")
    if whole not in found:
        raise KeyError(f"no pack entry {text}")
    return found[whole], part


def load(path: Path, game: str) -> Idea:
    """An idea's file, each pack number replaced by its value and a note of where it came from."""
    if not path.is_file():
        there = sorted(p.stem for p in path.parent.glob("*.yaml") if "robot:" in p.read_text(encoding="utf-8"))
        raise Refused(f"There is no idea {path.name} in {path.parent}. " + (f"Ideas there: {', '.join(there)}." if there
                                                                            else "No ideas are there yet."))
    data = yaml_file(path)
    if "shared" in data:                                # dimensions all the game's ideas have in common
        common = yaml_file(path.parent / data["shared"])
        for k in ("dims", "notes"):
            data[k] = {**common[k], **data.get(k, {})}
    dims, notes = {}, dict(data.get("notes", {}))
    found = {e.where: e for e in pack.entries(game)[0]}

    def put(name: str, text: str):
        if ".yaml:" in text:
            e, part = _entry(found, text)
            v = e.data["nominal" if "nominal" in e.data else "value"]
            v = v[part] if part else v
            page = e.data.get("source", {}).get("page")
            source = f", manual p. {page}" if page else f", GUESS {e.data['assumption']}" if e.kind == "estimated" \
                else f", {e.kind}"
            notes[name] = f"{game} {text}{source}"
            text = f"{v} {e.data['unit']}"
        dims[name] = text

    for name, text in data["dims"].items():
        put(name, str(text))
    for spot, s in data["spots"].items():
        for k, text in s.items():
            if k != "arm":
                put(f"{spot}_{k}", str(text))
    return Idea(data["robot"], data.get("field"), dims, data["spots"], notes, data.get("favorites", []))


def commands(idea: Idea, at: dict[str, float] | None = None) -> list[tuple[str, dict]]:
    """The design as SolidCraft commands: dimensions, formulas, rules, side view, shapes and joints. `at`: the
    dimensions worked out, in inches and degrees, for who has them already; else SolidCraft is asked."""
    robot, d = robot_file(idea.robot), Design(values(idea.dims) if at is None else at)
    for n, e in idea.dims.items():
        d.add("parameters.add", name=n, expression=e, comment=idea.notes.get(n, ""), favorite=n in idea.favorites,
              **count(e))
    d.text("robot", idea.robot, "which of Cortex's robot files drew this")
    d.positions(list(idea.spots))
    robot.formulas(d, idea.spots)
    d.rules()
    robot.sketch(d, idea.spots)
    robot.parts(d, idea.spots)
    if idea.field:
        robot.FIELD.parts(d, list(idea.spots))
        d.stations()
    d.add("config.activate", row=next(iter(idea.spots)), reply="short")
    d.add("document.units", units="in")
    return d.todo


def sizes(idea: Idea) -> dict[str, float]:
    """Every dimension of a rough robot worked out, in inches and degrees, with nothing drawn. A real mechanism starts
    from these, so nobody types them in a second time."""
    named = [(c, p) for c, p in commands(idea) if c == "parameters.add"]
    return inches(run([*named, ("parameters.list", {"filter": "user"})])[-1])


def differs(design: Path, rough: dict[str, float], names: tuple[str, ...], off: float = 0.0006) -> list[str]:
    """The sizes a real mechanism took from its rough robot that no longer agree with it."""
    now = inches(run([("parameters.list", {"filter": "user"})], design)[0])
    return [f"{n}: {rough[n]:.3f} in the rough robot, {now[n]:.3f} in {design.name}" for n in names
            if abs(now[n] - rough[n]) > off]


def build(path: Path, idea: Idea) -> list[Spot]:
    """A new design at `path`, checked as every change is."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        new = Path(tmp) / path.name
        try:
            run(commands(idea), save=new)
        except Failed as e:
            raise Refused(_why(e)) from None
        found = change(new)
        os.replace(new, path)
    return found


# --- changing and measuring ----------------------------------------------------------------------------------------
def _why(e: Failed) -> str:
    return _reason(str(e), f" at {e.command}")


def _reason(text: str, where: str = "") -> str:
    rule = RULE.search(text)
    return f"{rule[1]}." if rule else f"SolidCraft stopped{where}: {text}."


def _state(path: Path, counts: bool = False) -> tuple:
    """The spots in the order `show` counts them, the one on show, and the robot; if asked, also which sizes are plain
    numbers, and every size as it is written."""
    if not path.is_file():
        raise Refused(f"There is no design at {path}.")
    sketch, listed = run([("sketch.inspect", {"sketch": "Side"}), ("parameters.list", {"filter": "user"})], path)
    at = {p["name"]: p for p in listed["parameters"]}
    if "robot" not in at:
        raise Refused(f"{path.name} was made by an older version of this tool: build it again.")
    plain = ({n for n, p in at.items() if not p.get("unit")}, {n: p["expression"] for n, p in at.items()}) \
        if counts else ()
    return list(_lines(sketch)), round(at["show"]["value"]) - 1, at["robot"]["text"], *plain


def _lines(sketch: dict) -> dict[str, dict]:
    return {c["id"]: c for c in sketch["curves"] if not c["construction"]}


def change(path: Path, dims: dict[str, str] | None = None, show: str | None = None) -> list[Spot]:
    """Change a design's dimensions, all at once, and the spot its 3D shows. Returns every spot as measured.
    Raises `Refused`, with the file as it was, when a rule says no or the 3D doesn't lie on the sketch."""
    path, dims = Path(path), dict(dims or {})
    names, first, robot, counts, _ = _state(path, counts=True)
    for n, e in dims.items():
        if count(e) and n not in counts:                     # SolidCraft would take it as mm
            raise Refused(f"{n} = {e} has no unit: write {n}=\"{str(e).strip()} in\" (or deg). Nothing was changed.")
    if show and show not in names:
        raise Refused(f"There is no spot {show!r} (have: {', '.join(names)}). Nothing was changed.")
    todo = [("parameters.change", {"changes": dims})] if dims else []
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        new = Path(tmp) / path.name
        try:
            if show:
                todo.append(_turn(show))
                first = names.index(show)
            found = _measure(path, names, first, robot, todo, new)
        except Failed as e:
            raise Refused(f"{_why(e)} Nothing was changed.") from None
        except Refused as e:
            raise Refused(f"{e} Nothing was changed.") from None
        if todo:
            os.replace(new, path)
    return found


def _turn(spot: str) -> tuple[str, dict]:
    return "config.activate", {"row": spot, "reply": "short"}


def _measure(path: Path, names: list[str], first: int, robot: str, todo: list, save: Path) -> list[Spot]:
    """Every spot after `todo`, with nothing solved again: what someone typing in the window would see."""
    module = robot_file(robot)
    return _spots(names, first, module, run([*todo, *_looks(names, first, module)], path, save)[len(todo):])


def _looks(names: list[str], first: int, module) -> list[tuple[str, dict]]:
    """What `_spots` reads. The spot on show (`first`) comes first, straight after a change: turning to another moves
    the joints, which would hide one left behind. It is measured again last, as saved."""
    look = [("sketch.inspect", {"sketch": "Side"}), ("joint.list", {"quiet": True}),
            ("model.faces", {"body": module.FOLLOWS[0]})]
    return look + [c for i in _order(names, first)[1:] for c in (_turn(names[i]), *look)]


def _order(names: list[str], first: int) -> list[int]:
    return [first, *(i for i in range(len(names)) if i != first), first]


def _spots(names: list[str], first: int, module, got: list[dict]) -> list[Spot]:
    body, ends = module.FOLLOWS
    found = []
    for n, i in enumerate(_order(names, first)):
        sketch, joints, faces = got[4 * n:4 * n + 3]                # the fourth is the turn to the next spot
        if sketch["failing"] or sketch["dof"]:
            raise Refused(f"The side view didn't solve (failing: {sketch['failing']}, free: {sketch['dof']}).")
        if joints["errors"] or joints["conflicts"]:
            raise Refused(f"The 3D joints don't solve: {joints['errors'] or joints['conflicts']}.")
        line = _lines(sketch)[names[i]]
        s = Spot(names[i], (_in(line["start_at"]), _in(line["end_at"])), ends(faces))
        if s.miss > TOL:
            raise Refused(f"The 3D {body.lower()} misses the sketch by {s.miss:.3f} in at {s.name}: its joints are not "
                          "where the sketch puts them.")
        found.append(s)
    return sorted(found[:-1], key=lambda s: names.index(s.name))


def _in(p) -> tuple[float, float]:
    return p[0] / MM, p[1] / MM


Ends = tuple[tuple[float, float], tuple[float, float]]


def face_ends(start: str, end: str) -> Callable[[dict], Ends]:
    """For `FOLLOWS`: a long body, from the middle of one end face to the other's."""
    return lambda faces: (face(faces, start), face(faces, end))


def face(faces: dict, end: str) -> tuple[float, float]:
    """The middle of a body's end face, off the solid, as (x, z)."""
    c = next(f["centroid"] for f in faces["faces"] if f["name"].endswith(end))
    return c[0] / MM, c[2] / MM


def _in_spots(names: list, job) -> list:
    with ThreadPoolExecutor(4) as pool:
        return list(pool.map(job, names))


# --- solids inside each other --------------------------------------------------------------------------------------
Hits = dict[str, list[tuple[str, str, float]]]


def _insides(names: list[str], ask: str = "inspect.interference") -> list[tuple[str, dict]]:
    """What `_hits` reads: per spot the solids of different parts that are inside each other, then once those of one
    part, which never move against each other. Asking for all of them at every spot takes 100 times as long."""
    return [*(c for s in names for c in (_turn(s), (ask, {"skip_within": "occurrence"}))),
            ("inspect.clearance", {}), ("component.list", {})]


def _hits(names: list[str], module, got: list[dict]) -> Hits:
    *spots, within, tree = got
    of = {b: c["name"] for c in tree["components"] for b in c["bodies"]}
    welded = {frozenset(w) for w in getattr(module, "WELDED", ())}
    field = set(module.FIELD.PARTS)
    unchecked = [*(n for n in within["unchecked"] if of[n["a"]] == of[n["b"]] and of[n["a"]] not in field),
                 *(n for r in spots[1::2] for n in r["unchecked"])]
    if unchecked:
        raise RuntimeError(f"SolidCraft could not check {unchecked[:3]}")
    if any(r.get("truncated") or r.get("budget_exceeded") for r in (within, *spots[1::2])):
        raise RuntimeError("SolidCraft did not get through all the solids")

    def told(found: list[dict], same: bool) -> list[tuple[str, str, float]]:
        return [(i["a"], i["b"], i["volume_mm3"] / MM ** 3) for i in found
                if (of[i["a"]] == of[i["b"]]) == same and not {of[i["a"]], of[i["b"]]} <= field
                and frozenset((i["a"], i["b"])) not in welded]

    always = told(within["overlaps"], True)
    return {s: told(r["interferences" if "interferences" in r else "overlaps"], False) + always
            for s, r in zip(names, spots[1::2], strict=True)}


def overlaps(path: Path) -> Hits:
    """Per spot, the solids that are inside each other (cubic inches): the robot's own, and the robot's with the field.
    The field's own pieces aren't compared. Only these positions: moves.py checks the way between them."""
    names, _, robot = _state(path)
    return _hits(names, robot_file(robot), _ask(lambda ask: _insides(names, ask), path))


def _ask(steps: Callable[[str], list[tuple[str, dict]]], path: Path) -> list[dict]:
    """The replies to `steps`. The quick question can take minutes over two solids that almost touch; the other one
    gives the same answer, takes a few times as long and wasn't seen to do that."""
    try:
        return run(steps("inspect.interference"), path)
    except subprocess.TimeoutExpired:
        return run(steps("inspect.clearance"), path)


# --- many sets of sizes at once ------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Tried:
    """One set of sizes, drawn in every spot. The design itself stays as it was."""
    dims: dict[str, str]
    why: str                    # why it can't be drawn; "": it can
    spots: list[Spot]
    hits: Hits                  # as `overlaps` gives them

    @property
    def clear(self) -> bool:
        return not self.why and not any(self.hits.values())


AT_ONCE = 20                    # sets one SolidCraft process draws
ASKED, SIZES = 12, 16           # SolidCraft's own limits for `inspect.parameter_variants`: sets, and sizes in each


def tried(path: Path, sets: list[dict[str, str]]) -> list[Tried]:
    """Each set of sizes put into the design by itself, measured as `change` does and looked at as `overlaps` does, many
    in one SolidCraft run. A set that can't be drawn says why, and leaves the others alone."""
    path = Path(path)
    names, first, robot, counts, was = _state(path, counts=True)
    module, why = robot_file(robot), {}
    for i, dims in enumerate(sets):
        if odd := [n for n in dims if n not in was]:
            why[i] = f"There is no size {', '.join(odd)}."
        elif bare := [n for n, e in dims.items() if count(e) and n not in counts]:
            why[i] = f"{bare[0]} = {dims[bare[0]]} has no unit."
    used = {n: was[n] for dims in sets for n in dims if n in was}   # each set starts from the design's own sizes
    ask = [i for i in range(len(sets)) if i not in why and 0 < len(sets[i]) <= SIZES]
    lists = [[{"name": str(i), "set": sets[i]} for i in ask[k:k + ASKED]] for k in range(0, len(ask), ASKED)]
    asked = run([("inspect.parameter_variants", {"variants": v}) for v in lists], path) if ask else []
    for r in (r for reply in asked for r in reply["results"]):
        if not r["ok"]:
            why[int(r["name"])] = _reason(str(r.get("error") or r.get("diagnostics")))

    def draw(todo: list[int]) -> dict[int, Tried]:
        def steps(ask: str) -> list[tuple[str, dict]]:
            looks = [*_looks(names, first, module), *_insides(names, ask), _turn(names[first])]
            return [c for i in todo for c in (("parameters.change", {"changes": {**used, **sets[i]}}), *looks)]

        done, again = {}, []
        try:
            got = _ask(steps, path)
        except Failed as e:
            if len(todo) == 1:
                return {todo[0]: Tried(sets[todo[0]], _why(e), [], {})}
            half = len(todo) // 2                                   # one of them stopped the run: find it
            return draw(todo[:half]) | draw(todo[half:])
        size = len(got) // len(todo)
        split = size - 1 - 2 * len(names) - 3                       # before `_insides` and the last turn
        for k, i in enumerate(todo):
            mine = got[k * size + 1:(k + 1) * size]
            try:
                done[i] = Tried(sets[i], "", _spots(names, first, module, mine[:split]),
                                _hits(names, module, mine[split:-1]))
            except Refused as e:
                if len(todo) == 1:
                    done[i] = Tried(sets[i], str(e), [], {})
                else:                               # by itself, so that no other set can have caused it
                    again.append(i)
        for i in again:
            done |= draw([i])
        return done

    good = [i for i in range(len(sets)) if i not in why]
    found = {i: Tried(sets[i], text, [], {}) for i, text in why.items()}
    for some in _in_spots([good[k:k + AT_ONCE] for k in range(0, len(good), AT_ONCE)], draw):
        found |= some
    return [found[i] for i in range(len(sets))]


# --- looking -------------------------------------------------------------------------------------------------------
def pictures(path: Path, views: tuple[str, ...] = ("front", "iso")) -> list[Path]:
    """The design from the side and from a corner in each spot. The design isn't changed."""
    names, *_ = _state(path)
    cli = launch.solidcraft()

    def shot(job: tuple[str, str]) -> Path:
        spot, view = job
        out = path.with_name(f"{path.stem}_{spot}_{'side' if view == 'front' else 'corner'}.png")
        c, p = _turn(spot)
        with tempfile.TemporaryDirectory() as tmp:
            launch.script(cli, "snapshot", [{"command": c, "params": p}], Path(tmp) / "s.json", "--in", str(path),
                       "--out", str(out), "--view", view, "--width", "900", "--height", "900", "--no-axes")
        return out

    return _in_spots([(s, v) for s in names for v in views], shot)


def table(found: list[Spot]) -> str:
    rows = [f"{'spot':6}{'sketch end x, z (in)':>24}{'3D end x, z (in)':>24}{'apart':>9}{'start x, z':>16}"
            f"{'angle':>10}"]
    for s in found:
        (a, b), (_, m) = s.sketch, s.model
        rows.append(f"{s.name:6}{b[0]:>14.4f}{b[1]:>10.4f}{m[0]:>14.4f}{m[1]:>10.4f}{s.miss:>9.5f}{a[0]:>8.2f}"
                    f"{a[1]:>8.2f}{s.angle:>6.0f} deg")
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="side_view", description="A robot as a side view that drives a rough 3D model")
    sub = p.add_subparsers(dest="do", required=True)
    b = sub.add_parser("build", help="a new design from games/<game>/<idea>.yaml")
    b.add_argument("--game")
    b.add_argument("--idea", default="side_view", help="the idea's file in the game pack, without .yaml")
    b.add_argument("--from", dest="source", type=Path, help="an idea file somewhere else")
    b.add_argument("--out", type=Path)
    c = sub.add_parser("change", help="change dimensions, e.g. tilt=\"30 deg\"")
    c.add_argument("file", type=Path)
    c.add_argument("dims", nargs="*", metavar="NAME=VALUE")
    c.add_argument("--show", help="the spot the 3D model shows")
    k = sub.add_parser("check", help="measure a design as it is, e.g. after changes in the window")
    k.add_argument("file", type=Path)
    s = sub.add_parser("pictures", help="pictures of each spot")
    s.add_argument("file", type=Path)
    a = p.parse_args(argv)
    try:
        if a.do == "pictures":
            print("\n".join(map(str, pictures(a.file))))
            return 0
        if a.do == "build":
            game = pack.choose(a.game)
            source = a.source or pack.GAMES / game / f"{a.idea}.yaml"
            out = a.out or paths.WORK / ".cache" / "side_view" / f"{source.stem}.sc"
            print(table(build(out, load(source, game))))
            print(out)
        elif a.do == "change":
            if bad := [d for d in a.dims if "=" not in d]:
                p.error(f"{bad[0]!r} is not NAME=VALUE")
            print(table(change(a.file, dict(d.split("=", 1) for d in a.dims), a.show)))
        else:
            print(table(change(a.file)))
            for spot, found in overlaps(a.file).items():
                print(f"{spot}: " + ("nothing overlaps" if not found else
                                     "; ".join(f"{x} is inside {y} ({v:.3f} cu in)" for x, y, v in found)))
        return 0
    except Refused as e:
        print(e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
