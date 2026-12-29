"""Exercise the kit without using real Podman storage or registry access."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classroom"))
import portable
import family_restore


class KitTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.source = self.tmp / "project"
        self.output = self.tmp / "kit.zip"
        self.installed = self.tmp / "Flask-and-Lamp"
        self.manifest = self.installed / "portable.json"
        self.ids = {repo: str(i) * 64 for i, repo in enumerate(portable.REPOS.values(), 1)}
        for name in portable.REQUIRED | {"Start Flask and Lamp.sh", "classroom/wizard.py",
                                          "classroom/wizard.html", "docs/parent-setup.md"}:
            path = self.source / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text("test")
        (self.source / "compose.yaml").write_text("services:\n" + "".join(
            f"  {service}:\n    image: {repo}@sha256:{'a' * 64}\n"
            for service, repo in portable.REPOS.items()))
        for args in (["init", "-q", "--object-format=sha1"], ["add", "."],
                     ["commit", "-qm", "Fictional project"]):
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                            "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false", *args],
                           cwd=self.source, check=True)
        for name in (".env", "accounts.json", "learner.jpg", "classroom/key.pem"):
            (self.source / name).write_text("private")
        self.host = patch.object(portable, "ROOT", self.source)
        self.store = patch.object(portable, "podman", side_effect=self.podman)
        for context in [patch.object(portable, "architecture", return_value="amd64"),
                        patch.dict(os.environ, CONTAINER_HOST="", CONTAINER_CONNECTION="")]:
            context.start()
            self.addCleanup(context.stop)
        with self.host, self.store, redirect_stdout(StringIO()):
            portable.build(self.output)
        with zipfile.ZipFile(self.output) as bundle:
            bundle.extractall(self.tmp)
        target = patch.object(portable, "ROOT", self.installed)
        target.start()
        self.addCleanup(target.stop)

    def podman(self, *args):
        if args[0] == "info":
            return "true"
        if args[:2] == ("image", "inspect"):
            ref = args[-1]
            return json.dumps([dict(Id=self.ids.get(ref.split("@")[0], ref),
                                    RepoDigests=[ref], Architecture="amd64", Os="linux")])
        if args[0] == "save":
            self.assertIn(args[-1], self.ids.values())
            Path(args[-2]).write_text(args[-1])
            return ""
        self.assertEqual(args[0], "load")
        self.assertIn(Path(args[-1]).read_text(), self.ids.values())
        return ""

    def test_clean_round_trip(self):
        cache = self.installed / "classroom/__pycache__"
        cache.mkdir()
        (cache / "wizard.cpython-310.pyc").write_bytes(b"")
        with self.store as store, redirect_stdout(StringIO()):
            portable.load()
            self.assertEqual([call.args[0] for call in store.call_args_list],
                             ["info", "load", "image", "load", "image"])
        for name in (".env", "accounts.json", "learner.jpg", "classroom/key.pem", ".git"):
            self.assertFalse((self.installed / name).exists())
        self.assertTrue((self.installed / "Start Flask and Lamp.sh").is_file())
        compose = (self.installed / "compose.yaml").read_text()
        self.assertEqual(compose.count("pull_policy: never"), 2)
        self.assertNotIn("@sha256:", compose)

    def test_recovery_identity_without_git(self):
        expected = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.source, text=True).strip()
        output = StringIO()
        with patch.object(family_restore.certificate, "ROOT", self.installed), redirect_stdout(output), \
                patch.object(family_restore.certificate, "run", side_effect=AssertionError("Unexpected Git call")):
            self.assertEqual(family_restore.revision(), expected)
            # Only save() may print the revision that starts the four-line receipt.
            self.assertEqual(output.getvalue(), "")
            (self.installed / ".git").touch()
            with self.assertRaises(ValueError):
                family_restore.revision()
            (self.installed / ".git").unlink()
            image = self.installed / "portable-images/portal.tar"
            image.write_bytes(b"damaged")
            with self.assertRaises(ValueError):
                family_restore.revision()
            self.manifest.unlink()
            with self.assertRaises(ValueError):
                family_restore.revision()

    def reject(self):
        with self.store as store:
            with self.assertRaises(ValueError):
                portable.load()
            store.assert_not_called()

    def test_reject_before_any_import(self):
        image = self.installed / "portable-images/portal.tar"
        image.write_text("corrupt")
        self.reject()
        image.unlink()
        self.reject()

    def test_extras_and_symlinks(self):
        extra = self.installed / ".env"
        extra.write_text("unexpected")
        self.reject()
        extra.unlink()
        script = self.installed / "classroom/start.py"
        script.unlink()
        script.symlink_to(self.source / "classroom/start.py")
        self.reject()

    def test_manifest(self):
        manifest = json.loads(self.manifest.read_text())
        with patch.object(portable, "architecture", return_value="arm64"):
            self.reject()
        manifest["images"]["portal"]["id"] = "0" * 64
        self.manifest.write_text(json.dumps(manifest))
        self.reject()

    def test_reject_remote_root_and_invalid_pin(self):
        with patch.dict(os.environ, CONTAINER_HOST="remote"):
            with self.assertRaises(ValueError):
                portable.local_store()
        with patch.object(portable, "podman", return_value="false"):
            with self.assertRaises(ValueError):
                portable.local_store()
        with patch.object(portable, "podman", return_value=self.podman("image", "inspect", "other")):
            with self.assertRaises(ValueError):
                portable.image_id("x@sha256:" + "0" * 64, "amd64")

    def test_after_import_wrong_image_is_an_error(self):
        with self.store, patch.object(portable, "image_id", return_value="0" * 64):
            with self.assertRaisesRegex(ValueError, "Wrong image"), redirect_stdout(StringIO()):
                portable.load()

    def test_dirty_source_rejected_before_accessing_images(self):
        (self.source / "compose.yaml").write_text("local override")
        with self.host, self.store as store:
            with self.assertRaises(subprocess.CalledProcessError):
                portable.build(self.tmp / "other.zip")
            store.assert_not_called()

    def test_preserve_existing_zip(self):
        with self.assertRaises(ValueError):
            portable.build(self.output)


if __name__ == "__main__":
    unittest.main()
