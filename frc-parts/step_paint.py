"""Give a manufacturer's STEP file colors without touching its shapes.

Some manufacturers' files have no colors at all. This adds them as STEP color entries. The faces, sizes and
positions in the file stay as they are. Needs Python 3.8 or later and nothing else.
"""
import re

ENTITY = re.compile(r"#(\d+)\s*=\s*((?:[^;']|'[^']*')*);")
REF = re.compile(r"#(\d+)")
NUMBER = re.compile(r"-?\d+\.\d{12,}(?:E[-+]?\d+)?")


def split(text):
    """(everything before the data, {entity number: its text})"""
    a = text.index("DATA;") + 5
    b = text.rindex("ENDSEC;")
    return text[:a], {int(m[1]): m[2].strip() for m in ENTITY.finditer(text, a, b)}


def refs(entity):
    return [int(n) for n in REF.findall(re.sub(r"'[^']*'", "", entity) if "'" in entity else entity)]


def has_colors(text):
    return "STYLED_ITEM" in text and ("COLOUR_RGB" in text or "DRAUGHTING_PRE_DEFINED_COLOUR" in text)


def solids(entities):
    kinds = ("MANIFOLD_SOLID_BREP", "BREP_WITH_VOIDS", "SHELL_BASED_SURFACE_MODEL", "FACETED_BREP")
    return [n for n, e in entities.items() if e.startswith(kinds)]


def rgb(color):
    c = color.lstrip("#")
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


def shorter(text):
    """Drop digits past the 12th, which are far below any tolerance. Halves a very large file."""
    def cut(m):
        s = "%.12G" % float(m[0])
        return s if "." in s else s.replace("E", ".E") if "E" in s else s + "."
    return NUMBER.sub(cut, text)


COLOR = re.compile(r"(COLOUR_RGB\s*\(\s*'[^']*'\s*,)\s*([\d.eE+-]+)\s*,\s*([\d.eE+-]+)\s*,\s*([\d.eE+-]+)")


def recolor(text, swap):
    """Swap placeholder colors, such as a plain white battery. `swap` is {"red green blue, 0 to 1, two decimals": new}."""
    def new(m):
        c = swap.get(" ".join("%.2f" % float(v) for v in m.groups()[1:]))
        return m[1] + "%.6f,%.6f,%.6f" % rgb(c) if c else m[0]
    return COLOR.sub(new, text)


REPRESENTATION = re.compile(r"\w*SHAPE_REPRESENTATION\b")
ON_WHOLE = re.compile(r"#(\d+)\s*=\s*\w*SHAPE_REPRESENTATION\s*\(")
ON_ANY = re.compile(r"STYLED_ITEM\s*\(\s*'[^']*'\s*,\s*\([^)]*\)\s*,\s*#(\d+)")


def spread(text):
    """Some files color the whole part at once, on its shape representation, and many tools skip that and show it grey.
    This gives the same color to each body in it that has none of its own. Colors on single faces stay."""
    if not {m[1] for m in ON_WHOLE.finditer(text)} & {m[1] for m in ON_ANY.finditer(text)}:
        return text
    _, ents = split(text)
    styled = [(n, refs(e)) for n, e in ents.items() if e.startswith("STYLED_ITEM")]
    own = {r[-1] for _, r in styled if r}
    bodies = set(solids(ents)) - own
    new, top = [], max(ents) + 1
    for _, r in styled:
        if len(r) > 1 and REPRESENTATION.match(ents.get(r[-1], "")):
            for b in [b for b in refs(ents[r[-1]]) if b in bodies]:
                bodies.discard(b)
                new.append("#%d=STYLED_ITEM('color',(%s),#%d);" % (top + len(new), ",".join("#%d" % s for s in r[:-1]), b))
    if not new:
        return text
    end = text.rindex("ENDSEC;")
    return text[:end] + "\n".join(new) + "\n" + text[end:]


def strip(text):
    """Take the colors out, so that paint() can set them body by body. For files whose own colors are a placeholder."""
    return re.sub(r"#\d+\s*=\s*(?:(?:OVER_RIDING_)?STYLED_ITEM|MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION)\b"
                  r"(?:[^;']|'[^']*')*;", "", text)


def bare(text):
    """The bodies that still have a face without any color, which a CAD tool shows in its own grey."""
    _, ents = split(text)
    done = {r[-1] if not e.startswith("OVER") else r[-2] for e in ents.values()
            if e.startswith(("STYLED_ITEM", "OVER_RIDING_STYLED_ITEM")) for r in [refs(e)] if len(r) > 1}
    out = []
    for s in solids(ents):
        if s in done:
            continue
        shells = [n for r in refs(ents[s]) for n in ([r] + (refs(ents[r]) if ents.get(r, "").startswith("ORIENTED") else []))
                  if ents.get(n, "").startswith(("CLOSED_SHELL", "OPEN_SHELL"))]
        if any(n not in done and any(f not in done for f in refs(ents[n])) for n in shells):
            out.append(s)
    return out


def fill(text, color):
    """Give those bodies a color. Every color that is in the file stays."""
    left = bare(text)
    if not left:
        return text
    top = max(int(m[1]) for m in ENTITY.finditer(text)) + 1
    chain = ["COLOUR_RGB('',%.6f,%.6f,%.6f)" % rgb(color), "FILL_AREA_STYLE_COLOUR('',#%d)", "FILL_AREA_STYLE('',(#%d))",
             "SURFACE_STYLE_FILL_AREA(#%d)", "SURFACE_SIDE_STYLE('',(#%d))", "SURFACE_STYLE_USAGE(.BOTH.,#%d)",
             "PRESENTATION_STYLE_ASSIGNMENT((#%d))"]
    new = ["#%d=%s;" % (top + i, c % (top + i - 1) if i else c) for i, c in enumerate(chain)]
    new += ["#%d=STYLED_ITEM('color',(#%d),#%d);" % (top + 7 + i, top + 6, s) for i, s in enumerate(left)]
    end = text.rindex("ENDSEC;")
    return text[:end] + "\n".join(new) + "\n" + text[end:]


def paint(text, color="#c9cdd2", bodies=None, faces=None):
    """Color a STEP file. `color` is for the whole part. `bodies` and `faces` are {color: [entity numbers]}."""
    head, ents = split(text)
    top = max(ents) + 1
    new = []

    def add(s):
        new.append(s)
        return top + len(new) - 1
    styles = {}

    def style(c):
        if c not in styles:
            n = add("COLOUR_RGB('',%.6f,%.6f,%.6f)" % rgb(c))
            n = add("FILL_AREA_STYLE_COLOUR('',#%d)" % n)
            n = add("FILL_AREA_STYLE('',(#%d))" % n)
            n = add("SURFACE_STYLE_FILL_AREA(#%d)" % n)
            n = add("SURFACE_SIDE_STYLE('',(#%d))" % n)
            n = add("SURFACE_STYLE_USAGE(.BOTH.,#%d)" % n)
            styles[c] = add("PRESENTATION_STYLE_ASSIGNMENT((#%d))" % n)
        return styles[c]
    own = {n: c for c, ns in (bodies or {}).items() for n in ns}
    items = []
    face_of = {n: c for c, ns in (faces or {}).items() for n in ns}
    for s in solids(ents):
        base = add("STYLED_ITEM('color',(#%d),#%d)" % (style(own.get(s, color)), s))
        items.append(base)
        if face_of:
            inside = [f for shell in refs(ents[s]) if shell in ents for f in refs(ents[shell]) if f in face_of]
            items += [add("OVER_RIDING_STYLED_ITEM('color',(#%d),#%d,#%d)" % (style(face_of[f]), f, base)) for f in inside]
    context = next((n for n, e in ents.items() if "GEOMETRIC_REPRESENTATION_CONTEXT" in e), None)
    if not items or context is None:
        return text
    add("MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',(%s),#%d)" % (",".join("#%d" % i for i in items), context))
    body = "\n".join("#%d=%s;" % (n, e) for n, e in ents.items())
    if len(body) > 20_000_000:
        body = shorter(body)
    return head + "\n" + body + "\n" + "\n".join("#%d=%s;" % (top + i, s) for i, s in enumerate(new)) + "\nENDSEC;\nEND-ISO-10303-21;\n"
