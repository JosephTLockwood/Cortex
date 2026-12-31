"""Reis's tools in `reis/`: they are whole, run here, and still have our one change."""
import json
import random
import shutil
import subprocess
import sys

import pytest

from cortex import reis
from cortex.team import ROOT

REIS = ROOT / "reis"
node = pytest.mark.skipif(not shutil.which("node"), reason="Node is not installed")


def run(*args):
    return subprocess.run([str(a) for a in args], capture_output=True, text=True, encoding="utf-8")


def test_his_licence_and_every_skill_are_there():
    assert "MIT" in (REIS / "LICENSE").read_text(encoding="utf-8")
    assert len(list(REIS.glob("*/SKILL.md"))) == 9


def git(where, *args):
    who = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "init.defaultBranch=main"]
    got = subprocess.run(["git", *who, *args], cwd=where, capture_output=True, text=True, encoding="utf-8")
    assert got.returncode == 0, got.stderr
    return got.stdout.strip()


def commit(where, name, text, message):
    (where / name).parent.mkdir(parents=True, exist_ok=True)
    (where / name).write_text(text, encoding="utf-8")
    git(where, "add", "-A")
    git(where, "commit", "-qm", message)


def test_an_update_of_his_comes_in_and_our_change_stays(tmp_path, capsys, monkeypatch):
    for k in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{k}_NAME", "t")
        monkeypatch.setenv(f"GIT_{k}_EMAIL", "t@example.com")
    his, ours = tmp_path / "his", tmp_path / "ours"
    his.mkdir()
    ours.mkdir()
    git(his, "init", "-q")
    git(ours, "init", "-q")
    lines = [f"line {i}" for i in range(20)]
    commit(his, "skills/a/x.py", "\n".join(lines), "first")
    commit(ours, "own.txt", "ours", "ours")
    git(his, "subtree", "split", "-q", "--prefix=skills", "-b", "part")
    git(ours, "fetch", "-q", str(his), "part")
    mark = reis.MARK + git(his, "rev-parse", "HEAD")
    git(ours, "subtree", "add", "-q", "--prefix=reis", "--squash", "-m", mark, "FETCH_HEAD")
    commit(ours, "reis/a/x.py", "\n".join(["OURS", *lines[1:]]), "our change")
    assert reis.main([], root=ours, his=str(his)) == 0
    assert "Nothing new" in capsys.readouterr().out

    commit(his, "skills/a/x.py", "\n".join([*lines[:-1], "HIS"]), "second")
    with pytest.raises(SystemExit, match="work branch"):
        reis.main(["update"], root=ours, his=str(his))
    git(ours, "switch", "-qc", "reis-update")
    assert reis.main(["update"], root=ours, his=str(his)) == 0
    assert (ours / "reis/a/x.py").read_text(encoding="utf-8").split("\n") == ["OURS", *lines[1:-1], "HIS"]
    assert reis.main([], root=ours, his=str(his)) == 0
    assert "Nothing new" in capsys.readouterr().out

    commit(his, "skills/a/x.py", "\n".join(["ALSO HIS", *lines[1:]]), "same line")
    assert reis.main(["update"], root=ours, his=str(his)) == 1
    assert "reis/a/x.py" in capsys.readouterr().out


def test_our_change_to_the_sketch_tool_is_in():
    assert "rr: num(r.rr, 0)" in (REIS / "robot-sketch/page/model.js").read_text(encoding="utf-8")


@node
def test_a_new_sketch_is_made_and_checked(tmp_path):
    tool, f = REIS / "robot-sketch/tools/sketch.cjs", tmp_path / "try.json"
    assert run("node", tool, "new", f, "--name", "Try", "--length", 26, "--width", 26).returncode == 0
    assert json.loads(f.read_text(encoding="utf-8"))
    assert run("node", tool, "check", f).returncode in (0, 1)


def test_the_parts_catalog_answers_without_the_internet():
    got = run(sys.executable, REIS / "frc-parts/frcparts.py", "search", "WCP-0940", "--json")
    assert got.returncode == 0 and "WCP-0940" in got.stdout


def test_wires_that_touch_are_still_found_after_our_speed_up(monkeypatch):
    monkeypatch.syspath_prepend(str(REIS / "robot-wiring"))
    import wires

    r = random.Random(5)

    def path():
        p = [[r.uniform(0, 120) for _ in range(3)]]
        for _ in range(r.randint(1, 8)):
            q = list(p[-1])
            q[r.randrange(3)] += r.uniform(-60, 60)
            p.append(q)
        return p

    touches = 0
    for _ in range(150):
        new, laid = [(path(), 5.4)], [(str(i), path(), 1.6) for i in range(8)]
        slow = {n for p, d in new for n, q, e in laid if any(
            wires.gap(a, b, x, y) < (d + e) / 2 - .05
            for a, b in zip(p, p[1:], strict=False)
            for x, y in zip(q, q[1:], strict=False))}
        assert wires.touching(new, laid) == slow
        touches += len(slow)
    assert touches > 10
