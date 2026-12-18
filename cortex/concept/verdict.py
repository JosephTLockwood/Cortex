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

What counts as met (C1G, 2026-12-18: C1R's B, C and E met every goal through their collisions):
- no goal is met in a pose whose build warns of a collision (links into each other, the frame, a bumper, the
  floor) or past a limit (extension, height, the start box): `faults`. A sweep's warning at its first step is the
  pose it leaves, at its last the pose it reaches, in between the move joining them, so both ends: the robot can't
  get from one to the other as built. A goal it reached only there is a miss that says so, in its line and the
  headline. Handoff warnings (a piece turning or jumping between holds) are not collisions and cost no goal.
- a place let go more than SHORT_MAX_IN short is a miss (C1R's E "met" the trough 9 in short)
- a pickup is met only by a pose at a pickup, not a scoring pose (`capability.table`)
"""
from __future__ import annotations

import re
from dataclasses import dataclass

KEYS = ("score", "pickup", "holds", "height_in", "exit_speed_ft_s")
LISTS = ("score", "pickup")
GONE = ("cycle_s", "per_s", "weight_lb")      # timed or weighed: not known at kickoff (cut 2026-12-16)
MET, MISS, UNCHECKED = "MET", "MISS", "NOT CHECKED"
SHORT_MAX_IN = 1.5      # "about 1 in": a release the table prints as 1 in short still counts, 2 in does not
# a sweep or envelope warning that is a collision or a limit (the FeatureScript's cxSweepMove / envelope wording)
FAULT = re.compile(r"into each other|into the frame|into a bumper|below the floor|past the frame|taller than|"
                   r"out of the frame perimeter")
SLIVER = re.compile(r"\b(?:pass|passes|goes) 0 in\b")   # 0.00 in: the search and the build disagree at zero (B7)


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


def faults(text: str) -> dict[str, list[str]]:
    """{pose: what its build warns of}, collisions and limits only, from the `CX sweep` and `CX envelope` lines."""
    from cortex.concept.cx import PAIR
    out: dict[str, list[str]] = {}
    for ln in text.splitlines():
        if not (ln.startswith("CX sweep ") or ln.startswith("CX envelope ")) or " WARNING " not in ln:
            continue
        f = dict(PAIR.findall(ln.split(" WARNING ", 1)[0]))
        for item in ln.split(" WARNING ", 1)[1].split("; "):
            if not FAULT.search(item) or SLIVER.search(item):
                continue
            if ln.startswith("CX envelope "):
                if "pose" in f:
                    out.setdefault(f["pose"].lower(), []).append(f"{item} (at {f['pose'].lower()})")
                continue
            a, b, n = f.get("from", ""), f.get("to", ""), int(f.get("steps", "1"))
            m = re.search(r" at step (\d+)", item)
            k = int(m.group(1)) if m else n
            what = re.sub(r" at step \d+", "", item)
            where = f"{a} to {b}, step {k} of {n}"
            for pose in ([a] if k == 0 else [b] if k >= n else [a, b]):
                out.setdefault(pose, []).append(f"{what} ({where})")
    return out


def _warns(pose: str, bad: dict) -> str:
    more = len(bad[pose]) - 1
    return f"only from {pose}, whose build warns: {bad[pose][0]}" + (f" (and {more} more)" if more else "")


def _pick(cells: dict, use: str, bad: dict) -> tuple[dict | None, str | None]:
    """The cell that meets the goal (a clean pose, not too short), else None and why (None: never reached)."""
    got = [v for v in cells.values() if v and (use == "target" or v["ok"])]
    clean = [v for v in got if v["pose"] not in bad]
    if use == "target":
        near = [v for v in clean if v["short_in"] <= SHORT_MAX_IN]
        if near:
            return near[0], None
        if clean:
            v = min(clean, key=lambda v: v["short_in"])
            return None, (f"lets go {v['short_in']:.0f} in short at {v['pose']} (more than {SHORT_MAX_IN:g} in short "
                          "is not met)")
    elif clean:
        return clean[0], None
    return (None, _warns(got[0]["pose"], bad)) if got else (None, None)


def _columns(game: str) -> dict:
    from cortex.concept import capability
    from cortex.concept.field import markers
    marks = markers.load(game)
    return {c["label"]: c for c in capability.columns(marks)}, marks


def _unknown(names: list[str], cols: dict, use: str) -> list[Line]:
    have = ", ".join(k for k, c in cols.items() if c["use"] == use)
    return [Line(MISS, f"{'score' if use == 'target' else 'pickup'} {n}", f"no {use} column '{n}' (have: {have})")
            for n in names if n not in cols or cols[n]["use"] != use]


def _rig(concept, field, game: str, want: dict, cols: dict, bad: dict) -> list[Line]:
    from cortex.concept import capability
    row = capability.table(concept, field, game)
    clean_row = None        # the table again without the poses that warn: another pose may still reach the goal
    out = []
    for goal, use in (("score", "target"), ("pickup", "pickup")):
        for name in want.get(goal, []):
            if name not in cols or cols[name]["use"] != use:
                continue
            cells = row["cells"].get(name, {})
            v, why = _pick(cells, use, bad)
            if v is None and why and why.startswith("only from "):
                clean_row = clean_row or capability.table(concept, field, game, skip=frozenset(bad))
                v, short = _pick(clean_row["cells"].get(name, {}), use, bad)
                why = why if short is None else f"{short}; {why}"
            if v is not None:
                out.append(Line(MET, f"{goal} {name}", capability.cell_text(v, use)))
            elif why:
                out.append(Line(MISS, f"{goal} {name}", why))
            elif use == "target":
                out.append(Line(MISS, f"{goal} {name}", row["why"].get(name, "it never gets there")))
            else:
                got = [c for c in cells.values() if c]
                out.append(Line(MISS, f"{goal} {name}",
                                capability.cell_text(got[0], "pickup") if got else "never gets there"))
    return out


def _shooter(concept, field, game: str, want: dict, cols: dict, marks: dict, bad: dict) -> list[Line]:
    from cortex.concept.__main__ import assess
    out = []
    for name in want.get("score", []):
        if name not in cols or cols[name]["use"] != "target":
            continue
        if "score" in bad:          # a shooter shoots from its SCORE pose
            out.append(Line(MISS, f"score {name}", _warns("score", bad)))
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
    bad = faults(text)
    out = _unknown(want.get("score", []), cols, "target") + _unknown(want.get("pickup", []), cols, "pickup")
    # a shooter is judged by its arcs (fly), whatever joints it has (a turret prints one): the shooter template
    # (`CX arch shooter`) or a release point that shoots (`CX hold ... kind:shot`); else the rig's table
    if re.search(r"^CX arch shooter ", text, re.M) or re.search(r"^CX hold .* kind:shot\b", text, re.M):
        out += _shooter(concept, field, game, want, cols, marks, bad)
    elif concept.rig is not None:
        out += _rig(concept, field, game, want, cols, bad)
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
    lost = sum(ln.state == MISS and "whose build warns" in ln.text for ln in lines)
    head = f"verdict: meets {len(met)} of {len(checked)} goals"
    head += f", {lost} lost to a collision or a limit in the build" if lost else ""
    tail = f"; misses: {'; '.join(short)}" if short else "; meets every goal it checked"
    return head + tail + (f" (and {warnings} build warning{'s' * (warnings != 1)})" if warnings else "")
