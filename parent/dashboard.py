"""On-demand, single-owner planner. Use a loopback SSH forward for remote access."""
import argparse
import errno
import fcntl
from getpass import getpass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import sys
import tempfile
import threading
import time

import office
import worksheets
from pairings import Pairings
from nextdns import Client, Publisher
from plans import PAPERWORK, address, read_leases, validate, preview, guard_periods
from router import fetch_leases
from trial import Trial
from storage import DATA, save

ROOT = Path(__file__).resolve().parent
FILES = {"/theme.css": ("../portal/theme.css", "text/css"),
         "/theme.js": ("../portal/theme.js", "text/javascript"),
         "/providers.js": ("providers.js", "text/javascript"),
         "/learning.js": ("learning.js", "text/javascript"),
         "/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
         "/app.css": ("app.css", "text/css"), "/lamp.svg": ("../portal/lamp.svg", "image/svg+xml")}
BLANKS = {"/worksheets/" + name: name for name in worksheets.SHEETS}
LIMIT = 1024 * 1024


def snapshot():
    path = DATA / "leases.json"
    if not path.exists():
        return None
    raw = json.loads(path.read_text())
    now = time.time()
    if now - raw["taken"] >= 86400:
        path.unlink(missing_ok=True)
        return None
    raw["devices"] = {mac: d for mac, d in raw["devices"].items()
                      if not d["expires"] or d["expires"] > now}
    return raw


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Never log requests or identifiers.

    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def reply(self, status, data=b"", mime="application/json", *, policy=None, attachment=None):
        self.send_response(status)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        if not policy:
            policy = ("default-src 'self'; base-uri 'none'; object-src 'none'; "
                      "frame-ancestors 'none'; form-action 'none'")
            if self.path == "/" and mime == "text/html":
                # Firefox and WebKit check local downloads from sandboxed
                # worksheets against the embedding page's frame policy.
                policy += "; frame-src 'self' blob:"
        self.send_header("Content-Security-Policy", policy)
        if attachment:
            self.send_header("Content-Disposition", f'attachment; filename="{attachment}"')
        self.send_header("Content-Type", mime if attachment else mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get_all("Host") != [self.server.host]:
            return self.reply(404)
        # BaseHTTPRequestHandler normalises a leading double slash. Match only the literal download URLs.
        if self.path in office.DOWNLOADS and self.requestline.split()[1] == self.path:
            name, mime, make = office.DOWNLOADS[self.path]
            return self.reply(200, make(), mime, attachment=name)
        if self.path in BLANKS:
            try:
                data, policy = worksheets.blank(BLANKS[self.path])
            except (OSError, ValueError):
                return self.reply(404, b"Worksheet unavailable. Check the local installation.", "text/plain")
            return self.reply(200, data, "text/html", policy=policy)
        if self.path not in FILES:
            return self.reply(404)
        name, mime = FILES[self.path]
        self.reply(200, (ROOT / name).read_bytes(), mime)

    def do_POST(self):
        srv = self.server
        if (self.headers.get("Host") != srv.host or self.headers.get("Origin") != "http://" + srv.host
                or self.headers.get("Content-Type") != "application/json"):
            return self.reply(403)
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= LIMIT:
                return self.reply(413)
            body = self.rfile.read(size)
            with srv.lock:
                token = self.headers.get("Authorization", "")
                if (time.monotonic() > srv.until or not token.isascii()
                        or not secrets.compare_digest(token, "Bearer " + srv.key)):
                    return self.reply(401)
                args = json.loads(body)
                if self.path == "/open" and not srv.opened:
                    # Exchange the single-use fragment for a token kept only in this tab.
                    leases = snapshot()
                    pairings = srv.controls.status(srv.plan)
                    srv.opened = True
                    srv.key = secrets.token_urlsafe(32)
                    srv.until = time.monotonic() + 3600
                    result = dict(key=srv.key, plan=srv.plan, leases=leases, paperwork=PAPERWORK,
                                  worksheets=worksheets.available(), pairings=pairings, nextdns=srv.connected,
                                  **{kind: items[0] if len(items) == 1 else None
                                     for kind, items in pairings.items()})
                    if srv.desktop:
                        result["desktop"] = srv.desktop
                elif not srv.opened:
                    return self.reply(401)
                elif self.path == "/bundle":
                    from provider_library import preview as preview_bundle
                    result = preview_bundle(args, srv.plan)
                elif self.path.startswith("/dns/"):
                    result = srv.dns.handle(self.path.removeprefix("/dns/"), args, srv.plan)
                elif self.path in ("/time/approve", "/time/decline"):
                    from child_access import decide
                    if srv.trial.device:
                        raise ValueError("Finish the trial before answering time requests.")
                    result = decide(srv.controls, self.path[6:], args, srv.plan)
                elif self.path == "/pairings":
                    result = srv.controls.status(srv.plan)
                elif self.path.startswith(("/weekly/", "/sites/")):
                    _, kind, action = self.path.split("/", 2)
                    if (srv.trial.device and kind == "weekly" and action in ("prepare", "verify", "enable", "pause", "family")
                            and address(args.get("mac", srv.trial.device["mac"])) == srv.trial.device["mac"]):
                        raise ValueError("Finish the ten-minute test before pausing this device.")
                    result = srv.controls.handle(kind, action, args, srv.plan)
                elif self.path.startswith("/trial/"):
                    action = self.path.removeprefix("/trial/")
                    if action == "prepare":
                        srv.controls.guard_trial(args["mac"])
                    if action == "start" and srv.until - time.monotonic() < 650:
                        raise ValueError("Start a new planner session to allow time for the full test.")
                    result = srv.trial.handle(action, args, srv.plan)
                elif self.path == "/save":
                    if srv.trial.device:
                        raise ValueError("Finish the one-device test before editing profiles.")
                    plan = validate(args)
                    guard_periods(srv.plan, plan)
                    srv.controls.guard_edit(plan)
                    srv.dns.guard_edit(plan)
                    save(DATA / "plan.json", plan)
                    srv.plan = plan
                    result = plan
                elif self.path == "/preview":
                    result = preview(srv.plan, args["person"], args["day"], args["time"], args["site"], DATA)
                elif self.path == "/refresh":
                    if args != {}:
                        return self.reply(400, b'{"error":"Refresh takes no parameters."}')
                    leases = fetch_leases(DATA / "router")
                    if time.monotonic() > srv.until:
                        return self.reply(401)
                    save(DATA / "leases.json", leases)
                    result = leases
                elif self.path == "/forget":
                    (DATA / "leases.json").unlink(missing_ok=True)
                    result = {}
                elif self.path == "/logout":
                    # Shutdown waits for this lock. Finish the reply before the handler can exit.
                    srv.until = 0
                    return self.reply(200, b"{}")
                else:
                    return self.reply(404)
                output = json.dumps(result).encode()
        except (KeyError, AttributeError, TypeError, RecursionError, UnicodeError, json.JSONDecodeError):
            return self.reply(400, b'{"error":"Invalid request."}')
        except ValueError as exc:
            return self.reply(400, json.dumps({"error": str(exc)}).encode())
        except OSError:
            return self.reply(500, b'{"error":"Could not read or save your private file."}')
        self.reply(200, output)


def serve(port, dns_client=None, *, desktop=None):
    path = DATA / "plan.json"
    plan = validate(json.loads(path.read_text())) if path.exists() else {"people": [], "lists": []}
    with (ThreadingHTTPServer(("127.0.0.1", port), Handler) as srv,
          tempfile.TemporaryDirectory(dir=DATA) as session):
        srv.desktop = desktop
        srv.controls = Pairings(DATA, Path(session))
        srv.connected = dns_client is not None
        srv.dns = Publisher(DATA, dns_client)
        srv.trial = Trial(DATA / "router", Path(session))
        srv.host = f"127.0.0.1:{srv.server_port}"
        srv.lock = threading.Lock()
        srv.plan = plan
        srv.key = secrets.token_urlsafe(32)
        srv.until = time.monotonic() + 300
        srv.opened = False
        srv.timeout = 1
        print("Open once within five minutes. Keep this terminal open and the link private.", flush=True)
        print(f"http://{srv.host}/#{srv.key}", flush=True)
        try:
            while time.monotonic() < srv.until:
                srv.handle_request()
        finally:
            with srv.lock:
                srv.until = 0
                try:
                    srv.trial.close()
                except ValueError:
                    print("Removal unconfirmed. The router timeout limits the pause to ten minutes.")


def main(*, desktop=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--leases", action="store_true", help="Read dnsmasq leases from stdin and exit")
    parser.add_argument("--exclude", action="append", default=[], help="Omit an IPv4 address from import")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--nextdns", action="store_true", help="Prompt privately for a session-only NextDNS API key")
    args = parser.parse_args()
    os.umask(0o077)
    DATA.mkdir(mode=0o700, parents=True, exist_ok=True)
    if DATA.stat().st_mode & 0o077:
        parser.error("Private directory must be owner-only.")
    with (DATA / "lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error("Close the other parent session first.")
        if args.leases:
            try:
                data = read_leases(sys.stdin, args.exclude)
            except ValueError as error:
                parser.error(str(error))
            save(DATA / "leases.json", data)
            print(f"Imported {len(data['devices'])} device suggestions.")
        else:
            try:
                if args.nextdns and not sys.stdin.isatty():
                    parser.error("Use an interactive terminal for the NextDNS key.")
                client = None
                if args.nextdns:
                    try:
                        client = Client(getpass("NextDNS API key (hidden, used only this session): ").strip())
                    except (EOFError, ValueError):
                        parser.error("Enter a valid NextDNS key or omit --nextdns for offline preview.")
                serve(args.port, client, desktop=desktop)
            except OSError as error:
                if error.errno != errno.EADDRINUSE:
                    raise
                parser.error(
                    f"Port {args.port} is already in use on this computer. "
                    "If you used ssh -L, run the tunnel command from a new terminal "
                    "on the computer with your browser, outside the server SSH session. "
                    "For a browser on the server itself, run the planner directly without ssh -L."
                )
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
