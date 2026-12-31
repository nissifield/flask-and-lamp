"""Check Fedora selection, RPM repair safeguards and signed-release link conventions."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "installer"))
import fedora
from ubuntu import bootstrap


class FedoraDesktop(unittest.TestCase):
    def test_platform(self):
        config = dict(platform="fedora-45", revision="a"*40, size=1, extracted=1, url=None,
                      upstream=True, image_bytes=200)
        with tempfile.TemporaryDirectory() as temp, patch.object(bootstrap, "BASE", Path(temp)/"local/opt/app"), \
                patch("os.getuid", return_value=1000), patch("platform.machine", return_value="x86_64"), \
                patch("platform.freedesktop_os_release") as system, patch("shutil.which") as firefox, \
                patch("shutil.disk_usage") as storage:
            storage.return_value.free = 30 * 2**30
            system.return_value = dict(ID="fedora", VERSION_ID="45")
            self.assertIn("Fedora Linux 45", bootstrap.preflight(config))
            with self.assertRaisesRegex(ValueError, "Ubuntu Desktop"):
                bootstrap.preflight({k:v for k,v in config.items() if k != "platform"})
            with patch("platform.machine", return_value="aarch64"), self.assertRaisesRegex(ValueError, "x86-64"):
                bootstrap.preflight(config)
            firefox.return_value = None
            with self.assertRaisesRegex(ValueError, "Firefox"):
                bootstrap.preflight(config)
            for distro, version in [("ubuntu", "24.04"), ("fedora", "44"), ("fedora", "46")]:
                system.return_value = dict(ID=distro, VERSION_ID=version)
                with self.assertRaisesRegex(ValueError, "Fedora Linux 45"):
                    bootstrap.preflight(config)

    def test_preinstall(self):
        spec = fedora.spec("a"*40, hashlib.sha256(b"original").hexdigest())
        self.assertIn("system-release(45)", spec)
        self.assertIn("ExclusiveArch: x86_64", spec)
        self.assertNotIn("%post", spec)
        body = spec.split("\n%pre\n")[1].split("\n%files")[0].replace("%%", "%")
        with tempfile.TemporaryDirectory() as temp:
            app = Path(temp)/"app"
            script = body.replace("app=/usr/lib/" + fedora.PACKAGE, 'app="$PWD/app"')
            def allow(count):
                return subprocess.run(["sh","-c",script,"script",str(count)],cwd=temp,
                                      capture_output=True).returncode == 0
            self.assertTrue(allow(1))
            self.assertFalse(allow(2))
            app.mkdir()
            self.assertFalse(allow(1))
            release = app/"release.json"
            release.write_text("original")
            self.assertTrue(allow(2))
            release.write_text("different")
            self.assertFalse(allow(2))
            release.rename(app/"copy")
            release.symlink_to("copy")
            self.assertFalse(allow(1))


if __name__ == "__main__":
    unittest.main()
