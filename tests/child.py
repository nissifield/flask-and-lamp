"""My Lamp and parent permissions, native LAN gateway and time requests with invented records."""
from pathlib import Path
from contextlib import ExitStack
import json
import secrets
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "parent"))
from child_access import arm, decide, handle
from pairings import Pairings
from storage import save

MAC = "02:00:00:00:00:12"
IP = "192.168.4.24"
NOW = 1800000000
TAG = "123456abcdef"


class Child(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name)
        self.week = self.data / "schedule.json"
        self.device = dict(mac=MAC, ip=IP, name="Tablet", profile="Reader")
        self.record = dict(device=self.device, tag=TAG, enabled=True, zone="UTC", pauses=[],
                           checked=NOW, state="released", pause_until=0, allow_until=0)
        sample = dict(date="2027-01-02", kind="Paper", ref="Private edition", status="Reviewed", score=0,
                      note="Private note", feedback="Private feedback", next="Redo the map",
                      role="Parent", followup="2027-01-06",
                      declaration=dict(use="Unsure", contribution="Private contribution",
                                       description="Private source", links=[
                                           dict(label="Private citation", url="https://expired.invalid/brief")]))
        goal = dict(task="Private goal", target="2027-01-02", stage="Practising", records=[sample])
        activity = dict(name="Reader", task="Private outing", material="Private item", day=0, mode="Outing",
                        optional=False, done=False, minutes=30)
        pack = json.loads((Path(__file__).resolve().parents[1] / "portal/sample-provider.json").read_text())
        self.plan = dict(providers=[pack], people=[dict(name="Reader", devices=[dict(mac=MAC, name="Tablet")],
                                      pauses=[], lists=[], goals=[goal])], lists=[],
                         week=dict(start="2027-01-02", days=[0], review=0, tasks=[activity]))
        save(self.week, self.record)
        save(self.data / "plan.json", self.plan)
        save(self.data / "filters.json", dict(device=self.device, tag=TAG, enabled=True, state="active",
             checked=NOW, rules=dict(hagezi=True, block=["games.example"], allow=[])))
        self.token = secrets.token_hex(32)
        self.now = NOW
        self.leases = dict(devices={MAC:dict(ip=IP)})
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.router = stack.enter_context(patch("schedule.schedule_action", return_value="released-" + TAG))
        stack.enter_context(patch("child_access.fetch_leases", return_value=self.leases))
        stack.enter_context(patch("child_access.time.time", side_effect=lambda:self.now))
        for name in ("child_access.timer_running","schedule.timer_running"):
            stack.enter_context(patch(name, return_value=True))
        self.controls = Pairings(self.data, self.data)
        arm(self.data, IP)
        self.call("pair")

    def call(self, action="status"):
        return handle(self.data, IP, action, self.token)

    def pause(self):
        self.record.update(state="paused", pause_until=NOW+1800)
        save(self.week, self.record)
        state = self.call("request")
        self.assertEqual(state["request"], "pending")
        self.assertFalse(state["can_request"])
        self.assertEqual(state["next"], NOW+1800)
        request = self.controls.status(self.plan)["weekly"][0]["time_request"]
        return dict(mac=MAC, tag=TAG, id=request["id"])

    def test_minimal_scope(self):
        result = self.call("request")
        self.assertEqual(result, dict(now=NOW, state="available", next=None, request="none", can_request=False))
        for key in (MAC, IP, "Reader", "Private goal", "Private note", "Private edition", "Private feedback",
                    "Private contribution", "Private source", "Private citation", "expired.invalid", "Unsure",
                    "Private outing", "Private item", "paper-bridges", "Example Learning Club", "games.example", self.token, TAG):
            self.assertNotIn(key, json.dumps(result))
        self.assertNotIn(self.token, self.week.with_suffix(".child").read_text())
        for peer, action, token in [(IP,"pair",self.token), ("192.168.4.25","status",self.token),
                                    (IP,"approve",self.token), (IP,"status","f"*64)]:
            with self.assertRaises(ValueError):
                handle(self.data, peer, action, token)
        arm(self.data, IP, revoke=True)
        with self.assertRaises(ValueError):
            self.call()
        self.router.assert_not_called()

    def test_tailnet_requires_existing_unique_pairing(self):
        def remote(action="status", token=self.token):
            return handle(self.data, "100.64.1.9", action, token, remote=True)
        self.assertEqual(remote(), self.call())
        with self.assertRaises(ValueError):
            remote("pair")
        with self.assertRaises(ValueError):
            remote(token="a"*64)
        self.record.update(state="paused", pause_until=NOW+1800)
        save(self.week, self.record)
        self.assertEqual(remote("request")["request"], "pending")
        self.assertEqual(self.call()["request"], "pending")
        other = self.data / "schedule-deadbeef1000.json"
        save(other, dict(self.record, tag="deadbeef1000", device=dict(self.device, ip="192.168.4.36")))
        save(other.with_suffix(".child"), dict(json.loads(self.week.with_suffix(".child").read_text()),
                                              tag="deadbeef1000", ip="192.168.4.36"))
        with self.assertRaises(ValueError):
            remote()
        other.with_suffix(".child").unlink()
        arm(self.data, IP, revoke=True)
        with self.assertRaises(ValueError):
            remote()
        arm(self.data, IP)
        with self.assertRaises(ValueError):
            remote("pair")
        self.assertEqual(self.call("pair"), remote())

    def test_request_countdown_does_not_renew_or_expose_parent_controls(self):
        args = self.pause()
        self.assertEqual(self.call()["request_seconds"], 900)
        self.now += 60
        status = self.call("request")
        self.assertEqual(status, dict(now=self.now, state="paused", next=NOW+1800, request="pending",
                                      request_seconds=840, can_request=False))
        self.assertNotIn(args["id"], json.dumps(status))
        self.now += 839
        self.assertEqual(self.call()["request_seconds"], 1)
        self.now += 1
        self.assertNotIn("request_seconds", self.call())
        self.assertFalse(self.call()["can_request"])  # The pause is no longer confirmed.
        self.router.assert_not_called()

    def test_one_pending_and_approval(self):
        args = self.pause()
        self.call("request")
        self.assertEqual(self.controls.status(self.plan)["weekly"][0]["time_request"]["id"], args["id"])
        for change in (dict(tag="other"), dict(id="old"), dict(mac="other")):
            with self.assertRaises(ValueError):
                decide(self.controls,"approve",dict(args, **change),self.plan)
        self.router.assert_not_called()
        result = decide(self.controls,"approve",args,self.plan)
        self.assertNotIn("time_request",result["weekly"][0])
        self.assertEqual(result["weekly"][0]["allow_until"],NOW+1800)
        self.assertEqual(self.call()["state"],"available")
        self.assertEqual(self.call()["request"],"approved")
        self.assertEqual(self.call()["request_seconds"], 1800)
        self.assertNotIn("filter", self.call())
        self.assertTrue(result["sites"][0]["hagezi"])
        self.assertEqual(self.router.call_args.args[-1],"resume")
        with self.assertRaises(ValueError):
            decide(self.controls,"approve",args,self.plan)

    def test_decline_and_expiry(self):
        args = self.pause()
        decide(self.controls,"decline",args,self.plan)
        self.assertEqual(self.call()["request"],"declined")
        self.assertFalse(self.call()["can_request"])
        self.assertEqual(self.call()["state"],"paused")
        self.assertEqual(self.call()["request_seconds"], 300)
        self.now += 300
        self.assertNotIn("request_seconds", self.call())
        self.assertEqual(self.call()["state"],"unknown")
        self.record.update(checked=self.now)
        args = self.pause()
        self.now += 901
        with self.assertRaises(ValueError):
            decide(self.controls,"approve",args,self.plan)
        self.assertNotIn("time_request",self.controls.status(self.plan)["weekly"][0])
        self.router.assert_not_called()

    def test_upcoming_schedule(self):
        from datetime import datetime,timezone
        self.now = int(datetime(2026,12,27,18,40,tzinfo=timezone.utc).timestamp())
        self.record.update(checked=self.now, pauses=[dict(days="daily", start="19:00", end="20:00")])
        save(self.week, self.record)
        self.assertEqual(self.call()["next"],self.now+1200)
        self.assertTrue(self.call()["can_request"])
        self.call("request")
        request = self.controls.status(self.plan)["weekly"][0]["time_request"]
        decide(self.controls,"approve",dict(mac=MAC, tag=TAG,id=request["id"]),self.plan)
        self.assertEqual(self.call()["next"],self.now+3000)
        self.assertEqual(self.call()["request_seconds"], 3000)
        self.now += 1200
        self.assertEqual(self.call()["request_seconds"], 1800)
        self.now += 1800
        self.assertNotIn("request_seconds", self.call())

    def test_lease_change_and_failed_release(self):
        args = self.pause()
        self.leases["devices"][MAC]["ip"] = "192.168.4.22"
        with self.assertRaises(ValueError):
            decide(self.controls,"approve",args,self.plan)
        self.router.assert_not_called()
        self.leases["devices"][MAC]["ip"] = IP
        self.router.side_effect = [ValueError(), "paused-" + TAG]
        with self.assertRaises(ValueError):
            decide(self.controls,"approve",args,self.plan)
        self.assertEqual(self.call()["state"],"paused")
        self.assertEqual(self.call()["request"],"pending")

    def test_revoked_or_expired_pairing(self):
        arm(self.data, IP, revoke=True)
        arm(self.data, IP)
        self.now += 91
        with self.assertRaises(ValueError):
            self.call("pair")


if __name__ == "__main__":
    unittest.main()
