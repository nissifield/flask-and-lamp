"""Test non-overwrite and interrupted setup. The integration path needs the disposable pilot."""
import os
from pathlib import Path
import sys
import subprocess
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classroom"))
import install


def interrupted(*args, **kwargs):
    raise InterruptedError("Simulated loss of power")


def local(work):
    path = work / "accounts.json"
    with patch.object(install.os, "fsync", interrupted):
        try:
            install.save_accounts(path, {"fake": "test"})
        except InterruptedError:
            pass
        else:
            raise AssertionError("Expected interruption")
    assert not list(work.iterdir())
    install.save_accounts(path, {"fake": "test"})
    assert path.stat().st_mode & 0o777 == 0o600
    before = path.read_bytes()
    try:
        install.save_accounts(path, {"other": "value"})
    except FileExistsError:
        pass
    else:
        raise AssertionError("Replaced existing login file")
    assert path.read_bytes() == before


def pilot(work):
    assert os.environ["COMPOSE_PROJECT_NAME"].startswith("lamp-pilot-")
    assert work.resolve() == Path.cwd() and os.environ["PORTAL_IP"] == "127.0.0.9"
    target = work / "accounts.json"
    assert not target.exists()
    # Stop after the content import, before credentials or any users are created.
    with patch.object(install, "save_accounts", interrupted):
        try:
            install.install(work)
        except InterruptedError:
            pass
        else:
            raise AssertionError("Expected interruption")
    assert not target.exists()
    install.install(work)
    before = target.read_bytes()
    try:
        install.install(work)
    except (FileExistsError, subprocess.CalledProcessError):
        pass
    else:
        raise AssertionError("Second installation accepted")
    assert target.read_bytes() == before
    print("Interrupted classroom import, retry and duplicate setup refusal passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        local(Path(directory))
    if len(sys.argv) == 2:
        pilot(Path(sys.argv[1]))
    print("Private account file checks passed")
