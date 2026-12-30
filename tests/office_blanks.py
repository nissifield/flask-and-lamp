"""Check the three desktop downloads. --edit also checks Python readers and LibreOffice."""
import argparse
from contextlib import closing
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from io import BytesIO
import os
from pathlib import Path
import posixpath
import shutil
import subprocess
import sys
import tempfile
import threading
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "parent"))
FORMATS = {"docx": "wordprocessingml.document", "xlsx": "spreadsheetml.sheet",
           "pptx": "presentationml.presentation"}
PARTS = {
    "docx": {"word/document.xml"},
    "xlsx": {"xl/workbook.xml", "xl/worksheets/sheet1.xml", "xl/_rels/workbook.xml.rels"},
    "pptx": {"ppt/presentation.xml", "ppt/slides/slide1.xml", "ppt/slideLayouts/layout.xml",
             "ppt/slideMasters/master.xml", "ppt/theme/theme.xml", "ppt/_rels/presentation.xml.rels",
             "ppt/slides/_rels/slide1.xml.rels", "ppt/slideLayouts/_rels/layout.xml.rels",
             "ppt/slideMasters/_rels/master.xml.rels"},
}


def edit_document(blank, revision):
    """Stand in for an offline editor for the fictional planner and recovery attempts."""
    output = BytesIO()
    with ZipFile(BytesIO(blank)) as source, ZipFile(output, "w") as target:
        for part in source.infolist():
            data = source.read(part)
            if part.filename == "word/document.xml":
                assert b"<w:p/>" in data
                data = data.replace(b"<w:p/>", b"<w:p><w:r><w:t>" + revision + b"</w:t></w:r></w:p>")
            target.writestr(part, data)
    return output.getvalue()


def check_package(content, ext):
    with ZipFile(BytesIO(content)) as archive:
        names = archive.namelist()
        assert len(names) == len(set(names))
        assert set(names) == PARTS[ext] | {"[Content_Types].xml", "_rels/.rels"}
        assert archive.testzip() is None
        assert all(info.date_time == (1980, 1, 1, 0, 0, 0) for info in archive.infolist())
        roots = {name: ET.fromstring(archive.read(name)) for name in names}
    targets = set()
    for name, root in roots.items():
        assert not "".join(root.itertext()).strip()
        if name.endswith(".rels"):
            folder = posixpath.dirname(posixpath.dirname(name))
            for link in root:
                assert set(link.attrib) == {"Id", "Type", "Target"}
                assert link.get("Type").startswith("http://schemas.openxmlformats.org/officeDocument/2006/relationships/")
                assert link.get("Type").rsplit("/", 1)[-1] in {
                    "officeDocument", "worksheet", "slide", "slideLayout", "slideMaster", "theme"}
                targets.add(posixpath.normpath(posixpath.join(folder, link.get("Target"))))
    assert targets == {name for name in PARTS[ext] if name.endswith(".xml")}
    declared = {node.get("PartName")[1:] for node in roots["[Content_Types].xml"] if node.get("PartName")}
    assert declared == targets
    if ext == "docx":
        assert len(roots["word/document.xml"].findall("./{*}body/{*}p")) == 1
    elif ext == "xlsx":
        assert len(roots["xl/worksheets/sheet1.xml"].find("{*}sheetData")) == 0
    else:
        tree = roots["ppt/slides/slide1.xml"].find(".//{*}spTree")
        assert [item.tag.split("}")[-1] for item in tree] == ["nvGrpSpPr", "grpSpPr"]


def downloads(folder):
    import dashboard

    with ThreadingHTTPServer(("127.0.0.1", 0), dashboard.Handler) as server:
        server.host = f"127.0.0.1:{server.server_port}"

        def get(path, host=None):
            with closing(HTTPConnection(server.host, timeout=5)) as client:
                client.request("GET", path, headers={"Host": host or server.host})
                reply = client.getresponse()
                return reply.status, reply.headers, reply.read()

        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for ext, mime in FORMATS.items():
                name = "blank." + ext
                path = "/office/" + name
                status, headers, body = get(path)
                assert status == 200
                assert headers["Content-Type"] == "application/vnd.openxmlformats-officedocument." + mime
                assert headers["Content-Disposition"] == f'attachment; filename="{name}"'
                assert int(headers["Content-Length"]) == len(body)
                assert headers["Cache-Control"] == "no-store"
                assert headers["X-Content-Type-Options"] == "nosniff"
                assert headers["Referrer-Policy"] == "no-referrer"
                assert get(path)[2] == body
                check_package(body, ext)
                (folder / name).write_bytes(body)
                assert get(path, "example.invalid")[0] == 404
                for other in (path + "/", path + "?name=sample", path.upper(), "/" + path):
                    assert get(other)[0] == 404, other
            for path in ("/office/", "/office/blank.docm", "/office/record.xlsx", "/office/blank.ppt"):
                assert get(path)[0] == 404
        finally:
            server.shutdown()
            thread.join()


def edit(folder):
    from docx import Document
    from openpyxl import load_workbook
    from pptx import Presentation
    from pptx.util import Inches

    exe = shutil.which("libreoffice") or shutil.which("soffice")
    if not exe:
        raise RuntimeError("LibreOffice is required for --edit")
    output = folder / "reopened"
    output.mkdir()
    marker = "Fictional edit"

    def check(directory, edited):
        doc = Document(directory / "blank.docx")
        book = load_workbook(directory / "blank.xlsx")
        slides = Presentation(directory / "blank.pptx")
        assert [p.text for p in doc.paragraphs] == [marker if edited else ""]
        assert len(book.worksheets) == 1 and book.active["A1"].value == (42 if edited else None)
        assert len(slides.slides) == 1 and len(slides.slides[0].shapes) == int(edited)
        if edited:
            assert slides.slides[0].shapes[0].text == marker
        return doc, book, slides

    for edited in (False, True):
        source = folder
        if edited:
            source = folder / "edits"
            source.mkdir()
            doc, book, slides = check(folder, False)
            doc.paragraphs[0].text = marker
            book.active["A1"] = 42
            slides.slides[0].shapes.add_textbox(0, 0, Inches(3), Inches(1)).text = marker
            doc.save(source / "blank.docx")
            book.save(source / "blank.xlsx")
            slides.save(source / "blank.pptx")
        check(source, edited)
        for ext in FORMATS:
            path = source / ("blank." + ext)
            (output / path.name).unlink(missing_ok=True)
            subprocess.run([exe, "-env:UserInstallation=" + (folder / "profile").as_uri(),
                            "--headless", "--convert-to", ext, "--outdir", str(output), str(path)],
                           check=True, timeout=60, stdout=subprocess.DEVNULL)
        check(output, edited)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--edit", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, HOME=home):
        downloads(Path(home))
        print("Blank Office downloads, exact routes and private content checks passed.")
        if args.edit:
            edit(Path(home))
            print("Blank and edited copies reopened after LibreOffice conversion.")
