"""Isolated OpenWrt with fictional feeds, household exceptions and DNS coverage checks."""
from contextlib import ExitStack
from datetime import datetime, timezone
from ipaddress import IPv4Network
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
from unittest.mock import patch

from trial import ROOT, rehearsal


def renew(home, now):
    # Advance only the disposable planner. Real SSH, nftables and DNS stay on wall time.
    code = """import router, runpy, sys, time
router.PRIVATE = (router.IPv4Network("127.0.0.0/8"),)
time.time = lambda: int(sys.argv[1])
runpy.run_path("worker.py", run_name="__main__")
"""
    subprocess.run([sys.executable, "-c", code, str(now)], cwd=ROOT / "parent",
                   env=dict(os.environ, HOME=str(home)), check=True)


def scenario(home, page, container, endpoint, execute, http, router, tablet, adult, site, lan, wan):
    gateway = endpoint(router, lan)["IPAddress"]
    upstream = endpoint(adult, lan)["IPAddress"]
    outside = endpoint(site, wan)["IPAddress"]
    # Two private IPv6 addresses only on this disposable LAN. No host networking.
    ipv6_router = "fd41:6400:15::1"
    for client, ip, addr in ((router, gateway, ipv6_router),
                             (tablet, endpoint(tablet, lan)["IPAddress"], "fd41:6400:15::2")):
        interface = execute(client, "sh", "-c",
                            f"ip -o -4 addr | awk '$4 ~ /^{ip}\\// {{print $2}}'").split("@")[0]
        execute(client, "ip", "-6", "addr", "add", addr + "/64", "dev", interface)
    execute(router, "mkdir", "-p", "/var/run")
    execute(router, "dnsmasq", "-C", "/dev/null", "-R", "-h", "--address=/example/" + outside)
    execute(adult, "mkdir", "-p", "/var/run")
    execute(adult, "dnsmasq", "-C", "/dev/null", "-R", "-h", "--address=/example/" + outside)
    execute(adult, "dnsmasq", "-C", "/dev/null", "-R", "-h", "-p", "15353",
            "--address=/example/" + outside, "--address=/restricted.example/",
            "--host-record=lamp-nsfw.test,127.0.0.3")
    for port in ("15354", "15355"):
        extra = ["--address=/restricted.example/"] if port == "15355" else []
        execute(adult, "dnsmasq", "-C", "/dev/null", "-R", "-h", "-p", port,
                "--address=/example/" + outside, "--address=/social.example/",
                "--host-record=lamp-nsfw.test,127.0.0.3", *extra)
    baseline = execute(router, "nft", "list", "tables")
    data = home / ".local/share/flask-and-lamp/parent"
    work = home / "review"
    work.mkdir(mode=0o700)
    plan = json.loads((data / "plan.json").read_text())
    person = plan["people"][0]
    mac = person["devices"][0]["mac"]
    person["hagezi"] = True
    (data / "hagezi").mkdir(mode=0o700)
    conf = data / "hagezi/unbound.conf"
    conf.write_text(f"# HaGeZi NSFW 2026.1227.0800.28 315077 {upstream}\n")
    conf.chmod(0o600)
    for mode in ("social", "both"):
        path = data / ("hagezi-" + mode) / "unbound.conf"
        path.parent.mkdir(mode=0o700)
        path.write_text(f"# HaGeZi {mode.upper()} 2026.1227.0800.28 8200 {upstream}\n")
        path.chmod(0o600)

    # tests/trial and parent/trial have the same name. Load the real planner after lab setup.
    sys.path.insert(0, str(ROOT / "parent"))
    sys.modules.pop("trial", None)
    import child_access
    from pairings import Pairings
    import router as transport
    from storage import save

    def check(client, *, blocked=(), allowed=()):
        # Batch independent DNS queries into a single container exec per client.
        names = (*blocked, *allowed)
        replies = execute(client, "sh", "-c",
                          'for name do echo QUERY; nslookup -type=A "$name" "$0" || :; done',
                          gateway, *names).split("QUERY\n")[1:]
        assert len(replies) == len(names), replies
        for name, reply in zip(names, replies):
            expected = "NXDOMAIN" if name in blocked else "Address: " + outside
            assert expected in reply, (name, reply)

    def approve(kind="sites", target=mac, first=False):
        save(data / "plan.json", plan)
        review = controls.handle(kind, "prepare", dict(mac=target, pair_both=True), plan)
        if first:
            assert len(review["line"]) < 3000
            if target == mac and review.get("feed"):
                assert review["feed"]["count"] == 315077
            execute(router, "sh", "-c", "cat >>/etc/dropbear/authorized_keys", data=review["line"] + "\n")
        else:
            assert not review["line"]
        token = controls.handle(kind, "verify", dict(mac=target), plan)["token"]
        if review.get("rules", {}).get("exceptions"):
            try:
                controls.handle(kind, "enable", dict(mac=target, token=token), plan)
            except ValueError as exc:
                assert "exceptions" in str(exc)
            else:
                raise AssertionError("Allowed an unapproved household exception")
        status = controls.handle(kind, "enable", dict(mac=target, token=token, approve_exceptions=True), plan)
        assert status["enabled"] and status["paired"]
        if kind == "sites":
            assert status["state"] == "active"
            assert status["hagezi"] == bool(review["rules"].get("hagezi"))
            assert status["social"] == bool(review["rules"].get("social"))
        return dict(mac=target, tag=status["tag"])

    def household():
        del person["hagezi"]
        person["social"] = True
        approve()
        check(tablet, blocked=("social.example", "www.social.example"), allowed=("restricted.example",))
        plan["household"] = ["hagezi"]
        person["lists"] = ["Reading"]
        plan["lists"] = [dict(name="Reading", kind="allow", sites=["safe.social.example"]),
                         dict(name="Shared", kind="block", sites=["games.example"], all=True)]
        check(tablet, allowed=("games.example", "restricted.example"))
        approve()
        check(tablet, blocked=("social.example", "restricted.example", "games.example"),
              allowed=("safe.social.example",))
        others = []
        for name in ("Adult", "Sibling"):
            client = container("--network", lan)
            device = endpoint(client, lan)
            other = device["MacAddress"].upper()
            lease = f"0 {other} {device['IPAddress']} {name} c{name}"
            execute(router, "sh", "-c", "echo " + lease + " >>/tmp/dhcp.leases")
            plan["people"].append(dict(name=name, lists=[], pauses=[], devices=[dict(name=name, mac=other)]))
            check(client, allowed=("restricted.example", "games.example"))
            others.append((client, approve(target=other, first=True)))
            check(client, blocked=("restricted.example", "games.example"), allowed=("social.example",))
        check(adult, allowed=("social.example", "restricted.example", "games.example"))
        plan.pop("household")
        plan["lists"][1].pop("all")
        for client, selector in others:
            assert controls.handle("sites", "status", selector, plan)["changed"]
            controls.devices["sites"][selector["mac"]].tick()
            check(client, blocked=("restricted.example", "games.example"))
            controls.handle("sites", "disconnect", selector, plan)
            check(client, allowed=("restricted.example", "games.example"))
        del plan["people"][1:]
        person["hagezi"] = True
        print("Social, combined, scoped household, exceptions, adult, sibling and guest passed", flush=True)

    def exercise_pauses():
        phone = container("--network", lan)
        second = endpoint(phone, lan)["MacAddress"].upper()
        phone_ip = endpoint(phone, lan)["IPAddress"]
        execute(phone, "ip", "route", "add", outside, "via", gateway)
        execute(site, "ip", "route", "add", phone_ip, "via", endpoint(router, wan)["IPAddress"])
        execute(router, "sh", "-c", "cat >>/tmp/dhcp.leases", data=f"0 {second} {phone_ip} Phone cid2\n")
        plan["people"].append(dict(name="Alex", devices=[dict(mac=second, name="Phone")],
                                   pauses=[], lists=["Movies"]))
        plan["lists"].append(dict(name="Movies", kind="block", sites=["video.example"]))
        other = approve(target=second, first=True)
        target = approve("weekly")
        weekly = controls.devices["weekly"][mac]
        sites = controls.devices["sites"][mac]
        assert weekly.key.samefile(sites.key) and target["tag"] == sites.load()["tag"]
        peer = endpoint(tablet, lan)["IPAddress"]
        token = secrets.token_hex(32)
        child_access.arm(data, peer)
        assert child_access.handle(data, peer, "pair", token)["state"] == "available"

        def policies():
            records = {}
            for path in data.glob("filters*.json"):
                record = json.loads(path.read_text())
                record.pop("checked")  # Worker heartbeat is the only expected change.
                records[path.name] = record
            return records

        saved = json.loads((data / "plan.json").read_text())
        approved = policies()
        assert len(approved) == 2

        def verify(paused, filtering=True):
            assert json.loads((data / "plan.json").read_text()) == saved == plan
            expected = approved.copy()
            if not filtering:
                expected[sites.path.name] = dict(approved[sites.path.name], enabled=False, state="disabled")
            assert policies() == expected
            assert weekly.load()["state"] == ("paused" if paused else "released")
            custom_and_feed = ("games.example", "restricted.example", "social.example")
            allowed = ("safe.restricted.example", "other.example")
            if filtering:
                check(tablet, blocked=custom_and_feed, allowed=(*allowed, "video.example"))
            else:
                check(tablet, allowed=(*custom_and_feed, *allowed, "video.example"))
            check(phone, blocked=("video.example",), allowed=(*custom_and_feed, *allowed))
            # The exception and ordinary site both resolve to outside. A DNS answer
            # must never let a new connection cross the router during a pause.
            assert http(tablet, outside) == (None if paused else "outside-page")
            assert http(phone, outside) == "outside-page"
            assert http(tablet, upstream) == "offline-lesson"

        def change(action, **args):
            return controls.handle("weekly", action, dict(**target, **args), plan)

        noon = int(datetime(2026, 1, 1, 12, tzinfo=timezone.utc).timestamp())

        def tick(minutes, paused):
            clock.return_value = noon + 60 * minutes
            renew(home, clock.return_value)
            assert all(c.load()["checked"] == clock.return_value for c in controls.devices["sites"].values())
            verify(paused)

        with patch("time.time", return_value=noon) as clock:
            verify(False)
            change("pause")
            verify(True)
            tick(1, True)
            change("allow")
            verify(False)
            change("pause")
            verify(True)
            tick(30, True)
            tick(31, False)
            print("Shared-key manual pause, worker renewal, early resume and expiry passed", flush=True)

            # The manual pause ends inside school hours. School must keep the tablet paused.
            rules = dict(school=dict(days="daily", start="13:00", end="15:00"),
                         bedtime=None, daily=30, blocked_apps=[])
            change("family", previous=None, rules=rules)
            verify(False)
            change("pause")
            verify(True)
            tick(61, True)
            tick(180, False)

            report = dict(day="2026-01-01", minutes=30, apps=[], managed=False, suspended=[])
            result = child_access.handle(data, peer, "status", token, report)
            assert result["remaining"] == 0 and result["state"] == "paused"
            verify(True)
            tick(181, True)
            assert child_access.handle(data, peer, "request", token)["request"] == "pending"
            request = weekly.load()["time_request"]
            child_access.decide(controls, "approve", dict(**target, id=request["id"]), plan)
            assert child_access.handle(data, peer, "status", token)["request"] == "approved"
            verify(False)
            tick(210, False)
            tick(211, True)
            tick(720, False)
            assert "activity" not in weekly.load()
            print("Overlapping pauses, school expiry, daily limit, approval and midnight reset passed", flush=True)

            # Next day's scheduled start without a manual pause. Changing the website
            # filter must leave the existing internet pause intact in both directions.
            tick(1440 + 60, True)
            paused = weekly.load()
            controls.handle("sites", "disable", target, plan)
            verify(True, filtering=False)
            approve()
            verify(True)
            assert weekly.load() == paused
            tick(1440 + 180, False)
            print("Scheduled start and independent filter disable/re-enable passed", flush=True)

        assert change("disconnect")["retained"]
        assert controls.handle("sites", "disconnect", other, plan)["confirmed"]

    with (patch("schedule.timer_running", return_value=True),
          patch("child_access.timer_running", return_value=True),
          patch.object(transport, "PRIVATE", (*transport.PRIVATE, IPv4Network("127.0.0.0/8")))):
        controls = Pairings(data, work)
        approve(first=True)
        check(tablet, blocked=("restricted.example", "www.restricted.example"), allowed=("other.example",))
        check(adult, allowed=("restricted.example",))
        # Demonstrate the limits advertised by the planner with synthetic names only.
        for resolver in (upstream, ipv6_router):
            reply = execute(tablet, "nslookup", "-type=A", "restricted.example", resolver)
            assert "Address: " + outside in reply, reply
        print("Router IPv4 policy leaves alternate and IPv6 DNS uncovered", flush=True)
        household()
        person["lists"] = ["Allow", "Custom"]
        plan["lists"] = [dict(name="Allow", kind="allow", sites=["safe.restricted.example"]),
                         dict(name="Custom", kind="block", sites=["games.example"])]
        approve()
        check(tablet, blocked=("games.example", "restricted.example"), allowed=("safe.restricted.example",))
        exercise_pauses()
        del person["social"]
        del person["hagezi"]
        assert controls.handle("sites", "status", {}, plan)["changed"]
        controls.devices["sites"][mac].tick()
        check(tablet, blocked=("restricted.example",))
        approve()
        check(tablet, blocked=("games.example",), allowed=("restricted.example",))
        assert controls.handle("sites", "disconnect", {}, plan)["confirmed"]
        check(tablet, allowed=("games.example",))
        assert execute(router, "nft", "list", "tables") == baseline
    print("HaGeZi only, exceptions, manual blocks, draft isolation, reapproval and removal passed")


if __name__ == "__main__":
    with ExitStack() as stack:
        rehearsal(stack, Path(stack.enter_context(tempfile.TemporaryDirectory())), scenario=scenario)
