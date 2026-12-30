"""Recover three independent encrypted copies on disposable Podman volumes only."""
from io import BytesIO
import os
from pathlib import Path
import secrets
import shutil
import socket
import sqlite3
import subprocess
import sys
import tarfile
import tempfile

from backup import keys, payload, run, use_keyring
from recovery_example import compare_planner, fixture

ROOT = Path(__file__).resolve().parents[1]
CLI = (sys.executable, "-B", ROOT / "classroom/family_restore.py")


def files(volume):
    result = run("podman", "volume", "export", volume)
    with tarfile.open(fileobj=BytesIO(result)) as archive:
        return {entry.name: archive.extractfile(entry).read() for entry in archive if entry.isfile()}


def comparison_checks():
    # Read-only. No classroom, browser, database or actual key needed.
    sheet = (ROOT / "docs/recovery-check.md").read_text()
    yes = [b"y"] * 16

    def compare(answers, success=False):
        result = run(*CLI, "compare", data=b"".join(value + b"\n" for value in answers), success=success)
        assert b"private-marker" not in result
        if success:
            assert b"reported by parent" in result
        else:
            assert b"reported by parent" not in result and b"Incomplete recovery" in result
        return result.decode().split("Incomplete recovery.")[-1]

    prompts = compare(yes, success=True)
    assert prompts.count("matched?") == len(yes)
    for row in range(1, len(yes) + 1):
        assert f"| {row} |" in sheet
        assert f"{row}. " in prompts

    expected_rows = {
        3: ("Alex", "compare lengths", "Sam", "explain a drawing"),
        4: ("Tuesday 3 March 2026",), 5: ("Thursday 5 March", "Friday 6 March"),
        6: ("Sketch A", "Sketch B"), 7: ("Used a ruler", "Blue folder"),
        8: ("Alex", "Sam"), 9: ("Folded span",), 10: ("span.png",),
        11: ("Sample Learner", "Family", "The Good Samaritan", "Zenande’s helping hands"),
        12: ("50%", "Who is my neighbor?"), 14: (".lamp-plan", ".lamp-state"),
        15: (".lamp-family", "Alex", "Victoria", "Blue folder"),
        16: ("Alex", "Office", "Try 1", "Try 2", "unused"),
    }
    for row, terms in expected_rows.items():
        expected = next(line for line in sheet.splitlines() if line.startswith(f"| {row} |"))
        assert all(term in expected for term in terms), row

    # A positive picture or successful sign-in cannot hide a separate failure.
    for row, answer, expected in ((1, b"n", "Recovery key"), (5, b"", "Latest planner change"),
                                  (8, b"private-marker", "protected evidence"),
                                  (10, b"n", "Full originals"), (12, b"N", "Coach report"),
                                  (14, b"n", ".lamp-state"), (15, b"n", ".lamp-family"),
                                  (16, b"", "editable Office file")):
        answers = yes.copy()
        answers[row - 1] = answer
        summary = compare(answers)
        assert f" - {row}. " in summary and summary.count(" - ") == 1 and expected in summary

    # Retain an earlier negative answer and list every unconfirmed check on EOF.
    summary = compare([b"n", *yes[1:8]])
    assert "Recovery key" in summary and "Both HTTPS" not in summary
    assert "Saved picture" in summary and "settings review" in summary
    assert summary.count(" - ") == 9
    pending = compare(yes[:15])
    assert " - 16. Each editable Office file" in pending and pending.count(" - ") == 1
    assert ".lamp-family" in compare(yes[:14])
    assert ".lamp-state" in compare(yes[:13])  # An earlier sheet cannot approve the added row.


def interrupted_receipts(folder, project, key, planner):
    """Fail during actual disposable exports without touching the other test snapshot."""
    script = """
from pathlib import Path
import sys
sys.path.insert(0, sys.argv.pop(1))
scenario = sys.argv.pop(1)
import family_restore as helper

write = helper.backup.receipt
export = helper.backup.backup

def wrap_export(*args, **kwargs):
    result = export(*args, **kwargs)
    if scenario == 'interrupted':
        raise KeyboardInterrupt
    if scenario.endswith('-unmounted'):
        # The empty folder is still there, but the chosen drive disappeared.
        Path.is_mount = lambda path: False
    if scenario == 'receipt-read-only':
        Path(sys.argv[sys.argv.index('--write-receipt') + 1]).parent.chmod(0o500)
    if scenario == 'edited':
        plan = Path(sys.argv[sys.argv.index('--plan') + 1])
        plan.write_bytes(plan.read_bytes() + b' ')
    if scenario == 'damaged':
        (args[1] / result[1]).write_bytes(b'private-marker')
    return result

def wrap_write(path, content, **kwargs):
    if scenario == 'existing':
        path.write_text('keep this earlier record')
    write(path, content, **kwargs)

helper.backup.backup = wrap_export
helper.backup.receipt = wrap_write
raise SystemExit(helper.main())
"""
    for scenario in ("interrupted", "edited", "damaged", "existing", "backup-unmounted",
                     "receipt-unmounted", "receipt-read-only"):
        base = folder / scenario
        copies = base / "backups"
        copies.mkdir(parents=True)
        work = base / "plan.json"
        work.write_bytes(planner.read_bytes())
        receipt = base / "private-marker"
        mount = next(p for p in base.parents if p.is_mount())
        option = "--mount" if scenario == "backup-unmounted" else "--receipt-mount"
        result = run(sys.executable, "-B", "-c", script, ROOT / "classroom", scenario, "save",
                     copies, key, "--project", project, "--required-gib", "1", "--plan", work,
                     "--write-receipt", receipt, option, mount, data=b"SAVE\n", success=False)
        if scenario == "receipt-read-only":
            base.chmod(0o700)
            assert b"Receipt folder needs" in result
        assert b"revision " not in result and b"Private receipt saved" not in result
        assert b"private-marker" not in result and b"Alex" not in result
        if scenario == "edited":
            assert b"planner changed" in result and work.read_bytes() != planner.read_bytes()
        if scenario == "existing":
            assert receipt.read_text() == "keep this earlier record"
        else:
            assert not receipt.exists()
        if scenario == "receipt-unmounted":
            assert b"Receipt drive unconfirmed" in result
        if scenario == "backup-unmounted":
            assert b"Backup drive unconfirmed" in result
        stopped_early = scenario in ("interrupted", "receipt-read-only") or scenario.endswith("-unmounted")
        assert len(list(copies.iterdir())) == (1 if stopped_early else 3)


def interrupted_staging(stage, project, folder, planner, lesson):
    """Interrupt the second volume import after the first one has actually completed."""
    script = """
import subprocess, sys
sys.path.insert(0, sys.argv.pop(1))
import family_restore as helper
invoke = subprocess.run
def stop(args, **kwargs):
    if args[:3] == ["podman", "volume", "import"] and args[3].endswith("_tls"):
        raise KeyboardInterrupt
    return invoke(args, **kwargs)
subprocess.run = stop
raise SystemExit(helper.main())
"""
    work = folder / "interrupted-import"
    work.mkdir()
    volume = project + "_classroom"
    args = (*stage[len(CLI):], "--project", project, "--work", work, "--same-as", planner)
    confirm = (project + "\n").encode()
    try:
        result = run(sys.executable, "-B", "-c", script, ROOT / "classroom", *args, data=confirm, success=False)
        assert b"Incomplete certificate import" in result and b"readable planner" in result
        assert b"Do not start" in result and b"Staged only" not in result
        assert (work / "planner/plan.json").read_bytes() == planner.read_bytes()
        assert files(volume) == lesson and not files(volume + "_tls")
        retry = folder / "empty-retry"
        retry.mkdir()
        run(*CLI, *args, "--work", retry, data=confirm, success=False)
        assert not list(retry.iterdir()) and files(volume) == lesson
    finally:
        for name in (volume, volume + "_tls"):
            subprocess.run(["podman", "volume", "rm", name], capture_output=True)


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
    documents = folder / "separate-files"
    documents.mkdir()
    fixture(folder / "private", office_files=documents)
    planner = folder / "private/plan.json"
    root = folder / "root.crt"
    root.write_bytes(run("openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
                         "-keyout", os.devnull, "-nodes", "-subj", "/CN=Test",
                         "-addext", "basicConstraints=critical,CA:TRUE"))
    db = folder / "test.sqlite3"
    connection = sqlite3.connect(db)
    with connection:
        # Synthetic tables exercise the backup transport. The HTTPS trial uses Kolibri.
        connection.execute("CREATE TABLE enrolment (learner TEXT, class TEXT)")
        connection.execute("INSERT INTO enrolment VALUES ('Sample Learner', 'Family')")
        connection.execute("CREATE TABLE report (learner TEXT, lesson TEXT, complete INTEGER, book TEXT, quiz TEXT, score INTEGER)")
        connection.execute("INSERT INTO report VALUES (?, ?, ?, ?, ?, ?)",
                           ("Sample Learner", "The Good Samaritan", 1, "Zenande’s helping hands",
                            "Who is my neighbor?", 50))
    connection.close()

    def check_report(path):
        with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as conn:
            found = conn.execute("SELECT learner, class, lesson, complete, book, quiz, score "
                                 "FROM report JOIN enrolment USING (learner)").fetchall()
            assert found == [("Sample Learner", "Family", "The Good Samaritan", 1,
                              "Zenande’s helping hands", "Who is my neighbor?", 50)]
        conn.close()

    check_report(db)
    lesson = {"db.sqlite3": db.read_bytes(), ".node_id": b"fictional"}
    ca = {".https-required": b"", "caddy/pki/authorities/local/root.crt": root.read_bytes(),
          "caddy/pki/authorities/local/root.key": b"fictional test placeholder"}
    receipt = folder / "independent"
    save = (*CLI, "save", copies, key, "--project", project, "--required-gib", "1", "--plan", planner)
    stage = (*CLI, "stage", copies, "--project", new, "--work", work, "--required-gib", "1",
             "--root", root, "--receipt", receipt)
    verify = (*CLI, "verify", copies, "--work", work, "--required-gib", "1", "--root", root, "--receipt", receipt)

    def check_copies(*extra, success=False, data=b"CHECK\n"):
        result = subprocess.run([*verify, *extra], input=data, capture_output=True)
        assert (result.returncode == 0) == success
        assert (b"Three copies opened" in result.stdout) == success
        for marker in (b"Alex", b"Sample Learner", b"Blue folder", b"private-marker", b"sample@example.invalid"):
            assert marker not in result.stdout + result.stderr
        return result.stdout

    confirm = (new + "\n").encode()
    try:
        for name, records, label in ((volume, lesson, b"classroom volume"), (volume + "_tls", ca, b"certificate volume")):
            result = run(*save, data=b"SAVE\n", success=False)
            assert label in result and b"revision " not in result and not list(copies.iterdir())
            run("podman", "volume", "create", name)
            run("podman", "volume", "import", name, "-", data=payload(records))
        cancelled = run(*save, data=b"\n", success=False)
        assert cancelled.index(b"cannot restore Office files") < cancelled.index(b"type SAVE")
        run(*save, "--required-gib", "99999999", data=b"SAVE\n", success=False)
        run(*save, "--mount", copies, data=b"SAVE\n", success=False)
        assert not list(copies.iterdir())
        private = folder / "receipts"
        private.mkdir()
        occupied = private / "used"
        occupied.write_text("keep")
        link = private / "link"
        link.symlink_to(private / "missing")
        shared = folder / "shared"
        shared.mkdir()
        shared.chmod(0o755)
        locations = (*CLI, "check", "--backup-dir", copies, "--write-receipt")
        assert b"Receipt name available" in run(*locations, private / "new")
        mount = next(p for p in copies.parents if p.is_mount())
        expected = ("--mount", mount, "--receipt-mount", mount)
        # Only Git and GnuPG are available for the read-only check. No Podman service is needed.
        (folder / "gpg").symlink_to(shutil.which("gpg"))
        preview = subprocess.run([*locations, private / "new", *expected, "--required-gib", "1"],
                                 env=dict(os.environ, PATH=str(folder)), check=True, capture_output=True)
        assert b"Receipt name available" in preview.stdout
        # Reject unavailable destinations before inviting a parent to stop the classroom.
        for output, message in ((copies, b"Backup folder needs"), (private, b"Receipt folder needs")):
            for mode in (0o500, 0o600, 0o300):
                output.chmod(mode)
                try:
                    result = run(*locations, private / "new", success=False)
                    assert message in result and b"Receipt name available" not in result
                    result = run(*save, "--write-receipt", private / "new", data=b"SAVE\n", success=False)
                    assert message in result and b"type SAVE" not in result
                finally:
                    output.chmod(0o700)
                assert not list(copies.iterdir()) and not (private / "new").exists()
        for option, value, message in (
                ("--mount", copies, b"Backup drive unconfirmed"),
                ("--receipt-mount", private, b"Receipt drive unconfirmed"),
                ("--mount", "/proc", b"Backup drive unconfirmed"),
                ("--receipt-mount", "/proc", b"Receipt drive unconfirmed"),
                ("--required-gib", "99999999", b"Check backup space"),
                ("--required-gib", "0", b"Check backup space")):
            assert message in run(*locations, private / "new", option, value, success=False)
        run(*CLI, "check", "--receipt-mount", mount, success=False)
        run(*save, "--receipt-mount", mount, data=b"SAVE\n", success=False)
        result = run(*save, "--write-receipt", private / "new", "--receipt-mount", private,
                     data=b"SAVE\n", success=False)
        assert b"Receipt drive unconfirmed" in result and not list(copies.iterdir())
        assert not (private / "new").exists()
        for invalid in (occupied, link, shared / "file", copies / "file", outer / "file", folder / "missing/file"):
            run(*locations, invalid, success=False)
            result = run(*save, "--write-receipt", invalid, data=b"SAVE\n", success=False)
            assert b"No copies made" in result and not list(copies.iterdir())
        assert occupied.read_text() == "keep" and link.is_symlink() and not link.exists()
        interrupted_receipts(folder, project, key, planner)
        automatic = private / "new"
        separate = folder / "second-set"
        separate.mkdir()
        result = subprocess.run([*CLI, "save", separate, key, "--project", project, "--plan", planner,
                                 "--required-gib", "1", "--write-receipt", automatic.relative_to(folder), *expected],
                                cwd=folder, input=b"SAVE\n", capture_output=True, check=True).stdout
        assert b"Private receipt saved" in result and b"revision " not in result and b".gpg" not in result
        assert b"Office attempts" in result
        assert automatic.stat().st_mode & 0o777 == 0o600
        assert len(automatic.read_text().splitlines()) == 4 and len(list(separate.iterdir())) == 3
        # Check encrypted files as the sender, without a secret key or household services.
        with socket.socket() as unused:
            unused.bind(("127.0.0.1", 0))
            report = subprocess.check_output(
                [sys.executable, "-B", ROOT / "classroom/family_status.py", "--backups", separate,
                 "--receipt", automatic, "--planner-port", str(unused.getsockname()[1])],
                env=dict(os.environ, HOME=str(folder), XDG_STATE_HOME=str(folder / "state")))
        assert report.count(b" matches ") == 3 and b"recovery key and contents unchecked" in report
        assert b".gpg" not in report and commit not in report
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
        receipt.write_text("\n".join(["revision " + "0" * 40, *lines[1:]]))
        run(*stage, data=confirm, success=False)
        check_copies()
        receipt.write_text("\n".join(lines))
        use_keyring(folder, "unrelated")
        run(*stage, data=confirm, success=False)
        check_copies()
        use_keyring(folder, "custodian")
        # Keep existing backup sets readable even when the drive is write-protected.
        separate.chmod(0o500)
        try:
            result = run(*CLI, "verify", separate, "--required-gib", "1", "--work", work,
                         "--root", root, "--receipt", automatic, "--same-as", planner, data=b"CHECK\n")
        finally:
            separate.chmod(0o700)
        assert b"Three copies opened" in result and not list(work.iterdir())
        check_copies(data=b"\n")
        check_copies("--required-gib", "99999999")
        check_copies("--mount", copies)
        check_copies("--root", bad / "link")
        for mode in (0o500, 0o600, 0o300):
            work.chmod(mode)
            try:
                for result in (check_copies(), run(*stage, data=confirm, success=False)):
                    assert b"Workspace needs" in result and b"Type " not in result
                    assert b"Checking the classroom receipt" not in result
            finally:
                work.chmod(0o700)
            assert not list(work.iterdir())
        work.chmod(0o755)
        check_copies()
        work.chmod(0o700)
        run(*stage, data=b"\n", success=False)
        (work / "existing").write_text("keep")
        run(*stage, data=confirm, success=False)
        check_copies()
        assert (work / "existing").read_text() == "keep"
        (work / "existing").unlink()
        tls.unlink()
        check_copies()
        run(*stage, data=confirm, success=False)
        tls.write_bytes(initial[tls][:-5])
        run(*stage, data=confirm, success=False)
        check_copies()
        tls.write_bytes(initial[tls])
        changed = bad / "different"
        changed.write_bytes(planner.read_bytes() + b" ")
        assert b"differs" in check_copies("--same-as", changed)
        earlier = planner.with_name("earlier.json")
        assert b"differs" in check_copies("--same-as", earlier)
        # An earlier verify cannot authorise staging a different snapshot later.
        assert b"matched" in check_copies("--same-as", planner, success=True)
        failed = run(*stage, "--same-as", earlier, data=confirm, success=False)
        assert b"differs" in failed and b"Importing" not in failed and b"Alex" not in failed
        for problem in ("permissions", "missing", "link"):
            check_copies("--same-as", bad / problem)
            run(*stage, "--same-as", bad / problem, data=confirm, success=False)
        assert b"latest work still need checking" in check_copies(success=True)
        assert initial == {path: path.read_bytes() for path in copies.iterdir()}
        assert not list(work.iterdir())
        run("podman", "volume", "exists", target, success=False)
        run("podman", "volume", "exists", target + "_tls", success=False)
        interrupted_staging(stage, project + "partial", folder, planner, lesson)
        staged = subprocess.run([*stage, "--same-as", planner.relative_to(folder)], cwd=folder,
                                input=confirm, capture_output=True, check=True).stdout
        assert b"Staged only" in staged and b"matched the selected private file" in staged
        assert (work / "planner/plan.json").read_bytes() == planner.read_bytes()
        assert not (work / "planner/original-week.txt").exists()
        original = folder / "separate-week.txt"
        shutil.copyfile(planner.with_name("original-week.txt"), original)
        assert not list(work.rglob("*.docx"))
        recovered = shutil.copytree(documents, folder / "reopened-files")
        compare_planner(work / "planner/plan.json", original, office_files=recovered)
        second = folder / "retry"
        second.mkdir()
        run(*stage, "--work", second, data=confirm, success=False)
        assert not list(second.iterdir())
        assert files(volume) == files(target) == lesson
        assert files(volume + "_tls") == files(target + "_tls") == ca
        after = folder / "restored.sqlite3"
        after.write_bytes(files(target)["db.sqlite3"])
        check_report(after)
        assert db.read_bytes() == lesson["db.sqlite3"]
        assert initial == {path: path.read_bytes() for path in copies.iterdir()}
    finally:
        for name in (volume, volume + "_tls", target, target + "_tls"):
            subprocess.run(["podman", "volume", "rm", name], capture_output=True)


if __name__ == "__main__":
    comparison_checks()
    with tempfile.TemporaryDirectory() as directory:
        try:
            check(Path(directory))
        finally:
            for home in ("custodian", "sender", "unrelated"):
                subprocess.run(["gpgconf", "--homedir", str(Path(directory) / home), "--kill", "gpg-agent"])
    print("Three encrypted copies, guarded restore, fictional records and interruption checks passed")
