"""Disposable rootless Podman rehearsal. No real Tailscale interface or user CA changes."""
from contextlib import ExitStack
from ipaddress import IPv4Address
import os
from pathlib import Path
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "classroom"))
import tailnet


def rehearse(work, lessons):
    name = "lamptest" + secrets.token_hex(5)
    lan, remote = "127.0.0.39", "127.0.0.40"
    simulated = "100.89.45.11"
    ca = work / "classroom.crt"
    for folder in ("portal", "classroom"):
        shutil.copytree(ROOT / folder, work / folder)
    for file in ("Caddyfile", "compose.yaml", "compose.https.yaml", "compose.tailnet.yaml"):
        shutil.copyfile(ROOT / file, work / file)
    env = dict(os.environ, PORTAL_IP=lan, PORTAL_SCHEME="https", CURL_CA_BUNDLE=str(ca),
               TAIL_IP=simulated, CLASSROOM_PROJECT=name, COMPOSE_PROJECT_NAME=name,
               COMPOSE_FILE="compose.yaml:compose.https.yaml", FLASK_LAMP_ENGINE="podman",
               COMPOSE_PROJECT_DIR=str(work), COMPOSE_DISABLE_ENV_FILE="1")
    base = ["podman-compose", "-p", name, "-f", "compose.yaml", "-f", "compose.https.yaml"]
    side = ["podman-compose", "-p", name + "-tailnet", "-f", "compose.tailnet.yaml"]
    start = ["up", "-d", "--wait", "--wait-timeout", "180"]

    def run(*cmd, **options):
        subprocess.run(cmd, cwd=work, env=env, check=True, **options)

    def smoke(host):
        run("env", "PORTAL_IP=" + host, "sh", ROOT / "tests/smoke.sh")

    with ExitStack() as cleanup:
        cleanup.callback(run, *base, "down", "-v")
        run(*base, *start)
        with ca.open("wb") as out:
            run(*base, "exec", "-T", "portal", "cat", "/data/caddy/pki/authorities/local/root.crt", stdout=out)
        smoke(lan)
        if lessons:
            run(sys.executable, "-c", "import sys,pathlib; sys.path.insert(0,'classroom'); "
                "import install; install.install(pathlib.Path('.'))")

        cleanup.callback(run, *side, "down")
        run(*side, *start)
        # The IP on the certificate is a fictional tailnet address. Only the
        # machine-local backends are contacted by the installer's TLS checks.
        real = subprocess.check_output
        def fake(cmd, **kwargs):
            return simulated if cmd == ["tailscale", "ip", "-4"] else real(cmd, **kwargs)

        with patch.object(Path, "home", return_value=work), patch("subprocess.check_output", fake), \
                patch("socket.if_nametoindex", return_value=1):
            tailnet.install(IPv4Address(simulated), ca)
        units = list((work / ".config/systemd/user").glob("flask-and-lamp-classroom*"))
        assert len(units) == 4
        for port in ("8080", "8081"):
            run("systemd-analyze", "--user", "verify", "--instance=" + port, *units)
        run(*side, "down")
        smoke(lan)

        # Use a separate loopback address and temporary user sockets in place
        # of tailscale0. This also exercises the actual TLS clients end to end.
        env["TAIL_IP"] = remote
        run(*side, *start)
        watcher = (work / ".config/systemd/user" / (tailnet.WATCH + ".service")).read_text()
        checks = [line.split("=", 1)[1] for line in watcher.splitlines() if line.startswith("ExecStart=")]

        def missing():
            # Exercise the watcher's actual socket checks. Report restart targets
            # instead of operating on the household user's services.
            result = []
            for check in checks:
                command = check.replace(simulated + "%%tailscale0", remote + "%lo").replace(
                    "systemctl --user --no-block restart", "echo")
                result.extend(subprocess.check_output(shlex.split(command), text=True).split())
            return result

        assert missing() == [tailnet.NAME + port + ".socket" for port in ("8080", "8081")]
        for port in ("8080", "8081"):
            unit = name + "-" + port
            run("systemd-run", "--user", "--unit=" + unit, "--collect",
                "--socket-property=ListenStream=" + remote + ":" + port,
                "--socket-property=BindToDevice=lo", "-p", "NoNewPrivileges=yes",
                tailnet.PROXY, "127.0.0.1:1" + port)
            cleanup.callback(subprocess.run, ["systemctl", "--user", "stop",
                                              unit + ".socket", unit + ".service"])
            assert missing() == ([tailnet.NAME + "8081.socket"] if port == "8080" else [])
        smoke(lan)
        smoke(remote)
        if lessons:
            run(sys.executable, ROOT / "tests/pilot.py", "--https-browser", remote,
                "--ca", ca, "--accounts", work / "accounts.json")
    print("LAN and tailnet HTTPS classroom rehearsal passed")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lessons", action="store_true", help="Provision fictional accounts and run the browser pilot")
    with tempfile.TemporaryDirectory() as folder:
        rehearse(Path(folder), parser.parse_args().lessons)
