"""R1: the page's REST layer (tools/onshape_rest.js) and the CX lines it reads back (cxSay)."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REST = (ROOT / "tools" / "onshape_rest.js").read_text(encoding="utf-8")
ARCH = (ROOT / "featurescript" / "archetypes" / "archetypes.fs").read_text(encoding="utf-8")


def test_every_archetype_cx_line_goes_through_cxsay():
    # a println of a CX line outside cxSay is missing from the cxLines variable cx.runRest reads
    say = ARCH[ARCH.index("export function cxSay("):]
    say = say[: say.index("\n}\n") + 3]
    rest = ARCH.replace(say, "")
    assert 'println("CX ' not in rest
    assert 'setVariable(context, "cxLines"' in say


def test_rest_uses_the_page_sign_in_only():
    # never API keys, OAuth or a signed request: those count toward the yearly API limit
    code = re.sub(r"//[^\n]*", "", REST)
    for bad in ("Authorization", "accessKey", "secretKey", "Bearer", "oauth"):
        assert bad.lower() not in code.lower(), bad
    assert "credentials: 'same-origin'" in REST
    assert "/api/v17" in REST


def test_rest_writes_only_in_the_work_document():
    api = REST[REST.index("cx.api = async function"):REST.index("// FeatureScript values")]
    assert re.search(r"method !== 'GET' && cx\.work !== d\) throw", api)
    # every Onshape call is in cx.api (the guard) or evalFs (a POST that changes nothing)
    calls = [m.start() for m in re.finditer(r"fetch\(['`]/api", REST)]
    inside = [
        (REST.index("cx.api = async function"), REST.index("// FeatureScript values")),
        (REST.index("cx.evalFs = async function"), REST.index("cx.cxLines = async function")),
    ]
    assert len(calls) == 2
    assert all(any(a < c < b for a, b in inside) for c in calls)


def test_rest_helper_functions_are_there():
    names = ("pushRest", "runRest", "cxLines", "evalFs", "features", "parts", "box", "mass",
             "setParams")
    for name in names:
        assert re.search(r"cx\." + name + r" = async function", REST), name
