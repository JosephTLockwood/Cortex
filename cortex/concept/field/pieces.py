"""Find the game pieces that the field CAD stages on the field, so they can be dropped from the mesh. A solid is a
staged piece when its size matches a piece in the pack's pieces.yaml; nothing here knows any game."""
import numpy as np

from cortex.concept import pack

# shape in pieces.yaml -> the three dimension keys that give the piece's extents
EXTENT_KEYS = {
    "sphere": ("diameter", "diameter", "diameter"),
    "cylinder": ("diameter", "diameter", "length"),
    "torus": ("outer_diameter", "outer_diameter", "thickness"),
    "box": ("length", "width", "height"),
}
TOL_M, TOL_FRAC = 0.004, 0.03   # a solid matches when every extent is within 4 mm + 3 % (tessellation, CAD rounding)


def extents(game: str, root=pack.GAMES) -> dict:
    """Every piece's three extents in metres, smallest first. Pieces with a shape this module does not know are
    left out."""
    found = {e.where: e for e in pack.entries(game, root)[0]}
    out = {}
    for name, piece in pack.load(game, "pieces/pieces.yaml", root)["pieces"].items():
        keys = EXTENT_KEYS.get(piece.get("shape"))
        dims = [found.get(f"pieces/pieces.yaml:pieces.{name}.dimensions.{k}") for k in keys or ()]
        if keys and all(dims):
            out[name] = (piece["shape"], tuple(sorted(d.si for d in dims)))
    return out


def _oriented_extents(points: np.ndarray) -> np.ndarray:
    """Extents along the points' principal axes, smallest first: the same wherever the solid lies or leans."""
    centred = points - points.mean(0)
    _, axes = np.linalg.eigh(centred.T @ centred)
    return np.sort(np.ptp(centred @ axes, axis=0))


def staged(field, piece_extents: dict) -> dict:
    """{piece: [solid ids]} for the solids whose extents match a piece. A sphere must also be round: every vertex
    one radius from the centre."""
    solids, starts, ends, corners, lo, hi = field.spans()
    diagonal = np.linalg.norm(hi - lo, axis=1)
    out = {}
    for name, (shape, want) in piece_extents.items():
        want = np.array(want)
        tol = TOL_M + TOL_FRAC * want
        # the axis-aligned box of a piece lying any way round is no smaller than its smallest extent and no longer
        # than its diagonal
        maybe = np.flatnonzero((diagonal >= want[0] - tol[0]) & (diagonal <= np.sqrt(3) * np.linalg.norm(want + tol))
                               & ((hi - lo).min(1) >= want[0] - tol[0]))
        hits = []
        for i in maybe:
            pts = np.unique(corners[starts[i] * 3:ends[i] * 3], axis=0)
            if len(pts) < 8 or np.any(np.abs(_oriented_extents(pts) - want) > tol):
                continue
            if shape == "sphere":
                r = np.linalg.norm(pts - (pts.min(0) + pts.max(0)) / 2, axis=1)
                if np.any(np.abs(r - want[0] / 2) > tol[0]):
                    continue
            hits.append(int(solids[i]))
        out[name] = hits
    return out
