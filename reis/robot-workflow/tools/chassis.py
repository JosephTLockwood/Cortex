#!/usr/bin/env python3
"""Write the drivetrain of this robot from real parts, at any frame size. Python 3.8 or later, no packages.

  python chassis.py robot/project --width 27 --length 27 --cross 4.5 -4.5

It gives four MK5n swerve modules, each with a Kraken X60 to drive, a Kraken X44 to steer and their Powerpole boards, on
2x1 tube with a hole every half inch. All of it is the manufacturers' own CAD. First add the parts, in the same folder:

  python frcparts.py add @drivebase --into robot/project

--width and --length are the frame's outside in inches, without bumpers. --cross adds 2x1 tubes across the frame, each at
that many inches in front of the middle. X is width, +Y is the front, Z is up from the carpet.

It writes chassis.asm.txt, kraken_x60_wired.asm.txt and kraken_x44_wired.asm.txt. It prints what the next steps need:
heights, the space between the rails, the plugs for wires.py, and an outline for pan.json that clears the modules.
"""
import argparse
import json
import re
import sys
from pathlib import Path

# From the module's own file: its corner bolt sits in the middle of the tube, 1/2 in from the frame's outside.
TOP, BOTTOM, CORNER = 95.25, 44.45, 109.5375  # rail heights, and how far short of the outside a rail ends
NEED = ["sds_mk5n_a.asm", "sds_mk5n_b.asm", "wcp_0940.asm", "wcp_0941.asm", "wcp_1903.asm", "wcp_1904.asm", "wcp_1025.part"]


def wired(folder, name, motor, cover, board):
    own = (folder / (motor + ".asm.txt")).read_text(encoding="utf-8")
    ports = [m[0] for m in re.finditer(r"^  frame (?:face|back|power|can_a|can_b) = .*$", own, re.M)]
    return "\n".join(['partdown 3', 'assembly "Kraken %s with its Powerpole board" {' % name,
                      "  // The manufacturer's motor without its own cover, and the board that takes the cover's place",
                      '  use motor = assembly("%s.step", without: [%s[%d]])' % (motor, motor, cover),
                      '  use board = assembly("%s.asm")' % board,
                      "  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])",
                      "  joint board_seat = fixed(seat, board.motor)"] + ports + ["}", ""])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder")
    p.add_argument("--width", type=float, default=27)
    p.add_argument("--length", type=float, default=27)
    p.add_argument("--cross", type=float, nargs="*", default=[])
    a = p.parse_args()
    folder = Path(a.folder)
    missing = [n for n in NEED if not (folder / (n + ".txt")).exists()]
    if missing:
        sys.exit("Missing in %s: %s\nRun first: python frcparts.py add @drivebase --into %s" % (folder, ", ".join(missing), folder))
    hx, hy = a.width * 12.7, a.length * 12.7
    if min(hx, hy) < 215:
        sys.exit("Four of these modules need a frame of at least 17 x 17 in")
    mm = lambda v: "0" if abs(v) < 1e-9 else ("%.4f" % v).rstrip("0").rstrip(".") + " mm"
    out = ["partdown 3",
           "// Written by chassis.py for a %g x %g in frame. Run it again to change the size." % (a.width, a.length),
           'assembly "CHASSIS" {']

    def rail(name, length, at, x):
        out.append('  use %s = part("wcp_1025.part", length: %s)' % (name, mm(length)))
        out.append("  frame %s_at = place(origin: [%s, %s, %s], z: [0, 0, 1], x: %s)" % (name, mm(at[0]), mm(at[1]), mm(TOP), x))
        out.append("  joint %s_seat = fixed(%s_at, %s.top, same_way: true)" % (name, name, name))
    rail("rail_right", 2 * (hy - CORNER), (hx - 12.7, 0), "[0, 1, 0]")
    rail("rail_left", 2 * (hy - CORNER), (12.7 - hx, 0), "[0, 1, 0]")
    rail("rail_front", 2 * (hx - CORNER), (0, hy - 12.7), "[1, 0, 0]")
    rail("rail_back", 2 * (hx - CORNER), (0, 12.7 - hy), "[1, 0, 0]")
    for n, y in enumerate(a.cross, 1):
        rail("cross_%d" % n, 2 * (hx - 25.4), (0, y * 25.4), "[1, 0, 0]")
    out.append("  // The module comes in two hands. This way round, every motor stays inside the frame")
    for name, hand, sx, sy, x in (("fr", "a", 1, 1, "[0, -1, 0]"), ("bl", "a", -1, -1, "[0, 1, 0]"),
                                  ("fl", "b", -1, 1, "[-1, 0, 0]"), ("br", "b", 1, -1, "[1, 0, 0]")):
        out += ['  use module_%s = assembly("sds_mk5n_%s.asm")' % (name, hand),
                "  frame corner_%s = place(origin: [%s, %s, %s], z: [0, 0, 1], x: %s)"
                % (name, mm(sx * (hx - 12.7)), mm(sy * (hy - 12.7)), mm(TOP), x),
                "  joint module_%s_seat = fixed(corner_%s, module_%s.mount)" % (name, name, name)]
        for job, motor in (("drive", "x60"), ("steer", "x44")):
            out += ['  use %s_%s = assembly("kraken_%s_wired.asm")' % (job, name, motor),
                    "  joint %s_%s_seat = fixed(module_%s.%s_motor, %s_%s.face)" % (job, name, name, job, job, name)]
    (folder / "chassis.asm.txt").write_text("\n".join(out + ["}", ""]), encoding="utf-8")
    (folder / "kraken_x60_wired.asm.txt").write_text(wired(folder, "X60", "wcp_0940", 1, "wcp_1903"), encoding="utf-8")
    (folder / "kraken_x44_wired.asm.txt").write_text(wired(folder, "X44", "wcp_0941", 0, "wcp_1904"), encoding="utf-8")
    quarter = [(hx - 1, hy - 161), (hx - 188, hy - 161), (hx - 188, hy - 90), (hx - 208, hy - 90), (hx - 208, hy - 1)]
    outline = quarter + [(-x, y) for x, y in reversed(quarter)] + [(-x, -y) for x, y in quarter] + [(x, -y) for x, y in reversed(quarter)]
    print("Wrote chassis.asm.txt. In main.asm.txt: use chassis = assembly(\"chassis.asm\"), joint = fixed(world, chassis.world, same_way: true)")
    print("Rails: 25.4 mm wide, underside at Z %g, top at Z %g. Inside the rails: X +-%g, Y +-%g mm" % (BOTTOM, TOP, hx - 25.4, hy - 25.4))
    print("Modules and motors: keep |X| over %g with |Y| over %g free, from Z 36 to 157" % (hx - 208, hy - 161))
    print("Plugs: chassis.drive_XX.power, .can_a and .can_b, the same for steer_XX, with XX = fr, fl, br, bl")
    print("Belly pan under the rails, for pan.json: \"z\": %g, \"outline\": %s" % (BOTTOM, json.dumps([[round(x, 1), round(y, 1)] for x, y in outline])))
    print("Belly pan on top of the rails: \"z\": %g with a 3.175 mm sheet, and an outline that stays off the modules too" % (TOP + 3.175))


if __name__ == "__main__":
    main()
