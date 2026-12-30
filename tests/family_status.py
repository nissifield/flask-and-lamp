"""Adult status report on a disconnected, fictional installation."""
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
import hashlib
from io import StringIO
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classroom"))
import backup
import certificate
import family_status


class Report(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = Path(home.name)
        env = patch.dict(os.environ, {"HOME": home.name}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        self.folder = self.home / "private-backups"
        self.folder.mkdir(mode=0o700)
        ca = certificate.default_output()
        ca.parent.mkdir(parents=True)
        ca.write_bytes(subprocess.check_output([
            "openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
            "-keyout", os.devnull, "-nodes", "-subj", "/CN=Test", "-addext", "basicConstraints=critical,CA:TRUE"
        ], stderr=subprocess.DEVNULL))
        self.now = datetime.now(timezone.utc)
        stamp = self.now.strftime(backup.STAMP)
        self.archive = self.folder / f"classroom-{stamp}.tar.gpg"
        self.archive.write_bytes(b"private-marker")
        self.archive.chmod(0o600)
        pending, receipt = backup.state_files(family_status.VOLUME, create=True)
        self.pending = pending
        self.digest = hashlib.sha256(self.archive.read_bytes()).hexdigest()
        receipt.write_text(self.digest + " " + self.archive.name)
        self.notes = self.home / "dates"
        self.notes.touch(mode=0o600)
        self.notes.write_text(f"restore {self.now.date()}\nevidence partial\noriginals missing\n")
        self.planner = patch("family_status.HTTPConnection")
        self.client = self.planner.start()
        self.addCleanup(self.planner.stop)
        self.reply = self.client.return_value.getresponse.return_value
        self.reply.status = 200
        self.reply.read.return_value = b"<title>Family planner"
        mock = patch("certificate.run")
        self.probe = mock.start()
        self.addCleanup(mock.stop)
        self.probe.side_effect = ["200", "404"]

    def snapshot(self):
        return {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.home.rglob("*") if p.is_file()}

    def report(self, *options, expected=0):
        before = self.snapshot()
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(family_status.main(["--notes", str(self.notes), *options]), expected)
        self.assertEqual(before, self.snapshot())
        result = output.getvalue()
        for value in (self.digest, str(self.home), "private-marker", self.archive.name):
            self.assertNotIn(value, result)
        return result

    def test_read_only(self):
        text = self.report()
        self.assertIn("Classroom available", text)
        self.assertIn("Planner page available", text)
        self.assertIn("verified against its local receipt only", text)
        self.assertIn("Planner copy · missing", text)
        self.assertIn("every learner · partial", text)
        self.assertIn("(.lamp-state) · unknown", text)
        self.assertIn("(.lamp-family) · unknown", text)
        self.assertIn("(.lamp-plan) · unknown", text)
        self.assertIn("referenced files · missing", text)
        self.assertIn("Editable Office files for every attempt · unknown", text)
        self.assertIn(f"Last full restore test · {self.now.date()}", text)
        self.client.assert_called_once_with("127.0.0.1", 8765, timeout=3)
        for command in self.probe.call_args_list:
            self.assertIn("--noproxy", command.args)
            self.assertIn("--resolve", command.args)
            self.assertIn("--cacert", command.args)
            self.assertTrue(command.args[-1].startswith("https://localhost:"))

    def family_receipt(self, days=0):
        stamp = (self.now - timedelta(days=days)).strftime(backup.STAMP)
        self.tls = self.folder / f"tls-{stamp}.tar.gpg"
        self.plan = self.folder / f"planner-{stamp}.json.gpg"
        lines = ["revision " + "a" * 40, self.digest + " " + self.archive.name]
        for path, data in ((self.tls, b"certificate-marker"), (self.plan, b"plan-marker")):
            path.touch(mode=0o600)
            path.write_bytes(data)
            lines.append(hashlib.sha256(data).hexdigest() + " " + path.name)
        self.receipt = self.home / "receipt"
        self.receipt.touch(mode=0o600)
        self.receipt.write_text("\n".join(lines) + "\n")
        return "--receipt", str(self.receipt)

    def test_matching_family_receipt(self):
        text = self.report(*self.family_receipt())
        for label in ("Classroom", "Certificate", "Planner"):
            self.assertIn(label + " matches", text)
        self.assertIn("recovery key and contents unchecked", text)
        for value in (".gpg", "a" * 40, "certificate-marker", "plan-marker"):
            self.assertNotIn(value, text)

    def test_damaged_and_missing_files(self):
        options = self.family_receipt()
        self.tls.write_bytes(b"changed")
        self.plan.unlink()
        text = self.report(*options, expected=1)
        self.assertIn("Classroom matches", text)
        self.assertIn("Certificate receipt check failed", text)
        self.assertIn("Planner receipt check failed", text)
        self.assertIn("Review this set", text)

    def test_old_receipt_and_newer_file(self):
        options = self.family_receipt(days=2)
        newest = self.folder / f"planner-{self.now.strftime(backup.STAMP)}.json.gpg"
        newest.touch(mode=0o600)
        newest.write_bytes(b"newer")
        text = self.report(*options, expected=1)
        self.assertIn("A newer file is present", text)
        self.assertIn("Planner matches", text)

    def test_stale_and_unsafe(self):
        options = self.family_receipt(days=12)
        self.plan.chmod(0o644)
        text = self.report(*options, expected=1)
        self.assertIn("Certificate matches", text)
        self.assertIn("age of this copy", text)
        self.assertIn("Planner receipt check failed", text)

    def test_receipt_requires_mounted_drive(self):
        text = self.report(*self.family_receipt(), "--mount", str(self.home), expected=1)
        self.assertIn("Backup folder unavailable", text)
        self.assertNotIn("Classroom matches", text)

    def test_link_cannot_replace_an_archive_even_when_bytes_match(self):
        options = self.family_receipt()
        elsewhere = self.tls.rename(self.home / "outside")
        self.tls.symlink_to(elsewhere)
        text = self.report(*options, expected=1)
        self.assertIn("Certificate receipt check failed", text)

    def test_refuse_invalid_receipts(self):
        self.family_receipt()
        original = self.receipt.read_text()
        for content in ("private-marker", original.replace("planner-", "../planner-"),
                        original.replace("tls-", "classroom-"), original + "extra\n"):
            self.probe.side_effect = ["200", "404"]
            self.receipt.write_text(content)
            text = self.report("--receipt", str(self.receipt), expected=1)
            self.assertIn("Receipt unavailable or invalid", text)
        inside = self.receipt.rename(self.folder / "receipt")
        inside.write_text(original)
        self.probe.side_effect = ["200", "404"]
        self.assertIn("Receipt unavailable", self.report("--receipt", str(inside), expected=1))

    def test_separate_draft_inventory(self):
        self.notes.write_text("subjects unused\nworksheets partial\nportfolios missing\noffice partial\nplans 2001-04-05\n")
        text = self.report()
        self.assertIn("(.lamp-plan) · unused", text)
        self.assertIn("(.lamp-state) · partial", text)
        self.assertIn("(.lamp-family) · missing", text)
        self.assertIn("Editable Office files for every attempt · partial", text)
        self.assertIn("Standalone plans · 2001-04-05 · stale", text)

    def test_certificate_failure_old_file_and_stopped_planner(self):
        self.probe.side_effect = subprocess.CalledProcessError(60, ["curl"])
        self.client.return_value.request.side_effect = OSError("private-marker")
        stale = self.folder / "planner-20200101T120000123456Z.json.gpg"
        stale.write_bytes(b"private-marker")
        stale.chmod(0o600)
        self.pending.write_text("private-marker")
        self.notes.write_text("evidence private-marker")
        text = self.report("--required-gib", "999999999")
        self.assertIn("HTTPS unconfirmed", text)
        self.assertIn("Planner unavailable", text)
        self.assertIn("Low space", text)
        self.assertIn("2020-01-01 · stale", text)
        self.assertIn("Scheduled copy unconfirmed", text)
        self.assertIn("checklist unreadable", text)
        self.assertIn("docs/start-here.html", text)
        self.assertEqual(self.probe.call_count, 1)

    def test_stopped_and_unmounted(self):
        self.probe.side_effect = subprocess.CalledProcessError(7, ["curl"])
        self.reply.status = 404
        text = self.report("--mount", str(self.home))
        self.assertIn("Backup folder unavailable", text)
        self.assertIn("copies unknown", text)
        self.assertIn("Planner unavailable", text)
        self.assertNotIn("Scheduled copy · Latest file verified", text)

    def test_partial_and_tampered(self):
        self.archive.write_bytes(b"changed")
        (self.folder / "tls-20200101T120000123456Z.tar.gpg").symlink_to(self.archive)
        text = self.report()
        self.assertIn("partial or unsafe file", text)
        self.assertIn("Scheduled copy unconfirmed", text)


if __name__ == "__main__":
    unittest.main()
