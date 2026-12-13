"""tools/fs_lint.py: one small snippet per rule, and the repo's own FeatureScript stays clean."""

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("fs_lint", ROOT / "tools" / "fs_lint.py")
fs_lint = importlib.util.module_from_spec(_spec)
sys.modules["fs_lint"] = fs_lint
_spec.loader.exec_module(fs_lint)

PINS = "element abc123 version v1v1"


def rules(src, pins=None):
    return [f.rule for f in fs_lint.lint_text("t.fs", src, pins)]


def test_clean_code_has_no_findings():
    assert (
        rules("function f(a is number) returns number\n{\n    var b = a * 2;\n    return b;\n}\n")
        == []
    )


def test_brackets():
    assert rules("function f() {\n  var a = (1 + 2;\n}\n") == ["brackets"]
    assert rules("function f() {\n  var a = 1;\n") == ["brackets"]
    assert rules('function f() { var a = "(" ; } // {\n') == []  # strings and comments don't count


def test_names():
    assert rules("var b = s.box;") == ["name"]
    assert rules("var box = 3;") == ["name"]
    assert rules('var b = s["box"]; var box3 = 1;') == []
    assert rules("var x = s.is;") == ["name"]
    assert rules("var size = 3;") == ["name"]
    assert rules("function f(size is number) {}") == ["name"]
    assert rules("var n = size(list);") == []


def test_concat_next_to_equals():
    assert rules('var a = l.joint == es.name ~ ".lift";') == ["concat-eq"]
    assert rules('var a = es.name ~ ".lift" == l.joint;') == ["concat-eq"]
    assert rules('var a = l.joint == (es.name ~ ".lift");') == []
    assert rules('if (a == 1 && b ~ "x" == c) {}') == ["concat-eq"]
    assert rules('var a = x == 1;\nvar b = "p" ~ y;') == []
    assert rules('var a = f(x ~ "y") == z;') == []


def test_index_of():
    assert rules('var i = name.indexOf("x");') == ["index-of"]
    assert rules('var i = indexOf(name, "x");') == ["index-of"]
    assert rules("var i = indexOf(list, 3);") == []


def test_enum_must_be_exported_when_a_feature_input():
    src = (
        "enum Mode { A, B }\n"
        "export const f = defineFeature(function(context is Context, id is Id, d is map)\n"
        '    precondition\n    {\n        annotation { "Name" : "Mode" }\n'
        "        d.mode is Mode;\n    }\n    {\n    });\n"
    )
    assert rules(src) == ["enum-export"]
    assert rules(src.replace("enum Mode", "export enum Mode")) == []
    assert rules(src.replace("d.mode is Mode;", "d.mode is number;")) == []


SPACER = (
    'Spacer::robotSpacer(context, id, {"unitSystem" : 1, "location" : q, "spacerType" : 2,\n'
    '"hexSize" : 3, "snapOn" : false, "addProfileOffset" : false, "customWall" : false,\n'
    '"endBound" : 1, "depth" : 1, "oppositeDirection" : false, "startOffset" : false,\n'
    '"symmetric" : false, "hasSecondDirection" : false, "secondDirectionBound" : 1,\n'
    '"secondDirectionOppositeDirection" : true });'
)


def test_frc_inputs():
    assert rules(SPACER) == []
    short = SPACER.replace('"snapOn" : false, ', "")
    found = fs_lint.lint_text("t.fs", short, None)
    assert [f.rule for f in found] == ["frc-inputs"] and "snapOn" in found[0].message
    assert rules('Shaft::robotShaft(context, id, {"program" : 1});') == ["frc-inputs"]
    assert rules("Shaft::robotShaft(context, id, def);") == []  # built elsewhere: can't tell


def test_imports_match_the_pins():
    ok = 'Lib::import(path : "x/y/abc123", version : "v1v1");'
    assert rules(ok, PINS) == []
    assert rules(ok.replace("v1v1", "zzzz"), PINS) == ["import-pin"]
    assert rules(ok.replace("abc123", "qqq"), PINS) == ["import-pin"]
    assert rules('Lib::import(path : "abc123");', PINS) == ["import-pin"]
    assert rules('import(path : "onshape/std/common.fs", version : "3132.0");', PINS) == []


def test_finding_line_and_exit_code(tmp_path, capsys):
    f = tmp_path / "a.fs"
    f.write_text("// ok\nvar box = 1;\n", encoding="utf-8")
    assert fs_lint.main([str(f)]) == 1
    assert ":2: error: name:" in capsys.readouterr().out
    f.write_text("var a = 1;\n", encoding="utf-8")
    assert fs_lint.main([str(f)]) == 0


def test_the_repos_featurescript_lints_clean():
    pins = (ROOT / "docs" / "pins.md").read_text(encoding="utf-8")
    bad = [
        str(f)
        for fs in sorted((ROOT / "featurescript").rglob("*.fs"))
        for f in fs_lint.lint_text(fs.name, fs.read_text(encoding="utf-8"), pins)
    ]
    assert not bad, "\n".join(bad)
