"""Serve featurescript/ (and tools/onshape_page.js) to the Onshape page on localhost, read-only,
with CORS, so a Feature Studio can be filled with fetch() + ACE setValue instead of typing.

    uv run python tools/fs_serve.py          # http://127.0.0.1:8765/<file>
"""
import http.server
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
def allowed():
    files = [p for d in ("featurescript", "tools") for p in (ROOT / d).glob("*")]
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

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "https://cad.onshape.com")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.end_headers()

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"serving {sorted(allowed())} on http://127.0.0.1:{port}", flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
