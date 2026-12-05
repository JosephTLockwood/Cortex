"""Quote provenance: every cited entry's quote must appear, verbatim, on the manual page it names.

The manual PDF is not in git. `fetch` downloads it from the URL in game.yaml and refuses a file whose sha256 differs
from the pinned one, so a pack always cites one exact revision.
"""
import hashlib
import re
import urllib.request
from functools import lru_cache
from pathlib import Path

import pymupdf

from cortex.concept import pack


def manual_path(game: str, root: Path = pack.GAMES) -> Path:
    return root / game / pack.load(game, "game.yaml", root)["manual"]["file"]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch(game: str, root: Path = pack.GAMES) -> Path:
    manual = pack.load(game, "game.yaml", root)["manual"]
    path = root / game / manual["file"]
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        urllib.request.urlretrieve(manual["url"], tmp)  # the pack's own URL; the checksum below pins the file
        if sha256(tmp) != manual["sha256"]:
            tmp.unlink()
            raise ValueError(f"{game}: the downloaded manual is not the pinned revision (sha256 differs)")
        tmp.rename(path)
    if sha256(path) != manual["sha256"]:
        raise ValueError(f"{game}: {path.name} is not the pinned revision (sha256 differs)")
    return path


def squash(text: str) -> str:
    """Whitespace and curly-versus-straight quote marks are typesetting, not wording."""
    text = text.translate(str.maketrans("‘’“”", "''\"\""))
    return re.sub(r"\s+", " ", text).strip()


@lru_cache(maxsize=8)
def pages(pdf: Path) -> tuple[str, ...]:
    with pymupdf.open(pdf) as doc:
        return tuple(squash(page.get_text()) for page in doc)


def on_page(quote: str, page: int, text: tuple[str, ...], header: str | None = None) -> bool:
    """True if the quote is on the page (1-based), or runs from it onto the next with the page furniture removed."""
    q = squash(quote)
    if not 1 <= page <= len(text):
        return False
    if q in text[page - 1]:
        return True
    if page < len(text):
        joined = text[page - 1] + " " + text[page]
        if header:
            joined = squash(re.sub(header, " ", joined))
        return q in joined
    return False


def check(game: str, root: Path = pack.GAMES) -> list[str]:
    """One line per quote that is not on its page."""
    text = pages(manual_path(game, root))
    header = pack.load(game, "game.yaml", root)["manual"].get("running_header_regex")
    bad = []
    for e in pack.entries(game, root)[0]:
        page = e.data.get("source", {}).get("page") if e.kind == "cited" else None
        if isinstance(page, int) and not on_page(str(e.data["quote"]), page, text, header):
            bad.append(f"{e.where}: quote not found on page {page}: {squash(str(e.data['quote']))[:70]!r}")
    return bad
