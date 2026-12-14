"""Serve featurescript/ (and tools/onshape_page.js) to the Onshape page on localhost, with CORS, so
a Feature Studio can be filled with fetch() + ACE setValue instead of typing. Read-only except one
endpoint: POST /cx takes the page's CX lines (cx.post / cx.watch) into .cache/cx/.

    uv run python tools/fs_serve.py          # http://127.0.0.1:8765/<file>
"""
import http.server
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from cortex.paths import WORK  # noqa: E402  the work folder (cortex/paths.py)

CX_DIR = WORK / ".cache" / "cx"


def allowed():
    # the code's FeatureScript and page helper, then the work folder's concepts (theirs win by name)
    code = ("featurescript", "featurescript/archetypes", "featurescript/concepts", "tools")
    dirs = [ROOT / d for d in code]
    dirs.append(WORK / "featurescript" / "concepts")
    files = [p for d in dirs for p in d.glob("*")]
    return {p.name: p for p in files if p.suffix in (".fs", ".js")}


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        p = allowed().get(self.path.lstrip("/").split("?")[0])
        body = p.read_bytes() if p else b"not found"
        self.send_response(200 if p else 404)
        self.send_header("Access-Control-Allow-Origin", "https://cad.onshape.com")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        js = p is not None and p.suffix == ".js"
        kind = "text/javascript" if js else "text/plain"
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        # The one write: the page's CX lines (cx.post / cx.watch) to .cache/cx/latest.txt, plus a
        # timestamped log, for `cortex.concept fly/rate --watch`. Nothing else is accepted.
        n = int(self.headers.get("Content-Length") or 0)
        ok = self.path.split("?")[0] == "/cx" and 0 < n <= 1_000_000
        if ok:
            text = self.rfile.read(n).decode("utf-8", "replace")
            CX_DIR.mkdir(parents=True, exist_ok=True)
            (CX_DIR / "latest.txt").write_text(text, encoding="utf-8")
            with (CX_DIR / "log.txt").open("a", encoding="utf-8") as log:
                log.write(f"--- {time.strftime('%Y-%m-%d %H:%M:%S')}\n{text}\n")
            print(f"cx: {text.count(chr(10)) + 1} lines", flush=True)
        self.send_response(200 if ok else 400)
        self.send_header("Access-Control-Allow-Origin", "https://cad.onshape.com")
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"ok" if ok else b"refused")

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "https://cad.onshape.com")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Access-Control-Allow-Methods", "GET, POST")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"serving {sorted(allowed())} on http://127.0.0.1:{port}", flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
