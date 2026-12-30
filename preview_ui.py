"""Local browser preview for the Palworld Toolbox UI."""

from __future__ import annotations

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import unquote, urlparse

from palworld_toolbox.service import ToolboxService
from palworld_toolbox.ui.bridge import PalworldBridge
from palworld_toolbox.paths import web_ui_dir

ROOT = Path(__file__).resolve().parent
WEB = web_ui_dir()
CACHE = ROOT / "data" / "cache"
LOGO = next(
    (
        p
        for p in (
            ROOT / "logo" / "logo_2048x2048.png",
            ROOT.parents[1] / "logo" / "logo_2048x2048.png",
        )
        if p.is_file()
    ),
    ROOT / "logo" / "logo_2048x2048.png",
)
BRIDGE = PalworldBridge(ToolboxService())
BRIDGE.start_background()


def rewrite_uri(value: str) -> str:
    if not value.startswith("file:"):
        return value
    path = Path(unquote(urlparse(value).path.lstrip("/")))
    try:
        rel = path.resolve().relative_to(CACHE.resolve())
        return "/cache/" + rel.as_posix()
    except ValueError:
        pass
    if path.resolve() == LOGO.resolve():
        return "/logo.png"
    return value


def rewrite(payload):
    if isinstance(payload, dict):
        return {key: rewrite(val) for key, val in payload.items()}
    if isinstance(payload, list):
        return [rewrite(item) for item in payload]
    if isinstance(payload, str):
        return rewrite_uri(payload)
    return payload


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB), **kwargs)

    def log_message(self, format, *args):
        return

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/logo.png" and LOGO.is_file():
            data = LOGO.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if parsed.path.startswith("/cache/"):
            target = (CACHE / parsed.path[len("/cache/") :]).resolve()
            if str(target).startswith(str(CACHE.resolve())) and target.is_file():
                data = target.read_bytes()
                suffix = target.suffix.lower()
                ctype = "image/png" if suffix == ".png" else "image/jpeg" if suffix in {".jpg", ".jpeg"} else "application/octet-stream"
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            self.send_error(404)
            return
        if parsed.path in {"/", "/index.html"}:
            html = (WEB / "index.html").read_text(encoding="utf-8")
            inject = """
<script>
window.PALWORLD_HTTP_API = new Proxy({}, {
  get(_, method) {
    return async (...args) => {
      const response = await fetch("/api/" + method, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(args),
      });
      return response.json();
    };
  }
});
</script>
"""
            html = html.replace('<script src="./app.js"></script>', inject + '<script src="./app.js"></script>')
            data = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        return super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        if not parsed.path.startswith("/api/"):
            self.send_error(404)
            return
        method = parsed.path[len("/api/") :]
        length = int(self.headers.get("Content-Length") or 0)
        args = json.loads(self.rfile.read(length) or b"[]")
        fn = getattr(BRIDGE, method, None)
        if not callable(fn):
            self.send_error(404)
            return
        result = rewrite(fn(*args))
        data = json.dumps(result, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 18080), Handler)
    print("preview http://127.0.0.1:18080", flush=True)
    server.serve_forever()
