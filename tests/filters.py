"""Local website policy and recovery checks with fictional devices."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "parent"))
from filters import Filters, command_for, rules_for
from plans import preview, validate
from storage import save
from trial import public_line

MAC = "02:00:00:00:00:02"
TAG = "012345abcdef"
DEVICE = dict(name="Tablet", mac=MAC, ip="192.168.100.105", profile="Sam")


class FilterTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.data = Path(temp.name)
        self.filters = Filters(self.data, self.data)
        self.plan = validate(dict(
            people=[dict(name="Sam", devices=[dict(name="Tablet", mac=MAC)],
                         pauses=[], lists=["Games", "Reading"])],
            lists=[dict(name="Games", kind="block", sites=["games.example", "news.example",
                       "videos.read.games.example", "other.news.example"]),
                   dict(name="Reading", kind="allow", sites=["news.example", "read.games.example"]),
                   dict(name="Unused", kind="block", sites=["class.example"])]))
        self.record = dict(device=DEVICE, tag=TAG, enabled=True, state="active", checked=0,
                           rules=rules_for(self.plan, MAC))
        save(self.filters.path, self.record)
        save(self.data / "plan.json", self.plan)

    def test_preview_and_resolution_agree(self):
        self.assertEqual(self.record["rules"], dict(block=["games.example"], allow=["read.games.example"]))
        for domain, expected in [("play.games.example", "Blocked"), ("videos.read.games.example", "Allowed"),
                                 ("other.news.example", "Allowed"), ("class.example", "No matching")]:
            result = preview(self.plan, 0, "Mon", "12:00", domain)["result"]
            self.assertTrue(result.startswith(expected))
            self.assertNotIn("NextDNS", result)

    def test_inherited_blocks_require_narrow_device_exceptions(self):
        self.plan["lists"][0]["all"] = True
        self.plan["people"][0]["lists"] = ["Reading"]
        rules = rules_for(validate(self.plan), MAC)
        self.assertEqual(rules["inherited"], ["Games"])
        self.assertIn("news.example", rules["exceptions"])
        self.assertIn("read.games.example", rules["broad"])
        with self.assertRaisesRegex(ValueError, "wider"):
            self.filters.prepare(self.plan, MAC)
        self.plan["lists"][1]["sites"] = ["safe.games.example"]
        self.assertEqual(rules_for(self.plan, MAC)["exceptions"], ["safe.games.example"])
        self.plan["lists"][1]["all"] = True
        with self.assertRaises(ValueError):
            validate(self.plan)

    def test_key_size_and_scope(self):
        cmd = command_for(DEVICE, TAG)
        self.assertNotIn('"', cmd)
        self.assertNotIn("\\", cmd)
        self.assertIn("ip saddr " + DEVICE["ip"] + " ether saddr @clients ip daddr", cmd)
        self.assertIn("th dport 53", cmd)
        self.assertIn("timeout 90s", cmd)
        self.assertLess(len(public_line(cmd, "ssh-ed25519 " + "A"*68 + " flask-lamp-sites-" + TAG)), 3000)
        for key in [TAG + ";", "", "z"*12]:
            with self.assertRaises(ValueError):
                command_for(DEVICE, key)

    @patch("filters.filter_action")
    def test_disconnect_unconfirmed(self, action):
        action.side_effect = ValueError()
        with self.assertRaisesRegex(ValueError, "Removal unconfirmed"):
            self.filters.handle("disconnect", {}, self.plan)
        self.assertFalse(self.filters.load()["enabled"])
        action.side_effect = None
        action.return_value = "stopped-" + TAG
        self.filters.tick()
        self.assertEqual(self.filters.load()["state"], "disabled")
        self.assertTrue(all(call.args[2] == "stop" for call in action.call_args_list))

    @patch("filters.filter_action")
    def test_worker_uses_only_approved_rules(self, action):
        self.plan["lists"][0]["sites"] = ["changed.example"]
        save(self.data / "plan.json", self.plan)
        action.return_value = "active-" + TAG
        self.filters.tick()
        self.assertEqual(action.call_args.args[3], self.record["rules"])
        self.assertTrue(self.filters.status(self.plan)["changed"])
        self.plan["people"].clear()
        with self.assertRaisesRegex(ValueError, "Disconnect"):
            self.filters.guard_edit(self.plan)
        save(self.data / "plan.json", self.plan)
        action.return_value = "stopped-" + TAG
        self.filters.tick()
        self.assertFalse(self.filters.load()["enabled"])
        self.assertEqual(action.call_args.args[2], "stop")

    @patch("filters.filter_action")
    def test_missing_review_never_contacts_router(self, action):
        with self.assertRaises(ValueError):
            self.filters.handle("enable", {"token": "old"}, self.plan)
        self.plan["people"][0]["lists"] = ["Reading"]
        with self.assertRaisesRegex(ValueError, "block list"):
            self.filters.prepare(self.plan, MAC)
        action.assert_not_called()


if __name__ == "__main__":
    unittest.main()
