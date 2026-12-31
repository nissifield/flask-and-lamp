"""GTK desktop and isolated browser tests. Run with a disposable display, e.g. xvfb-run."""
from contextlib import contextmanager
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classroom"))


@contextmanager
def household(home):
    with patch.dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home / ".config"),
                    XDG_DATA_HOME=str(home / ".local/share"), XDG_CACHE_HOME=str(home / ".cache")):
        import desktop
        with patch.object(desktop, "EXAMPLE", home / "example"):
            yield desktop


class DesktopTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        context = household(self.home)
        self.d = context.__enter__()
        self.addCleanup(context.__exit__, None, None, None)
        self.window = self.d.Window()
        self.addCleanup(self.window.destroy)

    def test_launcher_fits_desktop_and_scrolls_at_high_zoom(self):
        w = self.window
        monitor = w.get_display().get_primary_monitor() or w.get_display().get_monitor(0)
        bounds = monitor.get_workarea()
        for details in (False, True):
            if details:
                w.update({role: "fixture-" + role for role in self.d.demo.ROLES})
            while self.d.Gtk.events_pending():
                self.d.Gtk.main_iteration()
            width, height = w.get_size()
            self.assertLessEqual(width, bounds.width)
            self.assertLessEqual(height, bounds.height)
            self.assertEqual(w.get_child().get_policy()[1], self.d.Gtk.PolicyType.AUTOMATIC)

    def test_partial_import_protects_target_on_reopen(self):
        family = self.d.family
        with family.exclusive():
            family.restore_path().touch()
        window = self.d.Window()
        self.addCleanup(window.destroy)
        self.assertIn("restore did not finish", window.status.get_text())
        self.assertTrue(window.actions["restore"].get_sensitive())
        self.assertEqual(window.actions["restore"].get_label(), "Check backup")
        for action in ("new", "retry", "open", "repair", "planner", "backup", "tools", "office", "devices", "resources"):
            self.assertFalse(window.actions[action].get_sensitive())
            with self.assertRaisesRegex(ValueError, "restore did not finish"):
                self.d.perform(action, print)
        self.assertTrue(family.restore_path().is_file())

    def test_optional_tools_verify_install_without_starting_a_classroom(self):
        d = self.d
        for action, module, method in (("tools", d.browser, "learning_tools"),
                                       ("office", d.desktop_office, "open_office"),
                                       ("devices", d.desktop_devices, "open_devices")):
            self.assertTrue(self.window.actions[action].get_sensitive())
            with patch.object(d.family, "verified_kit", return_value={}) as check, \
                    patch.object(module, method) as launch:
                d.perform(action, print)
                check.assert_called_once()
                if action == "tools":
                    launch.assert_called_once_with(print, {})
                else:
                    launch.assert_called_once_with(print)
            self.assertFalse(d.family.has_records())

    def test_blank_and_return_options(self):
        w = self.window
        self.assertTrue(w.actions["new"].get_visible())
        self.assertTrue(w.actions["restore"].get_sensitive())
        self.assertFalse(w.actions["planner"].get_sensitive())
        self.assertFalse(w.actions["open"].get_visible())
        self.assertFalse(w.details.get_visible())
        with patch.object(w, "confirm", return_value=False):
            w.actions["new"].clicked()
        self.assertFalse(w.busy)
        self.assertFalse(self.d.family.has_records())
        with self.d.family.exclusive():
            self.d.family.pending_path().touch()
            w.idle()
            self.assertFalse(w.actions["new"].get_visible())
            self.assertTrue(w.actions["retry"].get_visible())
            self.assertFalse(w.actions["restore"].get_sensitive())
            self.d.family.pending_path().rename(self.d.family.record_path())
        w.idle()
        self.assertTrue(w.actions["open"].get_visible())
        self.assertTrue(w.actions["stop"].get_sensitive())
        self.assertFalse(w.actions["restore"].get_sensitive())
        self.assertFalse(w.actions["new"].get_visible())

    def test_role_change_escape_and_return_hide_private_details(self):
        w = self.window
        w.update({role: "fixture-" + role for role in self.d.demo.ROLES})
        self.assertTrue(w.details.get_visible())
        self.assertIn("Fictional example", w.status.get_text())
        w.reveal.clicked()
        self.assertEqual(w.password.get_text(), "fixture-learner")
        w.role.set_active(1)
        self.assertNotIn("fixture", w.password.get_text())
        w.reveal.clicked()
        self.assertEqual(w.password.get_text(), "fixture-parent")
        event = self.d.Gdk.Event.new(self.d.Gdk.EventType.KEY_PRESS)
        event.keyval = self.d.Gdk.KEY_Escape
        w.on_key(w, event)
        self.assertNotIn("fixture", w.password.get_text())
        w.update(None)
        self.assertFalse(w.details.get_visible())
        self.assertFalse(w.users)

    def test_blank_stops_after_browser_failure_and_existing_returns(self):
        d = self.d
        with patch.object(d.family, "start", return_value="empty") as start, \
                patch.object(d.browser, "family", side_effect=ValueError("Browser closed")), \
                patch.object(d.family, "stop") as stop:
            with self.assertRaisesRegex(ValueError, "Browser closed"):
                d.perform("new", print)
            start.assert_called_once_with(print, existing=False, locked=True)
            stop.assert_called_once_with(locked=True)
        with patch.object(d.family, "start", return_value="configured") as start, \
                patch.object(d.browser, "family") as session:
            d.perform("open", print)
            start.assert_called_once_with(print, existing=True, locked=True)
            session.assert_called_once_with(print, blank=False)

    def test_resource_tool_is_optional_and_opens_without_family_records(self):
        d = self.d
        self.assertTrue(self.window.actions["resources"].is_sensitive())
        with patch.object(d.family, "verified_kit") as check, patch.object(d.subprocess, "run") as run:
            d.perform("resources", lambda _: None)
            check.assert_called_once()
            self.assertEqual(run.call_args.args[0], [sys.executable, "-E", "-s", "-B",
                                                     str(d.family.ROOT / "classroom/desktop_resources.py")])
        self.assertFalse(d.family.has_records())

    def test_recovery_actions_never_pass_credentials(self):
        d = self.d
        with patch.object(d.family, "verified_kit"), patch.object(d.subprocess, "run") as run:
            for action in ("backup", "restore", "update"):
                d.perform(action, print)
                args = run.call_args.args[0]
                self.assertEqual(args, [sys.executable, "-E", "-s", "-B",
                                        str(d.family.ROOT / "classroom/recovery_ui.py"), action])

    def test_example_keeps_local_worksheet_and_feedback_links(self):
        pages = self.d.browser.example_pages(self.home)
        source = (self.home / "educator-demo.html").read_text()
        self.assertIn("Mention RC10.1", source)
        for name in ("guides/feedback", "victoria-plan", "state-review", "evidence-review"):
            path = name + ".html"
            self.assertIn(path, source)
            self.assertTrue((self.home / path).is_file())
            self.assertEqual(pages[name], (self.home / path).as_uri())

    def test_profile_isolation_and_abandoned_session_cleanup(self):
        browser = self.d.browser
        fake = self.home / "firefox"
        fake.write_text("#!/bin/sh\nexec /snap/bin/firefox")
        with patch.object(browser.shutil, "which", return_value=str(fake)):
            folder = browser.browser_folder()
            self.assertEqual(folder, self.home / "snap/firefox/common/flask-and-lamp")
            unmarked = folder / "session-not-ours"
            unmarked.mkdir()
            old = folder / "session-interrupted"
            old.mkdir(mode=0o700)
            (old / "controller.lock").touch()
            with browser.session() as session:
                self.assertFalse(old.exists())
                browser.clean_interrupted(folder)
                self.assertTrue((session / "controller.lock").exists())
            self.assertFalse(session.exists())
            self.assertTrue(unmarked.is_dir())

    def test_temporary_trust_is_separate_from_parent_planner(self):
        browser = self.d.browser
        path = self.home / "test"
        path.mkdir(mode=0o700)
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                        "-subj", "/CN=Classroom test", "-keyout", str(path / "test.key"),
                        "-out", str(path / "classroom.crt")], check=True, capture_output=True)
        with browser.session() as session:
            for trust in (False, True):
                with browser.profile(path, home_dir=session, trust=trust) as cmd:
                    self.assertIn("--no-remote", cmd)
                    profile = Path(cmd[-1])
                    self.assertEqual(profile.parent, session)
                    names = subprocess.check_output(["certutil", "-d", "sql:" + str(profile), "-L"], text=True)
                    self.assertEqual("Flask and Lamp" in names, trust)
                self.assertFalse(profile.exists())
        self.assertFalse((self.home / ".mozilla").exists())

    def test_family_planner_uses_no_demo_records_and_releases_lock(self):
        family = self.d.family
        browser = self.d.browser
        with family.exclusive(), browser.session() as session:
            family.ensure_plan()
            folder = family.record_path().parent
            for _ in range(2):
                with browser.planner(folder, redirect_home=session, family=True) as link:
                    self.assertNotIn("#", link)
                    html, = session.glob("*.html")
                    self.assertIn("127.0.0.1", html.read_text())
                self.assertFalse(html.exists())
            self.assertFalse(self.d.EXAMPLE.exists())
            self.assertEqual(family.private(folder / "parent/plan.json"), {"people": [], "lists": []})


if __name__ == "__main__":
    unittest.main()
