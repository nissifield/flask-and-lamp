"""Exercise the kit without using real Podman storage or registry access."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classroom"))
import portable
import family_restore
import upgrade_check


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
                                          "classroom/wizard.html", "docs/parent-setup.md", "parent/plans.py",
                                          "docs/evidence-review.html", "classroom/certificate.py"}:
            path = self.source / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text("test")
        (self.source / "classroom/portable.py").write_bytes((portable.ROOT / "classroom/portable.py").read_bytes())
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
        # The trusted verifier runs in a separate, isolated Python process.
        # Build its sample for the actual runner, including on ARM64.
        self.arch = portable.architecture()
        environment = patch.dict(os.environ, CONTAINER_HOST="", CONTAINER_CONNECTION="")
        environment.start()
        self.addCleanup(environment.stop)
        self.receipt = StringIO()
        with self.host, self.store, redirect_stdout(self.receipt):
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
                                    RepoDigests=[ref], Architecture=self.arch, Os="linux")])
        if args[0] == "save":
            self.assertIn(args[-1], self.ids.values())
            Path(args[-2]).write_text(args[-1])
            return ""
        self.assertEqual(args[0], "load")
        self.assertIn(Path(args[-1]).read_text(), self.ids.values())
        return ""

    def test_online_keeps_pins_and_only_fetches_missing_images(self):
        dest = self.tmp / "online.zip"
        portable.registry_kit(self.output, dest)
        with zipfile.ZipFile(dest) as kit:
            kit.extractall(self.tmp / "online")
        root = self.tmp / "online/Flask-and-Lamp"
        self.assertFalse((root / "portable-images").exists())
        manifest = portable.verify(root=root, quiet=True, kit=(dest, portable.checksum(dest)))
        self.assertEqual(manifest["format"], portable.REGISTRY_FORMAT)
        self.assertEqual(manifest["images"], json.loads(self.manifest.read_text())["images"])
        with self.store, patch("portable.subprocess.run") as run:
            run.return_value.returncode = 0
            portable.fetch_images(root)
            self.assertEqual(run.call_count, 2)
            run.reset_mock()
            run.return_value.returncode = 1
            portable.fetch_images(root, lambda _: None)
            pulls = [c.args[0] for c in run.call_args_list if "pull" in c.args[0]]
            self.assertEqual([cmd[-1] for cmd in pulls], [i["pin"] for i in manifest["images"].values()])
            self.assertTrue(all("--tls-verify=true" in c for c in pulls))
            run.return_value.returncode = 125
            with self.assertRaisesRegex(ValueError, "storage"):
                portable.fetch_images(root)
            run.return_value.returncode = 1
            with patch.object(portable, "image_id", return_value="0" * 64):
                with self.assertRaisesRegex(ValueError, "match"):
                    portable.fetch_images(root, lambda _: None)
        raw = root / "portable.json"
        manifest["format"] = portable.FORMAT
        raw.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "archives"):
            portable.verify(root=root)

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
        with self.assertRaisesRegex(ValueError, "Unexpected or damaged file"):
            portable.verify(kit=(self.output, portable.checksum(self.output)))
        self.assertTrue((self.installed / "Start Flask and Lamp.sh").is_file())
        compose = (self.installed / "compose.yaml").read_text()
        self.assertEqual(compose.count("pull_policy: never"), 2)
        self.assertNotIn("@sha256:", compose)

    def test_kit_space_includes_images_and_manifest(self):
        size = sum(item.stat().st_size for item in self.installed.rglob("*") if item.is_file())
        message = f"Extracted files · {size / 2**20:.1f} MiB ({size:,} bytes)"
        receipt = self.receipt.getvalue()
        self.assertIn(message, receipt)
        self.assertIn(f"({self.output.stat().st_size:,} bytes)", receipt)
        self.assertEqual(receipt.splitlines()[-1].split()[0], portable.checksum(self.output))
        report = StringIO()
        with redirect_stdout(report):
            portable.verify()
        self.assertIn(message, report.getvalue())
        self.assertIn("extra space", report.getvalue())

    def test_offline_helper_checks_a_separate_copy(self):
        # A trusted ZIP is the only project file on this offline computer.
        checksum = portable.checksum(self.output)
        with zipfile.ZipFile(self.output) as bundle:
            helper = bundle.extract(portable.PREFIX + "classroom/portable.py", self.tmp / "helper")
        command = [sys.executable, "-I", "-B", helper, "verify", "--folder", self.installed,
                   "--kit", self.output, checksum]
        result = subprocess.run(command, cwd=self.tmp, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Original ZIP checksum, manifest and all files match", result.stdout)
        (self.installed / "classroom/portable.py").write_text("raise SystemExit(0)")
        result = subprocess.run(command, cwd=self.tmp, text=True, capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Unexpected or damaged file", result.stderr)

    def test_match_complete_original_zip(self):
        checksum = portable.checksum(self.output)
        with self.store as store, redirect_stdout(StringIO()):
            portable.verify(kit=(self.output, checksum.upper()))
            with self.assertRaisesRegex(ValueError, "trusted SHA-256"):
                portable.load(kit=(self.output, "0" * 64))
            # A changed revision can still match all loose file hashes.
            manifest = json.loads(self.manifest.read_text())
            manifest["revision"] = "a" * 40
            self.manifest.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "manifest differs"):
                portable.load(kit=(self.output, checksum))
            store.assert_not_called()

    def test_archive_disagreement(self):
        for name in ("extra", "changed"):
            other = self.tmp / (name + ".zip")
            with zipfile.ZipFile(self.output) as source, zipfile.ZipFile(other, "w") as dest:
                for member in source.namelist():
                    data = source.read(member)
                    if name == "changed" and member.endswith("portal.tar"):
                        data += b"corrupt"
                    dest.writestr(member, data)
                if name == "extra":
                    dest.writestr("../extra", "test")
            with self.store as store, self.assertRaises(ValueError):
                portable.load(kit=(other, portable.checksum(other)))
            store.assert_not_called()
            self.assertFalse((self.tmp / "extra").exists())

    def test_duplicate_manifest_keys_and_swapped_images(self):
        raw = self.manifest.read_text()
        self.manifest.write_text('{"architecture":"arm64",' + raw[1:])
        self.reject()
        manifest = json.loads(raw)
        first, second = manifest["images"].values()
        first["id"], second["id"] = second["id"], first["id"]
        self.manifest.write_text(json.dumps(manifest))
        self.reject()

    def test_missing_both_kit_markers(self):
        self.manifest.unlink()
        (self.installed / "portable-images").rename(self.tmp / "removed")
        self.assertTrue(portable.present(self.installed))
        self.reject()

    def test_compare_two_verified_kits_without_git_or_podman(self):
        # A separately reviewed target revises the fictional planner.
        (self.source / "parent/plans.py").write_text("updated planner")
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                        "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false",
                        "commit", "-qam", "Update"], cwd=self.source, check=True)
        target = self.tmp / "second.zip"
        with self.host, self.store, redirect_stdout(StringIO()):
            portable.build(target)
        folder = self.tmp / "candidate"
        with zipfile.ZipFile(target) as bundle:
            bundle.extractall(folder)
        new = folder / "Flask-and-Lamp"
        current_id = json.loads(self.manifest.read_text())["revision"]
        target_id = json.loads((new / "portable.json").read_text())["revision"]
        args = ["--current", str(self.installed), "--current-id", current_id, "--target-id", target_id,
                "--storage", str(self.tmp), "--required-gib", "1", "--target-folder", str(new),
                "--current-kit", str(self.output), portable.checksum(self.output),
                "--target-kit", str(target), portable.checksum(target)]

        def compare(command, code):
            log = StringIO()
            files = {p: p.stat().st_mtime_ns for p in self.tmp.rglob("*")}
            with self.store as store, patch.object(upgrade_check, "git", side_effect=AssertionError), \
                    redirect_stdout(log), redirect_stderr(log):
                self.assertEqual(upgrade_check.main(command), code, log.getvalue())
            store.assert_not_called()
            self.assertEqual(files, {p: p.stat().st_mtime_ns for p in self.tmp.rglob("*")})
            self.assertNotIn(str(self.tmp), log.getvalue())
            return log.getvalue()

        message = compare(args, 0)
        self.assertIn("Planner · changed", message)
        self.assertIn("Container archives · same packaged files", message)
        self.assertIn("Pause here", message)
        self.assertIn("STOP. Target", compare(args[:-1] + ["0" * 64], 1))
        self.assertIn("recorded revision", compare([current_id if s == target_id else s for s in args], 1))
        (self.installed / "classroom/wizard.py").write_text("modified")
        self.assertIn("STOP. Current", compare(args, 1))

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
        self.assertEqual(manifest["architecture"], self.arch)
        other = "arm64" if self.arch == "amd64" else "amd64"
        with patch.object(portable, "architecture", return_value=other):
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
                portable.image_id("x@sha256:" + "0" * 64, self.arch)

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
