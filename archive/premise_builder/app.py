"""Both tools, on your own computer.   python3 -m premise_builder.app

  Think it through   for voters and debaters: build what an argument needs, then see what the speaker left out
  Brief              for parliamentarians: every premise a speech depends on, what was said about it, what to ask

The pages open in your browser. The Gemini key stays in this program and never reaches the page. One request per
check, per brief and per "go deeper" (two if an answer has to be sent back).
"""
from __future__ import annotations

import argparse
import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .engine import HERE, Engine

PAGES = {"/": "home.html", "/think": "think.html", "/brief": "brief.html"}


def page(name: str) -> str:
    """A page with the shared styles and the premise list written into it, so it also opens as a plain file."""
    return (HERE / name).read_text().replace("/*STYLE*/", (HERE / "style.css").read_text()).replace("/*TYPES*/[]", (HERE / "types.json").read_text())


def handler(engine, port):
    class H(BaseHTTPRequestHandler):
        def send(self, code, body, kind="application/json"):
            data = body.encode()
            self.send_response(code)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def ours(self):                                     # only this computer's own page may use the key
            return (self.headers.get("Host") or "") in (f"127.0.0.1:{port}", f"localhost:{port}")

        def do_GET(self):
            name = PAGES.get(self.path.split("?")[0])
            self.send(200, page(name), "text/html") if name and self.ours() else self.send(404, "{}")

        def do_POST(self):
            job, n = self.path.removeprefix("/api/"), int(self.headers.get("Content-Length") or 0)
            if not self.ours() or job not in ("match", "brief", "deeper") or "json" not in (self.headers.get("Content-Type") or "") or n > 400_000:
                return self.send(403, "{}")
            try:
                self.send(200, json.dumps(getattr(engine, job)(**json.loads(self.rfile.read(n)))))
            except Exception as e:                          # the page shows the message; the program keeps running
                print(f"{job} failed: {type(e).__name__}: {e}", flush=True)
                self.send(500, json.dumps({"error": str(e)[:300]}))

        def log_message(self, *a):
            pass
    return H


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-open", action="store_true")
    a = ap.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", a.port), handler(Engine(), a.port))
    print(f"Open http://127.0.0.1:{a.port}   (Ctrl+C to stop)", flush=True)
    if not a.no_open:
        webbrowser.open(f"http://127.0.0.1:{a.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
