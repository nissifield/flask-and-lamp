"""Optional same-host upgrade and rollback exercise. Only disposable HTTPS projects."""
import argparse
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from backup import keys, run, use_keyring
from family_https_restore import release_test_agents
from pilot import browser_test, sign_in, sign_out
from recovery_example import compare_planner, fixture

HOST = "127.0.0.46"
PYTHON = (sys.executable, "-B")


def project_run(home, project, checkout, ca, accounts):
    work = home / project
    work.mkdir()
    (work / "tests").mkdir()
    shutil.copyfile(checkout / "tests/smoke.sh", work / "tests/smoke.sh")
    for name in ("portal", "classroom"):
        shutil.copytree(checkout / name, work / name)
    for name in ("Caddyfile", "compose.https.yaml"):
        shutil.copyfile(checkout / name, work / name)
    compose = (checkout / "compose.yaml").read_text()
    assert compose.startswith("name: flask-and-lamp\n")
    (work / "compose.yaml").write_text(compose.replace("name: flask-and-lamp", "name: " + project, 1))
    files = "compose.yaml:compose.https.yaml"
    restored = accounts is not None
    if restored:
        (work / "isolated.yaml").write_text("""services:
  portal:
    networks: [default, edge]
networks:
  default: {internal: true}
  edge: {}
""")
        files += ":isolated.yaml"
    env = dict(os.environ, PORTAL_IP=HOST, COMPOSE_DISABLE_ENV_FILE="1", COMPOSE_PROJECT_DIR=str(work),
               COMPOSE_PROJECT_NAME=project, COMPOSE_FILE=files, FLASK_LAMP_ENGINE="podman")

    def invoke(*args):
        return subprocess.run(args, cwd=work, env=env, stdout=subprocess.PIPE, check=True).stdout

    provider = ("podman-compose", "-p", project)
    try:
        invoke(*provider, "up", "-d", "--wait", "--wait-timeout", "180")
        invoke(*PYTHON, "classroom/certificate.py", "--project", project, "--host", HOST, "--output", ca)
        if restored:
            invoke(*provider, "exec", "-T", "kolibri", "python", "-c",
                   "assert all(r.split()[1]!='00000000' for r in open('/proc/net/route').readlines()[1:])")
        else:
            invoke(*PYTHON, "-c", "from classroom.install import install; from pathlib import Path; install(Path.cwd())")
            accounts = json.loads((work / "accounts.json").read_text())
            for database in (home / ".pki/nssdb", home / ".local/share/pki/nssdb"):
                database.mkdir(parents=True)
                cmd = ["certutil", "-d", "sql:" + str(database)]
                run(*cmd, "-N", "--empty-password")
                run(*cmd, "-A", "-n", "Temporary trial", "-t", "C,,", "-i", ca)
        private = dict(os.environ, HOME=str(home), XDG_DATA_HOME=str(home / ".local/share"),
                       XDG_CONFIG_HOME=str(home / ".config"))
        base = f"https://{HOST}:8080"
        browser_test(accounts, coach=restored, base=base, env=private, score=50)
        if restored:
            # The adult report alone cannot establish that the learner can still sign in.
            with sync_playwright() as driver:
                browser = driver.chromium.launch(env=private)
                page = browser.new_page(service_workers="block")
                page.set_default_timeout(12000)
                page.route("**/*", lambda route: route.continue_()
                           if urlsplit(route.request.url).hostname == HOST else route.abort())
                sign_in(page, "learner", accounts, base)
                # A fresh browser may show the learner welcome step again.
                welcome = page.get_by_role("button", name="Continue", exact=True)
                lesson = page.locator("a").filter(has_text="Good Samaritan").first
                welcome.or_(lesson).first.wait_for()
                if welcome.is_visible():
                    welcome.click()
                lesson.wait_for()
                sign_out(page)
                browser.close()
        return accounts
    finally:
        invoke(*provider, "down")


def rehearse(home, projects, current, target, current_id, target_id):
    start = time.monotonic()
    assert current_id != target_id
    for port in (8080, 8081):
        with socket.socket() as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind((HOST, port))
            probe.listen()
    check = (*PYTHON, target / "classroom/upgrade_check.py", "--current", current,
             "--current-id", current_id, "--storage", home, "--required-gib", "1", "--target-id")
    assert b"Source comparison complete" in run(*check, target_id)
    run(*check, current_id, success=False)
    for name in ("compose.yaml", "compose.https.yaml"):
        if (current / name).read_bytes() != (target / name).read_bytes():
            raise ValueError("This exercise requires matching container pins and Compose settings.")
    print("Verified source revisions and refused a mismatched target.", current_id, target_id, flush=True)
    restore = (*PYTHON, current / "classroom/family_restore.py")
    copies = home / "backups"
    copies.mkdir()
    receipt = home / "receipt"
    ca = home / "classroom.crt"
    fixture(home / "profiles")
    plan = home / "profiles/plan.json"
    accounts = project_run(home, projects[0], current, ca, None)
    original = ca.read_bytes()
    key = keys(home)
    output = run(*restore, "save", copies, key, "--project", projects[0], "--plan", plan,
                 "--required-gib", "1", data=b"SAVE\n").decode()
    receipt.write_text("\n".join(output[output.index("revision "):].splitlines()[:4]))
    use_keyring(home, "custodian")
    print(f"Original HTTPS classroom and 50% learner result saved after {time.monotonic()-start:.0f}s.", flush=True)
    for label, project, checkout in (("Upgrade", projects[1], target), ("Rollback", projects[2], current)):
        stage = home / (project + "-files")
        stage.mkdir()
        args = (copies, "--work", stage, "--root", ca, "--required-gib", "1", "--receipt", receipt)
        if label == "Upgrade":
            failed = run(*restore, "verify", *args, "--same-as", plan.with_name("earlier.json"),
                         data=b"CHECK\n", success=False)
            assert b"differs" in failed and not list(stage.iterdir())
            cancelled = run(*restore, "stage", *args, "--project", project, data=b"\n", success=False)
            assert b"stage both volumes" in cancelled and not list(stage.iterdir())
            for suffix in ("_classroom", "_classroom_tls"):
                assert subprocess.run(["podman", "volume", "exists", project + suffix]).returncode == 1
            print("Stale plan rejected and cancelled staging left both volumes absent.", flush=True)
        result = run(*restore, "verify", *args, "--same-as", plan, data=b"CHECK\n")
        assert b"matched the selected private file" in result and not list(stage.iterdir())
        run(*restore, "stage", *args, "--project", project, data=(project + "\n").encode())
        saved = stage / "planner/plan.json"
        assert saved.read_bytes() == plan.read_bytes()
        compare_planner(saved, home / "profiles/original-week.txt")
        run(*PYTHON, "-c", "import json,sys;sys.path.insert(0,sys.argv[1]);from plans import validate;"
            "validate(json.load(open(sys.argv[2])))", checkout / "parent", saved)
        release_test_agents(home)
        project_run(home, project, checkout, ca, accounts)
        assert ca.read_bytes() == original
        print(f"{label} passed after {time.monotonic()-start:.0f}s. Issuer, both plans and coach score match.", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without Python optimisation so the checks execute.")
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("current", "target"):
        parser.add_argument("--" + option, type=Path, required=True)
        parser.add_argument("--" + option + "-id", required=True)
    args = parser.parse_args()
    if any(os.getenv(name) for name in ("CONTAINER_HOST", "CONTAINER_CONNECTION", "DOCKER_HOST",
                                        "COMPOSE_FILE", "COMPOSE_PROJECT_NAME", "PORTAL_IP", "PORTAL_SCHEME")):
        raise SystemExit("Use a local Podman account without remote or custom project settings.")
    if run("podman", "info", "--format", "{{.Host.Security.Rootless}}").strip() != b"true":
        raise SystemExit("This exercise requires rootless Podman.")
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as folder:
        prefix = "lamp-upgrade-" + secrets.token_hex(6)
        projects = [prefix + suffix for suffix in ("-old", "-new", "-back")]
        for project in projects:
            for suffix in ("_classroom", "_classroom_tls"):
                if subprocess.run(["podman", "volume", "exists", project + suffix]).returncode != 1:
                    raise SystemExit("Could not confirm unused disposable storage.")
        try:
            rehearse(Path(folder), projects, args.current.resolve(), args.target.resolve(),
                     args.current_id, args.target_id)
        finally:
            for project in projects:
                for suffix in ("_classroom", "_classroom_tls"):
                    name = project + suffix
                    if subprocess.run(["podman", "volume", "exists", name]).returncode == 0:
                        run("podman", "volume", "rm", name)
            release_test_agents(Path(folder))
