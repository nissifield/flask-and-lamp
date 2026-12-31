"""Exercise platform and replacement checks without touching a package database."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "installer"))
import offline_build
import ubuntu


class Platform(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.home = Path(work.name)
        self.app = self.home / ubuntu.PACKAGE
        self.repo = self.home / (ubuntu.PACKAGE + "-offline") / "repo"
        self.checksum = hashlib.sha256(b"approved").hexdigest()
        self.guard = offline_build.preinstall({"release.json": self.checksum}, self.checksum)

    def run_guard(self, *, action="install", system="ubuntu", version="24.04", arch="x86_64", guard=None):
        # Test a generated script against fictional system files and directories.
        script = (guard or self.guard).replace("/usr/lib/" + ubuntu.PACKAGE, '"$PWD"/' + ubuntu.PACKAGE)
        script = script.replace(". /etc/os-release", f"ID={system}; VERSION_ID={version}")
        script = script.replace("$(uname -m)", arch)
        return subprocess.run(["sh", "-c", script, "preinst", action], cwd=self.home,
                              timeout=5, capture_output=True).returncode

    def test_platform_required_for_both_debs(self):
        for guard in (self.guard, ubuntu.preinstall(self.checksum)):
            self.assertEqual(self.run_guard(guard=guard), 0)
            for args in (dict(system="debian"), dict(version="22.04"), dict(arch="aarch64")):
                self.assertNotEqual(self.run_guard(guard=guard, **args), 0)
                self.assertEqual(self.run_guard(guard=guard, action="abort-upgrade", **args), 0)

    def test_wrapper_must_preserve_unfinished_installation_and_existing_app(self):
        self.repo.mkdir(parents=True)
        self.assertNotEqual(self.run_guard(), 0)
        index = self.repo / "Packages"
        index.write_bytes(b"other build")
        self.assertNotEqual(self.run_guard(action="upgrade"), 0)
        self.assertEqual(index.read_bytes(), b"other build")
        index.write_bytes(b"approved")
        self.assertEqual(self.run_guard(action="upgrade"), 0)
        self.app.mkdir()
        self.assertNotEqual(self.run_guard(), 0)
        metadata = self.app / "release.json"
        metadata.write_bytes(b"online or different")
        self.assertNotEqual(self.run_guard(), 0)
        metadata.write_bytes(b"approved")
        self.assertEqual(self.run_guard(), 0)
        index.unlink()
        index.symlink_to(metadata)
        self.assertNotEqual(self.run_guard(), 0)


if __name__ == "__main__":
    unittest.main()
