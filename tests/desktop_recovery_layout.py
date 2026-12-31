"""Exercise recovery controls and messages on a disposable GTK display at both scales."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classroom"))
from recovery_ui import Atk, FAIL, GLib, Gtk, TITLES, Window, actions


def layout():
    # Wait for the next allocation, including wrapped text and the scrollbar.
    loop = GLib.MainLoop()
    GLib.timeout_add(40, loop.quit)
    loop.run()


class RecoveryLayout(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        env = patch.dict(os.environ, HOME=home.name)
        env.start()
        self.addCleanup(env.stop)
        Gtk.Settings.get_default().set_property("gtk-enable-animations", False)

    def assert_visible(self, window, widget):
        x, y = widget.translate_coordinates(window, 0, 0)
        width, height = window.get_size()
        self.assertGreaterEqual(min(x, y), 0)
        self.assertLessEqual(x + widget.get_allocated_width(), width)
        self.assertLessEqual(y + widget.get_allocated_height(), height)

    def traverse(self, window, direction):
        scroll = window.get_child()
        visited = set()
        while scroll.child_focus(direction):
            item = window.get_focus()
            self.assertIsNotNone(item)
            self.assertNotIn(item, visited)
            self.assert_visible(window, item)
            visited.add(item)
        return visited

    def check_mode(self, mode, interrupted=False):
        if interrupted:
            marker = actions.family.restore_path()
            marker.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            marker.touch()
        window = Window(mode)
        self.addCleanup(window.destroy)
        window.show_all()
        layout()
        monitor = window.get_display().get_primary_monitor() or window.get_display().get_monitor(0)
        bounds = monitor.get_workarea()
        width, height = window.get_size()
        self.assertLessEqual(width, bounds.width)
        self.assertLessEqual(height, bounds.height)
        title = window.box.get_children()[0]
        title.grab_focus()
        # Under bare Xvfb the native file chooser needs a focused toplevel.
        for _ in range(25):
            if title.has_focus():
                break
            window.get_window().focus(0)
            layout()
        self.assertTrue(title.has_focus())
        self.assert_visible(window, title)
        controls = {window.status}
        controls.update(button for button in window.buttons.get_children() if button.is_sensitive())
        if mode != "update":
            controls.update((window.earlier, window.size))
        if mode == "backup":
            controls.update((window.phrase, window.again))
        if interrupted:
            self.assertFalse(window.primary.is_sensitive())
            self.assertTrue(window.warning.is_visible())
            self.assertEqual(window.warning.get_accessible().get_role(), Atk.Role.ALERT)
            controls.add(window.warning)
        else:
            self.assertTrue(window.primary.is_sensitive())
        forward = self.traverse(window, Gtk.DirectionType.TAB_FORWARD)
        self.assertTrue(controls <= forward)
        self.assertTrue(any(item.is_ancestor(window.first) for item in forward))
        if mode != "update":
            self.assertTrue(any(item.is_ancestor(window.second) for item in forward))
        last = window.buttons.get_children()[-1]
        last.grab_focus()
        backward = self.traverse(window, Gtk.DirectionType.TAB_BACKWARD)
        self.assertTrue(controls - {last} <= backward)
        self.assertIn(title, backward)
        # A progress update can grow while the status already has focus.
        for message in ("Checking…", FAIL):
            window.report(message)
            layout()
            self.assertTrue(window.status.is_focus())
            self.assert_visible(window, window.status)
            self.assertEqual(window.status.get_accessible().get_name(), message)

    def test_all_modes(self):
        for mode in TITLES:
            with self.subTest(mode=mode):
                self.check_mode(mode)

    def test_interrupted_restore(self):
        self.check_mode("restore", interrupted=True)


if __name__ == "__main__":
    unittest.main()
