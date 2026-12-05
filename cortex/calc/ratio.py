"""Ratio calculator: the net ratio of a chain of stages.

Port of ReCalc `app/lib/math/ratio.ts` at the commit in `cortex.calc.source`. ReCalc's net ratio is
driving / driven multiplied over the stages (output turns per input turn: 0.25 for 18T -> 72T);
`reduction` is its inverse (4.0, "4.00:1").
"""

from __future__ import annotations

from dataclasses import dataclass

from cortex.calc.source import CalcError, cite, teeth


def net_ratio(pairs) -> float:
    """ratio.ts L3-10: product of driving / driven; 1 for no stages, 0 if any driven is 0."""
    acc = 1.0
    for driving, driven in pairs:
        if driven == 0:
            return 0.0
        acc *= driving / driven
    return acc


def inverse_ratio(net: float) -> float:
    """ratio.ts L12-15."""
    return 0.0 if net == 0 else 1 / net


def stage_label(driving: float, driven: float) -> str:
    """ratio.ts L17-22: "4.00:1" for a reduction, "1:4.00" for a step-up, an em dash if invalid."""
    if not (driving > 0 and driven > 0):
        return "—"
    return f"{driven / driving:.2f}:1" if driving < driven else f"1:{driving / driven:.2f}"


@dataclass(frozen=True)
class RatioResult:
    stages: tuple[tuple[int, int], ...]
    net: float  # output turns per input turn
    source: str = cite("app/lib/math/ratio.ts", "3-22")

    @property
    def reduction(self) -> float:
        """Input turns per output turn (20.0 for a 20:1 reduction)."""
        return inverse_ratio(self.net)

    @property
    def label(self) -> str:
        return stage_label(self.net, 1.0) if self.net else "—"

    def report(self) -> str:
        parts = " -> ".join(f"{a}:{b} ({stage_label(a, b)})" for a, b in self.stages)
        return f"Ratio {self.label}: {parts}"


def gear_ratio(stages) -> RatioResult:
    """Net ratio of stages given as (driving teeth, driven teeth) pairs, motor side first."""
    try:
        pairs = [tuple(s) for s in stages]
    except TypeError:
        raise CalcError(f"stages must be (driving, driven) tooth pairs, got {stages!r}") from None
    if not pairs:
        raise CalcError("stages is empty: give at least one (driving, driven) pair")
    checked = []
    for i, pair in enumerate(pairs):
        if len(pair) != 2:
            raise CalcError(f"stage {i + 1} {pair!r} must be a (driving, driven) pair")
        checked.append(
            (teeth(pair[0], f"stage {i + 1} driving"), teeth(pair[1], f"stage {i + 1} driven"))
        )
    return RatioResult(tuple(checked), net_ratio(checked))
