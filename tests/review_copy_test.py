"""Exercise the actual source snapshot and reject mixed review files."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import warnings
from zipfile import ZipFile

import review_copy as review


class ReviewCopy(unittest.TestCase):
    def test_committed_source(self):
        revision = review.git("rev-parse", "HEAD").decode().strip()
        with TemporaryDirectory() as temp:
            folder = Path(temp) / "review"
            review.write(folder, review.snapshot(revision))
            review.check(folder, review.snapshot(revision))
            with ZipFile(folder / "source.zip") as archive:
                self.assertIsNone(archive.testzip())
                paths = review.git("ls-tree", "-rz", "--name-only", revision).decode().split("\0")[:-1]
                self.assertEqual(archive.namelist(), ["flask-and-lamp/" + path for path in paths])
                self.assertIn("flask-and-lamp/docs/start-here.html", archive.namelist())
                self.assertTrue(archive.getinfo("flask-and-lamp/android/build.sh").external_attr >> 16 & 0o111)
            with self.assertRaises(FileExistsError):
                review.write(folder, {})
            with self.assertRaises(ValueError):
                review.snapshot("0" * 40)

    def test_mixed_or_changed_files(self):
        stream = BytesIO()
        with ZipFile(stream, "w") as archive:
            archive.writestr("sheet", "first")
        original = stream.getvalue()
        with warnings.catch_warnings(), ZipFile(stream, "a") as archive:
            warnings.simplefilter("ignore", UserWarning)
            archive.writestr("sheet", "duplicate")
        with TemporaryDirectory() as temp:
            folder = Path(temp) / "review"
            files = {"source.zip": original, "inventory.json": b"one", "REVIEW.txt": b"guide",
                     "SHA256SUMS": b"trusted"}
            review.write(folder, files)
            review.check(folder, files)
            for name, data in (("source.zip", stream.getvalue()), ("source.zip", original[:-1]),
                               ("inventory.json", b"two"), ("REVIEW.txt", b"other"), ("SHA256SUMS", b"changed")):
                with self.subTest(name=name):
                    (folder / name).write_bytes(data)
                    with self.assertRaises(ValueError):
                        review.check(folder, files)
                    (folder / name).write_bytes(files[name])
            extra = folder / "local-note"
            extra.touch()
            with self.assertRaises(ValueError):
                review.check(folder, files)
            extra.unlink()
            (folder / "source.zip").unlink()
            with self.assertRaises(ValueError):
                review.check(folder, files)
            (folder / "source.zip").symlink_to(folder / "inventory.json")
            with self.assertRaises(ValueError):
                review.check(folder, files)

    def test_unsupported_tree_entries(self):
        for path in (b"120000 blob abc\tlink", b"160000 commit abc\tmodule", b"100644 blob abc\t../outside"):
            with patch.object(review, "git", return_value=path + b"\0"), self.assertRaises(ValueError):
                review.source_zip("unused")


if __name__ == "__main__":
    unittest.main()
