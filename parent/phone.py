"""Optional private HTTPS gateway for one paired Android parent phone."""
import argparse
import hashlib
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import IPv4Address, IPv4Network
import json
import os
from pathlib import Path
import re
import secrets
import signal
import socket
import ssl
import subprocess
import sys
import threading
import time

from router import PRIVATE
from storage import DATA, save

ROOT = Path(__file__).resolve().parent
HOME = DATA / "phone"
CERT, KEY = HOME / "server.crt", HOME / "server.key"
INVITE, PHONE = HOME / "invite.json", HOME / "paired.json"
TAILNET = IPv4Network("100.64.0.0/10")
TAIL_HOME = HOME / "tailscale"
TAIL_DEVICE = b"tailscale0\0"
PORT = 8843
LIMIT = 1024 * 1024
ROUTES = re.compile(r"/(open|save|bundle|refresh|forget|preview|logout|pairings|"
                    r"(weekly|sites)/(prepare|verify|enable|cancel|status|disable|disconnect)|"
                    r"weekly/(allow|pause|family)|time/(approve|decline)|trial/(prepare|check|start|status|close))")


def digest(token):
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def check_token(path, token, remote=False, *, dual=False):
    if not path.exists() or not re.fullmatch("[a-f0-9]{64}", token):
        return False
    entry = json.loads(path.read_text())
    return ((entry.get("tailscale", False) is remote or (dual and path == PHONE))
            and entry.get("expires", float("inf")) > time.time()
            and secrets.compare_digest(entry["digest"], digest(token)))


def pending_alerts():
    """Opaque change markers only, with no profile, policy or decision capability."""
    from child_access import pending
    from schedule import Weekly
    markers = []
    for control in Weekly.existing(DATA):
        record = control.load()
        item = pending(record, time.time()) if record and record["enabled"] else None
        if item:
            markers.append(digest(item["id"]))
    return sorted(markers)


def alert_access(token, remote, dual=False):
    if not PHONE.exists() or not re.fullmatch("[a-f0-9]{64}", token):
        return False
    entry = json.loads(PHONE.read_text())
    listener = HOME / "alerts.json"
    if not listener.is_file():
        return False
    watch = json.loads(listener.read_text())
    return ((dual or entry.get("tailscale", False) is remote) and watch["paired"] == entry["digest"]
            and secrets.compare_digest(watch["digest"], digest(token)))


def tailscale_ip():
    result = subprocess.run(["tailscale", "ip", "-4"], capture_output=True, text=True,
                            timeout=5, check=True)
    ip = IPv4Address(result.stdout.strip())
    if ip not in TAILNET:
        raise ValueError("Expected a Tailscale IPv4 address.")
    return str(ip)


def certificate(host):
    directory = TAIL_HOME if IPv4Address(host) in TAILNET else HOME
    cert, key = directory / "server.crt", directory / "server.key"
    if json.loads((directory / "address.json").read_text()) != host:
        raise ValueError("Use the original service address or reset the affected pairing.")
    if not cert.exists() and not key.exists():
        subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256",
                        "-nodes", "-days", "730", "-subj", "/CN=Flask and Lamp",
                        "-addext", f"subjectAltName=IP:{host}", "-keyout", str(key), "-out", str(cert)],
                       check=True, capture_output=True)
    if not key.exists() or not cert.exists():
        raise ValueError("Missing phone certificate or key. Restore the pair before continuing.")
    result = subprocess.run(["openssl", "x509", "-in", str(cert), "-noout", "-checkend", "60",
                             "-ext", "subjectAltName"], check=True, capture_output=True, text=True)
    names = {name.strip() for line in result.stdout.splitlines() for name in line.split(",")}
    if f"IP Address:{host}" not in names:
        raise ValueError("Phone certificate address mismatch.")
    return hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert.read_text())).hexdigest()


def routes(lan):
    """Return pins from the installed gateway, even while tailscaled is offline."""
    tail = json.loads((TAIL_HOME / "address.json").read_text())
    if IPv4Address(tail) not in TAILNET:
        raise ValueError("Expected a Tailscale address.")
    def pin(directory):
        der = ssl.PEM_cert_to_DER_cert((directory / "server.crt").read_text())
        return hashlib.sha256(der).hexdigest()
    return dict(lan=lan, lan_pin=pin(HOME), tail=tail, tail_pin=pin(TAIL_HOME))


def invite(host, fingerprint):
    token = secrets.token_hex(32)
    save(INVITE, dict(digest=digest(token), expires=int(time.time()) + 300,
                      tailscale=IPv4Address(host) in TAILNET))
    line = f"FL1:{host}:{fingerprint}:{token}"
    print("Private invitation for one parent phone. Expires in five minutes. Keep it off shared screens.")
    try:
        import qrcode
        qr = qrcode.QRCode(border=4)
        qr.add_data(line)
        qr.print_ascii(invert=True)
    except ImportError:
        pass
    print(line, flush=True)


class Planner:
    """Keep the existing exclusive dashboard lock and the planner's own approval checks."""
    child = None
    session = None
    peer = None
    last = 0

    def close(self):
        proc, self.child = self.child, None
        self.session = self.peer = None
        if proc:
            if proc.poll() is None:
                proc.send_signal(signal.SIGINT)
                try:
                    proc.wait(timeout=12)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
            proc.stdout.close()

    def request(self, path, payload, peer, local, session):
        if path == "/open":
            self.close()
            env = dict(os.environ, SSH_CONNECTION=f"{peer} 0 {local} {PORT}")
            self.child = subprocess.Popen([sys.executable, str(ROOT / "dashboard.py"), "--port", "0"],
                                          env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                          stderr=subprocess.DEVNULL, text=True)
            self.child.stdout.readline()
            link = self.child.stdout.readline().strip()
            match = re.fullmatch(r"http://127\.0\.0\.1:(\d+)/#([a-zA-Z0-9_-]+)", link)
            if not match:
                self.close()
                return 409, b'{"error":"Close the laptop planner and try again. Only one parent session can be open."}'
            self.port = int(match[1])
            self.peer = peer
            self.session = match[2]
        elif (not self.child or self.child.poll() is not None or self.peer != peer
              or not session.isascii() or not secrets.compare_digest(session, self.session)):
            return 401, b'{}'
        self.last = time.monotonic()
        conn = HTTPConnection("127.0.0.1", self.port, timeout=40)
        try:
            conn.request("POST", path, payload, headers={
                "Origin": f"http://127.0.0.1:{self.port}", "Content-Type": "application/json",
                "Authorization": "Bearer " + self.session})
            reply = conn.getresponse()
            body = reply.read()
            if path == "/open" and reply.status == 200:
                self.session = json.loads(body)["key"]
            if path == "/logout" or reply.status == 401:
                self.close()
            return reply.status, body
        finally:
            conn.close()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, body=b"{}"):
        self.send_response(status)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        server = self.server
        if "Transfer-Encoding" in self.headers or len(self.headers.get_all("Content-Length", [])) != 1:
            return self.reply(403)
        try:
            n = int(self.headers["Content-Length"])
            if not 0 < n <= LIMIT:
                return self.reply(413)
            payload = self.rfile.read(n)
            if len(payload) != n:
                return self.reply(400)
            if (self.headers.get("Host") != server.host or "Origin" in self.headers or
                    self.headers.get("Content-Type") != "application/json" or
                    not self.headers.get("Authorization", "").startswith("Bearer ")):
                return self.reply(403)
            token = self.headers["Authorization"].removeprefix("Bearer ")
            if self.path.startswith("/child/"):
                if (server.remote and not server.dual) or n > 32768 or (payload != b"{}" and self.path != "/child/status"):
                    return self.reply(403)
                from child_access import handle
                try:
                    body = json.loads(payload)
                    if not isinstance(body, dict) or set(body) not in (set(), {"activity"}):
                        return self.reply(403)
                    result = handle(DATA, self.client_address[0], self.path[7:], token,
                                    body.get("activity"), remote=server.remote)
                except (KeyError, ValueError, OSError):
                    return self.reply(403)
                return self.reply(200, json.dumps(result).encode())
            if self.path == "/pair":
                with server.lock:
                    if not check_token(INVITE, token, server.remote) or PHONE.exists():
                        return self.reply(403, b'{"error":"Invitation used or expired. Request a new invitation."}')
                    secret = secrets.token_hex(32)
                    INVITE.unlink()
                    save(PHONE, {"digest": digest(secret), "tailscale": server.remote})
                return self.reply(200, json.dumps({"secret": secret}).encode())
            if self.path == "/routes":
                if not server.dual:
                    return self.reply(404)
                if payload != b"{}" or not check_token(PHONE, token, server.remote, dual=True):
                    return self.reply(403)
                return self.reply(200, json.dumps(routes(server.lan_host)).encode())
            if self.path == "/alerts/start":
                with server.lock:
                    if not check_token(PHONE, token, server.remote, dual=server.dual):
                        return self.reply(403)
                    limited = secrets.token_hex(32)
                    save(HOME / "alerts.json", dict(paired=digest(token), digest=digest(limited)))
                return self.reply(200, json.dumps(dict(secret=limited)).encode())
            if self.path == "/alerts":
                if not alert_access(token, server.remote, server.dual):
                    return self.reply(403)
                if not server.listeners.acquire(False):
                    return self.reply(429)
                try:
                    # Hold no planner or device locks while waiting for a change.
                    for attempt in range(11):
                        if not alert_access(token, server.remote, server.dual):
                            return self.reply(403)
                        markers = pending_alerts()
                        output = json.dumps(markers, separators=(",", ":")).encode()
                        if output != payload or attempt == 10:
                            return self.reply(200, output)
                        time.sleep(2)
                finally:
                    server.listeners.release()
            if not ROUTES.fullmatch(self.path):
                return self.reply(404)
            with server.lock:
                if not check_token(PHONE, token, server.remote, dual=server.dual):
                    return self.reply(403, b'{"error":"Phone access revoked. Pair this phone again."}')
                status, body = server.planner.request(self.path, payload, self.client_address[0],
                                                      server.lan_host, self.headers.get("X-Lamp-Session", ""))
            self.reply(status, body)
        except (OSError, HTTPException, ValueError, KeyError):
            self.reply(503, b'{"error":"Planner unavailable. Check the server and reconnect."}')


class Gateway(ThreadingHTTPServer):
    def __init__(self, host, lan=None, *, dual=False):
        self.dual = lan.dual if lan else dual
        self.remote = lan is not None
        if self.remote != (IPv4Address(host) in TAILNET):
            raise ValueError("Incorrect gateway interface for this address.")
        if not self.remote and not any(IPv4Address(host) in net for net in PRIVATE):
            raise ValueError("Expected a private LAN address.")
        # Keep one lock, one phone, one dashboard and the LAN server exclusion for router trials.
        self.lan_host = lan.lan_host if lan else host
        self.planner = lan.planner if lan else Planner()
        self.lock = lan.lock if lan else threading.Lock()
        self.slots = lan.slots if lan else threading.BoundedSemaphore(12)
        self.listeners = lan.listeners if lan else threading.BoundedSemaphore(2)
        self.host = f"{host}:{PORT}"
        self.tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.tls.minimum_version = ssl.TLSVersion.TLSv1_2
        directory = TAIL_HOME if self.remote else HOME
        self.tls.load_cert_chain(directory / "server.crt", directory / "server.key")
        super().__init__((host, PORT), Handler)

    def server_bind(self):
        if self.remote:
            # The shared carrier address range alone does not identify a tailnet.
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, TAIL_DEVICE)
        super().server_bind()

    def verify_request(self, request, addr):
        ip = IPv4Address(addr[0])
        allowed = ip in TAILNET if self.remote else any(ip in net for net in PRIVATE)
        return allowed and self.slots.acquire(False)

    def process_request_thread(self, request, addr):
        try:
            request.settimeout(10)
            with self.tls.wrap_socket(request, server_side=True) as secure:
                self.finish_request(secure, addr)
        except OSError:
            request.close()
        finally:
            self.slots.release()

    def service_actions(self):
        # Linux can keep listening on a deleted interface index. Reading the binding
        # raises ENODEV on removal. A rename also requires a fresh device-bound socket.
        if self.remote and self.socket.getsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, 16) != TAIL_DEVICE:
            raise OSError("Tailscale interface changed.")
        if self.lock.acquire(False):
            try:
                if self.planner.child and (not PHONE.exists() or time.monotonic() - self.planner.last > 180):
                    self.planner.close()
            finally:
                self.lock.release()


def serve_tailscale(lan):
    # The LAN gateway must still work if tailscaled starts late or is offline.
    delay = 5
    while True:
        try:
            host = tailscale_ip()
            certificate(host)
            with Gateway(host, lan) as remote:
                delay = 5
                print("Tailscale phone gateway ready on " + remote.host, flush=True)
                remote.serve_forever()
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            print(f"Tailscale listener unavailable ({type(error).__name__}). Retrying in {delay}s.",
                  file=sys.stderr, flush=True)
            time.sleep(delay)
            delay = min(60, delay * 2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["serve", "invite", "revoke", "install"])
    parser.add_argument("--bind", help="The server's private IPv4 address")
    parser.add_argument("--tailscale", action="store_true", help="Use the server's Tailscale interface")
    parser.add_argument("--dual", action="store_true",
                        help="Allow paired devices on both home Wi-Fi and Tailscale")
    args = parser.parse_args()
    if args.dual:
        if args.action not in ("serve", "install"):
            parser.error("Use --dual on install or serve. Invitations remain single-use on one network.")
        args.tailscale = True
    os.umask(0o077)
    HOME.mkdir(mode=0o700, parents=True, exist_ok=True)
    if any(path.stat().st_mode & 0o077 for path in (DATA, HOME)):
        parser.error("The planner and phone directories must be owner-only.")
    if args.action == "revoke":
        INVITE.unlink(missing_ok=True)
        PHONE.unlink(missing_ok=True)
        print("Phone access and any outstanding invitation revoked.")
        return
    address = HOME / "address.json"
    host = args.bind or (json.loads(address.read_text()) if address.exists() else "")
    if not host or not any(IPv4Address(host) in net for net in PRIVATE):
        parser.error("Specify the server's private IPv4 address with --bind.")
    if not address.exists():
        save(address, host)
    fingerprint = certificate(host)
    if args.tailscale and args.action in ("install", "invite"):
        host = tailscale_ip()
        if args.action == "install":
            TAIL_HOME.mkdir(mode=0o700, exist_ok=True)
            if not (TAIL_HOME / "address.json").exists():
                save(TAIL_HOME / "address.json", host)
        if not (TAIL_HOME / "address.json").exists():
            parser.error("Run install --tailscale first.")
        fingerprint = certificate(host)
    if args.action == "invite":
        if PHONE.exists():
            parser.error("One parent phone is already paired. Revoke it before pairing another.")
        invite(host, fingerprint)
    elif args.action == "install":
        from install_timer import unit_path, UNITS
        UNITS.mkdir(parents=True, exist_ok=True)
        unit = UNITS / "flask-and-lamp-phone.service"
        marker = "# Flask and Lamp phone gateway\n"
        if unit.is_symlink() or unit.exists() and not unit.read_text().startswith(marker):
            parser.error("Refusing to overwrite another service.")
        option = " --dual" if args.dual else " --tailscale" if args.tailscale else ""
        unit.write_text(marker + f"""[Unit]
Description=Private Flask and Lamp phone gateway
After=network-online.target

[Service]
ExecStart={unit_path(Path(sys.executable))} {unit_path(Path(__file__).resolve())} serve{option}
NoNewPrivileges=yes
UMask=0077
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
""")
        subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
        subprocess.run(["systemctl", "--user", "enable", unit.name], check=True)
        subprocess.run(["systemctl", "--user", "restart", unit.name], check=True)
        print("Phone service installed. Run the invite command from your private terminal.")
    else:
        with Gateway(host, dual=args.dual) as server:
            if args.tailscale:
                threading.Thread(target=serve_tailscale, args=(server,), daemon=True).start()
            print("Phone gateway ready on " + server.host, flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                with server.lock:
                    server.planner.close()


if __name__ == "__main__":
    main()
