"""Check the offline provider contract using only fictional materials."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "classroom"))
import provider

SAMPLE = ROOT / "portal/sample-provider.json"
TOOL = ROOT / "classroom/provider.py"


class Provider(unittest.TestCase):
    def setUp(self):
        self.pack = provider.loads(SAMPLE.read_bytes())

    def test_round_trip(self):
        copy = deepcopy(self.pack)
        self.assertEqual(provider.validate(copy), self.pack)
        self.assertEqual(provider.loads(SAMPLE.read_text()), self.pack)
        self.assertEqual(provider.loads(provider.encoded(copy)), self.pack)
        copy["lessons"][0]["title"] = "Magtayo ng tulay"
        copy["lessons"][0]["instructions"] = "画一座桥。"
        self.assertEqual(provider.validate(copy), copy)

    def test_unknown_private_and_malformed_fields(self):
        for field in ("grade", "learners", "tokens", "keys", "answers", "urls", "scripts"):
            with self.assertRaises(ValueError):
                provider.validate(dict(self.pack, **{field: []}))
        for field, invalid in [("schema", True), ("schema", 1.0), ("schema", 2), ("version", "1"),
                               ("id", "../unsafe"), ("id", "Not Uppercase"), ("publisher", 1),
                               ("rights", ""), ("lessons", []), ("tutoring", "teacher"),
                               ("lessons", self.pack["lessons"] * 2)]:
            with self.assertRaises(ValueError):
                provider.validate(dict(self.pack, **{field: invalid}))
        for change in ({"student": "Fictional"}, {"assessment": [{"correct": 2}]},
                       {"materials": ["test"] * 31}, {"answers": []}, {"instructions": " "},
                       {"assessment": ["Grade: 5"]}):
            item = dict(self.pack["lessons"][0], **change)
            with self.assertRaises(ValueError):
                provider.validate(dict(self.pack, lessons=[item]))

    def test_no_active_content_or_obvious_contacts(self):
        for value in ("<img>", "https://example.invalid", "teacher@example.invalid", "www.example.invalid",
                      "Learner name: Fictional", "phone: 123", "token=fictional", "javascript:void(0)",
                      "Answer key: 3", "１２３４５６７８９", "bad\x00", "invisible\u202ecode"):
            with self.subTest(value=value), self.assertRaises(ValueError) as rejected:
                provider.validate(dict(self.pack, tutoring=[value]))
            self.assertNotIn(value, str(rejected.exception))

    def test_limits(self):
        for raw in (b"\xff", "{", '{"id":1,"id":2}', b" " * (provider.MAX_BYTES + 1),
                    "[" * 2000 + "]" * 2000, b"[]", None, '{"value":"a","value":"b"}'):
            with self.assertRaises(ValueError):
                provider.loads(raw)
        large = [dict(self.pack["lessons"][0], id=f"item-{i}", instructions="x"*4000) for i in range(35)]
        with self.assertRaises(ValueError):
            provider.validate(dict(self.pack, lessons=large))

    def test_cli_and_private_guide(self):
        def run(*args, ok=True):
            result = subprocess.run([sys.executable, TOOL, *args], capture_output=True)
            self.assertEqual(result.returncode == 0, ok, result.stderr)
            return result.stdout

        with tempfile.TemporaryDirectory() as work:
            output, draft, guide = [Path(work) / name for name in ("pack.json", "answers.json", "guide.html")]
            run("build", SAMPLE, output)
            self.assertEqual(provider.loads(output.read_bytes()), self.pack)
            self.assertIn(b"Paper bridges", run("inspect", output))
            run("build", SAMPLE, output, ok=False)
            run("template", output, draft)
            self.assertEqual(draft.stat().st_mode & 0o777, 0o600)
            run("guide", output, draft, guide, ok=False)
            self.assertFalse(guide.exists())
            answers = json.loads(draft.read_bytes())
            for key, notes in answers["answers"].items():
                answers["answers"][key] = ["Private <idea>" for note in notes]
            draft.write_text(json.dumps(answers))
            run("guide", output, draft, guide)
            self.assertEqual(guide.stat().st_mode & 0o777, 0o600)
            self.assertEqual(guide.read_text().count("Private &lt;idea&gt;"), 4)
            self.assertNotIn("Private", output.read_text())
            with self.assertRaises(ValueError):
                provider.loads(draft.read_bytes())
            edited = deepcopy(self.pack)
            edited["lessons"][0]["assessment"].reverse()
            with self.assertRaises(ValueError):
                provider.guide(edited, answers)
            with self.assertRaises(ValueError):
                provider.guide(self.pack, dict(answers, answers={}))
            # The tool refuses private output anywhere in a checkout.
            (Path(work) / ".git").mkdir()
            run("template", output, Path(work) / "hidden.json", ok=False)
            self.assertFalse((Path(work) / "hidden.json").exists())


if __name__ == "__main__":
    unittest.main()
