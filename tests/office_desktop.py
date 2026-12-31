"""Exercise the desktop Office entry under Xvfb without any real services or records."""
from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "classroom"))
sys.path.insert(0, str(ROOT / "workspace"))
import desktop_office as office
import try_office as trial
from office_blanks import check_package


class Office(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = Path(home.name)
        env = patch.dict(os.environ, HOME=home.name, GSETTINGS_BACKEND="memory")
        env.start()
        self.addCleanup(env.stop)

    def test_launcher_points_to_current_status(self):
        notify = Mock()
        with patch.object(office.subprocess, "run") as launch:
            result = office.open_office(notify)
        launch.assert_called_once()
        notify.assert_called_once()
        self.assertIn("Office files window", notify.call_args.args[0])
        self.assertNotIn("editing is off", notify.call_args.args[0])
        self.assertIn("Office files closed", result)

    def test_save_three_types_no_replace_or_symlink(self):
        folder = self.home / office.FOLDER
        for suffix in ("docx", "xlsx", "pptx"):
            path = folder / office.save_blank(suffix)
            check_package(path.read_bytes(), suffix)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            path.write_bytes(b"earlier work")
            link = folder / path.name.replace(" 1.", " 2.")
            link.symlink_to(path)
            next_copy = folder / office.save_blank(suffix)
            self.assertIn(" 3.", next_copy.name)
            self.assertEqual(path.read_bytes(), b"earlier work")
        with self.assertRaises(ValueError):
            office.save_blank("pdf")
        folder.chmod(0o755)
        with self.assertRaises(PermissionError):
            office.save_blank("docx")
        folder.chmod(0o700)
        moved = folder.rename(self.home / "moved")
        folder.symlink_to(moved)
        with self.assertRaises(OSError):
            office.save_blank("docx")

    def test_connection_notice_requires_both_writers(self):
        pages = [Mock(), Mock()]
        for page in pages:
            page.is_closed.return_value = False
        links = [Mock(opened=True, lost=False), Mock(opened=True, lost=False)]
        ready = Mock()
        links[1].lost = True
        self.assertFalse(trial.wait_for_finish(pages, links, ready))
        ready.assert_not_called()
        links[1].lost = False
        with patch.object(trial.select, "select", return_value=([1], [], [])), \
             patch.object(sys, "stdin", StringIO("\n")):
            self.assertTrue(trial.wait_for_finish(pages, links, ready))
        ready.assert_called_once()

    def test_absent_or_untrusted_setup_does_not_run(self):
        venv = self.home / ".cache/flask-RC5-operator/venv"
        with patch.object(office.subprocess, "Popen") as popen:
            self.assertEqual(office.trial_request(None, self.fail), (False, office.MISSING))
            (venv / "bin").mkdir(parents=True)
            venv.chmod(0o700)
            (venv / "pyvenv.cfg").touch()
            python = venv / "bin/python"
            python.symlink_to(sys.executable)
            self.assertEqual(office.prepared_python(), python)
            venv.chmod(0o777)
            self.assertEqual(office.trial_request("docx", self.fail), (False, office.MISSING))
            venv.chmod(0o700)
            python.unlink()
            python.touch(mode=0o700)
            self.assertEqual(office.trial_request(None, self.fail), (False, office.MISSING))
            popen.assert_not_called()

    def test_child_requires_exact_request_and_rechecks_before_start(self):
        def request(text):
            with patch.object(sys, "stdin", StringIO(text + "\n")), redirect_stdout(StringIO()):
                return office.trial_worker()

        with patch.object(trial, "check", return_value=[]) as check, \
             patch.object(trial, "run_confirmed", return_value=0) as start:
            for invalid in ("", "docx", "TRY", "TRY pdf", "TRY xlsx real-file"):
                self.assertEqual(request(invalid), 1)
            check.assert_not_called()
            self.assertEqual(request("CHECK"), 0)
            check.return_value = ["missing"]
            self.assertEqual(request("TRY docx"), 1)
            start.assert_not_called()
            check.return_value = []
            for suffix in office.TYPES:
                self.assertEqual(request("TRY " + suffix), 0)
                self.assertEqual(start.call_args.args[0], suffix)
            self.assertEqual(check.call_count, 5)

    def test_only_confirmed_writers_and_generic_failures_are_shown(self):
        notify = Mock()
        with patch.object(office, "prepared_python", return_value=Path(sys.executable)), \
             patch.object(office.subprocess, "Popen") as popen:
            child = popen.return_value.__enter__.return_value
            child.stdout = ["private\n", "not CONNECTED\n", "CONNECTED\n"]
            child.wait.return_value = 1
            self.assertEqual(office.trial_request("xlsx", notify), (False, office.FAILED))
            child.stdin.write.assert_called_once_with("TRY xlsx\n")
            notify.assert_called_once()
            self.assertIn("River and Garden", notify.call_args.args[0])
            self.assertNotIn("private", notify.call_args.args[0])

    def test_desktop_defaults_check_cancel_and_explicit_trial(self):
        def layout():
            loop = GLib.MainLoop()
            GLib.timeout_add(60, loop.quit)
            loop.run()

        def fits():
            layout()
            display = win.get_display()
            bounds = (display.get_primary_monitor() or display.get_monitor(0)).get_workarea()
            width, height = win.get_size()
            self.assertLessEqual(width, bounds.width)
            self.assertLessEqual(height, bounds.height)
            self.assertLessEqual(box.get_allocated_width(), width)

        Gtk.Settings.get_default().set_property("gtk-enable-animations", False)
        with patch.object(office, "trial_request", return_value=(True, "Nothing started.")) as trial_request:
            win = office.window()
            self.addCleanup(win.destroy)
            scroll = win.get_child()
            box = scroll.get_child().get_child()
            _, formats, _, _, save, status, _, _, toggle, panel = box.get_children()
            check, start, progress = panel.get_children()[-3:]
            fits()
            self.assertFalse(toggle.get_active())
            self.assertFalse(panel.get_visible())
            formats.set_active_id("pptx")
            path = self.home / office.FOLDER / "Presentation 1.pptx"
            with patch.object(office.os, "fsync", side_effect=OSError("disk full")):
                save.clicked()
            self.assertIn("Could not save", status.get_text())
            self.assertEqual(list(path.parent.iterdir()), [])
            save.clicked()
            self.assertIn("Saved " + path.name, status.get_text())
            check_package(path.read_bytes(), "pptx")
            toggle.set_active(True)
            fits()
            self.assertFalse(start.get_sensitive())
            trial_request.assert_not_called()
            check.clicked()
            fits()
            self.assertEqual(trial_request.call_args.args[0], None)
            self.assertTrue(start.get_sensitive())
            with patch.object(Gtk.MessageDialog, "run", return_value=Gtk.ResponseType.CANCEL):
                start.clicked()
            trial_request.assert_called_once()
            trial_request.return_value = False, office.FAILED
            with patch.object(Gtk.MessageDialog, "run", return_value=Gtk.ResponseType.OK):
                start.clicked()
            fits()
            self.assertEqual(trial_request.call_args.args[0], "pptx")
            self.assertFalse(start.get_sensitive())
            self.assertIn("could not start", progress.get_text())
            y = progress.translate_coordinates(win, 0, 0)[1]
            self.assertGreaterEqual(y, 0)
            self.assertLessEqual(y + progress.get_allocated_height(), win.get_size()[1])
            self.assertTrue(save.get_sensitive())


if __name__ == "__main__":
    unittest.main()
