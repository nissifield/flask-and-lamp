"""Real Dropbear and nftables on a disposable LAN with two students and one adult."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile

from playwright.sync_api import expect
from trial import ROOT, rehearsal


def two_students(home, page, container, endpoint, execute, http, router, tablet, adult, site, lan, wan):
    phone = container("--network", lan)
    gateway = endpoint(router, lan)["IPAddress"]
    outside = endpoint(site, wan)["IPAddress"]
    classroom = endpoint(adult, lan)["IPAddress"]
    phone_ip = endpoint(phone, lan)["IPAddress"]
    mac = endpoint(phone, lan)["MacAddress"].upper()
    first = endpoint(tablet, lan)["MacAddress"].upper()
    execute(phone, "ip", "route", "add", outside, "via", gateway)
    execute(site, "ip", "route", "add", phone_ip, "via", endpoint(router, wan)["IPAddress"])
    execute(router, "sh", "-c", "cat >>/tmp/dhcp.leases", data=f"0 {mac} {phone_ip} Phone cid2\n")
    execute(router, "mkdir", "-p", "/var/run")
    execute(router, "dnsmasq", "-C", "/dev/null", "-R", "-h", "--address=/example/" + outside)
    baseline = execute(router, "nft", "list", "tables")
    folder = home / ".local/share/flask-and-lamp/parent/router"
    tablet_ip = endpoint(tablet, lan)["IPAddress"]
    token = secrets.token_hex(32)

    def child(action):
        # Simulate the LAN gateway passing the tablet's peer IP to the child handler.
        code = """import json, router, schedule, sys
schedule.timer_running = lambda: True
router.PRIVATE = (router.IPv4Network('127.0.0.0/8'),)
from child_access import DATA, arm, handle
peer, action = sys.argv[1:]
if action == 'pair':
    arm(DATA, peer)
print(json.dumps(handle(DATA, peer, action, sys.stdin.read())))
"""
        reply = json.loads(subprocess.check_output(
            [sys.executable, "-c", code, tablet_ip, action], cwd=ROOT / "parent",
            input=token, text=True, env=dict(os.environ, HOME=str(home))))
        assert {"filter", "adult", "custom", "rules", "hagezi"}.isdisjoint(reply)
        return reply

    def policy(client, blocked=None, paused=False):
        for host in ("games.example", "video.example", "safe.example"):
            answer = execute(client, "sh", "-c", f"nslookup -type=A {host} {gateway} || true")
            assert ("NXDOMAIN" if blocked == host else "Address: " + outside) in answer, answer
        assert http(client, outside) == (None if paused else "outside-page")
        if client != adult:
            assert http(client, classroom) == "offline-lesson"

    def add_block(name, host):
        page.click("#new-list")
        page.fill("#title", name)
        page.fill("#domains", host)
        page.click("#edit-list .primary")
        page.get_by_label("Block · " + name).check()
        expect(page.get_by_label("Block · " + name)).to_be_enabled()

    def pair(name, mode, initial):
        week = mode == "week"
        if initial:
            page.check("#pair-both")
        label = ("Pair for manual pauses · " if week else "Filter sites for ") + name
        page.get_by_role("button", name=label).click()
        if initial:
            expect(page.locator(f"#{mode}-pair")).to_be_visible()
            line = page.input_value(f"#{mode}-line")
            assert line.startswith('command="') and "flask-lamp-device-" in line
            assert len(line) < 3000 and "lamp-week-renew" in line and "lamp-sites-renew" in line
            execute(router, "sh", "-c", "cat >>/etc/dropbear/authorized_keys", data=line + "\n")
        else:
            expect(page.locator(f"#{mode}-scope")).to_contain_text("Reusing")
            expect(page.locator(f"#{mode}-pair")).to_be_hidden()
        page.click(f"#{mode}-verify")
        expect(page.locator(f"#{mode}-consent")).to_be_visible()
        expect(page.locator(f"#{mode}-enable")).to_be_disabled()
        page.check(f"#{mode}-consent")
        page.click(f"#{mode}-enable")
        expect(page.locator("#weekly" if week else "#sites")).to_be_hidden()
        expect(page.locator(f"#{mode}-state")).to_have_text("Ready to pause" if week else "Filter active")

    def tick():
        code = """import router,runpy
router.PRIVATE = (router.IPv4Network('127.0.0.0/8'),)
runpy.run_path('worker.py',run_name='__main__')
"""
        subprocess.run([sys.executable, "-c", code], cwd=ROOT / "parent", check=True,
                       env=dict(os.environ, HOME=str(home)))

    def confirm(selector):
        page.once("dialog", lambda d: d.accept())
        page.click(selector)

    page.set_viewport_size({"width": 320, "height": 800})
    add_block("Games", "games.example")
    pair("Toy tablet", "week", True)
    page.get_by_role("button", name="Manage Toy tablet").press("Enter")
    expect(page.locator("#live-title")).to_be_focused()
    page.keyboard.press("Tab")
    expect(page.locator("#week-pause")).to_be_focused()
    policy(tablet)
    pair("Toy tablet", "sites", False)
    policy(tablet, "games.example")
    policy(phone)
    page.fill("#person", "Alex")
    page.click("#add-person button")
    expect(page.locator("#heading")).to_have_text("Alex")
    expect(page.locator("#live-week")).to_be_hidden()
    expect(page.locator("#live-sites")).to_be_hidden()
    expect(page.locator("#pair-both")).not_to_be_checked()
    page.click("#refresh")
    expect(page.locator("#refresh")).to_be_enabled()
    if not page.locator("#assign").evaluate("e => e.open"):
        page.click("#assign summary")
    page.select_option("#lease", mac)
    page.fill("#device", "Reading phone")
    page.click("#add-device button")
    expect(page.locator("#devices")).to_contain_text("Reading phone")
    add_block("Movies", "video.example")
    pair("Reading phone", "sites", True)
    page.get_by_role("button", name="Manage Reading phone").press("Enter")
    expect(page.locator("#active-sites")).to_be_focused()
    page.keyboard.press("Tab")
    expect(page.locator("#sites-review")).to_be_focused()
    policy(phone, "video.example")
    pair("Reading phone", "week", False)
    expect(page.locator("#control-device option")).to_have_count(2)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    print("Verified one key per device in either order and separate profile filters", flush=True)
    page.select_option("#control-device", first)
    expect(page.locator("#live-device")).to_contain_text("Toy tablet")
    paired = child("pair")
    assert paired["state"] == "available" and not paired["can_request"]
    confirm("#week-pause")
    expect(page.locator("#week-state")).to_have_text("Manual pause")
    schedule = folder.parent / "schedule.json"
    paused = json.loads(schedule.read_text())
    assert paused["pause_until"] == paused["checked"] + 1800
    tick()
    policy(tablet, "games.example", True)
    policy(phone, "video.example")
    policy(adult)
    page.select_option("#control-device", mac)
    confirm("#week-pause")
    expect(page.locator("#week-state")).to_have_text("Manual pause")
    tick()
    policy(tablet, "games.example", True)
    policy(phone, "video.example", True)
    policy(adult)
    # A missing lease must release just that device. A new worker restores
    # both controls after the same device address and lease return.
    leases = execute(router, "cat", "/tmp/dhcp.leases")
    execute(router, "sh", "-c", "cat >/tmp/dhcp.leases", data=f"0 {mac} {phone_ip} Phone cid2\n")
    tick()
    policy(tablet)
    policy(phone, "video.example", True)
    policy(adult)
    execute(router, "sh", "-c", "cat >/tmp/dhcp.leases", data=leases + "\n")
    tick()
    pending = child("request")
    assert pending["state"] == "paused" and pending["request"] == "pending"
    assert pending["next"] == paused["pause_until"] and not pending["can_request"]
    policy(tablet, "games.example", True)
    policy(phone, "video.example", True)
    # Approve the tablet while the second child's phone is selected.
    approve = page.get_by_role("button", name="Approve 30 minutes for Sam")
    expect(approve).to_be_enabled(timeout=20000)
    approve.press("Enter")
    expect(page.locator("#time-result")).to_contain_text("Approved 30 minutes for Sam")
    expect(page.locator("#week-state")).to_have_text("Manual pause")
    expect(approve).to_have_count(0)
    page.select_option("#control-device", first)
    expect(page.locator("#week-state")).to_contain_text("Allowed until")
    approved = json.loads(schedule.read_text())
    assert approved["allow_until"] == approved["checked"] + 1800
    assert approved["pause_until"] == 0
    tick()
    status = child("status")
    assert status["state"] == "available" and status["request"] == "approved"
    assert not status["can_request"]
    policy(tablet, "games.example")
    policy(phone, "video.example", True)
    policy(adult)
    print("Verified child request and parent approval restored only the tablet, retaining DNS filters", flush=True)
    confirm("#week-disconnect")
    expect(page.locator("#refresh-status")).to_contain_text("Keep the shared key")
    tick()
    policy(tablet, "games.example")
    policy(phone, "video.example", True)
    assert not (folder / "weekly_ed25519").exists()
    assert not schedule.with_suffix(".child").exists()
    assert (folder / "sites_ed25519").exists()
    confirm("#sites-disconnect")
    expect(page.locator("#refresh-status")).to_contain_text("Remove flask-lamp-device-")
    tick()
    policy(tablet)
    policy(phone, "video.example", True)
    expect(page.locator("#live-week")).to_be_hidden()
    expect(page.locator("#live-sites")).to_be_hidden()
    page.select_option("#control-device", mac)
    expect(page.locator("#live-device")).to_contain_text("Reading phone")
    confirm("#sites-disconnect")
    expect(page.locator("#refresh-status")).to_contain_text("Keep the shared key")
    tick()
    policy(phone, paused=True)
    confirm("#week-disconnect")
    expect(page.locator("#live-week")).to_be_hidden()
    policy(phone)
    policy(adult)
    assert execute(router, "nft", "list", "tables") == baseline
    assert not list(folder.glob("sites*_ed25519")) and not list(folder.glob("weekly*_ed25519"))
    page.click("#logout")
    print("Verified simultaneous pauses, restart, independent resume and full disconnect")


if __name__ == "__main__":
    with ExitStack() as stack:
        rehearsal(stack, Path(stack.enter_context(tempfile.TemporaryDirectory())), scenario=two_students)
