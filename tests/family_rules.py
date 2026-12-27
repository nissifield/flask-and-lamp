"""Family schedule, permission and activity tests with synthetic data and a simulated router."""
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path
import secrets
import sys
import tempfile
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "parent"))
import child_access
from family_rules import day, remaining, report, validate_rules
from pairings import Pairings
from schedule import Weekly, due, next_change
from storage import save

ZONE = "Australia/Melbourne"
MAC = "02:00:00:00:00:54"
IP = "192.168.4.54"
TAG = "123456abcd54"
DEVICE = dict(mac=MAC, ip=IP, name="Tablet", profile="Reader")
APP = "example.puzzles"
OTHER = "example.sketch"


def instant(local, fold=0):
    return int(datetime.fromisoformat(local).replace(tzinfo=ZoneInfo(ZONE), fold=fold).timestamp())


NOON = instant("2026-12-28T12:00")
TODAY = "2026-12-28"


def period(start, end, days="weekdays"):
    return dict(start=start, end=end, days=days)


def rules(**changes):
    return dict(bedtime=None, school=None, daily=0, blocked_apps=[]) | changes


def record(**changes):
    return dict(device=DEVICE, tag=TAG, enabled=True, state="released", checked=NOON,
                zone=ZONE, pauses=[], pause_until=0, allow_until=0, family=rules(**changes))


def activity(total=35, apps=(APP,), **changes):
    return dict(day=TODAY, minutes=total, managed=True, suspended=[],
                apps=[dict(id=app, label="Fictional app", minutes=5) for app in apps]) | changes


class Calendar(unittest.TestCase):
    def test_weekday_school_and_friday_bedtime(self):
        item = record(school=period("09:00", "15:15"), bedtime=period("20:30", "07:00"))
        for at, paused in (("25T08:59", False), ("25T09:00", True), ("25T15:15", False),
                           ("25T20:30", True), ("26T06:59", True), ("26T07:00", False),
                           ("26T09:00", False), ("27T21:00", False), ("28T06:45", False)):
            with self.subTest(at=at):
                self.assertEqual(due(item, instant("2026-12-" + at)), paused)
        self.assertEqual(next_change(item, instant("2026-12-26T07:00")),
                         dict(at=instant("2026-12-28T09:00"), pause=True))

    def test_overlapping_bedtime_school_manual_and_weekly(self):
        item = record(bedtime=period("21:00", "09:15", "daily"), school=period("08:30", "15:00"))
        item.update(pauses=[period("14:59", "16:00")], pause_until=instant("2026-12-28T08:45"))
        self.assertEqual(next_change(item, instant("2026-12-28T07:00")),
                         dict(at=instant("2026-12-28T16:00"), pause=False))
        item["enabled"] = False
        self.assertFalse(due(item, NOON))
        self.assertIsNone(next_change(item, NOON))

    def test_clock_change_skips_missing_minutes_and_repeats_fold(self):
        spring = record(bedtime=period("02:15", "03:15", "weekends"))
        start = instant("2026-10-04T01:59")
        self.assertEqual(next_change(spring, start), dict(at=start + 60, pause=True))
        self.assertEqual(next_change(spring, start + 60), dict(at=start + 16 * 60, pause=False))
        autumn = record(school=period("02:15", "02:45", "weekends"))
        early, late = (instant("2026-04-05T02:15", fold) for fold in (0, 1))
        self.assertEqual(late - early, 3600)
        self.assertEqual(next_change(autumn, early), dict(at=early + 1800, pause=False))
        self.assertEqual(next_change(autumn, early + 1800), dict(at=late, pause=True))
        self.assertEqual(next_change(autumn, late), dict(at=late + 1800, pause=False))

    def test_daily_budget_resets_at_local_midnight_on_both_dst_days(self):
        for date, next_day, hours in (("2026-04-05", "2026-04-06", 25), ("2026-10-04", "2026-10-05", 23)):
            start, end = instant(date + "T00:00"), instant(next_day + "T00:00")
            self.assertEqual(end - start, hours * 3600)
            item = record(daily=60)
            self.assertEqual(day(item, end - 1), date)
            self.assertEqual(day(item, end), next_day)
            report(item, activity(59, day=date), start + 59 * 60)
            self.assertEqual(remaining(item, date), 1)
            self.assertIsNone(next_change(item, start + 59 * 60))
            report(item, activity(60, day=date), start + 3600)
            self.assertEqual(next_change(item, start + 3600), dict(at=end, pause=False))
            self.assertFalse(due(item, end))
            self.assertIsNone(remaining(item, next_day))

    def test_midnight_does_not_interrupt_bedtime(self):
        item = record(daily=60, bedtime=period("21:00", "06:30"))
        report(item, activity(62), NOON)
        self.assertEqual(remaining(item, TODAY), 0)
        self.assertEqual(next_change(item, NOON), dict(at=instant("2026-12-29T06:30"), pause=False))
        item["allow_until"] = NOON + 1800
        self.assertFalse(due(item, NOON + 1799))
        self.assertEqual(next_change(item, NOON), dict(at=NOON + 1800, pause=True))
        self.assertTrue(due(item, NOON + 1800))
        item["family"]["daily"] = 0
        self.assertIsNone(remaining(item, TODAY))
        self.assertFalse(due(item, NOON + 1800))


class Validation(unittest.TestCase):
    def test_report_bounds_and_shape(self):
        item = record()
        report(item, activity(1500, apps=()), NOON)
        previous = item["activity"]
        for invalid in (True, 1.5, -1, 1501, "1"):
            with self.assertRaises(ValueError):
                report(item, activity(invalid), NOON)
        for invalid in (activity(None), activity(extra=True), activity(managed=1),
                        activity(apps=(APP, APP)), activity(apps=("bad-id",)),
                        activity(apps=("example." + "x" * 181,)),
                        activity(apps=tuple(f"example.app{i}" for i in range(61)))):
            with self.assertRaises(ValueError):
                report(item, invalid, NOON)
        for change in (dict(label=""), dict(label="a" * 49), dict(label="a\nb"),
                       dict(minutes=True), dict(minutes=-1), dict(history=[])):
            invalid = activity()
            invalid["apps"][0].update(change)
            with self.assertRaises(ValueError):
                report(item, invalid, NOON)
        self.assertIs(item["activity"], previous)

    def test_suspension_reports_require_managed_shared_apps(self):
        item = record()
        report(item, activity(suspended=[APP]), NOON)
        for invalid in (activity(suspended=[OTHER]), activity(suspended=[APP, APP]),
                        activity(managed=False, suspended=[APP]), activity(None, (), suspended=[APP])):
            with self.assertRaises(ValueError):
                report(item, invalid, NOON)

    def test_rules_require_valid_clocks_days_minutes_and_package_lists(self):
        item = record()
        validate_rules(item, rules(daily=1440, bedtime=period("21:00", "00:00")), NOON)
        for invalid in (rules(daily=True), rules(daily=1441), rules(daily=-1), rules(unknown=[]),
                        rules(school=period("00:00", "00:00")), rules(school=period("24:00", "09:00")),
                        rules(bedtime=period(None, "06:00")), rules(school=period("09:00", "10:00", "Mon")),
                        rules(blocked_apps="example.game"), rules(blocked_apps=[APP, APP])):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate_rules(item, invalid, NOON)

    def test_app_eligibility_requires_recent_consent_and_device_management(self):
        item = record()
        choice = rules(blocked_apps=[APP])
        for summary in (None, activity(managed=False), activity(apps=(OTHER,)), activity(None, ()),
                        activity(day="2026-12-27")):
            if summary is not None:
                report(item, summary, NOON)
            with self.assertRaises(ValueError):
                validate_rules(item, choice, NOON)
        report(item, activity(), NOON)
        self.assertEqual(validate_rules(item, choice, NOON + 2700), choice)
        with self.assertRaises(ValueError):
            validate_rules(item, choice, NOON - 1)
        with self.assertRaises(ValueError):
            validate_rules(item, choice, NOON + 2701)
        self.assertEqual(validate_rules(item, rules(), NOON + 2701), rules())


class FamilyFlow(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.data = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.now = NOON
        self.plan = dict(people=[dict(name="Reader", devices=[dict(mac=MAC, name="Tablet")],
                                      lists=[], pauses=[])], lists=[])
        save(self.data / "plan.json", self.plan)
        self.week = Weekly(self.data)
        save(self.week.path, record(daily=60))
        self.controls = Pairings(self.data, self.data)
        stack.enter_context(patch("child_access.time.time", side_effect=lambda: self.now))
        stack.enter_context(patch("child_access.fetch_leases", return_value=dict(devices={MAC: dict(ip=IP)})))
        self.target = stack.enter_context(patch("schedule.target", return_value=DEVICE))
        self.timer = stack.enter_context(patch("schedule.timer_running", return_value=True))
        self.child_timer = stack.enter_context(patch("child_access.timer_running", return_value=True))
        self.router = stack.enter_context(patch("schedule.schedule_action", side_effect=lambda _, key, op:
            ("paused-" if op == "renew" else "released-") + TAG))
        self.token = secrets.token_hex(32)
        child_access.arm(self.data, IP)
        child_access.handle(self.data, IP, "pair", self.token)

    def status(self, summary=None):
        return child_access.handle(self.data, IP, "status", self.token, summary)

    def save_rules(self, updated, **changes):
        args = dict(mac=MAC, tag=TAG, previous=self.week.load()["family"], rules=updated)
        return self.controls.handle("weekly", "family", args | changes, self.plan)

    def test_exhaustion_withdrawal_and_replacement(self):
        self.assertEqual(self.status(activity(55))["remaining"], 5)
        self.router.assert_not_called()
        result = self.status(activity(60))
        self.assertEqual((result["state"], result["remaining"]), ("paused", 0))
        self.assertTrue(result["can_request"])
        self.assertEqual(result["next"], instant("2026-12-29T00:00"))
        self.assertEqual(self.status()["remaining"], 0)
        result = self.status(activity(None, ()))
        self.assertIsNone(result["remaining"])
        self.assertEqual(result["state"], "available")
        self.assertEqual(self.week.load()["activity"]["apps"], [])
        self.assertEqual([c.args[-1] for c in self.router.call_args_list], ["renew", "resume"])
        self.status(activity(5, apps=(OTHER,)))
        self.assertNotIn(APP, self.week.path.read_text())
        self.assertEqual(self.week.path.stat().st_mode & 0o777, 0o600)

    def test_withdrawal_cancels_request_when_the_only_pause_ends(self):
        self.status(activity(60))
        child_access.handle(self.data, IP, "request", self.token)
        request = self.week.load()["time_request"]
        result = self.status(activity(None, ()))
        self.assertEqual((result["state"], result["request"]), ("available", "none"))
        self.assertNotIn("time_request", self.week.status(self.plan))
        with self.assertRaises(ValueError):
            child_access.decide(self.controls, "approve", dict(tag=TAG, mac=MAC, id=request["id"]), self.plan)

    def test_reapproval_previews_preserved_daily_pause(self):
        self.status(activity(60))
        self.router.side_effect = [f"ready-{TAG} {ZONE} {self.now} +1100"] * 2 + ["paused-" + TAG]
        args = dict(mac=MAC, tag=TAG)
        self.controls.handle("weekly", "prepare", dict(args, manual_only=True), self.plan)
        review = self.controls.handle("weekly", "verify", args, self.plan)
        self.assertTrue(review["starts_paused"])
        self.assertTrue(review["preserved_family"])
        result = self.controls.handle("weekly", "enable", dict(args, token=review["token"]), self.plan)
        self.assertEqual((result["state"], result["due"], result["remaining"]), ("paused", True, 0))
        self.assertEqual(result["family"], rules(daily=60))

    def test_withdrawal_keeps_independent_school_pause(self):
        self.save_rules(rules(daily=60, school=period("09:00", "15:30")))
        self.status(activity(80))
        child_access.handle(self.data, IP, "request", self.token)
        self.router.reset_mock()
        result = self.status(activity(None, ()))
        self.assertIsNone(result["remaining"])
        self.assertEqual(result["state"], "paused")
        self.assertEqual(result["request"], "pending")
        self.assertEqual(result["next"], instant("2026-12-28T15:30"))
        self.router.assert_not_called()

    def test_daily_extra_time_and_first_tick_after_midnight(self):
        self.status(activity(60))
        result = child_access.handle(self.data, IP, "request", self.token)
        self.assertEqual(result["request"], "pending")
        request = self.week.load()["time_request"]
        child_access.decide(self.controls, "approve", dict(tag=TAG, mac=MAC, id=request["id"]), self.plan)
        result = self.status()
        self.assertEqual((result["state"], result["next"], result["remaining"]),
                         ("available", self.now + 1800, 0))
        self.now += 1800
        self.week.tick()
        self.assertEqual(self.status()["state"], "paused")
        self.now = instant("2026-12-29T00:00")
        self.assertIsNone(self.week.status(self.plan)["remaining"])
        self.assertNotIn(APP, str(self.week.status(self.plan)))
        self.week.tick()
        self.assertNotIn("activity", self.week.load())
        self.assertEqual(self.status()["state"], "available")
        self.assertIsNone(self.status(activity(70, day=TODAY))["remaining"])
        self.assertFalse(self.week.load()["activity"]["apps"])

    def test_only_a_paired_status_can_update_activity(self):
        before = self.week.path.read_bytes()
        for peer, action, token in ((IP, "request", self.token), (IP, "family", self.token),
                                    (IP, "status", secrets.token_hex(32)), ("192.168.4.55", "status", self.token)):
            with self.assertRaises(ValueError):
                child_access.handle(self.data, peer, action, token, activity(120))
        self.assertEqual(self.week.path.read_bytes(), before)
        self.router.assert_not_called()

    def test_first_save_on_existing_pairing_then_disable(self):
        legacy = self.week.load()
        del legacy["family"]
        save(self.week.path, legacy)
        self.assertNotIn("daily", self.status())
        updated = rules(daily=60)
        result = self.controls.handle("weekly", "family",
            dict(mac=MAC, tag=TAG, previous=None, rules=updated), self.plan)
        self.assertEqual(result["family"], updated)
        self.assertIsNone(result["remaining"])
        self.status(activity(61))
        self.controls.handle("weekly", "disable", dict(mac=MAC, tag=TAG), self.plan)
        result = self.status(activity(85))
        self.assertEqual(result["state"], "unknown")
        self.assertNotIn("blocked_apps", result)
        self.assertNotIn("activity", self.week.load())
        with self.assertRaises(ValueError):
            self.save_rules(rules())

    def test_parent_revalidates_device_and_previous_settings(self):
        original = self.week.path.read_bytes()
        updated = rules(school=period("09:00", "16:00"))
        for changes in (dict(tag="stale"), dict(previous=None), dict(extra=True)):
            with self.assertRaises(ValueError):
                self.save_rules(updated, **changes)
        self.timer.return_value = False
        with self.assertRaises(ValueError):
            self.save_rules(updated)
        self.timer.return_value = True
        self.target.return_value = dict(DEVICE, ip="192.168.4.55")
        with self.assertRaises(ValueError):
            self.save_rules(updated)
        self.assertEqual(self.week.path.read_bytes(), original)
        self.router.assert_not_called()

    def test_only_currently_shared_managed_apps_reach_the_child(self):
        self.status(activity(apps=(APP, OTHER)))
        self.save_rules(rules(blocked_apps=[APP, OTHER]))
        result = self.status(activity(apps=(APP,)))
        self.assertEqual(result["blocked_apps"], [APP])
        for key in ("activity", "apps", "suspended", "device", "tag", "filter", "adult", "custom"):
            self.assertNotIn(key, result)
        self.assertEqual(self.status(activity(managed=False))["blocked_apps"], [])
        self.assertEqual(self.status(activity(None, ()))["blocked_apps"], [])
        self.status(activity())
        self.now += 2701
        self.assertEqual(self.status()["blocked_apps"], [])

    def test_revoke_deletes_usage_and_app_permissions_but_preserves_hours(self):
        self.status(activity())
        bed = period("21:00", "07:00")
        self.save_rules(rules(daily=30, bedtime=bed, blocked_apps=[APP]))
        self.assertEqual(self.status()["state"], "paused")
        child_access.arm(self.data, IP, revoke=True)
        saved = self.week.load()
        self.assertEqual(saved["family"], rules(bedtime=bed))
        self.assertNotIn("activity", saved)
        with self.assertRaises(ValueError):
            self.status()
        self.week.tick()
        self.assertEqual(self.week.load()["state"], "released")

    def test_timer_outage_retains_report_without_claiming_enforcement(self):
        self.child_timer.return_value = False
        result = self.status(activity(60))
        self.assertEqual((result["state"], result["remaining"]), ("unknown", 0))
        self.assertFalse(result["can_request"])
        self.router.assert_not_called()
        self.child_timer.return_value = True
        self.week.tick()
        self.assertEqual(self.status()["state"], "paused")


if __name__ == "__main__":
    unittest.main()
