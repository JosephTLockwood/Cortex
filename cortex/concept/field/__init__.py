"""The field step: the official field STEP as a mesh the later slices query, with the staged game pieces dropped,
and the markers that name its targets and pickup points. `load(game)` is the way in."""
from pathlib import Path

from cortex.concept import pack
from cortex.concept.field import markers, mesh, pieces

__all__ = ["load", "markers", "mesh", "pieces", "radii"]


def load(game: str, root: Path = pack.GAMES, out: Path = mesh.BUILD):
    """The game's field (converted first if .cache/concept/ does not hold it) without its staged pieces, and what was
    dropped: {piece: [solid ids]}. A solid that matches two pieces of the same size is counted under the first."""
    mesh.build(game, root, out)
    field = mesh.Field.read(game, out)
    dropped, seen = {}, set()
    for name, ids in pieces.staged(field, pieces.extents(game, root)).items():
        dropped[name] = [i for i in ids if i not in seen]
        seen.update(ids)
    return field.without(seen), dropped


def radii(game: str, root: Path = pack.GAMES) -> dict:
    """{piece: half its smallest extent, metres}: the ball that must pass wherever the piece does."""
    return {name: ext[0] / 2 for name, (_, ext) in pieces.extents(game, root).items()}
