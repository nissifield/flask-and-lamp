"""Exercise the HaGeZi cache with synthetic domains. No network or live resolver."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "parent"))
import hagezi

HOST, ROUTER = "192.168.4.30", "192.168.4.1"
VERSION = "2026.1227.0800.28"
FEED = b"""# Title: HaGeZi's NSFW - blocks adult content!
# Version: 2026.1227.0800.28
# Syntax: Domains (without subdomains)
# Number of entries: 3
blocked.example
one.xn--p1ai
two.blocked.example
"""


class Feed(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.data = Path(home.name)
        self.folder = self.data / "hagezi"
        self.config = self.folder / "unbound.conf"
        for attribute, value in (("MIN_ENTRIES", 2), ("MAX_ENTRIES", 5)):
            change = patch.object(hagezi, attribute, value)
            change.start()
            self.addCleanup(change.stop)
        source = patch.object(hagezi, "download", return_value=FEED)
        self.source = source.start()
        self.addCleanup(source.stop)
        check = patch.object(hagezi.subprocess, "run")
        self.check = check.start()
        self.check.return_value.returncode = 0
        self.addCleanup(check.stop)

    def refresh(self):
        return hagezi.refresh(self.data, HOST, ROUTER)

    def test_version_permissions_and_preview(self):
        with self.assertRaises(ValueError):
            hagezi.info(self.data)
        with self.assertRaises(ValueError):
            hagezi.matches(self.data, "blocked.example")
        expected = dict(count=3, host=HOST, version=VERSION)
        self.assertEqual(self.refresh(), expected)
        self.assertEqual(hagezi.info(self.data), expected)
        self.assertEqual(self.folder.stat().st_mode & 0o777, 0o700)
        self.assertEqual(self.config.stat().st_mode & 0o777, 0o600)
        for name in ("blocked.example", "WWW.Blocked.Example.", "one.xn--p1ai"):
            self.assertTrue(hagezi.matches(self.data, name))
        for name in ("unblocked.example", "blocked.example.com", "two.xn--p1ai"):
            self.assertFalse(hagezi.matches(self.data, name))
        self.source.return_value = FEED.replace(b"blocked", b"other").replace(b".28", b".29")
        self.refresh()
        self.assertFalse(hagezi.matches(self.data, "blocked.example"))
        self.assertTrue(hagezi.matches(self.data, "sub.other.example"))

    def test_private_resolver(self):
        self.refresh()
        config = self.config.read_text()
        self.assertEqual(self.check.call_args.args[0][0], "unbound-checkconf")
        for line in ("interface: " + HOST, "port: 15353", "do-ip6: no", "log-queries: no",
                     "log-replies: no", "access-control: 0.0.0.0/0 refuse", 'username: ""',
                     'local-zone: "blocked.example." always_nxdomain',
                     'local-data: "lamp-nsfw.test. 60 IN A 127.0.0.3"',
                     "forward-addr: " + ROUTER, "forward-first: no"):
            self.assertIn("    " + line + "\n", config)
        self.assertEqual([s.strip() for s in config.splitlines() if s.endswith(" allow")],
                         ["access-control: " + address + "/32 allow" for address in (HOST, ROUTER)])

    @patch.object(hagezi, "SOCIAL_MIN", 2)
    def test_social_modes_refresh_and_isolation(self):
        self.refresh()
        self.source.return_value = FEED.replace(b"NSFW", b"Social Networks").replace(b"blocked", b"social")
        for mode, number in (("social", 15354), ("both", 15355)):
            hagezi.refresh(self.data, HOST, ROUTER, mode)
            conf = self.data / ("hagezi-" + mode) / "unbound.conf"
            self.assertIn(f"port: {number}", conf.read_text())
            upstream = ROUTER if mode == "social" else HOST + "@15353"
            self.assertIn("forward-addr: " + upstream, conf.read_text())
            self.assertTrue(hagezi.matches(self.data, "www.social.example", mode))
            self.assertFalse(hagezi.matches(self.data, "blocked.example", mode))
            before = conf.read_bytes()
            with patch.object(hagezi, "download", return_value=FEED):
                with self.assertRaises(ValueError):
                    hagezi.refresh(self.data, HOST, ROUTER, mode)
            self.assertEqual(conf.read_bytes(), before)
        self.assertFalse(hagezi.matches(self.data, "social.example"))
        self.assertTrue(hagezi.matches(self.data, "blocked.example"))

    def test_reject_targets_before_download(self):
        for host, router in ((HOST, HOST), ("127.0.0.1", ROUTER), ("0.0.0.0", ROUTER),
                             (HOST, "8.8.8.8"), (HOST, ROUTER + "\nserver:")):
            with self.assertRaises(ValueError):
                hagezi.refresh(self.data, host, router)
        self.source.assert_not_called()

    def test_bad_feed_keeps_previous_generation(self):
        self.refresh()
        previous = self.config.read_bytes()
        for before, after in ((b"Title:", b"Wrong:"), (b"entries: 3", b"entries: 4"),
                              (b".28", b".27"), (b"1227", b"9999"),
                              (b"one.xn--p1ai", b"blocked.example"),
                              (b"one.xn--p1ai", b"com"), (b"one.xn--p1ai", b"*.example"),
                              (b"one.xn--p1ai", b"lamp-nsfw.test"), (b"one.xn--p1ai", b"one.xn--0"),
                              (b"one.xn--p1ai", b'host.example." static'),
                              (b"one.xn--p1ai", b"a"*64 + b".example")):
            self.source.return_value = FEED.replace(before, after)
            with self.subTest(after=after), self.assertRaises(ValueError):
                self.refresh()
            self.assertEqual(self.config.read_bytes(), previous)
        # The feed has a correct declared count but lost a third of its prior entries.
        self.source.return_value = FEED.replace(b"entries: 3", b"entries: 2").replace(b"one.xn--p1ai\n", b"")
        with self.assertRaises(ValueError):
            self.refresh()
        self.assertEqual(self.config.read_bytes(), previous)
        self.check.assert_called_once()

    def test_failed_download_or_checker_never_replaces_the_active_file(self):
        self.refresh()
        inode = self.config.stat().st_ino
        self.source.side_effect = TimeoutError()
        with self.assertRaises(TimeoutError):
            self.refresh()
        self.source.side_effect = None
        self.check.return_value.returncode = 1
        with self.assertRaises(ValueError):
            self.refresh()
        self.check.side_effect = subprocess.TimeoutExpired("unbound-checkconf", 1)
        with self.assertRaises(subprocess.TimeoutExpired):
            self.refresh()
        self.assertEqual(self.config.stat().st_ino, inode)
        self.assertEqual(list(self.folder.iterdir()), [self.config])

    def test_reject_public_or_linked_cache(self):
        self.refresh()
        self.config.chmod(0o644)
        with self.assertRaises(ValueError):
            hagezi.info(self.data)
        self.config.rename(self.folder / "other")
        self.config.symlink_to("other")
        with self.assertRaises(ValueError):
            self.refresh()


class Transport(unittest.TestCase):
    @patch.object(hagezi, "HTTPSConnection")
    def test_reject_redirect_partial_and_oversized_responses(self, client):
        conn = client.return_value
        reply = conn.getresponse.return_value
        reply.read.return_value = FEED
        for status, size in ((301, None), (206, None), (200, str(len(FEED)+1)),
                             (200, str(hagezi.MAX_BYTES+1))):
            reply.status, reply.getheader.return_value = status, size
            with self.assertRaises(ValueError):
                hagezi.download()
        reply.status, reply.getheader.return_value = 200, None
        with patch.object(hagezi, "MAX_BYTES", len(FEED)-1), self.assertRaises(ValueError):
            hagezi.download()
        self.assertEqual(hagezi.download(), FEED)
        self.assertEqual(client.call_args.args[0], "raw.githubusercontent.com")
        self.assertEqual(conn.request.call_args.args, ("GET", "/hagezi/dns-blocklists/main/wildcard/nsfw-onlydomains.txt"))
        self.assertEqual(conn.close.call_count, 6)


if __name__ == "__main__":
    unittest.main()
