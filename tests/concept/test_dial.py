"""The dial page: what SolidCraft finds is always on it, only a set that SolidCraft passed completely counts, and a part
that stops is named instead of hidden. SolidCraft and the search are stand-ins here."""
import time
from types import SimpleNamespace

import pytest
from cortex.concept import dial, goals, moves, pack, side_view, tune

GAME, NAME = "crescendo_2024", "low_arm"
PATH = pack.GAMES / GAME / f"{NAME}.yaml"


def pick(name="coast", coast=3.0, **more):
    return tune.Pick(name, {"hinge_x": -6.54321}, {"coast": coast, "low": 7.5, "swing": 99.0}, {}, [], [], [], **more)


def hit(a="Arm", b="Ring", accepted=""):
    return moves.Hit(a, b, 0.2, 0.4, {"Arm:2": 30.0}, 0.05, accepted)


@pytest.fixture
def world(monkeypatch, tmp_path):
    """Everything dial.py calls, clear and quick; a test changes what it is about."""
    plan, idea = goals.read(PATH, GAME)
    robot = SimpleNamespace(unread=[], notes=[], sizes=SimpleNamespace(
        work=lambda sizes: goals.worked_out(idea, sizes), kinds={}))
    case = SimpleNamespace(plan=plan, idea=idea, robot=robot, now=goals.worked_out(idea),
                           text=lambda n, v: f"{v:.4f} in")
    now = {"coast": 6.95, "low": 7.5, "swing": 101.0}
    w = SimpleNamespace(overlaps={"hold": []}, hits=[], picks=[pick()], wrong=[], unknown=[], prove=lambda p: "",
                        accepted={}, out=tmp_path)

    def prove(case, design, picks):
        for p in picks:
            p.solid = ""                                            # as tune.prove does once the positions are clear
            p.solid = w.prove(p)

    def draw(path, *_):
        path.write_text("a design")

    judged = [goals.Judged(g, now[g.name], g.left(now[g.name], {})) for g in plan.goals]
    for where, name, new in (
            (tune, "read", lambda *_, **k: case), (tune, "judge", lambda *_, **k: SimpleNamespace(left={})),
            (tune, "table", lambda *_: tune.Table([], {}, judged, w.wrong, w.unknown)),
            (tune, "search", lambda *_, **k: w.picks), (tune, "prove", prove), (side_view, "build", draw),
            (side_view, "overlaps", lambda *_: w.overlaps), (side_view, "pictures", lambda *_: []),
            (side_view, "change", lambda *_: []), (dial.guesses, "find", lambda *_: []),
            (goals, "check", lambda *_: []),
            (moves, "check", lambda *_: [moves.Found("hold to amp", w.hits, *[moves.Gap()] * 3, 1, frozenset())])):
        monkeypatch.setattr(where, name, new)
    monkeypatch.setattr(side_view.robot_file(NAME), "ACCEPTED", w.accepted, raising=False)

    def run(search=True, minutes=10):
        d = dial.Run(dial.Dial(PATH, GAME), tmp_path, minutes).all(search)
        return d, (tmp_path / "page.html").read_text(encoding="utf-8"), dial.text(d)
    w.run = run
    return w


def test_every_hit_solidcraft_finds_is_told(world):
    world.overlaps = {"hold": [("Arm", "Rail left", 0.001)], "amp": [("Tip", "Amp back", 2.0)]}
    world.hits = [hit(), hit("Hinge tube", "Bumper back"), hit("Tip", "Wheel", accepted="we live with it")]
    d, page, text = world.run()
    for said in ("Arm is inside Rail left at hold", "Tip is inside Amp back at amp", "Arm goes into (up to 0.05 cu in) "
                 "Ring", "Hinge tube goes into"):
        assert said in page and said in text and "4 things to put right" in text
    assert "ACCEPTED by the team: we live with it" in page and "Wheel" not in " ".join(dial.wrong(d))


def test_a_position_hit_the_team_accepted_is_still_told(world):
    world.accepted[("amp", "Amp back", "Tip")] = "it bends"
    world.overlaps = {"amp": [("Tip", "Amp back", 2.0)]}
    d, page, _ = world.run()
    assert not d.solid.hits and "Accepted by the team: it bends" in page


def test_only_a_set_solidcraft_passed_counts(world):
    world.picks = [pick(), pick("low", coast=1.23)]
    world.prove = lambda p: "" if p.name == "coast" else "ring in: Roller goes into Ring"
    d, page, text = world.run()
    assert list(d.counting) == ["A"] and "Set B</th>" not in page and "1.23" not in page and "1.23" not in text
    assert "Roller goes into Ring" in page and "DOESN'T COUNT: ring in" in text and "-6.5432 in" in page
    assert "worked out for" not in page


def test_a_set_never_counts_halfway_or_when_solidcraft_stops(world):
    """tune.prove marks a set clear after its positions, before it looks at the moves."""
    seen = []

    def stops(p):
        assert p.counts                                             # so it is that moment
        d.save()
        seen.append((world.out / "page.html").read_text(encoding="utf-8"))
        raise side_view.Refused("the moves can't be checked")

    world.prove, d = stops, dial.Run(dial.Dial(PATH, GAME), world.out, 10)
    d.all(True)
    end = (world.out / "page.html").read_text(encoding="utf-8")
    assert not d.dial.counting and all("-6.5432" not in p and "to choose from" not in p for p in (*seen, end))
    assert seen and "the moves can&#x27;t be checked" in end


def test_no_time_left_is_said(world):
    d, page, _ = world.run(minutes=-1)
    assert not d.counting and "there was not enough time left" in page
    assert "Sets of sizes were found, but SolidCraft hasn" in " ".join(dial.verdict(d))


def test_the_search_leaves_time_and_says_when_it_was_cut_off(world, monkeypatch):
    def search(case, until, tell):
        assert 5 * 60 < until - time.time() <= 6 * 60               # of the ten minutes
        tell(tune.CUT_OFF)
        return []
    monkeypatch.setattr(tune, "search", search)
    _, page, _ = world.run()
    assert "the search ran out of time" in page


def test_goals_not_worked_out_yet_are_not_called_missing(world):
    case = tune.read()
    said = " ".join(dial.verdict(dial.Dial(PATH, GAME, case=case)))
    assert "worked out yet" in said and "no goals yet" not in said


def test_a_part_that_stops_is_named_and_the_rest_goes_on(world, monkeypatch):
    def stop(*_):
        raise RuntimeError("SolidCraft fell over")
    monkeypatch.setattr(moves, "check", stop)
    d, page, text = world.run()
    assert "SolidCraft fell over" in page and "SolidCraft fell over" in text and "Stop here" not in text
    assert "Moves of the robot as drawn" in page and d.sums and d.counting


def test_it_cant_be_drawn(world, monkeypatch):
    def stop(*_):
        raise side_view.Refused("The arm can't reach amp.")
    monkeypatch.setattr(side_view, "build", stop)
    d, page, text = world.run()
    assert "The arm can&#x27;t reach amp." in page and "not everything was looked at" in text and not d.counting


def goal(value, good=4.0):
    g = goals.Goal("coast", "how far it coasts", "less", f"{good} in", value="x")
    return goals.Judged(g, value, good - value)


@pytest.mark.parametrize("now, sets, hits, unknown, said", [
    (3.0, [], [], [], "Stop here"), (3.0, [], ["Arm meets Ring"], [], "put that right in the drawing"),
    (3.0, [], [], ["the gap"], "not everything was looked at"), (6.0, [3.0], [], [], "from 6 to 3 in, set A"),
    (6.0, [5.5], [], [], "Stop changing sizes"), (4.1, [3.9], [], [], "set A meets 1. Talk"),
    (6.0, [], [], [], "No better set"),
    (3.0, [2.9], ["Arm meets Ring"], [], "talk over the sets"),
    (6.0, [3.0, 5.0], [], [], "set A meets 1, B meets 0")])
def test_the_next_step_follows_the_stop_rule(now, sets, hits, unknown, said):
    d = dial.Dial(PATH, GAME, finished=True, solid=dial.Solid(hits=hits, done=True), table=tune.Table(
        [], {}, [goal(now)], [], unknown), picks=[pick(coast=v, solid="") for v in sets])
    assert said in " ".join(dial.verdict(d))
    assert bool(unknown) or "not everything" not in " ".join(dial.verdict(d))


def test_a_new_robot_without_goals_or_weights(world, monkeypatch, tmp_path):
    monkeypatch.setattr(tune, "table", lambda *_: tune.Table([], {}, [], [], []))
    monkeypatch.setattr(tune, "search", lambda *_, **k: [])
    monkeypatch.setattr(dial.weights, "sums", lambda *_: None)
    monkeypatch.setattr(goals, "check", lambda *_: ["low_arm.yaml: no goals", "turntable.yaml: no limits"])
    _, page, text = world.run()
    assert "write its goals, limits and ranges" in text and "no weights given yet" in page
    assert "no goals" in page and "no limits" not in page
