"""Starting SolidCraft's command line: where it is, and never more than two runs at once on the whole computer."""
import contextlib
import ctypes
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
from collections.abc import Iterator
from pathlib import Path

if os.name == "nt":
    import msvcrt
else:
    import fcntl

# At most two SolidCraft runs at once, below everything else the computer does. A precaution: it froze once with eight
# running and many other programs open, so the cause is not known (2026-12-22). GATE holds inside this program, the
# PLACES (a locked file each) between programs.
GATE = threading.BoundedSemaphore(2)
PLACES = [Path(tempfile.gettempdir()) / f"cortex_solidcraft_{n}.lock" for n in (1, 2)]
QUIETLY = {"creationflags": getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)}


def solidcraft() -> str | None:
    """SolidCraft's command line: SOLIDCRAFT_CLI, the PATH, or its per-user install folder; None without it."""
    local = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "SolidCraft" / "solidcraft-cli.exe"
    return (os.environ.get("SOLIDCRAFT_CLI") or shutil.which("solidcraft-cli")
            or (str(local) if local.is_file() else None))


def _lock(place: Path) -> int | None:
    """The locked file, or None if someone else has it. The system unlocks it when we close it, or die."""
    fd = os.open(place, os.O_RDWR | os.O_CREAT)
    try:
        if os.name == "nt":
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        return None
    return fd


@contextlib.contextmanager
def place() -> Iterator[None]:
    """One of the computer's two places for SolidCraft: waits until one is free."""
    with GATE:
        while (fd := next((f for p in PLACES if (f := _lock(p)) is not None), None)) is None:
            time.sleep(0.2)
        try:
            yield
        finally:
            os.close(fd)


def _tie(p: subprocess.Popen) -> int | None:
    """Tie a program, and all it starts, to this one: Windows ends them when the job is closed, also if we are killed.
    Otherwise SolidCraft would run on alone while its place already looked free."""
    if os.name != "nt":
        return None
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = ctypes.c_void_p
    job = k.CreateJobObjectW(None, None)
    # JOBOBJECT_EXTENDED_LIMIT_INFORMATION (144 bytes on 64-bit), its LimitFlags at byte 16: KILL_ON_JOB_CLOSE
    limits = ctypes.create_string_buffer(144)
    ctypes.c_uint32.from_buffer(limits, 16).value = 0x2000
    if not (job and k.SetInformationJobObject(ctypes.c_void_p(job), 9, limits, len(limits))
            and k.AssignProcessToJobObject(ctypes.c_void_p(job), ctypes.c_void_p(int(p._handle)))):
        error = ctypes.get_last_error()
        _untie(job)
        if p.poll() is None:                                # one that has already ended needs no tie
            p.kill()
            raise OSError(f"could not tie SolidCraft to this program (Windows error {error})")
        return None
    return job


def _untie(job: int | None) -> None:
    if job:
        ctypes.WinDLL("kernel32").CloseHandle(ctypes.c_void_p(job))


def launch(args: list[str], timeout: float = 180) -> subprocess.CompletedProcess:
    """Run SolidCraft's command line and wait for it. If it takes too long, or we are stopped, it goes too: the
    command line only starts the real program, which would carry on alone if just the command line were killed.
    Waiting for a place doesn't count as time taken."""
    with place():
        p = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                             errors="replace", **QUIETLY)
        job = _tie(p)
        try:
            out, err = p.communicate(timeout=timeout)
        except BaseException:
            _untie(job)
            job = None
            p.kill()
            p.communicate()
            raise
        finally:
            _untie(job)
    return subprocess.CompletedProcess(args, p.returncode, out, err)


def script(cli: str, verb: str, todo: list[dict], file: Path, *args: str) -> None:
    """Write commands to `file` and have SolidCraft do `verb` ("run", "snapshot") with them."""
    file.write_text(json.dumps(todo), encoding="utf-8")
    r = launch([cli, verb, str(file), *args])
    if r.returncode:
        raise RuntimeError(f"SolidCraft {verb} failed: {(r.stderr or r.stdout).strip()[-600:]}")
