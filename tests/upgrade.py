"""Crash a planner writer on disposable files. No services, live homes or devices."""
import argparse
from copy import deepcopy
import errno
import json
import multiprocessing
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / "parent"
sys.path.insert(0, str(PARENT))
MAC = "02:00:00:00:00:01"


def fixture(folder):
    from storage import save

    folder.mkdir(mode=0o700)
    router = folder / "router"
    router.mkdir(mode=0o700)
    device = dict(mac=MAC, name="Fictional tablet")
    first = dict(ref="MM1-2-5", date="2028-02-01", kind="Paper", status="Reviewed", score=0,
                 feedback="Retry", note="Fictional workbook", next="Use markers", role="Parent", followup="")
    goal = dict(task="Check rainfall", target="2028-02-05", stage="Practising",
                records=[first, dict(first, ref="Second attempt", status="Unreturned", score=None)])
    person = dict(name="Fictional learner", devices=[device], lists=["Games"], goals=[goal],
                  pauses=[dict(days="daily", start="20:00", end="07:00")])
    other = dict(name="Second tablet", mac="02:00:00:00:00:02")
    second = dict(name="Other learner", devices=[other], lists=[], pauses=[],
                  goals=[dict(goal, task="Measure a stream", records=[dict(first, score=84)])])
    task = dict(name=person["name"], task="Rain gauge", material="paper", day=0, mode="Together",
                optional=False, done=True, minutes=20)
    plan = dict(people=[person, second], lists=[dict(name="Games", kind="block", sites=["games.example"])],
                week=dict(start="2028-01-31", days=[0], review=0, tasks=[task]))
    save(folder / "plan.json", plan)
    approval = dict(device=dict(device, ip="192.0.2.1", profile=person["name"]), enabled=True,
                    paired=True, tag="0123456789ab", checked=0)
    save(folder / "schedule.json", dict(approval, state="released", pauses=[], zone="Etc/UTC",
                                        allow_until=0, pause_until=0))
    save(folder / "filters.json", dict(approval, state="active", rules=dict(block=["other.example"], allow=[])))
    # A separate, disabled approval must stay disabled for the other learner.
    save(folder / "schedule-112233445566.json",
         dict(device=dict(other, ip="192.0.2.2", profile=second["name"]), enabled=False,
              paired=False, tag="112233445566", checked=0, state="disabled", pauses=[],
              zone="Etc/UTC", allow_until=0, pause_until=0))
    (router / "weekly-112233445566_ed25519").write_bytes(b"Fictional separate key marker")
    # A combined control has two names for the same owner-only key. No usable credentials.
    key = router / "weekly_ed25519"
    key.write_bytes(b"Fictional shared key marker")
    os.link(key, router / "sites_ed25519")
    (router / "known_hosts").write_bytes(b"Fictional host pin marker")
    return plan


def snapshot(folder):
    router = folder / "router"
    assert (router / "weekly_ed25519").samefile(router / "sites_ed25519")
    files = {}
    for path in folder.rglob("*"):
        assert not path.is_symlink()
        assert path.stat().st_mode & 0o077 == 0
        if path.is_file():
            files[path.relative_to(folder)] = (path.stat().st_mode, path.read_bytes())
    return files


def restore(source, dest):
    # A fresh destination each time. Preserve the link between the two key names,
    # never a hard link between a backup and an active copy.
    assert not dest.exists()
    subprocess.run(["cp", "-a", source, dest], check=True)
    assert snapshot(source) == snapshot(dest)
    assert not (source / "router/weekly_ed25519").samefile(dest / "router/weekly_ed25519")


def write_period(folder, candidate, stop):
    """Run in a child so an abrupt exit cannot run the storage cleanup block."""
    from pairings import Pairings
    from plans import validate
    from storage import save

    plan = validate(candidate)
    Pairings(folder, None).guard_edit(plan)
    path = folder / "plan.json"
    replace = os.replace

    def interrupt(source, target):
        assert target == path
        if stop == "before":
            os._exit(71)
        replace(source, target)
        os._exit(72)

    if stop == "disk":
        with patch("storage.os.fsync", side_effect=OSError(errno.ENOSPC, "Full")):
            try:
                save(path, plan)
            except OSError as error:
                assert error.errno == errno.ENOSPC
                return
        raise AssertionError("Expected a failed save")
    with patch("storage.os.replace", interrupt):
        save(path, plan)


def inspect_copy(path, *args, expected=0):
    result = subprocess.run([sys.executable, "-B", PARENT / "upgrade.py", *args, path],
                            capture_output=True, timeout=10)
    assert result.returncode == expected, (result.returncode, expected)
    for private in (b"Fictional", b"MM1-2-5", b"games.example", os.fsencode(path)):
        assert private not in result.stdout + result.stderr
    assert bool(result.stderr) == bool(expected)


def previous_reader(prior, path, *, rejected=False):
    if prior is None:
        return
    script = """
import json, sys
from pathlib import Path
from plans import validate
data = json.loads(Path(sys.argv[1]).read_text())
try:
    validate(data)
except ValueError:
    sys.exit(3)
"""
    result = subprocess.run([sys.executable, "-B", "-c", script, path], cwd=prior / "parent",
                            capture_output=True, timeout=10)
    assert result.returncode == (3 if rejected else 0), "Previous reader compatibility changed"


def rehearse(work, prior):
    frozen = work / "frozen"
    before = fixture(frozen)
    baseline = snapshot(frozen)
    original = frozen / "plan.json"
    inspect_copy(original, "--previous")
    previous_reader(prior, original)
    office = work / "office.json"
    for linked in (False, True):
        draft = deepcopy(before)
        record = draft["people"][0]["goals"][0]["records"][0]
        record["kind"] = "Office file"
        if linked:
            record["office"] = {"format": "xlsx", "sha256": "1" * 64}
        office.write_text(json.dumps(draft))
        inspect_copy(office)
        inspect_copy(office, "--previous", expected=3)
        previous_reader(prior, office, rejected=True)
    preference = work / "paperwork.json"
    for profile in (False, True):
        draft = deepcopy(before)
        target = draft["people"][0] if profile else draft
        target["paperwork"] = "sg-primary" if profile else "au-qld"
        preference.write_text(json.dumps(draft))
        inspect_copy(preference)
        inspect_copy(preference, "--previous", expected=3)
        previous_reader(prior, preference, rejected=True)
        for invalid in (None, "", True, {}, [], "private school name", "au-invalid"):
            target["paperwork"] = invalid
            preference.write_text(json.dumps(draft))
            inspect_copy(preference, expected=1)
    linked = deepcopy(before)
    linked["people"][0]["evidenceId"] = "ab" * 12
    transfer = work / "linked.json"
    transfer.write_text(json.dumps(linked))
    inspect_copy(transfer)
    inspect_copy(transfer, "--previous", expected=3)
    previous_reader(prior, transfer, rejected=True)
    assert snapshot(frozen) == baseline
    collection = json.loads((ROOT / "portal/sample-collection.json").read_text())
    with_units = work / "library.json"
    with_units.write_text(json.dumps(dict(before, providers=collection["units"])))
    inspect_copy(with_units)
    inspect_copy(with_units, "--previous", expected=3)
    previous_reader(prior, with_units, rejected=True)
    # A standalone schema 1 sample still works in the earlier reader.
    single = json.loads((ROOT / "portal/sample-provider.json").read_text())
    with_units.write_text(json.dumps(dict(before, providers=[single])))
    inspect_copy(with_units, "--previous")
    previous_reader(prior, with_units)
    candidate = deepcopy(before)
    profile = candidate["people"][0]
    profile.update(period="2029-02-01", history=[dict(period="2028-01-01", goals=profile["goals"])], goals=[])

    for stop, code in (("disk", 0), ("before", 71), ("after", 72)):
        folder = work / stop
        restore(frozen, folder)
        child = multiprocessing.get_context("fork").Process(target=write_period, args=(folder, candidate, stop))
        child.start()
        child.join(timeout=10)
        if child.is_alive():
            child.kill()
            child.join()
        assert child.exitcode == code, (stop, child.exitcode)
        saved = snapshot(folder)
        path = folder / "plan.json"
        for filename in baseline.keys() - {Path("plan.json")}:
            assert saved[filename] == baseline[filename], filename
        if stop == "before":
            # Only plan.json is authoritative, even if a complete temp file remains.
            assert len(saved.keys() - baseline.keys()) == 1
        else:
            assert saved.keys() == baseline.keys()
        if stop != "after":
            inspect_copy(path, "--previous", "--same-as", original)
            previous_reader(prior, path)
            assert snapshot(folder) == saved
            continue
        assert json.loads(path.read_text()) == candidate
        inspect_copy(path)
        inspect_copy(path, "--previous", expected=3)
        inspect_copy(path, "--same-as", original, expected=4)
        previous_reader(prior, path, rejected=True)
        # Preserve committed work in quarantine. Start a prior reader only on a clean restore.
        rollback = work / "rollback"
        restore(frozen, rollback)
        inspect_copy(rollback / "plan.json", "--previous", "--same-as", original)
        previous_reader(prior, rollback / "plan.json")
        assert snapshot(rollback) == baseline
        assert snapshot(folder) == saved
    assert snapshot(frozen) == baseline


def check_host(work):
    """Compare clean fictional releases without running either server."""
    old, new = work / "Fictional-host", work / "Fictional-update"
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_CONFIG_NOSYSTEM"] = "1"

    def git(folder, *args):
        return subprocess.check_output(["git", *args], cwd=folder, env=env, stderr=subprocess.DEVNULL)

    def commit(folder):
        git(folder, "add", ".")
        # A detached maintenance job can remove its lock after we freeze the
        # fixture. Disable it only for setup commits, never for the reader.
        git(folder, "-c", "user.name=Test", "-c", "user.email=test@example.org",
            "-c", "maintenance.auto=false", "commit", "-qm", "Fixture")
        assert not (folder / ".git/objects/maintenance.lock").exists()
        return git(folder, "rev-parse", "HEAD").decode().strip()

    old.mkdir()
    git(old, "init", "-q")
    for name in ("parent/plans.py", "docs/evidence-review.html", "compose.https.yaml",
                 "Caddyfile", "classroom/certificate.py", "classroom/family_status.py"):
        (old / name).parent.mkdir(exist_ok=True)
        (old / name).write_text("private-marker")
    shutil.copyfile(ROOT / "compose.yaml", old / "compose.yaml")
    (old / ".gitignore").write_text(".env\n")
    installed = commit(old)
    shutil.copytree(old, new)
    script = new / "classroom/upgrade_check.py"
    shutil.copyfile(ROOT / "classroom/upgrade_check.py", script)
    (new / "parent/plans.py").write_text("changed")
    (new / "docs/state-review.html").write_text("private-marker")
    (new / "unrelated file").write_text("private-marker")
    target = commit(new)

    def run(message, *, current=old, revision=target, space="1", outage=(), success=False):
        def contents():
            return {p: (p.stat().st_mtime_ns, p.read_bytes()) for d in (old, new)
                    for p in d.rglob("*") if p.is_file()}
        frozen = contents()
        result = subprocess.run([sys.executable, "-B", script, "--current", current, "--current-id", installed,
                                 "--target-id", revision, "--storage", old, "--required-gib", space,
                                 *(["--outage-minutes", *outage] if outage else [])],
                                env=env, capture_output=True, text=True, timeout=15)
        assert result.returncode == (0 if success else 1), result.returncode
        log = result.stdout + result.stderr
        assert message in log and ("Pause here" in log) == success, log
        assert all(private not in log for private in ("Fictional", "private-marker", str(work)))
        after = contents()
        assert frozen == after, sorted(p.relative_to(work) for p in frozen.keys() | after.keys()
                                       if frozen.get(p) != after.get(p))
        return log

    log = run("Planner · changed", success=True)
    assert installed in log and target in log and "Offline evidence organiser · same tracked files" in log
    assert "Plans and portfolio forms · changed" in log
    assert "Classroom and HTTPS setup · changed" in log  # New upgrade helper only.
    assert "Status reader changed" not in log and "Recovery helper changed" not in log
    assert "each editable Office attempt separately" in log
    assert "Other tracked files · changed" in log
    assert "Image pins match" in log and "Outage time not checked" in log
    assert "plan.json" in log and ".lamp-family" in log and "original certificate" in log
    assert "owner confirms" in log and "matching data" in log
    timed = run("start rollback by minute 40", outage=("60", "25", "20"), success=True)
    assert "15 min spare" in timed and "Outage time not checked" not in timed
    run("0 min spare", outage=("45", "25", "20"), success=True)
    run("short by 1 min", outage=("44", "25", "20"))
    for invalid in (("0", "25", "20"), ("60", "-1", "20"), ("60", "25", "0")):
        run("positive whole minutes", outage=invalid)
    run("Below the requested", space="1000000000")
    old.chmod(0o500)
    try:
        if not os.access(old, os.W_OK):  # Root can write despite the mode.
            run("Classroom storage needs")
    finally:
        old.chmod(0o700)
    run("recorded revision", revision=installed)
    run("full 40-character", revision="main")
    run("root of a Git checkout", current=old / "parent")
    (old / ".env").write_text("private-marker")
    run("custom Compose")
    (old / ".env").unlink()
    (old / "private-marker").touch()
    run("clean, complete")
    (old / "private-marker").unlink()
    # A changed status reader and a newly available recovery helper matter
    # independently, even when the planner and images do not change again.
    (new / "classroom/family_status.py").write_text("changed")
    status = run("Status reader changed", revision=commit(new), success=True)
    assert "RC6 and earlier reject the whole checklist" in status and "'office'" in status
    assert "Recovery helper changed" not in status
    shutil.copyfile(old / "classroom/family_status.py", new / "classroom/family_status.py")
    (new / "classroom/family_restore.py").write_text("private-marker")
    restore = run("Recovery helper changed", revision=commit(new), success=True)
    assert "15-answer sheet" in restore and "Status reader changed" not in restore
    compose = new / "compose.yaml"
    source = compose.read_text()
    pin = source.split("@sha256:")[1][:64]
    compose.write_text(source.replace(pin, "f" * 64))
    changed = commit(new)
    run("Image pins changed", revision=changed, success=True)
    compose.write_text("    image: latest\n")
    run("clean, complete", revision=changed)
    run("pinned classroom", revision=commit(new))


def refuse_bad_copies(work):
    path = work / "Fictional-invalid.json"
    for raw in (b'{"people":', b'{"people":[],"people":[],"lists":[]}', b"null", b"\xff"):
        path.write_bytes(raw)
        inspect_copy(path, expected=1)
        assert path.read_bytes() == raw
    original = work / "frozen/plan.json"
    data = json.loads(original.read_text())
    data["people"][0]["history"] = []
    path.write_text(json.dumps(data))
    inspect_copy(path, expected=1)
    path.write_bytes(original.read_bytes())
    path.chmod(0o644)
    inspect_copy(path, expected=1)
    link = work / "symlink"
    link.symlink_to(original)
    inspect_copy(link, expected=1)
    inspect_copy(work / "missing", expected=1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prior-checkout", type=Path, help="also run a trusted prior plans.py on fictional data")
    args = parser.parse_args()
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as folder:
        os.environ["HOME"] = folder
        check_host(Path(folder))
        rehearse(Path(folder), args.prior_checkout)
        refuse_bad_copies(Path(folder))
    print("Host source checks, planner interrupted saves, compatibility and clean rollback passed")
