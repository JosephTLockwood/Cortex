"""Tests: the scoring tasks every concept of a game is compared on (games/<id>/tests.yaml: a target marker, a pickup
marker and, when it has one, a `place` where every robot stands). Geometry only: whether the concept's gravity arcs
go in at the test's target, from the test's place when it has one (a trench shot). A test with a `place` searches
only the stands within PLACE_M of it, the robot turned to aim (a turret's free heading is not modelled yet)."""
from pathlib import Path

import numpy as np
import yaml

from cortex.concept import pack
from cortex.concept.flight import reach

FILE = "tests.yaml"
IN, FT = 0.0254, 0.3048
PLACE_M = 0.15        # a robot sent to a place stands within this of it (about 6 in)
PLACE_REACH_M = 0.8   # first exit to robot centre is at most this (a 32 in robot's corner is 0.58 m out)
PLACE_STEP_M = 0.025  # distances tried every inch, so some stand falls within PLACE_M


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


def place_search(concept, field, mark: dict, place: dict, game: str, root: Path = pack.GAMES) -> dict:
    """The reach search with the robot standing at a place marker (within PLACE_M), turned to aim at the target: the
    first exit is tried at every distance that can put the robot's centre there, on the bearing that does (a side
    lane aimed at the target moves the centre sideways)."""
    v = np.asarray(mark["position"][:2]) - np.asarray(place["position"][:2])
    bearing, far = float(np.degrees(np.arctan2(v[1], v[0]))), float(np.hypot(*v))
    px, py = place["position"][:2]
    ex = next(iter(concept.settings.values()))
    at = []
    for d in np.arange(max(far - PLACE_REACH_M, PLACE_STEP_M), far + PLACE_REACH_M, PLACE_STEP_M):
        b = bearing
        for _ in range(4):   # turn the bearing until the stand is on the line from the place to the target
            x, y, _h = reach._releases(ex, mark, b, float(d), turret=reach.turret_of(concept))[0]
            u = np.radians(b)
            side = -(x - px) * np.sin(u) + (y - py) * np.cos(u)
            b += float(np.degrees(np.arcsin(np.clip(side / max(d, 1e-6), -1, 1))))
        at.append((b, float(d)))
    return reach.search(concept, field, mark, game, root, at=at,
                        keep=lambda where: np.hypot(where[0] - px, where[1] - py) <= PLACE_M)


def results(concept, field, marks: dict, game: str, searched: dict | None = None,
            root: Path = pack.GAMES) -> tuple[list[dict], list[str]]:
    """One dict per test ({name, target, pickup, place, firm, distance, speed, setting, text}) and the problems with
    the tests left out. `searched` = {target: reach.search result} already done (fly's), reused for tests with no
    place."""
    searched = dict(searched or {})
    tests, problems = load(game, marks, root)
    out = []
    for name, t in tests.items():
        mark = marks[t["target"]]
        key = (t["target"], t["place"])
        if key not in searched:
            searched[key] = (place_search(concept, field, mark, marks[t["place"]], game, root) if t["place"] else
                             searched.get(t["target"]) or reach.search(concept, field, mark, game, root))
        firm, _, top = reach.describe(searched[key], t["target"])
        at = f" standing at {t['place']}" if t["place"] else ""
        row = {"name": name, "target": t["target"], "pickup": t["pickup"], "place": t["place"], "firm": firm,
               "distance": None, "speed": None, "setting": top[3] if top else None}
        if top is None:
            out.append(row | {"text": f"cannot: nothing goes in at {t['target']}{at}"})
            continue
        out.append(row | {"distance": top[0], "speed": top[1],
                          "text": f"goes in{at} from {top[0] / IN:.0f} in. at {top[1] / FT:.1f} ft/s (gravity arc)"})
    return out, problems


def lines(done: list[dict], problems: list[str]) -> list[str]:
    """A line per test."""
    out = [f"WARNING {p}" for p in problems]
    for r in done:
        out.append(f"test {r['name']}: {r['text']}" if r["firm"] else f"WARNING test {r['name']}: {r['text']}")
    return out
