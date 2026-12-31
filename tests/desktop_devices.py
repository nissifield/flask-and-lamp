"""Offline device helper. Run with xvfb-run at GDK_SCALE=1 and 2."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classroom"))


def setUpModule():
    # Isolate GTK before it loads. A failed regression must never change real history.
    global devices
    home = TemporaryDirectory()
    unittest.addModuleCleanup(home.cleanup)
    private = patch.dict(os.environ, HOME=home.name, GSETTINGS_BACKEND="memory",
                         XDG_DATA_HOME=home.name + "/data", XDG_CONFIG_HOME=home.name + "/config",
                         XDG_CACHE_HOME=home.name + "/cache")
    private.start()
    unittest.addModuleCleanup(private.stop)
    import desktop_devices as devices


DAY = dict(schema="my-lamp-day-1", day="2028-02-29", assessment="", feedback="Private message",
           tasks=[dict(title="First title", minutes=15), dict(title="Second 🌱", minutes=25)])


class DayFile(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "my-lamp-day.json"

    def test_private_contents_stay_out_of_summary(self):
        self.file.write_text(json.dumps(DAY))
        self.assertEqual(devices.day_summary(self.file), "Format checked · 2028-02-29 · Tasks 2 · 40 min")
        self.assertEqual(json.loads(self.file.read_text()), DAY)

    def test_planner_and_android_samples(self):
        # The browser and native export in tests/my_lamp_day.py use this same day.
        day = dict(DAY, tasks=[dict(title=t, minutes=25) for t in ("Test the bridge", "Draw the span")],
                   assessment="Explain on Thursday", feedback="Good work 🌱")
        self.file.write_text(json.dumps(day, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        self.assertEqual(devices.day_summary(self.file), "Format checked · 2028-02-29 · Tasks 2 · 50 min")
        # The Android document picker accepts arbitrary local names and trailing whitespace.
        sample = (devices.ROOT / "tests/child_device/run.sh").read_text()
        raw = next(line for line in sample.splitlines() if line.startswith('{"schema":"my-lamp-day-1"'))
        renamed = self.file.with_name("Lamp123.json")
        renamed.write_bytes((raw + "\n").encode().ljust(devices.MAX_DAY))
        self.assertEqual(devices.day_summary(renamed), "Format checked · 2028-03-07 · Tasks 1 · 5 min")

    def test_rejects_private_fields_and_invalid_data(self):
        changes = [dict(schema="unknown"), dict(name="Adult"), dict(tasks=[]), dict(day="2027-02-29"),
                   dict(feedback="a@b"), dict(assessment="www.example.org"), dict(feedback="123 456 78"),
                   dict(feedback="\u202e"), dict(feedback="\ud800"), dict(assessment="x" * 401),
                   dict(tasks=DAY["tasks"] * 31), dict(tasks=[dict(title="a", minutes=5, person="A")])]
        changes.extend(dict(tasks=[dict(title=title, minutes=minutes)]) for title, minutes in
                       (("", 1), ("  ", 1), ("x" * 161, 1), ("A", True), ("A", 0), ("A", 1441), ("A", 1.0)))
        invalid = [json.dumps(DAY | change).encode() for change in changes]
        invalid += [b"\xff", b"[" * 4000, b" " * devices.MAX_DAY + json.dumps(DAY).encode(),
                    b'{"day":"2028-02-29",' + json.dumps(DAY).encode()[1:]]
        for i, raw in enumerate(invalid):
            with self.subTest(i=i), self.assertRaises((ValueError, RecursionError)):
                self.file.write_bytes(raw)
                devices.day_summary(self.file)

    def test_rejects_symlinks_and_pipes(self):
        self.file.write_text(json.dumps(DAY))
        link = self.file.with_name("link.json")
        link.symlink_to(self.file)
        with self.assertRaises(OSError):
            devices.day_summary(link)
        fifo = self.file.with_name("pipe.json")
        os.mkfifo(fifo)
        with self.assertRaises(ValueError):
            devices.day_summary(fifo)


class DeviceWindow(unittest.TestCase):
    def setUp(self):
        self.window = devices.Window()
        self.addCleanup(self.window.destroy)

    def test_each_screen_fits(self):
        w = self.window
        monitor = w.get_display().get_primary_monitor() or w.get_display().get_monitor(0)
        bounds = monitor.get_workarea()
        for i in range(4):
            w.topic.set_active(i)
            while devices.Gtk.events_pending():
                devices.Gtk.main_iteration()
            width, height = w.get_size()
            self.assertLessEqual(width, bounds.width)
            self.assertLessEqual(height, bounds.height)
            self.assertEqual(w.scroll.get_policy()[1], devices.Gtk.PolicyType.AUTOMATIC)
            self.assertEqual(w.result.get_accessible().get_role(), devices.Atk.Role.STATUSBAR)
            w.topic.grab_focus()
            self.assertTrue(w.get_focus() is w.topic or w.get_focus().is_ancestor(w.topic))

    @patch("socket.create_connection", side_effect=AssertionError)
    @patch("subprocess.run", side_effect=AssertionError)
    def test_practice_and_setup_do_not_connect(self, process, connection):
        w = self.window
        self.assertIn("Tablet · Blocked", w.result.get_text())
        w.exception.set_active(True)
        self.assertEqual(w.result.get_text(), "")
        w.site.emit("activate")
        self.assertIn("Tablet · Allowed", w.result.get_text())
        w.pause.set_active(True)
        w.run_check.clicked()
        self.assertIn("Tablet · Internet paused", w.result.get_text())
        for role in ("Sibling", "Guest"):
            self.assertIn(role + " · No matching", w.result.get_text())
        w.site.set_text("https://example.org")
        w.run_check.clicked()
        self.assertIn("Use a domain", w.result.get_text())
        w.topic.set_active(2)
        for address in ("10.0.0.4", "172.16.2.1", "192.168.1.42"):
            w.address.set_text(address)
            w.address.emit("activate")
            self.assertEqual(w.result.get_text(), f"android/pair.sh {address}")
        for bad in ("", "8.8.8.8", "127.0.0.1", "::1", "192.168.1.42; echo", "100.64.1.1", "10.0.0.0"):
            w.address.set_text(bad)
            self.assertEqual(w.result.get_text(), "")
            w.run_check.clicked()
            self.assertNotIn("pair.sh", w.result.get_text())
        process.assert_not_called()
        connection.assert_not_called()

    def test_file_picker_and_recovery(self):
        w = self.window
        w.topic.set_active(1)
        source = Path.home() / "private-name.json"
        source.write_text(json.dumps(DAY))
        gtk, glib = devices.Gtk, devices.GLib
        self.assertEqual(glib.get_user_data_dir(), str(Path.home() / "data"))
        manager = gtk.RecentManager.get_default()
        if hasattr(w, "day_path"):
            w.day_path.set_text(str(source))
            w.run_check.clicked()
            self.assertEqual(w.day_path.get_text(), "")
        else:
            # Exercise real GTK acceptance. A local-only FileChooserDialog still
            # adds the chosen name to the user's desktop history.
            run = gtk.Dialog.run

            def select(dialog):
                chooser = next(c for c in dialog.get_content_area().get_children()
                               if isinstance(c, gtk.FileChooserWidget))
                chooser.set_filename(str(source))
                attempts = 0

                def accept():
                    nonlocal attempts
                    attempts += 1
                    if chooser.get_filename() == str(source):
                        dialog.response(gtk.ResponseType.OK)
                    elif attempts < 100:
                        return True
                    else:
                        dialog.response(gtk.ResponseType.CANCEL)
                    return False

                glib.timeout_add(25, accept)
                return run(dialog)

            with patch.object(gtk.Dialog, "run", select):
                w.run_check.clicked()
        self.assertIn("40 min", w.result.get_text())
        # Let asynchronous GTK recent-file updates finish before checking.
        glib.timeout_add(500, gtk.main_quit)
        gtk.main()
        self.assertFalse(manager.has_item(source.as_uri()))
        history = Path(glib.get_user_data_dir()) / "recently-used.xbel"
        if history.exists():
            self.assertNotIn(source.name, history.read_text())
        if not hasattr(w, "day_path"):
            with patch.object(gtk.Dialog, "run", return_value=gtk.ResponseType.CANCEL):
                w.run_check.clicked()
                self.assertEqual(w.result.get_text(), "")
        source.write_text("Private message")
        w.check_file(source)
        self.assertEqual(w.result.get_text(), "Could not check this file. Save a fresh My Lamp day "
                         "from the planner and try again.")
        w.topic.set_active(3)
        for i, hint in enumerate(("Disable filter", "Resume now", "Retry", "Stop sharing")):
            w.problem.set_active(i)
            self.assertIn(hint, w.result.get_text())


if __name__ == "__main__":
    unittest.main()
