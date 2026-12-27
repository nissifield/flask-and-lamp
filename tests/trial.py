"""Disposable OpenWrt trial with Chromium, Dropbear, nftables and synthetic traffic."""
import json
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack

from playwright.sync_api import sync_playwright, expect

ENGINE = os.getenv("FLASK_LAMP_ENGINE", "docker")
if ENGINE not in ("podman", "docker"):
    raise ValueError("Choose podman or docker for the disposable router lab.")
IMAGE = "docker.io/openwrt/rootfs:x86_64-25.12.7"
ROOT = Path(__file__).resolve().parents[1]


def engine(*args, data=None):
    return subprocess.run([ENGINE, *args], input=data, text=True, stdout=subprocess.PIPE,
                          check=True).stdout.strip()


def rehearsal(cleanup, home, classroom=None, scenario=None):
    prefix = "lamp-" + secrets.token_hex(5)
    lan, wan = prefix + "-lan", prefix + "-wan"
    for network in (lan, wan):
        engine("network", "create", "--internal", network)
        cleanup.callback(engine, "network", "rm", network)

    def container(*args, cmd="sleep 1200"):
        cid = engine("run", "--rm", "-d", "--cap-add", "NET_ADMIN", "--cap-add", "NET_RAW",
                     *args, IMAGE, "sh", "-ec", cmd)
        timeout = ["--time", "1"] if ENGINE == "podman" else []
        cleanup.callback(engine, "rm", "-f", *timeout, cid)
        return cid

    def endpoint(cid, network):
        return json.loads(engine("inspect", cid))[0]["NetworkSettings"]["Networks"][network]

    def execute(cid, *args, data=None):
        return engine("exec", "-i", cid, *args, data=data)

    # Podman's default rootless pasta network cannot attach the two internal bridges.
    router = container("--network", "bridge", "--sysctl", "net.ipv4.ip_forward=1", "-p", "127.0.0.1::2222",
                       cmd="dropbearkey -t ed25519 -f /etc/dropbear/dropbear_ed25519_host_key "
                           ">/dev/null && exec dropbear -FEs -p 2222")
    interfaces = []
    for network in (lan, wan):
        engine("network", "connect", network, router)
        ip = endpoint(router, network)["IPAddress"]
        interfaces.append(execute(router, "sh", "-c",
                                  f"ip -o -4 addr | awk '$4 ~ /^{ip}\\// {{print $2}}'").split("@")[0])
    # The container lacks netifd. Give ubus the two real container interface names.
    execute(router, "sh", "-c", "cat >/bin/ubus && chmod +x /bin/ubus", data=f"""#!/bin/sh
case "$2" in
network.interface.lan) echo '{{"l3_device":"{interfaces[0]}"}}';;
network.interface.wan) echo '{{"l3_device":"{interfaces[1]}"}}';;
esac
""")
    tablet = container("--network", lan)
    adult = container("--network", lan)
    site = container("--network", wan)
    if classroom:
        engine("network", "connect", lan, classroom)
        cleanup.callback(engine, "network", "disconnect", lan, classroom)
        classroom_ip = endpoint(classroom, lan)["IPAddress"]

    def check_classroom():
        for path, marker in [("/lessons.html", "The Good Samaritan"), ("/status/", "200 OK")]:
            request = f"GET {path} HTTP/1.1\r\nHost: 127.0.0.9:8080\r\nConnection: close\r\n\r\n"
            # Keep stdin open while Caddy waits for the upstream classroom.
            answer = execute(tablet, "sh", "-c", f"(cat; sleep 2) | nc {classroom_ip} 8080", data=request)
            assert answer.startswith("HTTP/1.1 200") and marker in answer, answer[:120]
        print("Paused tablet reached the disposable lesson and Kolibri over LAN", flush=True)

    tablet_ip = endpoint(tablet, lan)["IPAddress"]
    adult_ip = endpoint(adult, lan)["IPAddress"]
    site_ip = endpoint(site, wan)["IPAddress"]
    mac = endpoint(tablet, lan)["MacAddress"].upper()
    for client in (tablet, adult):
        execute(client, "ip", "route", "add", site_ip, "via", endpoint(router, lan)["IPAddress"])
        execute(site, "ip", "route", "add", endpoint(client, lan)["IPAddress"],
                "via", endpoint(router, wan)["IPAddress"])

    # Serve a classroom resource over LAN and a website behind the test router.
    for node, body in ((adult, "offline-lesson"), (site, "outside-page")):
        execute(node, "sh", "-ec", f"mkdir /tmp/lesson; echo {body} > /tmp/lesson/book.txt")
        engine("exec", "-d", node, "uhttpd", "-f", "-p", "0.0.0.0:8080", "-h", "/tmp/lesson")

    def http(client, dest):
        request = subprocess.run([ENGINE, "exec", client, "uclient-fetch", "-4", "-q", "-T", "2",
                                  "-O", "-", f"http://{dest}:8080/book.txt"], capture_output=True,
                                 text=True, timeout=6)
        return request.stdout.strip() if request.returncode == 0 else None

    def web_check(blocked):
        assert http(tablet, site_ip) == (None if blocked else "outside-page")
        assert http(adult, site_ip) == "outside-page"
        assert http(tablet, adult_ip) == "offline-lesson"
        if classroom and blocked:
            check_classroom()

    def reaches(client, dest):
        return subprocess.run([ENGINE, "exec", client, "ping", "-c", "1", "-W", "1", dest],
                              stdout=subprocess.DEVNULL).returncode == 0

    assert reaches(tablet, site_ip) and reaches(adult, site_ip) and reaches(tablet, adult_ip)
    web_check(False)
    parent = home / ".local/share/flask-and-lamp/parent"
    folder = parent / "router"
    folder.mkdir(mode=0o700, parents=True)
    parent.chmod(0o700)
    port = engine("port", router, "2222/tcp").split(":")[-1]
    (folder / "config.json").write_text(json.dumps(dict(host="127.0.0.1", port=int(port))))
    host = subprocess.check_output(["ssh-keyscan", "-p", port, "-t", "ed25519", "127.0.0.1"],
                                   stderr=subprocess.DEVNULL)
    (folder / "known_hosts").write_bytes(host)
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(folder / "leases_ed25519")],
                   check=True)
    public = (folder / "leases_ed25519.pub").read_text()
    execute(router, "sh", "-c", "umask 077; cat >/etc/dropbear/authorized_keys",
            data='command="/bin/cat /tmp/dhcp.leases",no-port-forwarding,no-pty ' + public)
    execute(router, "sh", "-c", "cat >/tmp/dhcp.leases", data=f"0 {mac} {tablet_ip} Tablet cid\n")
    person = dict(name="Sam", devices=[dict(mac=mac, name="Toy tablet")], pauses=[], lists=[])
    (parent / "plan.json").write_text(json.dumps(dict(people=[person], lists=[])))
    # The test SSH endpoint is loopback. Normal planner connections require a private LAN address.
    execute(router, "sh", "-c", "echo 'config system' > /etc/config/system; "
            "uci set system.@system[0].zonename=Etc/UTC")
    script = """import dashboard, router, schedule
schedule.timer_running = lambda: True
router.PRIVATE = (router.IPv4Network('127.0.0.0/8'),)
dashboard.main()
"""
    proc = subprocess.Popen([sys.executable, "-c", script, "--port", "0"], stdout=subprocess.PIPE,
                            cwd=ROOT / "parent", text=True, env=dict(os.environ, HOME=str(home)))
    cleanup.callback(proc.wait)
    cleanup.callback(proc.terminate)
    proc.stdout.readline()
    link = proc.stdout.readline().strip()
    chromium = cleanup.enter_context(sync_playwright()).chromium.launch()
    cleanup.callback(chromium.close)
    page = chromium.new_page(viewport={"width": 375, "height": 820})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(link)
    if scenario:
        scenario(home, page, container, endpoint, execute, http, router, tablet, adult, site, lan, wan)
        assert not errors, errors
        return
    baseline = execute(router, "nft", "list", "tables")
    # If the IP changes between verification and confirmation, no trial may start.
    page.get_by_role("button", name="Test pause for Toy tablet").click()
    expect(page.locator("#pair")).to_be_visible()
    first_key = page.input_value("#trial-line")
    execute(router, "sh", "-c", "cat >>/etc/dropbear/authorized_keys", data=first_key + "\n")
    page.click("#verify")
    page.check("#consent")
    execute(router, "sh", "-c", "cat >/tmp/dhcp.leases", data=f"0 {mac} {adult_ip} Tablet cid\n")
    page.click("#begin")
    expect(page.locator("#trial-status")).to_contain_text("IP address changed")
    assert execute(router, "nft", "list", "tables") == baseline
    page.click("#end-test")
    execute(router, "sh", "-c", "cat >/tmp/dhcp.leases", data=f"0 {mac} {tablet_ip} Tablet cid\n")
    for early in (True, False):
        page.get_by_role("button", name="Test pause for Toy tablet").click()
        expect(page.locator("#pair")).to_be_visible()
        key = page.input_value("#trial-line")
        assert key.startswith('command="case ') and "no-port-forwarding" in key
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if early:
            page.click("#verify")
            expect(page.locator("#trial-status")).to_contain_text("did not confirm")
        execute(router, "sh", "-c", "cat >>/etc/dropbear/authorized_keys", data=key + "\n")
        page.click("#verify")
        expect(page.locator("#consent")).to_be_visible()
        expect(page.locator("#begin")).to_be_disabled()
        assert reaches(tablet, site_ip)
        page.check("#consent")
        page.click("#begin")
        expect(page.locator("#trial-status")).to_contain_text("Pause confirmed")
        assert not reaches(tablet, site_ip)
        assert reaches(adult, site_ip) and reaches(tablet, adult_ip)
        web_check(True)
        added = set(execute(router, "nft", "list", "tables").splitlines()) - set(baseline.splitlines())
        assert len(added) == 1
        table = added.pop().split()[-1]
        assert table.startswith("lamp_")
        rules = execute(router, "nft", "list", "table", "inet", table)
        assert "timeout 10m" in rules and "packets 0 " not in rules
        if early:
            page.click("#end-test")
        else:
            if os.getenv("LAMP_FULL_TIMERS"):
                time.sleep(601)
            else:
                # Shorten just this disposable element to exercise kernel expiry within seconds.
                execute(router, "nft", "-f", "-", data=(
                    f"flush set inet {table} clients\n"
                    f"add element inet {table} clients {{ {mac} timeout 2s }}\n"))
                assert not reaches(tablet, site_ip)
                time.sleep(2.2)
            assert reaches(tablet, site_ip)
        expect(page.locator("#trial")).to_be_hidden(timeout=12000)
        remaining = execute(router, "nft", "list", "tables")
        assert remaining == baseline, (remaining, baseline)
        assert reaches(tablet, site_ip) and reaches(adult, site_ip)
    web_check(False)
    print("Verified trial, both LAN clients, early resume and expiry", flush=True)

    def tick():
        code = """import router, schedule
router.PRIVATE = (router.IPv4Network('127.0.0.0/8'),)
schedule.Weekly(schedule.DATA).tick()
"""
        subprocess.run([sys.executable, "-c", code], cwd=ROOT / "parent", check=True,
                       env=dict(os.environ, HOME=str(home)))

    def approve_week(first, manual=False):
        if first:
            label = "Pair for manual pauses · " if manual else "Set schedule for "
            page.get_by_role("button", name=label + "Toy tablet").click()
            expect(page.locator("#week-pair")).to_be_visible()
            key = page.input_value("#week-line")
            assert "no-port-forwarding" in key and "lamp-week-renew" in key
            execute(router, "sh", "-c", "cat >>/etc/dropbear/authorized_keys", data=key + "\n")
        else:
            page.click("#week-review")
            expect(page.locator("#week-pair")).to_be_hidden()
        page.click("#week-verify")
        expect(page.locator("#week-zone")).to_contain_text("Etc/UTC")
        expect(page.locator("#week-enable")).to_be_disabled()
        if manual:
            expect(page.locator("#week-enable")).to_have_text("Enable manual pauses")
        assert reaches(tablet, site_ip)
        page.check("#week-consent")
        page.click("#week-enable")
        expect(page.locator("#week-state")).to_have_text("Ready to pause" if manual else "Internet paused")

    approve_week(True, manual=True)
    web_check(False)
    page.once("dialog", lambda dialog: dialog.dismiss())
    page.click("#week-pause")
    web_check(False)
    page.once("dialog", lambda dialog: dialog.accept())
    page.focus("#week-pause")
    page.keyboard.press("Enter")
    expect(page.locator("#week-state")).to_have_text("Manual pause")
    expect(page.locator("#week-allow")).to_be_focused()
    expect(page.locator("#live-report")).to_contain_text("Scheduled return")
    page.set_viewport_size({"width": 320, "height": 800})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    tick()
    web_check(True)
    page.get_by_role("button", name="Resume now").press("Enter")
    expect(page.locator("#week-state")).to_have_text("Ready to pause")
    expect(page.locator("#week-pause")).to_be_focused()
    tick()
    web_check(False)
    page.once("dialog", lambda dialog: dialog.accept())
    page.click("#week-pause")
    expect(page.locator("#week-state")).to_have_text("Manual pause")
    web_check(True)
    # Advance only the disposable owner's deadline and run a fresh worker.
    schedule = parent / "schedule.json"
    entry = json.loads(schedule.read_text())
    assert entry["pause_until"] == entry["checked"] + 1800
    entry["pause_until"] = int(time.time()) - 1
    schedule.write_text(json.dumps(entry))
    tick()
    web_check(False)
    expect(page.locator("#week-state")).to_have_text("Ready to pause", timeout=20000)
    print("Verified manual pairing, cancel, pause, renewal, early resume and expiry", flush=True)

    now = datetime.now(timezone.utc)
    page.select_option("#days", "daily")
    page.fill("#start", (now - timedelta(minutes=5)).strftime("%H:%M"))
    page.fill("#end", (now + timedelta(minutes=15)).strftime("%H:%M"))
    page.click("#add-pause button")
    approve_week(False)
    web_check(True)
    assert not reaches(tablet, site_ip)
    assert reaches(adult, site_ip) and reaches(tablet, adult_ip)
    for width in (320, 375, 768, 1280):
        page.set_viewport_size({"width": width, "height": 800})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    tick()
    assert not reaches(tablet, site_ip)
    assert reaches(adult, site_ip)
    if os.getenv("LAMP_FULL_TIMERS") or os.getenv("LAMP_CHECK_OFFLINE"):
        print("Stopping renewals for a real 90-second timeout", flush=True)
        time.sleep(92)
        assert reaches(tablet, site_ip) and reaches(adult, site_ip)
        print("Access restored after missed renewals", flush=True)
        tick()
        assert not reaches(tablet, site_ip)
    page.click("#week-allow")
    expect(page.locator("#week-state")).to_contain_text("Allowed until")
    tick()
    assert reaches(tablet, site_ip)
    web_check(False)
    page.click("#week-disable")
    expect(page.locator("#week-state")).to_have_text("Disabled")
    approve_week(False)
    assert not reaches(tablet, site_ip)
    page.click("#pauses button")
    expect(page.locator("#live-report")).to_contain_text("Draft changes")
    tick()
    assert not reaches(tablet, site_ip)
    execute(router, "sh", "-c", "cat >/tmp/dhcp.leases", data=f"0 {mac} {adult_ip} Changed cid\n")
    tick()
    assert reaches(tablet, site_ip) and reaches(adult, site_ip)
    web_check(False)
    assert json.loads((parent / "schedule.json").read_text())["state"] == "skipped"
    page.once("dialog", lambda dialog: dialog.accept())
    page.click("#week-disconnect")
    expect(page.locator("#live-week")).to_be_hidden()
    assert not (parent / "schedule.json").exists()
    assert not (folder / "weekly_ed25519").exists()
    assert execute(router, "nft", "list", "tables") == baseline
    print("Verified weekly activation, renewal, override, disable, draft isolation and lease change")
    # This standard router uses only its own dnsmasq. No cloud DNS or external network.
    lan_ip = endpoint(router, lan)["IPAddress"]
    execute(router, "mkdir", "-p", "/var/run")
    execute(router, "dnsmasq", "-C", "/dev/null", "-R", "-h", "--address=/example/" + site_ip)
    lease = f"0 {mac} {tablet_ip} Tablet cid\n"
    execute(router, "sh", "-c", "cat >/tmp/dhcp.leases", data=lease)

    def lookup(client, domain, blocked=False):
        result = execute(client, "sh", "-c", f"nslookup -type=A {domain} {lan_ip} || true")
        assert ("NXDOMAIN" if blocked else "Address: " + site_ip) in result, result

    def dns_check(blocked):
        for name in ("games.example", "play.games.example"):
            lookup(tablet, name, blocked)
            lookup(adult, name)
        lookup(tablet, "math.games.example")
        lookup(tablet, "read.math.games.example")
        lookup(tablet, "notgames.example")

    def tcp_lookup(client, blocked):
        # DNS over TCP prefixes the same query with a two-byte length.
        query = (bytes.fromhex("5678 0100 0001 0000 0000 0000") +
                 b"\x05games\x07example\x00\x00\x01\x00\x01")
        result = subprocess.run([ENGINE, "exec", "-i", client, "nc", lan_ip, "53"],
                                input=len(query).to_bytes(2, "big") + query,
                                capture_output=True, timeout=6, check=True).stdout
        assert len(result) >= 14 and result[2:4] == query[:2], result
        assert result[5] & 15 == (3 if blocked else 0)
        if not blocked:
            assert result[8:10] != bytes(2)

    def renew_sites():
        code = """import filters, router
router.PRIVATE = (router.IPv4Network('127.0.0.0/8'),)
filters.Filters(filters.DATA).tick()
"""
        subprocess.run([sys.executable, "-c", code], cwd=ROOT / "parent", check=True,
                       env=dict(os.environ, HOME=str(home)))

    def approve_sites(first=False):
        if first:
            page.get_by_role("button", name="Filter sites for Toy tablet").click()
            expect(page.locator("#sites-pair")).to_be_visible()
            key = page.input_value("#sites-line")
            assert "no-port-forwarding" in key and "lamp-sites-renew" in key and len(key) < 3000
            execute(router, "sh", "-c", "cat >>/etc/dropbear/authorized_keys", data=key + "\n")
        else:
            page.click("#sites-review")
            expect(page.locator("#sites-pair")).to_be_hidden()
        expect(page.locator("#sites-rules")).to_contain_text("math.games.example")
        expect(page.locator("#sites-rules")).not_to_contain_text("read.math.games.example")
        page.click("#sites-verify")
        expect(page.locator("#sites-consent")).to_be_visible()
        expect(page.locator("#sites-enable")).to_be_disabled()
        if first:
            dns_check(False)
            assert execute(router, "nft", "list", "tables") == baseline
        page.check("#sites-consent")
        page.click("#sites-enable")
        expect(page.locator("#sites")).to_be_hidden()
        expect(page.locator("#sites-state")).to_have_text("Filter active")

    page.set_viewport_size({"width": 320, "height": 760})
    expect(page.locator("#dns-review")).to_be_hidden()
    for index, (name, kind, domains) in enumerate([
        ("Games", "block", "games.example\nread.math.games.example"),
        ("Homework", "allow", "math.games.example")
    ]):
        page.click("#new-list")
        page.fill("#title", name)
        page.select_option("#kind", kind)
        page.fill("#domains", domains)
        page.click("#edit-list .primary")
        page.locator("#choices input").nth(index).check()
        expect(page.locator("#choices input").nth(index)).to_be_enabled()
    approve_sites(True)
    dns_check(True)
    web_check(False)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    tcp_lookup(tablet, True)
    tcp_lookup(adult, False)
    page.locator("#library button").first.click()
    page.fill("#domains", "games.example\nvideo.example")
    page.click("#edit-list .primary")
    expect(page.locator("#sites-report")).to_contain_text("Draft changes")
    renew_sites()
    lookup(tablet, "video.example")
    approve_sites()
    lookup(tablet, "video.example", True)
    lookup(adult, "video.example")
    dns_check(True)
    record = json.loads((parent / "filters.json").read_text())
    table = "lamp_sites_" + record["tag"]
    rules = execute(router, "nft", "list", "table", "ip", table)
    assert "timeout 1m30s" in rules and "packets 0 " not in rules, rules
    if os.getenv("LAMP_CHECK_OFFLINE") or os.getenv("LAMP_FULL_TIMERS"):
        print("Stopping filter renewals for 90 seconds", flush=True)
        time.sleep(92)
        expect(page.locator("#sites-state")).to_have_text("Filtering unconfirmed", timeout=17000)
    else:
        execute(router, "nft", "-f", "-", data=(
            f"flush set ip {table} clients\nadd element ip {table} clients {{ {mac} timeout 2s }}\n"))
        time.sleep(2.2)
    dns_check(False)
    renew_sites()
    dns_check(True)
    # The second resolver can fail without stopping the ordinary household resolver.
    execute(router, "sh", "-c", f"kill $(cat /var/run/{table}/pid)")
    lookup(adult, "games.example")
    renew_sites()
    dns_check(True)
    execute(router, "sh", "-c", "cat >/tmp/dhcp.leases", data=lease + f"0 {mac} {adult_ip} Other cid\n")
    renew_sites()
    dns_check(False)
    assert json.loads((parent / "filters.json").read_text())["state"] == "skipped"
    execute(router, "sh", "-c", "cat >/tmp/dhcp.leases", data=lease)
    renew_sites()
    dns_check(True)
    page.click("#sites-disable")
    expect(page.locator("#sites-state")).to_have_text("Disabled")
    dns_check(False)
    approve_sites()
    dns_check(True)
    if os.getenv("LAMP_SYSTEMD_TEST"):
        # Exercise the same two workers together after the dashboard exits.
        now = datetime.now(timezone.utc)
        page.select_option("#days", "daily")
        page.fill("#start", (now - timedelta(minutes=5)).strftime("%H:%M"))
        page.fill("#end", (now + timedelta(minutes=15)).strftime("%H:%M"))
        page.click("#add-pause button")
        approve_week(True)
        page.click("#logout")
        proc.wait(timeout=5)
        unit = prefix + "-timer-check"
        code = """import router, runpy
router.PRIVATE = (router.IPv4Network('127.0.0.0/8'),)
runpy.run_path('worker.py', run_name='__main__')
"""
        started = int(time.time())
        subprocess.run(["systemd-run", "--user", "--unit", unit, "--collect",
                        "--on-calendar=*-*-* *:*:00,30", "--timer-property=AccuracySec=1s",
                        "--working-directory=" + str(ROOT / "parent"), "--setenv=HOME=" + str(home),
                        "--property=UMask=0077", "--property=NoNewPrivileges=yes",
                        sys.executable, "-c", code], check=True)
        cleanup.callback(subprocess.run, ["systemctl", "--user", "stop", unit + ".timer"])
        time.sleep(95)
        for path, state in [("schedule.json", "paused"), ("filters.json", "active")]:
            current = json.loads((parent / path).read_text())
            assert current["checked"] > started + 50 and current["state"] == state
        dns_check(True)
        web_check(True)
        print("Both controls renewed together after sign-out beyond the 90-second timeout")
        return
    page.once("dialog", lambda dialog: dialog.accept())
    page.click("#sites-disconnect")
    expect(page.locator("#live-sites")).to_be_hidden()
    dns_check(False)
    assert execute(router, "nft", "list", "tables") == baseline
    tcp_lookup(tablet, False)
    assert not (parent / "filters.json").exists() and not (folder / "sites_ed25519").exists()
    execute(router, "test", "!", "-d", "/var/run/" + table)
    print("Verified local DNS blocks, exceptions, updates, expiry, recovery and disconnect")
    page.click("#logout")
    assert not errors, errors
    print("OpenWrt trial passed with two LAN clients, early resume and kernel expiry")


if __name__ == "__main__":
    with ExitStack() as cleanup:
        rehearsal(cleanup, Path(cleanup.enter_context(tempfile.TemporaryDirectory())))
