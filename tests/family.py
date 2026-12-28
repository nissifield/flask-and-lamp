"""Exercise the public Family hub with Playwright. No router required."""
import json
import os
from playwright.sync_api import sync_playwright, expect

host = os.getenv("PORTAL_IP", "127.0.0.1")
base = f"http://{host}:8080"


def download(page, name):
    with page.expect_download() as result:
        page.click("#download")
    file = result.value
    assert file.suggested_filename == name
    body = file.path().read_text()
    assert body.strip() == page.locator("#contents").text_content()
    return body


def term(page):
    page.goto(base + "/")
    page.get_by_role("link", name="Explore the term").click()
    expect(page.locator("h1")).to_have_text("Willow Bend")
    expect(page.locator("#pack")).to_have_value("learner")
    expect(page.locator(".weeks a")).to_have_count(10)
    expect(page.locator(".day")).to_have_count(50)
    expect(page.locator(".sheet .lines")).to_have_count(50)
    for number in range(1, 11):
        section = page.locator(f"#week-{number}")
        expect(section.locator(".day strong")).to_have_text(
            ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])
        expect(section.locator(".guidebody li")).to_have_count(5)
        expect(section.locator("details")).to_contain_text("Review and record")
        expect(page.locator(".weeks a").nth(number-1)).to_have_attribute("href", f"#week-{number}")
    page.locator(".weeks a").last.press("Enter")
    expect(page.locator("#week-10")).to_be_in_viewport()
    page.locator("#week-10 summary").press("Enter")
    expect(page.locator("#week-10 .guidebody")).to_contain_text("$18 + $6 = $24")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for pack, lessons, answers in [("learner", 10, 0), ("parent", 0, 10), ("family", 10, 10)]:
        page.select_option("#pack", pack)
        page.emulate_media(media="print")
        page.evaluate("window.dispatchEvent(new Event('beforeprint'))")
        expect(page.locator(".lesson:visible")).to_have_count(lessons)
        expect(page.locator(".sheet:visible")).to_have_count(lessons)
        expect(page.locator(".guidebody:visible")).to_have_count(answers)
        page.evaluate("window.dispatchEvent(new Event('afterprint'))")
        page.emulate_media(media="screen")
        expect(page.locator("details[open]")).to_have_count(1)
        expect(page.locator("#week-10 .guidebody")).to_be_visible()


    page.goto(base + "/term.html?week=3#print-options")
    expect(page.locator("#scope")).to_have_value("week")
    expect(page.locator("#week-choice")).to_have_value("3")
    expect(page.locator("#print-status")).to_contain_text("A bridge made of paper")
    page.select_option("#paper", "letter")
    page.check("#low-ink")
    page.check("#large")
    page.check("#compact")
    page.emulate_media(media="print")
    expect(page.locator("section:visible")).to_have_count(1)
    expect(page.locator("#week-3 .lesson")).to_be_visible()
    expect(page.locator(".sheet:visible, .guidebody:visible")).to_have_count(0)
    page.emulate_media(media="screen")

    page.locator("#week-4 .day button").nth(3).press("Enter")
    expect(page.locator("#scope")).to_have_value("day")
    expect(page.locator("#pack")).to_be_focused()
    expect(page.locator("#day-choice")).to_have_value("4-4")
    page.uncheck("#compact")
    page.emulate_media(media="print")
    expect(page.locator("main")).to_be_hidden()
    expect(page.locator("#handouts article")).to_have_count(1)
    expect(page.locator("#handouts")).to_contain_text("plant A measured 4, 6 and 9 cm")
    expect(page.locator("#handouts")).to_contain_text("Return your work")
    expect(page.locator("#handouts .lines")).to_be_visible()
    page.emulate_media(media="screen")

    page.select_option("#scope", "custom")
    expect(page.locator("#print-pack")).to_be_disabled()
    page.press("#add-day", "Enter")
    expect(page.locator("#add-day")).to_be_disabled()
    page.select_option("#week-choice", "3")
    page.select_option("#day-choice", "3-4")
    page.click("#add-day")
    expect(page.locator("#selection li")).to_have_count(2)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("#selection li").last.get_by_role("button", name="Earlier").click()
    expect(page.locator("#handouts article h2")).to_have_text(
        ["Thursday · Test a fold", "Thursday · Turn numbers into a picture"])
    expect(page.locator("#handouts")).not_to_contain_text("Worked example")
    page.select_option("#pack", "parent")
    expect(page.locator("#handouts")).to_contain_text("at least six")
    expect(page.locator("#handouts")).to_contain_text("Three pairs of bars")
    page.locator("#selection li").first.get_by_role("button", name="Remove").click()
    expect(page.locator("#handouts article")).to_have_count(1)
    page.select_option("#pack", "learner")
    expect(page.locator("#handouts")).not_to_contain_text("Three pairs of bars")
    page.select_option("#pack", "feedback")
    expect(page.locator("#handouts .slip")).to_have_count(2)
    expect(page.locator("#handouts")).not_to_contain_text("Worked example")


def check(page):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_viewport_size({"width": 320, "height": 720})
    term(page)
    page.goto(base + "/garden.html")
    expect(page.locator("h1")).to_have_text("A garden to share")
    expect(page.locator("h2")).to_have_count(5)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.goto(base + "/guide.html")
    expect(page.locator("body")).to_contain_text("no attempt seen")
    progress = page.get_by_role("complementary", name="Who can see learner progress")
    expect(progress).to_contain_text("Coaches see progress for every learner in their classes")
    expect(page.get_by_role("complementary", name="Signing out on shared screens")).to_contain_text("Sign out")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.goto(base + "/")
    page.get_by_text("Family hub", exact=True).click()
    expect(page.locator("#health")).to_have_text("Classroom reachable")
    requests = []
    page.on("request", lambda r: requests.append(r.url))
    target = page.locator("#target")
    button = page.locator("#download")
    expect(target).to_have_value("router")
    target.focus()
    page.keyboard.press("Tab")
    expect(page.locator("#devices")).to_be_focused()
    for mac in ["00:00:00:00:00:00", "FF:FF:FF:FF:FF:FF", "01:00:00:00:00:00", "bad'"]:
        page.fill("#devices", mac)
        expect(button).to_be_disabled()
    page.fill("#devices", "02:00:00:00:00:ab\n02:00:00:00:00:AB\n02:00:00:00:00:02")
    page.fill("#stop", "08:00")
    expect(button).to_be_disabled()
    page.fill("#stop", "10:30")
    draft = download(page, "openwrt-study-time.txt")
    assert draft.count("list src_mac") == 2 and "02:00:00:00:00:AB" in draft
    for field in ["enabled '0'", "start_time '09:00:00'", "stop_time '10:30:00'",
                  "weekdays 'Mon Tue Wed Thu Fri'", "src 'lan'", "dest 'wan'", "target 'REJECT'"]:
        assert "option " + field in draft
    page.select_option("#days", "daily")
    assert "weekdays" not in page.locator("#contents").text_content()
    page.click("summary")
    for mode in ["router", "firefox", "dns"]:
        target.select_option(mode)
        for width in [320, 375, 768, 1024, 1440]:
            page.set_viewport_size({"width": width, "height": 860})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (mode, width)
    page.fill("#domains", "example.org")
    for ip in ["", host, "203.0.113.1", "192.168.1.999", "10.0.0.1\n$bad"]:
        page.fill("#ip", ip)
        expect(button).to_be_disabled()
    page.fill("#ip", "192.168.2.52")
    assert download(page, "adguard-rules.txt") == "||example.org^$client=192.168.2.52\n"
    page.fill("#check", "https://test.example.org/page")
    expect(page.locator("#verdict")).to_contain_text("blocked")
    target.select_option("firefox")
    expect(page.locator("#domains")).to_have_value("")
    page.fill("#domains", "example.org\nEXAMPLE.ORG")
    expect(page.locator("#verdict")).to_contain_text("passes")
    page.fill("#check", "notexample.org")
    expect(page.locator("#verdict")).to_contain_text("blocked")
    rules = json.loads(download(page, "policies.json"))
    assert rules["policies"]["WebsiteFilter"] == {
        "Block": ["*://*/*"], "Exceptions": [f"*://{host}/*", "*://*.example.org/*"]
    }
    page.select_option("#mode", "block")
    expect(button).to_be_disabled()
    page.fill("#server", "study.example.com")
    for domain in ["example.com", "https://example.org", "example.org^$all", "example.org:80"]:
        page.fill("#domains", domain)
        expect(button).to_be_disabled()
    page.fill("#domains", "example.net")
    assert json.loads(download(page, "policies.json"))["policies"]["WebsiteFilter"] == {
        "Block": ["*://*.example.net/*"]
    }
    page.click("button[type=reset]")
    expect(target).to_have_value("router")
    expect(button).to_be_disabled()
    target.select_option("dns")
    expect(page.locator("#domains")).to_have_value("")
    assert not requests, requests
    assert not errors, errors


with sync_playwright() as pw:
    browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
    check(browser.new_page())
    browser.close()
    print("Family hub checks passed")
