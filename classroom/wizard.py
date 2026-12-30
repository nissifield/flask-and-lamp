"""Launch a single-use setup page for the default local classroom."""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import ssl
import stat
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser

import certificate
import portable

ROOT = certificate.ROOT
PAGE = Path(__file__).with_suffix(".html")
OFFICE_GUIDE = ROOT / "docs/office-start.html"
IDLE = 15 * 60


def office_guide_available():
    try:
        return bool(read_office_guide())
    except (OSError, ValueError):
        return False


def read_office_guide():
    """Read just the bundled page, even if the directory changes after the availability check."""
    directory = os.open(OFFICE_GUIDE.parent, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(OFFICE_GUIDE.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= 65536:
                raise ValueError
            page = stream.read(65537)
            if len(page) != info.st_size:
                raise ValueError
            return page
    finally:
        os.close(directory)


def run(*args):
    return subprocess.run([sys.executable, "-B", *args], cwd=ROOT, text=True,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)


def public_copy(report):
    """Only return the public CA verified by the successful setup command."""
    path = certificate.default_output()
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_size > 65536
                or info.st_uid != os.getuid() or info.st_mode & 0o022):
            raise ValueError
        der = certificate.public_root(stream.read(65537).decode("ascii"))
    # Demo checks the classroom before and after it adds accounts. Both must agree.
    fingerprints = {line for line in report.splitlines() if line.startswith("SHA-256 fingerprint:")}
    fingerprint = hashlib.sha256(der).digest().hex(":").upper()
    if fingerprints != {"SHA-256 fingerprint: " + fingerprint}:
        raise ValueError
    return ssl.DER_cert_to_PEM_cert(der), fingerprint


def check_details(output, returning):
    """Require an unambiguous successful check. Never infer state from report wording."""
    data = json.loads(output)
    if (not isinstance(data, dict) or set(data) != {"message", "classroom", "recovery", "gpg"}
            or not isinstance(data["message"], str) or not data["message"].strip()):
        raise ValueError
    if returning:
        if (data["classroom"] not in ("empty", "configured", "demo")
                or data["recovery"] is not None or data["gpg"] is not None):
            raise ValueError
    elif (data["classroom"] is not None or not isinstance(data["recovery"], bool)
          or not isinstance(data["gpg"], bool)):
        raise ValueError
    return data


def install_shortcut(*, presentation=False):
    """Create one user menu entry. Never replace an existing shortcut or change trust."""
    script = ROOT / ("Open Live Classroom.sh" if presentation else "Start Flask and Lamp.sh")
    # Desktop Entry Exec has its own quoting and percent field codes. Refuse
    # ambiguous names instead of relying on a shell to parse them.
    if (not script.is_file() or script.is_symlink() or not str(script).isprintable()
            or any(c in str(script) for c in ('"', '\\', '`', '$', '%'))):
        raise ValueError
    for source in (ROOT, script):
        info = source.lstat()
        if info.st_uid not in (0, os.getuid()) or info.st_mode & 0o022:
            raise ValueError
    home = Path.home()
    folder = Path(os.environ.get("XDG_DATA_HOME") or home / ".local/share") / "applications"
    if not folder.is_relative_to(home) or ".." in folder.parts:
        raise ValueError
    current = home
    for part in folder.relative_to(home).parts:
        current /= part
        current.mkdir(mode=0o700, exist_ok=True)
        info = current.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o022:
            raise ValueError
    if presentation:
        target = folder / "flask-and-lamp-rc9-live.desktop"
        title, comment = "RC9 Live", "Present a local classroom with fictional records"
        option, terminal = "", "false"
    else:
        target = folder / "flask-and-lamp-classroom.desktop"
        title, comment = "Classroom", "Check and reopen my existing local classroom"
        option, terminal = " --return", "true"
    content = f"""[Desktop Entry]
Type=Application
Name=Flask and Lamp {title}
Comment={comment}
Exec=/bin/sh "{script}"{option}
Icon=applications-education
Terminal={terminal}
Categories=Education;
""".encode()
    with tempfile.NamedTemporaryFile(dir=folder) as pending:
        pending.write(content)
        pending.flush()
        try:
            os.link(pending.name, target)
        except FileExistsError:
            info = target.lstat()
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or info.st_mode & 0o022 or info.st_size != len(content) or target.read_bytes() != content):
                raise ValueError


class Setup:
    def __init__(self, return_only=False):
        self.return_only = return_only
        self.classroom = self.recovery = self.gpg = None
        self.progress = ""
        self.stage = "start"
        self.portable = portable.present(ROOT)
        self.lock = threading.Lock()
        self.last = time.monotonic()

    def perform(self, action):
        if action == "finish":
            self.stage = "done"
            return ""
        if action == "shortcut" and self.stage == "ready":
            try:
                install_shortcut()
            except (OSError, ValueError):
                return "Shortcut unavailable. Keep your files and use Start Flask and Lamp.sh next time."
            return "Find Flask and Lamp Classroom in Applications. Keep the original folder in place."
        if action == "check" and self.stage in ("start", "choose", "paused"):
            self.stage = "paused"
            returning = os.path.lexists(certificate.default_output())
            if self.return_only and not returning:
                return ("The saved classroom certificate is missing. Keep your files and existing trust settings. "
                        "Ask the original owner to check Return or recover in docs/first-run.md.")
            self.return_only = returning
            self.progress = "Checking your existing classroom and its certificate." if returning else "Checking this computer."
            if self.portable:
                self.progress = "Checking every kit file and the local classroom."
            result = run("classroom/start.py", "--wizard-check")
            if returning != os.path.lexists(certificate.default_output()):
                self.return_only = True
                return "The classroom changed during this check. Wait for setup to finish, then check again."
            if result.returncode:
                return result.stdout or "Could not check setup. See docs/ubuntu-setup.md."
            try:
                data = check_details(result.stdout, returning)
            except (TypeError, ValueError, RecursionError):
                return "Could not confirm this setup. Keep the folder intact and check again with the owner."
            self.stage = "ready" if returning else "choose"
            self.classroom, self.recovery, self.gpg = data["classroom"], data["recovery"], data["gpg"]
            return data["message"]
        if (self.return_only or self.stage != "choose" or action not in ("blank", "demo")
                or (self.portable and action == "demo")):
            raise ValueError
        self.stage = "paused"
        self.progress = "Checking that setup can still proceed."
        if os.path.lexists(certificate.default_output()):
            self.return_only = True
            return "A classroom certificate appeared. Check again with the original owner."
        if self.portable:
            if run("classroom/start.py", "--check").returncode:
                return "The computer changed. Check again with the original owner."
            self.progress = "Checking and importing the classroom software from your kit."
            if run("classroom/portable.py", "load").returncode:
                return "Kit checks or image import failed. Keep existing files. See docs/portable-kit.md."
        self.progress = ("Preparing the classroom, demo books and sample accounts." if action == "demo"
                         else "Starting and verifying the blank classroom.")
        result = run("classroom/start.py", "--create", action)
        if not result.returncode:
            # The create command confirms the requested outcome before it succeeds.
            self.classroom = "demo" if action == "demo" else "empty"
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
        actions = "script-src 'unsafe-inline'; connect-src 'self'; " if self.path == "/" else ""
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; style-src 'unsafe-inline'; " + actions +
                         "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        return self.headers.get_all("Host") == [self.server.address]

    def do_GET(self):
        if not self.local():
            return self.respond(404)
        # One public, read-only guide. Do not serve other checkout paths.
        if self.path == "/docs/office-start.html":
            try:
                guide = read_office_guide()
            except (OSError, ValueError):
                return self.respond(404, b"Guide unavailable. Close this tab and return to setup. Nothing changed.")
            return self.respond(200, guide, "text/html")
        if self.path != "/":
            return self.respond(404)
        page = PAGE.read_bytes()
        if self.server.session.return_only:
            page = page.replace(b'<html lang="en">', b'<html lang="en" data-return="true">')
        self.respond(200, page, "text/html")

    def do_POST(self):
        server = self.server
        if (not self.local() or self.headers.get_all("Origin") != ["http://" + server.address]
                or self.headers.get_all("Content-Length") != ["0"] or "Transfer-Encoding" in self.headers
                or len(self.headers.get_all("X-Setup-Key", [])) != 1
                or not secrets.compare_digest(self.headers.get("X-Setup-Key", "").encode(), server.key.encode())):
            return self.respond(403)
        session = server.session
        if self.path == "/progress":
            if session.lock.locked():
                return self.respond(200, json.dumps({"progress": session.progress}).encode(), "application/json")
            return self.respond(409)
        if not session.lock.acquire(blocking=False):
            return self.respond(409)
        try:
            if session.stage == "done" or time.monotonic() - session.last >= IDLE:
                return self.respond(410)
            response = self.action_response(session)
            # The server can exit as soon as the final response is unlocked.
            if session.stage == "done":
                return self.respond(*response)
        finally:
            session.progress = ""
            session.lock.release()
        # The browser can act on a complete reply before this thread returns.
        # Release the completed step before sending the next choice.
        self.respond(*response)

    def action_response(self, session):
        try:
            message = session.perform(self.path[1:])
        except ValueError:
            return (409,)
        except (OSError, subprocess.SubprocessError):
            session.stage = "paused"
            message = "Setup stopped. Keep existing files and check docs/first-run.md with the owner."
        session.last = time.monotonic()
        public = fingerprint = None
        if session.stage == "ready" and self.path in ("/check", "/blank", "/demo"):
            try:
                public, fingerprint = public_copy(message)
            except (OSError, ValueError):
                session.stage = "paused"
                session.return_only = True
                message = ("The public certificate could not be matched to this check. "
                           "Keep your original files and trust settings. Check again before signing in.")
        payload = dict(stage=session.stage, message=message, idle=IDLE, certificate=public, fingerprint=fingerprint,
                       classroom=session.classroom if public else None,
                       recovery=session.recovery if session.stage == "choose" else None,
                       gpg=session.gpg if session.stage == "choose" else None,
                       portable=session.portable, returning=session.return_only, officeGuide=office_guide_available())
        return 200, json.dumps(payload).encode(), "application/json"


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


def create_server(return_only=False):
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.address = "127.0.0.1:" + str(server.server_port)
    server.key = secrets.token_urlsafe(32)
    server.session = Setup(return_only)
    return server


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--return", dest="return_only", action="store_true",
                        help="Only check a running classroom with a saved certificate")
    with create_server(parser.parse_args().return_only) as server:
        url = "http://" + server.address + "/#" + server.key
        print("Keep this window open. If the setup page did not open, use this private link on this computer.")
        print(url, flush=True)
        threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
        try:
            serve(server)
        except KeyboardInterrupt:
            print("If setup was interrupted, check docs/first-run.md before retrying.")
