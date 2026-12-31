import sys,json
from pathlib import Path
sys.path.insert(0,"../../reis/frc-parts")
import ready
M=Path("../maker-files"); fits=ready.fits(); out=Path("steps"); asm=Path("makers"); asm.mkdir(exist_ok=True)
want="sds-mk5n-a sds-mk5n-b wcp-0940 wcp-0941 wcp-0783 wcp-0799 wcp-2067 wcp-1492 am-0282 vh-109-v1.5 systemcore wcp-0558 ctre-pigeon-2-0 wcp-1475".split()
S={s["id"].lower():s for s in json.load(open(M/"sources.json"))}
print(sorted(S))
for k in want:
    s=S.get(k)
    if not s: print("??",k); continue
    f=M/s["files"][0]; fit=fits.get(s["url"]); nm=ready.slug(k)
    text,colors,notes=ready.step_text(f,fit,s["name"],s["maker"])
    (out/(nm+".step")).write_text(text,encoding="latin-1",newline="\n")
    a=ready.assembly(s["name"],s["maker"],nm+".step",fit,colors); (asm/(nm+".asm.txt")).write_text(a,encoding="utf-8",newline="\n")
    print("=====",nm,round(len(text)/1e6,2),notes, "box in",[[round(v/25.4,2) for v in b] for b in fit["box"]] if fit else None); print(a[:2600])
