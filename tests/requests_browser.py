"""Exercise parent extra-time decisions in a browser with fictional devices and mocked HTTP."""
from copy import deepcopy
import os
from pathlib import Path
from urllib.parse import urlsplit

from held_route import expect_held_route
from playwright.sync_api import expect, sync_playwright

PARENT = Path(__file__).resolve().parents[1] / "parent"


def check(page):
    page.set_viewport_size({"width": 320, "height": 800})
    page.clock.install()
    now = page.evaluate("Math.floor(Date.now()/1000)")
    plan = dict(people=[], lists=[])
    all_devices = dict(weekly=[], sites=[])
    for i, profile in enumerate(["Sam", "Alex"], 1):
        device = dict(name="Tablet", mac=f"02:00:00:00:00:0{i}")
        plan["people"].append(dict(name=profile, devices=[device], lists=[], pauses=[]))
        all_devices["weekly"].append(dict(device=dict(**device, profile=profile, ip=f"192.168.4.{i}0"),
            tag=str(i)*12, pauses=[], state="paused", timer=True, checked=now, enabled=True,
            due=True, allow_until=0, pause_until=now+1800, zone="UTC",
            time_request=dict(id=str(i)*32, minutes=30, created=now, expires=now+900)))
    first, second = all_devices["weekly"]
    errors, pending, old_poll = [], [], []
    page.on("pageerror", lambda error: errors.append(str(error)))

    def respond(route):
        path = urlsplit(route.request.url).path
        if path in ("/theme.css", "/theme.js"):
            route.fulfill(path=PARENT.parent / "portal" / path[1:])
        elif path in ("/", "/app.js", "/learning.js", "/providers.js", "/app.css"):
            route.fulfill(path=PARENT / (path[1:] or "index.html"))
        elif path == "/open":
            route.fulfill(json=dict(key="test", plan=plan, pairings=all_devices))
        elif path in ("/time/approve", "/time/decline"):
            pending.append(route)
        elif path == "/pairings":
            route.fulfill(json=all_devices)
        else:
            route.fulfill(json={})

    page.route("**/*", respond)
    page.goto("https://planner.invalid/#test")
    result = page.locator("#time-result")
    requests = page.locator("#time-list")
    approve = page.get_by_role("button", name="Approve 30 minutes for Alex")
    decline = page.get_by_role("button", name="Decline for Sam")
    expect(page.locator("#time-count")).to_have_text("2 pending")
    # This older response has no regional resource catalogue.
    expect(page.locator("#paperwork")).to_be_hidden()
    expect(page.locator('option[value="paperwork"]')).to_have_count(0)
    expect(requests).to_contain_text("Expires at")
    assert page.evaluate("document.documentElement.scrollWidth <= 320")
    assert page.evaluate("getComputedStyle(document.body).color === 'rgb(34, 55, 30)'")
    approve.focus()
    page.evaluate("refreshControls()")
    expect(approve).to_be_focused()
    stale = deepcopy(all_devices)
    page.route("**/pairings", lambda route: old_poll.append(route), times=1)
    with expect_held_route(page, "**/pairings", old_poll):
        page.evaluate("window.latePoll = refreshControls(); true")
    with expect_held_route(page, "**/time/approve", pending):
        approve.press("Enter")
    expect(result).to_be_focused()
    expect(decline).to_be_disabled()
    expect(page.locator("#time-list")).to_have_attribute("aria-busy", "true")
    assert pending[0].request.post_data_json == dict(id="2"*32, mac=second["device"]["mac"], tag=second["tag"])
    second.pop("time_request")
    second.update(allow_until=now+1800, state="released", due=False)
    pending.pop().fulfill(json=all_devices)
    expect(result).to_contain_text("Approved 30 minutes for Alex")
    old_poll.pop().fulfill(json=stale)
    page.evaluate("window.latePoll")
    expect(approve).to_have_count(0)
    expect(decline).to_be_enabled()
    expect(page.locator("#live-device")).to_contain_text("Sam")
    with expect_held_route(page, "**/time/decline", pending):
        decline.press("Enter")
    assert pending[0].request.post_data_json == dict(id="1"*32, mac=first["device"]["mac"], tag=first["tag"])
    request = first.pop("time_request")
    pending.pop().fulfill(json=all_devices)
    expect(result).to_contain_text("Declined the request from Sam")
    expect(requests.get_by_role("button")).to_have_count(0)
    first["time_request"] = dict(request, expires=page.evaluate("Date.now()/1000 + 5"))
    page.evaluate("refreshControls()")
    decline.focus()
    page.clock.fast_forward(6000)
    expect(result).to_contain_text("expired")
    expect(result).to_be_focused()
    expect(decline).to_have_count(0)
    first["time_request"] = dict(request, id="3"*32)
    page.evaluate("refreshControls()")
    with expect_held_route(page, "**/time/decline", pending):
        decline.click()
    pending.pop().fulfill(status=400, json={"error": "This request expired or was already answered."})
    expect(result).to_contain_text("already answered")
    expect(decline).to_be_enabled()
    with expect_held_route(page, "**/time/decline", pending):
        decline.click()
    page.locator("#logout").click()
    expect(page.get_by_role("heading", name="Planner locked")).to_be_focused()
    pending.pop().fulfill(json=deepcopy(all_devices))
    page.wait_for_function("!timeBusy")
    assert page.evaluate("plan === null && pairings === null")
    assert "192.168.4." not in page.content()
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
        check(browser.new_page())
        browser.close()
    print("Parent extra-time request controls passed")
