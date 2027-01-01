"""The tool, on your own computer.   python3 -m argument_tree.app

Paste a speech; the argument opens as a page to think through. The Gemini key stays in this program and never reaches the page.
The speech is sent to Gemini. Your answers and notes stay in your browser.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .page import page
from .run import HERE, STRONG, load, make, spent

NAME = re.compile(r"[a-z0-9-]{1,80}")


class Work:
    """Speeches being laid out, one thread each."""

    def __init__(self, out: Path, cache: str, model: str, fake=None):
        self.out, self.cache, self.model, self.fake, self.jobs, self.lock = out, cache, model, fake, {}, threading.Lock()

    def start(self, text: str, speaker: str = "") -> str:
        text, speaker = text.strip(), re.sub(r"[:\s]+", " ", speaker).strip()[:40] or "The speaker"
        if not text:
            raise ValueError("Paste a speech first.")
        slug = re.sub(r"[^a-z0-9]+", "-", f"{speaker} {' '.join(text.split()[:6])}".lower()).strip("-")[:60].strip("-")
        name = f"{slug}-{hashlib.sha256(f'{speaker}: {text}'.encode()).hexdigest()[:6]}"
        with self.lock:
            if name in self.jobs and not self.jobs[name].get("error") and not self.jobs[name].get("done"):
                return name                                  # already under way
            self.jobs[name] = {"step": ""}
        threading.Thread(target=self.go, args=(name, f"{speaker}: {text}"), daemon=True).start()
        return name

    def go(self, name: str, passage: str):
        job = self.jobs[name]
        try:
            agents = load(self.cache, self.fake, self.model)
            make(name, passage, self.out, agents, say=lambda s: job.update(step=s))
            print(f"{name}: {spent(agents)}", flush=True)
            job["done"] = True
        except Exception as e:                               # the page shows the message; the program keeps running
            print(f"{name} failed: {type(e).__name__}: {e}", flush=True)
            job["error"] = f"It stopped: {str(e)[:300].rstrip('.')}. Steps that finished are saved, so trying again picks up from there."

    def past(self) -> list[dict]:
        found = []
        for f in sorted(self.out.glob("*/tree.json"), key=lambda f: -f.stat().st_mtime):
            try:
                d = json.loads(f.read_text())
                claim = next(p["text"] for p in d["points"] if p.get("kind") == "main")
            except (ValueError, KeyError, StopIteration):    # made by an earlier version
                continue
            if NAME.fullmatch(f.parent.name):
                found.append({"name": f.parent.name, "claim": claim})
        return found


def handler(work: Work, port: int):
    class H(BaseHTTPRequestHandler):
        def send(self, code, body, kind="application/json"):
            data = body.encode()
            self.send_response(code)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def ours(self):                                      # only this computer's own page may use the key
            return (self.headers.get("Host") or "") in (f"127.0.0.1:{port}", f"localhost:{port}")

        def do_GET(self):
            path = self.path.split("?")[0]
            if not self.ours():
                return self.send(403, "{}")
            if path == "/":
                past = json.dumps(work.past(), ensure_ascii=False).replace("<", "\\u003c")
                return self.send(200, (HERE / "home.html").read_text().replace("/*PAST*/[]", past), "text/html")
            where, _, name = path.strip("/").rpartition("/")
            if where == "api/job" and name in work.jobs:
                return self.send(200, json.dumps(work.jobs[name]))
            if where == "speech" and NAME.fullmatch(name) and (work.out / name / "tree.json").is_file():
                d = json.loads((work.out / name / "tree.json").read_text())       # drawn afresh, so that older speeches get the newest page
                return self.send(200, page({k: d[k] for k in ("name", "speaker", "points")}), "text/html")
            self.send(404, "{}")

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            if not self.ours() or self.path != "/api/start" or "json" not in (self.headers.get("Content-Type") or "") or n > 400_000:
                return self.send(403, json.dumps({"error": "That speech is too long to send." if n > 400_000 else "Not allowed."}))
            try:
                d = json.loads(self.rfile.read(n))
                self.send(200, json.dumps({"id": work.start(str(d.get("text") or ""), str(d.get("speaker") or ""))}))
            except ValueError as e:
                self.send(400, json.dumps({"error": str(e)}))

        def log_message(self, *a):
            pass
    return H


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8770)
    ap.add_argument("--model", default=STRONG)
    ap.add_argument("--out", default="runs/argument_tree")
    ap.add_argument("--no-open", action="store_true")
    a = ap.parse_args()
    try:
        load(model=a.model)
    except Exception as e:
        raise SystemExit(f"Stopped: {e}")
    server = ThreadingHTTPServer(("127.0.0.1", a.port), handler(Work(Path(a.out), ".cache", a.model), a.port))
    print(f"Open http://127.0.0.1:{a.port}   (Ctrl+C to stop)", flush=True)
    if not a.no_open:
        webbrowser.open(f"http://127.0.0.1:{a.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
