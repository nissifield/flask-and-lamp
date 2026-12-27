"""Isolated OpenWrt with a fictional NSFW upstream, allow exceptions and manual lists."""
from contextlib import ExitStack
from ipaddress import IPv4Network
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

from trial import ROOT, rehearsal


def scenario(home, page, container, endpoint, execute, http, router, tablet, adult, site, lan, wan):
    gateway = endpoint(router, lan)["IPAddress"]
    upstream = endpoint(adult, lan)["IPAddress"]
    outside = endpoint(site, wan)["IPAddress"]
    execute(router, "mkdir", "-p", "/var/run")
    execute(router, "dnsmasq", "-C", "/dev/null", "-R", "-h", "--address=/example/" + outside)
    execute(adult, "mkdir", "-p", "/var/run")
    execute(adult, "dnsmasq", "-C", "/dev/null", "-R", "-h", "-p", "15353",
            "--address=/example/" + outside, "--address=/restricted.example/",
            "--host-record=lamp-nsfw.test,127.0.0.3")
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

    # tests/trial and parent/trial have the same name. Load the real planner after lab setup.
    sys.path.insert(0, str(ROOT / "parent"))
    sys.modules.pop("trial", None)
    from pairings import Pairings
    import router as transport
    from storage import save

    def check(client, domain, blocked):
        reply = execute(client, "sh", "-c", f"nslookup -type=A {domain} {gateway} || true")
        assert ("NXDOMAIN" if blocked else "Address: " + outside) in reply, reply

    def apply(first=False):
        save(data / "plan.json", plan)
        review = controls.handle("sites", "prepare", dict(mac=mac, pair_both=True), plan)
        if first:
            assert len(review["line"]) < 3000 and review["feed"]["count"] == 315077
            execute(router, "sh", "-c", "cat >>/etc/dropbear/authorized_keys", data=review["line"] + "\n")
        else:
            assert not review["line"]
        token = controls.handle("sites", "verify", dict(mac=mac), plan)["token"]
        status = controls.handle("sites", "enable", dict(mac=mac, token=token), plan)
        assert status["state"] == "active" and status["hagezi"] == bool(person.get("hagezi"))

    with patch("schedule.timer_running", return_value=True), patch.object(
            transport, "PRIVATE", (*transport.PRIVATE, IPv4Network("127.0.0.0/8"))):
        controls = Pairings(data, work)
        apply(first=True)
        check(tablet, "restricted.example", True)
        check(tablet, "www.restricted.example", True)
        check(tablet, "other.example", False)
        check(adult, "restricted.example", False)
        person["lists"] = ["Allow", "Custom"]
        plan["lists"] = [dict(name="Allow", kind="allow", sites=["safe.restricted.example"]),
                         dict(name="Custom", kind="block", sites=["games.example"])]
        apply()
        check(tablet, "safe.restricted.example", False)
        check(tablet, "restricted.example", True)
        check(tablet, "games.example", True)
        del person["hagezi"]
        assert controls.handle("sites", "status", {}, plan)["changed"]
        controls.devices["sites"][mac].tick()
        check(tablet, "restricted.example", True)
        apply()
        check(tablet, "restricted.example", False)
        check(tablet, "games.example", True)
        assert controls.handle("sites", "disconnect", {}, plan)["confirmed"]
        check(tablet, "games.example", False)
        assert execute(router, "nft", "list", "tables") == baseline
    print("HaGeZi only, exceptions, manual blocks, draft isolation, reapproval and removal passed")


if __name__ == "__main__":
    with ExitStack() as stack:
        rehearsal(stack, Path(stack.enter_context(tempfile.TemporaryDirectory())), scenario=scenario)
