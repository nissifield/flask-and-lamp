"""Optional end-to-end rehearsal with an isolated HTTPS classroom and temporary browser trust."""
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile

from backup import keys, run, use_keyring
from pilot import browser_test
from recovery_example import compare_planner, fixture

ROOT = Path(__file__).resolve().parents[1]
CLI = (sys.executable, "-B", ROOT / "classroom/family_restore.py")
HOST = "127.0.0.43"

# Read the disposable database without starting Kolibri management commands.
# Return only a per-run comparison value, never the stored identifiers.
IDENTITY = """
from hashlib import sha256
from pathlib import Path
import sqlite3, sys
with sqlite3.connect('file:/kolibri/db.sqlite3?mode=ro', uri=True) as db:
    rows = db.execute('SELECT id, current FROM morango_instanceidmodel').fetchall()
assert len(rows) == 1 and rows[0][1] == 1, 'Expected one current instance in a fresh classroom'
node = Path('/kolibri/.node_id').read_bytes()
print(sha256(sys.argv[1].encode() + node + rows[0][0].encode()).hexdigest())
"""


def release_test_agents(home):
    # Free the test keyrings’ file watchers before Podman starts its DNS service.
    for item in ("sender", "custodian", "unrelated"):
        if (home / item).is_dir():
            subprocess.run(["gpgconf", "--homedir", str(home / item), "--kill", "gpg-agent"])


def rehearse(home, source):
    os.umask(0o077)
    nonce = secrets.token_hex(16)
    target = source + "-trial"
    work = home / "project"
    work.mkdir()
    (work / "tests").mkdir()
    shutil.copyfile(ROOT / "tests/smoke.sh", work / "tests/smoke.sh")
    for folder in ("portal", "classroom"):
        shutil.copytree(ROOT / folder, work / folder)
    for name in ("Caddyfile", "compose.https.yaml"):
        shutil.copyfile(ROOT / name, work / name)
    (work / "isolated.yaml").write_text("""services:
  portal:
    networks: [default, edge]
networks:
  default: {internal: true}
  edge: {}
""")
    ca = home / ".local/share/flask-and-lamp/classroom.crt"
    ca.parent.mkdir(parents=True)
    private_browser = dict(os.environ, HOME=str(home), XDG_DATA_HOME=str(home / ".local/share"),
                           XDG_CONFIG_HOME=str(home / ".config"))
    copies = home / "backups"
    copies.mkdir()
    stage = home / "restored"
    stage.mkdir()
    receipt = home / "receipt"
    fixture(home / "profiles")
    plan = home / "profiles/plan.json"
    compose = (ROOT / "compose.yaml").read_text()
    for project in (source, target):
        print("Testing", "original" if project == source else "restored", "HTTPS project", flush=True)
        (work / "compose.yaml").write_text(compose.replace("name: flask-and-lamp", "name: " + project, 1))
        files = "compose.yaml:compose.https.yaml" + (":isolated.yaml" if project == target else "")
        env = dict(os.environ, PORTAL_IP=HOST, COMPOSE_DISABLE_ENV_FILE="1", COMPOSE_PROJECT_DIR=str(work),
                   COMPOSE_PROJECT_NAME=project, COMPOSE_FILE=files, FLASK_LAMP_ENGINE="podman")

        def invoke(*cmd):
            return subprocess.run(cmd, cwd=work, env=env, check=True, stdout=subprocess.PIPE).stdout

        provider = ["podman-compose", "-p", project]

        def identity():
            value = invoke(*provider, "exec", "-T", "kolibri", "python", "-IB", "-c", IDENTITY, nonce).strip()
            assert len(value) == 64
            return value

        try:
            if project == target:
                use_keyring(home, "custodian")
                result = run(*CLI, "verify", copies, "--work", stage, "--root", ca, "--same-as", plan,
                             "--required-gib", "1", "--receipt", receipt, data=b"CHECK\n")
                assert b"matched the selected private file" in result and not list(stage.iterdir())
                command = (*CLI, "stage", copies, "--work", stage, "--project", target, "--root", ca,
                           "--required-gib", "1", "--receipt", receipt, "--same-as")
                confirm = (target + "\n").encode()
                failed = run(*command, plan.with_name("earlier.json"), data=confirm, success=False)
                assert b"differs" in failed and not list(stage.iterdir())
                for suffix in ("_classroom", "_classroom_tls"):
                    assert subprocess.run(["podman", "volume", "exists", target + suffix]).returncode == 1
                print("Stale planner stopped before staging either volume", flush=True)
                run(*command, plan, data=confirm)
                assert (stage / "planner/plan.json").read_bytes() == plan.read_bytes()
                compare_planner(stage / "planner/plan.json", home / "profiles/original-week.txt")
                release_test_agents(home)
            invoke(*provider, "up", "-d", "--wait", "--wait-timeout", "180")
            if project == source:
                original_identity = identity()
            else:
                assert identity() == original_identity, "Restored classroom identity changed"
            verify = (sys.executable, "-B", "classroom/certificate.py", "--project", project,
                      "--host", HOST, "--output", str(ca))
            invoke(*verify)
            # Hold an unused planner port so the check never contacts a household planner.
            with socket.socket() as unused:
                unused.bind(("127.0.0.1", 0))
                status = [sys.executable, "-B", ROOT / "classroom/family_status.py", "--backups", copies,
                          "--loopback", HOST, "--planner-port", str(unused.getsockname()[1])]
                if project == target:
                    status.extend(["--receipt", receipt])
                report = subprocess.check_output(status, env=private_browser)
            assert b"Classroom available" in report, report
            if project == source:
                invoke(sys.executable, "-B", "-c", "from classroom.install import install; "
                       "from pathlib import Path; install(Path.cwd())")
                accounts = json.loads((work / "accounts.json").read_text())
                for database in (home / ".pki/nssdb", home / ".local/share/pki/nssdb"):
                    database.mkdir(parents=True)
                    cmd = ["certutil", "-d", "sql:" + str(database)]
                    run(*cmd, "-N", "--empty-password")
                    run(*cmd, "-A", "-n", "Temporary trial", "-t", "C,,", "-i", ca)
            else:
                assert report.count(b"date only") == 3, report
                for label in (b"Classroom", b"Certificate", b"Planner"):
                    assert label + b" matches" in report, report
                assert b"contents unchecked" in report
                print("All three encrypted copies match the private receipt", flush=True)
                invoke(*provider, "exec", "-T", "kolibri", "python", "-c",
                       "assert all(r.split()[1]!='00000000' for r in open('/proc/net/route').readlines()[1:])")
                browser_test(accounts, revisit=True, base=f"https://{HOST}:8080", env=private_browser)
                print("Restored learner reopened the completed activity and downloaded book", flush=True)
            assert identity() == original_identity, "Classroom identity changed during setup or sign-in"
            # Exercise the guided setup's state check only on this disposable project.
            invoke(sys.executable, "-B", "-c",
                   "import sys; sys.path.insert(0, 'classroom'); import start; "
                   "start.COMPOSE = tuple(sys.argv[1:]); "
                   "assert start.classroom_state(True) == 'LAMP_READY'", *provider)
            assert identity() == original_identity, "Status check changed the current classroom instance"
            browser_test(accounts, coach=project == target, base=f"https://{HOST}:8080",
                         env=private_browser, score=50)
            print("HTTPS browser and saved issuer checks passed", flush=True)
            if project == source:
                # Restart the original pair without recreating it, as in the parent guide.
                issuer = ca.read_bytes()
                invoke(*provider, "stop")
                invoke("timeout", "180s", *provider, "start", "--wait")
                invoke(*verify)
                assert ca.read_bytes() == issuer
                assert identity() == original_identity, "Restart changed the current classroom instance"
                print("Both services ready after restart with the original issuer", flush=True)
        finally:
            invoke(*provider, "down")
        if project == source:
            key = keys(home)
            result = run(*CLI, "save", copies, key, "--project", source, "--plan", plan,
                         "--required-gib", "1", "--write-receipt", receipt, data=b"SAVE\n")
            assert b"Private receipt saved" in result and b"revision " not in result
            assert receipt.stat().st_mode & 0o777 == 0o600


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        source = "lamp-backup-" + secrets.token_hex(5)
        try:
            rehearse(Path(folder), source)
        finally:
            for project in (source, source + "-trial"):
                for volume in ("_classroom", "_classroom_tls"):
                    name = project + volume
                    if subprocess.run(["podman", "volume", "exists", name]).returncode == 0:
                        run("podman", "volume", "rm", name)
            release_test_agents(Path(folder))
    print("Verified restored 50% score, preserved issuer, offline classroom and matching planner.")
