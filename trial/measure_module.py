"""How far SDS's MK5n reaches in from the frame's corner, from the maker's own file. python -I trial/measure_module.py a|b"""
import json, math, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
R = Path.home() / "Downloads/claude-frc-design-tools/skills/frc-parts"
sys.path.insert(0, str(R))
import xt_step
hand = sys.argv[1]
src = HERE / f"maker-files/sds-mk5n-{hand}.x_t"
step, missed = xt_step.convert(src.read_text(encoding="latin-1"), src.stem)
src.with_suffix(".step").write_text(step, encoding="latin-1", newline="\n")
fits = json.loads((R / "fits.json").read_text(encoding="utf-8"))["files"]
fit = next(v for k, v in fits.items() if {"a": "19i-jhrW783", "b": "1xV08Z-Ivc6"}[hand] in k)
print(hand, "bytes match the catalog's:", src.stat().st_size == fit.get("bytes"), "| notes", missed, "| solids", step.count("MANIFOLD_SOLID_BREP("))
print({k: v for k, v in fit["frames"].items()})
