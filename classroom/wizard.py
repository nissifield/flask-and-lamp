"""Launch a single-use setup page for the default local classroom."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import time
import webbrowser

import certificate

ROOT = certificate.ROOT
PAGE = Path(__file__).with_suffix(".html")
IDLE = 15 * 60


def run(*args):
    return subprocess.run([sys.executable, "-B", *args], cwd=ROOT, text=True,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)


class Setup:
    def __init__(self):
        self.stage = "start"
        self.portable = any(os.path.lexists(ROOT / name) for name in ("portable.json", "portable-images"))
        self.lock = threading.Lock()
        self.last = time.monotonic()

    def perform(self, action):
        if action == "finish":
            self.stage = "done"
            return ""
        if action == "check" and self.stage in ("start", "choose", "paused"):
            self.stage = "paused"
            returning = os.path.lexists(certificate.default_output())
            result = run("classroom/start.py", "--check")
            if result.returncode == 0 and returning == os.path.lexists(certificate.default_output()):
                self.stage = "ready" if returning else "choose"
            if self.portable and self.stage == "choose" and run("classroom/portable.py", "verify").returncode:
                self.stage = "paused"
                return "Cannot verify this kit on this computer. Review docs/portable-kit.md with your helper."
            return result.stdout or "Could not check setup. See docs/ubuntu-setup.md."
        if self.stage != "choose" or action not in ("blank", "demo") or (self.portable and action == "demo"):
            raise ValueError
        self.stage = "paused"
        if self.portable:
            if os.path.lexists(certificate.default_output()) or run("classroom/start.py", "--check").returncode:
                return "The computer changed. Check again with the original owner."
            if run("classroom/portable.py", "load").returncode:
                return "Kit checks or image import failed. Keep existing files. See docs/portable-kit.md."
        result = run("classroom/start.py", "--create", action)
        if not result.returncode:
            self.stage = "ready"
        return result.stdout or "Setup stopped. See docs/first-run.md before trying again."


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, *args):
        pass  # No request logs or browser history of setup steps.

    def respond(self, code, body=b"", kind="text/plain"):
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
                         "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        return self.headers.get_all("Host") == [self.server.address]

    def do_GET(self):
        if self.path != "/" or not self.local():
            return self.respond(404)
        self.respond(200, PAGE.read_bytes(), "text/html")

    def do_POST(self):
        server = self.server
        if (not self.local() or self.headers.get_all("Origin") != ["http://" + server.address]
                or self.headers.get("Content-Length", "0") != "0" or "Transfer-Encoding" in self.headers
                or not secrets.compare_digest(self.headers.get("X-Setup-Key", "").encode(), server.key.encode())):
            return self.respond(403)
        session = server.session
        if not session.lock.acquire(blocking=False):
            return self.respond(409)
        try:
            if session.stage == "done" or time.monotonic() - session.last >= IDLE:
                return self.respond(410)
            try:
                message = session.perform(self.path[1:])
            except ValueError:
                return self.respond(409)
            except (OSError, subprocess.SubprocessError):
                session.stage = "paused"
                message = "Setup stopped. Keep existing files and check docs/first-run.md with the owner."
            session.last = time.monotonic()
            self.respond(200, json.dumps(dict(stage=session.stage, message=message,
                                              portable=session.portable)).encode(), "application/json")
        finally:
            session.lock.release()


def serve(server):
    server.timeout = 0.5
    session = server.session
    while True:
        if session.lock.acquire(blocking=False):
            try:
                if session.stage == "done" or time.monotonic() - session.last >= IDLE:
                    break
            finally:
                session.lock.release()
        server.handle_request()


def create_server():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.address = "127.0.0.1:" + str(server.server_port)
    server.key = secrets.token_urlsafe(32)
    server.session = Setup()
    return server


if __name__ == "__main__":
    with create_server() as server:
        url = "http://" + server.address + "/#" + server.key
        print("Keep this window open. If the setup page did not open, use this private link on this computer.")
        print(url, flush=True)
        threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
        try:
            serve(server)
        except KeyboardInterrupt:
            print("If setup was interrupted, check docs/first-run.md before retrying.")
