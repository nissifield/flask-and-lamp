"""Compare a saved organiser file with a map in the extracted offline kit."""
import json
import os
from pathlib import Path
import tempfile

from playwright.sync_api import expect, sync_playwright
from australia import kit


def check(page, folder):
    errors = []
    page.set_default_timeout(4000)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: errors.append(r.url) if r.url.startswith(("https:", "http:")) else None)
    page.goto((folder / "docs/evidence-review.html").as_uri())
    page.press("#example", "Enter")
    page.press("#files summary", "Enter")
    with page.expect_download() as event:
        page.press("#save", "Enter")
    data = json.loads(event.value.path().read_text())
    page.goto((folder / "docs/australia.html").as_uri())
    page.evaluate("window.print = () => {window.out = document.getElementById('paper').textContent}")
    page.fill("#learner", data["label"])
    page.fill("#period", "Autumn")
    page.fill("#application", "Private application")
    page.select_option("#choice", index=3)
    page.fill("#venue", "Private venue")
    page.locator("#areas summary").nth(0).press("Enter")
    page.locator("#areas summary").nth(1).press("Enter")
    maths = page.locator("#coverage article").nth(1)
    maths.locator("select").select_option("Planned")
    maths.locator("input").fill("Keep trying")
    book = page.locator("#resources article").first
    book.locator("[name=title]").fill("Bridges · edition one")
    book.locator("select").select_option("Reference only")
    book.locator("[name=reference]").fill("Envelope 3")
    page.click("#add")
    page.locator("[name=title]").last.fill("Bridges · edition two")

    def load(record, target="#compare", dialog=None):
        if dialog:
            page.once("dialog", lambda d: d.accept() if dialog == "yes" else d.dismiss())
        page.set_input_files(target, {"name": "private.json", "mimeType": "application/json",
                                      "buffer": json.dumps(record).encode()})

    load(dict(data, label="Other child"))
    expect(page.locator("#message")).to_contain_text("same learner")
    expect(page.locator("#range")).to_be_hidden()
    load(data, dialog="yes")
    expect(page.locator("#total")).to_contain_text("2 dated samples")
    expect(maths).to_contain_text("2 dated samples")
    expect(page.locator("#coverage article").nth(2)).to_contain_text("2 dated samples")
    expect(book).to_contain_text("2 dated samples with this reference")
    expect(maths.locator("select")).to_have_value("Planned")
    expect(page.locator("#learner")).not_to_be_editable()
    page.fill("#from", "2028-03-09")
    page.fill("#to", "2028-03-09")
    expect(maths).to_contain_text("1 dated sample")
    page.fill("#to", "2028-03-08")
    expect(page.locator("#total")).to_contain_text("hidden")
    expect(maths).not_to_contain_text("dated sample")
    page.fill("#from", "2028-03-07")
    expect(maths).to_contain_text("No sample")
    for mutant in [dict(date="2028-02-30"), dict(areas=["English", "English"]), dict(areas=["Other"])]:
        load(dict(data, samples=[dict(data["samples"][0], **mutant)]))
        expect(page.locator("#message")).to_contain_text("Nothing changed")
    expect(page.locator("#total")).to_contain_text("0 dated samples")
    legacy = dict(data["samples"][0])
    del legacy["criteria"]
    load(dict(data, schema="flask-lamp-evidence-1", samples=[legacy]), dialog="yes")
    expect(maths).to_contain_text("1 dated sample")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for kind in ["map", "resources"]:
        page.click(f'[data-print="{kind}"]')
        output = page.evaluate("window.out")
        assert not any(s in output for s in [data["label"], "dated sample", "Private", "Fictional reminder"])
        assert ("Reference only" if kind == "resources" else "Keep trying") in output
    with page.expect_download() as event:
        page.press("#saveMap", "Enter")
    saved = json.loads(event.value.path().read_text())
    assert set(saved) == {"schema", "period", "map", "resources", "label"}
    assert all(word not in json.dumps(saved) for word in ("Private", "2028-03", "Fictional reminder"))
    load(dict(saved, resources=[dict(saved["resources"][0], use="Share")]), "#loadMap")
    expect(page.locator("#message")).to_contain_text("Cannot open this map")
    expect(page.locator("#venue")).to_have_value("Private venue")
    changed = dict(saved, label="Second learner", period="Next term")
    load(changed, "#loadMap", "no")
    expect(page.locator("#learner")).to_have_value(data["label"])
    load(changed, "#loadMap", "yes")
    expect(page.locator("#learner")).to_have_value("Second learner")
    expect(page.locator("#period")).to_have_value("Next term")
    for field in ["venue", "application", "from", "to"]:
        expect(page.locator("#" + field)).to_have_value("")
    expect(page.locator("#range")).to_be_hidden()
    expect(page.locator("#total")).to_be_empty()
    expect(maths.locator("input")).to_have_value("Keep trying")
    expect(book.locator("select")).to_have_value("Reference only")
    expect(page.locator("[name=title]").last).to_have_value("Bridges · edition two")
    page.once("dialog", lambda d: d.accept())
    page.click("#reset")
    expect(page.locator("#learner")).to_have_value("")
    expect(book.locator("select")).to_have_value("Check first")
    assert not errors, errors


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        kit(Path(temp))
        browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
        check(browser.new_page(viewport={"width": 320, "height": 740}, offline=True), Path(temp))
        browser.close()
    print("Offline evidence comparison, resource matches and map recovery passed")
