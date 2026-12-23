"""S6: the low arm's Onshape layout (tools/low_arm_layout.js) matches its dimension list."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
LIST = ROOT / "games" / "crescendo_2024" / "low_arm_dimensions.md"
SOURCE = {"Game": "GAME", "Measured": "MEASURED", "Guess": "GUESS",
          "Team or choice": "TEAM OR CHOICE", "Worked out": "WORKED OUT"}
JS = """
global.window = { cx: {} }; global.location = { pathname: '/documents/a/w/b/e/c' };
require('./tools/onshape_layout.js'); require('./tools/low_arm_layout.js');
const L = window.cx.layout('e', window.lowArm.V);
for (const f of ['side', 'top', 'notes']) window.lowArm[f](L);
console.log(JSON.stringify(window.lowArm.V.map(([n, t, x, about]) => [n, t, L.val[n], about])));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_layout_matches_the_dimension_list():
    out = subprocess.run(["node", "-e", JS], cwd=ROOT, capture_output=True, text=True,
                         check=True).stdout
    made = {n: (t, v, about) for n, t, v, about in json.loads(out)}
    rows = re.findall(r"^\| `(\w+)` \| [^|]+ \| (-?[\d.]+)[^|]* \| ([^|]+) \|",
                      LIST.read_text(encoding="utf-8"), re.M)
    assert len(rows) > 40
    for name, value, source in rows:
        kind, got, about = made[name]
        got = got * 57.29577951308232 if kind == "A" else got
        assert got == pytest.approx(float(value), abs=1e-3), name
        assert about.startswith(SOURCE[source.strip()]), name
