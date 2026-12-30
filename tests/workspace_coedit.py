"""Disposable browser rehearsal. Run only with the lab cache in docs/workspace-runtime.md."""
from io import BytesIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time

from PIL import Image
from openpyxl import load_workbook
from playwright.sync_api import expect
from workspace_office import (FILES, MARKS, check_field, check_print, check_samples, convert,
                              make_samples, require)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "workspace"))
from runtime import lab
from runtime.browser import browser_for, editor, reader

ADULTS = ("river", "garden")


def control(fields):
    # Euro-Office 9.3.10 changes this plain-text control into a generic one.
    # Detect only this exception. Never mask a missing control, name or value.
    require(len(fields) == 1, "Unexpected control count")
    props = fields[0].find("{*}sdtPr")
    name = props.find("{*}alias")
    require(name is not None and list(name.attrib.values()) == ["Span"], "Lost control name")
    try:
        check_field(fields)
    except ValueError:
        tags = {item.tag.split("}")[-1] for item in props}
        require(tags <= {"alias", "appearance", "rPr"} and
                "".join(fields[0].find("{*}sdtContent").itertext()).strip() == "12", "Changed control")
        print("Fidelity exception: Span retained its value but lost plain-text enforcement.")


def title_width(page, index):
    # The thumbnail title is painted on canvas. Measure the ink in memory.
    shot = page.screenshot(clip={"x": 95, "y": 204 + 172 * index, "width": 150, "height": 22})
    box = Image.open(BytesIO(shot)).convert("L").point(lambda v: 255 if v < 180 else 0).getbbox()
    return box[2] - box[0] if box else 0


def open_editors(pages, file):
    for page in pages:
        frame = page.frame_locator("iframe")
        expect(frame.locator(".btn-users")).to_have_text("2", timeout=60000)
        if file == FILES[2]:
            tip = frame.get_by_text("Got it", exact=True).first
            tip.click()
            expect(tip).to_be_hidden()


def place_cursor(page, index, file):
    # The editor paints on canvas. These points refer to the synthetic templates,
    # 100% zoom and a fixed 1360 x 920 CSS viewport. Verify actual saved output below.
    page.bring_to_front()
    if file == FILES[0]:
        page.mouse.click((469, 786)[index], 440)
    elif file == FILES[1]:
        page.mouse.click((95, 243)[index], 312)
    else:
        # A peer update can repaint the thumbnails during selection.
        counter = page.frame_locator("iframe").locator("#status-label-pages")
        label = f"Slide {index + 1} of 2"
        if counter.inner_text() != label:
            for _ in range(3):
                page.mouse.click(160, (225, 398)[index], delay=100)
                if counter.inner_text() == label:
                    break
        expect(counter).to_have_text(label)
        initial = title_width(page, index)
        require(initial > 0, "Missing original slide title")
        page.mouse.dblclick(804, 270, delay=65)
        page.keyboard.press("End")
        return initial


def finish_mark(page, file):
    if file == FILES[2]:
        # Commit the title before saving the presentation. The editor can
        # still show a peer's earlier save status during inline editing.
        page.mouse.click(1020, 742)
    elif file == FILES[1]:
        page.keyboard.press("Enter")
    page.keyboard.press("Control+s")


def saved_label(page):
    return page.frame_locator("iframe").get_by_text("All changes saved", exact=True).filter(visible=True)


def write_mark(pages, index, file):
    page = pages[index]
    initial = place_cursor(page, index, file)
    if file == FILES[2]:
        page.keyboard.type(" edit", delay=75)
    else:
        page.keyboard.type(MARKS[index], delay=40)
    finish_mark(page, file)
    expect(saved_label(page).first).to_be_visible(timeout=20000)
    if file == FILES[2]:
        # Appending " edit" adds about 20 pixels in these thumbnails.
        # Wait for both peers to see it, then check exact text on disk.
        until = time.monotonic() + 20
        while time.monotonic() < until:
            widths = [title_width(peer, index) for peer in pages]
            if min(widths) >= initial + 15 and abs(widths[0] - widths[1]) <= 1:
                break
            page.wait_for_timeout(250)
        else:
            raise RuntimeError("The slide title did not update in both editors")


def edit(pages, file):
    for index in range(len(pages)):
        write_mark(pages, index, file)


def exercise(session, client, work, name, *, before_open=None, editing=edit):
    original = (work / name).read_bytes()
    session.upload(name, original)
    require(session.dav("PUT", name, "river", b"duplicate")[0] == 412, "Duplicate upload accepted")
    require(session.dav("GET", name, "garden")[0] == 404, "File visible before grant")
    grant = session.share(name)
    require(session.download(name, "garden") == original, "Wrong file shared")
    require(session.dav("GET", name, "guest")[0] == 404, "Uninvited account can read file")
    pages = []
    for user in ADULTS:
        page = reader(client, session, user)
        if before_open and user == ADULTS[0]:
            before_open(page, session)
        editor(session, page, user, name)
        pages.append(page)
    open_editors(pages, name)
    editing(pages, name)
    for page in pages:
        page.close()
    # The last client leaving triggers the final save callback.
    until = time.monotonic() + 60
    while time.monotonic() < until:
        result = session.download(name)
        if result != original:
            break
        time.sleep(1)
    else:
        raise RuntimeError("Timed out waiting for file to change")
    require(result == session.download(name, "garden"), "Writers have different returned files")
    (work / name).write_bytes(result)
    session.revoke(grant)
    require(session.dav("GET", name, "garden")[0] == 404, "Share still accessible after revocation")
    require(session.download(name) == result, "Owner lost edits after revocation")


def main():
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        make_samples(work)
        check_samples(work)
        print("Starting temporary workspace", flush=True)
        with lab.running() as session, browser_for(session) as client:
            for file in reversed(FILES):
                print("Testing two writers on", file, flush=True)
                exercise(session, client, work, file)
        check_samples(work, edited=True, check_field=control)
        returned = work / "reopened"
        returned.mkdir()
        for file in FILES:
            convert([work / file], returned, Path(file).suffix[1:])
        check_samples(returned, edited=True, check_field=control)
        require(load_workbook(returned / FILES[1], data_only=True)["Trials"]["B4"].value == 8,
                "Calculated total changed")
        convert([returned / file for file in FILES], returned, "pdf")
        check_print(returned, edited=True)
        print("Both edits survived for DOCX, XLSX and PPTX. Checked four LibreOffice PDF pages.")

        # With the workspace stopped, record the downloaded copies in a new
        # fictional plan and verify a selected handoff to offline print preview.
        from office_planner import run
        run({Path(name).suffix[1:]: (work / name).read_bytes() for name in FILES})


if __name__ == "__main__":
    main()
