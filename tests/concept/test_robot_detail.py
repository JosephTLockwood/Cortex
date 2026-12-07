"""Phase C part 2: the trench concept detailed one subsystem at a time ("Concept: trench two-lane, robot",
featurescript/robot_detail.fs, library "Cortex Library"). Posted from Part Studios "Trench Robot" (stage FRAME) and
"Trench Robot Shooter" (stage SHOOTER) as tests/concept/data/trench_robot_{frame,shooter}_cx.txt; the stage before
them is Phase C part 0's trench_detail_belt_cx.txt (blocks + the detailed intake). docs/phase_c_results.md."""
import re
from pathlib import Path

DATA = Path(__file__).parent / "data"


def lines(name: str) -> list[str]:
    return (DATA / name).read_text(encoding="utf-8").splitlines()


def fields(line: str) -> dict:
    return dict(re.findall(r"(\w+):(\S+)", line))


BEFORE = lines("trench_detail_belt_cx.txt")
FRAME = lines("trench_robot_frame_cx.txt")
SHOOTER = lines("trench_robot_shooter_cx.txt")


def pick(text: list[str], prefix: str) -> list[str]:
    return [x for x in text if x.startswith(prefix)]


def test_each_swap_keeps_the_connectors_hand_offs_and_exits():
    # the archetypes' contract: a detailed build has its block's connectors, so the piece's path and the shots
    # are the same lines at every stage
    for prefix in ("CX conn ", "CX handoff ", "CX exit ", "CX arc "):
        assert pick(FRAME, prefix) == pick(BEFORE, prefix), prefix
        assert pick(SHOOTER, prefix) == pick(BEFORE, prefix), prefix


def test_each_detailed_subsystem_says_so():
    def detailed(text):
        return {x.split()[2] for x in pick(text, "CX arch ") if x.endswith("detail:yes")}

    assert detailed(BEFORE) == {"intake"}
    assert detailed(FRAME) == {"intake", "frame"}
    assert detailed(SHOOTER) == {"intake", "frame", "shooter"}


def test_the_frame_detail_holds_the_mk5n_and_the_intake_feet():
    check = fields(pick(FRAME, "CX check frame_detail rails:")[0])
    assert check["module_bolts_on_holes"] == "16/16" and check["mk5n_connectors"] == "4"
    feet = pick(FRAME, "CX check intake_detail feet ")[0]
    assert feet.endswith("OK the towers bolt to the side rails (the corners are the MK5n's)")
    # surprise 2026-12-07: the towers stand over the rail, so a bolt on the MAX line hit the bracket's upright;
    # the down bolt sits between the upright and the rail's edge, in a drilled hole the gap line names
    assert float(fields(feet)["hole_edge_in"]) >= 0.19
    gaps = {x.split()[3].rstrip(":") for x in pick(FRAME, "CX intake_detail gap ")}
    assert "mounting" not in gaps and "rail_holes" in gaps


def test_every_fastener_set_passes():
    for text in (FRAME, SHOOTER):
        summaries = pick(text, "CX fastener summary ")
        assert summaries and all(x.endswith(" PASS") for x in summaries)


def test_the_shooter_detail():
    checks = {x.split()[3]: x for x in pick(SHOOTER, "CX check shooter_detail ")}
    assert checks["conn"].endswith("OK the connectors hold")
    assert fields(checks["drive"])["reduction"] == "1.5"
    hood = fields(checks["hood"])
    assert hood["clashes"] == "0" and hood["settings"] == "10"
    assert fields(checks["hardware"])["fastener_check"] == "PASS"
    # the archetype's hood squeezes the piece 20 % (cxHoodR, Phase C part 2; it was 49 % at 0.85 piece)
    assert float(fields(checks["squeeze"])["squeeze_pct"]) == 20 and checks["squeeze"].endswith(" OK")
    belts = pick(SHOOTER, "CX belt shooter_flywheel_")
    assert len(belts) == 2 and all(x.endswith(" OK") for x in belts)


def test_the_mass_follows_the_details():
    def total(text):
        return float(fields(pick(text, "CX mass total_lb:")[0])["total_lb"])

    def arch_lb(text, name):
        return float(fields(next(x for x in pick(text, "CX arch " + name + " ")))["mass_lb"])

    # each swap moves the robot's mass by the subsystem's change, nothing else
    assert abs((total(FRAME) - total(BEFORE)) - (arch_lb(FRAME, "frame") + arch_lb(FRAME, "intake")
                                                 - arch_lb(BEFORE, "frame") - arch_lb(BEFORE, "intake"))) < 0.02
    assert abs((total(SHOOTER) - total(FRAME)) - (arch_lb(SHOOTER, "shooter") - arch_lb(FRAME, "shooter"))) < 0.02
