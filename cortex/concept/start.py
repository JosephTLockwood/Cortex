"""From a rough robot to the start of a real mechanism, with no size typed twice (docs/plan.md, step 8b).

    uv run python -m cortex.concept.start new --game <id> --idea <name> --name my_arm [--parts "Arm part"]
    uv run python -m cortex.concept.start make my_arm [--out FOLDER]        # the design, laser files, parts list
    uv run python -m cortex.concept.start make my_arm --pockets [rib=0.2in] # the same as a copy with lighter plates
    uv run python -m cortex.concept.start make my_arm --again FILE.sc       # a pocketed one, after a changed size
    uv run python -m cortex.concept.real_check my_arm FOLDER/my_arm.sc

`new` writes `robots/<name>.py` in the work folder: every size of the rough robot with what it is, each moving part, the
joints where the rough robot has them, its positions, and the chassis to check against. It draws no part of the
mechanism: nobody's rough shapes go into a real design, only their sizes. The plates and the kit's joints go in at the
marked place. The sizes are read from the idea file each time, so a change there reaches the real design at its next
`make`.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import keyword
import re
import sys
import textwrap
from pathlib import Path

from cortex import paths
from cortex.concept import kit, pack, real_check, robot_shapes, side_view, stack_view
from cortex.concept.kit import ROOM, Kit
from cortex.concept.sc_design import MM, inches, run

CHASSIS = ("frame_front", "frame_side", "rail_short", "frame_bottom", "bumper", "bumper_bottom", "bumper_height",
           "module_in", "module_low", "module_top", "wheel_in", "pan_corner")
PICK = re.compile(r"eq\(show, (\d+)\), ([^,()]+)")


# ------------------------------------------------------------------------------------- what a started mechanism calls
def rough(idea: tuple[str, str]) -> dict[str, dict]:
    """Every size of a rough robot, dimensions and worked out ones: name: value (inches, degrees), unit, what it is."""
    game, name = idea
    one = side_view.load(pack.GAMES / game / f"{name}.yaml", game)
    named = [(c, p) for c, p in side_view.commands(one) if c == "parameters.add"]
    listed = run([*named, ("parameters.list", {"filter": "user"})])[-1]
    value, what = inches(listed), {p["name"]: p.get("comment", "") for _, p in named}
    unit = {"mm": "in", None: ""}
    return {p["name"]: {"value": round(value[p["name"]], 4), "unit": unit.get(p["unit"], p["unit"]),
                        "what": what[p["name"]]} for p in listed["parameters"] if p["name"] in value}


def begin(idea: tuple[str, str], shared: list[str], dims: dict[str, tuple[str, str]], values: dict[str, float] | None,
          parts: list[str]) -> Kit:
    """A kit with the rough robot's sizes and the mechanism's own, its parts still empty. `values`: a design's sizes as
    they are now, instead."""
    if values is None:
        found = rough(idea)
        if gone := [n for n in shared if n not in found]:
            raise side_view.Refused(f"The rough robot {idea[1]} no longer has: {', '.join(gone)}.")
        take = {n: (f"{found[n]['value']} {found[n]['unit']}".strip(), f"from the rough robot, {idea[1]}")
                for n in shared}
    else:
        take = dict.fromkeys(shared, ("0", ""))
    k = Kit({**take, **dims}, values)
    for name in ("Room", "Frame", *parts):
        k.add("component.create", name=name, parent="root", activate=False, grounded=name in ("Room", "Frame"))
    return k


def chassis(k: Kit, under: bool = False):
    """The rails, modules and bumpers that are there already, in "Room": to check against, never in the parts list."""
    if any(n not in k.v for n in CHASSIS):
        return
    first = len(k.todo)
    robot_shapes.chassis(k, under)
    made = [p["body_name"] for _, p in k.todo[first:] if p.get("operation") == "new"]
    k.add("component.move_bodies", bodies=made, component="Room")
    k.add("component.metadata.set", component="Room", bom_type="reference")
    k.add("appearance.assign", bodies=made, color=ROOM, opacity=0.25)


def make(mechanism, name: str, out: Path, lib: Path, sizes: dict[str, float] | None = None,
         like: Path | None = None) -> Kit:
    """A mechanism's design with its bought parts, the flat parts' files and the parts list, in the folder `out`.
    `like`: with the sizes that this design has now, typed in SolidCraft or not, and its pockets cut again."""
    out.mkdir(parents=True, exist_ok=True)
    plates, whole = out / f"{name}_plates.sc", out / f"{name}.sc"
    new = {"sizes": sizes} if sizes else {}
    run(redrawn(mechanism, like) if like else mechanism.build(**new).todo, None, plates)
    k = kit.fit(mechanism.build, plates, whole, lib, mechanism.REST, getattr(mechanism, "SET_UP", None))
    plates.unlink()
    if k.flat:
        files = kit.lasers(k, whole, out / "laser", mechanism.REST)
        k.problems += kit.misread(k, files)
        k.notes += real_check.lighter(k, files)
    if k.bom["rows"]:
        kit.parts_list(k, out / "parts.csv")
    if any(p.family in real_check.SHAFTS for p in k.items):
        stack_view.write(k, name, out / "shafts.html")
    return k


def settings(given: list[str] | None):
    """What `--pockets` was given, such as rib=0.2in: kits made inside this get pockets. None: they don't."""
    if given is None:
        return contextlib.nullcontext()
    pairs = [g.partition("=") for g in given]
    if odd := [n for n, _, v in pairs if n not in kit.POCKETS or not v]:
        raise side_view.Refused(f"No such pocket setting: {', '.join(odd)}. There are: {', '.join(kit.POCKETS)}, each "
                                "written as rib=0.2in.")
    return kit.lighter(**{n: v for n, _, v in pairs})


def redrawn(mechanism, design: Path) -> list[tuple[str, dict]]:
    """The commands that draw a mechanism again with every size as this design has it."""
    *_, listed = run([("parameters.change", {"changes": mechanism.REST}), ("parameters.list", {"filter": "user"})],
                     design)
    old = {p["name"]: p for p in listed["parameters"] if not p["name"].startswith("pockets_")}
    k = mechanism.build({n: v for n, v in inches(listed).items() if n in old})
    named = [(c, p) for c, p in k.todo if c == "parameters.add" and p["name"] not in old]
    sizes = [("parameters.add", {"name": n, "expression": p["expression"], "comment": p.get("comment") or "",
                                 **({} if p["unit"] in ("mm", "in", "deg") else {"unit": p["unit"] or ""})})
             for n, p in old.items()]
    return [*sizes, *named, *((c, p) for c, p in k.todo if c != "parameters.add")]


# --------------------------------------------------------------------------------------------- writing the start file
def _flat(commands: list) -> list:
    """The same rough robot with every joint at 0, as its parts were drawn."""
    out = []
    for c, p in commands:
        if c == "joint.create":
            p = dict(p)
            if p["type"] == "planar":
                p["values"] = [*p["values"][:2], "0 deg"]
            elif "value" in p:
                p["value"] = "0 deg" if p["type"] == "revolute" else "0 in"
        out.append((c, p))
    return out


def _word(text: str) -> str:
    word = re.sub(r"\W+", "_", text.lower()).strip("_")
    return word if word and not (word[0].isdigit() or keyword.iskeyword(word)) else f"p_{word}"


def _place(how: dict, at: list[float], commands: list, sizes: dict[str, dict]) -> tuple[str, str]:
    """Where a hinge is, forward and up, in the rough robot's own words when it has them, so that it follows them."""
    if how["type"] == "planar":
        return str(how["values"][0]), str(how["values"][1])
    if sketch := how["a"].get("sketch"):
        after = commands[next(i for i, (_, p) in enumerate(commands) if p.get("name") == sketch):]
        x, z = next(p["center"] for c, p in after if c == "sketch.circle.center")
        return str(x), str(z)
    same = [[n for n, s in sizes.items() if s["unit"] == "in" and abs(s["value"] - v) < 0.0006] for v in at[::2]]
    pairs = [(a, b) for a in same[0] for b in same[1] if a.endswith("_x") and b != a and b.startswith(a[:-1])]
    return pairs[0] if len(pairs) == 1 else (f"{at[0]:.4f} in", f"{at[2]:.4f} in")


def _used(commands: list, field: tuple[str, ...]) -> set[str]:
    """Every word in what draws the robot itself: the sizes that are worth taking over. The field's are not."""
    theirs = {b for c, p in commands if c == "component.move_bodies" and p["component"] in field for b in p["bodies"]}
    words = set()
    for c, p in commands:
        about = {p.get("body_name"), *(p.get("targets") or ()), *(p.get("bodies") or ())} - {None}
        if not c.startswith("parameters.") and not (about and about <= theirs):
            words |= {*re.findall(r"[A-Za-z_]\w*", str(p))}
    return words


def _rows(first: str, items: list[str], last: str) -> str:
    """Python that fits the page: all on one line, or one item a line."""
    one = first + ", ".join(items) + last
    return one if len(one) < 119 else first + "\n" + "".join(f"    {i},\n" for i in items) + last


def text(game: str, idea: str, parts: list[str] | None = None) -> str:
    """The start file for a rough robot. `parts`: which of its moving parts the mechanism has; else all of them."""
    one = side_view.load(pack.GAMES / game / f"{idea}.yaml", game)
    robot, commands = side_view.robot_file(one.robot), side_view.commands(one)
    joints, tree = run([*_flat(commands), ("joint.list", {}), ("component.list", {})])[-2:]
    names = {c["id"]: c["name"] for c in tree["components"]}
    of = {o["id"]: names[o["component"]] for c in tree["components"] for o in c["children"]}
    sizes, spots = rough((game, idea)), list(one.spots)
    asked = {p["name"]: p for c, p in commands if c == "joint.create"}
    fixed = {p["occurrence"].removesuffix(":1") for c, p in commands if c == "occurrence.ground"}
    pieces = set(side_view.pieces(robot).values())
    moving = [j for j in joints["joints"] if of[j["b"]] not in pieces]
    if parts and (odd := [p for p in parts if p not in {of[j["b"]] for j in moving}]):
        there = ", ".join(sorted({of[j["b"]] for j in moving}))
        raise side_view.Refused(f"{idea} has no moving part {', '.join(odd)} (it has: {there}).")
    kept = [j for j in moving if not parts or of[j["b"]] in parts]

    # joints that never move alone: the robot file says which, or doesn't say how it moves at all
    together = getattr(robot, "TOGETHER", ()) if hasattr(robot, "moves") else [j["name"] for j in kept]
    lines, now, poses, moves, notes = [], {}, {s: {} for s in spots}, [], []
    for j in kept:
        on, part, spin = of[j["a"]], of[j["b"]], j["type"] in ("revolute", "planar")
        if on in fixed or (parts and on not in parts):
            if on not in fixed:
                notes.append(f"{part} is carried by {on} in the rough robot, which is not in this file")
            on = "Frame"
        size, how = f"{_word(j['name'])}_now", asked[j["name"]]
        value = how["values"][2] if j["type"] == "planar" else how.get("value", "0 in")
        now[size] = ("0 deg" if spin else "0 in", f"{part} on {on}: where the joint {j['name']} is now")
        picks = {int(i): v.strip() for i, v in PICK.findall(value)}
        last = re.sub(r".*,", "", value).strip(" )") if picks else value
        half = value.endswith("/ 2") and bool(picks)
        for i, s in enumerate(spots, 1):
            v = picks.get(i, re.sub(r"\).*", "", last) if picks else last)
            poses[s][size] = f"{v} / 2" if half else v
        at = [v / MM for v in (j["frame_a"] if j["type"] != "planar" else j["frame_b"])["origin"]]
        axis = max(range(3), key=lambda q, j=j: abs(j["frame_a"]["z"][q]))
        if spin and axis == 1:
            x, z = _place(how, at, commands, sizes)
            if not any(n in sizes for n in re.findall(r"[A-Za-z_]\w*", f"{x} {z}")):
                notes.append(f"the middle of {j['name']} is a number here: the rough robot has no one name for it")
            lines.append(f'    k.hinge("{j["name"]}", "{on}", "{part}", ("{x}", "{z}"), "{size}")')
        else:
            lines.append(f'    k.move("{j["name"]}", "{"revolute" if spin else "slider"}", "{on}", "{part}", '
                         f'{[round(v, 4) for v in at]}, {[round(v, 4) for v in j["frame_a"]["z"]]}, "{size}")')
        ends = [poses[s][size] for s in spots]
        if spin and j["name"] not in together and all(e in sizes for e in ends):
            low, high = (f(ends, key=lambda e: sizes[e]["value"]) for f in (min, max))
            if sizes[low]["value"] < sizes[high]["value"]:
                moves.append((part, j["name"], low, high))
    if not now:                                              # nothing moves: one harmless size to set instead
        now["plate_t"] = ("0.25 in", "every plate")
        poses = {"as drawn": {"plate_t": "0.25 in"}}
    if len([j for j in kept if j["name"] in together]) > 1:
        notes.append(f"nothing says that {', '.join(j['name'] for j in kept if j['name'] in together)} may move alone, "
                     "so they are not in MOVES. Joints that only move together: give them one size, and WAY = (that "
                     "size, from, to), as in bumper_intake.py")
    words = _used(commands, robot.FIELD.PARTS)
    names = [n for n in sizes if n != "show" and n in words]
    more = [n for n in sizes if n != "show" and n not in words]
    under = not any(p.get("body_name") == "Belly pan" for _, p in commands)
    shown = "\n".join(f'    "{n}",'.ljust(28) + f"# {sizes[n]['value']:g} {sizes[n]['unit']}".rstrip()
                      + (f": {sizes[n]['what']}" if sizes[n]["what"] else "") for n in names)
    shown = "\n".join(line if len(line) < 119 else line[:115] + "..." for line in shown.splitlines())
    own = "" if "plate_t" in now else "".join(f'    "{n}": ("{v}", "{what}"),\n' for n, (v, what) in now.items())
    group = [of[j["b"]] for j in kept]
    q = json.dumps
    posed = _rows("POSES = {", [f"{q(s)}: {q(p)}" for s, p in poses.items()], "}")
    turns = _rows("MOVES = [", [f"({', '.join(q(v) for v in m)})" for m in moves], "]")
    rest = _rows("REST = {", [f"{q(n)}: {q(v)}" for n, (v, _) in now.items()], "}")
    others = "\n".join(textwrap.wrap(f"It has these too: {', '.join(more)}." if more else "", 116, initial_indent="# ",
                                     subsequent_indent="# "))
    order = "\n".join(lines[::-1] if len(lines) > 1 else lines)
    warn = "".join("\n".join(textwrap.wrap(f"NOTE: {n}.", 116, initial_indent="# ", subsequent_indent="# ")) + "\n"
                   for n in dict.fromkeys(notes))
    return f'''"""A real mechanism, started from the rough robot "{idea}" of {game} ({robot.TITLE}).

    uv run python -m cortex.concept.start make THIS_FILE
    uv run python -m cortex.concept.real_check THIS_FILE FILE.sc

x is forward, y to the left, z up. Every part is drawn where it is with all joints at 0; the joints move it. Look at
arm_drive.py and bumper_intake.py for finished ones, and at kit.py for the joints that bring their own hardware.
"""
from cortex.concept import start
from cortex.concept.kit import Kit

ROUGH = ("{game}", "{idea}")
# Read from the rough robot each time this is built, never typed here. Take out what isn't used.
{others}
SHARED = [
{shown}
]
# The mechanism's own sizes. name: (expression, what it is)
DIMS = {{
    "plate_t": ("0.25 in", "every plate"),
{own}}}
{rest}
{posed}
# What real_check turns all the way: part, its joint, from, to
{turns}
{warn}

def build(values: dict[str, float] | None = None) -> Kit:
    k = start.begin(ROUGH, SHARED, DIMS, values, {json.dumps(group)})
    start.chassis(k{", under=True" if under else ""})

    # --- our plates and tubes: k.sheet, k.disc, k.tube
    # --- the joints between them: k.bolt, k.tube_end, k.dead_axle, k.stub, k.planetary, k.line, k.chain, k.belt ...
    # --- the parts list: k.own(part, name, bodies, number, description), after every hole is drilled

    # the outermost first: each is made while what carries it is still where it was drawn
{order}
    return k
'''


def new(game: str, idea: str, name: str, parts: list[str] | None = None) -> Path:
    """Writes the start file into the work folder's `robots/`. Never over a file that is there."""
    if not name.isidentifier() or keyword.iskeyword(name):
        raise side_view.Refused(f"{name!r} can't be a file's name here: letters, digits and _, not a digit first.")
    file = paths.WORK / "robots" / f"{name}.py"
    if file.exists() or (Path(__file__).parent / f"{name}.py").exists():
        raise side_view.Refused(f"There is already a file {name}.py. Pick another name.")
    made = text(game, idea, parts).replace("THIS_FILE", name)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(made, encoding="utf-8")
    return file


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="start", description="A real mechanism from a rough robot")
    sub = p.add_subparsers(dest="what", required=True)
    a = sub.add_parser("new", help="write the start file")
    for n in ("game", "idea", "name"):
        a.add_argument(f"--{n}", required=True)
    a.add_argument("--parts", nargs="+", help="only these moving parts of the rough robot")
    b = sub.add_parser("make", help="the design with its bought parts, laser files and parts list")
    b.add_argument("name")
    b.add_argument("--out", type=Path)
    b.add_argument("--pockets", nargs="*", metavar="SETTING=SIZE",
                   help=f"lighter plates, in a folder of its own; settings: {', '.join(kit.POCKETS)}")
    b.add_argument("--again", type=Path, metavar="FILE.sc", help="with this design's sizes, its pockets cut again")
    a = p.parse_args(argv)
    try:
        if a.what == "new":
            file = new(a.game, a.idea, a.name, a.parts)
            print(f"{file}\nIts sizes, moving parts, joints and positions are in. Next: its plates, at the marked "
                  "place.")
            return 0
        real = paths.WORK / ".cache" / "real"
        out = a.out or (a.again.parent if a.again else real / (a.name if a.pockets is None else f"{a.name}_pockets"))
        with settings(a.pockets):
            k = make(side_view.robot_file(a.name), a.name, out, real / "lib", like=a.again)
    except side_view.Refused as e:
        print(e)
        return 1
    print("\n".join([*k.boxes, *(n for n in k.notes if "pocket" in n),
                     *(f"FIX: {b}" for b in k.problems)]) or "nothing to fix")
    print(f"{out / f'{a.name}.sc'}: {len(k.flat)} flat parts of ours, {len(k.items)} bought parts")
    return 1 if k.problems else 0


if __name__ == "__main__":
    sys.exit(main())
