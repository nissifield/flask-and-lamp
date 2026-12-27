"""Device selection, key scope and migration in an isolated planner home."""
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "parent"))
from control import filter_command
from pairings import Pairings
from schedule import Weekly
from storage import save
from trial import public_line

ONE = "02:00:00:00:00:01"
TWO = "02:00:00:00:00:02"


class PairingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.data = Path(temp.name)
        self.work = self.data / "session"
        self.work.mkdir(mode=0o700)
        (self.data / "router").mkdir(mode=0o700)
        self.plan = dict(people=[dict(name="Sam", lists=["Games"], pauses=[],
                                     devices=[dict(mac=ONE, name="Tablet"), dict(mac=TWO, name="Phone")])],
                         lists=[dict(kind="block", name="Games", sites=["games.example"])])
        save(self.data / "plan.json", self.plan)
        self.controls = Pairings(self.data, self.work)
        self.ips = {ONE: "192.168.3.100", TWO: "192.168.3.101"}
        self.tags = {}
        for name, fake in (("schedule.target", self.target), ("filters.target", self.target),
                           ("schedule.timer_running", lambda: True), ("schedule.schedule_action", self.week),
                           ("filters.filter_action", self.sites)):
            patcher = patch(name, fake)
            patcher.start()
            self.addCleanup(patcher.stop)

    def target(self, _, plan, mac):
        return dict(mac=mac, ip=self.ips[mac], profile="Sam", name="Tablet" if mac == ONE else "Phone")

    def week(self, router, key, action):
        tag = self.tags[key.read_bytes()]
        if action == "check":
            return f"ready-{tag} Etc/UTC {int(time.time())} +0000"
        return ("released-" if action == "resume" else "paused-") + tag

    def sites(self, router, key, action, rules):
        return {"check": "ready-", "renew": "active-", "stop": "stopped-"}[action] + self.tags[key.read_bytes()]

    def request(self, kind, action, **args):
        return self.controls.handle(kind, action, args, self.plan)

    def prepare(self, kind, mac, paired):
        result = self.request(kind, "prepare", mac=mac, pair_both=paired)
        control = self.controls.pending[2]
        if result["line"]:
            self.tags[control.temp.read_bytes()] = result["tag"]
        return result

    def enroll(self, kind, mac, paired=True):
        request = self.prepare(kind, mac, paired)
        token = self.request(kind, "verify", mac=mac)["token"]
        self.request(kind, "enable", mac=mac, token=token)
        return request

    def test_only_explicit_opt_in_adds_weekly_commands(self):
        device = dict(ip="192.168.100.254", mac=ONE)
        single = filter_command(device, "123456abcdef")
        shared = filter_command(device, "123456abcdef", paired=True)
        self.assertNotIn("lamp-week-", single)
        self.assertIn("lamp-week-renew", shared)
        self.assertIn("lamp-sites-renew", shared)
        self.assertIn("ip saddr " + device["ip"], shared)
        self.assertNotIn('"', shared)
        self.assertNotIn("\\", shared)
        line = public_line(shared, "ssh-ed25519 " + "A" * 68 + " flask-lamp-device-123456abcdef")
        self.assertLess(len(line), 3000)

    def test_review_and_cancellation_are_bound_to_one_address(self):
        request = self.prepare("weekly", ONE, True)
        self.assertTrue(request["paired"])
        with self.assertRaises(ValueError):
            self.request("weekly", "verify", mac=TWO)
        token = self.request("weekly", "verify", mac=ONE)["token"]
        for action in ("enable", "cancel"):
            with self.assertRaises(ValueError):
                self.request("weekly", action, mac=TWO, token=token)
        with self.assertRaises(ValueError):
            self.request("sites", "enable", mac=ONE, token=token)
        self.request("weekly", "cancel", mac=ONE)
        self.assertEqual(list(self.work.iterdir()), [])
        self.assertEqual(self.controls.status(self.plan), dict(weekly=[], sites=[]))

    def test_separate_pairings_stay_separate(self):
        week = self.enroll("weekly", ONE, paired=False)
        sites = self.enroll("sites", ONE, paired=True)
        self.assertNotEqual(week["tag"], sites["tag"])
        self.assertNotIn("lamp-sites-", week["line"])
        self.assertNotIn("lamp-week-", sites["line"])
        self.assertFalse(week["paired"] or sites["paired"])

    def test_cancel_reused_key_and_refuse_changed_ip(self):
        sites = self.enroll("sites", ONE)
        key = self.controls.devices["sites"][ONE].key
        self.assertIsNone(self.prepare("weekly", ONE, False)["line"])
        self.request("weekly", "cancel", mac=ONE)
        self.assertTrue(key.exists())
        self.assertEqual(list(self.work.iterdir()), [])
        self.ips[ONE] = "192.168.3.240"
        with self.assertRaisesRegex(ValueError, "address changed"):
            self.prepare("weekly", ONE, False)
        self.assertEqual(self.controls.status(self.plan)["sites"][0]["tag"], sites["tag"])

    def test_no_ambiguous_or_stale_mutations_after_restart(self):
        first = self.enroll("weekly", ONE)
        other = self.enroll("weekly", TWO)
        self.controls = Pairings(self.data, self.work)
        self.assertEqual(len(self.controls.status(self.plan)["weekly"]), 2)
        for action in ("pause", "allow", "disable", "disconnect"):
            for args in ({}, {"mac": ONE}, {"mac": TWO, "tag": first["tag"]}):
                with self.assertRaises(ValueError):
                    self.request("weekly", action, **args)
        self.request("weekly", "disconnect", mac=ONE, tag=first["tag"])
        self.assertFalse((self.data / "schedule.json").exists())
        self.controls = Pairings(self.data, self.work)
        self.assertEqual(len(list(Weekly.existing(self.data))), 1)
        self.controls.guard_trial(ONE)
        with self.assertRaises(ValueError):
            self.controls.guard_trial(TWO)
        with self.assertRaises(ValueError):
            self.controls.guard_edit(dict(people=[]))
        self.assertEqual(self.request("weekly", "pause", mac=TWO, tag=other["tag"])["state"], "paused")

    def test_legacy_record_preserves_single_control_scope(self):
        old = self.enroll("weekly", ONE, paired=False)
        control = self.controls.devices["weekly"][ONE]
        record = control.load()
        record.pop("paired")
        save(control.path, record)
        self.controls = Pairings(self.data, self.work)
        self.assertEqual(self.request("weekly", "status")["tag"], old["tag"])
        self.assertIsNotNone(self.prepare("sites", ONE, True)["line"])
        self.request("sites", "cancel")
        self.assertTrue(self.request("weekly", "disconnect")["confirmed"])

    def test_shared_port_reserved_before_dns_activation(self):
        with patch("control.secrets.token_hex", side_effect=["000000000001", "000000002711", "000000000002"]):
            first = self.enroll("weekly", ONE)
            second = self.enroll("sites", TWO)
        self.assertNotEqual(int(first["tag"], 16) % 10000, int(second["tag"], 16) % 10000)


if __name__ == "__main__":
    unittest.main()
