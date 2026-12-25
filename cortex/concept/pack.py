"""Game packs: games/<id>/ is YAML and Markdown only. Every number in a pack is one of four things:

- cited: `value` (optional for a table row), `unit`, `source: {page: N, ...}` and a verbatim `quote` from the manual;
- estimated: `low` / `nominal` / `high`, `unit`, an `assumption` id (a row in the game's assumptions.md) and a `basis`;
- measured: `value`, `unit` and `measured_from: {instance: ...}`, the part of the official field CAD it was read off;
- tested: `low` / `likely` / `high`, `unit` and `tested: {date, tries, card}`: what a prototype showed, and its card in
  the pack's `prototypes/`. It takes the place of the estimate of the same name, so the robots that read it follow.

A rough robot's file (one with `dims`) points at these numbers; goals.py checks it.

This module finds packs, walks every such entry and reports the ones that are none of these.
"""
import os
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

from cortex import paths
from cortex.concept import units

GAMES = paths.games_root()   # the work folder's games/, else the code's (cortex/paths.py)


def registry(root: Path = GAMES) -> dict:
    return yaml.safe_load((root / "registry.yaml").read_text(encoding="utf-8"))


def game_ids(root: Path = GAMES) -> list[str]:
    return sorted(p.parent.name for p in root.glob("*/game.yaml"))


def choose(game: str | None = None, root: Path = GAMES) -> str:
    """--game, else FRC_GAME, else `active:` in the registry. A pack's id, or any part of it that names one pack
    only: its year or its name, however it is capitalised or spaced."""
    game = str(game or os.environ.get("FRC_GAME") or registry(root)["active"])
    ids = game_ids(root)
    if game in ids:
        return game
    plain = re.sub(r"[^a-z0-9]", "", game.lower())
    found = [g for g in ids if plain and plain in g.replace("_", "")]
    if len(found) != 1:
        raise ValueError(f"{game!r} names {'no' if not found else 'more than one'} game pack in {root} "
                         f"(have: {', '.join(found or ids)})")
    return found[0]


@dataclass(frozen=True)
class Entry:
    file: str          # path inside the pack, e.g. "rules.yaml"
    key: str           # dotted path inside the file, e.g. "rules.weight_max"
    kind: str          # "cited", "estimated", "measured" or "tested"
    data: dict

    @property
    def where(self) -> str:
        return f"{self.file}:{self.key}"

    @property
    def si(self):
        """The value in SI (the nominal of an estimate)."""
        v = self.data["nominal"] if self.kind == "estimated" else self.data["value"]
        return units.to_si(v, self.data["unit"])

    @property
    def spread(self) -> tuple:
        """Low, likely and high, in its unit; the same three times for a number that is known."""
        v = self.data
        if self.kind in ("estimated", "tested"):
            return v["low"], v["nominal" if self.kind == "estimated" else "likely"], v["high"]
        return (v["value"],) * 3


def load(game: str, file: str, root: Path = GAMES) -> dict:
    return yaml.safe_load((root / game / file).read_text(encoding="utf-8"))


def _walk(node, file, key, out, problems):
    if isinstance(node, list):
        for i, v in enumerate(node):
            _walk(v, file, f"{key}[{i}]", out, problems)
        return
    if not isinstance(node, dict):
        return
    if "tested" in node:
        problems += [f"{file}:{key}: {p}" for p in _untested(node)]
        # `value`: for whoever reads a number and doesn't care where it is from
        out.append(Entry(file, key, "tested", {**node, "value": node.get("likely")}))
        return
    cited, estimated = "quote" in node, "nominal" in node
    measured = "measured_from" in node and not cited and not estimated
    if cited or estimated or "value" in node:
        where = f"{file}:{key}"
        if cited and estimated:
            problems.append(f"{where}: both a quote and an estimate; pick one")
        elif cited:
            if not isinstance(node.get("source"), dict) or not isinstance(node["source"].get("page"), int):
                problems.append(f"{where}: quote without source.page")
            if not str(node["quote"]).strip():
                problems.append(f"{where}: empty quote")
        elif estimated:
            for k in ("low", "high", "assumption", "basis"):
                if k not in node:
                    problems.append(f"{where}: estimate without {k}")
            lnh = [node.get(k) for k in ("low", "nominal", "high")]
            if all(isinstance(v, (int, float)) for v in lnh) and not lnh[0] <= lnh[1] <= lnh[2]:
                problems.append(f"{where}: estimate not low <= nominal <= high")
        elif measured and not (isinstance(node["measured_from"], dict) and node["measured_from"].get("instance")):
            problems.append(f"{where}: measured_from without the field CAD instance it was measured on")
        elif not measured:
            problems.append(f"{where}: a value with no quote, estimate or measurement (cite it or mark it ESTIMATED)")
        if "value" in node or estimated:
            if "unit" not in node:
                problems.append(f"{where}: no unit")
            elif not units.known(str(node["unit"])):
                problems.append(f"{where}: unknown unit {node['unit']!r}")
        if cited or estimated or measured:
            out.append(Entry(file, key, "cited" if cited else "estimated" if estimated else "measured", node))
        return  # an entry's own members (value: {width, length}, source) are not entries
    for k, v in node.items():
        _walk(v, file, f"{key}.{k}" if key else str(k), out, problems)


def _untested(node: dict) -> list[str]:
    """What a prototype's number lacks."""
    by, lnh = node["tested"], [node.get(k) for k in ("low", "likely", "high")]
    if not isinstance(by, dict):
        return ["tested: give date, tries and card"]
    bad = [f"tested without {k}" for k in ("date", "tries", "card") if not by.get(k)]
    if by.get("date") and not isinstance(by["date"], date):
        bad.append(f"tested on {by['date']!r}: write the date as 2027-01-12")
    if by.get("tries") and not (type(by["tries"]) is int and by["tries"] > 0):
        bad.append("tested: tries is a whole number")
    if not all(isinstance(v, (int, float)) for v in lnh):
        bad.append("a prototype's number needs low, likely and high")
    elif not lnh[0] <= lnh[1] <= lnh[2]:
        bad.append("not low <= likely <= high")
    if not units.known(str(node.get("unit"))):
        bad.append(f"unknown unit {node.get('unit')!r}")
    return bad + [f"both tested and {k}: pick one" for k in ("quote", "nominal", "value") if k in node]


def entries(game: str, root: Path = GAMES) -> tuple[list[Entry], list[str]]:
    """Every entry in the pack's YAML, and every problem found on the way."""
    out, problems = [], []
    base = root / game
    for path in sorted(base.rglob("*.yaml")):
        rel = path.relative_to(base).as_posix()
        if rel == "game.yaml":
            continue  # the pack's own header carries no manual numbers
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "dims" in data:
            continue  # a rough robot
        _walk(data, rel, "", out, problems)
    for e in out:
        card = e.data["tested"].get("card") if e.kind == "tested" and isinstance(e.data["tested"], dict) else None
        if card and not (base / card).is_file():
            problems.append(f"{e.where}: there is no card {card}")
    return out, problems


def find(game: str, where: str, root: Path = GAMES) -> Entry:
    """One entry by "file:key", e.g. find(game, "rules.yaml:rules.weight_max")."""
    for e in entries(game, root)[0]:
        if e.where == where:
            return e
    raise KeyError(f"{game}: no entry {where}")
