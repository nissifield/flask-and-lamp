"""Tiny fictional archives. Rebuild the manifest and checksum after each mutation."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import portable_rights as review
from portable_rights import portable
from rights_register import check_decoder, DECODER_SHA256, entries, LICENCES


def digest(data):
    return sha256(data).hexdigest()


def image(arch="amd64", extra=False, damaged=False):
    files = {"oci-layout": b'{"imageLayoutVersion":"1.0.0"}'}

    def blob(data):
        name = digest(data)
        files["blobs/sha256/" + name] = data
        return dict(digest="sha256:" + name, size=len(data))

    config = blob(json.dumps(dict(os="linux", architecture=arch)).encode())
    layer = blob(b"test layer")
    manifest = blob(json.dumps(dict(config=config, layers=[layer])).encode())
    files["index.json"] = json.dumps(dict(manifests=[manifest])).encode()
    if extra:
        blob(b"unlisted")
    if damaged:
        files["blobs/sha256/" + digest(b"test layer")] = b"other data"
    result = BytesIO()
    with tarfile.open(fileobj=result, mode="w") as archive:
        for name, data in files.items():
            member = tarfile.TarInfo(name)
            member.size = len(data)
            archive.addfile(member, BytesIO(data))
    return config["digest"][7:], result.getvalue()


class PortableReview(unittest.TestCase):
    def setUp(self):
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.zip = Path(self.folder.name) / "test.zip"
        self.tracked = {name: name.encode() for name in review.CREDITS}
        self.tracked.update({name: (portable.ROOT / name).read_bytes() for name in LICENCES})
        self.tracked["README.md"] = b"example"
        identity, archive = image()
        self.images = {s: dict(id=identity, pin=repo + "@sha256:" + "a" * 64) for s, repo in portable.REPOS.items()}
        pins = [item["pin"] for item in self.images.values()]
        self.source = dict(revision="b" * 40, images=pins, archives={}, media={}, pdf_fonts={})
        self.tracked["compose.yaml"] = "".join("    image: " + pin + "\n" for pin in pins).encode()
        self.files = {**self.tracked, **{portable.archive_name(s): archive for s in self.images}}
        self.files["compose.yaml"] = f'    image: "{identity}"\n    pull_policy: never\n'.encode() * len(pins)

    def check(self, revision=None, extra=False):
        def git(command, *args):
            if command == "ls-tree":
                return "\0".join(self.tracked).encode()
            return self.tracked[args[-1].split(":", 1)[1]]

        manifest = dict(format=portable.FORMAT, revision=revision or self.source["revision"],
                        architecture="amd64", images=self.images,
                        files={name: digest(data) for name, data in self.files.items()})
        with ZipFile(self.zip, "w") as bundle:
            bundle.writestr(portable.PREFIX + "portable.json", json.dumps(manifest))
            for name, data in self.files.items():
                bundle.writestr(portable.PREFIX + name, data)
            if extra:
                bundle.writestr("extra.txt", b"example")
        with patch.object(review, "git", git):
            return review.review(self.zip, portable.checksum(self.zip), self.source)

    def test_inventory(self):
        report = self.check()
        self.assertEqual(report["members"].keys(), self.files.keys() | {"portable.json"})
        self.assertEqual(report["members"]["README.md"]["group"], "documentation")
        self.assertEqual(report["containers"]["portable-images/portal.tar"]["layers"][0]["size"], 10)
        self.assertIn("pending", report["status"])

    def test_offline_guide_links(self):
        def add(name, data):
            self.files[name] = self.tracked[name] = data

        add("docs/start-here.html", b'<a href="setup.md">Setup</a><a href="#help" id="help">Help</a>')
        add("docs/setup.md", b"[Back](start-here.html) [Web](https://example.invalid) [More](demo/)")
        add("docs/demo/README.md", b"example")
        self.check()
        for name, data in (("docs/setup.md", b"[Workflow](../.github/workflows/check.yml)"),
                           ("docs/start-here.html", b'<a href="missing.md">Missing</a>'),
                           ("docs/start-here.html", b'<a href="#missing">Missing</a>')):
            with self.subTest(name=name, data=data), self.assertRaisesRegex(ValueError, "Missing offline"):
                with patch.dict(self.tracked, {name: data}), patch.dict(self.files, {name: data}):
                    self.check()

    def test_missing_notice(self):
        for name in LICENCES:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "missing or added"):
                del self.files[name]
                self.check()
            self.files[name] = self.tracked[name]

    def test_changed_licence_in_kit_and_checkout(self):
        for name in ("LICENSE", "LICENSES/CC-BY-SA-4.0.txt"):
            original = self.tracked[name]
            self.files[name] = original[:80]
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "differs from reviewed source"):
                self.check()
            self.tracked[name] = self.files[name]
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "changed licence text"):
                self.check()
            self.tracked[name] = self.files[name] = original

    def test_truncated_decoder_notice_in_kit_and_checkout(self):
        # The attribution header alone used to pass even without the licence.
        name = "android/NOTICE"
        self.files[name] = self.tracked[name] = self.tracked[name].split(b"\n\n")[0]
        with self.assertRaisesRegex(ValueError, "changed licence text in android/NOTICE"):
            self.check()

    def test_changed_decoder_source_and_pin(self):
        build = (portable.ROOT / "android/build.sh").read_text()
        route = entries((portable.ROOT / "docs/rights-register.md").read_text())["decoder"]["route"]
        check_decoder(build, route)
        with self.assertRaisesRegex(ValueError, "changed QR decoder"):
            check_decoder(build, route.replace("3.5.3", "3.5.4"))
        for bad in (build.replace("core-3.5.3.jar", "core-3.5.4.jar"),
                    build.replace(DECODER_SHA256, "b" * 64)):
            with self.assertRaisesRegex(ValueError, "changed QR decoder"):
                check_decoder(bad, route)

    def test_unclassified_binary(self):
        self.tracked["new.jar"] = self.files["new.jar"] = b"example"
        with self.assertRaisesRegex(ValueError, "unclassified"):
            self.check()

    def test_revision_and_extra_member(self):
        with self.assertRaisesRegex(ValueError, "revision"):
            self.check(revision="c" * 40)
        with self.assertRaisesRegex(ValueError, "file lists differ"):
            self.check(extra=True)

    def test_wrong_checksum_or_pin(self):
        self.check()
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            review.review(self.zip, "0" * 64, self.source)
        self.images["portal"]["pin"] = portable.REPOS["portal"] + "@sha256:" + "d" * 64
        with self.assertRaisesRegex(ValueError, "original image pins"):
            self.check()

    def test_changed_compose(self):
        self.files["compose.yaml"] += b"# surprise"
        with self.assertRaisesRegex(ValueError, "compose.yaml"):
            self.check()

    def test_images(self):
        for args, error in [({"damaged": True}, "changed image blob"), ({"extra": True}, "unreferenced"),
                            ({"arch": "arm64"}, "processor")]:
            with self.subTest(args=args), self.assertRaisesRegex(ValueError, error):
                self.files["portable-images/portal.tar"] = image(**args)[1]
                self.check()


if __name__ == "__main__":
    unittest.main()
