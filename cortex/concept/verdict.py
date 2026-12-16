"""The verdict: a built concept against its brief's goals, one line a goal and a summary.

It adds no check of its own. It reads the results `capability` (an elevator or arm concept) and `fly` (a shooter)
already work out, and the concept's CX lines (hopper count, envelope height, mass), and says for each goal the brief
set whether the concept meets it. A build with no warnings can still miss every goal: this is where that shows.

Goals live in the brief's `## Goals` section (docs/brief_template.md), one `- key: value` a line:
  score      targets, the capability table's column labels (`reef_l4, reef_l2`, `hub`, `speaker`)
  pickup     pickups, column labels (`coral_station`, `floor_coral`); an elevator or arm concept only
  holds      pieces the robot holds at once (a shooter's hopper count)
  cycle_s    the longest a pack test's cycle may take, seconds (one trip: for a robot that carries one or two)
  per_s      the fewest pieces a pack test's cycle may score a second (a robot that carries many: a bigger
             hopper makes the trip longer and the rate higher)
  height_in  the tallest the robot may be at any pose it prints, inches
  weight_lb  the heaviest it may be without bumpers and battery, pounds
A line left out is not checked; a value still in <angle brackets> is the template's and is skipped.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

KEYS = ("score", "pickup", "holds", "cycle_s", "per_s", "height_in", "weight_lb")
LISTS = ("score", "pickup")
MET, WEAK, MISS, UNCHECKED = "MET", "WEAK", "MISS", "NOT CHECKED"


@dataclass
class Line:
    state: str          # MET | WEAK (met, but not robustly) | MISS | NOT CHECKED
    goal: str
    text: str

    def __str__(self) -> str:
        return f"{self.state:<11} {self.goal}: {self.text}"


def goals(brief: str) -> dict:
    """The `## Goals` section of a brief: {key: [labels] or number}. Raises ValueError on an unknown key."""
    m = re.search(r"^## Goals\s*$(.*?)(?=^## |\Z)", brief, re.M | re.S)
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        g = re.match(r"\s*[-*]\s*(\w+)\s*:\s*(.+?)\s*$", line)
        if not g or "<" in g.group(2):
            continue
        key, value = g.group(1).lower(), g.group(2)
        if key not in KEYS:
            raise ValueError(f"brief goal '{key}': the verdict reads {', '.join(KEYS)}")
        if key in LISTS:
            out[key] = [v.strip() for v in value.split(",") if v.strip()]
        else:
            out[key] = float(re.match(r"[\d.]+", value).group(0))
    return out


def facts(text: str) -> dict:
    """What the CX lines say outright: hopper count, the tallest envelope, mass, how many warnings."""
    # the most at once: an extending hopper's count with the intake out (holds_out) where it prints one
    holds = [int(v) for v in re.findall(r"^CX arch hopper .*?\bholds(?:_out)?:(-?\d+)", text, re.M)]
    holds += [int(v) for v in re.findall(r"^CX arch hopper .*?\bholds_out:(-?\d+)", text, re.M)]
    heights = [float(v) for v in re.findall(r"^CX envelope .*?\bheight_in:([\d.]+)", text, re.M)]
    # the rules' weight (R103: no bumpers, no battery) where the build checks it, else the first mass line's total
    mass = (re.search(r"^CX check mass .*?\br103_lb:([\d.]+)", text, re.M)
            or re.search(r"^CX mass .*?\btotal_lb:([\d.]+)", text, re.M))
    return {"holds": max(holds) if holds else None, "height_in": max(heights) if heights else None,
            "weight_lb": float(mass.group(1)) if mass else None,
            "warnings": len(re.findall(r"^CX .*\bWARNING\b", text, re.M))}


def _columns(game: str) -> dict:
    from cortex.concept import capability
    from cortex.concept.field import markers
    marks = markers.load(game)
    return {c["label"]: c for c in capability.columns(marks)}, marks


def _unknown(names: list[str], cols: dict, use: str) -> list[Line]:
    have = ", ".join(k for k, c in cols.items() if c["use"] == use)
    return [Line(MISS, f"{'score' if use == 'target' else 'pickup'} {n}", f"no {use} column '{n}' (have: {have})")
            for n in names if n not in cols or cols[n]["use"] != use]


def _cycle(t: dict) -> tuple:
    """(test, seconds, its text, pieces a second): a cycle without a count carries one piece."""
    c = t["cycle"]
    if not c:
        return t["name"], None, t.get("text", ""), None
    return t["name"], c["total"], t.get("text", ""), c.get("per_s", 1 / c["total"])


def _rig(concept, field, game: str, want: dict, cols: dict) -> tuple[list[Line], list]:
    from cortex.concept import capability
    row = capability.table(concept, field, game, cycles="cycle_s" in want)
    out = []
    for name in want.get("score", []):
        if name not in cols or cols[name]["use"] != "target":
            continue
        cell = row["cells"].get(name, {})
        got = [v for v in cell.values() if v]
        best = next((v for v in got if v["how"] == "robust"), got[0] if got else None)
        if best is None:
            out.append(Line(MISS, f"score {name}", row["why"].get(name, "it never gets there")))
        else:
            state = MET if best["how"] == "robust" else WEAK
            out.append(Line(state, f"score {name}", capability.cell_text(best, "target")))
    for name in want.get("pickup", []):
        if name not in cols or cols[name]["use"] != "pickup":
            continue
        got = [v for v in row["cells"].get(name, {}).values() if v]
        ok = next((v for v in got if v["ok"]), None)
        out.append(Line(MET, f"pickup {name}", capability.cell_text(ok, "pickup")) if ok else
                    Line(MISS, f"pickup {name}", capability.cell_text(got[0], "pickup") if got else "never gets there"))
    cycles = [_cycle(t) for t in row["tests"]]
    return out, cycles


def _shooter(concept, field, game: str, want: dict, cols: dict, marks: dict) -> tuple[list[Line], list]:
    from cortex.concept.__main__ import assess
    out, cycles = [], []
    for name in want.get("score", []):
        if name not in cols or cols[name]["use"] != "target":
            continue
        a = assess(concept, field, marks, cols[name]["marker"], game)
        text = a["line"].split(": ", 1)[-1].replace("WARNING ", "")
        out.append(Line(MET if a["firm"] else (WEAK if a["top"] else MISS), f"score {name}", text))
        cycles += [_cycle(t) for t in a["tests"]]
    for name in want.get("pickup", []):
        out.append(Line(UNCHECKED, f"pickup {name}",
                        "a shooter concept's pickups are not measured (only its intake rate)"))
    return out, cycles


def judge(text: str, game: str, want: dict, field) -> list[Line]:
    """One line a goal, in the order of KEYS, then the build's warning count."""
    from cortex.concept import cx
    concept = cx.parse(text)
    cols, marks = _columns(game)
    f = facts(text)
    out = _unknown(want.get("score", []), cols, "target") + _unknown(want.get("pickup", []), cols, "pickup")
    # a shooter is judged by its flights (fly), whatever joints it has (a turret prints one); else the rig's table
    if re.search(r"^CX arch shooter ", text, re.M):
        got, cycles = _shooter(concept, field, game, want, cols, marks)
    elif concept.rig is not None:
        got, cycles = _rig(concept, field, game, want, cols)
    else:
        got, cycles = [Line(UNCHECKED, f"score {n}", "no shooter and no joints in the CX lines")
                       for n in want.get("score", [])], []
    out += got
    if "holds" in want:
        n = f["holds"]
        out.append(Line(UNCHECKED, "holds", "no hopper in the CX lines") if n is None else
                   Line(MET if n >= want["holds"] else MISS, "holds", f"{n} of {want['holds']:g}"))
    if "cycle_s" in want:
        if not cycles:
            out.append(Line(UNCHECKED, "cycle_s", "no pack test ran a cycle"))
        else:
            worst = [c for c in cycles if c[1] is None] or [max(cycles, key=lambda c: c[1])]
            k, v, why = worst[0]
            out.append(Line(MISS, "cycle_s", f"the pack's test {k}: {why}") if v is None else
                       Line(MET if v <= want["cycle_s"] else MISS, "cycle_s",
                            f"slowest {v:.1f} s ({k}) against {want['cycle_s']:g} s"))
    if "per_s" in want:
        if not cycles:
            out.append(Line(UNCHECKED, "per_s", "no pack test ran a cycle"))
        else:
            dead = [c for c in cycles if c[1] is None]
            k, v, why, r = dead[0] if dead else min(cycles, key=lambda c: c[3])
            out.append(Line(MISS, "per_s", f"the pack's test {k}: {why}") if v is None else
                       Line(MET if r >= want["per_s"] - 1e-9 else MISS, "per_s",
                            f"slowest {r:.2f} a second ({k}, {r * v:.0f} in {v:.1f} s) against {want['per_s']:g}"))
    for key, unit in (("height_in", "in"), ("weight_lb", "lb")):
        if key in want:
            v = f[key]
            out.append(Line(UNCHECKED, key, "not in the CX lines") if v is None else
                       Line(MET if v <= want[key] + 1e-6 else MISS, key, f"{v:.1f} {unit} against {want[key]:g} {unit}"
                            + (" (R103: no bumpers, no battery)" if key == "weight_lb" else "")))
    return out


def summary(lines: list[Line], warnings: int) -> str:
    met = [ln for ln in lines if ln.state == MET]
    checked = [ln for ln in lines if ln.state != UNCHECKED]
    short = [f"{ln.goal} ({ln.text.split(';')[0]})" for ln in lines if ln.state in (MISS, WEAK)]
    head = f"verdict: meets {len(met)} of {len(checked)} goals"
    tail = f"; misses or weak: {'; '.join(short)}" if short else "; meets every goal it checked"
    return head + tail + (f" (and {warnings} build warning{'s' * (warnings != 1)})" if warnings else "")
