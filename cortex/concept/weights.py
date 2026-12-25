"""An idea's weights, motors and rollers for the quick sums (cortex/calc/quick.py): the `weights` part of its file.

    found = weights.sums(path, game, sizes)     `sizes`: every size worked out, inches and degrees; None: no weights yet

    weights:                        # every weight, gearing and current is a GUESS until it is weighed or looked up
      also: ../robot_weights.yaml   # what every robot has (frame, battery, bumpers); a name here wins, `null` drops it
      lumps:                        # what weighs something: light, likely, heavy in pounds, and where its middle is
        arm: {what: the arm, lb: [9, 14, 20], x: hinge_x + 11 in * cos(tip), z: hinge_z + 11 in * sin(tip)}
        held: {what: two rings, lb: [0.9, 1, 1.2], x: 4 in, z: 9 in, in_rules: false}
      joints:                       # what a motor moves. `amps`: each motor's limit
        tip: {what: the arm, from: hold_angle, to: amp_angle, motor: Kraken X60, count: 1, ratio: 84.4, amps: 60}
        rise: {what: the lift, from: 0 in, to: up, radius: 0.75 in, motor: Kraken X60, count: 2, ratio: 9, amps: 60}
      poses:                        # where the joints are when it drives; the first is at rest
        driving: {tip: hold_angle}
        amp: {tip: amp_angle}
      rollers:                      # `needs`: how fast its surface has to go
        intake: {what: the intake, motor: Kraken X44, ratio: 2, across: 1.5 in, needs: 15 ft/s}

`x` is forward from the robot's middle, `z` up from the floor. They are formulas of the idea's sizes and of the joints'
names, so they follow both. Never weigh the drawn blocks: list the real parts and add about 40 % for screws and brackets.

- Several pieces, two kinds of piece, a second arm: more lumps, more joints. `in_rules: false`: not in the rules' weight.
- Links that fold: give the joint `at: <spot>_turn`, where it is at each position of the idea, and the lump
  `along: <the joint>`. Then `<spot>_ax` in its x and z is that size at each position, with a smooth way in between.
- A climb: a joint with `lifts_robot: true` carries everything up. Leave it out of the poses: a joint that a pose
  doesn't name is at its `from`.
- `with: {rise: up}` in a joint: where the others are while it moves; else as in the first pose.
- `seconds: 0.5`: how long its move may take; else the usual (quick.py).
"""
import re
from pathlib import Path

from cortex.calc import quick
from cortex.concept import goals, pack, side_view

PARTS = ("lumps", "joints", "poses", "rollers")
KEYS = {"lumps": ({"lb", "x", "z"}, {"what", "in_rules", "along"}),
        "joints": ({"from", "to", "motor", "count", "ratio", "amps"},
                   {"what", "radius", "seconds", "at", "with", "lifts_robot"}),
        "rollers": ({"motor", "ratio", "across", "needs"}, {"what"})}      # what each has to have, and may have
SPOT = "<spot>"


class Wrong(ValueError):
    """The weights can't be used as they are written."""


def raw(path: Path) -> dict:
    """The weights as written, over those of the idea's `shared` file and of every file named in `also`."""
    data = side_view.yaml_file(path)
    out = raw(path.parent / data["shared"]) if "shared" in data else {}
    mine = data.get("weights") or {}
    for more in ([raw(path.parent / mine["also"])] if "also" in mine else []) + [mine]:
        for k, v in more.items():
            out[k] = {**out.get(k, {}), **v} if k in PARTS else v
    return out


def _checked(data: dict) -> dict:
    """Without what is dropped (`null`); says what is missing or misspelt."""
    out = {k: v for k, v in data.items() if k != "also"}
    if odd := out.keys() - {*PARTS, "most", "wheels"}:
        raise Wrong(f"weights: unknown word {', '.join(sorted(odd))}")
    for part in PARTS:
        out[part] = {n: d for n, d in out.get(part, {}).items() if d is not None}
        for n, d in out[part].items() if part in KEYS else ():
            must, may = KEYS[part]
            bad = [f"no `{k}`" for k in sorted(must - d.keys())]
            if bad := bad + [f"unknown word `{k}`" for k in sorted(d.keys() - must - may)]:
                raise Wrong(f"weights, {part}, {n}: {'; '.join(bad)}")
    if not out["lumps"] or not out["poses"]:
        raise Wrong("weights: it needs at least one lump and one pose")
    return out


def sums(path: Path, game: str, sizes: dict[str, float], root: Path = pack.GAMES) -> list[quick.Sum] | None:
    """The quick sums at these sizes, `what` in the file's words."""
    if not (data := raw(path)):
        return None
    data, found = _checked(data), {e.where: e for e in pack.entries(game, root)[0]}
    spots = list(side_view.yaml_file(path)["spots"])
    at = {n: float(v) for n, v in sizes.items()}
    if both := data["joints"].keys() & at.keys():
        raise Wrong(f"weights: a joint and a size are both called {', '.join(both)}; rename the joint")

    def work(text, more: dict[str, float] | None = None) -> float:
        try:
            return float(goals.formula(goals._text(text, found), {**at, **(more or {})}))
        except (NameError, SyntaxError, KeyError, TypeError) as e:
            raise Wrong(f"weights: {text!r} can't be worked out: {e}") from None

    def each(text) -> list[float]:
        return [work(str(text).replace(SPOT, s)) for s in spots]

    start = {n: work(d["from"]) for n, d in data["joints"].items()}
    climbs = [n for n, d in data["joints"].items() if d.get("lifts_robot")]

    def lump(name: str, d: dict) -> quick.Lump:
        if (along := d.get("along")) is not None:
            if "at" not in data["joints"].get(along, {}):
                raise Wrong(f"weights, lumps, {name}: joint {along!r} has no `at`")
            way = quick.through(along, each(data["joints"][along]["at"]),
                                list(zip(each(d["x"]), each(d["z"]), strict=True)))
        else:
            def way(pose):
                return work(d["x"], pose), work(d["z"], pose)

        def where(pose):
            x, z = way(pose)
            return x, z + sum(pose[c] for c in climbs)
        return quick.Lump(d.get("what", name), tuple(map(float, d["lb"])), where, d.get("in_rules", True))

    joints = [quick.Joint(n, start[n], work(d["to"]), d["motor"], d["count"], d["ratio"], d["amps"],
                          work(d["radius"]) if "radius" in d else None, d.get("seconds"),
                          others={**start, **{o: work(v) for o, v in d["with"].items()}} if "with" in d else {})
              for n, d in data["joints"].items()]
    poses = {p: {**start, **{n: work(v) for n, v in (d or {}).items()}} for p, d in data["poses"].items()}
    rollers = [quick.Roller(d.get("what", n), d["motor"], d["ratio"], work(d["across"]), _feet(d["needs"], work))
               for n, d in data["rollers"].items()]
    wheels = {"wheels": (-work(data["wheels"]), work(data["wheels"]))} if "wheels" in data else {}
    most = work(data["most"]) if "most" in data else float("inf")
    lumps = [lump(n, d) for n, d in data["lumps"].items()]
    return quick.sums(lumps, joints, poses, rollers, most=most, **wheels)


def _feet(text, work) -> float:
    """A speed in feet per second. `1.2 * exit_speed` counts as inches in one second."""
    m = re.fullmatch(r"\s*([\d.]+)\s*ft/s\s*", str(text))
    return float(m[1]) if m else work(text) / 12


def called(path: Path) -> dict[str, str]:
    """Each joint's name: what it is, for who reads the sums."""
    return {n: d.get("what", n) for n, d in raw(path).get("joints", {}).items() if d}
