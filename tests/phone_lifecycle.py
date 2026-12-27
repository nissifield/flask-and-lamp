"""Run python3 tests/phone_lifecycle.py as a regular Linux user, without sudo.

Requires Python 3.10+, unprivileged user and network namespaces, util-linux
unshare, iproute2, a kernel with dummy interfaces, OpenSSL and systemd-analyze.
The gateway uses real TLS in a temporary network namespace. The Tailscale CLI
and systemctl are stubs. This tests process restarts, not an actual host reboot.
"""
from contextlib import closing, contextmanager
import errno
from http.client import HTTPSConnection
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import ssl
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
PHONE = [sys.executable, "-B", ROOT / "parent/phone.py"]
LAN, REMOTE = "10.23.0.1", "100.64.1.2"


def isolated():
    if os.geteuid() == 0:
        raise SystemExit("Run as a regular user without sudo.")
    for tool in ("unshare", "ip", "openssl", "systemd-analyze"):
        if not shutil.which(tool):
            raise SystemExit(f"Install {tool} first.")
    # Retain the original namespace identity so the child can verify isolation.
    fd = os.open("/proc/self/ns/net", os.O_RDONLY)
    try:
        return subprocess.run(["unshare", "--user", "--map-root-user", "--net",
                               sys.executable, "-I", "-B", Path(__file__).resolve(), str(fd)],
                              pass_fds=(fd,)).returncode
    finally:
        os.close(fd)


def ip(*args):
    subprocess.run(["ip", *args], check=True)


def add_interface():
    ip("link", "add", "tailscale0", "type", "dummy")
    ip("address", "add", REMOTE + "/32", "dev", "tailscale0")
    ip("link", "set", "tailscale0", "up")


@contextmanager
def running(env, failures, mode="--tailscale"):
    with failures.open("wb") as log:
        proc = subprocess.Popen([*PHONE, "serve", mode], env=env,
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=log, start_new_session=True)
        try:
            yield
        finally:
            proc.send_signal(signal.SIGINT)
            try:
                if proc.wait(timeout=15):
                    raise RuntimeError("Gateway process exited unexpectedly.")
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
                raise


def wait_for(check):
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        try:
            if check():
                return
        except (ConnectionRefusedError, TimeoutError):
            pass
        time.sleep(.1)
    raise TimeoutError("Gateway lifecycle check timed out.")


def exercise(home):
    # No fallback to the host's service manager or Tailscale binary.
    env = dict(HOME=str(home), XDG_CONFIG_HOME=str(home / ".config"), XDG_RUNTIME_DIR=str(home),
               PATH=str(home), PYTHONDONTWRITEBYTECODE="1",
               DBUS_SESSION_BUS_ADDRESS="unix:path=" + str(home / "no-bus"))
    (home / "openssl").symlink_to(shutil.which("openssl"))
    for name, body in (("systemctl", 'echo "$@" >> "$HOME/calls"'),
                       ("tailscale", f'test "$*" = "ip -4" && echo {REMOTE}')):
        command = home / name
        command.write_text("#!/bin/sh\n" + body + "\n")
        command.chmod(0o700)

    ip("link", "set", "lo", "up")
    subprocess.run([*PHONE, "install", "--bind", LAN, "--tailscale"], env=env,
                   stdout=subprocess.DEVNULL, check=True)
    unit = home / ".config/systemd/user/flask-and-lamp-phone.service"
    assert (home / "calls").read_text().splitlines() == [
        "--user daemon-reload", f"--user enable {unit.name}", f"--user restart {unit.name}"]
    subprocess.run([shutil.which("systemd-analyze"), "--user", "--man=no", "verify", unit],
                   env=env, check=True)
    early = subprocess.run([*PHONE, "serve", "--tailscale"], env=env, capture_output=True, timeout=10)
    assert early.returncode and f"Errno {errno.EADDRNOTAVAIL}".encode() in early.stderr
    assert "Restart=on-failure" in unit.read_text() and "RestartSec=10" in unit.read_text()
    print("User unit verified. A missing LAN address causes a retryable startup failure.", flush=True)
    ip("address", "add", LAN + "/32", "dev", "lo")

    directory = home / ".local/share/flask-and-lamp/parent/phone"
    trust = {LAN: ssl.create_default_context(cafile=str(directory / "server.crt")),
             REMOTE: ssl.create_default_context(cafile=str(directory / "tailscale/server.crt"))}

    def post(host, path, token="0"*64, session="", expected=200):
        with socket.socket() as sock, closing(HTTPSConnection(host, 8843, context=trust[host])) as client:
            sock.settimeout(3)
            if host == REMOTE:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, b"tailscale0\0")
            sock.connect((host, 8843))
            client.sock = trust[host].wrap_socket(sock, server_hostname=host)
            client.request("POST", "/" + path, "{}", {"Content-Type": "application/json",
                           "Authorization": "Bearer " + token, "X-Lamp-Session": session})
            response = client.getresponse()
            assert response.status == expected, (path, response.status)
            return json.loads(response.read())

    failures = home / "failures"
    with running(env, failures):
        wait_for(lambda: b"Tailscale listener unavailable" in failures.read_bytes())
        post(LAN, "open", expected=403)
        add_interface()
        wait_for(lambda: post(REMOTE, "open", expected=403))
        code = subprocess.check_output([*PHONE, "invite", "--tailscale"], env=env, text=True)
        token = post(REMOTE, "pair", code.splitlines()[-1].split(":")[-1])["secret"]
        session = post(REMOTE, "open", token)["key"]
        post(REMOTE, "pairings", token, session)
        ip("link", "delete", "tailscale0")
        add_interface()
        wait_for(lambda: failures.read_bytes().count(b"Tailscale listener unavailable") >= 2)
        post(LAN, "open", token, expected=403)
        wait_for(lambda: post(REMOTE, "pairings", token, session))
        post(REMOTE, "logout", token, session)
        print("Late interface and replacement recovered. LAN available. Remote session preserved.", flush=True)

    with running(env, failures):
        wait_for(lambda: post(REMOTE, "open", expected=403))
        session = post(REMOTE, "open", token)["key"]
        post(REMOTE, "pairings", token, session)
        post(REMOTE, "logout", token, session)
        print("Gateway restart retained the certificate and pairing. Sign-out passed.", flush=True)

    # Upgrade the existing remote-only credential. No invitation or reset required.
    subprocess.run([*PHONE, "install", "--dual"], env=env, check=True, stdout=subprocess.DEVNULL)
    assert "serve --dual" in unit.read_text()
    with running(env, failures, "--dual"):
        wait_for(lambda: post(REMOTE, "open", expected=403))
        pins = post(REMOTE, "routes", token)
        assert pins == post(LAN, "routes", token)
        assert (pins["lan"], pins["tail"]) == (LAN, REMOTE)
        import hashlib
        for key, cert in (("lan_pin", "server.crt"), ("tail_pin", "tailscale/server.crt")):
            raw = ssl.PEM_cert_to_DER_cert((directory / cert).read_text())
            assert pins[key] == hashlib.sha256(raw).hexdigest()
        session = post(REMOTE, "open", token)["key"]
        post(LAN, "pairings", token, session, expected=401)
        post(REMOTE, "logout", token, session)
        listener = post(REMOTE, "alerts/start", token)["secret"]
        post(LAN, "routes", listener, expected=403)
        post(LAN, "alerts", listener)
        ip("link", "delete", "tailscale0")
        assert pins == post(LAN, "routes", token)
        session = post(LAN, "open", token)["key"]
        post(LAN, "pairings", token, session)
        post(LAN, "logout", token, session)
        add_interface()
        wait_for(lambda: post(REMOTE, "open", expected=403))
        session = post(REMOTE, "open", token)["key"]
        post(REMOTE, "logout", token, session)
        subprocess.run([*PHONE, "revoke"], env=env, check=True, stdout=subprocess.DEVNULL)
        for address in (LAN, REMOTE):
            for path in ("routes", "open"):
                post(address, path, token, expected=403)
            post(address, "alerts", listener, expected=403)
        code = subprocess.check_output([*PHONE, "invite"], env=env, text=True)
        invite = code.splitlines()[-1].split(":")[-1]
        post(REMOTE, "pair", invite, expected=403)
        token = post(LAN, "pair", invite)["secret"]
        post(REMOTE, "routes", token)
        print("Dual access, network loss, peer separation, revocation and LAN enrollment passed.", flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        sys.exit(isolated())
    if len(sys.argv) != 2 or not sys.argv[1].isdigit():
        raise SystemExit(__doc__)
    original = int(sys.argv[1])
    mapping = Path("/proc/self/uid_map").read_text().split()
    if (os.geteuid() != 0 or len(mapping) != 3 or mapping[0] != "0" or mapping[1] == "0"
            or mapping[2] != "1" or not os.readlink(f"/proc/self/fd/{original}").startswith("net:[")
            or os.path.samestat(os.fstat(original), os.stat("/proc/self/ns/net"))
            or socket.if_nameindex() != [(1, "lo")]):
        raise SystemExit("Refusing to change interfaces outside a fresh test namespace.")
    os.close(original)
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as tmp:
        exercise(Path(tmp))
