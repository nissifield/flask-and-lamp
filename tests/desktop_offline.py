"""Exercise the USB build and launch boundaries without installing packages."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from ubuntu_installer import kit, portable, ubuntu, URL
from portable_rights_test import image
import offline
import offline_build as builder


def embedded_kit(path, *, damaged=False):
    kit(path)
    with ZipFile(path) as archive:
        files = {name.removeprefix(portable.PREFIX): archive.read(name) for name in archive.namelist()}
    manifest = json.loads(files.pop("portable.json"))
    identity, data = image(damaged=damaged)
    for service, details in manifest["images"].items():
        files[portable.archive_name(service)] = data
        files["compose.yaml"] = files["compose.yaml"].replace(details["id"].encode(), identity.encode())
        details["id"] = identity
    manifest["files"] = {name: sha256(value).hexdigest() for name, value in files.items()}
    files["portable.json"] = json.dumps(manifest).encode()
    with ZipFile(path, "w") as archive:
        for name, value in files.items():
            archive.writestr(portable.PREFIX + name, value)


class USB(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.app = self.home / "installed"
        self.zip = self.app / "classroom.zip"
        self.release = self.app / "release.json"
        self.inventory = self.home / offline.INVENTORY
        for name in ("bootstrap.py", "portable.py", "bin/podman-compose", "podman_compose.py"):
            builder.write(self.app / name, "fixture", 0o755)
        embedded_kit(self.zip)
        self.config = ubuntu.metadata(self.zip, None)
        self.version = self.config["version"]
        self.release.write_text(json.dumps(self.config))
        for obj, name, value in ((offline, "ROOT", self.home), (offline, "APP", self.app / "bootstrap.py"),
                                 (portable, "architecture", lambda: "amd64")):
            change = patch.object(obj, name, value)
            change.start()
            self.addCleanup(change.stop)

    def approve(self):
        files = builder.check_application(self.app, self.version)
        self.inventory.write_text(json.dumps(files))

    def test_complete_application_must_also_be_configured(self):
        self.approve()
        with patch("subprocess.check_output", return_value=b"install ok installed") as query:
            self.assertTrue(offline.ready())
            query.return_value = b"install ok unpacked"
            self.assertFalse(offline.ready())

    def test_reject_online_delivery_before_signing_or_opening(self):
        self.approve()
        for route in (dict(upstream=True), dict(url=URL)):
            with self.subTest(route=route):
                self.release.write_text(json.dumps({**self.config, **route}))
                with self.assertRaisesRegex(ValueError, "without --url"):
                    builder.check_application(self.app, self.version)
                with patch("subprocess.check_output") as query:
                    self.assertFalse(offline.ready())
                    query.assert_not_called()

    def test_installer_never_replaces_existing_files(self):
        self.release.write_text(json.dumps({**self.config, "upstream": True}))
        with (patch("os.geteuid", return_value=0),
              patch.object(offline, "__file__", str(self.home / "offline.py")),
              patch("os.chdir") as chdir, patch("os.umask"), patch("subprocess.run") as run):
            self.assertEqual(offline.install(), 1)
            chdir.assert_not_called()
            run.assert_not_called()

    def test_missing_or_changed_files_block_open(self):
        self.approve()
        with patch("subprocess.check_output", return_value=b"install ok installed"):
            for name in json.loads(self.inventory.read_text()):
                with self.subTest(name=name):
                    path = self.app / name
                    original = path.read_bytes()
                    path.unlink()
                    self.assertFalse(offline.ready())
                    path.write_bytes(original + b"changed")
                    path.chmod(0o755)
                    self.assertFalse(offline.ready())
                    path.write_bytes(original)
            self.assertTrue(offline.ready())
            self.inventory.unlink()
            self.assertFalse(offline.ready())

    def test_missing_or_wrong_kit(self):
        self.zip.unlink()
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            self.approve()
        source = self.home / "full.zip"
        embedded_kit(source)
        portable.registry_kit(source, self.zip)
        with self.assertRaisesRegex(ValueError, "full classroom"):
            self.approve()

    def test_damaged_image_even_with_updated_zip_checksum(self):
        embedded_kit(self.zip, damaged=True)
        self.release.write_text(json.dumps(ubuntu.metadata(self.zip, None)))
        with self.assertRaisesRegex(ValueError, "changed image blob"):
            self.approve()

    def test_online_or_missing_runtime_never_reaches_signing(self):
        def unpack(work, script):
            shutil.copytree(self.app, work / "candidate" / builder.APP.parent.relative_to("/"))
            return self.version

        runtime = self.home / "empty-runtime"
        runtime.mkdir()
        with patch.object(builder, "dpkg", side_effect=unpack), patch.object(builder, "sign") as sign:
            for route, reason in ((dict(upstream=True), "without --url"), ({}, "runtime packages")):
                self.release.write_text(json.dumps({**self.config, **route}))
                with self.assertRaisesRegex(ValueError, reason):
                    builder.repository(self.home / reason, self.zip, runtime, "")
            sign.assert_not_called()


if __name__ == "__main__":
    unittest.main()
