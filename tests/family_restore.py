"""Recover three independent encrypted copies on disposable Podman volumes only."""
from io import BytesIO
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile

from backup import keys, payload, run, use_keyring
from upgrade import fixture

ROOT = Path(__file__).resolve().parents[1]
CLI = (sys.executable, "-B", ROOT / "classroom/family_restore.py")


def files(volume):
    result = run("podman", "volume", "export", volume)
    with tarfile.open(fileobj=BytesIO(result)) as archive:
        return {entry.name: archive.extractfile(entry).read() for entry in archive if entry.isfile()}


def check(folder):
    os.umask(0o077)
    commit = run("git", "-C", ROOT, "rev-parse", "HEAD").strip()
    assert commit in run(*CLI, "check")
    # An extracted project inside an unrelated checkout must not use its parent's revision.
    outer = folder / "unrelated-checkout"
    extracted = outer / "download" / "classroom"
    extracted.mkdir(parents=True)
    for module in (ROOT / "classroom").glob("*.py"):
        shutil.copyfile(module, extracted / module.name)
    command = (sys.executable, "-B", extracted / "family_restore.py")
    assert b"original Git checkout" in run(*command, "check", success=False)
    run("git", "init", "-q", outer)
    run("git", "-C", outer, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.org",
        "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null",
        "commit", "--allow-empty", "-qm", "Unrelated project")
    assert b"original Git checkout" in run(*command, "check", success=False)
    assert b"original Git checkout" in run(*command, "save", folder, "A"*40,
                                           "--required-gib", "1", success=False)
    no_tools = subprocess.run([*CLI, "check"], env=dict(os.environ, PATH=str(folder)),
                              capture_output=True)
    assert no_tools.returncode == 1 and b"Git checkout" in no_tools.stdout
    (folder / "git").symlink_to(shutil.which("git"))
    no_gpg = subprocess.run([*CLI, "check"], env=dict(os.environ, PATH=str(folder)),
                            capture_output=True)
    assert no_gpg.returncode == 1 and b"Install GnuPG" in no_gpg.stdout
    project = "fictional" + secrets.token_hex(8)
    new = project + "trial"
    volume = project + "_classroom"
    target = new + "_classroom"
    key = keys(folder)
    copies = folder / "backups"
    work = folder / "work"
    copies.mkdir()
    work.mkdir()
    fixture(folder / "private")
    planner = folder / "private/plan.json"
    root = folder / "root.crt"
    root.write_bytes(run("openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
                         "-keyout", os.devnull, "-nodes", "-subj", "/CN=Test",
                         "-addext", "basicConstraints=critical,CA:TRUE"))
    db = folder / "test.sqlite3"
    connection = sqlite3.connect(db)
    with connection:
        connection.execute("CREATE TABLE report (lesson TEXT, learner TEXT, score INTEGER)")
        connection.execute("INSERT INTO report VALUES ('Fictional map', 'Fictional learner', 5)")
    connection.close()
    lesson = {"db.sqlite3": db.read_bytes(), ".node_id": b"fictional"}
    ca = {".https-required": b"", "caddy/pki/authorities/local/root.crt": root.read_bytes(),
          "caddy/pki/authorities/local/root.key": b"fictional test placeholder"}
    receipt = folder / "independent"
    save = (*CLI, "save", copies, key, "--project", project, "--required-gib", "1", "--plan", planner)
    stage = (*CLI, "stage", copies, "--project", new, "--work", work, "--required-gib", "1",
             "--root", root, "--receipt", receipt)
    confirm = (new + "\n").encode()
    try:
        for name, records, label in ((volume, lesson, b"classroom volume"), (volume + "_tls", ca, b"certificate volume")):
            result = run(*save, data=b"SAVE\n", success=False)
            assert label in result and b"revision " not in result and not list(copies.iterdir())
            run("podman", "volume", "create", name)
            run("podman", "volume", "import", name, "-", data=payload(records))
        run(*save, data=b"\n", success=False)
        run(*save, "--required-gib", "99999999", data=b"SAVE\n", success=False)
        run(*save, "--mount", copies, data=b"SAVE\n", success=False)
        assert not list(copies.iterdir())
        # A relative --plan belongs to the caller, even when the helper runs from the checkout.
        output = subprocess.run([*save[:-1], planner.relative_to(folder)], cwd=folder, input=b"SAVE\n",
                                capture_output=True, check=True).stdout.decode()
        lines = output[output.index("revision "):].splitlines()[:4]
        assert len(list(copies.iterdir())) == 3
        tls = copies / lines[2].split()[1]
        initial = {path: path.read_bytes() for path in copies.iterdir()}
        assert not any(b"Fictional" in data for data in initial.values())
        bad = folder / "private-marker"
        bad.mkdir()
        (bad / "invalid").write_bytes(b'{"private-marker": true}')
        (bad / "permissions").write_bytes(planner.read_bytes())
        (bad / "permissions").chmod(0o644)
        (bad / "link").symlink_to(planner)
        for problem in ("missing", "invalid", "permissions", "link"):
            result = run(*save[:-1], bad / problem, data=b"SAVE\n", success=False)
            assert b"Check the saved planner" in result and b"revision " not in result
            assert b"private-marker" not in result and b"Fictional" not in result
            assert initial == {path: path.read_bytes() for path in copies.iterdir()}
        receipt.write_text("\n".join(lines).replace("revision ", "revision old"))
        run(*stage, data=confirm, success=False)
        receipt.write_text("\n".join(lines))
        use_keyring(folder, "unrelated")
        run(*stage, data=confirm, success=False)
        use_keyring(folder, "custodian")
        run(*stage, data=b"\n", success=False)
        (work / "existing").write_text("keep")
        run(*stage, data=confirm, success=False)
        assert (work / "existing").read_text() == "keep"
        (work / "existing").unlink()
        tls.unlink()
        run(*stage, data=confirm, success=False)
        tls.write_bytes(initial[tls][:-5])
        run(*stage, data=confirm, success=False)
        tls.write_bytes(initial[tls])
        assert not list(work.iterdir())
        run("podman", "volume", "exists", target, success=False)
        run("podman", "volume", "exists", target + "_tls", success=False)
        assert b"Staged only" in run(*stage, data=confirm)
        assert (work / "planner/plan.json").read_bytes() == planner.read_bytes()
        second = folder / "retry"
        second.mkdir()
        run(*stage, "--work", second, data=confirm, success=False)
        assert not list(second.iterdir())
        assert files(volume) == files(target) == lesson
        assert files(volume + "_tls") == files(target + "_tls") == ca
        db.write_bytes(files(target)["db.sqlite3"])
        connection = sqlite3.connect(db)
        assert connection.execute("SELECT * FROM report").fetchall() == [("Fictional map", "Fictional learner", 5)]
        connection.close()
        assert initial == {path: path.read_bytes() for path in copies.iterdir()}
        assert b"Incomplete recovery" in run(*CLI, "compare", data=b"n\n" + b"y\n"*7, success=False)
        assert b"reported by parent" in run(*CLI, "compare", data=b"y\n"*8)
    finally:
        for name in (volume, volume + "_tls", target, target + "_tls"):
            subprocess.run(["podman", "volume", "rm", name], capture_output=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        try:
            check(Path(directory))
        finally:
            for home in ("custodian", "sender", "unrelated"):
                subprocess.run(["gpgconf", "--homedir", str(Path(directory) / home), "--kill", "gpg-agent"])
    print("Three encrypted copies, guarded restore, fictional records and interruption checks passed")
