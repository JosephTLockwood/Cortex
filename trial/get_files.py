"""Download the makers' files the lead OK'd on 2026-12-31, with Reis's frcparts.py. Run: python trial/get_files.py"""
import json, sys, time
from pathlib import Path
R = Path.home() / "Downloads/claude-frc-design-tools/skills/frc-parts"
sys.path.insert(0, str(R))
sys.dont_write_bytecode = True
import frcparts as f
OUT = Path(__file__).parent / "maker-files"
SDS, AM, WCP = "Swerve Drive Specialties", "AndyMark", "West Coast Products"
OK = {"sds-mk5n-a": SDS, "sds-mk5n-b": SDS, "wcp-1025": AM, "wcp-0783": AM, "am-0282": AM, "am-3583": AM, "systemcore": "Limelight",
      "ctre-pigeon-2-0": "Cross The Road Electronics", "rev-11-1850": "REV Robotics", "wcp-0940": WCP, "wcp-0941": WCP, "wcp-1475": WCP,
      "wcp-0558": WCP, "wcp-2053": WCP, "wcp-0799": WCP, "wcp-2067": WCP, "wcp-1492": WCP, "vh-109-v1.5": WCP}
parts, rows = {p["id"]: p for p in f.load()}, []
for i, maker in OK.items():
    p = dict(parts[i]); p["sources"] = [s for s in p["sources"] if s["manufacturer"] == maker and s.get("cad_url")]
    r = f.save(p, OUT, p["sources"][0].get("part_number", ""))
    size = [round(Path(x).stat().st_size / 1e6, 2) for x in r["files"]]
    rows.append({"id": i, "name": p["name"], "maker": maker, "url": r["url"], "files": [Path(x).name for x in r["files"]], "mb": size, "note": r["note"]})
    print(i, "|", p["name"], "|", rows[-1]["files"], size, "|", r["note"], flush=True)
    time.sleep(1)
(OUT / "sources.json").write_text(json.dumps(rows, indent=1))
