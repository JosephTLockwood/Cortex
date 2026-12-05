"""Rebuild `cortex/calc/data/wcp.json` from ReCalc's WCP tables at the pinned commit.

    uv run python -m cortex.calc.ingest

ReCalc's ingest pipeline (`scripts/ingest/parsing/wcp/*.ts`) parses WCP's Shopify store (cached
in `vendors/WCP.yaml`) into `app/genData/WCP/*.json`, which the site and its Ratio Finder load.
We copy those generated tables, WCP rows only, unchanged (lengths stay in mm as ReCalc stores
them), and record each source file's path and SHA-256. Other vendors are dropped.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from cortex.calc.source import RECALC_COMMIT, RECALC_REPO, RECALC_TARBALL_SHA256, recalc_root

DATA = Path(__file__).with_name("data") / "wcp.json"
TABLES = ("gears", "pulleys", "sprockets", "belts", "planetaries")


def build(root: Path) -> dict:
    out: dict = {
        "source": {
            "repo": RECALC_REPO,
            "commit": RECALC_COMMIT,
            "tarball_sha256": RECALC_TARBALL_SHA256,
            "license": "MIT, Copyright 2026 Justin Tervay (licenses/LICENSE-RECALC.txt)",
            "note": "WCP rows of ReCalc's generated tables, unchanged; lengths in mm",
            "files": {},
        }
    }
    for table in TABLES:
        rel = f"app/genData/WCP/{table}.json"
        raw = (root / rel).read_bytes()
        rows = [r for r in json.loads(raw) if r.get("vendor") == "WCP"]
        out["source"]["files"][table] = {"path": rel, "sha256": hashlib.sha256(raw).hexdigest()}
        out[table] = rows
    return out


def dumps(data: dict) -> str:
    """One part per line, so a data update reads as a short diff."""
    parts = ['{\n "source": ' + json.dumps(data["source"], ensure_ascii=False)]
    for table in TABLES:
        rows = ",\n  ".join(json.dumps(r, ensure_ascii=False) for r in data[table])
        parts.append(f' "{table}": [\n  {rows}\n ]')
    return ",\n".join(parts) + "\n}\n"


def main() -> int:
    root = recalc_root()
    if root is None:
        print(f"ReCalc {RECALC_COMMIT[:7]} is not in .cache/recalc/src/ (download needs an OK)")
        return 1
    data = build(root)
    DATA.parent.mkdir(exist_ok=True)
    DATA.write_text(dumps(data), encoding="utf-8")
    print(DATA, {t: len(data[t]) for t in TABLES})
    return 0


if __name__ == "__main__":
    sys.exit(main())
