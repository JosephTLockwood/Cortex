"""The numbers a game's rough robots rest on that nobody is sure of: what to test, what to measure, what to choose. The
most important first, with the robots that share each one.

    python -m cortex.concept.guesses --game <id>

How important a size is: it goes to the low and the high end of its range, one size at a time, and we look at what that
does to the robot's goals and limits (goals.py). A size that breaks a limit comes before one that doesn't; then the one
that moves a goal the most. Only goals and limits that are formulas count, so not the gaps.

A size marked TEST has a card, `games/<id>/prototypes/<name>.md`: the question, what to build, how many tries, the
result. Its second line names the sizes it settles: "Settles: `lip_z`, `intake_z`". The result goes into the pack as a
`tested` number (pack.py), and the robots read it from there.
"""
import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from cortex.concept import goals, pack, side_view

CARDS = "prototypes"
SECTIONS = ("## Build", "## Tries", "## Result")
SAID = {"TEST": "Test with a prototype", "MEASURE": "Look up or measure", "CHOOSE": "Choose, on the drawing"}


@dataclass
class Guess:
    size: str
    range: goals.Range | None               # None: it is worked out from others
    mark: str
    value: str                              # as written
    robots: list[str] = field(default_factory=list)
    breaks: set[str] = field(default_factory=set)       # the limits it breaks at an end of its range
    moves: tuple[float, str] = (0.0, "")    # the goal it moves the most, as a share of what is good enough
    card: str = ""
    tested: bool = False


def cards(game: str, root: Path = pack.GAMES) -> dict[str, list[str]]:
    """Each card's file and the sizes it settles."""
    out = {}
    for p in sorted((root / game / CARDS).glob("*.md")):
        line = re.search(r"(?m)^Settles: (.+)$", p.read_text(encoding="utf-8"))
        out[f"{CARDS}/{p.name}"] = re.findall(r"`(\w+)`", line[1]) if line else []
    return out


def effect(plan: goals.Plan, idea: side_view.Idea) -> dict[str, tuple[set[str], tuple[float, str]]]:
    """Per size with a range: the limits it breaks, and the goal it moves the most."""
    now = {j.item.name: j for j in goals.judge(plan, goals.worked_out(idea))}
    out = {}
    for r in plan.ranges.values():
        if r.held:
            continue
        ends = goals.worked_out(idea, {r.name: np.array([r.low, r.high])})
        breaks, most = set(), (0.0, "")
        for j in goals.judge(plan, ends):
            was = now[j.item.name]
            if j.met is None:
                continue
            if isinstance(j.item, goals.Limit):
                if was.met and not np.all(j.met):
                    breaks.add(j.item.what)
                continue
            far = np.max(np.abs(np.nan_to_num(j.left - was.left, nan=np.inf)))
            good = abs(goals.formula(j.item.good, {})) or 1
            most = max(most, (float(far / good), j.item.what))
        out[r.name] = breaks, most
    return out


def find(game: str, root: Path = pack.GAMES) -> list[Guess]:
    """Every size of a game's rough robots that has a mark or a range, the most important first."""
    settled = {s: c for c, sizes in cards(game, root).items() for s in sizes}
    tested = {e.where for e in pack.entries(game, root)[0] if e.kind == "tested"}
    out: dict[tuple[str, str], Guess] = {}
    for path in goals.ideas(game, root):
        data, (plan, idea) = goals.raw(path), goals.read(path, game, root)
        felt, written = effect(plan, idea), goals.as_written(data)
        for name, text in written.items():
            r, said = plan.ranges.get(name), goals.mark(data["notes"].get(name, ""))
            if name in data["unused"] or not (r or said) or (r and r.held):
                continue
            g = out.setdefault((name, text), Guess(name, r, said or r.mark, text, card=settled.get(name, ""),
                                                   tested=text in tested))
            g.robots.append(path.stem)
            breaks, most = felt.get(name, (set(), (0.0, "")))
            g.breaks |= breaks
            g.moves = max(g.moves, most)
    return sorted(out.values(), key=lambda g: (list(SAID).index(g.mark), g.tested, not g.breaks, -g.moves[0],
                                               -len(g.robots), g.size))


def check(game: str, root: Path = pack.GAMES) -> list[str]:
    """What is wrong with a game's rough robots (`goals.check`) and with its cards; `validate` prints it."""
    bad, used, untested = goals.check(game, root), set(), {}
    for path in goals.ideas(game, root):
        data = goals.raw(path)
        used |= set(goals.as_written(data))
        untested |= {n: path.name for n, note in data["notes"].items() if goals.mark(note) == "TEST"}
    settled = set()
    for card, sizes in cards(game, root).items():
        text = (root / game / card).read_text(encoding="utf-8")
        bad += [f"{card}: no line \"Settles: `size`\""] if not sizes else []
        bad += [f"{card}: no robot has a size {s!r}" for s in sizes if s not in used]
        bad += [f"{card}: no part {s!r}" for s in SECTIONS if s not in text]
        settled |= set(sizes)
    return bad + [f"{f}: {n} is marked TEST, and no card in {CARDS}/ settles it" for n, f in untested.items()
                  if n not in settled]


def told(found: list[Guess]) -> str:
    rows = []
    for mark, title in SAID.items():
        rows += [f"\n{title} ({goals.MARKS[mark]})"]
        for g in found:
            if g.mark != mark:
                continue
            r = g.range
            rows.append(f"  {g.size}: " + (f"{r.likely:.4g} ({r.low:.4g} to {r.high:.4g})" if r else "worked out")
                        + f"; in {', '.join(g.robots)}" + (f"; {g.card}" if g.card else "")
                        + ("; TESTED" if g.tested else ""))
            if g.breaks:
                rows.append(f"      could break: {'; '.join(sorted(g.breaks))}")
            elif g.moves[0] >= 0.005:
                size = f"by {g.moves[0]:.0%} of what is good" if np.isfinite(g.moves[0]) else "until it can't be built"
                rows.append(f"      moves {g.moves[1]}, {size}")
    return "\n".join(rows).strip()


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="guesses", description="What to test, measure and choose, most important first")
    p.add_argument("--game")
    game = pack.choose(p.parse_args(argv).game)
    if bad := check(game):
        print("\n".join(bad))
        return 1
    print(told(find(game)) if goals.ideas(game) else f"{game} has no rough robots yet.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
