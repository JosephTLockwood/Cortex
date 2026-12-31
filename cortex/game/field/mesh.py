"""The official field STEP as one triangle mesh in metres. Every triangle keeps the solid it came from, so solids can
be dropped (staged game pieces) or cropped later. The field is never a contact object: it is only queried.

`build` converts once per STEP checksum into .cache/concept/<game>/field/; `Field` answers distance and ray queries.
"""
import hashlib
import json
import re
import tempfile
import time
from pathlib import Path

import numpy as np
import yaml

from cortex import paths
from cortex.game import pack

BUILD = paths.WORK / ".cache" / "concept"   # git-ignored: meshes converted from the field STEPs
DEFLECTION_MM, ANGLE_RAD = 2.0, 0.5   # tessellation: chord error and angle between neighbouring facets
GRID = 2e-5                           # vertices closer than this (metres) are merged


def step_path(game: str, root: Path = pack.GAMES) -> Path:
    found = sorted((root / game / "field" / "official").glob("FE-*.step"))
    if len(found) != 1:
        raise FileNotFoundError(f"{game}: expected one field/official/FE-*.step, found {len(found)}")
    return found[0]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _parts(step: Path) -> list:
    """(assembly path, located shape) for every solid in the STEP, and for every shell that is in no solid."""
    from OCP.collections import Sequence_TDF_Label
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDF import TDF_Label
    from OCP.TDocStd import TDocStd_Document
    from OCP.TopAbs import TopAbs_SHELL, TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.XCAFDoc import XCAFDoc_DocumentTool
    from OCP.XCAFDoc import XCAFDoc_ShapeTool as Tool

    doc = TDocStd_Document(TCollection_ExtendedString("field"))
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    if reader.ReadFile(str(step)) != 1 or not reader.Transfer(doc):
        raise ValueError(f"cannot read {step}")
    parts = []

    def walk(label, loc, path):
        attr = TDataStd_Name()
        name = attr.Get().ToExtString() if label.FindAttribute(TDataStd_Name.GetID_s(), attr) else ""
        if Tool.IsReference_s(label):       # an instance: its name is the instance name ("Part <2>")
            loc = loc * Tool.GetLocation_s(label)
            target = TDF_Label()
            Tool.GetReferredShape_s(label, target)
            label = target
        path = path + [name] if name else path
        if Tool.IsAssembly_s(label):
            children = Sequence_TDF_Label()
            Tool.GetComponents_s(label, children, False)
            for i in range(1, children.Length() + 1):
                walk(children.Value(i), loc, path)
            return
        shape = Tool.GetShape_s(label).Moved(loc)
        for kind, avoid in ((TopAbs_SOLID, None), (TopAbs_SHELL, TopAbs_SOLID)):
            ex = TopExp_Explorer(shape, kind, avoid) if avoid else TopExp_Explorer(shape, kind)
            while ex.More():
                parts.append(("/".join(path), ex.Current()))
                ex.Next()

    free = Sequence_TDF_Label()
    XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()).GetFreeShapes(free)
    for i in range(1, free.Length() + 1):
        walk(free.Value(i), TopLoc_Location(), [])
    return parts


def cad_axes(game: str, root: Path = pack.GAMES) -> list[str]:
    """field.yaml frame.cad_axes: the pack's x, y, z as the CAD's axes, e.g. [x, -z, y] for a Y-up CAD. Default
    [x, y, z]: the CAD is already Z-up in the pack's frame."""
    path = root / game / "field" / "field.yaml"
    frame = ((yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("frame") or {}) if path.exists() else {}
    axes = [str(a).strip() for a in frame.get("cad_axes", ["x", "y", "z"])]
    if len(axes) != 3 or sorted(a.lstrip("-") for a in axes) != ["x", "y", "z"]:
        raise ValueError(f"{game}: field.yaml frame.cad_axes {axes} is not x, y and z once each (signs allowed)")
    return axes


def to_pack(points: np.ndarray, axes) -> np.ndarray:
    """CAD points into the pack's frame: column i is the CAD axis axes[i], negated when it starts with '-'."""
    return np.column_stack([points[:, "xyz".index(a.lstrip("-"))] * (-1.0 if a.startswith("-") else 1.0)
                            for a in axes]).astype(points.dtype)


def convert(step: Path, axes=("x", "y", "z")) -> dict:
    """Tessellate a STEP (millimetres) into V (n,3) float32 metres in the pack's frame (`axes`: cad_axes), T (m,3)
    int32, start (solids+1,) and names. Triangles are stored solid by solid: solid i owns T[start[i]:start[i+1]]."""
    from OCP.BRep import BRep_Builder, BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.StlAPI import StlAPI_Writer
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS, TopoDS_Compound

    parts = _parts(step)
    compound, builder = TopoDS_Compound(), BRep_Builder()
    builder.MakeCompound(compound)
    for _, shape in parts:
        builder.Add(compound, shape)
    BRepMesh_IncrementalMesh(compound, DEFLECTION_MM, False, ANGLE_RAD, True)
    counts = np.zeros(len(parts), np.int64)
    for i, (_, shape) in enumerate(parts):
        ex = TopExp_Explorer(shape, TopAbs_FACE)
        while ex.More():
            tri = BRep_Tool.Triangulation_s(TopoDS.Face(ex.Current()), TopLoc_Location())
            counts[i] += tri.NbTriangles() if tri is not None else 0
            ex.Next()
    # The STL writer walks the same faces in the same order in C++; reading its file back replaces a slow Python loop.
    with tempfile.TemporaryDirectory() as tmp:
        stl = Path(tmp) / "field.stl"
        writer = StlAPI_Writer()
        writer.ASCIIMode = False
        if not writer.Write(compound, str(stl)):
            raise ValueError(f"cannot tessellate {step}")
        raw = np.fromfile(stl, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), offset=84)
    if len(raw) != counts.sum():
        raise ValueError(f"{step.name}: {len(raw)} triangles written, {counts.sum()} counted; "
                         "solid tags would be wrong")
    points = to_pack(raw["v"].reshape(-1, 3) / 1000.0, axes)
    V, T = weld(points)
    return {"V": V, "T": T.reshape(-1, 3), "start": np.concatenate([[0], np.cumsum(counts)]).astype(np.int64),
            "names": np.array([name for name, _ in parts])}


def weld(points: np.ndarray):
    """Merge equal points (to GRID): the unique points and, for every input point, its index among them."""
    q = np.round(points.astype(np.float64) / GRID).astype(np.int64)
    q -= q.min(0)
    if q.max() >= 1 << 21:
        raise ValueError("mesh is larger than 40 m: not a field in metres")
    _, first, inverse = np.unique(q[:, 0] << 42 | q[:, 1] << 21 | q[:, 2], return_index=True, return_inverse=True)
    return points[first].astype(np.float32), inverse.astype(np.int32)


def build(game: str, root: Path = pack.GAMES, out: Path = BUILD, force: bool = False) -> dict:
    """Convert the game's field STEP unless .cache/concept/<game>/field/ already holds this STEP. Returns the record."""
    step = step_path(game, root)
    folder = out / game / "field"
    record, digest = folder / "mesh.json", sha256(step)
    axes = cad_axes(game, root)
    settings = {"step_sha256": digest, "deflection_mm": DEFLECTION_MM, "angle_rad": ANGLE_RAD, "cad_axes": axes}
    if not force and record.exists() and (folder / "mesh.npz").exists():
        old = json.loads(record.read_text(encoding="utf-8"))
        if all(old.get(k) == v for k, v in settings.items()):
            return old | {"cached": True}
    t0 = time.perf_counter()
    mesh = convert(step, axes)
    folder.mkdir(parents=True, exist_ok=True)
    np.savez(folder / "mesh.npz", **mesh)
    info = settings | {"step": step.name, "solids": len(mesh["names"]), "triangles": len(mesh["T"]),
                       "vertices": len(mesh["V"]), "seconds": round(time.perf_counter() - t0, 1)}
    record.write_text(json.dumps(info, indent=1), encoding="utf-8")
    return info | {"cached": False}


class Field:
    """A triangle mesh with a solid id per triangle. Queries are in metres."""

    def __init__(self, V, T, solid, names):
        self.V, self.T, self.solid, self.names = V, T, solid, names
        self._scene = None

    @classmethod
    def read(cls, game: str, out: Path = BUILD) -> "Field":
        with np.load(out / game / "field" / "mesh.npz") as d:
            solid = np.repeat(np.arange(len(d["names"]), dtype=np.int32), np.diff(d["start"]))
            return cls(d["V"], d["T"], solid, d["names"])

    def without(self, solids) -> "Field":
        """The field with these solids removed."""
        keep = ~np.isin(self.solid, np.asarray(list(solids), dtype=np.int64))
        return Field(self.V, self.T[keep], self.solid[keep], self.names)

    def spans(self):
        """Per solid that has triangles: (ids, first, end, corners, lo, hi). Solid ids[i] owns the triangle corners
        corners[3 * first[i]:3 * end[i]] and its bounding box runs from lo[i] to hi[i]."""
        order = np.argsort(self.solid, kind="stable")
        ids, first = np.unique(self.solid[order], return_index=True)
        corners = self.V[self.T[order]].reshape(-1, 3)
        return (ids, first, np.append(first[1:], len(order)), corners,
                np.minimum.reduceat(corners, first * 3), np.maximum.reduceat(corners, first * 3))

    def parts(self, depth: int = 1, match: str = "", each: bool = False) -> list[str]:
        """One line per assembly `depth` levels below the root (or per solid, with `each`) whose path matches the
        regular expression: name, number of solids, bounding box and centre in metres."""
        ids, _, _, _, lo, hi = self.spans()
        paths = ["/".join(str(n).split("/")[1:]) or str(n) for n in self.names[ids]]
        keys = np.array([f"{p} #{i}" if each else "/".join(p.split("/")[:depth])
                         for p, i in zip(paths, ids, strict=True)])
        keep = np.array([bool(re.search(match, p, re.IGNORECASE)) for p in paths])
        lines = []
        for key in sorted(set(keys[keep])):
            m = keep & (keys == key)
            a, b = lo[m].min(0), hi[m].max(0)
            lines.append(f"{key} | solids {m.sum()} | lo {a[0]:.3f},{a[1]:.3f},{a[2]:.3f} | hi {b[0]:.3f},{b[1]:.3f},"
                         f"{b[2]:.3f} | centre {(a[0] + b[0]) / 2:.3f},{(a[1] + b[1]) / 2:.3f},{(a[2] + b[2]) / 2:.3f}")
        return lines

    @property
    def scene(self):
        if self._scene is None:
            import open3d as o3d
            self._scene = o3d.t.geometry.RaycastingScene()
            self._scene.add_triangles(np.ascontiguousarray(self.V, np.float32),
                                      np.ascontiguousarray(self.T, np.uint32))
        return self._scene

    def distance(self, points) -> np.ndarray:
        """Distance from each point to the nearest field surface."""
        points = np.ascontiguousarray(np.atleast_2d(points), np.float32)
        return self.scene.compute_distance(points).numpy()

    def touching(self, points, radius: float) -> np.ndarray:
        """Which spheres of this radius, centred on the points, touch the field."""
        return self.distance(points) < radius

    def cast(self, origins, directions):
        """Rays against the field: the distance to the first hit (inf for none) and the solid that was hit (-1)."""
        rays = np.hstack([np.atleast_2d(origins), np.atleast_2d(directions)]).astype(np.float32)
        hit = self.scene.cast_rays(np.ascontiguousarray(rays))
        t, tri = hit["t_hit"].numpy(), hit["primitive_ids"].numpy()
        ok = np.isfinite(t)
        return t, np.where(ok, self.solid[np.where(ok, tri, 0)], -1)
