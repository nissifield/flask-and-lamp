"""Exercise reviewed, signed resource selection entirely with temporary local files."""
from datetime import timedelta
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from free_source_fixture import LICENCE, NOTICE, REPO, ROOT, add_pack, create, free, provider, sign, signing_key


class Resources(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.source, self.trust = create(self.base)
        self.output = self.base / "Resources"
        self.pack = self.source / "paper-bridges.json"
        self.catalogue = self.source / free.CATALOGUE
        self.approval = self.trust / REPO / "approval.json"

    def build(self, *ids, expected=None):
        return free.build(self.source, ids or ["paper-bridges"], self.output,
                          expected=expected, trust=self.trust)

    def verify(self):
        return free.inspect_bundle(self.output, trust=self.trust)

    def update_catalogue(self, cat):
        self.catalogue.write_bytes(provider.encoded(cat))

    def test_eligibility_before_any_payload_or_output(self):
        cat = json.loads(self.catalogue.read_bytes())
        offer, = cat["items"]
        exclusions = [dict(access=a) for a in ("paid", "subscriber", "members-only", "trial", "purchased",
                                                "signed-in", "unknown", None, "")]
        exclusions += [dict(licence="unknown"), dict(redistribute=False), dict(redistribute=1),
                       dict(dependencies=["private"]), dict(price=1)]
        entries = [dict(offer, **change) for change in exclusions]
        entries.append({k: v for k, v in offer.items() if k != "redistribute"})
        for entry in entries:
            for items in ([entry], [offer, dict(entry, id="other")]):
                self.update_catalogue(dict(cat, items=items))
                with self.subTest(items=len(items), access=entry.get("access")), \
                        patch.object(free, "_read", wraps=free._read) as read, \
                        patch.object(free.tempfile, "TemporaryDirectory") as staged:
                    with self.assertRaises(ValueError):
                        self.build()
                    self.assertEqual([call.args[0] for call in read.call_args_list], [self.catalogue])
                    staged.assert_not_called()
                    self.assertFalse(self.output.exists())

    def test_cannot_forge_approval_or_use_expired_review(self):
        self.build()
        original = self.approval.read_bytes()
        for change in ({"fingerprint": "0" * 40}, {"repository": "different"}, {"revision": "2.0.0"},
                       {"key_sha256": "0" * 64}, {"expires": free._today().isoformat()},
                       {"expires": (free._today() + timedelta(days=91)).isoformat()},
                       {"from": (free._today() + timedelta(days=1)).isoformat()}):
            info = json.loads(original)
            info.update(change)
            self.approval.write_bytes(provider.encoded(info))
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.verify()
        self.approval.unlink()
        with self.assertRaisesRegex(ValueError, "independent"):
            self.verify()

    def test_both_pins_and_real_signature_required(self):
        self.build()
        path = self.output / free.SIGNATURE
        path.write_bytes(b"not a detached signature")
        info = json.loads(self.approval.read_bytes())
        info["signature_sha256"] = free._sha(path.read_bytes())
        self.approval.write_bytes(provider.encoded(info))
        with self.assertRaisesRegex(ValueError, "publisher signature"):
            self.verify()

    def test_validly_signed_changed_revision_needs_new_review(self):
        preview = free.inspect_source(self.source, trust=self.trust)
        self.catalogue.unlink()
        (self.source / free.SIGNATURE).unlink()
        add_pack(self.source, version="1.1.0")
        digest = free.catalogue(self.source, REPO, "1.1.0", LICENCE, NOTICE)
        with signing_key() as (key, fpr, gpg):
            sign(gpg, self.source)
            with self.assertRaisesRegex(ValueError, "differs from"):
                self.build()
            self.trust = self.base / "new-approval"
            self.trust.mkdir()
            free.approve(self.source, self.trust, key, fpr, digest,
                         (free._today() + timedelta(days=3)).isoformat())
        with self.assertRaisesRegex(ValueError, "review changed"):
            self.build(expected=preview)
        self.assertFalse(self.output.exists())
        self.assertEqual(self.build()["revision"], "1.1.0")

    def test_reject_changed_terms_missing_and_unlisted_files(self):
        original = self.pack.read_bytes()
        self.pack.write_bytes(original.replace(b"Free access", b"Paid access"))
        with self.assertRaisesRegex(ValueError, "changed"):
            self.build()
        self.pack.unlink()
        with self.assertRaisesRegex(ValueError, "missing"):
            self.build()
        self.pack.write_bytes(original)
        extra = self.source / "credentials.txt"
        extra.write_text("fictional")
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            self.build()
        extra.unlink()
        os.link(self.pack, self.base / "alias")
        with self.assertRaisesRegex(ValueError, "Links"):
            self.build()
        self.pack.unlink()
        self.pack.symlink_to(self.base / "alias")
        with self.assertRaisesRegex(ValueError, "links"):
            self.build()
        self.assertFalse(self.output.exists())

    def test_atomic_failure_and_no_overwrite(self):
        with patch.object(free, "inspect_bundle", side_effect=OSError("No space")):
            with self.assertRaises(OSError):
                self.build()
        self.assertEqual(set(self.base.iterdir()), {self.source, self.trust})
        self.output.mkdir()
        old = self.output / "keep"
        old.write_text("existing")
        with self.assertRaisesRegex(ValueError, "Existing"):
            self.build()
        self.assertEqual(old.read_text(), "existing")
        for path in [self.source / "extra", self.trust / "extra"]:
            with self.assertRaisesRegex(ValueError, "separate"):
                free.build(self.source, ["paper-bridges"], path, trust=self.trust)

    def test_collection_inventory_exclusion_and_receipt(self):
        self.catalogue.unlink()
        (self.source / free.SIGNATURE).unlink()
        add_pack(self.source, name="sample-collection")
        self.trust = self.base / "review"
        self.trust.mkdir()
        digest = free.catalogue(self.source, REPO, "1.1.0", LICENCE, NOTICE)
        with signing_key() as (key, fpr, gpg):
            sign(gpg, self.source)
            free.approve(self.source, self.trust, key, fpr, digest,
                         (free._today() + timedelta(days=4)).isoformat())
        old = self.pack.read_bytes()
        self.pack.write_bytes(b"unexpected change")
        with self.assertRaisesRegex(ValueError, "changed"):
            self.build("bridge-workshop")
        self.pack.write_bytes(old)
        receipt = self.build("bridge-workshop")
        self.assertFalse((self.output / self.pack.name).exists())
        shutil.rmtree(self.source)
        self.assertEqual(self.verify(), receipt)
        self.assertEqual(receipt["excluded"], ["paper-bridges"])
        item, = receipt["items"]
        self.assertEqual(item["notice"], NOTICE)
        self.assertEqual(item["licence"], LICENCE)
        self.assertEqual(len(provider.load_public(item["text"])["units"]), 2)
        path = self.output / free.RECEIPT
        path.write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "receipt"):
            self.verify()

    def test_bundled_content_digest_and_extras_checked(self):
        self.build()
        extra = self.output / "unlisted.json"
        extra.write_text("{}")
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            self.verify()
        extra.unlink()
        (self.output / self.pack.name).write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "changed"):
            self.verify()

    def test_cannot_sweep_in_a_library_or_trust_from_the_source(self):
        with self.assertRaisesRegex(ValueError, "separate"):
            free.inspect_source(self.source, trust=self.source)
        with self.assertRaisesRegex(ValueError, "distinct"):
            free.build(self.source, [], self.output, trust=self.trust)
        with self.assertRaisesRegex(ValueError, "distinct"):
            self.build("../private")
        with self.assertRaisesRegex(ValueError, "distinct"):
            self.build("paper-bridges", "paper-bridges")

    def test_publisher_requires_explicit_consistent_terms(self):
        folder = self.base / "new"
        folder.mkdir()
        pack = add_pack(folder)
        item = json.loads(pack.read_bytes())
        item["rights"] = "No redistribution."
        pack.write_bytes(provider.encoded(item))
        with self.assertRaisesRegex(ValueError, "redistribution"):
            free.catalogue(folder, REPO, "1.0.0", LICENCE, NOTICE)

    def test_publisher_can_retry_after_failed_catalogue_flush(self):
        folder = self.base / "new"
        folder.mkdir()
        pack = add_pack(folder)
        with patch.object(os, "fsync", side_effect=OSError("No space")), self.assertRaises(OSError):
            free.catalogue(folder, REPO, "1.0.0", LICENCE, NOTICE)
        self.assertEqual(list(folder.iterdir()), [pack])
        free.catalogue(folder, REPO, "1.0.0", LICENCE, NOTICE)
        with self.assertRaises(FileExistsError):
            free._save(folder / free.CATALOGUE, b"replacement")
        self.assertEqual((folder / free.CATALOGUE).read_bytes(), self.catalogue.read_bytes())

    def test_reviewer_cannot_publish_a_combined_secret_and_public_key_export(self):
        trust = self.base / "independent-review"
        trust.mkdir()
        (self.source / free.SIGNATURE).unlink()
        with signing_key() as (key, fpr, gpg):
            sign(gpg, self.source)
            key.write_bytes(key.read_bytes() + gpg("--export-secret-keys", fpr))
            with self.assertRaisesRegex(ValueError, "public key"):
                free.approve(self.source, trust, key, fpr, free._sha(self.catalogue.read_bytes()),
                             (free._today() + timedelta(days=3)).isoformat())
        self.assertEqual(list(trust.iterdir()), [])

    def test_cli_clean_account_requires_separate_trust(self):
        tool = [sys.executable, "-B", str(ROOT / "classroom/free_sources.py")]
        env = dict(os.environ, HOME=str(self.base))
        with patch.dict(os.environ, env):
            run = subprocess.run([*tool, "inspect", self.source], capture_output=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn(b"No independent local approval", run.stderr)
            free.default_trust().parent.mkdir(parents=True)
            self.trust.rename(free.default_trust())
            for args in [("inspect", self.source), ("build", self.source, self.output, "paper-bridges"),
                         ("verify", self.output)]:
                response = subprocess.run([*tool, *args], capture_output=True, check=True)
                self.assertIn(NOTICE.encode(), response.stdout)


if __name__ == "__main__":
    unittest.main()
