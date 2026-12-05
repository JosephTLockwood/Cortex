"""Tests: the scoring tasks every concept of a game is compared on (games/<id>/tests.yaml: a target marker, a pickup
marker and, when it has one, a `place` where every robot stands). Moved from Cerebellum's rate/tests.py and cut to
what the concept has: the reach search's best release for the test's target, then one cycle from the pickup. A cycle
time is only ever worked out here, inside a test. Tests with a `place` are listed but not run yet (no game in the
packs marks one)."""
from pathlib import Path

import yaml

from cortex.concept import pack
from cortex.concept.flight import reach
from cortex.concept.rate.budget import FT, IN, Budget

FILE = "tests.yaml"


def load(game: str, marks: dict, root: Path = pack.GAMES) -> tuple[dict, list[str]]:
    """{name: {target, pickup, place}} and what is wrong with the tests left out."""
    path = root / game / FILE
    if not path.exists():
        return {}, []
    out, problems = {}, []
    for name, t in ((yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("tests") or {}).items():
        t = t if isinstance(t, dict) else {}
        bad = [f"no {k}" for k in ("target", "pickup") if not t.get(k)]
        bad += [f"its {k} names a missing marker, {t[k]!r}" for k in ("target", "pickup", "place")
                if t.get(k) and t[k] not in marks]
        if bad:
            problems.append(f"test {name}: {'; '.join(bad)}")
        else:
            out[name] = {"target": t["target"], "pickup": t["pickup"], "place": t.get("place")}
    return out, problems


def run(concept, field, marks: dict, game: str, searched: dict | None = None, root: Path = pack.GAMES) -> list[str]:
    """A line per test. `searched` = {target: reach.search result} already done (fly's), reused."""
    from cortex.concept.flight.fly import piece
    searched = dict(searched or {})
    tests, problems = load(game, marks, root)
    lines = [f"WARNING {p}" for p in problems]
    for name, t in tests.items():
        if t["place"]:
            lines.append(f"test {name}: not run: tests with a place are not supported yet")
            continue
        mark = marks[t["target"]]
        if t["target"] not in searched:
            searched[t["target"]] = reach.search(concept, field, mark, game, root)
        firm, _, top = reach.describe(searched[t["target"]], t["target"])
        if top is None:
            lines.append(f"WARNING test {name}: cannot: it scores nowhere at {t['target']}")
            continue
        dist, speed, where = top[0], top[1], top[2]
        b = Budget(concept, game, piece(game, mark["piece"], root), t["target"], root)
        n = b.numbers(speed)
        _, text = b.cycle(n, where, t["pickup"], marks[t["pickup"]])
        head = f"{'robust' if firm else 'clean only'} from {dist / IN:.0f} in. at {speed / FT:.1f} ft/s; {text}"
        lines.append(f"test {name}: {head}" if firm else f"WARNING test {name}: {head}: count on fewer points")
    return lines
