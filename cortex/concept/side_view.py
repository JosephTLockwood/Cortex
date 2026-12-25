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
  `PIECE` and `PIECE_PART`, the piece's body and part; `PARTS`, the field's; `parts` draws it; for compare.py `view`,
  `title`, `facts`, `ask`, `SAME`, `UNCHECKED`. A robot with a longer way round names its animation's moves in `film`,
  and lists what the drawing can't settle in `PROTOTYPE`: (what to build, what the test should answer).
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
            v = e.data["nominal" if e.kind == "estimated" else "value"]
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


def commands(idea: Idea) -> list[tuple[str, dict]]:
    """The design as SolidCraft commands: dimensions, formulas, rules, side view, shapes and joints."""
    robot, d = robot_file(idea.robot), Design(values(idea.dims))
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
    rule = RULE.search(str(e))
    return f"{rule[1]}." if rule else f"SolidCraft stopped at {e.command}: {e}."


def _state(path: Path, counts: bool = False) -> tuple:
    """The spots in the order `show` counts them, the one on show, and the robot; if asked, which sizes are plain
    numbers too."""
    if not path.is_file():
        raise Refused(f"There is no design at {path}.")
    sketch, listed = run([("sketch.inspect", {"sketch": "Side"}), ("parameters.list", {"filter": "user"})], path)
    at = {p["name"]: p for p in listed["parameters"]}
    if "robot" not in at:
        raise Refused(f"{path.name} was made by an older version of this tool: build it again.")
    plain = ({n for n, p in at.items() if not p.get("unit")},) if counts else ()
    return list(_lines(sketch)), round(at["show"]["value"]) - 1, at["robot"]["text"], *plain


def _lines(sketch: dict) -> dict[str, dict]:
    return {c["id"]: c for c in sketch["curves"] if not c["construction"]}


def change(path: Path, dims: dict[str, str] | None = None, show: str | None = None) -> list[Spot]:
    """Change a design's dimensions, all at once, and the spot its 3D shows. Returns every spot as measured.
    Raises `Refused`, with the file as it was, when a rule says no or the 3D doesn't lie on the sketch."""
    path, dims = Path(path), dict(dims or {})
    names, first, robot, counts = _state(path, counts=True)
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
    body, ends = robot_file(robot).FOLLOWS
    look = [("sketch.inspect", {"sketch": "Side"}), ("joint.list", {"quiet": True}), ("model.faces", {"body": body})]
    # the spot on show first, straight after the change: turning to another moves the joints, which would hide one left
    # behind. It is measured again last, as saved.
    order = [first, *(i for i in range(len(names)) if i != first), first]
    steps = [*todo, *look]
    for i in order[1:]:
        steps += [_turn(names[i]), *look]
    got = [r for (c, _), r in zip(steps, run(steps, path, save), strict=True) if c in {n for n, _ in look}]
    found = []
    for i, sketch, joints, faces in zip(order, got[::3], got[1::3], got[2::3], strict=True):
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


def _in_spots(names: list[str], job) -> list:
    with ThreadPoolExecutor(4) as pool:
        return list(pool.map(job, names))


def overlaps(path: Path) -> dict[str, list[tuple[str, str, float]]]:
    """Per spot, the solids that are inside each other (cubic inches): the robot's own, and the robot's with the field.
    The field's own pieces aren't compared. Only these positions: moves.py checks the way between them."""
    def field(part: dict | None) -> bool:
        return bool(part) and part["component"] in module.FIELD.PARTS

    def job(spot: str) -> list[tuple[str, str, float]]:
        r = run([_turn(spot), ("inspect.interference", {})], path)[1]
        if r["unchecked"]:
            raise RuntimeError(f"{spot}: SolidCraft could not check {r['unchecked']}")
        return [(i["a"], i["b"], i["volume_mm3"] / MM ** 3) for i in r["interferences"]
                if not (field(i["a_part"]) and field(i["b_part"])) and frozenset((i["a"], i["b"])) not in welded]

    names, _, robot = _state(path)
    module = robot_file(robot)
    welded = {frozenset(w) for w in getattr(module, "WELDED", ())}
    return dict(zip(names, _in_spots(names, job), strict=True))


# --- looking -------------------------------------------------------------------------------------------------------
def pictures(path: Path) -> list[Path]:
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

    return _in_spots([(s, v) for s in names for v in ("front", "iso")], shot)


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
