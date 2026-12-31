#!/usr/bin/env python3
"""Is this robot finished? Lists what is still missing from the 3D design. Python 3.8 or later, no packages.

  python finished.py robot/project --wires robot/wires.json
  python finished.py robot/project --not-needed "robot signal light"

It follows every `use` line from main.asm.txt. Run it before you tell the user that a robot is done, and work through what
it lists. Leave something out with --not-needed only when the user said so. It counts parts. It doesn't judge the design.
"""
import argparse
import json
import re
import sys
from pathlib import Path

USE = re.compile(r'^\s*use (\w+) = (?:part|assembly)\("([^"]+)"', re.M)
# name: (words in the file name, how many)
NEED = {
    "swerve modules": (r"mk5|mk4|swerve|ttb_1706|rev_21_3005", 4),
    "drive and steering motors": (r"kraken_x\d+_wired|wcp_0940|wcp_0941|kraken|falcon|neo|vortex|rev_21_165", 8),
    "2x1 tube with a hole grid": (r"wcp_1025|wcp_0895|wcp_0896|grid|rev_21_\d+\.part|am_\d+\.part|ttb_\d+\.part", 4),
    "belly pan": (r"belly_pan|bellypan|electronics_pan", 1),
    "power hub": (r"rev_11_1850|pdh|pdp|power_distribution|ampd|14_806880|am_5754", 1),
    "robot controller": (r"systemcore|roborio|am_3000", 1),
    "radio": (r"wcp_1538|vh_109|radio", 1),
    "main breaker": (r"am_0282|breaker", 1),
    "battery": (r"wcp_1492|battery", 1),
    "robot signal light": (r"am_3583|rsl|signal_light", 1),
    "bumpers": (r"bumper", 1),
}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder")
    p.add_argument("--wires")
    p.add_argument("--not-needed", nargs="*", default=[])
    a = p.parse_args()
    folder, found, missing, stand_ins = Path(a.folder), [], [], []

    def walk(name, path):
        f = folder / (name + ".txt")
        if name.endswith(".step") or not f.exists():
            return
        text = re.sub(r"//[^\n]*", "", f.read_text(encoding="utf-8", errors="replace"))
        for m in USE.finditer(text):
            found.append((path + m[1], m[2]))
            if len(path) < 400:
                walk(m[2], path + m[1] + ".")
        if re.search(r"stand.?in", text, re.I):
            stand_ins.append(name)
    walk("main.asm", "")
    if not found:
        sys.exit("%s has no main.asm.txt with parts in it" % folder)
    skip = [n.lower() for n in a.not_needed]
    for what, (words, count) in NEED.items():
        # a wired motor holds the bare motor's file too, so count each place in the robot once
        hits = {path for path, name in found if not name.startswith("wire") and re.search(words, name, re.I)}
        hits = [h for h in hits if not any(h != o and h.startswith(o + ".") for o in hits)]
        ok = len(hits) >= count or what in skip
        print("%s  %s: %d%s" % ("ok     " if ok else "MISSING", what, len(hits), "" if ok else " of %d" % count))
        if not ok:
            missing.append(what)
    motors = sorted(path for path, name in found if re.search(r"kraken_x\d+_wired", name))
    ends = ""
    if a.wires and Path(a.wires).exists():
        ends = json.dumps(json.loads(Path(a.wires).read_text(encoding="utf-8"))["cables"])
    laid = any(name.startswith("wire_") for _, name in found)
    if laid and ends:
        for kind, port in (("power", ".power"), ("CAN", ".can_")):
            bare = [m for m in motors if m + port not in ends]
            print("%s  %s wire to every motor%s" % ("MISSING" if bare else "ok     ", kind, ": not to " + ", ".join(bare) if bare else ""))
            missing += [kind + " wires"] if bare else []
    elif "wires" not in skip:
        print("MISSING  wires%s" % (": give --wires robot/wires.json to check each motor" if laid else ""))
        missing.append("wires")
    if stand_ins:
        print("Stand-ins still in it: " + ", ".join(sorted(set(stand_ins))))
    print("Nothing on this list is missing. Now check clashes, joints, weight and the skill's own checks." if not missing
          else "Not finished: " + ", ".join(missing))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
