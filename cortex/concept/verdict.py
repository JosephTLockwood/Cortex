"""The verdict: a built concept against its brief's goals, one line a goal and a summary.

It adds no check of its own. It reads what `capability` (an elevator or arm concept) and `fly` (a shooter) already
work out, and the concept's CX lines (hopper count, envelope height), and says for each goal the brief set whether
the concept meets it. Geometry only: where it scores and picks up, what it holds, how tall it gets. A build with no
warnings can still miss every goal: this is where that shows.

Goals live in the brief's `## Goals` section (docs/brief_template.md), one `- key: value` a line:
  score      targets, the capability table's column labels (`reef_l4, reef_l2`, `hub`, `speaker`)
  pickup     pickups, column labels (`coral_station`, `floor_coral`); an elevator or arm concept only
  holds      pieces the robot holds at once (a hopper's count by volume)
  height_in  the lowest roof the robot drives under in a match (a trench), inches: no pose it prints may be
             taller. Left out when the game has none (the start height is the rules', kept by the search)
  exit_speed_ft_s  not a goal of its own: the fastest exit speed a shooter may plan (air margin in); a score
             goal counts only shots under it. Left out: the high end of the pack's exit_speed_max (none in
             the pack: 49 ft/s, reach.PLANNED_MAX)
A line left out is not checked; a value still in <angle brackets> is the template's and is skipped.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

KEYS = ("score", "pickup", "holds", "height_in", "exit_speed_ft_s")
LISTS = ("score", "pickup")
GONE = ("cycle_s", "per_s", "weight_lb")      # timed or weighed: not known at kickoff (cut 2026-12-16)
MET, MISS, UNCHECKED = "MET", "MISS", "NOT CHECKED"


@dataclass
class Line:
    state: str          # MET | MISS | NOT CHECKED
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
        if key in GONE:
            raise ValueError(f"brief goal '{key}': times and weights are not checked at kickoff (geometry only); "
                             f"the verdict reads {', '.join(KEYS)}")
        if key not in KEYS:
            raise ValueError(f"brief goal '{key}': the verdict reads {', '.join(KEYS)}")
        if key in LISTS:
            out[key] = [v.strip() for v in value.split(",") if v.strip()]
        else:
            out[key] = float(re.match(r"[\d.]+", value).group(0))
    return out


def facts(text: str) -> dict:
    """What the CX lines say outright: hopper count, the tallest envelope, how many warnings."""
    # the most at once: an extending hopper's count with the intake out (holds_out) where it prints one
    holds = [int(v) for v in re.findall(r"^CX arch hopper .*?\bholds(?:_out)?:(-?\d+)", text, re.M)]
    holds += [int(v) for v in re.findall(r"^CX arch hopper .*?\bholds_out:(-?\d+)", text, re.M)]
    heights = [float(v) for v in re.findall(r"^CX envelope .*?\bheight_in:([\d.]+)", text, re.M)]
    return {"holds": max(holds) if holds else None, "height_in": max(heights) if heights else None,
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


def _rig(concept, field, game: str, want: dict, cols: dict) -> list[Line]:
    from cortex.concept import capability
    row = capability.table(concept, field, game)
    out = []
    for name in want.get("score", []):
        if name not in cols or cols[name]["use"] != "target":
            continue
        got = [v for v in row["cells"].get(name, {}).values() if v]
        out.append(Line(MET, f"score {name}", capability.cell_text(got[0], "target")) if got else
                   Line(MISS, f"score {name}", row["why"].get(name, "it never gets there")))
    for name in want.get("pickup", []):
        if name not in cols or cols[name]["use"] != "pickup":
            continue
        got = [v for v in row["cells"].get(name, {}).values() if v]
        ok = next((v for v in got if v["ok"]), None)
        out.append(Line(MET, f"pickup {name}", capability.cell_text(ok, "pickup")) if ok else
                   Line(MISS, f"pickup {name}", capability.cell_text(got[0], "pickup") if got else "never gets there"))
    return out


def _shooter(concept, field, game: str, want: dict, cols: dict, marks: dict) -> list[Line]:
    from cortex.concept.__main__ import assess
    out = []
    for name in want.get("score", []):
        if name not in cols or cols[name]["use"] != "target":
            continue
        cap = want["exit_speed_ft_s"] * 0.3048 if "exit_speed_ft_s" in want else None
        a = assess(concept, field, marks, cols[name]["marker"], game, cap)
        out.append(Line(MET if a["firm"] else MISS, f"score {name}",
                        a["line"].split(": ", 1)[-1].replace("WARNING ", "")))
    for name in want.get("pickup", []):
        out.append(Line(UNCHECKED, f"pickup {name}", "a shooter concept's pickups are not measured"))
    return out


def judge(text: str, game: str, want: dict, field) -> list[Line]:
    """One line a goal: scoring and pickups first, then holds and height."""
    from cortex.concept import cx
    concept = cx.parse(text)
    cols, marks = _columns(game)
    f = facts(text)
    out = _unknown(want.get("score", []), cols, "target") + _unknown(want.get("pickup", []), cols, "pickup")
    # a shooter is judged by its arcs (fly), whatever joints it has (a turret prints one): the shooter template
    # (`CX arch shooter`) or a release point that shoots (`CX hold ... kind:shot`); else the rig's table
    if re.search(r"^CX arch shooter ", text, re.M) or re.search(r"^CX hold .* kind:shot\b", text, re.M):
        out += _shooter(concept, field, game, want, cols, marks)
    elif concept.rig is not None:
        out += _rig(concept, field, game, want, cols)
    else:
        out += [Line(UNCHECKED, f"score {n}", "no shooter and no joints in the CX lines")
                for n in want.get("score", [])]
    if "holds" in want:
        n = f["holds"]
        out.append(Line(UNCHECKED, "holds", "no hopper in the CX lines") if n is None else
                   Line(MET if n >= want["holds"] else MISS, "holds", f"{n} of {want['holds']:g} (by volume)"))
    if "height_in" in want:
        v = f["height_in"]
        out.append(Line(UNCHECKED, "height_in", "not in the CX lines") if v is None else
                   Line(MET if v <= want["height_in"] + 1e-6 else MISS, "height_in",
                        f"{v:.1f} in against {want['height_in']:g} in"))
    return out


def summary(lines: list[Line], warnings: int) -> str:
    met = [ln for ln in lines if ln.state == MET]
    checked = [ln for ln in lines if ln.state != UNCHECKED]
    short = [f"{ln.goal} ({ln.text.split(';')[0]})" for ln in lines if ln.state == MISS]
    head = f"verdict: meets {len(met)} of {len(checked)} goals"
    tail = f"; misses: {'; '.join(short)}" if short else "; meets every goal it checked"
    return head + tail + (f" (and {warnings} build warning{'s' * (warnings != 1)})" if warnings else "")
