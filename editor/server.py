# /// script
# requires-python = "==3.13.*"
# dependencies = ["faster-whisper==1.2.*", "opencv-python-headless==5.1.*", "imageio-ffmpeg==0.6.*"]
# ///
"""OSLO Video Editor, no seu computador: uv run server.py
Só responde a este computador (127.0.0.1): sem conta, sem senha e sem acesso pela rede."""
import json
import mimetypes
import os
import re
import sys
import threading
import traceback
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import api
import db
import mcp
import worker

PORT = int(os.environ.get("OSLO_EDITOR_PORTA", "8765"))
SITE = Path(__file__).resolve().parent / "site"
TYPES = {".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".html": "text/html; charset=utf-8"}  # no Windows o registro pode trocar estes tipos


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 120

    def log_message(self, *_):
        pass

    def reply(self, status, body=None):
        raw = b"" if body is None else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def end_headers(self):
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def file(self, path, name=None):
        """Com Range: sem isto o navegador não avança o vídeo."""
        if not path.is_file():
            return self.reply(404, {"error": "Não encontrado."})
        size = path.stat().st_size
        m = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        a, b = (int(m[1]), min(int(m[2] or size), size - 1)) if m else (0, size - 1)
        if a > b and size:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.send_header("Content-Length", "0")
            return self.end_headers()
        self.send_response(206 if m else 200)
        self.send_header("Content-Type", TYPES.get(path.suffix) or mimetypes.guess_type(path.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(b - a + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-cache")
        if m:
            self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
        if name:
            self.send_header("Content-Disposition", f'attachment; filename="{name}"')
        self.end_headers()
        if self.command == "HEAD":
            return
        with open(path, "rb") as f:
            f.seek(a)
            left = b - a + 1
            while left and (part := f.read(min(left, 1 << 18))):
                self.wfile.write(part)
                left -= len(part)

    def route(self):
        # outro site aberto no navegador não pode mandar pedidos para cá nem ler os vídeos
        own = {f"{h}:{self.server.server_port}" for h in ("127.0.0.1", "localhost")}
        origin = self.headers.get("Origin")
        if self.headers.get("Host") not in own or (origin and origin.removeprefix("http://") not in own) or self.headers.get("Sec-Fetch-Site") == "cross-site":
            self.close_connection = True
            return self.reply(403, {"error": "Abra o editor pelo endereço deste computador."})
        url = urllib.parse.urlparse(self.path)
        path, q = urllib.parse.unquote(url.path), dict(urllib.parse.parse_qsl(url.query))
        if self.command in ("GET", "HEAD") and not path.startswith("/api/") and path != "/mcp":
            if m := re.fullmatch(rf"/prontos/({api.UUID}\.(?:mp4|jpg))", path):
                return self.file(db.DATA / "prontos" / m[1], re.sub(r"[^\w.-]", "", q.get("baixar", "")) or None)
            f = (SITE / (path.lstrip("/") or "index.html")).resolve()
            return self.file(f if f.is_relative_to(SITE) else SITE / "nada")
        size = int(self.headers.get("Content-Length") or 0)
        if path == "/api/upload" and self.command == "POST":
            self.close_connection = True  # se recusar no meio, o resto do arquivo não vira outro pedido
            return self.reply(200, api.upload(q.get("kind"), self.headers.get("Content-Type", ""), size, self.rfile))
        if size > 1 << 20:
            self.close_connection = True
            raise api.Fail(413, "Pedido grande demais.")
        try:
            body = json.loads(self.rfile.read(size) or b"{}")
            if not isinstance(body, dict):
                raise ValueError
        except ValueError as e:
            raise api.Fail(400, "Pedido inválido.") from e
        if path == "/mcp":
            if self.command != "POST":
                return self.reply(405)
            answer = mcp.handle(body)
            return self.reply(200, answer) if answer else self.reply(202)
        self.reply(200, api.handle(self.command, path.removeprefix("/api"), body))

    def safe(self):
        try:
            self.route()
        except api.Fail as e:
            self.reply(e.status, {"error": e.message})
        except (ConnectionError, TimeoutError):  # a pessoa fechou a aba ou pulou o vídeo
            self.close_connection = True
        except Exception:
            traceback.print_exc()
            self.reply(500, {"error": "Algo falhou. O motivo está na janela em que o editor está rodando."})

    do_GET = do_HEAD = do_POST = do_PUT = do_DELETE = safe


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"  # no Windows, reusar deixaria dois editores na mesma porta
    daemon_threads = True


def main():
    for out in (sys.stdout, sys.stderr):
        out.reconfigure(encoding="utf-8", errors="replace")
    address = f"http://127.0.0.1:{PORT}"
    try:
        server = Server(("127.0.0.1", PORT), Handler)
    except OSError:
        print(f"O editor já está aberto, ou outro programa usa a porta {PORT}. Abra {address}")
        return webbrowser.open(address)
    db.start()
    threading.Thread(target=worker.loop, daemon=True).start()
    print(f"\nOSLO Video Editor aberto em {address}\nSeus vídeos ficam em {db.DATA}\nDeixe esta janela aberta enquanto usa o editor. Para fechar, aperte Ctrl+C.\n", flush=True)
    if not os.environ.get("OSLO_EDITOR_SEM_NAVEGADOR"):
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Editor fechado.")


if __name__ == "__main__":
    main()
