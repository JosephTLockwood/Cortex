"""An example of our own gearbox between two plates: a Kraken X60 and two stages, 15:1 (docs/plan.md, step 13c).

    uv run python -m cortex.concept.start make two_stage
    uv run python -m cortex.concept.real_check two_stage FILE.sc --full
    uv run python -m cortex.concept.stack_view two_stage

It belongs to no robot. Copy it for a real one, give `why` its real reason, and add its load list. To move a stage along
the shafts, change `lane_1` or `lane_2`: both its gears go, and the spacers with them, at the next `make`.
"""
from cortex.calc import intake
from cortex.calc.strength import YIELD, Load, gear_tooth, hex_twist, together
from cortex.concept import gears
from cortex.concept.gears import Stage
from cortex.concept.kit import Kit

MOTOR, FIRST, SECOND = "Kraken X60", (12, 60), (20, 60)
AMPS = 40
DIMS = {
    "plate_t": ("0.25 in", "both plates"),
    "gap": ("1.625 in", "between the plates"),
    "lane_1": ("0.1875 in", "where the first stage's gears start, from the motor's plate"),
    "lane_2": ("0.8125 in", "where the second stage's gears start"),
    "near_y": ("0 in", "the inside of the motor's plate"),
    "centre_1": (gears.centre(*FIRST), "from the motor to the middle shaft, by the gears' teeth"),
    "centre_2": (gears.centre(*SECOND), "from the middle shaft to the last one"),
    "turn_1": ("20 deg", "how far up the middle shaft is, seen from the motor"),
    "turn_2": ("75 deg", "how far up the last shaft is, seen from the middle one"),
    "mid_x": ("centre_1 * cos(turn_1)", "the middle shaft, forward of the motor"),
    "mid_z": ("centre_1 * sin(turn_1)", "and up"),
    "out_x": ("mid_x + centre_2 * cos(turn_2)", "the last shaft, forward of the motor"),
    "out_z": ("mid_z + centre_2 * sin(turn_2)", "and up"),
}
REST = {"plate_t": "0.25 in"}
POSES = {"as drawn": {"plate_t": "0.25 in"}}
MOVES: list = []
SHAFTS = {"motor": ("0 in", "0 in"), "middle": ("mid_x", "mid_z"), "last": ("out_x", "out_z")}
STAGES = [Stage(("motor", FIRST[0]), ("middle", FIRST[1]), "lane_1"),
          Stage(("middle", SECOND[0]), ("last", SECOND[1]), "lane_2")]
POSTS = [("-1.35 in", "0.9 in"), ("-0.6 in", "-1.6 in"), ("mid_x + 1.3 in", "mid_z - 1.3 in"),
         ("out_x + 1.3 in", "out_z + 1.3 in"), ("out_x - 1.6 in", "out_z + 0.9 in")]


def build(values: dict[str, float] | None = None) -> Kit:
    k = Kit(DIMS, values)
    k.add("component.create", name="Frame", activate=False)
    rooms = [(SHAFTS[n], r) for n, r in (("motor", 1.35), ("middle", 0.85), ("last", 0.85))]
    rim = k.wrap([*rooms, *((p, 0.4) for p in POSTS)])
    k.sheet("Motor plate", rim, ("near_y", "near_y + plate_t"))
    k.sheet("Far plate", rim, ("near_y - gap - plate_t", "near_y - gap"))
    k.gearbox("Frame", (0, -1, 0), "Motor plate", "Far plate", SHAFTS, STAGES, motor=MOTOR, past={"last": 1.0},
              why="it is the example that shows how one is made; for 15:1 alone, buy the planetary")
    for n, p in enumerate(POSTS, 1):
        k.spread("Frame", p, (0, 1, 0), "Motor plate", "Far plate", f"post {n}")
    k.own("Frame", "Gearbox motor plate", ["Motor plate"], "GB-01", "the gearbox's plate with the motor on it")
    k.own("Frame", "Gearbox far plate", ["Far plate"], "GB-02", "the gearbox's other plate")
    return k


def loads(k: Kit) -> list[Load]:
    turn = [intake.torque(MOTOR, 1, r, AMPS) for r in (1, FIRST[1] / FIRST[0], gears.ratio(STAGES))]
    push, steel = f"motor at {AMPS} A, one tooth takes it all", 60e3
    grade, wide = "the gears' metal", gears.FACE[1] - gears.FACE[0]
    # Lewis form factors, 20 degrees full depth: 12T 0.245, 20T 0.322, 60T 0.422 (the usual textbook table)
    return [
        Load("motor gear, 12T", push, gear_tooth(turn[0], 12, wide=wide, form=0.245), steel, guess=grade),
        Load("20T gear", push, gear_tooth(turn[1], 20, wide=wide, form=0.322), YIELD["7075-T6"], guess=grade),
        Load("last 60T gear", push, gear_tooth(turn[2], 60, wide=wide, form=0.422), YIELD["7075-T6"], guess=grade),
        Load("last shaft", f"motor at {AMPS} A, twist only", together(0, hex_twist(turn[2])), YIELD["7075-T6"]),
    ]


def wires(k: Kit) -> list:
    return []                                            # the motor stands still
