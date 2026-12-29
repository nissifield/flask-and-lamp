"""Check new installation gates with fictional capacities, including simulated ARM64."""
from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classroom"))
import preflight


def exercise(home, arch, volume, ports, rootless, result, *targets, space=10 * 2**30, pages=2**19):
    def output(*args, **kwargs):
        return f"{rootless} {home}" if "info" in args[0] else "test-compose"

    log = StringIO()
    with (patch.dict(os.environ, {"HOME": home}, clear=True),
          patch("platform.machine", return_value=arch), patch("platform.system", return_value="Linux"),
          patch("shutil.disk_usage", return_value=SimpleNamespace(free=space)),
          patch("shutil.which", return_value="example"), patch("preflight.free", return_value=ports),
          patch("os.sysconf", side_effect=[pages, 4096]),
          patch("subprocess.check_output", side_effect=output),
          patch("subprocess.run", return_value=SimpleNamespace(returncode=volume)),
          redirect_stdout(log)):
        assert preflight.main(list(targets)) == result, log.getvalue()
    return log.getvalue()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as home:
        for arch in ("aarch64", "x86_64"):
            report = exercise(home, arch, 1, True, "true", 0, "--memory-mib", "2048", "--storage-gib", "10")
            assert "podman-compose 1.6.0" in report
        for space, result in ((2**30 - 1, 1), (2**30, 0), (2**30 + 1, 0)):
            report = exercise(home, "x86_64", 1, True, "true", result, space=space)
            assert "Optional collaboration stays off" in report
            assert ("Free classroom storage · Less than 1 GiB" in report) == bool(result)
        with (patch("platform.freedesktop_os_release", side_effect=OSError),
              patch("os.cpu_count", return_value=None)):
            report = exercise(home, "aarch64", 1, True, "true", 0)
            assert "Operating system · Linux" in report
            assert "Processor · aarch64 · Unknown logical processors" in report
        report = exercise(home, "x86_64", 1, True, "true", 0, pages=-1)
        assert "Installed memory · Unknown" in report
        report = exercise(home, "x86_64", 1, True, "true", 1, "--memory-mib", "512", pages=-1)
        assert "Cannot check memory" in report
        with patch("sys.version_info", (3, 9)):
            assert "Python 3.10" in exercise(home, "x86_64", 1, True, "true", 1)
        assert "Make room" in exercise(home, "x86_64", 1, True, "true", 1, space=1024)
        issues = exercise(home, "armv7l", 0, False, "false", 1,
                          "--memory-mib", "2049", "--storage-gib", "11")
        for error in ("ARM64", "8080", "8081", "rootless", "Existing", "memory is below", "storage is below"):
            assert error in issues, error
        path = Path(home) / ".local/share/flask-and-lamp/accounts.json"
        path.parent.mkdir(parents=True)
        path.symlink_to("missing")
        assert "account file" in exercise(home, "arm64", 1, True, "true", 1)
    print("Installation capacity, conflict and preservation checks passed")
