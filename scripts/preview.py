#!/usr/bin/env python3
"""Serve frontend/ and pass /api and /health through to a running Acquisition Desk backend.

    python3 scripts/preview.py [upstream] [port]

upstream defaults to http://127.0.0.1:9280, port to 8858. Standard library only.
For local development of the pages; production serves them from kalosd.
Domain writes are allowed only when the upstream is loopback; public previews are read-only.
"""
import sys
import urllib.error
import urllib.request
from urllib.parse import urlparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "frontend"
UPSTREAM = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:9280").rstrip("/")
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8858


class Handler(SimpleHTTPRequestHandler):
    def proxy(self):
        if (self.command not in ("GET", "HEAD") and self.path != "/api/v1/auth/login"
                and urlparse(UPSTREAM).hostname not in ("127.0.0.1", "localhost", "::1")):
            self.send_error(403, "Public preview is read-only; use check-workflow.py for writes")
            return
        n = int(self.headers.get("Content-Length") or 0)
        keep = {k: v for k, v in self.headers.items() if k.lower() in ("content-type", "authorization")}
        req = urllib.request.Request(UPSTREAM + self.path, method=self.command, data=self.rfile.read(n) if n else None, headers=keep)
        try:
            res = urllib.request.urlopen(req, timeout=30)
        except urllib.error.HTTPError as e:
            res = e
        body = res.read()
        self.send_response(res.status if hasattr(res, "status") else res.code)
        self.send_header("Content-Type", res.headers.get("Content-Type", "application/json"))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        return self.proxy() if self.path.startswith(("/api/", "/health")) else super().do_GET()

    do_POST = do_PATCH = do_PUT = proxy


print(f"http://127.0.0.1:{PORT}/  →  {ROOT}  (API: {UPSTREAM})")
ThreadingHTTPServer(("127.0.0.1", PORT), partial(Handler, directory=str(ROOT))).serve_forever()
