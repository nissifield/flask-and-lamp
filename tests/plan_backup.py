"""Verify two teaching years with public-only backup and separate recovery keyrings."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from backup import keys, run, use_keyring
from upgrade import fixture

CLI = (sys.executable, Path(__file__).resolve().parents[1] / "parent/plan_backup.py")


def check(root):
    os.umask(0o077)
    os.environ["HOME"] = str(root)
    key = keys(root)
    directory = root / "private"
    plan = fixture(directory)
    original = directory / "plan.json"
    plan["week"]["windows"] = {"0": "Afternoon"}
    plan["week"]["tasks"][0].update(at="14:10", support="Model together", alternative="Sort markers")

    plan["paperwork"] = "au-vic"
    learner = plan["people"][0]
    learner["paperwork"] = "ph-school"
    fingerprint = hashlib.sha256(b"fictional Office attempt").hexdigest()
    learner["goals"][0]["records"][0].update(kind="Office file",
                                             office={"format": "docx", "sha256": fingerprint})
    first = dict(period="2027-08-15", goals=learner.pop("goals"))
    learner.update(period="2028-08-15", history=[first], goals=[
        dict(task="Repeat rainfall", target="2028-09-02", stage="Planned")])
    dest = root / "new"
    dest.mkdir()
    command = (*CLI, "backup", root, key, "--plan", original)
    for invalid in ([], [first, first], [dict(first, period="2029-01-01")],
                    [dict(first, period="2027-02-29")], [dict(first, goals=first["goals"] * 47)],
                    [dict(first, goals=[dict(first["goals"][0], records=[{}])])]):
        draft = deepcopy(plan)
        draft["people"][0]["history"] = invalid
        original.write_text(json.dumps(draft))
        run(*command, success=False)
    assert not list(root.glob("planner-*"))
    before = json.dumps(plan).encode()
    original.write_bytes(before)
    digest, name = run(*command).decode().split()
    archive = root / name
    assert archive.stat().st_mode & 0o777 == 0o600
    data = archive.read_bytes()
    assert b"Fictional workbook" not in data and b"Sort markers" not in data
    assert b"au-vic" not in data and b"ph-school" not in data
    assert fingerprint.encode() not in data
    assert hashlib.sha256(data).hexdigest() == digest
    verify = (*CLI, "verify", archive, digest)
    recover = (*CLI, "restore", archive, digest, dest)
    for home in ("sender", "unrelated"):
        use_keyring(root, home)
        run(*verify, success=False)
        run(*recover, success=False)
    use_keyring(root, "custodian")
    archive.write_bytes(data[:-1])
    run(*recover, success=False)
    run(*verify, success=False)
    archive.write_bytes(data)
    assert b"No planner was saved" in run(*verify)
    run(*verify, "--same-as", original)
    plan["week"]["windows"]["0"] = "Morning"
    original.write_text(json.dumps(plan))
    for action in (verify, recover):
        mismatch = subprocess.run([*action, "--same-as", original], capture_output=True)
        assert mismatch.returncode == 4 and b"Morning" not in mismatch.stderr and not mismatch.stdout
        run(*action, "--same-as", root / "missing", success=False)
    original.write_bytes(before)
    assert not list(dest.iterdir())
    run(*recover, "--same-as", original)
    recovered = dest / "plan.json"
    assert recovered.read_bytes() == before and recovered.stat().st_mode & 0o777 == 0o600
    run(*recover, success=False)
    assert original.read_bytes() == recovered.read_bytes() == before
    assert set(dest.iterdir()) == {recovered}
    # Recovery still works when the original was lost with the failed device.
    original.unlink()
    separate = root / "without-original"
    separate.mkdir(mode=0o700)
    run(*CLI, "restore", archive, digest, separate)
    assert (separate / "plan.json").read_bytes() == before
    previous = json.loads((separate / "plan.json").read_bytes())["people"][0]["history"][0]
    assert previous["goals"][0]["records"][0]["office"] == {"format": "docx", "sha256": fingerprint}
    assert set(separate.iterdir()) == {separate / "plan.json"}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        try:
            check(Path(folder))
        finally:
            for home in ("sender", "unrelated", "custodian"):
                subprocess.run(["gpgconf", "--homedir", str(Path(folder) / home), "--kill", "gpg-agent"])
    print("Encrypted planner backup and separate two-year recovery checks passed")
