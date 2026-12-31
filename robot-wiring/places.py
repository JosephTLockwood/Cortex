#!/usr/bin/env python3
"""Where a mounting point or a plug ends up on the robot. Python 3.8 or later, no packages.

  python places.py robot/project electronics.pdh.right_3 chassis.drive_fr.power

Reads the assembly files of a 3D Builds design: their `frame ... = place(...)` and `joint ... = fixed(...)` lines. Points
may use numbers and the `let` numbers of parts such as layout.part. A turning joint counts at its zero. wires.py uses this.
"""
import re
import sys
from pathlib import Path

NAME = r"[A-Za-z_]\w*"


def cross(a, b): return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
def unit(a):
    n = sum(v * v for v in a) ** .5 or 1
    return [v / n for v in a]


def axes(z, x=None):
    """The three directions of a frame, as columns, from its z and a rough x."""
    z = unit(z)
    if x is None or sum(v * v for v in cross(z, x)) < 1e-9:
        x = [1, 0, 0] if abs(z[0]) < .9 else [0, 1, 0]
    k = sum(a * b for a, b in zip(x, z))
    x = unit([a - k * b for a, b in zip(x, z)])
    return [x, cross(z, x), z]


def turn(r, v): return [sum(r[k][i] * v[k] for k in range(3)) for i in range(3)]
def then(a, b):
    """First b, then a. A place is (directions, origin)."""
    return [turn(a[0], c) for c in b[0]], [p + q for p, q in zip(turn(a[0], b[1]), a[1])]
def undo(a):
    r = [[a[0][k][i] for k in range(3)] for i in range(3)]
    return r, [-v for v in turn(r, a[1])]


WORLD = ([[1, 0, 0], [0, 1, 0], [0, 0, 1]], [0, 0, 0])


class Design:
    def __init__(self, folder):
        self.folder, self.known = Path(folder), {}

    def number(self, text, lets, uses):
        def other(m):
            f = uses.get(m[1])
            v = self.read(f)["lets"].get(m[2]) if f else None
            if v is None:
                raise ValueError("no number " + m[0])
            return "(%r)" % (v,)
        t = re.sub(r"(?<=[\d.)])\s*(mm|deg)\b", "", text)
        t = re.sub(r"(?<=[\d.)])\s*in\b", "*25.4", t)
        t = re.sub(r"\b(%s)\.(%s)\b" % (NAME, NAME), other, t)
        t = re.sub(r"\b%s\b" % NAME, lambda m: "(%r)" % (lets[m[0]],) if m[0] in lets else "?", t)
        if not re.fullmatch(r"[\d\s.+\-*/(),\[\]e]*", t) or "**" in t:
            raise ValueError("can't work out " + text.strip())
        return eval(t, {"__builtins__": {}})  # only digits, brackets and + - * / are left

    def read(self, name):
        if name in self.known:
            return self.known[name]
        d = self.known[name] = {"lets": {}, "uses": {}, "frames": {}, "joints": []}
        name, *given = name.split("|")  # "tube.part|length=300": a file with some of its numbers set
        given = {k: float(v) for k, v in (g.split("=") for g in given)}
        f = self.folder / (name + ".txt")
        if not f.exists():
            return d
        text = re.sub(r"//[^\n]*", "", f.read_text(encoding="utf-8", errors="replace"))
        if name.endswith(".step"):
            return d
        for m in re.finditer(r"^\s*use (%s) = (?:part|assembly)\(\"([^\"]+)\"" % NAME, text, re.M):
            d["uses"][m[1]] = m[2]
        for m in re.finditer(r"^\s*use (%s) = (?:part|assembly)\(\"([^\"]+)\" *,([^\n]*)\)" % NAME, text, re.M):
            for k, v in re.findall(r"\b(%s): *([^,\[\]]+)" % NAME, m[3]):
                try:
                    d["uses"][m[1]] += "|%s=%r" % (k, float(self.number(v, d["lets"], d["uses"])))
                except Exception:
                    pass
        for m in re.finditer(r"^\s*(?:let (%s) =|param (%s)\s*:\s*\w+ =) *([^\n]*)" % (NAME, NAME), text, re.M):
            try:
                d["lets"][m[1] or m[2]] = given[m[2]] if m[2] in given else self.number(re.split(r" in |\"", m[3])[0], d["lets"], d["uses"])
            except Exception:
                pass
        for m in re.finditer(r"^\s*frame (%s) = place\((.*)\)\s*$" % NAME, text, re.M):
            v = {}
            for k in ("origin", "z", "x"):
                q = re.search(r"\b%s: *(\[[^\]]*\])" % k, m[2])
                if q:
                    try:
                        v[k] = self.number(q[1], d["lets"], d["uses"])
                    except Exception as e:
                        v["error"] = str(e)
            d["frames"][m[1]] = v
        for m in re.finditer(r"^\s*joint %s = \w+\(([\w.]+) *, *([\w.]+)([^\n]*)" % NAME, text, re.M):
            d["joints"].append((m[1], m[2], "same_way: true" in m[3]))
        return d

    def frame(self, file, name):
        if name == "world":
            return WORLD
        v = self.read(file)["frames"].get(name)
        if v is None:
            raise KeyError("%s has no frame %s with a written place" % (file, name))
        if "error" in v or "origin" not in v or "z" not in v:
            raise ValueError("%s, frame %s: %s" % (file, name, v.get("error", "needs an origin and a z")))
        return axes(v["z"], v.get("x")), list(v["origin"])

    def inside(self, file):
        """Where each part of one assembly sits in it."""
        d = self.read(file)
        if "at" in d:
            return d["at"]
        at = d["at"] = {}
        jointed = {b.split(".")[0] for _, b, _ in d["joints"]} | {a.split(".")[0] for a, _, _ in d["joints"]}
        if d["uses"]:
            first = next(iter(d["uses"]))
            if first not in {b.split(".")[0] for _, b, _ in d["joints"]}:
                at[first] = WORLD

        def where(ref):
            head = ref.split(".")
            if len(head) == 1:
                return self.frame(file, ref)
            return then(at[head[0]], self.deep(d["uses"][head[0]], head[1:]))
        todo = list(d["joints"])
        while todo:
            left = []
            for a, b, same in todo:
                for one, two in ((a, b), (b, a)):
                    h, g = one.split("."), two.split(".")
                    if len(g) > 1 and g[0] not in at and (len(h) == 1 or h[0] in at):
                        t = where(one)
                        mine = self.deep(d["uses"][g[0]], g[1:])
                        if not same:  # face to face: z turned round, the same x
                            t = ([t[0][0], [-v for v in t[0][1]], [-v for v in t[0][2]]], t[1])
                        at[g[0]] = then(t, undo(mine))
                        break
                else:
                    left.append((a, b, same))
            if len(left) == len(todo):
                break
            todo = left
        for u in d["uses"]:
            if u not in jointed:
                at.setdefault(u, WORLD)
        return at

    def deep(self, file, path):
        if len(path) == 1:
            return self.frame(file, path[0])
        d = self.read(file)
        if path[0] not in d["uses"]:
            raise KeyError("%s has no part %s" % (file, path[0]))
        at = self.inside(file)
        if path[0] not in at:
            raise KeyError("%s: no joint holds %s" % (file, path[0]))
        return then(at[path[0]], self.deep(d["uses"][path[0]], path[1:]))

    def port(self, ref, root="main.asm"):
        """{at, out, x} of a frame such as electronics.pdh.right_3, in the whole robot."""
        r, o = self.deep(root, ref.split("."))
        tidy = lambda v: [round(c, 4) + 0.0 for c in v]
        return {"at": tidy(o), "out": tidy(r[2]), "x": tidy(r[0])}


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    design = Design(sys.argv[1])
    for ref in sys.argv[2:]:
        try:
            p = design.port(ref)
            print("%s  at %s  out %s  x %s" % (ref, p["at"], p["out"], p["x"]))
        except (KeyError, ValueError) as e:
            print("%s: %s" % (ref, e.args[0]))
