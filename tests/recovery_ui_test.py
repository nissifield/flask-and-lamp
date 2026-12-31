"""Desktop recovery with temporary homes, fictional records and disposable volume names."""
from contextlib import contextmanager
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "classroom"))
import recovery_ui_actions as actions
from recovery_example import fixture


def pod(*args, data=None):
    return subprocess.run(["podman", "--remote=false", *args], input=data,
                          check=True, capture_output=True, timeout=40).stdout


def volume(name, records):
    stream = BytesIO()
    with tarfile.open(fileobj=stream, mode="w") as archive:
        for path, value in records.items():
            file = tarfile.TarInfo(path)
            file.size = len(value)
            archive.addfile(file, BytesIO(value))
    pod("volume", "create", name)
    pod("volume", "import", name, "-", data=stream.getvalue())


class Recovery(unittest.TestCase):
    def setUp(self):
        self.mask = os.umask(0o077)
        self.addCleanup(os.umask, self.mask)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        env = patch.dict(os.environ, HOME=str(self.home))
        env.start()
        self.addCleanup(env.stop)

    def test_existing_hosts_and_shared_paths_blocked(self):
        with patch.object(actions.family, "state", return_value="running"), self.assertRaises(actions.Notice):
            actions.clean_target()
        path = self.home / "copies"
        path.mkdir()
        for marker in (".git", ".stfolder"):
            flag = self.home / marker
            flag.mkdir()
            with self.assertRaises(actions.Notice):
                actions.location(path)
            flag.rmdir()
        with self.assertRaises(actions.Notice):
            actions.save(self.home, path, 1, "", print)
        with self.assertRaises(actions.Notice):
            actions.make_key(path, "weak")
        self.assertFalse(list(path.iterdir()))

    @unittest.skipUnless(os.environ.get("DISPLAY"), "Run under Xvfb for graphical checks")
    def test_windows(self):
        from recovery_ui import Window, TITLES
        for mode in TITLES:
            window = Window(mode)
            try:
                window.show_all()
                self.assertFalse(window.first.get_filename())
                window.run(mode)
                self.assertIn("Choose each required", window.status.get_text())
                if mode in ("backup", "restore"):
                    self.assertFalse(window.earlier.get_active())
                    for release in ("RC9.2", "RC10", "RC10.1"):
                        self.assertIn(release, window.earlier.get_accessible().get_description())
                if mode == "restore":
                    window.earlier.set_active(True)
                    with (patch.object(window.first, "get_filename", return_value="one"),
                          patch.object(window.second, "get_filename", return_value="two"),
                          patch.object(window, "confirm", return_value=False)):
                        window.run(mode)
                    self.assertFalse(window.earlier.get_active())
                    self.assertIn("Cancelled", window.status.get_text())
                if mode == "backup":
                    self.assertFalse(window.phrase.get_visibility())
                    self.assertFalse(window.again.get_visibility())
            finally:
                window.destroy()

    @unittest.skipUnless(os.environ.get("DISPLAY"), "Run under Xvfb for graphical checks")
    def test_verifying_does_not_authorise_an_earlier_restore(self):
        from recovery_ui import Window
        window = Window("restore")
        self.addCleanup(window.destroy)
        window.earlier.set_active(True)
        with (patch.object(window.first, "get_filename", return_value="one"),
              patch.object(window.second, "get_filename", return_value="two"),
              patch.object(window, "confirm", return_value=True),
              patch("recovery_ui.Thread") as worker,
              patch("recovery_ui.GLib.idle_add", side_effect=lambda callback, *args: callback(*args)),
              patch.object(actions, "perform", return_value="Checked") as perform):
            for mode, consent in (("verify", True), ("restore", False)):
                window.run(mode)
                worker.call_args.kwargs["target"]()
                self.assertEqual(perform.call_args.args[0], mode)
                self.assertIs(perform.call_args.kwargs["allow_earlier"], consent)
                self.assertFalse(window.earlier.get_active())

    @unittest.skipUnless(os.environ.get("DISPLAY"), "Run under Xvfb for graphical checks")
    def test_interrupted_restore_keeps_verify_available(self):
        from recovery_ui import Window
        marker = actions.family.restore_path()
        marker.parent.mkdir(parents=True)
        marker.touch()
        window = Window("restore")
        try:
            window.show_all()
            for _ in range(2):
                self.assertFalse(window.primary.is_sensitive())
                self.assertTrue(window.warning.get_visible())
                self.assertEqual(window.warning.get_text(), actions.family.RESTORE_WARNING)
                verify, = (b for b in window.buttons.get_children() if b.get_label() == "Verify only")
                self.assertTrue(verify.is_sensitive())
                window.finished("Checked")
        finally:
            window.destroy()

    def desktop_kit(self):
        # Use the current packaged layout and source pins without touching live images.
        restore = actions.family_restore
        ids = {image["pin"]: image["id"] for image in restore.DESKTOP_IMAGES.values()}
        with (patch.object(actions.portable, "image_id", side_effect=lambda pin, arch: ids[pin]),
              patch.object(actions.portable, "podman")):
            compose, images = actions.portable.prepare_images((ROOT / "compose.yaml").read_text(), "amd64", self.home)
        files = {path: actions.portable.checksum(ROOT / path) for path in restore.DESKTOP_FILES}
        files["compose.yaml"] = sha256(compose).hexdigest()
        return dict(images=images, files=files, revision="c" * 40, architecture="amd64")

    def test_only_reviewed_earlier_formats(self):
        restore = actions.family_restore
        kit = self.desktop_kit()
        first = "a80d4910a50cce5d0c9c3bb2fc3607d5e68422d2"
        second = "16495b5497d2ab852817615c3d95b8e9c39782c4"
        self.assertEqual(restore.EARLIER_DESKTOP[first], "RC9.2 for Ubuntu")
        self.assertEqual(restore.EARLIER_DESKTOP[second], "RC9.2 for Fedora")
        lines = ["revision " + first]
        self.assertEqual(restore.earlier_source(lines, kit), first)
        for invalid in (first[:-1], first + "0", "f" * 40):
            with self.assertRaises(ValueError):
                restore.earlier_source(["revision " + invalid], kit)
        for revision in restore.EARLIER_DESKTOP:
            with self.assertRaises(ValueError):
                restore.earlier_source(lines, {**kit, "revision": revision})
        for changes in (dict(architecture="arm64"), dict(images={})):
            with self.assertRaises(ValueError):
                restore.earlier_source(lines, {**kit, **changes})
        for section in (kit["files"], *kit["images"].values()):
            for key in section:
                with patch.dict(section, {key: "changed"}), self.assertRaises(ValueError):
                    restore.earlier_source(lines, kit)
        snapshot = (tuple(lines), kit["revision"])
        with (patch.object(actions.portable, "verify", return_value=kit),
              self.assertRaisesRegex(ValueError, "changed")):
            restore.receipt_files(self.home, ["revision " + second], earlier_desktop=snapshot)

        with (patch.object(actions.portable, "verify", return_value={**kit, "revision": "d" * 40}),
              self.assertRaisesRegex(ValueError, "changed")):
            restore.receipt_files(self.home, lines, earlier_desktop=snapshot)

    def test_read_only_update_comparison(self):
        files = {name: "one" for name in ("parent/plan.py", "docs/evidence-review.html", "compose.yaml",
                 "compose.https.yaml", "Caddyfile", "classroom/certificate.py", "classroom/start.py", "portal/index.html",
                 "Start Flask and Lamp.sh", "portable-images/portal.tar")}
        before = {"revision": "a" * 40, "files": files}
        after = {"revision": "b" * 40, "files": {**files, "parent/plan.py": "two"}}
        with patch.object(actions.portable, "verify", side_effect=[before, after]):
            report = actions.compare(self.home)
            self.assertIn("Planner", report)
            self.assertIn("No changes applied", report)
            self.assertNotIn("Later edits", report)
        for revision, name in actions.family_restore.EARLIER_DESKTOP.items():
            with patch.object(actions.portable, "verify", side_effect=[before, {**after, "revision": revision}]):
                report = actions.compare(self.home)
            self.assertIn(name, report)
            self.assertIn("No changes applied", report)
            self.assertIn("Later edits will be missing", report)
            self.assertIn("fresh isolated computer", report)
        self.assertFalse(list(self.home.iterdir()))

    def test_unconfirmed_accounts_are_not_registered(self):
        with (patch.object(actions.family, "inspect_restore", return_value=("LAMP_PARTIAL", {})),
              patch.object(actions.family, "remember_restored") as remember,
              patch.object(actions.family, "stop") as stop):
            with self.assertRaises(actions.Notice):
                actions.finish_restore()
            remember.assert_not_called()
            stop.assert_not_called()

    def test_restore_disk_failure_stays_private(self):
        with (patch.object(actions.family, "inspect_restore", return_value=("LAMP_EMPTY", {})),
              patch.object(actions.family, "remember_restored", side_effect=OSError("disk full")),
              patch.object(actions.start, "check_classroom") as public_check,
              patch.object(actions.desktop_import, "complete") as complete):
            with self.assertRaises(OSError):
                actions.finish_restore()
            public_check.assert_not_called()
            complete.assert_not_called()

    def test_family_backup(self):
        self.round_trip("LAMP_READY")

    def test_restore_before_first_administrator(self):
        self.round_trip("LAMP_EMPTY")

    def test_rc91_desktop_backup(self):
        self.round_trip("LAMP_EMPTY", "dd3a771811d77e33ed65e50f6a1f0a53727108e7")

    def test_rc911_desktop_backup(self):
        self.round_trip("LAMP_READY", "052fa1d411307a9ed02bfcecdd3d542bedc7ee77")

    def test_rc92_ubuntu_desktop_backup(self):
        self.round_trip("LAMP_READY", "a80d4910a50cce5d0c9c3bb2fc3607d5e68422d2")

    def test_rc92_fedora_desktop_backup(self):
        self.round_trip("LAMP_READY", "16495b5497d2ab852817615c3d95b8e9c39782c4")

    def test_rc10_shared_ubuntu_and_fedora_desktop_backup(self):
        revision = "e94723750199795ce9b8a0fa41f86f1739668c36"
        self.assertEqual(actions.family_restore.EARLIER_DESKTOP[revision], "RC10 (Ubuntu or Fedora)")
        self.round_trip("LAMP_READY", revision)

    def test_rc101_shared_ubuntu_and_fedora_desktop_backup(self):
        revision = "efc973cc55cdb249ba699a85bcb545eda88900a8"
        self.assertEqual(actions.family_restore.EARLIER_DESKTOP[revision], "RC10.1 (Ubuntu or Fedora)")
        self.round_trip("LAMP_READY", revision)

    def test_interrupted_after_record_copy(self):
        self.round_trip("LAMP_EMPTY", interrupt=True)

    def round_trip(self, classroom, earlier=None, interrupt=False):
        actions.portable.local_store()
        self.assertFalse(actions.preflight.custom_config())
        keydrive = tempfile.TemporaryDirectory(dir="/dev/shm")
        self.addCleanup(keydrive.cleanup)
        keys = Path(keydrive.name)
        self.assertNotEqual(self.home.stat().st_dev, keys.stat().st_dev)
        source = "lamp-recovery-" + secrets.token_hex(10)
        target = source + "-new"
        source_volume = source + "_classroom"
        target_volume = target + "_classroom"
        db = self.home / "fictional.sqlite3"
        with sqlite3.connect(db) as con:
            con.execute("CREATE TABLE result (score INTEGER)")
            con.execute("INSERT INTO result VALUES (50)")
        con.close()
        root = actions.certificate.default_output()
        root.parent.mkdir(parents=True)
        issuer = subprocess.check_output(
            ["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
             "-keyout", os.devnull, "-nodes", "-subj", "/CN=Fictional", "-addext", "basicConstraints=critical,CA:TRUE"],
            stderr=subprocess.DEVNULL)
        root.write_bytes(issuer)
        fixture(root.parent / "parent")
        original = (root.parent / "parent/plan.json").read_bytes()
        phrase = secrets.token_hex(24)
        # Only the test GnuPG home uses a fixture pinentry process.
        pin = self.home / "pin"
        pin.write_text('#!/bin/sh\necho OK\nwhile read x;do case "$x" in GETPIN*) echo "D '
                       + phrase + '";echo OK;; BYE*)echo OK;exit 0;; *)echo OK;; esac;done\n')
        pin.chmod(0o700)
        session = actions.private_session

        @contextmanager
        def isolated():
            with session():
                ring = Path(os.environ["GNUPGHOME"])
                (ring / "gpg-agent.conf").write_text(f"pinentry-program {pin}\n")
                yield
            self.assertFalse(ring.exists())

        original_run = actions.certificate.run

        def no_services(*command, **kwargs):
            if command[0] == "podman-compose":
                self.assertEqual(command, (*actions.start.COMPOSE, "up", "--no-start", "--no-recreate"))
                return
            return original_run(*command, **kwargs)

        # Exercise actual volume export/import and GPG. Mock only the installed
        # release, service pair and clean-host checks. Never touch the default pair.
        def run(mode, one, two, password=""):
            return actions.perform(mode, one, two, 1, password, lambda _: None, allow_earlier=bool(earlier))

        try:
            volume(source_volume, {"db.sqlite3": db.read_bytes(), ".node_id": b"fictional"})
            volume(source_volume + "_tls", {".https-required": b"", "caddy/pki/authorities/local/root.crt": issuer,
                                            "caddy/pki/authorities/local/root.key": b"fictional"})
            kit = self.desktop_kit()
            revision = earlier or kit["revision"]
            with (patch.object(actions, "private_session", isolated),
                  patch.object(actions.family, "verified_kit", return_value=kit),
                  patch.object(actions.portable, "verify", return_value=kit),
                  patch.object(actions.family_restore, "revision", return_value=revision) as installed,
                  patch.object(actions.family, "state", return_value="stopped") as state,
                  patch.object(actions.family_status, "VOLUME", source_volume),
                  patch.object(actions.certificate, "PROJECT", target),
                  patch.object(actions.certificate, "run", no_services),
                  patch.object(actions.preflight, "main", return_value=0),
                  patch.object(actions.portable, "load"),
                  patch.object(actions.family, "inspect_restore", return_value=(classroom, {})) as check,
                  patch.object(actions.family, "stop") as stop,
                  patch.object(actions.family, "remember_restored") as remember):
                self.assertIn("Three encrypted", run("backup", self.home, keys, phrase))
                folder, = self.home.glob("Family backup *")
                key, = keys.iterdir()
                self.assertEqual(len(list(folder.glob("*.gpg"))), 3)
                self.assertNotIn(phrase.encode(), (key / actions.KEY).read_bytes())
                self.assertEqual((key / actions.ROOT).read_bytes(), issuer)
                receipt = key / actions.RECEIPT
                record = receipt.read_bytes()
                installed.return_value = kit["revision"]
                if earlier:
                    with patch.object(actions, "gpg") as unlock:
                        for mode in ("verify", "restore"):
                            for consent in (False, "yes"):
                                with self.assertRaisesRegex(actions.Notice, "earlier backup from a version listed above"):
                                    actions.perform(mode, folder, key, 1, "", lambda _: None, allow_earlier=consent)
                        unlock.assert_not_called()
                    self.assertFalse(actions.family.restore_pending())
                    # CLI defaults remain strict, even with an accepted desktop source.
                    with self.assertRaises(ValueError):
                        actions.family_restore.receipt_files(folder, record.decode().splitlines())
                receipt.write_bytes(record.replace(revision.encode(), b"b" * 40))
                with self.assertRaises(actions.Notice):
                    run("verify", folder, key)
                receipt.write_bytes(record)
                self.assertIn("three encrypted", run("verify", folder, key))
                protected = next(folder.glob("planner-*.gpg"))
                data = protected.read_bytes()
                protected.write_bytes(data + b"changed")
                with self.assertRaises(ValueError):
                    run("restore", folder, key)
                self.assertFalse(actions.family.restore_pending())
                protected.write_bytes(data)
                with self.assertRaises(actions.Notice):
                    run("restore", folder, key)
                remember.assert_not_called()
                check.assert_not_called()
                stop.assert_not_called()
                os.environ["HOME"] = str(self.home / "replacement")
                state.return_value = "missing"
                if interrupt:
                    with patch.object(actions.portable, "load", side_effect=OSError("interrupted")), self.assertRaises(OSError):
                        run("restore", folder, key)
                    self.assertTrue(actions.family.restore_pending())
                    restored = actions.certificate.default_output()
                    self.assertEqual(restored.read_bytes(), issuer)
                    self.assertEqual((restored.parent / "parent/plan.json").read_bytes(), original)
                    with self.assertRaisesRegex(actions.Notice, "restore did not finish"):
                        run("restore", folder, key)
                    self.assertIn("three encrypted", run("verify", folder, key))
                    self.assertTrue(actions.family.restore_pending())
                    remember.assert_not_called()
                    return
                report = run("restore", folder, key)
                self.assertFalse(actions.family.restore_pending())
                self.assertIn("Restored", report)
                if earlier:
                    self.assertIn("Backup from " + actions.family_restore.EARLIER_DESKTOP[earlier], report)
                self.assertEqual(receipt.read_bytes(), record)
                check.assert_called_once_with()
                remember.assert_called_once_with({})
                if classroom == "LAMP_EMPTY":
                    stop.assert_not_called()
                    self.assertIn("Reopen classroom in private", report)
                    self.assertIn("first administrator", report)
                else:
                    stop.assert_not_called()
                    self.assertIn("quiz mark", report)
                restored = actions.certificate.default_output()
                self.assertEqual(restored.read_bytes(), issuer)
                self.assertEqual((restored.parent / "parent/plan.json").read_bytes(), original)
                with tarfile.open(fileobj=BytesIO(pod("volume", "export", target_volume))) as archive:
                    self.assertEqual(archive.extractfile("db.sqlite3").read(), db.read_bytes())
                with self.assertRaises(actions.Notice):
                    run("restore", folder, key)
        finally:
            for name in (source_volume, target_volume):
                for suffix in ("", "_tls"):
                    subprocess.run(["podman", "--remote=false", "volume", "rm", name + suffix],
                                   capture_output=True, timeout=30)


if __name__ == "__main__":
    unittest.main()
