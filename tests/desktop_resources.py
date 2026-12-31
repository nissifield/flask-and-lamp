"""Exercise the desktop resource flow with an isolated account and existing demo material."""
import fcntl
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "classroom"))

import desktop_resources as ui
import free_source_fixture as fixture
from desktop_resources import Gtk, family, free_sources, bundle_import


def settle(condition=lambda: True):
    end = time.monotonic() + 30
    while time.monotonic() < end:
        while Gtk.events_pending():
            Gtk.main_iteration()
        if condition():
            return
        time.sleep(.02)
    raise AssertionError("The window did not finish the operation.")


class ResourceTest(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.home = Path(root.name)
        self.enterContext(patch.dict(os.environ, HOME=str(self.home), GSETTINGS_BACKEND="memory",
                                    XDG_DATA_HOME=str(self.home / "data"), XDG_CONFIG_HOME=str(self.home / "config"),
                                    XDG_CACHE_HOME=str(self.home / "cache")))
        self.plan = family.record_path().parent / "parent/plan.json"
        self.original = dict(people=[dict(name="Alex", devices=[], lists=[], pauses=[])],
                             lists=[dict(name="Example", kind="allow", sites=["www.example.org", "example.org"])])
        self.window = ui.Window()
        self.addCleanup(self.window.destroy)

    def setup_planner(self):
        family.private_folder(self.plan.parent.parent)
        family.private_folder(self.plan.parent)
        family.record_path().touch(mode=0o600)
        bundle_import.storage.save(self.plan, self.original)
        self.enterContext(patch.object(family, "state", return_value="stopped"))

    def setup_kit(self):
        source, trust = fixture.create(self.home)
        self.enterContext(patch.object(free_sources, "default_trust", return_value=trust))
        return source

    def click(self, button):
        self.assertTrue(button.is_sensitive())
        button.clicked()
        settle(lambda: not self.window.busy)

    def select(self):
        w = self.window
        self.assertFalse(w.selected())
        self.assertFalse(w.confirm.get_sensitive())
        self.click(w.choices[0][2])
        self.assertFalse(w.confirm.get_sensitive())
        self.click(w.agree)
        self.assertTrue(w.confirm.get_sensitive())

    def test_prepare_preview_import_and_repeat(self):
        w = self.window
        source = self.setup_kit()
        drive = self.home / "USB"
        drive.mkdir()
        installer = drive / "installer"
        installer.write_text("keep")
        w.source.path.set_text(str(source))
        w.destination.path.set_text(str(drive))
        self.click(w.check)
        self.assertIn(fixture.REPO, w.status.get_text())
        self.assertIn(fixture.NOTICE, " ".join(widget.get_text() for widget in w.contents.get_children()
                                                if isinstance(widget, Gtk.Label)))
        self.assertFits()
        self.select()
        self.click(w.choices[0][2])
        self.assertFalse(w.agree.get_active())
        self.assertFalse(w.confirm.is_sensitive())
        self.select()
        self.click(w.confirm)
        self.assertIn("Created", w.status.get_text())
        self.assertEqual(installer.read_text(), "keep")
        self.assertFalse(family.has_records())
        folder, = drive.glob("Resources-*")
        self.assertTrue((folder / "receipt.json").is_file())
        w.mode.set_active(1)
        w.source.path.set_text(str(folder))
        self.click(w.check)
        self.assertFalse(w.confirm.get_visible())
        self.assertFalse(family.has_records())
        self.setup_planner()
        self.click(w.check)
        self.select()
        self.click(w.confirm)
        self.assertIn("Saved", w.status.get_text())
        saved = json.loads(self.plan.read_bytes())
        self.assertEqual(saved.pop("providers")[0]["id"], "paper-bridges")
        self.assertEqual(saved, self.original)
        self.assertEqual(self.plan.stat().st_mode & 0o077, 0)
        before = self.plan.read_bytes()
        self.click(w.check)
        self.assertFalse(w.choices)
        self.assertFalse(w.confirm.get_visible())
        shutil.rmtree(drive)
        self.assertEqual(self.plan.read_bytes(), before)

    def assertFits(self):
        w = self.window
        monitor = w.get_display().get_primary_monitor() or w.get_display().get_monitor(0)
        bounds = monitor.get_workarea()
        self.assertLessEqual(w.get_size()[0], bounds.width)
        self.assertLessEqual(w.get_size()[1], bounds.height)

    def test_failed_verification_and_media_removal(self):
        source = self.setup_kit()
        self.setup_planner()
        w = self.window
        bundle = self.home / "kit"
        free_sources.build(source, ["paper-bridges"], bundle)
        before = self.plan.read_bytes()
        w.mode.set_active(1)
        w.source.path.set_text(str(bundle))
        self.click(w.check)
        self.select()
        payload = bundle / "paper-bridges.json"
        raw = payload.read_bytes()
        payload.write_bytes(raw + b" ")
        self.click(w.confirm)
        self.assertFalse(w.confirm.get_visible())
        self.assertEqual(self.plan.read_bytes(), before)
        payload.write_bytes(raw)
        self.click(w.check)
        self.select()
        shutil.rmtree(bundle)
        self.click(w.confirm)
        self.assertFalse(w.confirm.get_visible())
        self.assertEqual(self.plan.read_bytes(), before)
        w.mode.set_active(0)
        w.source.path.set_text(str(source))
        w.destination.path.set_text(str(self.home))
        data = json.loads((source / free_sources.CATALOGUE).read_text())
        data["free_only"] = False
        (source / free_sources.CATALOGUE).write_text(json.dumps(data))
        self.click(w.check)
        self.assertIn("Mixed", w.status.get_text())
        self.assertFalse(w.confirm.get_visible())

    def test_plan_lock_write_failure_and_late_change(self):
        self.setup_planner()
        item = json.loads((ROOT / "portal/sample-provider.json").read_text())
        original = self.plan.read_bytes()
        with self.plan.with_name("lock").open("a") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(ValueError, "Close"):
                bundle_import.import_units(self.plan, [item], [])
        with patch.object(bundle_import.storage.os, "replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                bundle_import.import_units(self.plan, [item], [])
        self.assertEqual(self.plan.read_bytes(), original)
        bundle_import.import_units(self.plan, [item], [])
        current = self.plan.read_bytes()
        with self.assertRaisesRegex(ValueError, "changed"):
            bundle_import.import_units(self.plan, [item], [])
        self.assertEqual(self.plan.read_bytes(), current)

    def test_collection_corrections_and_limits(self):
        self.setup_planner()
        def units(name):
            return ui.units({"text": (ROOT / "portal" / (name + ".json")).read_text()})
        original = units("sample-collection")
        corrected = units("sample-collection-correction")
        changes = [item for item in corrected if item not in original]
        self.assertTrue(changes)
        bundle_import.import_units(self.plan, original, [])
        bundle_import.import_units(self.plan, changes, original)
        current = bundle_import.read(self.plan)["providers"]
        self.assertEqual(current, corrected)
        before = self.plan.read_bytes()
        with self.assertRaises(ValueError):
            bundle_import.import_units(self.plan, original, current)
        pack = json.loads((ROOT / "portal/sample-provider.json").read_text())
        with self.assertRaisesRegex(ValueError, "12 provider"):
            bundle_import.import_units(self.plan, [dict(pack, id=f"demo-{i}") for i in range(13)], current)
        large = [dict(pack, id=f"unit-{i}", lessons=[
            dict(pack["lessons"][0], id=f"step-{j}", instructions="z" * 4000)
            for j in range(22)]) for i in range(3)]
        with self.assertRaisesRegex(ValueError, "256 KiB"):
            bundle_import.import_units(self.plan, large, current)
        self.assertEqual(self.plan.read_bytes(), before)

    def test_revoked_approval_blocks_save_and_keeps_existing_library(self):
        self.setup_planner()
        source = self.setup_kit()
        destination = self.home / "kit"
        free_sources.build(source, ["paper-bridges"], destination)
        w = self.window
        w.mode.set_active(1)
        w.source.path.set_text(str(destination))
        self.click(w.check)
        self.select()
        before = self.plan.read_bytes()
        shutil.rmtree(self.home / "trust")
        self.click(w.confirm)
        self.assertIn("approval", w.status.get_text().lower())
        self.assertFalse(w.confirm.get_visible())
        self.assertEqual(self.plan.read_bytes(), before)

    def test_cancel_and_clear_preview(self):
        source = self.setup_kit()
        w = self.window
        w.source.path.set_text(str(source))
        w.destination.path.set_text(str(self.home))
        self.click(w.check)
        self.select()
        w.source.path.set_text("")
        self.assertFalse(w.selected())
        self.assertFalse(w.confirm.get_visible())
        self.assertFalse(family.has_records())
        self.assertFalse(list(self.home.glob("Resources-*")))


if __name__ == "__main__":
    unittest.main()
