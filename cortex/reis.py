"""Get Reis's newest tools into `reis/`, keeping our changes. Run in a Cortex checkout, on a work branch.

    uv run python -m cortex.reis          is there anything new?
    uv run python -m cortex.reis update   merge it in

`reis/` is the `skills` folder of his repository, kept with git subtree. Git knows which of his versions we have, so it
brings in what he changed and leaves what we changed. Where both changed the same lines it stops and shows both.
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from .team import ROOT

HIS = "https://github.com/Reissimpson/claude-frc-design-tools"
MARK = "Reis's tools at "
SCRIPTS = (".py", ".js", ".cjs", ".mjs", ".sh", ".html")


def git(*args, cwd=ROOT, ok=True):
    got = subprocess.run(["git", *map(str, args)], cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    if ok and got.returncode:
        sys.exit(f"git {args[0]} failed: {(got.stderr or got.stdout).strip()}")
    return got.stdout.strip() if ok else got


def have(cwd=ROOT):
    """His commit that we have now: the last merge says it in its first line."""
    found = re.search(re.escape(MARK) + r"([0-9a-f]{40})", git("log", "-1", f"--grep=^{MARK}", "--format=%s", cwd=cwd))
    return found[1] if found else None


def main(argv=None, root=ROOT, his=HIS):
    p = argparse.ArgumentParser(prog="python -m cortex.reis", description=__doc__.split("\n")[0])
    p.add_argument("do", nargs="?", choices=["look", "update"], default="look")
    do = p.parse_args(argv).do
    if not (root / ".git").exists():
        sys.exit("This is an installed plugin, not a checkout. Mentors get Reis's updates with Cortex's own.")
    old = have(root)
    if not old:
        sys.exit(f"No commit here starts with '{MARK}'.")
    if do == "update":
        if git("status", "--porcelain", "--untracked-files=no", cwd=root):
            sys.exit("Commit your changes first, then run this again.")
        if git("branch", "--show-current", cwd=root) in ("", "main", "release"):
            sys.exit("Make a work branch first: git switch -c reis-update")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        up = Path(tmp) / "up"
        git("clone", "-q", his, up, cwd=root)
        new = git("rev-parse", "HEAD", cwd=up)
        if new == old:
            print(f"Nothing new: we have his latest, {new[:7]}.")
            return 0
        log = git("log", "--format=  %ad  %s", "--date=short", f"{old}..{new}", "--", "skills", cwd=up)
        print(f"New from Reis:\n{log}")
        names = git("diff", "--name-only", old, new, "--", "skills", cwd=up).splitlines()
        code = [n.replace("skills/", "reis/", 1) for n in names if n.endswith(SCRIPTS)]
        print(f"{len(names)} files, {len(code)} of them scripts.")
        if do == "look":
            print("To merge it in: python -m cortex.reis update")
            return 0
        git("subtree", "split", "-q", "--prefix=skills", new, "-b", "just-skills", cwd=up)
        git("fetch", "-q", up, "just-skills", cwd=root)
        merged = git("subtree", "merge", "--prefix=reis", "--squash", "-m", MARK + new, "FETCH_HEAD",
                     cwd=root, ok=False)
    both = git("diff", "--name-only", "--diff-filter=U", cwd=root)
    if both:
        print(f"Changed by him and by us:\n{both}\nPut the two together, `git add` them, then:\n"
              f'  git commit -m "{MARK}{new}"\nTo drop the update instead: git merge --abort')
        return 1
    if merged.returncode:
        sys.exit(f"The merge failed: {(merged.stderr or merged.stdout).strip()}")
    print("Merged. Before running anything of his, read what changed in the scripts:\n  git diff HEAD^1 -- reis\n"
          "Then: uv run --extra concept pytest -q")
    return 0


if __name__ == "__main__":
    sys.exit(main())
