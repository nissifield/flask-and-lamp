"""No external requests. Verify NextDNS payloads, review controls and browser sign-out."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "parent"))
from nextdns import Client, Publisher
from plans import validate


def household():
    return validate(dict(people=[dict(name="Sam", devices=[dict(name="Toy", mac="02:00:00:00:00:15")],
                                      lists=["Games", "Exceptions"], pauses=[])],
                         lists=[dict(name="Games", kind="block", sites=["games.example", "PLAY.example"]),
                                dict(name="Exceptions", kind="allow", sites=["read.games.example"])]))


class Account:
    def __init__(self):
        self.profiles = {"abcdef": dict(id="abcdef", name="Household", allowlist=[], denylist=[])}
        self.writes = []

    def request(self, method, path, data=None):
        if method == "POST":
            assert path == "/profiles"
            assert data["settings"]["logs"]["enabled"] is False
            assert "Sam" not in str(data) and "02:00" not in str(data)
            self.writes.append(deepcopy(data))
            self.profiles["abc123"] = dict(**data, id="abc123", role="owner")
            return dict(id="abc123", name=data["name"], role="owner")
        assert path == "/profiles/abc123"
        if method == "PATCH":
            assert set(data) == {"allowlist", "denylist"}
            self.writes.append(deepcopy(data))
            self.profiles["abc123"].update(data)
        else:
            assert method == "GET"
            return deepcopy(self.profiles["abc123"])


class DNS(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name)
        self.plan = household()
        self.account = Account()
        self.pub = Publisher(self.data, self.account)

    def publish(self):
        review = self.pub.review(self.plan, 0)
        self.pub.publish(review["token"])

    def test_preview_no_key(self):
        publisher = Publisher(self.data)
        review = publisher.review(self.plan, 0)
        self.assertIsNone(review["token"])
        self.assertEqual(review["overlap"], ["read.games.example"])
        self.assertEqual(review["counts"], dict(allowlist=1, denylist=2))
        with self.assertRaises(ValueError):
            publisher.publish(None)

    def test_isolation_undo_and_unlink(self):
        original = deepcopy(self.account.profiles["abcdef"])
        self.publish()
        self.assertEqual(self.pub.file.stat().st_mode & 0o777, 0o600)
        self.pub = Publisher(self.data, self.account)
        self.plan["people"][0]["lists"] = ["Games"]
        self.publish()
        review = self.pub.review(self.plan, 0, undo=True)
        self.assertEqual(review["changes"]["allowlist"]["add"], ["read.games.example"])
        self.pub.publish(review["token"])
        self.assertEqual(self.account.profiles["abc123"]["allowlist"], [{"id": "read.games.example", "active": True}])
        self.assertEqual(self.account.profiles["abcdef"], original)
        with self.assertRaises(ValueError):
            self.pub.guard_edit(dict(people=[]))
        self.pub.handle("unlink", dict(owner="Sam", profile="abc123"), self.plan)
        self.pub.guard_edit(dict(people=[]))
        self.assertIn("abc123", self.account.profiles)
        self.assertEqual(len(self.account.writes), 3)

    def test_stale_or_replayed(self):
        a = self.pub.review(self.plan, 0)
        self.pub.guard_edit(self.plan)
        with self.assertRaises(ValueError):
            self.pub.publish(a["token"])
        b = self.pub.review(self.plan, 0)
        with patch("nextdns.time.monotonic", return_value=1e20), self.assertRaises(ValueError):
            self.pub.publish(b["token"])
        self.assertFalse(self.account.writes)
        c = self.pub.review(self.plan, 0)
        self.pub.publish(c["token"])
        with self.assertRaises(ValueError):
            self.pub.publish(c["token"])
        self.assertEqual(len(self.account.writes), 1)

    def test_outside_edits(self):
        self.publish()
        self.plan["people"][0]["lists"] = []
        for item in [dict(id="elsewhere.example", active=True), dict(id="disabled.example", active=False)]:
            self.account.profiles["abc123"]["allowlist"].append(item)
            with self.assertRaisesRegex(ValueError, "outside edits"):
                self.publish()
            self.account.profiles["abc123"]["allowlist"].pop()
        self.assertEqual(len(self.account.writes), 1)

    def test_limits(self):
        self.plan["lists"][0]["sites"] = [f"a{i}.example" for i in range(5001)]
        with self.assertRaisesRegex(ValueError, "5,000"):
            self.pub.review(self.plan, 0)
        self.plan["lists"][0]["sites"] = [("x"*60+".")*3 + f"a{i}.example" for i in range(5000)]
        with self.assertRaisesRegex(ValueError, "1 MiB"):
            self.pub.review(self.plan, 0)

    @patch("nextdns.HTTPSConnection")
    def test_transport(self, cls):
        c = Client("dummy-only")
        conn = cls.return_value
        reply = conn.getresponse.return_value
        reply.status = 200
        reply.read.return_value = b'{"data":{"id":"abc123"}}'
        self.assertEqual(c.request("GET", "/profiles/abc123"), {"id": "abc123"})
        cls.assert_called_with("api.nextdns.io", timeout=8)
        self.assertEqual(conn.request.call_args.args[3]["X-Api-Key"], "dummy-only")
        reply.status = 204
        self.assertIsNone(c.request("PATCH", "/profiles/abc123", {}))
        for status in (200, 301, 403, 429, 500):
            reply.status = status
            reply.read.return_value = b'{"errors":[{"code":"duplicate","detail":"dummy-only"}]}'
            with self.assertRaises(ValueError) as failed:
                c.request("POST", "/profiles", {})
            self.assertNotIn("dummy-only", str(failed.exception))

    def test_browser(self):
        from playwright.sync_api import sync_playwright, expect
        home = self.data
        private = home / ".local/share/flask-and-lamp/parent"
        private.mkdir(parents=True, mode=0o700)
        (private / "plan.json").write_text(json.dumps(self.plan))
        script = """import sys
sys.path.insert(0,'tests')
from dns import Account
import dashboard
dashboard.serve(0, Account())
"""
        server = subprocess.Popen([sys.executable, "-c", script], env=dict(os.environ, HOME=str(home)),
                                  cwd=ROOT, stdout=subprocess.PIPE, text=True)
        try:
            server.stdout.readline()
            url = server.stdout.readline().strip()
            self.assertTrue(url.startswith("http://127.0.0.1:"))
            with sync_playwright() as pw:
                browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
                page = browser.new_page()
                errors, destinations = [], []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("request", lambda r: destinations.append(r.url))
                page.goto(url)
                page.click("#dns-review")
                expect(page.locator("#dns-diff")).to_contain_text("Check exceptions")
                expect(page.locator("#dns-publish")).to_be_disabled()
                page.check("#dns-check")
                page.click("#dns-publish")
                expect(page.locator("#dns-status")).to_contain_text("Verified on NextDNS")
                expect(page.locator("#dns-map")).to_contain_text("02:00:00:00:00:15=abc123")
                page.click("#dns-verify")
                expect(page.locator("#dns-status")).to_contain_text("confirmed")
                page.click("#dns-close")
                # Hold the save so a fast click cannot silently review the old lists.
                pending = []
                page.route("**/save", pending.append, times=1)
                with page.expect_request("**/save"):
                    page.locator("#choices input").last.uncheck()
                expect(page.locator("#dns-review")).to_be_disabled()
                pending.pop().continue_()
                expect(page.locator("#dns-review")).to_be_enabled()
                page.click("#dns-review")
                expect(page.locator("#dns-diff")).to_contain_text("Remove")
                page.check("#dns-check")
                page.click("#dns-publish")
                expect(page.locator("#dns-undo")).to_be_visible()
                page.click("#dns-undo")
                expect(page.locator("#dns-title")).to_contain_text("Restore")
                page.click("#dns-routing summary")
                for width in (320, 375, 768, 1200):
                    page.set_viewport_size(dict(width=width, height=800))
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth && "
                                                  "document.querySelector('#dns').scrollWidth<=document.querySelector('#dns').clientWidth"))
                page.check("#dns-check")
                page.click("#dns-publish")
                expect(page.locator("#dns-status")).to_contain_text("Verified on NextDNS")
                page.keyboard.press("Escape")
                page.click("#logout")
                self.assertNotIn("abc123", page.content())
                self.assertFalse(errors)
                self.assertTrue(all(u.startswith(url.split("#")[0]) for u in destinations))
                browser.close()
        finally:
            server.terminate()
            server.wait()
            server.stdout.close()


if __name__ == "__main__":
    unittest.main()
