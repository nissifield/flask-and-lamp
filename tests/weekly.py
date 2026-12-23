"""Weekly planner checks with fictional leases, clocks and temporary state."""
from datetime import datetime
from pathlib import Path
import json
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "parent"))
from schedule import Weekly, command_for, due, next_change, zone_from_check
from storage import save

ZONE = "Australia/Melbourne"
MAC = "02:00:00:00:00:45"
DEVICE = dict(mac=MAC, ip="192.168.4.45", name="Tablet", profile="Sam")
TAG = "123456abcdef"


def clock(local, fold=0):
    return datetime.fromisoformat(local).replace(tzinfo=ZoneInfo(ZONE), fold=fold).timestamp()


def record(days="weekdays", start="20:00", end="07:00"):
    return dict(enabled=True, allow_until=0, zone=ZONE, tag=TAG, state="released", checked=0,
                device=DEVICE, pauses=[dict(days=days, start=start, end=end)])


class Calendar(unittest.TestCase):
    def test_week_boundaries(self):
        for at, expected in [("2026-12-25T19:59", False), ("2026-12-25T20:00", True),
                             ("2026-12-26T06:59", True), ("2026-12-26T07:00", False),
                             ("2026-12-28T06:59", False)]:
            self.assertEqual(due(record(), clock(at)), expected)
        self.assertTrue(due(record("weekends"), clock("2026-12-28T06:59")))
        self.assertFalse(due(record(end="00:00"), clock("2026-12-26T00:00")))

    def test_clocks_change(self):
        # Both occurrences of 02:30 on the autumn transition follow the wall clock.
        early, late = [clock("2026-04-05T02:30", fold) for fold in (0, 1)]
        self.assertEqual(late - early, 3600)
        rule = record("daily", "02:00", "03:00")
        self.assertTrue(due(rule, early) and due(rule, late))
        # Spring advances directly from 01:59 to 03:00.
        spring = clock("2026-10-04T01:59")
        self.assertFalse(due(rule, spring) or due(rule, spring + 60))

    def test_next_change(self):
        rule = record()
        start = int(clock("2026-12-25T22:00"))
        self.assertEqual(next_change(rule, start), dict(at=clock("2026-12-26T07:00"), pause=False))
        self.assertEqual(next_change(dict(rule, allow_until=start + 1755), start),
                         dict(at=start + 1800, pause=True))
        self.assertIsNone(next_change(dict(rule, enabled=False), start))

    def test_extra_time(self):
        start = clock("2026-12-25T20:00")
        rule = dict(record(), allow_until=start + 1800)
        self.assertFalse(due(rule, start + 1799))
        self.assertTrue(due(rule, start + 1800))
        self.assertFalse(due(dict(rule, enabled=False), start + 1800))

    def test_manual_deadline_and_overlapping_hours(self):
        start = int(clock("2026-12-25T19:46")) + 6
        manual = dict(record(), pauses=[], pause_until=start + 1800)
        self.assertTrue(due(manual, start + 1799))
        self.assertFalse(due(manual, start + 1800))
        self.assertEqual(next_change(manual, start), dict(at=start + 1800, pause=False))
        self.assertIsNone(next_change(manual, start + 1800))
        combined = dict(record(), pause_until=start + 1800)
        self.assertEqual(next_change(combined, start), dict(at=clock("2026-12-26T07:00"), pause=False))

    def test_wrong_clock_or_untrusted_reply(self):
        now = int(time.time())
        self.assertEqual(zone_from_check(f"ready-{TAG} Etc/UTC {now} +0000", TAG), "Etc/UTC")
        for reply in [f"ready-{TAG} Etc/UTC {now} +0400", f"ready-{TAG} Etc/UTC {now-120} +0000",
                      "incomplete", f"ready-other Etc/UTC {now} +0000", f"ready-{TAG} Unknown {now} +0000"]:
            with self.assertRaises(ValueError):
                zone_from_check(reply, TAG)

    def test_only_numeric_target_fields_enter_the_rule(self):
        line = command_for(DEVICE, TAG)
        self.assertIn("timeout 90s", line)
        self.assertNotIn(DEVICE["profile"], line)
        self.assertNotIn(DEVICE["name"], line)
        for field in ("mac", "ip"):
            with self.assertRaises(ValueError):
                command_for({**DEVICE, field: "invalid input"}, TAG)
        with self.assertRaises(ValueError):
            command_for(DEVICE, "bad tag")


class Worker(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.data = Path(d.name)
        self.s = Weekly(self.data, self.data)
        self.plan = dict(people=[dict(name="Sam", devices=[dict(mac=MAC, name="Tablet")],
                                      pauses=record()["pauses"], lists=[])], lists=[])
        save(self.data / "plan.json", self.plan)
        save(self.s.path, record())

    @patch("schedule.target", return_value=DEVICE)
    @patch("schedule.timer_running", return_value=True)
    @patch("schedule.schedule_action")
    def test_manual_resume_and_expiry_across_worker_restarts(self, action, timer, target):
        save(self.s.path, dict(record(), pauses=[]))
        action.side_effect = [f"paused-{TAG}", f"released-{TAG}", f"paused-{TAG}",
                              f"paused-{TAG}", f"released-{TAG}"]
        start = int(clock("2026-12-25T20:07")) + 9
        with patch("schedule.time.time", return_value=start):
            for resume_early in (True, False):
                state = self.s.handle("pause", dict(tag=TAG), self.plan)
                self.assertEqual(state["pause_until"], start + 1800)
                with self.assertRaises(ValueError):
                    self.s.handle("pause", dict(tag=TAG), self.plan)
                if resume_early:
                    state = self.s.handle("allow", {}, self.plan)
                    self.assertEqual((state["state"], state["pause_until"], state["allow_until"]),
                                     ("released", 0, 0))
        for after in (1799, 1800, 1830):
            with patch("schedule.time.time", return_value=start + after):
                Weekly(self.data).tick()
        self.assertEqual(self.s.load()["state"], "released")
        self.assertEqual([c.args[-1] for c in action.call_args_list],
                         ["renew", "resume", "renew", "renew", "resume"])

    @patch("schedule.target", return_value=DEVICE)
    @patch("schedule.timer_running", return_value=True)
    @patch("schedule.schedule_action")
    def test_refuse_stale_manual_request(self, action, timer, target):
        with self.assertRaises(ValueError):
            self.s.handle("pause", dict(tag="other"), self.plan)
        target.assert_not_called()
        target.return_value = dict(DEVICE, ip="192.168.4.46")
        with self.assertRaises(ValueError):
            self.s.handle("pause", dict(tag=TAG), self.plan)
        target.return_value = DEVICE
        timer.return_value = False
        with self.assertRaises(ValueError):
            self.s.handle("pause", dict(tag=TAG), self.plan)
        save(self.s.path, dict(record(), enabled=False))
        with self.assertRaises(ValueError):
            self.s.handle("pause", dict(tag=TAG), self.plan)
        action.assert_not_called()

    @patch("schedule.target", return_value=DEVICE)
    @patch("schedule.timer_running", return_value=True)
    @patch("schedule.schedule_action")
    def test_failed_manual_start_does_not_arm_retry_or_cancel_extra_time(self, action, timer, target):
        start = int(clock("2026-12-25T21:00"))
        save(self.s.path, dict(record(), allow_until=start + 900))
        action.side_effect = [ValueError(), f"released-{TAG}", f"released-{TAG}"]
        with patch("schedule.time.time", return_value=start):
            state = self.s.handle("pause", dict(tag=TAG), self.plan)
            self.assertFalse(state["due"])
            self.assertEqual(state["allow_until"], start + 900)
            Weekly(self.data).tick()
        self.assertEqual([c.args[-1] for c in action.call_args_list], ["renew", "resume", "resume"])

    @patch("schedule.target", return_value=DEVICE)
    @patch("schedule.timer_running", return_value=True)
    @patch("schedule.schedule_action")
    def test_manual_pairing_leaves_weekly_draft_unapplied(self, action, timer, target):
        now = int(clock("2026-12-25T20:01"))
        action.side_effect = [f"ready-{TAG} Etc/UTC {now} +0000"] * 2 + [f"released-{TAG}"]
        with patch("schedule.time.time", return_value=now):
            review = self.s.handle("prepare", dict(mac=MAC, manual_only=True), self.plan)
            self.assertEqual(review["pauses"], [])
            self.assertEqual(len(self.plan["people"][0]["pauses"]), 1)
            check = self.s.verify(self.plan)
            self.assertFalse(check["starts_paused"])
            self.s.enable(self.plan, check["token"])
            self.assertEqual(self.s.load()["pauses"], [])
            self.assertEqual([c.args[-1] for c in action.call_args_list], ["check", "check", "resume"])

    def test_missing_confirmation_and_edit(self):
        with self.assertRaises(ValueError):
            self.s.enable(self.plan, "invalid")
        with self.assertRaises(ValueError):
            self.s.guard_edit(dict(people=[]))
        self.plan["people"][0]["pauses"].clear()
        self.s.guard_edit(self.plan)
        self.assertEqual(len(self.s.load()["pauses"]), 1)

    @patch("schedule.schedule_action")
    def test_restart_during_pause_and_release(self, action):
        action.side_effect = [f"paused-{TAG}", f"paused-{TAG}", f"released-{TAG}"]
        for at in ("2026-12-25T20:00", "2026-12-25T20:01", "2026-12-26T07:00", "2026-12-26T07:01"):
            with patch("schedule.time.time", return_value=clock(at)):
                Weekly(self.data).tick()
        self.assertEqual([c.args[-1] for c in action.call_args_list], ["renew", "renew", "resume"])
        self.assertEqual(self.s.load()["state"], "released")

    @patch("schedule.schedule_action")
    def test_missing_assignment_stops_renewals(self, action):
        save(self.data / "plan.json", dict(people=[], lists=[]))
        action.return_value = f"released-{TAG}"
        self.s.tick()
        self.s.tick()
        self.assertFalse(self.s.load()["enabled"])
        self.assertEqual([c.args[-1] for c in action.call_args_list], ["resume"])

    @patch("schedule.schedule_action")
    def test_timeout_and_recovery(self, action):
        action.side_effect = [ValueError(), ValueError(), f"released-{TAG}"]
        self.s.sync(self.s.load(), clock("2026-12-25T20:00"))
        self.assertEqual(self.s.load()["state"], "unknown")
        self.s.handle("disable", {}, self.plan)
        self.assertFalse(self.s.load()["enabled"])
        self.assertEqual(self.s.load()["state"], "released")

    @patch("schedule.schedule_action")
    def test_rollback_on_bad_response(self, action):
        action.side_effect = ["unexpected", f"released-{TAG}"]
        self.s.sync(self.s.load(), clock("2026-12-25T20:00"))
        self.assertEqual(self.s.load()["state"], "skipped")


if __name__ == "__main__":
    unittest.main()
