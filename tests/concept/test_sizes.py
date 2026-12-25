"""Our own sizes against SolidCraft's: the saved answers in `graded/` (its README says where they come from)."""
import gzip
import json
from pathlib import Path

import numpy as np
import pytest
from cortex.concept import side_view, sizes
from cortex.concept.sc_design import Design

GRADED = Path(__file__).parent / "graded"
DRAWN = json.loads(gzip.decompress((GRADED / "drawings.json.gz").read_bytes()))
SOLIDCRAFT = json.loads((GRADED / "sizes.json").read_text())
FORMULAS = json.loads((GRADED / "formulas.json").read_text())
MM = 25.4


def robot(name):
    return sizes.Sizes([tuple(c) for c in DRAWN[name]["commands"]])


@pytest.mark.parametrize("case", SOLIDCRAFT, ids=lambda c: f"{c['robot']} {len(c['changed'])}")
def test_every_size_is_solidcrafts(case):
    mine = robot(case["robot"]).work(case["changed"])
    assert mine.keys() == case["sizes"].keys()
    assert max(abs(mine[n] - v) for n, v in case["sizes"].items()) < 1e-6


def test_many_sets_at_once_are_the_same_as_one_by_one():
    cases = [c for c in SOLIDCRAFT if c["robot"].endswith("low_arm") and c["changed"]]
    names = sorted({n for c in cases for n in c["changed"]})
    r = robot(cases[0]["robot"])
    drawn = r.work()
    many = r.work({n: np.array([c["changed"].get(n, drawn[n]) for c in cases]) for n in names})
    for k, c in enumerate(cases):
        for n, v in c["sizes"].items():
            assert np.broadcast_to(many[n], len(cases))[k] == pytest.approx(v, abs=1e-6), n


@pytest.mark.parametrize("text, value, unit", FORMULAS, ids=[f[0] for f in FORMULAS])
def test_a_formula_reads_as_solidcraft_reads_it(text, value, unit):
    def work():
        return sizes.Sizes([("parameters.add", {"name": "a", "expression": "2 mm"}),
                            ("parameters.add", {"name": "f", "expression": text})]).work()["f"]
    if unit in ("refused", "mm2"):                          # an area is no size of a robot: refused here
        with pytest.raises(sizes.Unreadable):
            work()
    else:
        assert work() == pytest.approx(value / (MM if unit == "mm" else 1), abs=1e-9)


def test_what_cant_be_worked_out_is_no_number():
    r = sizes.Sizes([("parameters.add", {"name": "a", "expression": "2 in"}),
                     ("parameters.add", {"name": "b", "expression": "sqrt(a ^ 2 - (3 in) ^ 2)"})])
    assert np.isnan(r.work()["b"])                          # links that don't meet
    assert np.isnan(r.work({"a": np.array([2.0, 5.0])})["b"]).tolist() == [True, False]


@pytest.mark.parametrize("text", ["b + 1 in", "wat(3 in)", "3 in +", "__import__('os')", "a.real", "[1][0]",
                                  "a if a else a", "2 in ^ 2"])
def test_a_formula_not_known_here_is_never_guessed(text):
    with pytest.raises(sizes.Unreadable):
        sizes.Sizes([("parameters.add", {"name": "a", "expression": "2 in"}),
                     ("parameters.add", {"name": "f", "expression": text})])


def test_one_formula_over_sizes():
    assert sizes.formula("a / 2 + 1 in", {"a": np.array([2.0, 4.0])}).tolist() == [2.0, 3.0]
    with pytest.raises(sizes.Unreadable):
        sizes.formula("a + b", {"a": 1.0})


IDEAS = sorted(p for p in side_view.pack.GAMES.glob("*/*.yaml") if "robot:" in p.read_text(encoding="utf-8"))


def test_the_robots_there_are_today_can_all_be_worked_out():
    assert IDEAS
    for path in IDEAS:
        idea = side_view.load(path, path.parent.name)
        known = sizes.values(idea.dims)
        assert known.keys() == idea.dims.keys() and np.all(np.isfinite(list(known.values()))), path.name


def test_a_size_made_of_counts_is_a_count():
    """12 coral were told as 0.47: a plain product was taken as mm."""
    d = Design({})
    for name, text in (("rows", "4"), ("lanes", "3"), ("pitch", "5 in"), ("held", "rows * lanes"), ("row", "rows"),
                       ("up", "(rows - row + 1) * pitch"), ("bare", "rows * 1 mm")):
        d.parameter(name, text)
    now = sizes.Sizes(d.todo).work()
    assert now["held"] == 12 and now["row"] == 4 and now["up"] == pytest.approx(5)
    assert now["bare"] == pytest.approx(4 / MM)
