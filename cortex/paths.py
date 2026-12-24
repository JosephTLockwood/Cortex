"""Where Cortex's code is and where a person's work goes.

- `CODE`: this checkout, or the installed Cortex plugin (tools, FeatureScript, game and team
  packs, docs). Read only for a mentor: the plugin replaces it on update.
- `WORK`: the work folder (settings `cortex.local.toml`, the game packs in use, concept files,
  recorded CX lines, caches). `CORTEX_WORK` if set, else the nearest folder at or above the
  current one holding `cortex.local.toml`, else `CODE` (developing in the repo: everything stays
  where it always was).
"""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
SETTINGS = "cortex.local.toml"


def find_work(start: Path | None = None) -> Path:
    env = os.environ.get("CORTEX_WORK")
    if env:
        return Path(env).resolve()
    here = (start or Path.cwd()).resolve()
    for d in (here, *here.parents):
        if (d / SETTINGS).exists():
            return d
    return CODE


WORK = find_work()

# Made in a new work folder: the same relative paths the docs use in the repo.
WORK_DIRS = ("games", "robots", "featurescript/concepts", "tests/concept/data", ".cache/cx")
# A work folder's permissions: Cortex's own commands and the browser, nothing destructive.
PERMISSIONS = {"permissions": {
    "allow": ["Bash(./cx *)", "Bash(uv run *)", "Bash(git status *)", "Bash(git diff *)",
              "Bash(git log *)", "mcp__claude-in-chrome__*"],
    "deny": ["Bash(git reset --hard *)", "Bash(git clean *)"]}}
SKIP = (".step", ".stp", ".pdf")  # downloads: fetched per work folder, with an OK

CLAUDE_MD = """# Cortex work folder

This folder holds one person's Cortex work: settings, game packs, rough robots (`robots/`), and
Onshape concept files and recorded CX lines if any. The Cortex tools and rules live in the Cortex
plugin; the session's startup line names its folder (`CORTEX=...`). **Read `CLAUDE.md` in that
folder before anything else and follow it.** Run its tools from this folder as
`uv run --project "<CORTEX>" python -m cortex.concept ...`; the docs it names are under
`<CORTEX>/docs/`. Rough robots' drawing files go in `robots/` here, their sizes in `games/<id>/`.
No startup line: run `/cortex:setup`.
"""


def games_root() -> Path:
    own = WORK / "games"
    return own if (own / "registry.yaml").exists() else CODE / "games"


def sync_packs(work: Path = WORK) -> tuple[list[str], list[str]]:
    """Copy the plugin's game packs into a work folder: every file it doesn't have yet. A file
    already there is never overwritten (markers, downloads and edits are the person's); one that
    differs from the plugin's is listed. Returns (copied, differ), paths inside games/."""
    src, dst = CODE / "games", work / "games"
    copied, differ = [], []
    if src.resolve() == dst.resolve():
        return copied, differ
    for f in sorted(src.rglob("*")):
        if not f.is_file() or f.suffix.lower() in SKIP:
            continue
        rel = f.relative_to(src)
        to = dst / rel
        if not to.exists():
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, to)
            copied.append(rel.as_posix())
        elif rel.name != "registry.yaml" and to.read_bytes() != f.read_bytes():
            differ.append(rel.as_posix())
    return copied, differ


def init_work(work: Path, team: int = 5712, document: str = "") -> list[str]:
    """Make `work` a Cortex work folder: its folders, settings (team 5712's defaults unless told
    otherwise; an existing settings file is left alone), the game packs, and a CLAUDE.md that
    points Claude at the Cortex rules. Returns what it did, one line each."""
    work = work.resolve()
    done = []
    for d in WORK_DIRS:
        (work / d).mkdir(parents=True, exist_ok=True)
    settings = work / SETTINGS
    if settings.exists():
        done.append(f"{SETTINGS} kept")
    else:
        text = (CODE / "cortex.example.toml").read_text(encoding="utf-8")
        text = text.replace("number = 5712", f"number = {team}")
        text = text.replace('work_document = ""', f'work_document = "{document}"')
        settings.write_text(text, encoding="utf-8")
        done.append(f"{SETTINGS} written (team {team})")
    copied, differ = sync_packs(work)
    line = f"game packs: {len(copied)} files copied"
    done.append(line + (f", {len(differ)} differ from the plugin's" if differ else ""))
    perms = work / ".claude" / "settings.json"
    if not perms.exists():
        perms.parent.mkdir(exist_ok=True)
        perms.write_text(json.dumps(PERMISSIONS, indent=2) + "\n", encoding="utf-8")
        done.append(".claude/settings.json written (Cortex commands and the browser allowed)")
    claude = work / "CLAUDE.md"
    if not claude.exists():
        claude.write_text(CLAUDE_MD, encoding="utf-8")
        done.append("CLAUDE.md written")
    return done


def main(argv: list[str] | None = None) -> int:
    import argparse

    ap = argparse.ArgumentParser(prog="python -m cortex.paths",
                                 description="Show or make a Cortex work folder.")
    ap.add_argument("--init", metavar="FOLDER", help="make FOLDER a work folder")
    ap.add_argument("--team", type=int, default=5712)
    ap.add_argument("--document", default="", help="the Onshape work document URL, if known")
    ap.add_argument("--sync", action="store_true", help="copy new game pack files from the plugin")
    a = ap.parse_args(argv)
    if a.init:
        for line in init_work(Path(a.init), a.team, a.document):
            print(line)
    elif a.sync:
        copied, differ = sync_packs()
        print(f"copied {len(copied)}" + "".join(f"\n  + {c}" for c in copied))
        print(f"differ {len(differ)} (kept yours)" + "".join(f"\n  ~ {d}" for d in differ))
    else:
        print(f"CORTEX={CODE}\nWORK={WORK}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
