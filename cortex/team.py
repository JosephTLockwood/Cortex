"""Team packs (`teams/<number>/`) and the personal settings that pick one (`cortex.local.toml`).

A pack is `team.toml` (team, robot, design mode), `standards.md` and `inventory.yaml`
(preferred parts by role). `check(number)` lists what is wrong with a pack.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

from cortex import paths

ROOT = paths.CODE
TEAMS = ROOT / "teams"
LOCAL = paths.WORK / "cortex.local.toml"
EXAMPLE = ROOT / "cortex.example.toml"
MODES = ("custom", "cots")


def settings() -> dict:
    """The personal settings: `cortex.local.toml`, or the template when there is none yet."""
    path = LOCAL if LOCAL.exists() else EXAMPLE
    return tomllib.loads(path.read_text(encoding="utf-8"))


def packs() -> list[int]:
    return sorted(int(p.name) for p in TEAMS.iterdir() if (p / "team.toml").exists())


def folder(number: int | None = None) -> Path:
    """The team's pack: the work folder's `teams/<number>/` if it has one, else the code's."""
    n = str(settings()["team"]["number"] if number is None else number)
    own = paths.WORK / "teams" / n
    return own if (own / "team.toml").exists() else TEAMS / n


def team(number: int | None = None) -> dict:
    return tomllib.loads((folder(number) / "team.toml").read_text(encoding="utf-8"))


def _yaml(path: Path):
    import yaml  # the concept extra

    return yaml.safe_load(path.read_text(encoding="utf-8"))


def inventory(number: int | None = None) -> dict[str, list[dict]]:
    return _yaml(folder(number) / "inventory.yaml")


def parts(number: int | None = None) -> set[str]:
    """Every part number in the inventory, as written."""
    return {str(p["part"]) for rows in inventory(number).values() for p in rows if "part" in p}


def check(number: int) -> list[str]:
    from cortex.calc.parts import discontinued

    d = folder(number)
    bad = [f"missing {n}" for n in ("team.toml", "standards.md", "inventory.yaml")
           if not (d / n).exists()]
    if bad:
        return bad
    t = team(number)
    if t["team"]["number"] != number:
        bad.append(f"team.toml says team {t['team']['number']}, folder says {number}")
    for key in ("name", "part_prefix"):
        if not t["team"].get(key):
            bad.append(f"team.toml [team] {key} is empty")
    if not t["robot"].get("motors"):
        bad.append("team.toml [robot] motors is empty")
    if t["design"]["mode"] not in MODES:
        bad.append(f"team.toml [design] mode must be one of {MODES}")
    for role, rows in inventory(number).items():
        for p in rows:
            if not p.get("what"):
                bad.append(f"inventory {role}: a row has no 'what'")
            if str(p.get("part", "")) in discontinued():
                bad.append(f"inventory {role}: {p['part']} is discontinued")
    return bad
