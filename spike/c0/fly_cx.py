"""Spike C0: fly the concept's shots, read from the Onshape page's CX lines, with Cerebellum's
flight code against the real field mesh, and check the FeatureScript's own flight against
Cerebellum's (docs/concept_plan.md, results in spike/c0/RESULTS.md).

Run it with Cerebellum's environment (its field mesh, packs and flight code; nothing copied yet):

    uv run --project ../Cerebellum python spike/c0/fly_cx.py           # .cache/cx/latest.txt
    uv run --project ../Cerebellum python spike/c0/fly_cx.py --watch   # on every post from the page
    uv run --project ../Cerebellum python spike/c0/fly_cx.py --fake    # lines made here, no Onshape

One line per result.
"""

import argparse
import math
import re
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CEREBELLUM = ROOT.parent / "Cerebellum"
sys.path.insert(0, str(CEREBELLUM))

from cerebellum.field import load as load_field  # noqa: E402
from cerebellum.field import markers as field_markers  # noqa: E402
from cerebellum.flight import reach  # noqa: E402
from cerebellum.flight.fly import CLEAN, WHY, fly, piece  # noqa: E402

GAME, TARGET = "rebuilt_2026", "red_hub"
LATEST = ROOT / ".cache" / "cx" / "latest.txt"
CODES = ("MISS", "BLOCKED", "RIM", "CLEAN")
IN = 0.0254


def fake(stand=(-4.645, 0.2252), heading=0.0, hood=77.0, speed=6.25, lanes=4) -> str:
    """The CX exit lines spike_concept.fs prints, made with the same formulas (no Onshape)."""
    ball, a, h = 5.91 * IN, math.radians(hood), math.radians(heading)
    lines = [
        f"CX concept stand:{stand[0]},{stand[1]} heading_deg:{heading} hood_deg:{hood} "
        f"speed:{speed} lanes:{lanes}"
    ]
    for k in range(lanes):
        x = -8 * IN + 3 * IN * math.cos(a) - 0.4 * ball * math.sin(a)
        y = (k - (lanes - 1) / 2) * ball
        z = 23 * IN + 3 * IN * math.sin(a) + 0.4 * ball * math.cos(a)
        p = (
            stand[0] + x * math.cos(h) - y * math.sin(h),
            stand[1] + x * math.sin(h) + y * math.cos(h),
            z,
        )
        d = (math.cos(a) * math.cos(h), math.cos(a) * math.sin(h), math.sin(a))
        lines.append(
            f"CX exit lane:{k + 1} p:{p[0]:.4f},{p[1]:.4f},{p[2]:.4f} "
            f"d:{d[0]:.4f},{d[1]:.4f},{d[2]:.4f} speed:{speed}"
        )
    return "\n".join(lines)


def parse(text: str) -> tuple[list[dict], dict]:
    """Exits [{lane, p, d, speed}] and the FeatureScript's arcs {lane: {closest_m, apex_m, ...}}."""
    exits, arcs = [], {}
    for line in text.splitlines():
        fields = dict(re.findall(r"(\w+):(\S+)", line))
        if line.startswith("CX exit"):
            exits.append(
                {
                    "lane": int(fields["lane"]),
                    "p": np.array(fields["p"].split(","), float),
                    "d": np.array(fields["d"].split(","), float),
                    "speed": float(fields["speed"]),
                }
            )
        elif line.startswith("CX arc"):
            arcs[int(fields["lane"])] = fields
    return exits, arcs


def judge(text: str, field, pc, mark, err) -> list[str]:
    exits, arcs = parse(text)
    if not exits:
        return ["no CX exit lines"]
    out = []
    P = np.array([e["p"] for e in exits])
    D = np.array([e["d"] / np.linalg.norm(e["d"]) for e in exits])
    S = np.array([e["speed"] for e in exits])
    A = D.copy()  # a sphere: its axis does not matter
    free = fly(None, pc, P, S[:, None] * D, A, mark)
    real = fly(field, pc, P, S[:, None] * D, A, mark)
    for i, e in enumerate(exits):
        fs = arcs.get(e["lane"])
        agree = ""
        if fs:
            diff = abs(float(fs["closest_m"]) - free["closest"][i]) / IN
            agree = (
                f"; FeatureScript closest {float(fs['closest_m']):.4f} m vs Cerebellum "
                f"{free['closest'][i]:.4f} m ({'AGREE' if diff < 0.5 else 'DISAGREE'}, "
                f"{diff:.2f} in apart)"
            )
        why = f" ({WHY[real['why'][i]]})" if real["why"][i] else ""
        out.append(
            f"lane {e['lane']}: {CODES[real['code'][i]]}{why} on the field mesh at "
            f"{e['speed']:.2f} m/s{agree}"
        )
    clean = bool((real["code"] == CLEAN).all())
    robust = (
        bool(reach._robust(field, pc, mark, P, D, A, np.array([S[0]]), err)[0]) if clean else False
    )
    out.append(
        f"all {len(exits)} lanes: {'CLEAN' if clean else 'not clean'}; robust "
        f"(drag, speed {err['speed']:.0%}, pitch and heading {math.degrees(err['angle']):.1f} "
        f"deg, stand {reach.STAND_ERROR_M * 100:.0f} cm): {'yes' if robust else 'no'}"
    )
    speeds = np.arange(3.0, 12.01, 0.125)
    n = len(speeds)
    code = fly(
        field,
        pc,
        np.repeat(P[None], n, 0).reshape(-1, 3),
        (speeds[:, None, None] * D[None]).reshape(-1, 3),
        np.repeat(A[None], n, 0).reshape(-1, 3),
        mark,
    )["code"].reshape(n, len(exits))
    ok = speeds[(code == CLEAN).all(1)]
    out.append(
        "speed window from this stand (all lanes clean, 0.125 m/s steps): "
        + (
            f"{ok.min():.3f} to {ok.max():.3f} m/s ({ok.min() / 0.3048:.1f} to "
            f"{ok.max() / 0.3048:.1f} ft/s), {len(ok)} speeds"
            if len(ok)
            else "none"
        )
    )
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--watch", action="store_true")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--file", type=Path, default=LATEST)
    args = ap.parse_args()
    t0 = time.time()
    field, _ = load_field(GAME)
    pc = piece(GAME, "fuel")
    mark = field_markers.load(GAME)[TARGET]
    err = reach.scatter(GAME)
    print(f"field and {TARGET} loaded in {time.time() - t0:.1f} s", flush=True)
    if args.fake:
        text = fake()
        print("\n".join(judge(text, field, pc, mark, err)))
        return
    seen = None
    while True:
        stamp = args.file.stat().st_mtime if args.file.exists() else None
        if stamp != seen and stamp is not None:
            seen = stamp
            t1 = time.time()
            lines = judge(args.file.read_text(encoding="utf-8"), field, pc, mark, err)
            print(
                f"--- {time.strftime('%H:%M:%S')} ({time.time() - t1:.1f} s)\n" + "\n".join(lines),
                flush=True,
            )
        if not args.watch:
            if seen is None:
                print(f"no {args.file}")
            return
        time.sleep(0.5)


if __name__ == "__main__":
    main()
