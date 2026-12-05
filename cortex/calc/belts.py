"""Belt calculator: centre distance for GT2 3 mm, HTD 5 mm and RT25 belts.

Port of ReCalc `app/lib/math/belts.ts` (and the pulley and belt models it uses) at the commit in
`cortex.calc.source`. The `_`-free functions below the API (`pitch_diameter`, `calculate_distance`,
...) are line-for-line ports working in mm, with ReCalc's own zero-for-nonsense behaviour, so they
can be checked against ReCalc's tests. `belt_centers` / `belt_for` are the API: lengths are strings
with units, and bad inputs raise `CalcError`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from cortex.calc import parts
from cortex.calc.source import CalcError, cite, positive_mm, teeth
from cortex.units import inches

# Profile -> pitch. ReCalc: GT2 3 mm, HTD 5 mm, RT25 0.25 in (ratioFinder.worker.ts L141-146).
PROFILES = {"GT2": 3.0, "HTD": 5.0, "RT25": 0.25 * 25.4}

_SNAP = 1e-9  # app/lib/utils.ts L3 FLOAT_NOISE


@dataclass(frozen=True)
class Pulley:
    """ReCalc `SimplePulley` (app/lib/models/Pulley.ts L6-31)."""

    teeth: int
    pitch_mm: float

    @property
    def pitch_diameter(self) -> float:
        # Pulley.ts L14: pitch * teeth / pi
        return self.pitch_mm * self.teeth / math.pi


def snap_to_integer(value: float) -> float:
    """app/lib/utils.ts L5-8."""
    nearest = round(value)
    return nearest if abs(value - nearest) < _SNAP else value


def round_to_nearest_multiple(value: float, multiple_of: int) -> int:
    """app/lib/utils.ts L10-15 (rounds *up* to a multiple)."""
    return math.ceil(snap_to_integer(value / multiple_of)) * multiple_of


def distance_between_pulleys(p1: Pulley, p2: Pulley, center: float) -> float:
    """Gap between the pitch circles. belts.ts L6-12."""
    return center - p1.pitch_diameter / 2 - p2.pitch_diameter / 2


def calculate_distance(p1: Pulley, p2: Pulley, belt_teeth: int, pitch_mm: float) -> float:
    """Centre distance for a belt. belts.ts L14-37."""
    b = 2 * belt_teeth * pitch_mm - math.pi * (p1.pitch_diameter + p2.pitch_diameter)
    diff = abs(p1.pitch_diameter - p2.pitch_diameter)
    to_sqrt = b * b - 8 * diff * diff
    if to_sqrt <= 0:
        return 0.0
    return (b + math.sqrt(to_sqrt)) / 8


def approximate_belt_pitch_length(p1: Pulley, p2: Pulley, center: float) -> float:
    """belts.ts L39-52."""
    d = p1.pitch_diameter - p2.pitch_diameter
    return 2 * center + (p1.pitch_diameter + p2.pitch_diameter) * math.pi / 2 + d * d / (4 * center)


def teeth_in_mesh(p1: Pulley, p2: Pulley, center: float, use: Pulley) -> int:
    """Teeth of `use` engaged with the belt. belts.ts L186-228."""
    if center == 0 or use.pitch_mm == 0:
        return 0
    if use == p1:
        mode = "larger" if p1.teeth > p2.teeth else "smaller"
    else:
        mode = "smaller" if p1.teeth > p2.teeth else "larger"
    d = abs(p1.pitch_diameter - p2.pitch_diameter) / 2
    if abs(d / center) > 1:  # Math.asin -> NaN
        return 0
    a = math.degrees(math.asin(d / center))
    half_wrap = 90 + a if mode == "larger" else 90 - a
    return math.floor(use.pitch_diameter * half_wrap * math.pi / 180 / use.pitch_mm + 1e-9)


def tim_factor(teeth_in_mesh: float) -> float:
    """Load factor for teeth in mesh. belts.ts L230-242."""
    for limit, factor in ((6, 1.0), (5, 0.8), (4, 0.6), (3, 0.4)):
        if teeth_in_mesh >= limit:
            return factor
    return 0.2


def _option(p1, p2, belt_teeth, pitch, center, extra, target) -> dict:
    distance = center + extra
    return {
        "belt_teeth": belt_teeth,
        "distance": distance,
        "p1_teeth_in_mesh": teeth_in_mesh(p1, p2, distance, p1),
        "p2_teeth_in_mesh": teeth_in_mesh(p1, p2, distance, p2),
        "gap": distance_between_pulleys(p1, p2, distance),
        # belts.ts L158-160: extra centre is excluded from the difference
        "difference": None if target is None else center - target,
    }


def _no_belt(belt_teeth: int = 0) -> dict:
    return {
        "belt_teeth": belt_teeth,
        "distance": 0.0,
        "p1_teeth_in_mesh": 0,
        "p2_teeth_in_mesh": 0,
        "gap": 0.0,
        "difference": 0.0,
    }


def closest_centers(p1: Pulley, p2: Pulley, desired: float, extra: float, multiple_of: int) -> dict:
    """The belts either side of a target centre: {"smaller", "larger"}. belts.ts L118-174."""
    minimum = (p1.pitch_diameter + p2.pitch_diameter) / 2
    if (
        0 in (p1.pitch_mm, p1.teeth, p2.pitch_mm, p2.teeth, desired, multiple_of)
        or desired < minimum
    ):
        return {"smaller": _no_belt(), "larger": _no_belt()}

    def solve(belt_teeth: int) -> dict:
        solved = calculate_distance(p1, p2, belt_teeth, p1.pitch_mm)
        if solved < minimum:
            return _no_belt()
        return _option(p1, p2, belt_teeth, p1.pitch_mm, solved, extra, desired)

    pl = approximate_belt_pitch_length(p1, p2, desired)
    larger = round_to_nearest_multiple(pl / p1.pitch_mm, multiple_of)
    return {"smaller": solve(larger - multiple_of), "larger": solve(larger)}


def custom_belt_center(p1: Pulley, p2: Pulley, belt_teeth: int, extra: float) -> dict:
    """Centre distance for a chosen belt. belts.ts L83-116."""
    if 0 in (p1.pitch_mm, p1.teeth, p2.pitch_mm, p2.teeth, belt_teeth):
        return _no_belt()
    solved = calculate_distance(p1, p2, belt_teeth, p1.pitch_mm)
    if solved <= 0:
        return _no_belt(belt_teeth)
    option = _option(p1, p2, belt_teeth, p1.pitch_mm, solved, extra, None)
    option["difference"] = 0.0
    return option


def is_smaller_suggested(result: dict) -> bool:
    """belts.ts L176-184."""
    s, g = result["smaller"], result["larger"]
    return s["belt_teeth"] > 0 and abs(s["difference"]) <= abs(g["difference"])


# --- API -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class BeltOption:
    """One belt and where it puts the pulleys. Lengths in mm; `*_in` gives inches."""

    profile: str
    belt_teeth: int
    center_mm: float
    difference_mm: float  # centre minus target (extra centre excluded, as ReCalc)
    p1_teeth_in_mesh: int
    p2_teeth_in_mesh: int
    gap_mm: float  # between the pitch circles
    wcp_belts: list[dict] = field(default_factory=list)

    @property
    def center_in(self) -> float:
        return inches(self.center_mm)

    @property
    def length_mm(self) -> float:
        return self.belt_teeth * PROFILES[self.profile]

    @property
    def tim_factor(self) -> float:
        return tim_factor(min(self.p1_teeth_in_mesh, self.p2_teeth_in_mesh))

    def line(self) -> str:
        skus = ", ".join(b["sku"] for b in self.wcp_belts) or "no WCP belt"
        return (
            f"{self.belt_teeth}T {self.profile}: centre {self.center_in:.3f} in "
            f"({inches(self.difference_mm):+.3f} in), teeth in mesh "
            f"{self.p1_teeth_in_mesh}/{self.p2_teeth_in_mesh}, gap {inches(self.gap_mm):.3f} in"
            f" [{skus}]"
        )


@dataclass(frozen=True)
class BeltResult:
    profile: str
    p1_teeth: int
    p2_teeth: int
    target_mm: float
    smaller: BeltOption | None
    larger: BeltOption | None
    suggested: BeltOption
    wcp_pulleys: list[dict]
    source: str = cite("app/lib/math/belts.ts", "118-184")

    def report(self) -> str:
        lines = [
            f"Belt {self.profile} {self.p1_teeth}T : {self.p2_teeth}T, target centre "
            f"{inches(self.target_mm):.3f} in"
        ]
        for name, opt in (("smaller", self.smaller), ("larger", self.larger)):
            mark = " (suggested)" if opt is self.suggested else ""
            lines.append(f"  {name}: {opt.line() if opt else 'none (pulleys would overlap)'}{mark}")
        return "\n".join(lines)


def _profile(profile) -> float:
    if profile not in PROFILES:
        raise CalcError(f"unknown belt profile {profile!r}: use one of {', '.join(PROFILES)}")
    return PROFILES[profile]


def _wrap(profile: str, raw: dict) -> BeltOption:
    pitch = PROFILES[profile]
    return BeltOption(
        profile,
        raw["belt_teeth"],
        raw["distance"],
        raw["difference"],
        raw["p1_teeth_in_mesh"],
        raw["p2_teeth_in_mesh"],
        raw["gap"],
        parts.belts(raw["belt_teeth"], pitch),
    )


def belt_centers(
    profile: str,
    p1_teeth: int,
    p2_teeth: int,
    center: str,
    *,
    extra_center: str = "0 in",
    tooth_increment: int = 5,
) -> BeltResult:
    """The belts (in steps of `tooth_increment` teeth) just shorter and longer than `center`.

    As ReCalc's Belt Calculator: `suggested` is the one closest to the target, the smaller on a tie.
    """
    pitch = _profile(profile)
    p1 = Pulley(teeth(p1_teeth, "p1_teeth"), pitch)
    p2 = Pulley(teeth(p2_teeth, "p2_teeth"), pitch)
    target = positive_mm(center, "center")
    extra = positive_mm(extra_center, "extra_center", allow_zero=True)
    step = teeth(tooth_increment, "tooth_increment")
    minimum = (p1.pitch_diameter + p2.pitch_diameter) / 2
    if target < minimum:
        raise CalcError(
            f"center {center!r} is less than the pulleys' pitch radii add up to "
            f"({inches(minimum):.3f} in): the pulleys would overlap"
        )
    raw = closest_centers(p1, p2, target, extra, step)
    smaller = _wrap(profile, raw["smaller"]) if raw["smaller"]["belt_teeth"] else None
    larger = _wrap(profile, raw["larger"]) if raw["larger"]["belt_teeth"] else None
    if larger is None:  # cannot happen: the larger belt is never shorter than the target
        raise CalcError(f"no {profile} belt fits a {center} centre")
    suggested = smaller if is_smaller_suggested(raw) else larger
    wcp = parts.pulleys(p1.teeth, pitch) + (
        parts.pulleys(p2.teeth, pitch) if p2.teeth != p1.teeth else []
    )
    return BeltResult(profile, p1.teeth, p2.teeth, target, smaller, larger, suggested, wcp)


def belt_for(
    profile: str, p1_teeth: int, p2_teeth: int, belt_teeth: int, *, extra_center: str = "0 in"
) -> BeltOption:
    """The centre distance a given belt sets (ReCalc's "custom belt")."""
    pitch = _profile(profile)
    p1 = Pulley(teeth(p1_teeth, "p1_teeth"), pitch)
    p2 = Pulley(teeth(p2_teeth, "p2_teeth"), pitch)
    n = teeth(belt_teeth, "belt_teeth")
    extra = positive_mm(extra_center, "extra_center", allow_zero=True)
    raw = custom_belt_center(p1, p2, n, extra)
    if raw["distance"] <= 0:
        raise CalcError(
            f"a {n}T {profile} belt is too short to wrap {p1.teeth}T and {p2.teeth}T pulleys"
        )
    # Our check (ReCalc's custom belt only refuses a centre <= 0): the pitch circles must not
    # overlap, as calculateClosestCenters requires for its belts.
    minimum = (p1.pitch_diameter + p2.pitch_diameter) / 2
    if raw["distance"] - extra < minimum:
        raise CalcError(
            f"a {n}T {profile} belt puts {p1.teeth}T and {p2.teeth}T pulleys "
            f"{inches(raw['distance'] - extra):.3f} in apart, less than their pitch radii "
            f"({inches(minimum):.3f} in): they would overlap"
        )
    return _wrap(profile, raw)
