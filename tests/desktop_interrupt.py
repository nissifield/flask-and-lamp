"""Check recovery interruption boundaries in a disposable home."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classroom"))
import desktop_import as marker
import desktop_family as family


class Interrupted(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        context = patch.dict(os.environ, HOME=home.name)
        context.start()
        self.addCleanup(context.stop)
        self.lock = family.exclusive()
        self.lock.__enter__()
        self.addCleanup(self.lock.__exit__, None, None, None)

    def test_first_write_guards_against_a_second_import(self):
        marker.begin()
        self.assertTrue(family.restore_pending())
        self.assertTrue(family.has_records())
        path = family.restore_path()
        self.assertEqual(path.read_bytes(), b"")
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        with self.assertRaises(FileExistsError):
            marker.begin()
        with self.assertRaisesRegex(ValueError, "restore did not finish"):
            family.state()
        with self.assertRaisesRegex(ValueError, "restore did not finish"):
            family.start(locked=True)

    def test_partial_records_cannot_be_adopted(self):
        marker.begin()
        plan = family.record_path().parent / "parent/plan.json"
        plan.parent.mkdir()
        plan.write_text("fictional original")
        with self.assertRaisesRegex(ValueError, "restore did not finish"):
            family.start(existing=True, locked=True)
        self.assertEqual(plan.read_text(), "fictional original")
        self.assertTrue(family.restore_pending())

    def test_completion_clears_only_the_warning(self):
        marker.begin()
        family.record_path().write_text("verified")
        marker.complete()
        self.assertFalse(family.restore_pending())
        self.assertTrue(family.has_records())
        self.assertEqual(family.record_path().read_text(), "verified")

    def test_invalid_marker_blocks_import(self):
        family.restore_path().symlink_to("missing")
        self.assertTrue(family.restore_pending())
        with self.assertRaises(FileExistsError):
            marker.begin()


if __name__ == "__main__":
    unittest.main()
