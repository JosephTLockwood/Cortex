"""Every size of a rough robot worked out in our own Python, for thousands of sets of sizes at once and without starting
SolidCraft. It reads the formulas in the robot's own drawing commands (`side_view.commands`); none is copied here.

    known = values(idea.dims)                         the plain dimensions, as `sc_design.values` gives them
    sizes = Sizes(side_view.commands(idea))
    now = sizes.work({"arm": np.array([14.0, 15.5])}) every size, for two arms; what isn't named stays as drawn
    formula("travel - l4_lift", now)                  one more formula over them

Lengths go in and come out in inches, angles in degrees. A size that can't be worked out (links that don't meet) is nan:
SolidCraft would refuse it. How SolidCraft reads a formula was asked of 0.69.1 itself
(tests/concept/graded/formulas.json): a number without a unit is mm where a length is wanted, degrees where an angle is.
"""
import ast
import re
from functools import cache, reduce

import numpy as np

from cortex.concept.sc_design import MM, count

LENGTH, ANGLE, PLAIN = (1.0, 0.0), (0.0, 1.0), (0.0, 0.0)            # a kind: its powers of length and of angle
UNITS = {"mm": (1 / MM, LENGTH), "cm": (10 / MM, LENGTH), "m": (1000 / MM, LENGTH), "in": (1.0, LENGTH),
         "ft": (12.0, LENGTH), "deg": (1.0, ANGLE), "rad": (180 / np.pi, ANGLE)}
NUMBER = re.compile(r"(?<![\w.])((?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\s*(mm|cm|m|in|ft|deg|rad)\b")
Values = dict[str, "float | np.ndarray"]


class Unreadable(ValueError):
    """A formula that isn't in the part of SolidCraft's language known here."""


def _round(v):
    return np.sign(v) * np.floor(np.abs(v) + 0.5)                   # halves go away from zero


# name: (what it does, how many values it takes). Angles are degrees.
CALLS = {"sqrt": (np.sqrt, 1), "abs": (np.abs, 1), "floor": (np.floor, 1), "ceil": (np.ceil, 1), "round": (_round, 1),
         "sin": (lambda a: np.sin(np.radians(a)), 1), "cos": (lambda a: np.cos(np.radians(a)), 1),
         "tan": (lambda a: np.tan(np.radians(a)), 1), "asin": (lambda v: np.degrees(np.arcsin(v)), 1),
         "acos": (lambda v: np.degrees(np.arccos(v)), 1), "atan": (lambda v: np.degrees(np.arctan(v)), 1),
         "atan2": (lambda y, x: np.degrees(np.arctan2(y, x)), 2), "min": (lambda *v: reduce(np.minimum, v), 0),
         "max": (lambda *v: reduce(np.maximum, v), 0), "eq": (lambda a, b: np.abs(a - b) < 1e-9, 2),
         "if_": (lambda c, a, b: np.where(c, a, b) if np.ndim(c) else a if c else b, 3)}
WHOLE = {"floor", "ceil", "round"}                                    # SolidCraft rounds a length in mm


@cache
def _tree(text: str) -> ast.expr:
    """A formula as Python reads it, with `3 in` turned into a call."""
    if ">" in text or "<" in text or "**" in text or "//" in text:
        raise Unreadable(f"{text!r}: SolidCraft doesn't know that sign")
    if re.search(NUMBER.pattern + r"\s*\^", text):
        raise Unreadable(f"{text!r}: SolidCraft squares the unit there and not the number; write (2 in) ^ 2")
    python = re.sub(r"\bif\s*\(", "if_(", NUMBER.sub(r"unit_\2(\1)", text)).replace("^", "**").strip()
    try:
        return ast.parse(python, mode="eval").body
    except SyntaxError:
        raise Unreadable(f"{text!r} isn't a formula") from None


class _Reader:
    """One formula made into Python that works on plain numbers and arrays alike, lengths in inches. `kinds`: what each
    known name is; None: not known, and then nothing is checked."""

    def __init__(self, text: str, kinds: dict[str, tuple] | None):
        self.text, self.kinds = text, kinds
        code, self.kind = self.read(_tree(text))
        self.run = eval(f"lambda V, F: {code}", {"__builtins__": {}})  # noqa: S307  (made of the pieces below only)

    def no(self, why: str) -> Unreadable:
        return Unreadable(f"{self.text!r}: {why}")

    def same(self, parts: list[tuple[str, tuple]]) -> tuple[list[str], tuple]:
        """Values that are added or compared: a plain number among lengths is mm, among angles degrees."""
        kinds = {k for _, k in parts if k not in (PLAIN, None)}
        if len(kinds) > 1:
            raise self.no("it adds or compares a length and an angle, or an area")
        if any(k is None for _, k in parts):
            return [c for c, _ in parts], None
        kind = kinds.pop() if kinds else PLAIN
        return [f"({c} * {MM ** -kind[0]!r})" if k == PLAIN and kind[0] else c for c, k in parts], kind

    def read(self, n: ast.expr) -> tuple[str, tuple | None]:
        """Its Python and its kind."""
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return repr(float(n.value)), PLAIN
        if isinstance(n, ast.Name):
            if self.kinds is not None and n.id not in self.kinds:
                raise self.no(f"there is no size {n.id}")
            return f"V[{n.id!r}]", self.kinds[n.id] if self.kinds is not None else None
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub | ast.UAdd):
            code, kind = self.read(n.operand)
            return f"(-{code})" if isinstance(n.op, ast.USub) else code, kind
        if isinstance(n, ast.BinOp):
            (a, ka), (b, kb) = self.read(n.left), self.read(n.right)
            if isinstance(n.op, ast.Add | ast.Sub):
                (a, b), kind = self.same([(a, ka), (b, kb)])
                return f"({a} {'+' if isinstance(n.op, ast.Add) else '-'} {b})", kind
            if isinstance(n.op, ast.Mult | ast.Div):
                sign = 1 if isinstance(n.op, ast.Mult) else -1
                kind = None if None in (ka, kb) else (ka[0] + sign * kb[0], ka[1] + sign * kb[1])
                return f"({a} {'*' if sign > 0 else '/'} {b})", kind
            if isinstance(n.op, ast.Pow):
                if ka in (PLAIN, None):
                    return f"({a} ** {b})", ka
                if isinstance(n.right, ast.Constant):
                    return f"({a} ** {b})", (ka[0] * n.right.value, ka[1] * n.right.value)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and not n.keywords:
            return self.call(n.func.id, n.args)
        raise self.no("part of it isn't known here")

    def call(self, name: str, args: list[ast.expr]) -> tuple[str, tuple | None]:
        if name.startswith("unit_"):
            size, kind = UNITS[name[5:]]
            return repr(args[0].value * size), kind
        if name not in CALLS or (CALLS[name][1] or len(args)) != len(args) or not args:
            raise self.no(f"{name.strip('_')}() isn't known here, or not with {len(args)} values")
        codes, kinds = zip(*map(self.read, args), strict=True)
        kind = kinds[0]
        if name in ("sin", "cos", "tan", "asin", "acos", "atan"):
            turn = name in ("sin", "cos", "tan")
            if kind not in ((PLAIN, ANGLE, None) if turn else (PLAIN, None)):
                raise self.no(f"{name}() of a length" if turn else f"{name}() of something with a unit")
            kind = PLAIN if turn else ANGLE
        elif name == "sqrt":
            kind = kind and (kind[0] / 2, kind[1] / 2)
        elif name in WHOLE and kind == LENGTH:
            return f"(F[{name!r}]({codes[0]} * {MM}) / {MM})", kind
        elif name in ("atan2", "min", "max", "eq"):
            codes, kind = self.same(list(zip(codes, kinds, strict=True)))
            kind = {"atan2": ANGLE, "eq": PLAIN}.get(name, kind)
        elif name == "if_":
            branches, kind = self.same(list(zip(codes[1:], kinds[1:], strict=True)))
            codes = [codes[0], *branches]
        return f"F[{name!r}]({', '.join(codes)})", kind

    def __call__(self, v: Values):
        with np.errstate(all="ignore"):
            try:
                return self.run(v, _FUNCTIONS)
            except KeyError as e:
                raise self.no(f"there is no size {e.args[0]}") from None
            except (ZeroDivisionError, OverflowError):              # plain numbers; arrays give inf or nan
                return float("nan")


_FUNCTIONS = {n: f for n, (f, _) in CALLS.items()}
_loose = cache(lambda text: _Reader(text, None))


def formula(text: str, sizes: Values):
    """One formula over sizes already worked out (inches, degrees): a number, or an array when a size is one. Write
    every unit: which sizes are lengths isn't known here, so a plain number is only that number."""
    return _loose(str(text))(sizes)


class Sizes:
    """The sizes in a robot's drawing commands: `names` in order, and `kinds`."""

    def __init__(self, commands: list[tuple[str, dict]]):
        self.kinds: dict[str, tuple] = {}
        self._readers: dict[str, _Reader] = {}
        self._more: dict[str, _Reader] = {}
        for c, p in commands:
            if c == "parameters.add" and p.get("unit") != "text":
                self._add(p["name"], str(p["expression"]), p.get("unit"))

    def _add(self, name: str, text: str, unit: str | None):
        r = _Reader(text, self.kinds)
        told = {"": PLAIN, "deg": ANGLE, None: LENGTH if r.kind == PLAIN else r.kind}.get(unit)
        if told not in (PLAIN, LENGTH, ANGLE) or r.kind not in (told, PLAIN):
            raise Unreadable(f"{name} = {text}: neither a length, an angle nor a plain number, or not the one it says")
        if told == LENGTH and r.kind == PLAIN:                      # a bare number is mm
            r = _Reader(f"({text}) * (1 mm)", self.kinds)
        self.kinds[name], self._readers[name] = told, r

    @property
    def names(self) -> list[str]:
        return list(self._readers)

    def work(self, changed: Values | None = None) -> Values:
        """Every size, with these instead of their own numbers or formulas."""
        changed = changed or {}
        if unknown := changed.keys() - self._readers.keys():
            raise Unreadable(f"there is no size {', '.join(sorted(unknown))}")
        out: Values = {}
        for n, r in self._readers.items():
            out[n] = changed[n] if n in changed else r(out)
        return out

    def also(self, text: str | float, now: Values, kind: tuple | None = LENGTH):
        """One more expression from the drawing. `kind`: what is wanted; None: only a direction, any kind."""
        text = str(text)
        if text not in self._more:
            self._more[text] = _Reader(text, self.kinds)
        r = self._more[text]
        if kind is not None and r.kind not in (kind, PLAIN):
            raise Unreadable(f"{text!r} is not {'a length' if kind == LENGTH else 'an angle'}")
        v = r(now)
        return v / MM if kind == LENGTH and r.kind == PLAIN else v


def values(dims: dict[str, str]) -> dict[str, float]:
    """The dimensions worked out, with nothing drawn yet: what `sc_design.values` asks SolidCraft for."""
    todo = [("parameters.add", {"name": n, "expression": e, **count(e)}) for n, e in dims.items()]
    return {n: float(v) for n, v in Sizes(todo).work().items()}
