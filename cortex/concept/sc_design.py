"""A SolidCraft design as a list of commands, and running such a list: what every robot and field file here builds with.

Lengths are written as SolidCraft expressions ("arm / 2", "3 in"), so a shape follows the dimensions it names. x is
forward, y to the robot's left, z up; y = 0 is the plane the side view is drawn on.
"""
import json
import re
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

from cortex.concept import launch

MM = 25.4
SIDE = {"origin": [0, 0, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}


class Failed(Exception):
    """A command SolidCraft refused."""
    def __init__(self, command: str, error: str):
        super().__init__(error)
        self.command = command


@dataclass(frozen=True)
class Move:
    """A move to check: the value of every joint at each of its `points`, expressions of the dimensions. Between two
    points every joint goes in proportion."""
    name: str
    points: list[dict[str, str]]
    skip: dict[tuple[str, str], str] = field(default_factory=dict)     # pairs of parts not compared, and why
    left: str = ""                                          # the spot a piece was left on; then none is carried
    place: str = ""                                         # the spot whose part of the field stands there; "": any


def run(todo: list[tuple[str, dict]], source: Path | None = None, save: Path | None = None) -> list[dict]:
    """Each command's reply. A command that fails stops the run, and nothing is saved."""
    cli = launch.solidcraft()
    if not cli:
        raise RuntimeError("SolidCraft is not installed (or set SOLIDCRAFT_CLI)")
    with tempfile.TemporaryDirectory() as tmp:
        script, out = Path(tmp) / "in.json", Path(tmp) / "out.json"
        script.write_text(json.dumps([{"command": c, "params": p} for c, p in todo]), encoding="utf-8")
        args = [cli, "run", str(script), "--results", "--json-out", str(out)]
        args += ["--in", str(source)] if source else []
        args += ["--save", str(save)] if save else []
        r = launch.launch(args)
        got = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
    if isinstance(got, dict) and got.get("error"):
        raise Failed(got["error"].get("command", ""), got["error"].get("error", ""))
    if r.returncode or not isinstance(got, list):
        raise RuntimeError(f"SolidCraft failed: {(r.stderr or r.stdout).strip()[-600:]}")
    return got


def inches(listed: dict) -> dict[str, float]:
    """The values in a `parameters.list`: lengths in inches, angles in degrees, plain numbers as they are.
    SolidCraft gives every length in mm, also one it shows in inches."""
    return {p["name"]: p["value"] / (MM if p["unit"] in ("mm", "in") else 1) for p in listed["parameters"]
            if p["value"] is not None}


def count(expression: str) -> dict[str, str]:
    """What `parameters.add` has to be told for a plain number, such as how many rollers: else it is taken as mm."""
    return {"unit": ""} if re.fullmatch(r"\s*[-+]?[\d.]+\s*", str(expression)) else {}


def values(dims: dict[str, str]) -> dict[str, float]:
    """The dimensions worked out by SolidCraft, with nothing drawn yet."""
    todo = [("parameters.add", {"name": n, "expression": e, **count(e)}) for n, e in dims.items()]
    return inches(run(todo + [("parameters.list", {"filter": "user"})])[-1])


def joint_key(name: str) -> dict:
    """A joint's name as a motion study wants it. "Ring:2" is the third value of the joint Ring (`loose`)."""
    joint, _, index = name.partition(":")
    return {"joint": joint, **({"index": int(index)} if index else {})}


class Design:
    """Collects commands. `at` has the starting dimensions' values, for what has to be drawn at a number."""

    def __init__(self, at: dict[str, float]):
        self.at, self.todo, self._rules, self._stands = at, [], [], {}

    def add(self, command: str, **params):
        self.todo.append((command, params))

    # --- dimensions
    def text(self, name: str, text: str, comment: str = ""):
        self.add("parameters.add", name=name, expression=text, unit="text", comment=comment)

    def parameter(self, name: str, expression: str, comment: str = "", unit: str | None = None):
        if unit is None and (names := set(re.findall(r"[A-Za-z_]\w*", str(expression)))) and names <= self.counts():
            unit = ""                                   # made of counts only, so a count: how many rows times lanes
        self.add("parameters.add", name=name, expression=expression, comment=comment,
                 **(count(expression) if unit is None else {"unit": unit}))

    def counts(self) -> set[str]:
        """The sizes so far that are plain numbers."""
        return {p["name"] for c, p in self.todo if c == "parameters.add" and p.get("unit") == ""}

    def keep(self, name: str, least: str, most: str, why: str):
        """SolidCraft refuses any change that takes a parameter outside this range, in its window too, and shows
        `why`. A joint would only stop at its limit, without a word."""
        self._rule(why, {"type": "parameter_range", "parameter": name, "minimum": least, "maximum": most})

    def _rule(self, why: str, effect: dict):
        self._rules.append({"id": f"r{len(self._rules) + 1}", "name": why, "condition": {"type": "always"},
                            "effect": effect, "enforce_on_edit": True, "length_unit": "in"})

    def positions(self, names: list[str]):
        """The parameter `show` picks the position the 3D shows; the configuration table lists them by name."""
        self.parameter("show", "1", "the position shown: " + ", ".join(f"{i} = {n}" for i, n in enumerate(names, 1)),
                       "")
        self.names = names
        self.add("config.column", param="show")
        for i, n in enumerate(names, 1):
            self.add("config.row", name=n, values={"show": str(i)}, reply="short")
        self._rule(f"show is a whole number from 1 to {len(names)}",
                   {"type": "allow_parameter_values", "parameter": "show",
                    "expressions": [str(i) for i in range(1, len(names) + 1)]})

    def rules(self):
        """Puts the ranges into the design; after `positions`, because SolidCraft wants a row first."""
        self.add("config.rule", rules=self._rules)

    # --- sketching
    def dimension(self, entities: list, kind: str, value: str | None = None, **more):
        self.add("sketch.dimension", entities=entities, type=kind,
                 **more, **({"value": value} if value else {"driven": True}))

    # --- shapes, each a body of its own name
    def box(self, name: str, x: tuple, y: tuple, z: tuple, color: str):
        """A box from its two ends along each axis."""
        (x0, x1), (y0, y1), (z0, z1) = x, y, z
        self.add("solid.box", corner=[x0, y0, z0], length=f"({x1}) - ({x0})", width=f"({y1}) - ({y0})",
                 height=f"({z1}) - ({z0})", operation="new", body_name=name, name=name)
        self.add("appearance.assign", bodies=[name], color=color)

    def rod(self, name: str, base: tuple, axis: tuple | str, length: str, diameter: str, color: str,
            bore: str | None = None):
        """A round bar from the middle of one end, or a tube with a `bore`."""
        where = {"base": list(base), "axis": axis if isinstance(axis, str) else list(axis), "height": length}
        self.add("solid.cylinder", diameter=diameter, operation="new", body_name=name, name=name, **where)
        if bore:
            self.add("solid.cylinder", diameter=bore, operation="cut", targets=[name], name=f"{name} bore", **where)
        self.add("appearance.assign", bodies=[name], color=color)

    def pipe(self, name: str, a: tuple[str, str], b: tuple[str, str], y: str, diameter: str, color: str):
        """A round bar between two (x, z) points in a plane of constant y."""
        dx, dz = f"(({b[0]}) - ({a[0]}))", f"(({b[1]}) - ({a[1]}))"
        self.rod(name, (a[0], y, a[1]), (f"{dx} / (1 in)", "0", f"{dz} / (1 in)"), f"sqrt({dx} * {dx} + {dz} * {dz})",
                 diameter, color)

    def plate(self, name: str, outline: list[tuple[str, str]], y: tuple[str, str], color: str):
        """A flat plate: its outline in the side view as (x, z) corners, and its two y ends. For anything tilted."""
        # the sketch's own normal is -y
        self.add("sketch.create", plane=SIDE, name=f"{name} outline", offset=f"-(({y[0]}) + ({y[1]})) / 2")
        self.add("sketch.line", points=[list(p) for p in outline], closed=True)
        self.add("sketch.finish")
        self.add("solid.extrude", distance=f"({y[1]}) - ({y[0]})", direction="symmetric", operation="new",
                 body_name=name, name=name)
        self.add("appearance.assign", bodies=[name], color=color)

    # --- parts that move together
    @contextmanager
    def station(self, name: str, spots: list[str]):
        """A part of the field that stands there only at these positions: draw it inside `with`."""
        self.add("component.create", name=name, parent="root", activate=True)
        start = len(self.todo)
        yield
        self.add("component.activate", component="root")
        self.add("occurrence.ground", occurrence=f"{name}:1", grounded=True)
        for command, params in self.todo[start:]:
            if command.startswith("solid."):
                self._stands[params["name"]] = spots

    def stations(self):
        """Which stations stand at which position; after everything is drawn."""
        for feature in self._stands:
            self.add("config.column", feature=feature)
        for n in self.names if self._stands else ():
            self.add("config.row", name=n, reply="short",
                     values={f"suppress:{f}": n not in spots for f, spots in self._stands.items()})

    def loose(self, name: str, fixed: str, moving: str, values: list[str]):
        """`moving` slides anywhere in the side view's plane and turns in it: x and z of its own origin from the
        middle of `fixed`'s, and degrees, nose up. Both have to be where they were drawn: with several in a row, make
        the outermost part's first."""
        o = {"point": [0, 0, 0], "z": [0, -1, 0], "x": [1, 0, 0]}
        self.add("joint.create", type="planar", name=name, flip=True, angle=0, values=values, quiet=True,
                 a={"occurrence": fixed, **o}, b={"occurrence": moving, **o})

    def part(self, name: str, bodies: list[str], ground: bool = False):
        self.add("component.create", name=name, parent="root", activate=False)
        self.add("component.move_bodies", bodies=bodies, component=name)
        if ground:
            self.add("occurrence.ground", occurrence=f"{name}:1", grounded=True)

    def slide_up(self, name: str, fixed: str, moving: str, at: list[float], value: str, travel: str):
        """`moving` slides straight up `fixed` by `value`: only the direction matters, not `at`."""
        up = {"point": at, "z": [0, 0, 1]}
        self.add("joint.create", type="slider", name=name, flip=True, value=value, quiet=True,
                 a={"occurrence": fixed, **up}, b={"occurrence": moving, **up})
        self.add("joint.limits", joint=name, min=0, max=travel, quiet=True)

    def slide_along(self, name: str, fixed: str, moving: str, way: str):
        """`moving` slides forward and down `fixed`, at the angle `way` below level; 0 is where it was drawn. The joint
        sits on a plane at that angle in each part, so it turns when the dimension does."""
        for part in (fixed, moving):
            self.add("component.activate", component=part)
            self.add("construct.plane.at_angle", axis="Y", base="YZ", angle=way, name=f"{name} on {part}")
        self.add("component.activate", component="root")
        self.add("joint.create", type="slider", name=name, quiet=True,
                 a={"occurrence": fixed, "plane": f"{name} on {fixed}"},
                 b={"occurrence": moving, "plane": f"{name} on {moving}"})


def pick(names: list[str]) -> str:
    """The one of these parameters that `show` counts to."""
    text = names[-1]
    for i in range(len(names) - 1, 0, -1):
        text = f"if(eq(show, {i}), {names[i - 1]}, {text})"
    return text
