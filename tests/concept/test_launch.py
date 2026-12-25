"""Never more than two SolidCraft runs on the whole computer, whoever starts them. Python stands in for SolidCraft."""
import subprocess
import sys
import time

import pytest
from cortex.concept import launch

# each stand-in run writes when it began and when it ended
RUN = "import sys, time; a = time.time(); time.sleep(0.6); open(sys.argv[1], 'w').write(f'{a} {time.time()}')"
PROGRAM = """
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from cortex.concept import launch
launch.PLACES = [Path(p) for p in sys.argv[2:4]]
with ThreadPoolExecutor(3) as pool:
    list(pool.map(lambda n: launch.launch([sys.executable, "-c", sys.argv[4], f"{sys.argv[1]}_{n}.txt"]), range(3)))
"""


@pytest.fixture
def places(tmp_path, monkeypatch):
    """Places of the test's own, so it doesn't wait for a real SolidCraft."""
    found = [tmp_path / "1.lock", tmp_path / "2.lock"]
    monkeypatch.setattr(launch, "PLACES", found)
    return found


def test_two_programs_together_run_two_at_most(tmp_path, places):
    both = [subprocess.Popen([sys.executable, "-c", PROGRAM, str(tmp_path / name), *map(str, places), RUN])
            for name in "ab"]
    assert [p.wait(60) for p in both] == [0, 0]
    runs = [tuple(map(float, f.read_text().split())) for f in tmp_path.glob("*.txt")]
    assert len(runs) == 6
    at_once = [sum(a <= t < b for a, b in runs) for t, _ in runs]
    assert max(at_once) == 2                            # both places used, never a third


def test_a_program_that_is_killed_gives_its_place_back(tmp_path, places):
    """And what it had started ends with it, or a third SolidCraft could start beside it."""
    began, ended = tmp_path / "began", tmp_path / "ended"
    grandchild = f"import time; open(r'{began}', 'w').close(); time.sleep(4); open(r'{ended}', 'w').close()"
    child = f"import subprocess, sys; subprocess.run([sys.executable, '-c', {grandchild!r}])"
    holder = (f"import sys; from pathlib import Path; from cortex.concept import launch; "
              f"launch.PLACES = [Path(r'{places[0]}')]; launch.launch([sys.executable, '-c', {child!r}])")
    p = subprocess.Popen([sys.executable, "-c", holder])
    late = time.time() + 30
    while not began.exists():
        assert time.time() < late, "the stand-in never started"
        time.sleep(0.05)
    assert launch._lock(places[0]) is None              # it holds the place
    p.kill()
    p.wait()
    with launch.place():                                # free again: this would wait for ever if not
        pass
    time.sleep(4.5)
    assert not ended.exists()


def test_a_failed_run_says_why(tmp_path, places):
    cli = tmp_path / "cli.py"
    cli.write_text("import sys; sys.exit('no such file')")
    with pytest.raises(RuntimeError, match="no such file"):
        launch.script(sys.executable, str(cli), [], tmp_path / "x.json")
