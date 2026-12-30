"""Exercise setup with a temporary home and simulated classroom checks."""
from contextlib import closing
from http.client import HTTPConnection
import hashlib
import json
import os
import shlex
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classroom"))
import wizard


FINGERPRINT = ":".join(["AA"] * 32)


def ok(classroom=None):
    available = None if classroom else True
    return subprocess.CompletedProcess([], 0, json.dumps(dict(
        message="Verified", classroom=classroom, recovery=available, gpg=available)))


class Wizard(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.entry = self.home / ".local/share/applications/flask-and-lamp-classroom.desktop"
        env = patch.dict(os.environ, HOME=temp.name, XDG_DATA_HOME="")
        env.start()
        self.addCleanup(env.stop)
        self.server = wizard.create_server()
        self.addCleanup(self.server.server_close)
        self.server.timeout = 1
        self.session = self.server.session
        self.session.portable = False
        mock = patch.object(wizard, "run", Mock(return_value=ok()))
        copy = patch.object(wizard, "public_copy", return_value=("verified public copy", FINGERPRINT))
        self.copy = copy.start()
        self.addCleanup(copy.stop)
        self.run_setup = mock.start()
        self.addCleanup(mock.stop)

    def request(self, path, status=200, **headers):
        server = self.server
        worker = threading.Thread(target=server.handle_request)
        worker.start()
        client = HTTPConnection(server.address, timeout=2)
        try:
            defaults = {"X-Setup-Key": server.key, "Origin": "http://" + server.address}
            client.request("POST", "/" + path, headers=defaults | headers)
            response = client.getresponse()
            self.assertEqual(response.status, status)
            data = response.read()
            if data:
                result = json.loads(data)
                self.payload = result
                if result.get("stage") == "ready" and path in {"blank", "demo", "check"}:
                    self.assertEqual(result["certificate"], "verified public copy")
                    self.assertEqual(result["fingerprint"], FINGERPRINT)
                    self.assertIn(result["classroom"], ("empty", "configured", "demo"))
                else:
                    self.assertIsNone(result.get("certificate"))
                    self.assertIsNone(result.get("fingerprint"))
                    self.assertIsNone(result.get("classroom"))
                if result.get("stage") != "choose":
                    self.assertIsNone(result.get("recovery"))
                    self.assertIsNone(result.get("gpg"))
                return result.get("stage", result.get("progress"))
        finally:
            client.close()
            worker.join()

    def test_only_local_authorized_session(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        self.request("check", 403, Origin="null")
        self.request("check", 403, Host="elsewhere.example")
        self.request("check", 403, **{"X-Setup-Key": "wrong"})
        self.request("blank", 409)
        self.request("anything", 409)
        with self.session.lock:
            self.request("check", 409)
        self.session.last -= wizard.IDLE
        self.request("check", 410)
        self.run_setup.assert_not_called()

    def test_office_guide_is_read_only_and_local(self):
        def get(path, **headers):
            worker = threading.Thread(target=self.server.handle_request)
            worker.start()
            try:
                with closing(HTTPConnection(self.server.address, timeout=2)) as client:
                    client.request("GET", path, headers=headers)
                    response = client.getresponse()
                    kind = "text/html" if response.status == 200 else "text/plain"
                    self.assertEqual(response.getheader("Content-Type"), kind + "; charset=utf-8")
                    policy = response.getheader("Content-Security-Policy")
                    self.assertIn("default-src 'none'", policy)
                    self.assertNotIn("script-src 'unsafe-inline'", policy)
                    self.assertIn("frame-ancestors 'none'", policy)
                    self.assertEqual(response.getheader("Cache-Control"), "no-store")
                    return response.status, response.read()
            finally:
                worker.join()

        path = "/docs/office-start.html"
        self.assertEqual(get(path), (200, wizard.OFFICE_GUIDE.read_bytes()))
        self.assertEqual(get(path, Host="elsewhere.example")[0], 404)
        for other in ("/docs/", "/docs/parent-setup.md", "/docs/workspace.md", path + "?start=1",
                      "/docs/../docs/office-start.html", "/docs/%6fffice-start.html"):
            self.assertEqual(get(other)[0], 404)
        missing = self.home / "missing.html"
        with patch.object(wizard, "OFFICE_GUIDE", missing):
            self.assertEqual(get(path)[0], 404)
            missing.write_bytes(b"x" * 65537)
            self.assertFalse(wizard.office_guide_available())
            self.assertEqual(get(path)[0], 404)
            missing.unlink()
            missing.symlink_to(wizard.PAGE)
            self.assertEqual(get(path)[0], 404)
        alias = self.home / "alias"
        alias.symlink_to(wizard.OFFICE_GUIDE.parent, target_is_directory=True)
        with patch.object(wizard, "OFFICE_GUIDE", alias / wizard.OFFICE_GUIDE.name):
            self.assertFalse(wizard.office_guide_available())
            self.assertEqual(get(path)[0], 404)
        self.assertEqual(self.session.stage, "start")
        self.run_setup.assert_not_called()
        with patch.object(wizard, "read_office_guide", side_effect=PermissionError):
            self.assertEqual(self.request("check"), "choose")
            self.assertFalse(self.payload["officeGuide"])
            code, notice = get(path)
            self.assertEqual(code, 404)
            self.assertIn(b"return to setup", notice)
        self.assertEqual(self.session.stage, "choose")

    def test_inconsistent_check_never_offers_install_or_trust(self):
        for value in ("Verified", "null", "{}", ok("configured").stdout,
                      ok().stdout.replace("true", "1"), ok().stdout.replace("Verified", " ")):
            with self.subTest(value=value):
                self.run_setup.return_value = subprocess.CompletedProcess([], 0, value)
                self.assertEqual(self.request("check"), "paused")
                self.request("blank", 409)
                self.request("demo", 409)
        cert = wizard.certificate.default_output()
        cert.parent.mkdir(parents=True)
        cert.touch()
        for result in (ok(), ok("partial"), ok("empty").stdout.replace("null", "false")):
            self.run_setup.return_value = (subprocess.CompletedProcess([], 0, result)
                                           if isinstance(result, str) else result)
            self.assertEqual(self.request("check"), "paused")
            self.request("shortcut", 409)
        self.copy.assert_not_called()
        cert.unlink()
        self.assertEqual(self.request("check"), "paused")
        self.run_setup.assert_called_with("classroom/start.py", "--wizard-check")

    def test_plain_messages_do_not_set_recovery_or_classroom(self):
        forged = dict(message="Existing local classroom verified", classroom=None, recovery=False, gpg=False)
        self.run_setup.return_value = subprocess.CompletedProcess([], 0, json.dumps(forged))
        self.assertEqual(self.request("check"), "choose")
        self.assertIs(self.payload["recovery"], False)
        self.assertIs(self.payload["gpg"], False)
        self.copy.assert_not_called()

    def test_workspace_stays_off_even_after_check(self):
        self.assertEqual(self.request("check"), "choose")
        self.request("workspace", 409)
        self.request("blank?collaboration=1", 409)
        self.assertEqual(self.request("finish"), "done")
        self.run_setup.assert_called_once_with("classroom/start.py", "--wizard-check")

    def test_once(self):
        self.assertEqual(self.request("check"), "choose")
        self.assertIs(self.payload["recovery"], True)
        self.assertIs(self.payload["gpg"], True)
        self.assertEqual(self.request("demo"), "ready")
        self.assertEqual(self.payload["classroom"], "demo")
        self.request("blank", 409)
        self.request("check", 409)
        self.assertEqual(self.request("finish"), "done")
        self.request("check", 410)
        self.assertEqual(self.run_setup.call_count, 2)

    def test_certificate_mismatch_only_offers_existing_classroom_retry(self):
        self.request("check")
        self.copy.assert_not_called()
        self.copy.side_effect = ValueError("private fixture")
        self.assertEqual(self.request("blank"), "paused")
        self.request("blank", 409)
        self.assertEqual(self.request("check"), "paused")
        self.assertEqual(self.run_setup.call_count, 2)

    def test_existing(self):
        cert = wizard.certificate.default_output()
        cert.parent.mkdir(parents=True)
        cert.touch()
        self.run_setup.return_value = ok("configured")
        self.assertEqual(self.request("check"), "ready")
        self.assertEqual(self.payload["classroom"], "configured")
        self.request("blank", 409)
        self.run_setup.assert_called_once_with("classroom/start.py", "--wizard-check")

    def test_shortcut_only_after_verification(self):
        self.request("shortcut", 409)
        self.request("check")
        self.request("shortcut", 409)
        self.request("blank")
        self.request("shortcut", 403, **{"X-Setup-Key": "wrong"})
        self.assertFalse(self.entry.exists())
        self.assertEqual(self.request("shortcut"), "ready")
        self.assertEqual(self.request("shortcut"), "ready")
        self.assertEqual(self.run_setup.call_count, 2)
        text = self.entry.read_text()
        self.assertNotIn(self.server.key, text)
        self.assertNotIn("localhost", text)
        command = shlex.split(next(line[5:] for line in text.splitlines() if line.startswith("Exec=")))
        self.assertEqual(command, ["/bin/sh", str(wizard.ROOT / "Start Flask and Lamp.sh"), "--return"])
        if shutil.which("desktop-file-validate"):
            subprocess.run(["desktop-file-validate", self.entry], check=True)
        self.assertEqual(self.request("finish"), "done")

    def test_shortcut_forwards_only_return_to_wizard(self):
        root = self.home / "Classroom folder"
        (root / "classroom").mkdir(parents=True)
        name = "Start Flask and Lamp.sh"
        shutil.copy(wizard.ROOT / name, root / name)
        (root / "classroom/wizard.py").write_text("import sys; assert sys.argv[1:] == ['--return']")
        with patch.object(wizard, "ROOT", root):
            wizard.install_shortcut()
        command = next(line[5:] for line in self.entry.read_text().splitlines() if line.startswith("Exec="))
        subprocess.run(shlex.split(command), cwd=self.home, check=True)

    def test_presentation_keeps_family_shortcut_separate(self):
        wizard.install_shortcut()
        original = self.entry.read_bytes()
        entry = self.entry.with_name("flask-and-lamp-rc9-live.desktop")
        for _ in range(2):
            wizard.install_shortcut(presentation=True)
        self.assertEqual(self.entry.read_bytes(), original)
        command = next(line[5:] for line in entry.read_text().splitlines() if line.startswith("Exec="))
        self.assertEqual(shlex.split(command), ["/bin/sh", str(wizard.ROOT / "Open Live Classroom.sh")])
        self.assertIn("Terminal=false", entry.read_text())
        if shutil.which("desktop-file-validate"):
            subprocess.run(["desktop-file-validate", entry], check=True)
        entry.write_text("another app")
        with self.assertRaises(ValueError):
            wizard.install_shortcut(presentation=True)
        self.assertEqual(entry.read_text(), "another app")

    def test_never_replace_another_entry_or_follow_links(self):
        self.entry.parent.mkdir(parents=True)
        self.entry.write_text("another app")
        with self.assertRaises(ValueError):
            wizard.install_shortcut()
        self.assertEqual(self.entry.read_text(), "another app")
        self.entry.unlink()
        self.entry.symlink_to(self.home / "unrelated")
        with self.assertRaises(ValueError):
            wizard.install_shortcut()
        self.assertFalse((self.home / "unrelated").exists())
        (self.home / "alias").symlink_to(self.home)
        with patch.dict(os.environ, XDG_DATA_HOME=str(self.home / "alias")):
            with self.assertRaises(ValueError):
                wizard.install_shortcut()
        self.assertFalse((self.home / "applications").exists())

    def test_ambiguous_paths(self):
        for unsafe in ("name%u", 'name"quote', "name\nExec=argument", "$HOME"):
            folder = self.home / unsafe
            folder.mkdir()
            (folder / "Start Flask and Lamp.sh").touch()
            with patch.object(wizard, "ROOT", folder), self.assertRaises(ValueError):
                wizard.install_shortcut()
        with patch.dict(os.environ, XDG_DATA_HOME=str(self.home / "../external")):
            with self.assertRaises(ValueError):
                wizard.install_shortcut()
        self.assertFalse(self.entry.exists())

    def test_custom_data_folder_and_shared_source(self):
        custom = self.home / "Private apps"
        root = self.home / "Shared"
        root.mkdir(mode=0o700)
        script = root / "Start Flask and Lamp.sh"
        script.touch()
        script.chmod(0o666)
        with patch.dict(os.environ, XDG_DATA_HOME=str(custom)), patch.object(wizard, "ROOT", root):
            with self.assertRaises(ValueError):
                wizard.install_shortcut()
            script.chmod(0o700)
            wizard.install_shortcut()
        self.assertFalse(self.entry.exists())
        self.assertTrue((custom / "applications" / self.entry.name).is_file())

    def test_progress_only_during_work(self):
        self.request("progress", 409)
        with self.session.lock:
            self.session.progress = "Loading"
            self.request("progress", 403, Origin="null")
            self.assertEqual(self.request("progress"), "Loading")
            self.request("finish", 409)
        self.run_setup.assert_not_called()

    def test_return_never_creates(self):
        self.session.return_only = True
        self.assertEqual(self.request("check"), "paused")
        self.request("blank", 409)
        self.request("demo", 409)
        self.run_setup.assert_not_called()
        cert = wizard.certificate.default_output()
        cert.parent.mkdir(parents=True)
        cert.touch()
        self.run_setup.side_effect = [subprocess.CompletedProcess([], 1), ok("empty")]
        self.assertEqual(self.request("check"), "paused")
        cert.unlink()
        self.assertEqual(self.request("check"), "paused")
        cert.touch()
        self.assertEqual(self.request("check"), "ready")
        self.assertEqual(self.payload["classroom"], "empty")
        self.run_setup.assert_called_with("classroom/start.py", "--wizard-check")

    def test_certificate_appears_between_check_and_create(self):
        self.request("check")
        cert = wizard.certificate.default_output()
        cert.parent.mkdir(parents=True)
        cert.touch()
        self.assertEqual(self.request("blank"), "paused")
        self.request("demo", 409)
        self.run_setup.assert_called_once_with("classroom/start.py", "--wizard-check")

    def test_offline(self):
        self.session.portable = True
        self.assertEqual(self.request("check"), "choose")
        self.request("demo", 409)
        self.assertEqual(self.request("blank"), "ready")
        self.assertEqual(self.payload["classroom"], "empty")
        self.assertEqual([item.args for item in self.run_setup.call_args_list][-2:],
                         [("classroom/portable.py", "load"), ("classroom/start.py", "--create", "blank")])

    def test_next_step_after_completed_reply(self):
        # The browser can read the entire response before its handler returns.
        # Keep that thread alive while the next authorised choice arrives.
        self.session.portable = True
        respond = wizard.Handler.respond
        release = threading.Event()
        sent = {path: threading.Event() for path in ("/check", "/demo")}

        def slow_return(handler, *args):
            respond(handler, *args)
            if handler.path in sent:
                sent[handler.path].set()
                release.wait(5)

        with patch.object(wizard.Handler, "respond", slow_return):
            try:
                self.assertEqual(self.request("check"), "choose")
                self.assertTrue(sent["/check"].wait(2))
                self.request("demo", 409)
                self.assertTrue(sent["/demo"].wait(2))
                self.assertEqual(self.request("blank"), "ready")
                self.request("blank", 409)
            finally:
                release.set()
        creates = [call for call in self.run_setup.call_args_list if "--create" in call.args]
        self.assertEqual([item.args for item in creates], [("classroom/start.py", "--create", "blank")])

    def test_corrupt_source_never_offers_install(self):
        self.session.portable = True
        self.run_setup.return_value = subprocess.CompletedProcess([], 1, "Kit check failed")
        self.assertEqual(self.request("check"), "paused")
        self.request("blank", 409)
        self.run_setup.assert_called_once_with("classroom/start.py", "--wizard-check")

    def test_damaged_kit(self):
        self.session.portable = True
        self.run_setup.side_effect = [ok(), ok(), subprocess.CompletedProcess([], 1)]
        self.request("check")
        self.assertEqual(self.request("blank"), "paused")
        self.request("blank", 409)
        self.run_setup.assert_called_with("classroom/portable.py", "load")

    def test_retry_requires_recheck(self):
        self.run_setup.side_effect = [ok(), OSError(), ok()]
        self.request("check")
        self.assertEqual(self.request("demo"), "paused")
        self.request("demo", 409)
        self.assertEqual(self.request("check"), "choose")


class CertificateCopy(unittest.TestCase):
    def test_only_verified_public_root(self):
        with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, HOME=home):
            path = wizard.certificate.default_output()
            path.parent.mkdir(parents=True)
            pem = subprocess.check_output([
                "openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
                "-keyout", os.devnull, "-nodes", "-subj", "/CN=Fictional",
                "-addext", "basicConstraints=critical,CA:TRUE"
            ], text=True, stderr=subprocess.DEVNULL)
            path.write_text(pem)
            path.chmod(0o600)
            digest = hashlib.sha256(wizard.certificate.public_root(pem)).digest()
            report = "Verified both HTTPS ports.\nSHA-256 fingerprint: " + digest.hex(":").upper()
            self.assertEqual(wizard.public_copy(report), (pem, digest.hex(":").upper()))
            self.assertEqual(wizard.public_copy(report + "\n" + report), (pem, digest.hex(":").upper()))
            for bad in ("", report + "AA", report + "\n" + report + "AA"):
                with self.assertRaises(ValueError):
                    wizard.public_copy(bad)
            path.write_text(pem + "private marker")
            with self.assertRaises(ValueError):
                wizard.public_copy(report)
            other = path.with_suffix(".other")
            other.write_text(pem)
            path.unlink()
            path.symlink_to(other)
            with self.assertRaises(OSError):
                wizard.public_copy(report)


if __name__ == "__main__":
    unittest.main()
