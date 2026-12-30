"""What is on each shaft of a real mechanism, as one flat picture (docs/plan.md, step 13c).

    uv run python -m cortex.concept.stack_view two_stage               # as its file says
    uv run python -m cortex.concept.stack_view two_stage FILE.sc       # with the sizes this design has now

One row a shaft: plates, bearings, gears, collars, and the spacers with their lengths. Free room, parts that need the
same room and gears that miss or hit something are red, with the reason above. Shafts whose gears mesh stand in one
box, to one scale. It is to look at: to change something, say so ("move the 60T over 1/4 in") and the file is changed.
Lengths along a shaft are to scale; how thick things are drawn isn't.
"""
from __future__ import annotations

import argparse
import html
import sys
from dataclasses import dataclass, field
from pathlib import Path

from cortex import paths
from cortex.concept import gears, kit, real_check, side_view
from cortex.concept.kit import Kit, axis_of
from cortex.concept.sc_design import inches, run

WIDTH, LEFT, MOST = 1000, 190, 260                       # of the page, of the names, and the most pixels to an inch
FILL = {"gear": "#5b8def", "spacer": "#d7dce2", "keeper": "#3d434b", "bearing": "#c9a93a", "plate": "#9db8d6",
        "other": "#7fbf9b", "motor": "#6b7280"}
RED = "#d6293e"
SHORT = {"shaft collar": "collar", "retaining ring": "ring"}


@dataclass
class Bar:
    lo: float
    hi: float
    what: str
    kind: str
    r: float


@dataclass
class Row:
    name: str
    c: tuple[float, float]
    axis: int
    ends: tuple[float, float]
    bars: list[Bar]
    red: list[tuple[float, float, str]] = field(default_factory=list)       # from, to, what to write there


def kind(k: Kit, what: str) -> tuple[str, float]:
    if t := gears.teeth_of(what):
        return "gear", gears.tip(t)
    if what in k.spans:
        return "plate", 1.0
    if what in real_check.KEEPERS:
        return "keeper", 0.5
    if "spacer" in what:
        return "spacer", 0.375
    return ("bearing", 0.6) if "bearing" in what else ("other", 0.7)


def rows(k: Kit) -> list[Row]:
    """Every shaft with what is on it, and each motor whose own shaft carries a gear."""
    out = []
    for p in k.items:
        motor = "motor gear" in p.family
        if p.family not in real_check.SHAFTS and not motor:
            continue
        j, at = axis_of(p.way)[0], real_check.place(k, p)
        c = tuple(v for i, v in enumerate(at) if i != j)
        if motor:
            lo, hi = real_check._along(k, p, (0, gears.SEAT))
            owner = next((q for q in k.items if q.family.startswith("Kraken") and axis_of(q.way)[0] == j
                          and real_check._across(q, real_check.place(k, q), c) < 0.01), None)
            bars = [Bar(lo, hi, p.family, "gear", gears.tip(gears.teeth_of(p.family)))]
            ends = (lo, hi)
            if owner:
                long = (kit.X44 if owner.family == "Kraken X44" else kit.stock.X60)["shaft"][1]
                ends = real_check._along(k, owner, (0, long))
                a, b = real_check._along(k, owner, (-0.5, 0))                # only its front: the rest says nothing
                bars.append(Bar(a, b, owner.family, "motor", 1.0))
            out.append(Row(p.where, c, j, ends, bars))
            continue
        ends, on = real_check.on_shaft(k, p)
        row = Row(p.where.removesuffix(" shaft"), c, j, tuple(ends),
                  [Bar(a, b, what, *kind(k, what)) for a, b, what, _ in on])
        last = None
        for a, b, _, holds in on:
            if last and a - last[0] > real_check.PLAY and not (holds and last[1]):
                row.red.append((last[0], a, f"{a - last[0]:.3f} in free"))
            last = (b, holds) if last is None or b > last[0] else last
        solid = [o for o in on if o[2] in real_check.SOLID or gears.teeth_of(o[2])]
        row.red += [(b[0], a[1], f"{a[1] - b[0]:.3f} in too tight") for a, b in zip(solid, solid[1:], strict=False)
                    if a[1] - b[0] > 0.002]
        out.append(row)
    return out


def together(k: Kit, all_: list[Row]) -> list[list[Row]]:
    """Shafts whose gears mesh, in one group."""
    group = {id(r): {id(r)} for r in all_}
    for _, a, b, *_ in k.gears:
        a, b = (tuple(k.num(e) for e in c) for c in (a, b))
        one = [r for r in all_ if min(kit.math.dist(r.c, a), kit.math.dist(r.c, b)) < 0.01]
        joined = set().union(*(group[id(r)] for r in one)) if one else set()
        for i in joined:
            group[i] = joined
    out: dict[int, list[Row]] = {}
    for r in all_:
        out.setdefault(min(group[id(r)]), []).append(r)
    return [sorted(g, key=lambda r: not r.name.endswith("motor")) for g in out.values()]


def draw(group: list[Row], hurt: set[tuple]) -> str:
    lo = min(min(r.ends[0], *(b.lo for b in r.bars)) for r in group)
    hi = max(max(r.ends[1], *(b.hi for b in r.bars)) for r in group)
    scale = min(MOST, (WIDTH - LEFT - 30) / (hi - lo))

    def x(v: float) -> float:
        return round(LEFT + (v - lo) * scale, 1)
    out, y = [], 0.0
    for r in group:
        tall = max(14 + 22 * b.r for b in r.bars)
        mid = y + tall + 8
        out.append(f'<text x="8" y="{mid + 4}" class="name">{html.escape(r.name)}</text>'
                   f'<rect x="{x(r.ends[0])}" y="{mid - 5}" width="{(r.ends[1] - r.ends[0]) * scale:.1f}" height="10" '
                   'fill="#8d9299"/>')
        under = []
        for b in sorted(r.bars, key=lambda b: b.kind != "plate"):           # plates first: bearings go in them
            h, wide = 14 + 22 * b.r, (b.hi - b.lo) * scale
            bad = _spot(b.what, r.c, b.lo) in hurt
            out.append(f'<rect x="{x(b.lo)}" y="{mid - h}" width="{wide:.1f}" height="{2 * h}" rx="2" '
                       f'fill="{FILL[b.kind]}" stroke="{RED if bad else "#4a4f57"}" '
                       f'stroke-width="{3 if bad else 0.7}">'
                       f'<title>{html.escape(b.what)}, {b.hi - b.lo:.3f} in</title></rect>')
            text = SHORT.get(b.what, b.what)
            if b.kind == "gear":
                text = b.what.split(" ")[0]
            elif b.kind == "spacer":
                text = f"{b.hi - b.lo:.3f}".rstrip("0").rstrip(".")
            elif b.kind in ("plate", "bearing"):                             # known by their colour
                text = ""
            if not text:
                continue
            if len(text) * 6.6 < wide:
                white = ' fill="#fff"' if b.kind in ("keeper", "motor", "gear") else ""
                out.append(f'<text x="{x((b.lo + b.hi) / 2)}" y="{mid + 4}" class="in"{white}>'
                           f'{html.escape(text)}</text>')
            else:
                under.append(((b.lo + b.hi) / 2, text, ""))
        for a, b, text in r.red:
            out.append(f'<rect x="{x(a)}" y="{mid - 16}" width="{max(3, (b - a) * scale):.1f}" height="32" '
                       f'fill="{RED}" fill-opacity="0.45"/>')
            under.append(((a + b) / 2, text, f' fill="{RED}"'))
        free: list[float] = []                                               # how far each line of small words is full
        for at, text, how in sorted(under):
            half = len(text) * 3.2 + 3
            line = next((i for i, end in enumerate(free) if end < x(at) - half), len(free))
            free[line:line + 1] = [x(at) + half]
            low = mid + tall + 13 + 13 * line
            out.append(f'<line x1="{x(at)}" y1="{mid + 6}" x2="{x(at)}" y2="{low - 9}" stroke="#8d9299" '
                       f'stroke-width="0.6"/><text x="{x(at)}" y="{low}" class="small"{how}>{html.escape(text)}</text>')
        y = mid + tall + 14 + 13 * len(free)
    return (f'<svg viewBox="0 0 {WIDTH} {y + 6:.0f}" role="img" aria-label="what is on each shaft">' + "".join(out)
            + "</svg>")


def _spot(what: str, c: tuple, lo: float) -> tuple:
    return what, *(round(v, 2) for v in c), round(lo, 2)


def page(k: Kit, title: str) -> str:
    all_ = rows(k)
    meet, hurt = [*real_check.lined_up(k), *real_check.knocks(k)], set()
    for p in (p for _, ps in meet for p in ps if real_check.reach(p)):
        j, at = axis_of(p.way)[0], real_check.place(k, p)
        lo = real_check._along(k, p, real_check.reach(p))[0]
        hurt.add(_spot(p.family, tuple(v for i, v in enumerate(at) if i != j), lo))
    wrong = [*real_check.belts(k), *(text for text, _ in meet), *real_check.loose(k),
             *(p for p in k.problems if "gearbox" in p or "spacer" in p or "bearing" in p)]
    parts = "".join(f"<section>{draw(g, hurt)}</section>" for g in together(k, all_)) or "<p>It has no shafts.</p>"
    says = "".join(f"<li>{html.escape(w)}</li>" for w in dict.fromkeys(wrong))
    fine = "<p>Nothing loose, nothing too tight, every gear meets its partner.</p>"
    says = f'<ul class="bad">{says}</ul>' if says else fine
    boxes = "".join(f"<p>{html.escape(b)}</p>" for b in k.boxes)
    return f"""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>Shafts of {html.escape(title)}</title>
<style>body{{font:15px/1.45 system-ui,sans-serif;margin:24px auto;max-width:1040px;padding:0 16px;color:#1d2126;
background:#fff}}section{{border:1px solid #d7dce2;border-radius:8px;margin:14px 0;padding:8px}}
svg{{width:100%;display:block}}
text{{font:12px system-ui,sans-serif}}.in,.small{{text-anchor:middle}}
.small{{font-size:11px}}.name{{font-weight:600}}.bad{{color:{RED}}}</style>
<h1>Shafts of {html.escape(title)}</h1>{says}{boxes}{parts}
<p>Lengths along a shaft are to scale, thickness isn't. Numbers are spacers, in inches. Blue is a gear, dark a collar,
gold a bearing, light blue a plate.</p></html>"""


def write(k: Kit, title: str, file: Path) -> Path:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(page(k, title), encoding="utf-8")
    return file


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="stack_view", description="What is on each shaft, as a picture")
    p.add_argument("mechanism")
    p.add_argument("file", type=Path, nargs="?", help="a design of it, for the sizes it has now")
    a = p.parse_args(argv)
    m = side_view.robot_file(a.mechanism)
    if a.file:
        *_, listed = run([("parameters.change", {"changes": m.REST}), ("parameters.list", {"filter": "user"})], a.file)
        k = m.build(inches(listed))
    else:
        k = m.build()
    print(write(k, a.mechanism, paths.WORK / ".cache" / "stacks" / f"{a.mechanism}.html"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
