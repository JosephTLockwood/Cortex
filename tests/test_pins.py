"""Every library import in featurescript/ is pinned and listed in docs/pins.md.

Phase B part 3: the shared placers could not be imported from "AI Design", which has no
version, so they were pushed into the concept document; the new pins went unlisted until
this test."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMPORT = re.compile(r'import\(path : "([^"]+)", version : "([^"]+)"\)')


def test_every_featurescript_import_is_in_the_pins():
    pins = (ROOT / "docs" / "pins.md").read_text(encoding="utf-8")
    missing = sorted(
        f"{fs.relative_to(ROOT)}: {path} @ {version}"
        for fs in (ROOT / "featurescript").rglob("*.fs")
        for path, version in IMPORT.findall(fs.read_text(encoding="utf-8"))
        if not path.startswith("onshape/std/") and version not in pins
    )
    assert not missing, "add these to docs/pins.md:\n" + "\n".join(missing)
