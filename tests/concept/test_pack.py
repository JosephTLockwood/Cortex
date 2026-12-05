"""Packs load, every number has a provenance, and the checkers catch a bad pack. Shared tests run on two games."""
import re
import shutil
from pathlib import Path

import pytest
import yaml
from cortex.concept import pack, quotes, units

REG = pack.registry()
TWO = [REG["reference"], "reefscape_2025"]


def test_units():
    assert units.to_si(1, "in") == pytest.approx(0.0254)
    assert units.to_si({"width": 12, "length": 24}, "in") == pytest.approx({"width": 0.3048, "length": 0.6096})
    assert units.pounds(units.to_si(125.5, "lb")) == pytest.approx(125.5)
    assert units.to_si("foam", "text") == "foam"
    with pytest.raises(ValueError, match="unknown unit"):
        units.to_si(1, "furlong")


@pytest.mark.parametrize("game", pack.game_ids())
def test_every_pack_is_clean(game):
    found, problems = pack.entries(game)
    assert problems == []
    assert len(found) > 50


@pytest.mark.parametrize("game", TWO)
def test_rule_values_convert(game):
    e = pack.find(game, "rules.yaml:rules.weight_max")
    assert e.kind == "cited" and 40 < e.si < 70  # kilograms


@pytest.mark.parametrize("game", pack.game_ids())
def test_quotes_are_on_their_pages(game):
    if not quotes.manual_path(game).exists():
        pytest.skip("manual not fetched")
    assert quotes.sha256(quotes.manual_path(game)) == pack.load(game, "game.yaml")["manual"]["sha256"]
    assert quotes.check(game) == []


def _copy(tmp_path, game, edit):
    """A copy of one pack with rules.yaml edited by `edit(rules)`."""
    dst = tmp_path / game
    shutil.copytree(pack.GAMES / game, dst, ignore=shutil.ignore_patterns("official"))
    doc = yaml.safe_load((dst / "rules.yaml").read_text(encoding="utf-8"))
    edit(doc["rules"])
    (dst / "rules.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize("game", TWO)
def test_uncited_number_is_caught(tmp_path, game):
    def edit(rules):
        rules["made_up"] = {"value": 42, "unit": "in"}
        rules["no_page"] = {"value": 1, "unit": "in", "quote": "x", "source": {}}
        rules["bad_unit"] = {"low": 1, "nominal": 2, "high": 3, "unit": "furlong", "assumption": "A-1", "basis": "b"}
        rules["bad_order"] = {"low": 3, "nominal": 2, "high": 1, "unit": "in", "assumption": "A-1", "basis": "b"}
    problems = pack.entries(game, _copy(tmp_path, game, edit))[1]
    assert len(problems) == 4
    for word in ("no quote, estimate or measurement", "without source.page", "unknown unit", "low <= nominal"):
        assert any(word in p for p in problems), word


@pytest.mark.parametrize("game", TWO)
def test_wrong_quote_is_caught(tmp_path, game):
    if not quotes.manual_path(game).exists():
        pytest.skip("manual not fetched")

    def edit(rules):
        rules["weight_max"]["quote"] = "The ROBOT weight must not exceed 400 lbs."
    bad = quotes.check(game, _copy(tmp_path, game, edit))
    assert len(bad) == 1 and "rules.weight_max" in bad[0]


def test_shared_code_names_no_game():
    """Games are data: a game's name or id in shared code is a game-shaped shortcut."""
    words = set()
    for g, text in REG["games"].items():
        words |= {g, g.rsplit("_", 1)[0], text.split(",")[0].lower()}
    code = Path(pack.__file__).parent
    for path in code.rglob("*.py"):
        low = path.read_text(encoding="utf-8").lower()
        for w in words:
            assert not re.search(rf"\b{re.escape(w)}\b", low), f"{path.name} names the game {w!r}"


def test_a_year_or_a_name_chooses_a_pack():
    ref = pack.registry()["reference"]
    name, year = ref.rsplit("_", 1)
    assert pack.choose(year) == pack.choose(name.upper()) == pack.choose(ref) == ref
    assert pack.choose("Reef Scape") == "reefscape_2025"
    with pytest.raises(ValueError, match="more than one"):
        pack.choose("20")
    with pytest.raises(ValueError, match="names no"):
        pack.choose("1999")
