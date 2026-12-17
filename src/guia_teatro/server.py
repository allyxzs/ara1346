"""Local HTTP server, 127.0.0.1:13460 only, standard library."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .core import GuideError, demo, guide_input
from .web import PAGE

PORT = 13460


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        raw = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj, ensure_ascii=False))

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            self._send(200, PAGE, "text/html; charset=utf-8")
        elif path == "/api/health":
            self._json(200, {"ok": True, "agente": "ara1346", "porta": PORT})
        elif path == "/api/demo":
            self._json(200, demo())
        else:
            self._json(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if path != "/api/guide":
            self._json(404, {"ok": False, "error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length > 1_000_000:
                raise GuideError("request body too large (max 1 MB)")
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            self._json(200, guide_input(data))
        except GuideError as exc:
            self._json(400, {"ok": False, "error": str(exc)})
        except (ValueError, UnicodeDecodeError):
            self._json(400, {"ok": False, "error": "request body must be valid JSON"})

    def log_message(self, *args):  # keep the terminal quiet
        pass


def make_server(port=PORT):
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(port=PORT):
    server = make_server(port)
    print(f"ARA 1346 Theatre Guide 1.0.0 at http://127.0.0.1:{port}/ (local only)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
