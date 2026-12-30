"""Check the family controls against a synthetic planner at phone width. No live device required."""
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
    game, reader = "example.game", "example.reader"
    apps = [dict(id=game, label="Toy game", minutes=12), dict(id=reader, label="Reader", minutes=22)]
    activity = dict(day=page.evaluate("new Date().toISOString().slice(0, 10)"),
                    seen=now, managed=True, minutes=54, apps=apps, suspended=[game])
    rules = dict(daily=60, bedtime=dict(days="daily", start="20:30", end="07:00"),
                 school=None, blocked_apps=[game])
    pairs = dict(weekly=[], sites=[])
    plan = dict(people=[], lists=[])
    for i, owner in enumerate(("Sam", "Alex"), 1):
        device = dict(name="Test tablet", mac=f"02:00:00:00:00:0{i}")
        plan["people"].append(dict(name=owner, devices=[device], lists=[], pauses=[]))
        pairs["weekly"].append(dict(tag=f"{i:012x}", enabled=True, timer=True, checked=now,
            device=dict(**device, profile=owner, ip=f"192.168.4.{i}0"), zone="UTC",
            state="released", due=False, pause_until=0, allow_until=0, pauses=[]))
    plan["people"][0]["goals"] = [dict(task="Fictional milestone", target="2028-05-04", stage="Planned")]
    first, second = pairs["weekly"]
    first.update(activity=activity, family=rules, remaining=6)
    errors, confirmations, saves = [], [], []
    page.on("pageerror", lambda error: errors.append(str(error)))

    def confirm(dialog):
        confirmations.append(dialog.message)
        if len(confirmations) == 1:
            dialog.dismiss()
        else:
            dialog.accept()

    def reply(route):
        path = urlsplit(route.request.url).path
        if path in ("/theme.css", "/theme.js"):
            route.fulfill(path=PARENT.parent / "portal" / path[1:])
        elif path in ("/", "/app.js", "/learning.js", "/providers.js", "/app.css"):
            route.fulfill(path=PARENT / (path[1:] or "index.html"))
        elif path == "/open":
            route.fulfill(json=dict(key="fixture", plan=plan, pairings=pairs))
        elif path == "/pairings":
            route.fulfill(json=pairs)
        elif path == "/weekly/family":
            saves.append(route)
        elif path == "/time/approve":
            assert route.request.post_data_json == dict(mac=first["device"]["mac"], tag=first["tag"],
                                                         id=first["time_request"]["id"])
            first.pop("time_request")
            first["allow_until"] = now + 1800
            route.fulfill(json=pairs)
        else:
            route.fulfill(json={})

    page.route("**/*", reply)
    page.on("dialog", confirm)
    page.goto("https://planner.invalid/#fixture")
    daily = page.locator("#daily")
    save = page.locator("#family-save")
    result = page.locator("#family-result")
    summary = page.locator("#daily-summary")
    progress = page.get_by_role("progressbar", name="Daily screen time used")
    details = page.locator("#family-details > summary")
    game_box = page.locator(f'#app-choices input[value="{game}"]')
    reader_box = page.locator(f'#app-choices input[value="{reader}"]')

    def poll():
        page.evaluate("refreshControls()")

    def fits():
        assert page.evaluate("document.documentElement.scrollWidth <= 320")

    expect(summary).to_contain_text("54 min of screen time today")
    expect(summary).to_contain_text("6 min left")
    expect(summary).to_contain_text("Low time")
    expect(progress).to_have_attribute("max", "60")
    expect(progress).to_have_attribute("value", "54")
    expect(page.locator("#activity-note")).to_contain_text("20:30")
    details.press("Enter")
    expect(game_box).to_be_checked()
    expect(page.locator("#app-choices")).to_contain_text("Suspended at last sync")
    expect(page.locator("#app-choices")).to_contain_text("Reader · example.reader · 22 min")
    expect(page.locator("#family-zone")).to_contain_text("UTC")
    fits()

    # Changing status during a poll must preserve draft settings and keyboard focus.
    daily.fill("105")
    page.locator("#bedtime").uncheck()
    page.locator("#school").check()
    page.select_option("#school-days", "weekdays")
    page.fill("#school-start", "08:15")
    page.fill("#school-end", "14:45")
    game_box.uncheck()
    reader_box.press("Space")
    apps[1]["minutes"] = 23
    activity["minutes"] = 55
    first["remaining"] = 5
    poll()
    expect(reader_box).to_be_focused()
    expect(reader_box).to_be_checked()
    expect(game_box).not_to_be_checked()
    expect(daily).to_have_value("105")
    expect(summary).to_contain_text("55 min")
    expect(page.locator("#school-start")).to_have_value("08:15")
    expect(result).to_contain_text("Unsaved edits")
    first["next"] = dict(at=now+120, pause=True)
    first["time_request"] = dict(id="a"*32, minutes=30, created=now, expires=now+900)
    poll()
    page.get_by_role("button", name="Approve 30 minutes for Sam").press("Enter")
    expect(page.locator("#time-result")).to_contain_text("Approved 30 minutes")
    expect(reader_box).to_be_checked()
    expect(daily).to_have_value("105")

    # Cancellation is a no-op. An accepted change carries the exact old rules and target.
    save.press("Enter")
    assert len(confirmations) == 1 and "Sam" in confirmations[0] and not saves
    draft = dict(daily=105, bedtime=None, school=dict(days="weekdays", start="08:15", end="14:45"),
                 blocked_apps=[reader])
    with expect_held_route(page, "**/weekly/family", saves):
        save.press("Enter")
    assert saves[0].request.post_data_json == dict(mac=first["device"]["mac"], tag=first["tag"],
                                                   previous=rules, rules=draft)
    expect(page.locator("#family-form")).to_have_js_property("inert", True)
    first.update(family=draft, remaining=50)
    saves.pop().fulfill(json=first)
    expect(result).to_contain_text("Saved")
    expect(summary).to_contain_text("50 min left")
    expect(page.locator("#app-choices")).to_contain_text("Release pending")
    expect(page.locator("#app-choices")).to_contain_text("Suspension not confirmed")
    activity["suspended"] = [reader]
    poll()
    expect(page.locator("#app-choices")).to_contain_text("Suspended at last sync")

    # No new app controls on stale, ordinary or unconsented phones. Retain the ability to release.
    activity["seen"] = now - 2800
    poll()
    expect(page.locator("#last-sync")).to_contain_text("stale")
    expect(game_box).to_be_disabled()
    expect(reader_box).to_be_enabled()
    activity.update(seen=now, managed=False)
    poll()
    expect(game_box).to_be_disabled()
    expect(page.locator("#app-note")).to_contain_text("Digital Wellbeing")
    activity.update(minutes=None, apps=[], suspended=[])
    first["remaining"] = None
    poll()
    expect(summary).to_contain_text("Screen time unavailable")
    expect(progress).to_have_count(0)
    expect(page.locator("#activity-note")).to_contain_text("Screen time settings")
    expect(game_box).to_have_count(0)
    expect(reader_box).to_be_checked()
    expect(page.locator("#app-choices")).not_to_contain_text("Reader")
    reader_box.uncheck()
    daily.fill("0")
    page.locator("#family-reset").click()
    expect(daily).to_have_value("105")
    expect(reader_box).to_be_checked()
    # Clearing all app blocks after consent is lost must still be possible.
    reader_box.uncheck()
    daily.fill("0")
    with expect_held_route(page, "**/weekly/family", saves):
        save.click()
    clear = dict(draft, blocked_apps=[], daily=0)
    assert saves[0].request.post_data_json["rules"] == clear
    first.update(family=clear)
    saves.pop().fulfill(json=first)
    expect(summary).to_contain_text("No daily limit")
    expect(page.locator("#app-choices")).to_be_empty()
    first["timer"] = False
    poll()
    expect(save).to_be_disabled()
    fits()

    # The device picker is also a profile switch. A cancelled change must
    # restore the original option without losing an unfinished work entry.
    page.remove_listener("dialog", confirm)
    page.select_option("#jump-to", "work-ref")
    page.press("#planner-jump button", "Enter")
    page.fill("#work-feedback", "Unfinished response")
    page.once("dialog", lambda dialog: dialog.dismiss())
    page.select_option("#control-device", second["device"]["mac"])
    expect(page.locator("#control-device")).to_have_value(first["device"]["mac"])
    expect(page.locator("#heading")).to_have_text("Sam")
    expect(page.locator("#work-feedback")).to_have_value("Unfinished response")

    # No family settings or reports should leak when switching the selected device.
    page.once("dialog", lambda dialog: dialog.accept())
    page.select_option("#control-device", second["device"]["mac"])
    expect(page.locator("#work-feedback")).to_have_value("")
    expect(page.locator("#heading")).to_have_text("Alex")
    page.on("dialog", confirm)
    expect(page.locator("#last-sync")).to_have_text("No report yet")
    expect(page.locator("#family-details")).to_have_js_property("open", False)
    details.press("Enter")
    expect(daily).to_have_value("0")
    expect(page.locator("#app-choices")).to_be_empty()
    daily.fill("90")
    with expect_held_route(page, "**/weekly/family", saves):
        save.click()
    assert saves[0].request.post_data_json["previous"] is None
    assert saves[0].request.post_data_json["tag"] == second["tag"]
    saves.pop().fulfill(status=400, json={"error": "Settings changed. Refresh before saving."})
    expect(result).to_contain_text("Settings changed")
    expect(daily).to_have_value("90")
    with expect_held_route(page, "**/weekly/family", saves):
        save.click()
    page.locator("#logout").click()
    expect(page.get_by_role("heading", name="Planner locked")).to_be_focused()
    saves.pop().fulfill(json=second)
    page.wait_for_function("!weekBusy")
    assert page.evaluate("plan === null && pairings === null && familyPrevious === null && appSignature === null")
    assert "192.168.4." not in page.content() and reader not in page.content()
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
        check(browser.new_page())
        browser.close()
    print("Parent device activity and family controls passed")
