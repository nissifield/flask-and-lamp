"""Optional, strict interruption check for the isolated two-adult Office lab.

This can fail on the pinned preview. See docs/workspace-runtime.md. Never send
real files or run against a household workspace.
"""
from pathlib import Path
from shutil import copyfile
import subprocess
from tempfile import TemporaryDirectory
import time

from docx import Document
from openpyxl import load_workbook
from playwright.sync_api import Error
from pptx import Presentation

from workspace_coedit import (browser_for, exercise, finish_mark, lab, place_cursor,
                              saved_label, write_mark)
from workspace_office import FILES, MARKS, check_samples, convert, make_samples, require


class Interruption:
    """Drop just the first test writer's local editor connection during input."""

    def __init__(self):
        self.links = []
        self.offline = False
        self.saved = self.reopened = False

    def observe(self, page, session):
        # Page routes take priority over the context. Retain its loopback
        # allowlist, forward unchanged and never inspect message contents.
        endpoint = session.office.replace("https:", "wss:") + "/"

        def connect(socket):
            if self.offline or not socket.url.startswith(endpoint):
                socket.close(code=1001)
                return
            self.links.append((socket, socket.connect_to_server()))

        page.route_web_socket("**/*", connect)

    def type_during_loss(self, pages, file):
        write_mark(pages, 1, file)
        page = pages[0]
        place_cursor(page, 0, file)
        text = " edit" if file == FILES[2] else MARKS[0]
        page.keyboard.type(text[:2], delay=65)
        require(self.links, "No test socket to interrupt")
        self.offline = True
        page.context.set_offline(True)
        try:
            closed = 0
            for link in self.links:
                for end in link:
                    try:
                        end.close(code=1001, reason="Temporary disconnection")
                        closed += 1
                    except Error:
                        # Closing one side can also close its peer.
                        if page.is_closed():
                            raise
            require(closed, "No active test socket closed")
            self.links.clear()
            page.keyboard.type(text[2:], delay=75)
            # The outage duration is an experimental input, never proof of a save.
            page.wait_for_timeout(1500)
        finally:
            self.offline = False
            page.context.set_offline(False)
        deadline = time.monotonic() + 25
        while not self.links and time.monotonic() < deadline:
            page.wait_for_timeout(200)
        self.reopened = bool(self.links)
        if self.reopened:
            # Simulate resuming the edit. Only the returned file can establish
            # which of the attempted keystrokes actually reached the editor.
            page.wait_for_timeout(2500)
            finish_mark(page, file)
            page.wait_for_timeout(2000)
        self.saved = saved_label(page).count() > 0


def marks(path):
    """Read exact values without logging document contents."""
    if path.name == FILES[0]:
        return tuple(cell.text for cell in Document(path).tables[0].rows[1].cells)
    if path.name == FILES[1]:
        sheet = load_workbook(path)["Trials"]
        return sheet["A5"].value, sheet["B5"].value
    if path.name == FILES[2]:
        return tuple(slide.shapes.title.text for slide in Presentation(path).slides)
    raise ValueError("Unknown fixture")


def main():
    failures = []
    with TemporaryDirectory() as tmp:
        originals, work, reopened = (Path(tmp) / folder for folder in ("originals", "returned", "reopened"))
        for folder in (originals, work, reopened):
            folder.mkdir()
        make_samples(originals)
        check_samples(originals)
        for name in FILES:
            copyfile(originals / name, work / name)
        observations = {}
        with lab.running() as session, browser_for(session) as client:
            print(f"Chromium {client.version}, 1360 × 920. Synthetic documents only.", flush=True)
            for name in reversed(FILES):
                loss = Interruption()
                exercise(session, client, work, name, before_open=loss.observe, editing=loss.type_during_loss)
                observations[name] = loss.reopened, loss.saved
        # The lab is gone before any desktop conversion. A PDF alone cannot
        # establish whether the returned editable file retained the edits.
        for name in FILES:
            reconnected, saved = observations[name]
            convert([work / name], reopened, Path(name).suffix[1:])
            convert([reopened / name], reopened, "pdf")
            pdf = (reopened / name).with_suffix(".pdf")
            printed = subprocess.check_output(["pdftotext", pdf, "-"], text=True, timeout=30)
            text = " ".join(printed.split())
            returned = marks(work / name)
            desktop = marks(reopened / name)
            require(len(returned) == len(desktop) == len(MARKS), "Expected two writer positions")
            print(f"{name} · new socket {reconnected} · saved label {saved}", flush=True)
            for index, role in enumerate(("interrupted", "peer")):
                expected = MARKS[index]
                print(f"  {role} complete in download {returned[index] == expected} · "
                      f"desktop {desktop[index] == expected} · PDF {expected in text}")
            if not reconnected or returned != MARKS or desktop != MARKS or any(mark not in text for mark in MARKS):
                failures.append(name)
    if failures:
        raise SystemExit("Interruption check failed for " + ", ".join(failures) + ". See issue #227.")
    print("Both marks survived in all three returned copies. Check broader compatibility separately.")


if __name__ == "__main__":
    main()
