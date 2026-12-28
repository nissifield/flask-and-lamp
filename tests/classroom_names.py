"""Test optional classroom hostnames without modifying DNS or a trust store."""
import argparse
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "classroom"))
import name

LOCAL = "lamp.home.arpa"
OWNED = "class.example.test"


def refused(host, folder=None):
    try:
        name.overlay(host, folder)
    except (ValueError, OSError, subprocess.CalledProcessError):
        return
    raise AssertionError("Accepted invalid configuration")


def certificates(folder):
    def openssl(*args):
        subprocess.run(["openssl", *args], check=True, cwd=folder, capture_output=True)
    folder.mkdir(mode=0o700)
    openssl("req", "-x509", "-nodes", "-newkey", "rsa:2048", "-days", "1",
            "-subj", "/CN=Fictional CA", "-keyout", "test.key", "-out", "test.crt")
    openssl("req", "-new", "-nodes", "-newkey", "rsa:2048", "-subj", "/CN=" + OWNED,
            "-keyout", "privkey.pem", "-out", "leaf.csr")
    (folder / "ext").write_text("subjectAltName=DNS:" + OWNED + "\n")
    openssl("x509", "-req", "-in", "leaf.csr", "-CA", "test.crt", "-CAkey", "test.key",
            "-days", "1", "-extfile", "ext", "-out", "fullchain.pem")
    return folder / "test.crt"


def check(work, folder, ca):
    for invalid in ("home.arpa", "", "localhost", "lamp.local", OWNED, "-x.home.arpa",
                    "bad-.home.arpa", "x..home.arpa", "a" * 64 + ".home.arpa", "127.0.0.1",
                    "*.home.arpa", "lamp.home.arpa:8080", "x\nimport x.home.arpa", "x/home.arpa"):
        refused(invalid)
    refused(OWNED, folder)  # The disposable CA is unknown.
    with patch.dict(os.environ, SSL_CERT_FILE=str(ca), HOME=str(work)):
        refused(LOCAL, folder)
        refused("wrong.example.test", folder)
        key = folder / "privkey.pem"
        key.chmod(0o644)
        refused(OWNED, folder)
        key.chmod(0o600)
        original = key.read_bytes()
        key.write_bytes((folder / "test.key").read_bytes())
        refused(OWNED, folder)
        key.write_bytes(original)
        config = name.overlay(OWNED, folder)["services"]["portal"]
        assert len(config["volumes"]) == 3
        assert all(":ro," in item for item in config["volumes"])
        assert "PRIVATE KEY" not in json.dumps(config)
        name.prepare(LOCAL, None)
        name.prepare(LOCAL, None)
        try:
            name.prepare(OWNED, folder)
        except ValueError:
            pass
        else:
            raise AssertionError("Unexpected replacement")
        output = work / ".local/share/flask-and-lamp/classroom-name.json"
        assert output.stat().st_mode & 0o077 == 0
        assert json.loads(output.read_text()) == name.overlay(LOCAL)


def rehearse(work, folder, ca):
    address = "127.0.0.49"
    project = "lampnames" + secrets.token_hex(6)
    for path in ("portal", "classroom"):
        shutil.copytree(ROOT / path, work / path)
    for path in ("Caddyfile", "compose.https.yaml"):
        shutil.copyfile(ROOT / path, work / path)
    base = (ROOT / "compose.yaml").read_text()
    for port in (8080, 8081):
        base = base.replace(f":{port}:{port}", f":2{port}:{port}")
    (work / "compose.yaml").write_text(base)
    env = dict(os.environ, PORTAL_IP=address, COMPOSE_PROJECT_NAME=project,
               COMPOSE_DISABLE_ENV_FILE="1", COMPOSE_PROJECT_DIR=str(work))
    command = ["podman-compose", "-p", project, "-f", "compose.yaml", "-f", "compose.https.yaml"]
    root = work / "classroom.crt"

    def run(*cmd, **kwargs):
        return subprocess.run(cmd, cwd=work, env=env, check=True, **kwargs)

    def probe(host, anchor, fail=False):
        for port, path, expected in [(8080, "/status/", b"200"), (8081, "/", b"404")]:
            cmd = ["curl", "-q", "--silent", "--noproxy", "*", "--cacert", anchor,
                   "--connect-to", f"{host}:{port}:{address}:2{port}", "--max-time", "8",
                   "-o", "/dev/null", "-w", "%{http_code}", f"https://{host}:{port}{path}"]
            result = subprocess.run(cmd, capture_output=True)
            if fail:
                assert result.returncode == 60, (host, result)
            else:
                assert result.returncode == 0 and result.stdout == expected, (host, result)
                plain = cmd[:-1] + [f"http://{host}:{port}{path}"]
                assert run(*plain, stdout=subprocess.PIPE).stdout == b"400"

    try:
        run(*command, "up", "-d", "--wait", "--wait-timeout", "180")
        with root.open("wb") as stream:
            run(*command, "exec", "-T", "portal", "cat",
                "/data/caddy/pki/authorities/local/root.crt", stdout=stream)
        inspect = ["podman", "inspect", "--format", "{{.Id}}", project + "_kolibri_1"]
        initial = run(*inspect, stdout=subprocess.PIPE).stdout
        for host, cert, anchor in ((LOCAL, None, root), (OWNED, folder, ca)):
            with patch.dict(os.environ, SSL_CERT_FILE=str(ca)):
                overlay = work / "alias.json"
                overlay.write_text(json.dumps(name.overlay(host, cert)))
            run(*command, "-f", overlay, "up", "-d", "--no-deps", "--force-recreate",
                "--wait", "--wait-timeout", "180", "portal")
            assert run(*inspect, stdout=subprocess.PIPE).stdout == initial
            probe(host, anchor)
            probe(host, root if anchor == ca else ca, fail=True)
            probe(address, root)
            probe("localhost", root)
            # Keep the classroom private even when the client supplies another Host.
            for port in (8080, 8081):
                status = run("curl", "-q", "--silent", "--noproxy", "*", "--cacert", anchor,
                             "--connect-to", f"{host}:{port}:{address}:2{port}", "--max-time", "8",
                             "-H", "Host: unrelated.example", "-o", "/dev/null", "-w", "%{http_code}",
                             f"https://{host}:{port}/", stdout=subprocess.PIPE)
                assert status.stdout == b"403"
    finally:
        run(*command, "down", "-v")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--podman", action="store_true", help="Start a disposable loopback classroom")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        folder = work / "cert"
        ca = certificates(folder)
        check(work, folder, ca)
        if args.podman:
            rehearse(work, folder, ca)
    print("Classroom name checks passed")
