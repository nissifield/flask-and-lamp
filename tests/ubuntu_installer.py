"""Desktop bootstrap tests using disposable, fictional files without any host package installs."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
from threading import Event
import time
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "installer"))
import ubuntu
from ubuntu import bootstrap, portable

REV = "7" * 40
URL = "https://example.invalid/classroom.zip"


def kit(path, extra=None):
    data = {name: (ROOT / name).read_bytes() for name in portable.REQUIRED}
    for name in ("installer/ubuntu.py", "installer/bootstrap.py", "portal/lamp.svg"):
        data[name] = (ROOT / name).read_bytes()
    data["classroom/desktop.py"] = b"print('Desktop fixture launched')\n"
    images = {}
    compose = "services:\n"
    for service, repo in portable.REPOS.items():
        images[service] = {"pin": repo + "@sha256:" + "8" * 64, "id": "a" * 64}
        data[portable.archive_name(service)] = b"not a real image"
        compose += f'  {service}:\n    image: "{"a" * 64}"\n    pull_policy: never\n'
    data["compose.yaml"] = compose.encode()
    data.update(extra or {})
    files = {k: hashlib.sha256(v).hexdigest() for k, v in data.items()}
    manifest = dict(format=portable.FORMAT, revision=REV, architecture="amd64", files=files, images=images)
    data["portable.json"] = json.dumps(manifest).encode()
    with zipfile.ZipFile(path, "w") as z:
        for name, raw in data.items():
            z.writestr(portable.PREFIX + name, raw)


class DesktopPackage(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.base = self.home / ".local/opt/flask-and-lamp"
        self.zip = self.home / "classroom.zip"
        kit(self.zip)
        self.config = ubuntu.metadata(self.zip, None, "0.9.1~rc1-1")
        self.stop = Event()
        self.messages = []
        for obj, name, value in ((bootstrap, "APP", self.home), (portable, "architecture", lambda: "amd64")):
            p = patch.object(obj, name, value)
            p.start()
            self.addCleanup(p.stop)

    def install(self):
        return bootstrap.install(self.config, self.messages.append, self.stop, self.base)

    def test_local_install_reboot_and_retention(self):
        root = self.install()
        self.assertEqual(root, self.base / REV / "Flask-and-Lamp")
        self.zip.unlink()
        self.assertEqual(self.install(), root)
        original = (root / "classroom/desktop.py").read_bytes()
        self.assertIn(b"Desktop fixture", original)
        (root / "classroom/desktop.py").write_text("changed")
        with self.assertRaises(ValueError):
            self.install()
        self.assertEqual((root / "classroom/desktop.py").read_text(), "changed")

    def test_existing_version_and_extra_process(self):
        with bootstrap.install_lock(self.base), self.assertRaisesRegex(ValueError, "Another installation"):
            self.install()
        previous = self.base / ("b" * 40)
        previous.mkdir()
        with self.assertRaisesRegex(ValueError, "earlier version"):
            self.install()
        self.assertTrue(previous.is_dir())

    def test_bad_kit_does_not_publish(self):
        self.zip.write_bytes(self.zip.read_bytes()[:-1])
        with self.assertRaisesRegex(ValueError, "incomplete or changed"):
            self.install()
        self.assertEqual(list(self.base.iterdir()), [])

    def test_downloader_rejects_https_downgrade(self):
        with self.assertRaisesRegex(ValueError, "secure release"):
            bootstrap.SecureRedirect().redirect_request(None, None, 302, "", {}, "http://example.invalid")

    def test_only_permanent_https_links(self):
        for url in ("file:///file.zip", "https://user:test@example.org/file.zip", "http://example.org/k.zip",
                    "https://example.org/x.zip?token=abc"):
            with self.assertRaises(ValueError):
                ubuntu.metadata(self.zip, url, "1.0")

    def test_registry_install_and_retry(self):
        source = self.home / "source.zip"
        portable.registry_kit(self.zip, source)
        source.replace(self.zip)
        self.config = ubuntu.metadata(self.zip, None, "1", image_bytes=1000)
        with patch.object(portable, "fetch_images") as fetch:
            fetch.side_effect = [ValueError("offline"), None, None]
            with self.assertRaisesRegex(ValueError, "offline"):
                self.install()
            self.zip.unlink()
            root = self.install()
            self.assertEqual(self.install(), root)
            self.assertFalse((root / "portable-images").exists())
            self.assertEqual(fetch.call_count, 3)

    def test_cancel_active_pull_reaps_process_and_allows_retry(self):
        source = self.home / "source.zip"
        portable.registry_kit(self.zip, source)
        source.replace(self.zip)
        self.config = ubuntu.metadata(self.zip, None, "1", image_bytes=1000)
        marker = self.home / "pull-started"
        # A real process that ignores normal termination exercises the fallback.
        # It also exits on its own if cancellation regresses.
        slow = ("import pathlib,signal,sys,time; signal.signal(signal.SIGTERM,signal.SIG_IGN); "
                "pathlib.Path(sys.argv[1]).touch(); time.sleep(8)")
        children = []
        spawn = subprocess.Popen

        def pull(command, **options):
            self.assertIn("pull", command)
            self.assertTrue(options["start_new_session"])
            child = spawn([sys.executable, "-I", "-c", slow if not children else "pass", str(marker)], **options)
            children.append(child)
            return child

        with patch.object(portable, "local_store"), patch.object(portable, "image_id", return_value="a" * 64), \
                patch("subprocess.run", return_value=subprocess.CompletedProcess([], 1)), \
                patch("subprocess.Popen", side_effect=pull), ThreadPoolExecutor(max_workers=1) as pool:
            pending = pool.submit(self.install)
            deadline = time.monotonic() + 5
            while not marker.exists() and not pending.done() and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertTrue(marker.exists())
            self.stop.set()
            with self.assertRaisesRegex(ValueError, "cancelled"):
                pending.result(timeout=3)
            self.assertEqual(len(children), 1)
            self.assertEqual(children[0].returncode, -signal.SIGKILL)
            with self.assertRaises(ChildProcessError):
                os.waitpid(children[0].pid, os.WNOHANG)
            self.stop.clear()
            self.zip.unlink()
            self.assertTrue(self.install().is_dir())
            self.assertEqual([child.returncode for child in children[1:]], [0, 0])

    def test_online_reconnect_and_reopen_offline(self):
        self.config["url"] = URL
        with patch("urllib.request.build_opener") as opener:
            opener.return_value.open.side_effect = OSError
            with self.assertRaisesRegex(ValueError, "Download stopped"):
                self.install()
            opener.return_value.open.side_effect = [io.BytesIO(self.zip.read_bytes())]
            root = self.install()
            self.assertEqual(self.install(), root)
            self.assertEqual(opener.return_value.open.call_count, 2)
            self.assertTrue(any("100%" in msg for msg in self.messages))

    def test_bad_paths_and_links(self):
        kit(self.zip, {"../../escape": b"unexpected"})
        self.config = ubuntu.metadata(self.zip, None, "1")
        with self.assertRaisesRegex(ValueError, "Unexpected path"):
            self.install()
        self.assertFalse((self.base / "escape").exists())
        self.base.parent.joinpath("x").mkdir()
        (self.base / REV).symlink_to(self.base.parent / "x")
        with self.assertRaisesRegex(ValueError, "private application"):
            self.install()

    def test_cancel_and_retry(self):
        self.stop.set()
        with self.assertRaisesRegex(ValueError, "cancelled"):
            self.install()
        self.assertEqual(list(self.base.iterdir()), [])
        self.stop.clear()
        self.assertTrue(self.install().is_dir())

    def test_launcher_metadata(self):
        path = self.home / "flask-and-lamp.desktop"
        path.write_text(ubuntu.DESKTOP)
        if shutil.which("desktop-file-validate"):
            subprocess.run(["desktop-file-validate", path], check=True)
        self.assertIn("Terminal=false", ubuntu.DESKTOP)
        self.assertIn("/usr/bin/python3 -I -B /usr/lib/flask-and-lamp/bootstrap.py", ubuntu.DESKTOP)

    def test_preflight_limits(self):
        with patch.object(bootstrap, "BASE", self.base), \
                patch("platform.freedesktop_os_release", return_value=dict(ID="ubuntu", VERSION_ID="24.04")), \
                patch("platform.machine", return_value="x86_64"), patch("os.getuid", return_value=1000), \
                patch("shutil.which", return_value="/usr/bin/firefox"):
            with patch("shutil.disk_usage") as stat:
                stat.return_value.free = 1024
                with self.assertRaisesRegex(ValueError, "free"):
                    bootstrap.preflight(self.config)
                stat.return_value.free = 50 * 2**30
                self.assertIn("included", bootstrap.preflight(self.config))
            with patch("platform.machine", return_value="arm64"), self.assertRaisesRegex(ValueError, "x86-64"):
                bootstrap.preflight(self.config)

    def test_unreviewed_compose_rejected(self):
        with self.assertRaisesRegex(ValueError, "wheel"):
            ubuntu.stage(self.home / "app", self.zip, self.zip, self.config)


if __name__ == "__main__":
    unittest.main()
