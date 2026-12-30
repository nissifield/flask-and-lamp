"""Test a real, temporary TLS gateway and dashboard using fictional household data."""
import errno
from http.client import HTTPSConnection
from io import BytesIO
from ipaddress import IPv4Network
import json
import os
from pathlib import Path
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import MagicMock, call, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "parent"))


class Phone(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        home = patch.dict(os.environ, HOME=temp.name)
        home.start()
        cls.addClassCleanup(home.stop)
        import phone
        cls.phone = phone
        if phone.DATA.resolve().is_relative_to(Path(temp.name)) is False:
            raise RuntimeError("Run this test in its own process with a disposable home.")
        phone.HOME.mkdir(parents=True, mode=0o700)
        phone.DATA.chmod(0o700)
        phone.PRIVATE += (IPv4Network("127.0.0.0/8"),)
        phone.PORT = 0
        phone.save(phone.HOME / "address.json", "127.0.0.1")
        phone.certificate("127.0.0.1")
        server = cls.server = phone.Gateway("127.0.0.1")
        server.host = f"127.0.0.1:{server.server_port}"
        cls.ctx = ssl.create_default_context(cafile=str(phone.CERT))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)

    def setUp(self):
        self.phone.PHONE.unlink(missing_ok=True)
        self.phone.INVITE.unlink(missing_ok=True)
        self.addCleanup(self.server.planner.close)
        self.code = self.phone.secrets.token_hex(32)
        self.phone.save(self.phone.INVITE, {"digest": self.phone.digest(self.code), "expires": time.time()+60})

    def request(self, path, token, session="", payload=None, **extra):
        conn = HTTPSConnection("127.0.0.1", self.server.server_port, context=self.ctx, timeout=6)
        try:
            conn.request("POST", "/" + path, json.dumps(payload or {}), {
                "Authorization": "Bearer " + token, "Content-Type": "application/json",
                "X-Lamp-Session": session, **extra})
            reply = conn.getresponse()
            return reply.status, json.loads(reply.read())
        finally:
            conn.close()

    def pair(self):
        status, body = self.request("pair", self.code)
        self.assertEqual(status, 200)
        token = body["secret"]
        self.assertNotIn(token, self.phone.PHONE.read_text())
        self.assertEqual(self.phone.PHONE.stat().st_mode & 0o777, 0o600)
        return token

    def test_child_isolation_and_parent_decision(self):
        from child_access import arm
        from storage import DATA, save
        tag, mac = "123456789abc", "02:00:00:00:00:42"
        device = dict(name="Reader tablet", profile="Sam", mac=mac, ip="127.0.0.1")
        child = self.phone.secrets.token_hex(32)
        parent = self.pair()
        for name in ("schedule.json", "schedule.child", "plan.json", "schedule.lock"):
            self.addCleanup((DATA / name).unlink, missing_ok=True)
        now = int(time.time())
        save(DATA / "schedule.json", dict(device=device, tag=tag, enabled=True, zone="UTC",
             checked=now, state="paused", pauses=[], pause_until=now+1800, allow_until=0))
        save(DATA / "plan.json", dict(people=[dict(name="Sam", devices=[dict(name="Reader tablet",mac=mac)],
                                                 pauses=[], lists=[])], lists=[]))
        self.assertEqual(self.request("child/status",child)[0],403)
        with patch("child_access.fetch_leases",return_value=dict(devices={mac:dict(ip="127.0.0.1")})):
            arm(DATA, "127.0.0.1")
            with patch.object(self.server, "service_actions"), patch.object(self.server, "remote", True), patch.object(
                    self.phone, "TAILNET", IPv4Network("127.0.0.0/8")):
                self.assertEqual(self.request("child/pair",child)[0],403)
            with patch("child_access.timer_running",return_value=True):
                self.assertEqual(self.request("child/pair",child)[0],200)
                self.assertEqual(self.request("child/status",parent)[0],403)
                self.assertEqual(self.request("open",child)[0],403)
                self.assertEqual(self.request("time/approve",child)[0],403)
                self.assertEqual(self.request("child/request",child,payload={"minutes":999})[0],403)
                self.assertEqual(self.request("alerts/start",child)[0],403)
                watch = self.request("alerts/start",parent)[1]["secret"]
                self.assertEqual(self.request("open", watch)[0],403)
                self.assertEqual(self.request("time/approve", watch)[0],403)
                self.assertEqual(self.request("alerts", parent)[0],403)
                self.assertEqual(self.request("alerts", watch), (200, []))
                self.assertEqual(self.request("child/status",child,payload=dict(activity=dict(daily=100)))[0],403)
                summary = dict(day=time.strftime("%Y-%m-%d", time.gmtime()), minutes=6, apps=[], managed=False, suspended=[])
                code, status = self.request("child/status",child,payload=dict(activity=summary))
                self.assertEqual(code,200)
                for field in ("filter", "adult", "custom", "activity"):
                    self.assertNotIn(field, status)
                with patch.object(self.server, "service_actions"), patch.object(self.server, "remote", True), patch.object(
                        self.phone, "TAILNET", IPv4Network("127.0.0.0/8")):
                    self.assertEqual(self.request("child/status",child)[0],403)
                    with patch.object(self.server, "dual", True):
                        self.assertEqual(self.request("child/pair",child)[0],403)
                        self.assertEqual(self.request("child/status",child)[0],200)
                        self.assertEqual(self.request("child/request",child)[1]["request"],"pending")
                        self.assertEqual(self.request("routes",child)[0],403)
                        self.assertEqual(self.request("child/status",parent)[0],403)
                        self.assertEqual(self.request("open",child)[0],403)
                self.assertEqual(self.request("child/status",child)[1]["request"],"pending")
                alerts = self.request("alerts",watch)
                self.assertEqual(alerts[0],200)
                self.assertEqual(len(alerts[1]),1)
                self.assertEqual(self.request("alerts",watch), alerts)
                status, data = self.request("open",parent)
                self.assertEqual(status, 200)
                session = data["key"]
                request = data["pairings"]["weekly"][0]["time_request"]
                self.assertEqual(data["pairings"]["weekly"][0]["activity"]["minutes"], 6)
                self.assertEqual(alerts[1], [self.phone.digest(request["id"])])
                args = dict(mac=mac,tag=tag,id=request["id"])
                self.assertEqual(self.request("time/decline",parent,"wrong",args)[0],401)
                status, updated = self.request("time/decline",parent,session,args)
                self.assertEqual(status,200)
                self.assertNotIn("time_request",updated["weekly"][0])
                self.assertEqual(self.request("child/status",child)[1]["request"],"declined")
                self.assertEqual(self.request("alerts", watch, payload=alerts[1]),(200,[]))
                self.assertEqual(self.request("logout",parent,session)[0],200)
                rotated = self.request("alerts/start",parent)[1]["secret"]
                self.assertEqual(self.request("alerts",watch)[0],403)
                self.phone.PHONE.unlink()
                self.assertEqual(self.request("alerts",rotated)[0],403)

    def test_remote_address_and_peer_boundaries(self):
        with patch.object(self.phone.subprocess, "run") as query:
            query.return_value.stdout = "100.64.0.1\n"
            self.assertEqual(self.phone.tailscale_ip(), "100.64.0.1")
            for host in ("192.168.0.1", "100.63.255.255", "100.128.0.0", "0.0.0.0", "example.org"):
                query.return_value.stdout = host
                with self.assertRaises(ValueError):
                    self.phone.tailscale_ip()
        self.assertFalse(self.server.verify_request(None, ("100.64.1.1", 1)))
        with self.assertRaises(ValueError):
            self.phone.Gateway("100.64.1.1")
        with self.assertRaises(ValueError):
            self.phone.Gateway("192.168.1.1", self.server)

    def test_remote_certificate_and_shared_planner(self):
        phone = self.phone
        host = "100.64.1.2"
        phone.TAIL_HOME.mkdir(mode=0o700, exist_ok=True)
        phone.save(phone.TAIL_HOME / "address.json", host)
        pin = phone.certificate(host)
        self.assertNotEqual(pin, phone.certificate("127.0.0.1"))
        with self.assertRaises(ValueError):
            phone.certificate("100.64.1.3")
        phone.save(phone.TAIL_HOME / "address.json", "100.64.1.3")
        with self.assertRaises(ValueError):
            phone.certificate("100.64.1.3")
        phone.save(phone.TAIL_HOME / "address.json", host)
        with patch.object(phone.Gateway, "server_bind"), patch.object(phone.Gateway, "server_activate"):
            with phone.Gateway(host, self.server) as gateway:
                self.assertIs(gateway.lock, self.server.lock)
                self.assertIs(gateway.planner, self.server.planner)
                self.assertEqual(gateway.lan_host, "127.0.0.1")
                self.assertFalse(gateway.verify_request(None, ("192.168.1.11", 1)))
                self.assertTrue(gateway.verify_request(None, ("100.127.255.254", 1)))
                gateway.slots.release()

    def test_remote_interface_lost_or_replaced(self):
        phone = self.phone
        # Reuse the test certificate. No real interface or TCP port is needed.
        with (patch.object(phone, "TAIL_HOME", phone.HOME),
              patch.object(phone.Gateway, "server_bind"),
              patch.object(phone.Gateway, "server_activate"),
              phone.Gateway("100.64.1.2", self.server) as remote,
              patch.object(remote, "socket") as sock):
            sock.getsockopt.return_value = b"tailscale0\0"
            remote.service_actions()
            sock.getsockopt.return_value = b"other0\0"
            with self.assertRaises(OSError):
                remote.service_actions()
            sock.getsockopt.side_effect = OSError(errno.ENODEV, "Device disappeared")
            with self.assertRaises(OSError) as failure:
                remote.service_actions()
            self.assertEqual(failure.exception.errno, errno.ENODEV)
        # Local housekeeping must continue independently of the remote device.
        self.server.service_actions()

    def test_remote_retry_recovers_after_slow_start_and_rebind(self):
        phone = self.phone
        token = self.pair()
        session = self.request("open", token)[1]["key"]
        host = "100.64.1.2"
        first, second = MagicMock(), MagicMock()
        first.__enter__.return_value.serve_forever.side_effect = OSError(errno.ENODEV, "Device lost")
        second.__enter__.return_value.serve_forever.side_effect = KeyboardInterrupt
        with (patch.object(phone, "tailscale_ip", side_effect=[ValueError(), host, host, host]),
              patch.object(phone, "certificate") as verify,
              patch.object(phone, "Gateway", side_effect=[
                  OSError(errno.EADDRNOTAVAIL, "Address pending"), first, second]) as bind,
              patch.object(phone.time, "sleep") as sleep,
              patch("builtins.print"),
              self.assertRaises(KeyboardInterrupt)):
            phone.serve_tailscale(self.server)
        self.assertEqual(sleep.call_args_list, [call(5), call(10), call(5)])
        self.assertEqual(verify.call_args_list, [call(host)] * 3)
        self.assertEqual(bind.call_args_list, [call(host, self.server)] * 3)
        first.__exit__.assert_called_once()
        self.assertEqual(self.request("pairings", token, session)[0], 200)

    def test_credentials_are_scoped_to_one_interface(self):
        phone = self.phone
        self.assertFalse(phone.check_token(phone.INVITE, self.code, True))
        token = self.pair()
        self.assertFalse(phone.check_token(phone.PHONE, token, True))
        phone.PHONE.unlink()
        phone.save(phone.INVITE, dict(digest=phone.digest(self.code), tailscale=True))
        self.assertTrue(phone.check_token(phone.INVITE, self.code, True))
        self.assertEqual(self.request("pair", self.code)[0], 403)
        phone.save(phone.PHONE, dict(digest=phone.digest(token), tailscale=True))
        self.assertEqual(self.request("open", token)[0], 403)

    def test_one_use_and_origin(self):
        self.assertEqual(self.request("pair", "a"*64)[0], 403)
        self.assertEqual(self.request("pair", self.code, Origin="https://invalid.example")[0], 403)
        token = self.pair()
        self.assertEqual(self.request("pair", self.code)[0], 403)
        self.assertEqual(self.request("open", self.code)[0], 403)
        self.assertEqual(self.request("open", token, Host="localhost")[0], 403)
        self.assertEqual(self.request("dns/publish", token)[0], 404)
        self.assertEqual(self.request("routes", token)[0], 404)

    def test_invite_expiry(self):
        self.phone.save(self.phone.INVITE, {"digest": self.phone.digest(self.code), "expires": time.time()-1})
        self.assertEqual(self.request("pair", self.code)[0], 403)

    def test_certificate_required(self):
        conn = HTTPSConnection("127.0.0.1", self.server.server_port, timeout=4)
        try:
            with self.assertRaises(ssl.SSLCertVerificationError):
                conn.connect()
        finally:
            conn.close()

    def test_planner_session_and_revoke(self):
        token = self.pair()
        self.assertEqual(self.request("save", token)[0], 401)
        status, start = self.request("open", token)
        self.assertEqual(status, 200)
        key = start["key"]
        self.assertEqual(self.request("pairings", token, key)[1], {"weekly": [], "sites": []})
        draft = dict(people=[dict(name="Riley", devices=[], pauses=[], lists=[])], lists=[])
        sample = {"text": (ROOT / "portal/sample-provider.json").read_text()}
        self.assertEqual(self.request("bundle", token, "old", sample)[0], 401)
        self.assertEqual(self.request("bundle", token, key, sample), (200, json.loads(sample["text"])))
        self.assertEqual(self.request("save", token, "old", draft)[0], 401)
        self.assertEqual(self.request("save", token, key, draft), (200, draft))
        self.assertEqual(self.request("logout", token, key)[0], 200)
        self.assertEqual(self.request("pairings", token, key)[0], 401)
        reopened = self.request("open", token)[1]
        self.assertEqual(reopened["plan"], draft)
        self.assertNotEqual(reopened["key"], key)
        self.assertEqual(self.request("weekly/pause", token, key)[0], 401)
        subprocess.run([sys.executable, "parent/phone.py", "revoke"], cwd=ROOT, check=True,
                       stdout=subprocess.DEVNULL)
        self.assertEqual(self.request("pairings", token, reopened["key"])[0], 403)
        self.server.service_actions()
        self.assertIsNone(self.server.planner.child)

    def test_teaching_year(self):
        """A dropped response must not let an older draft discard a teaching year."""
        path = self.phone.DATA / "plan.json"
        self.addCleanup(path.unlink, missing_ok=True)
        token = self.pair()
        session = self.request("open", token)[1]["key"]
        goal = dict(task="Model a roof", stage="Practising", target="2028-12-09")
        learner = dict(name="Year check", devices=[], pauses=[], lists=[], goals=[goal])
        old = dict(people=[learner], lists=[])
        self.assertEqual(self.request("save", token, session, old), (200, old))
        before = path.read_bytes()
        history = [dict(period="2028-02-01", goals=[goal])]
        new = dict(learner, history=history, period="2029-02-01", goals=[])
        for change in (dict(goals=[goal]), dict(history=[dict(period="2028-02-01", goals=[])]),
                       dict(period="2028-02-01")):
            bad = dict(people=[dict(new, **change)], lists=[])
            self.assertEqual(self.request("save", token, session, bad)[0], 400)
            self.assertEqual(path.read_bytes(), before)
        current = dict(people=[new], lists=[])
        for attempt in range(2):
            self.assertEqual(self.request("save", token, session, current), (200, current))
        saved = path.read_bytes()
        self.assertEqual(self.request("save", token, session, old)[0], 400)
        self.assertEqual(path.read_bytes(), saved)
        self.assertEqual(self.request("logout", token, session)[0], 200)
        self.assertEqual(self.request("open", token)[1]["plan"], current)

    def test_logout_reply_precedes_cleanup(self):
        """The dashboard main thread can start cleanup as soon as the session expires."""
        from dashboard import Handler

        request = MagicMock(path="/logout", rfile=BytesIO(b"{}"))
        srv = request.server
        srv.opened = True
        srv.lock = threading.Lock()
        srv.until = time.monotonic() + 60
        srv.host, srv.key = "127.0.0.1:8765", "fictional"
        request.headers = {"Host": srv.host, "Origin": "http://" + srv.host,
                           "Authorization": "Bearer " + srv.key, "Content-Type": "application/json",
                           "Content-Length": "2"}

        def final_reply(status, body):
            self.assertEqual(srv.until, 0)
            self.assertTrue(srv.lock.locked(), "Cleanup can end the process before the reply is sent")
            self.assertEqual((status, body), (200, b"{}"))

        request.reply.side_effect = final_reply
        Handler.do_POST(request)
        request.reply.assert_called_once()
        self.assertFalse(srv.lock.locked())

    def test_preserve_active_laptop(self):
        token = self.pair()
        with (self.phone.DATA / "lock").open("a") as lock:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.assertEqual(self.request("open", token)[0], 409)
        self.assertEqual(self.request("open", token)[0], 200)
        self.server.planner.last -= 200
        self.server.service_actions()
        self.assertIsNone(self.server.planner.child)


if __name__ == "__main__":
    unittest.main()
