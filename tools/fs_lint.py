"""A local lint for the FeatureScript traps in docs/playbook.md.

FeatureScript only runs on Onshape's servers, so a syntax slip costs a browser round
trip. Run this before `cx.push`:

    uv run python tools/fs_lint.py featurescript/*.fs

One line per finding, `file:line: severity: rule: message`; the exit code is 1 when any
error is found. Rules: brackets, name (box / is / size), concat-eq (== next to an
unbracketed ~), index-of, enum-export, frc-inputs (missing inputs to FRCDesign calls),
import-pin (imports not matching docs/pins.md).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Inputs FRCDesign's features need when called from code (docs/playbook.md, "Calling
# FRCDesign's features"): the published UIs have no defaults there. Keys of the calls that
# regenerate in featurescript/intake_otb.fs, which match the preconditions in
# .cache/featurescripts/*/released/{shaft,spacer,pulley}.
FRC_INPUTS: dict[str, set[str]] = {
    "robotShaft": {
        "program",
        "shaftSource",
        "presetShaft",
        "factoryGrooved",
        "factoryEnd",
        "shaftType",
        "hexType",
        "hexSize",
        "location",
        "endBound",
        "depth",
        "oppositeDirection",
        "startOffset",
        "symmetric",
        "hasSecondDirection",
        "mirrorShaft",
        "secondDirectionBound",
        "secondDirectionOppositeDirection",
        "modifyFirstEnd",
        "modifySecondEnd",
        "symmetricEnds",
    },
    "robotSpacer": {
        "unitSystem",
        "location",
        "spacerType",
        "hexSize",
        "snapOn",
        "addProfileOffset",
        "customWall",
        "endBound",
        "depth",
        "oppositeDirection",
        "startOffset",
        "symmetric",
        "hasSecondDirection",
        "secondDirectionBound",
        "secondDirectionOppositeDirection",
    },
    "robotPulley": {
        "unitSystem",
        "creationMethod",
        "locations",
        "beltType",
        "htdBeltWidth",
        "pulleyTeeth",
        "startOffset",
        "addFlanges",
        "addBore",
        "boreType",
        "hexWidth",
        "offsetBoreProfile",
        "entranceChamfer",
        "twoBelts",
        "offsetProfile",
        "oppositeDirection",
        "addMateConnectors",
        "index",
    },
}


class Finding:
    def __init__(self, path: str, line: int, severity: str, rule: str, message: str):
        self.path, self.line, self.severity, self.rule, self.message = (
            path,
            line,
            severity,
            rule,
            message,
        )

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.severity}: {self.rule}: {self.message}"


def strip(src: str, blank_strings: bool) -> str:
    """Drop comments (and blank string contents), keeping newlines so offsets map to lines."""
    out: list[str] = []
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        two = src[i : i + 2]
        if two == "//":
            while i < n and src[i] != "\n":
                i += 1
        elif two == "/*":
            j = src.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append("".join("\n" if ch == "\n" else " " for ch in src[i:j]))
            i = j
        elif c == '"':
            j = i + 1
            while j < n and src[j] != '"' and src[j] != "\n":
                j += 2 if src[j] == "\\" else 1
            seg = src[i : j + 1]
            out.append('"' + " " * (len(seg) - 2) + '"' if blank_strings and len(seg) >= 2 else seg)
            i = j + 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def check_brackets(path: str, code: str) -> list[Finding]:
    pairs = {")": "(", "]": "[", "}": "{"}
    stack: list[tuple[str, int]] = []
    found: list[Finding] = []
    for pos, ch in enumerate(code):
        if ch in "([{":
            stack.append((ch, pos))
        elif ch in pairs:
            if not stack:
                found.append(
                    Finding(path, line_of(code, pos), "error", "brackets", f"unmatched '{ch}'")
                )
                return found
            top, at = stack.pop()
            if top != pairs[ch]:
                found.append(
                    Finding(
                        path,
                        line_of(code, pos),
                        "error",
                        "brackets",
                        f"'{ch}' closes '{top}' opened on line {line_of(code, at)}",
                    )
                )
                return found
    if stack:
        top, at = stack[-1]
        found.append(
            Finding(path, line_of(code, at), "error", "brackets", f"'{top}' is never closed")
        )
    return found


NAME_RULES = [
    ("box", r"\.box\b", '`.box` read: `box` is reserved, read the key as s["box"]'),
    ("box", r"\bbox\s+is\b", "`box` used as a name (reserved)"),
    ("box", r"\b(?:var|const)\s+box\b", "`box` used as a name (reserved)"),
    ("box", r"\bbox\s*=(?!=)", "`box` used as a name (reserved)"),
    ("is", r"\.is\b", '`.is` read: `is` is a keyword, read the key as s["is"]'),
    ("is", r"\b(?:var|const)\s+is\b", "`is` used as a name (keyword)"),
    ("is", r"(?<![\w.])is\s*=(?!=)", "`is` used as a name (keyword)"),
    ("size", r"\b(?:var|const)\s+size\b", "`size` as a variable hides size()"),
    ("size", r"(?<![\w.])size\s+is\b", "`size` as a parameter hides size()"),
    ("size", r"(?<![\w.])size\s*=(?!=)", "`size` as a variable hides size()"),
    (
        "size",
        r"\.size\b(?!\s*\()",
        "`.size` key read: `size` is a trap as a map key, use another key",
    ),
]


def check_names(path: str, code: str) -> list[Finding]:
    found, seen = [], set()
    for name, pattern, msg in NAME_RULES:
        for m in re.finditer(pattern, code):
            line = line_of(code, m.start())
            if (name, line) not in seen:  # `var box = 1` matches two patterns: say it once
                seen.add((name, line))
                found.append(Finding(path, line, "error", "name", msg))
    return found


_STOP = set(";,?:{}")


def _operand_has_tilde(code: str, start: int, step: int) -> bool:
    """Walk from `start` by `step` at bracket depth 0: does a `~` show before the operand ends?"""
    depth, i, n = 0, start, len(code)
    while 0 <= i < n:
        c = code[i]
        if c in ")]" if step > 0 else c in "([":
            if depth == 0:
                return False
            depth -= 1
        elif c in "([" if step > 0 else c in ")]":
            depth += 1
        elif depth == 0:
            if c == "~":
                return True
            if (
                c in _STOP
                or code.startswith("&&", i)
                or code.startswith("||", i)
                or code[i - 1 : i + 1] == "||"
                or code[i - 1 : i + 1] == "&&"
            ):
                return False
            if c in "<>" and code[i - 1 : i + 1] != "->" and code[i : i + 2] != "->":
                return False
            if (
                c == "="
                and code[i - 1 : i + 1] not in ("==", "!=", "<=", ">=")
                and code[i : i + 2] != "=="
            ):
                return False
        i += step
    return False


def check_concat_eq(path: str, code: str) -> list[Finding]:
    found = []
    for m in re.finditer(r"[=!]=", code):
        if code[m.start() - 1 : m.start()] in "=!<>" and m.start() > 0:
            continue  # the second half of ===, or part of <=
        if _operand_has_tilde(code, m.end(), 1) or _operand_has_tilde(code, m.start() - 1, -1):
            found.append(
                Finding(
                    path,
                    line_of(code, m.start()),
                    "error",
                    "concat-eq",
                    "`==` binds tighter than `~`: bracket the concatenation",
                )
            )
    return found


def check_index_of(path: str, code: str, raw: str) -> list[Finding]:
    found = []
    for m in re.finditer(r"\.indexOf\s*\(|\bindexOf\s*\([^)]*\"", raw):
        found.append(
            Finding(
                path,
                line_of(code, m.start()),
                "error",
                "index-of",
                "no string indexOf in FeatureScript: return numbers or booleans from helpers",
            )
        )
    return found


def _match(text: str, open_at: int) -> int:
    depth = 0
    for i in range(open_at, len(text)):
        if text[i] in "([{":
            depth += 1
        elif text[i] in ")]}":
            depth -= 1
            if depth == 0:
                return i
    return -1


def check_enum_export(path: str, code: str) -> list[Finding]:
    enums = {m.group(2): bool(m.group(1)) for m in re.finditer(r"(export\s+)?\benum\s+(\w+)", code)}
    private = {name for name, exported in enums.items() if not exported}
    found = []
    for m in re.finditer(r"\bprecondition\b", code):
        brace = code.find("{", m.end())
        if brace < 0:
            continue
        end = _match(code, brace)
        body = code[brace:end]
        for um in re.finditer(r"\b\w+\s+is\s+(\w+)\b", body):
            if um.group(1) in private:
                found.append(
                    Finding(
                        path,
                        line_of(code, brace + um.start()),
                        "error",
                        "enum-export",
                        f"enum {um.group(1)} is a feature input but not exported from this studio "
                        '("Enum used as parameter type must be exported")',
                    )
                )
    return found


def _map_keys(text: str) -> set[str]:
    """Top-level string keys of a map literal `{ "a" : x, "b" : y }`."""
    keys, depth = set(), 0
    for i, c in enumerate(text):
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == '"' and depth == 1:
            m = re.match(r'"([^"\n]*)"\s*:(?!:)', text[i:])
            if m:
                keys.add(m.group(1))
    return keys


def check_frc_inputs(path: str, code: str) -> list[Finding]:
    found = []
    for feature, required in FRC_INPUTS.items():
        for m in re.finditer(rf"\b\w+::{feature}\s*\(", code):
            open_at = m.end() - 1
            end = _match(code, open_at)
            if end < 0:
                continue
            args = code[open_at : end + 1]
            brace = args.find("{")
            if brace < 0:
                continue  # the definition is built elsewhere: can't tell
            map_end = _match(args, brace)
            missing = sorted(required - _map_keys(args[brace : map_end + 1]))
            if missing:
                found.append(
                    Finding(
                        path,
                        line_of(code, m.start()),
                        "error",
                        "frc-inputs",
                        f"{feature} call is missing inputs: {', '.join(missing)}",
                    )
                )
    return found


IMPORT = re.compile(r"\bimport\s*\(([^)]*)\)")


def check_imports(path: str, code: str, pins: str | None) -> list[Finding]:
    found = []
    for m in IMPORT.finditer(code):
        body = m.group(1)
        line = line_of(code, m.start())
        pm = re.search(r'path\s*:\s*"([^"]*)"', body)
        vm = re.search(r'version\s*:\s*"([^"]*)"', body)
        if not pm:
            found.append(Finding(path, line, "error", "import-pin", "import without a path"))
            continue
        if not vm:
            found.append(
                Finding(
                    path, line, "error", "import-pin", f"import of {pm.group(1)} has no version"
                )
            )
            continue
        if pm.group(1).startswith("onshape/std/") or pins is None:
            continue
        element = pm.group(1).split("/")[-1]
        for what, value in (("path element", element), ("version", vm.group(1))):
            if value not in pins:
                found.append(
                    Finding(
                        path, line, "error", "import-pin", f"{what} {value} is not in docs/pins.md"
                    )
                )
    return found


def lint_text(path: str, raw: str, pins: str | None = None) -> list[Finding]:
    nocomment = strip(raw, blank_strings=False)
    code = strip(raw, blank_strings=True)
    found: list[Finding] = []
    found += check_brackets(path, code)
    found += check_names(path, code)
    found += check_concat_eq(path, code)
    found += check_index_of(path, code, nocomment)
    found += check_enum_export(path, code)
    found += check_frc_inputs(path, nocomment)
    found += check_imports(path, nocomment, pins)
    return sorted(found, key=lambda f: (f.line, f.rule))


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: fs_lint.py <file.fs>...", file=sys.stderr)
        return 2
    if argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    pins_file = ROOT / "docs" / "pins.md"
    pins = pins_file.read_text(encoding="utf-8") if pins_file.exists() else None
    errors = warnings = 0
    for arg in argv:
        p = Path(arg)
        if not p.is_file():
            print(f"{arg}: no such file", file=sys.stderr)
            errors += 1
            continue
        for f in lint_text(arg.replace("\\", "/"), p.read_text(encoding="utf-8"), pins):
            print(f)
            errors += f.severity == "error"
            warnings += f.severity != "error"
    n = len(argv)
    print(f"fs_lint: {n} file{'s' * (n != 1)}, {errors} error{'s' * (errors != 1)}, "
          f"{warnings} warning{'s' * (warnings != 1)}" + ("" if errors else " - OK to push"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
