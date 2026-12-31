"""Turn a manufacturer's CAD file into a part that is ready to place in a 3D Builds design.

Used by `frcparts.py add`, and `get` for the colors. It never redraws a shape:

- Parasolid files are translated to STEP (xt_step.py).
- Every body gets a color (step_paint.py): the one that fits.json holds for that file, else the manufacturer's own, else
  the usual color of that kind of part (part_colors.py).
- A small assembly beside the STEP file names its mounting points: both ends and the middle of its axis, its largest
  flat side, its holes. They were measured from the manufacturer's file, and are kept in fits.json by its address.
- Tube and shaft get a part file that cuts the manufacturer's own stock to any length.
"""
import json
import re
from pathlib import Path

import part_colors
import step_paint
import xt_step

HERE = Path(__file__).resolve().parent


def fits():
    f = HERE / "fits.json"
    return json.loads(f.read_text(encoding="utf-8"))["files"] if f.exists() else {}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_") or "part"


def step_text(path, fit, title="", by=""):
    """(STEP text ready to import, where its colors come from, notes)

    Every body leaves here with a color. In this order: the colors that fits.json holds for this very file, the
    manufacturer's own, and for a file that nobody has looked at yet, the usual color of that kind of part."""
    fit, notes = fit or {}, []
    text = path.read_text(encoding="latin-1")
    if path.suffix.lower() == ".x_t":
        text, missed = xt_step.convert(text, path.stem)
        notes += ["Translated from the manufacturer's Parasolid file, same shapes"] + missed
    p, usual = fit.get("paint"), part_colors.usual(title, by)
    if p:
        if (p.get("bodies") or p.get("faces")) and path.stat().st_size != fit["bytes"]:
            notes.append("The manufacturer changed this file since its colors were set, so look at them")
            p = {"color": p["color"]} if not step_paint.has_colors(text) else None
    elif not step_paint.has_colors(text):
        p = {"color": usual}
    if p:
        colors = "set by us, because the manufacturer's file has none" + (" of its own" if step_paint.has_colors(text) else "")
        text = step_paint.paint(step_paint.strip(text), p["color"], p.get("bodies"), p.get("faces"))
    else:
        colors = "the manufacturer's"
        if fit.get("recolor"):
            text = step_paint.recolor(text, fit["recolor"])
            colors = "the manufacturer's, but we swapped a placeholder color"
        text = step_paint.spread(text)
    if step_paint.bare(text):
        text = step_paint.fill(text, usual)
        colors += ", and ours on bodies without one"
        left = step_paint.bare(text)
        if left:
            notes.append("%d bodies still have no color" % len(left))
    if fit.get("note"):
        notes.append(fit["note"])
    return text, colors, notes


def across(z):
    """A tidy x direction at a right angle to z: the file's own x, y or z if one fits."""
    i = min(range(3), key=lambda k: (abs(z[k]) > 1e-6, k))
    x = [float(k == i) - z[i] * z[k] for k in range(3)]
    n = sum(v * v for v in x) ** .5
    return [v / n for v in x]


def back(z):
    return [-v if v else 0.0 for v in z]


def frames(fit):
    """{name: (origin, z, x, what it is)}. z points out of the part."""
    out = {}
    if not fit:
        return out
    for name, f in (fit.get("frames") or {}).items():
        out[name] = (f["at"], f["z"], f.get("x") or across(f["z"]), f["what"])
    a = fit.get("axis")
    if a:
        z = a["dir"]

        def on(t):
            w = sum(p * q for p, q in zip(a["at"], z))
            return [p + (t - w) * q for p, q in zip(a["at"], z)]
        out.setdefault("low", (on(a["lo"]), back(z), across(z), "one end of the main axis"))
        out.setdefault("high", (on(a["hi"]), z, across(z), "the other end of the main axis"))
        out.setdefault("middle", (on((a["lo"] + a["hi"]) / 2), z, across(z), "the middle of the main axis"))
    f = fit.get("flat")
    if f:
        out.setdefault("flat", (f["at"], f["out"], across(f["out"]), "the middle of the largest flat side"))
    n = 0
    for h in fit.get("holes") or []:
        for at in h["at"]:
            n += 1
            out["hole_%d" % n] = (at, h["along"], across(h["along"]), "%g mm hole" % h["d"])
    return out


def told(fit):
    """What the mounting points are, with numbered ones on one line."""
    out = {}
    for name, f in frames(fit).items():
        m = re.fullmatch(r"(.*)_(\d+)", name)
        if name.startswith("hole_"):
            continue
        if m and m[2] != "1" and (m[1] + "_1") in out:
            out[m[1] + "_1"] = out[m[1] + "_1"].split(" (to ")[0] + " (to %s)" % name
        else:
            out[name] = f[3]
    return out


def num(v):
    s = "%.4f" % v
    return (s.rstrip("0").rstrip(".") if "." in s else s).replace("-0", "0") if abs(v) < 5e-5 else s.rstrip("0").rstrip(".")


def vec(v, unit=""):
    return "[" + ", ".join(num(c) + (unit if num(c) != "0" else "") for c in v) + "]"


def owned(by):
    return by + ("'" if by.endswith("s") else "'s")


def quoted(s):
    return s.replace('"', " in").replace("\\", "/").replace("{", "(").replace("}", ")")


def assembly(title, by, step, fit, colors):
    lines = ["partdown 3", 'assembly "%s" {' % quoted(title),
             "  // %s own CAD file. Its shapes and sizes are unchanged. Colors: %s." % (owned(by), colors),
             '  use cad = assembly("%s")' % step]
    for name, (at, z, x, what) in frames(fit).items():
        lines += ["  // " + what[0].upper() + what[1:]] if not re.search(r"_(?!1$)\d+$", name) else []
        lines.append("  frame %s = place(origin: %s, z: %s, x: %s)" % (name, vec(at, " mm"), vec(z), vec(x)))
    return "\n".join(lines + ["}", ""])


def material(title):
    """What a tube or shaft is made of, from its name. Most FRC stock is 6061 aluminum."""
    words = title.lower()
    for word, name in (("polycarb", "polycarbonate"), ("carbon", "carbon fiber"), ("steel", "steel"), ("7075", "7075-T6")):
        if word in words:
            return name
    return "6061-T6"


def stock(title, number, by, step, t, color):
    """A part that cuts the manufacturer's own tube or shaft to length. X runs along it, and Z along its taller side."""
    ax = "xyz".index(t["axis"])
    size = [h - l for l, h in zip(t["lo"], t["hi"])]
    mid = [(l + h) / 2 for l, h in zip(t["lo"], t["hi"])]
    others = [i for i in range(3) if i != ax]
    tall = max(others, key=lambda i: (round(size[i], 1), i))
    wide = next(i for i in others if i != tall)
    unit = lambda i: [float(k == i) for k in range(3)]
    full, w, h = size[ax], size[wide], size[tall]
    lines = ["partdown 3", 'part "%s" {' % quoted(title),
             "  // %s own stock from their CAD file, cut to length. X runs along it, Z along its taller side." % owned(by),
             "  bought", '  designation "%s, cut to {length:inch} in"' % quoted(number),
             '  material "%s"' % (t.get("material") or material(title)), '  color "%s"' % color, "",
             '  param length: length = %s mm in 5 mm..%s mm "Cut length"' % (num(full), num(full)),
             '  param shift: length = 0 mm in -50 mm..50 mm "Slides the holes along the piece"',
             '  stock = import("%s", origin: place(origin: %s, z: %s, x: %s))'
             % (step, "[%s]" % ", ".join(num(m) + " mm" + (" - shift" if i == ax else "") for i, m in enumerate(mid)),
                vec(unit(tall)), vec(unit(ax))),
             "  end_a = split(by: yz(length / 2), half: 0)", "  end_b = split(by: yz(-length / 2), half: 1)", "",
             "  frame middle = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])",
             "  frame low = place(origin: [-length / 2, 0, 0], z: [-1, 0, 0], x: [0, 0, 1])",
             "  frame high = place(origin: [length / 2, 0, 0], z: [1, 0, 0], x: [0, 0, 1])",
             "  frame top = place(origin: [0, 0, %s mm], z: [0, 0, 1], x: [1, 0, 0])" % num(h / 2),
             "  frame bottom = place(origin: [0, 0, %s mm], z: [0, 0, -1], x: [1, 0, 0])" % num(-h / 2), "}", ""]
    note = {"stock_mm": round(full, 3), "wide_mm": round(w, 3), "tall_mm": round(h, 3)}
    rows = []
    for r in t.get("rows") or []:
        side = "wide sides" if r["along"] == "xyz"[wide] else "top and bottom"
        off = r["off"] - mid[tall if side == "wide sides" else wide]
        rows.append("%g mm holes through the %s, %g mm off the middle line, every %g mm, one %s"
                    % (r["d"], side if w != h else "sides", off + 0.0, r["pitch"],
                       "in the middle of the piece" if r["center"] else "%g mm from the middle" % (r["pitch"] / 2)))
    if rows:
        note["holes"] = rows
    return "\n".join(lines), note
