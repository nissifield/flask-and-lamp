"""Offline plan, adult-confirmed learning and one private review with fictional siblings."""
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from evidence_review import SOURCE, download, print_copy, upload


def payload(data):
    return {"name": "private.json", "mimeType": "application/json",
            "buffer": json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode()}


def accept(dialog):
    dialog.accept()


def exercise(page, engine):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda req: errors.append(req.url) if req.url.startswith(("http:", "https:")) else None)
    page.set_default_timeout(4500)
    page.goto(SOURCE.with_name("victoria-plan.html").as_uri())
    page.click("#sample")
    page.click("#replace")
    page.check("#identify")
    page.fill("#child", "Fictional Robin")
    page.fill("#support", "Sensitive reminder")
    panel = page.locator("#areas details").nth(1)
    panel.locator("summary").click()
    page.once("dialog", accept)
    with page.expect_download() as result:
        panel.locator("button").click()
    area = json.loads(result.value.path().read_text())
    assert "Tally" in area["goal"] and "ruler" in area["resources"]
    assert all(s not in str(area) for s in ["Robin", "Sensitive", "beaks"])
    page.goto(SOURCE.as_uri())

    def choose(data, index=0):
        if not page.locator("#adult").evaluate("e => e.open"):
            page.press("#adult summary", "Enter")
        if data:
            page.set_input_files("#adultFile", payload(data))
        page.select_option("#adultRecord", str(index))

    def use():
        page.once("dialog", accept)
        page.press("#adultUse", "Enter")

    choose(area)
    use()
    expect(page.locator("#goal")).to_have_value(area["goal"])
    expect(page.locator("#resources")).to_have_value(area["resources"])
    expect(page.get_by_label("Mathematics", exact=True)).to_be_checked()
    expect(page.locator("#date")).to_have_value("")
    expect(page.locator("#activity")).to_have_value("")
    expect(page.locator("#observation")).to_have_value("")
    page.once("dialog", accept)
    page.click("#cancel")
    expect(page.locator("#cards article")).to_have_count(0)
    page.fill("#nickname", "Robin")
    page.press("#nickname", "Tab")
    plan = dict(id="weeklyPlan101", activityId="weeklyPlan101", type="plan", title="Build a paper bridge",
                goal="Compare spans", plannedDate="2026-12-01", date="", areas=["Mathematics"],
                resources="Two books", activity="", observation="", source="Weekly planner", checkedDate="")
    actual = dict(plan, id="secondTry102", type="actual", date="2026-12-04", source="Kolibri",
                  activity="Bridge second attempt · Reviewed · 0%", observation="Folded a stronger bridge",
                  checkedDate="2026-12-05")
    file = dict(schema="lamp-adult-evidence-v1", learnerId="robinSibling101", learner="Robin", records=[plan, actual])
    sibling = dict(file, learnerId="robinSibling102", records=[dict(actual, id="thirdRecord103", title="Sibling work")])

    def reject_sibling():
        # Same displayed name. Even opening the menu must not reveal the sibling's titles.
        page.press("#adult summary", "Enter")
        page.set_input_files("#adultFile", payload(sibling))
        expect(page.locator("#adultMessage")).to_contain_text("different planner learner")
        expect(page.locator("#adultPick")).to_be_hidden()
        expect(page.locator("#adultRecord option")).to_have_count(0)
        expect(page.locator("#adultPreview")).to_be_empty()
        expect(page.locator("#adultUse")).to_be_disabled()
        expect(page.locator("#adultFile")).to_have_value("")

    page.click("#adult summary")
    for invalid in [dict(file, records=[plan, plan]), dict(file, records=[dict(plan, date="2026-12-02")]),
                    dict(file, records=[dict(actual, date="2026-02-29")]), dict(file, private="private"),
                    dict(file, records=[dict(actual, checkedDate="")])]:
        page.set_input_files("#adultFile", payload(invalid))
        expect(page.locator("#adultMessage")).to_contain_text("original adult transfer")
        expect(page.locator("#adultPick")).to_be_hidden()
    # A file read finishing after a learner switch must leave the destination untouched.
    page.evaluate("""() => {
      const original = File.prototype.arrayBuffer;
      File.prototype.arrayBuffer = function() {
        File.prototype.arrayBuffer = original;
        return new Promise(resolve=>window.finishRead = () => resolve(original.call(this)));
      };
    }""")
    page.set_input_files("#adultFile", payload(file))
    page.wait_for_function("typeof window.finishRead === 'function'")
    page.click("#new")
    page.evaluate("window.finishRead()")
    expect(page.locator("#adultRecord option")).to_have_count(0)
    page.select_option("#who", "0")
    choose(file)
    page.once("dialog", lambda d: d.dismiss())
    page.click("#adultUse")
    expect(page.locator("#title")).to_have_value("")
    use()
    expect(page.locator("#planned")).to_have_value("2026-12-01")
    expect(page.locator("#date")).to_have_value("")
    page.fill("#date", "2026-12-03")
    page.fill("#activity", "Recorded two trials")
    page.fill("#observation", "First attempt")
    page.fill("#note", "Private canary")
    # The first link is still in the unfinished form. Keep it and let the parent retry.
    reject_sibling()
    expect(page.locator("#note")).to_have_value("Private canary")
    choose(file)
    page.click("#add")
    choose(None)
    expect(page.locator("#adultUse")).to_be_disabled()
    expect(page.locator("#adultMessage")).to_contain_text("Already linked")
    choose(dict(file, records=[dict(plan, title="Corrected plan"), actual]))
    expect(page.locator("#adultPreview")).to_contain_text("Corrected plan")
    expect(page.locator("#adultPreview")).to_contain_text(plan["title"])
    expect(page.locator("#adultUse")).to_be_disabled()
    choose(None, 1)
    expect(page.locator("#adultMessage")).to_contain_text("separate attempt")
    use()
    expect(page.locator("#date")).to_have_value(actual["date"])
    expect(page.locator("#observation")).to_have_value(actual["observation"])
    expect(page.locator("#origin")).to_contain_text("5 December 2026")
    page.click("#add")

    # The reviewed activity includes a mark that must never be copied to a sibling.
    reviewed = page.locator("#cards article").last
    expect(reviewed.locator(".share-activity")).to_have_count(0)
    expect(reviewed).to_contain_text("belongs to one learner")

    reject_sibling()
    page.fill("#date", "2026-12-04")
    page.fill("#observation", "Walk in the rain")
    page.click("#draft")
    expect(page.locator("#cards article").last).to_contain_text("Private draft")
    expect(page.locator("#cards article").last.locator("input:visible")).to_have_count(0)
    page.fill("#from", "2026-12-04")
    page.fill("#through", "2026-12-04")
    page.locator("#cards article > label:first-child input").check()
    page.select_option("#order", "area")
    expect(page.locator("#preview h2").last).to_have_text("Mathematics")
    expect(page.locator("#attention")).to_contain_text("1 outside the dates")
    expect(page.locator("#attention")).to_contain_text("1 unfinished")
    observation = page.locator("#cards .observation-choice input:visible")
    expect(observation).not_to_be_checked()
    page.check("#ack")
    observation.check()
    expect(page.locator("#print")).to_be_disabled()
    expect(page.locator("#preview")).to_contain_text(actual["observation"])
    observation.uncheck()
    page.check("#ack")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    print_copy(page, engine, ["4 December 2026", "0%", "Mathematics"],
               ["First attempt", "Private canary", actual["observation"], "Robin", "Compare spans",
                "Walk in the rain", "Sibling work", "robinSibling", "weeklyPlan", "unfinished"])
    saved = download(page)
    first, second, draft = saved["samples"]
    assert saved["schema"] == "flask-lamp-evidence-3" and draft["draft"] and not draft["areas"]
    assert first["link"]["plannedDate"] == plan["plannedDate"] and first["date"] == "2026-12-03"
    assert first["link"]["activityId"] == second["link"]["activityId"]
    assert second["link"]["checkedDate"] == actual["checkedDate"] and "Sibling work" not in str(saved)
    assert all(k not in str(saved) for k in ["showObservation", "picked", "includePicture"])
    phrase = "Only fictional records for recovery"
    page.click("#backup summary")
    page.fill("#secret", phrase)
    page.fill("#repeatSecret", phrase)
    with page.expect_download() as result:
        page.click("#protect")
    protected = result.value.path().read_bytes()
    assert b"Private canary" not in protected
    page.fill("#secret", phrase)
    page.set_input_files("#protectedFile", {"name": "backup.lamp", "mimeType": "application/octet-stream",
                                            "buffer": protected})
    page.click("#recover")
    expect(page.locator("#status")).to_contain_text("Backup opened")
    expect(page.locator("#preview article")).to_have_count(0)
    assert download(page)["samples"] == saved["samples"]
    page.click("#new")
    page.click("#files summary")
    for invalid in [dict(saved, samples=[first, first]),
                    dict(saved, samples=[first, dict(second, link=dict(second["link"], learnerId="robinSibling102"))])]:
        upload(page, invalid)
        expect(page.locator("#status")).to_contain_text("Could not open")
    upload(page, saved)
    expect(page.locator("#cards article")).to_have_count(3)
    expect(page.locator("#preview article")).to_have_count(0)
    choose(file, 1)
    expect(page.locator("#adultUse")).to_be_disabled()
    page.locator("#cards article").last.get_by_role("button", name="Edit").click()
    expect(page.locator("#observation")).to_have_value("Walk in the rain")
    choose(area)
    expect(page.locator("#adultUse")).to_have_text("Link plan to this draft")
    use()
    expect(page.locator("#date")).to_have_value("2026-12-04")
    expect(page.locator("#observation")).to_have_value("Walk in the rain")
    expect(page.locator("#goal")).to_have_value(area["goal"])
    page.select_option("#kind", "Parent observation")
    page.fill("#title", "Rainfall")
    page.fill("#activity", "Counted drops")
    page.get_by_label("Sciences", exact=True).check()
    page.click("#add")
    expect(page.locator("#cards article").last).not_to_contain_text("Private draft")
    expect(page.locator("#cards article").last.locator(".share-activity")).to_have_count(0)
    page.goto(SOURCE.with_name("australia.html").as_uri())
    page.fill("#learner", "Robin")
    page.locator("#areas summary").filter(has_text="Compare").press("Enter")
    page.once("dialog", accept)
    page.set_input_files("#compare", payload(saved))
    expect(page.locator("#total")).to_contain_text("2 dated samples")
    assert not errors, errors



def check_shared(page, engine):
    page.goto(SOURCE.as_uri())
    page.fill("#nickname", "Alex")
    page.click("#new")
    page.fill("#nickname", "Alex")
    page.click("#new")
    page.fill("#nickname", "Absent sibling")
    page.select_option("#who", "0")
    page.fill("#date", "2026-12-06")
    page.fill("#title", "A walk together")
    page.fill("#activity", "We compared two nests near Private Street")
    page.fill("#resources", "Once with a bird guide")
    page.get_by_label("Sciences", exact=True).check()
    page.fill("#observation", "Private first observation")
    page.fill("#note", "Private family note")
    page.click("#support summary")
    page.fill("#reference", "Private binder")
    picture = page.locator("header .kicker").screenshot()
    page.set_input_files("#photo", {"name": "private.png", "buffer": picture, "mimeType": "image/png"})
    page.fill("#caption", "Private family image")
    page.click("#add")
    # While an adult corrects a sample, do not offer the earlier wording for
    # print or for a sibling's draft, even after a date filter rebuilds the cards.
    card = page.locator("#cards article")
    choice = card.get_by_role("checkbox", name="A walk together · 6 December 2026")
    panel = card.locator(".share-activity")
    choice.check()
    page.check("#ack")
    card.get_by_role("button", name="Edit").press("Enter")
    page.fill("#activity", "We compared two nests")
    page.fill("#from", "2026-12-06")
    expect(choice).to_be_disabled()
    expect(panel).to_have_count(0)
    card.get_by_role("button", name="Continue editing").press("Enter")
    expect(page.locator("#date")).to_be_focused()
    expect(page.locator("#activity")).to_have_value("We compared two nests")
    expect(page.locator("#ack")).to_be_disabled()
    print_copy(page, engine, ["confirm the privacy check"], ["Private Street", "two nests"])
    page.once("dialog", lambda d: d.dismiss())
    page.press("#cancel", "Enter")
    expect(choice).to_be_disabled()
    page.once("dialog", accept)
    page.press("#cancel", "Enter")
    expect(choice).to_be_enabled()
    expect(choice).not_to_be_checked()
    panel.locator("summary").click()
    expect(panel).to_contain_text("Private Street")
    card.get_by_role("button", name="Edit").press("Enter")
    page.fill("#activity", "We compared two nests")
    page.press("#add", "Enter")
    expect(choice).not_to_be_checked()
    choice.check()
    page.check("#ack")
    print_copy(page, engine, ["We compared two nests"], ["Private", "Alex"])
    panel.locator("summary").click()
    expect(panel).not_to_contain_text("Private Street")
    expect(panel).not_to_contain_text("Private first observation")
    expect(panel.locator("img")).to_have_count(0)
    panel.get_by_label("Alex (2)").check()
    page.once("dialog", lambda d: d.dismiss())
    panel.locator("button").click()
    page.once("dialog", accept)
    panel.locator("button").click()
    panel.locator("summary").click()
    expect(panel).to_contain_text("already copied")
    expect(panel.get_by_label("Alex (2)")).to_have_count(0)
    source = download(page)["samples"][0]
    page.select_option("#who", "2")
    expect(page.locator("#cards article")).to_have_count(0)
    page.select_option("#who", "1")
    expect(page.locator("#cards article")).to_have_count(1)
    expect(page.locator("#cards img")).to_have_count(0)
    expect(page.locator("#cards article > label:first-child input")).to_have_count(0)
    shared = download(page)
    draft = shared["samples"][0]
    assert draft["sharedId"] == source["sharedId"] and draft["draft"] and not draft["observation"]
    assert draft["activity"] == source["activity"] and "Private" not in str(shared)
    assert "Absent" not in str(shared)
    page.locator("#cards article").get_by_role("button", name="Edit").click()
    page.fill("#observation", "Different observation")
    page.fill("#date", "2026-12-07")
    page.click("#add")
    page.locator("#cards article > label:first-child input").check()
    page.check("#cards .observation-choice input")
    page.check("#ack")
    print_copy(page, engine, ["Different observation", "7 December 2026"], ["Alex", "Private", source["sharedId"]])
    page.select_option("#who", "0")
    assert download(page)["samples"][0] == source
    expect(page.locator("#cards img")).to_have_count(1)
    page.select_option("#who", "1")
    page.once("dialog", accept)
    page.locator("#cards article").get_by_role("button", name="Remove").click()
    page.select_option("#who", "0")
    assert download(page)["samples"][0] == source


if __name__ == "__main__":
    engine = os.getenv("LAMP_BROWSER", "chromium")
    with sync_playwright() as pw:
        browser = pw[engine].launch()
        page = browser.new_page(offline=True, viewport={"width": 320, "height": 760})
        exercise(page, engine)
        check_shared(page, engine)
        browser.close()
    print("Offline area plan, adult transfers, private drafts, sibling isolation and selected output passed")
