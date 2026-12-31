"""Exercise the actual source snapshot and reject mixed review files."""
from io import BytesIO
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import warnings
from zipfile import ZipFile, ZipInfo

import review_copy as review
from preview_links import PROJECT, RAW, check_page, valid_tag


class ReviewCopy(unittest.TestCase):
    def test_homepage_preview(self):
        tag = "family-preview-rc8"
        text = (f"# Preview RC8\n[Download RC8 (ZIP)]({PROJECT}/archive/refs/tags/{tag}.zip)\n"
                f"[Notes]({PROJECT}/releases/tag/{tag})\n## Recovery\n"
                f"[RC6 rollback]({PROJECT}/blob/{tag}/guide.md#back-to-rc6)\n"
                f"[Kit]({RAW}/{tag}/kit.zip)")

        def check(body):
            return check_page("README.md", body, tag, {"guide.md", "kit.zip"})

        self.assertEqual(check(text), 4)
        for old, new in (("Preview RC8", "Preview RC7"), ("Download RC8", "Download RC7"),
                         (tag + ".zip", "family-preview-rc7.zip"), ("guide.md", "gone.md"),
                         (tag + "/kit", "family-preview-rc7/kit"), ("tag/" + tag, "tag/old")):
            with self.subTest(change=old), self.assertRaises(ValueError):
                check(text.replace(old, new))

    def test_patch_release_links(self):
        for suffix in ("8", "9.1", "9.1.1"):
            self.assertTrue(valid_tag("family-preview-rc" + suffix))
        for suffix in ("", "0", "9.", "9..1", "9.1.1-dev", "9.1.1.1"):
            self.assertFalse(valid_tag("family-preview-rc" + suffix))
        tag = "family-preview-rc9.1.1"
        text = (f"# Preview RC9.1.1\n[Download RC9.1.1 (ZIP)]({PROJECT}/archive/refs/tags/{tag}.zip)\n"
                f"[Notes]({PROJECT}/releases/tag/{tag})\n"
                f"[Ubuntu]({PROJECT}/releases/download/{tag}/flask-and-lamp-rc9.1.1-ubuntu24.04-amd64.deb)")
        self.assertEqual(check_page("README.md", text, tag, set()), 3)
        for part in ("/download/family-preview-rc9.1.1", "lamp-rc9.1.1"):
            with self.subTest(part=part), self.assertRaises(ValueError):
                check_page("README.md", text.replace(part, part[:-2]), tag, set())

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

    def test_release_command(self):
        revision = review.git("rev-parse", "HEAD").decode().strip()
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            record = review.snapshot(revision)["inventory.json"]
            (folder / "inventory.json").write_bytes(record)
            (folder / "SHA256SUMS").write_text(review.sha256(record).hexdigest() + "  inventory.json\n")
            review.git("archive", "--format=zip", "--prefix=flask-and-lamp-test/",
                       "--output=" + str(folder / "source.zip"), revision)
            command = [sys.executable, "-B", review.__file__, "check-release", temp, "--revision", revision]
            result = subprocess.check_output(command, text=True)
            self.assertIn("inventory and checksum match " + revision, result)
            self.assertNotIn("Review copy matches", result)

    def test_release_files(self):
        revision = "a" * 40
        with TemporaryDirectory() as temp:
            root = Path(temp)
            prefix = "flask-and-lamp-family-preview-rc7/"

            def archive(path, folder, entries, comment=revision):
                with warnings.catch_warnings(), ZipFile(path, "w") as z:
                    warnings.simplefilter("ignore", UserWarning)
                    z.comment = comment.encode()
                    if folder == prefix:
                        info = ZipInfo(folder)
                        info.external_attr = 0o40755 << 16
                        z.writestr(info, b"")
                    for name, mode, data in entries:
                        info = ZipInfo(folder + name)
                        info.external_attr = mode << 16
                        z.writestr(info, data)

            page = ("page", 0o100644, b"example")
            run = ("run", 0o100755, b"demo")
            source = BytesIO()
            archive(source, "flask-and-lamp/", [page, run])
            files = {"source.zip": source.getvalue(), "inventory.json": b"test"}
            record = root / "inventory.json"
            record.write_bytes(files["inventory.json"])
            checksum = root / "SHA256SUMS"
            checksum.write_text(review.sha256(b"test").hexdigest() + "  inventory.json\n")
            public = root / "source.zip"
            archive(public, prefix, [run, page])
            self.assertEqual(review.check_release(root, files, revision), 2)
            for path in (record, checksum):
                saved = path.read_bytes()
                path.write_bytes(b"other")
                with self.assertRaises(ValueError):
                    review.check_release(root, files, revision)
                path.write_bytes(saved)
            archive(public, prefix, [run, page], comment="b" * 40)
            with self.assertRaises(ValueError):
                review.check_release(root, files, revision)
            for entries in ([page], [page, run, run], [page, run, ("../extra", 0o100644, b"")],
                            [page, ("run", 0o100644, b"demo")], [page, ("run", 0o120755, b"demo")],
                            [page, ("run", 0o100755, b"edit")]):
                with self.subTest(entries=entries), self.assertRaises(ValueError):
                    archive(public, prefix, entries)
                    review.check_release(root, files, revision)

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
