"""Reach of the MK5n (hand A) with its two Krakens, from the frame's outside, inches. python -I trial/measure_reach.py"""
import json, sys
from pathlib import Path
import numpy as np
from OCP.STEPControl import STEPControl_Reader
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
M = Path(__file__).resolve().parent / "maker-files"
fits = json.loads((Path.home() / "Downloads/claude-frc-design-tools/skills/frc-parts/fits.json").read_text(encoding="utf-8"))["files"]
fit = lambda s: next(v for k, v in fits.items() if s in k)
def tris(shape, tol=.3):
    BRepMesh_IncrementalMesh(shape, tol, False, .3, True)
    out, e = [], TopExp_Explorer(shape, TopAbs_FACE)
    while e.More():
        f = getattr(TopoDS, "Face_s", None) and TopoDS.Face_s(e.Current()) or TopoDS.Face(e.Current()); L = TopLoc_Location(); t = (getattr(BRep_Tool, "Triangulation_s", None) or BRep_Tool.Triangulation)(f, L)
        if t:
            T = L.Transformation(); P = np.array([[p.X(), p.Y(), p.Z()] for p in (t.Node(i).Transformed(T) for i in range(1, t.NbNodes() + 1))])
            out.append(P[np.array([t.Triangle(i).Get() for i in range(1, t.NbTriangles() + 1)]) - 1])
        e.Next()
    return np.concatenate(out)
def load(name):
    r = STEPControl_Reader(); assert int(r.ReadFile(str(M / name))) == 1; r.TransferRoots(); return r.OneShape()
def basis(f):
    z, x = np.array(f["z"], float), np.array(f["x"], float); return np.stack([x, np.cross(z, x), z], 1), np.array(f["at"], float)
def seat(T, own, to):   # maker's face against the seat, facing each other
    A, a = basis(own); B, b = basis(to); B = B @ np.diag([1, -1, -1]); return (T - a) @ (B @ A.T).T + b
def spots(T, n=9):      # points all over each triangle
    w = np.array([(i / n, j / n, 1 - (i + j) / n) for i in range(n + 1) for j in range(n + 1 - i)])
    return np.einsum("wk,tkc->twc", w, T).reshape(-1, 3) / 25.4
mod = load("sds-mk5n-a.step"); mf = fit("19i-jhrW783")["frames"]
e, n = TopExp_Explorer(mod, TopAbs_SOLID), 0
while e.More():
    T = tris(e.Current()); lo, hi = T.reshape(-1, 3).min(0) / 25.4, T.reshape(-1, 3).max(0) / 25.4; print("solid", n, lo.round(2), hi.round(2)); n += 1; e.Next()
S = {"module": spots(tris(mod))}
for part, name, at in (("drive X60", "WCP-0940", "drive_motor"), ("steer X44", "WCP-0941", "steer_motor")):
    F = fit(name); print(name, {k: (v["at"], v["z"]) for k, v in F["frames"].items() if k in ("face", "back")})
    S[part] = spots(seat(tris(load(name + ".step")), F["frames"]["face"], mf[at]))
    print(part, "low", S[part].min(0).round(2), "high", S[part].max(0).round(2))
# file x is minus the reach on the long side, file z the reach on the short side, file y the height
for way, side, fore in (("LONG side sideways (Reis's way)", 0, 2), ("SHORT side sideways (other hand in each corner)", 2, 0)):
    print(way)
    for k, P in S.items():
        Q = np.abs(P); 
        near = (Q[:, fore] > 2) & (Q[:, fore] < 12.55) & (P[:, 1] > 1.235) & (P[:, 1] < 6.585)
        print("  %-10s reaches in %.2f anywhere; %.2f where the hinge plate stands; fore-aft %.2f; top %.2f" % (k, Q[:, side].max(), Q[near, side].max() if near.any() else 0, Q[:, fore].max(), P[:, 1].max()))
