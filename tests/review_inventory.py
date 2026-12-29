"""Check the committed review inputs. Use --json to write a local inventory to stdout."""
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
import json
from pathlib import Path
import posixpath
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
FILES = ["docs/australia.html", "docs/victoria-plan.html", "docs/creek-study.html",
         "docs/evidence-review.html", "docs/teaching-links.html", "docs/state-review.html",
         "docs/learning-sequence.html", "materials/planning/teaching-year-a4.pdf",
         "materials/families/learning-coop.pdf"]

FILES += [f"materials/terms/{project}-{book}-a4.pdf"
          for project in ("willow-bend", "harbour-lights", "clockwork-fair", "mountain-mail")
          for book in ("learner", "teaching-guide")]
NOTICES = ["CREDITS.html", "LICENSE", "LICENSES/CC-BY-SA-4.0.txt"]
FILES.extend(NOTICES)


KITS = {
    "materials/pilot/australia.zip": FILES,
    "materials/pilot/bridge-kit.zip": [
        "START.txt", "docs/bridge-pilot.html", "materials/planning/family-week.pdf",
        "materials/practice/bridges-week-learner.pdf",
        "materials/practice/bridges-week-teaching-guide.pdf",
        "materials/pilot/bridge-replacement.pdf", "materials/pilot/facilitator-a4.pdf",
        "materials/pilot/facilitator-letter.pdf", "materials/pilot/participant-a4.pdf",
        "materials/pilot/participant-letter.pdf", "docs/pilot-scorecard.html", *NOTICES,
    ],
}

# The bridge introduction exists only inside the published archive.
INTRO = "67d495bafff3cb8207ee9117e966fd747a69163384cb13fe8baaa1a4a540fd46"


class Page(HTMLParser):
    def __init__(self, data):
        super().__init__()
        self.ids = set()
        self.links = []
        self.feed(data.decode("utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == "id":
                self.ids.add(value)
            elif key in ("href", "src") and value:
                self.links.append(value)


def check_links(pages, names):
    # Resolve against ZIP paths only. Never open a URL or read a host file.
    for source, page in pages.items():
        for link in page.links:
            url = urlsplit(link)
            if url.scheme in ("https", "http", "mailto"):
                continue
            path = unquote(url.path)
            target = posixpath.normpath(posixpath.join(posixpath.dirname(source), path)) if path else source
            if url.scheme or url.netloc or target not in names:
                raise ValueError(f"Missing offline file from {source}: {link}")
            if target in pages and url.fragment and unquote(url.fragment) not in pages[target].ids:
                raise ValueError(f"Missing offline section from {source}: {link}")


def contents(payload, names, read):
    with ZipFile(BytesIO(payload)) as archive:
        if archive.namelist() != names:
            raise ValueError("Unexpected archive members or order")
        result, pages = {}, {}
        for entry in archive.infolist():
            name = entry.filename
            if entry.file_size > 16 * 1024 * 1024:
                raise ValueError("Unexpected file size")
            expected = INTRO if name == "START.txt" else sha256(read(name)).hexdigest()
            data = archive.read(entry)
            if sha256(data).hexdigest() != expected:
                raise ValueError(f"Refresh the archived copy of {name}")
            result[name] = expected
            if name.endswith(".html"):
                pages[name] = Page(data)
        check_links(pages, result)
        return result


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def check_print_index(paths, read):
    # Ensure every published PDF and ZIP can be reached from the materials list.
    index = read("materials/README.md").decode()
    listed = {posixpath.normpath(posixpath.join("materials", unquote(url.path)))
              for link in re.findall(r"\]\(([^)]+)\)", index)
              if not (url := urlsplit(link)).scheme and not url.netloc}
    expected = {p for p in paths if p.endswith((".pdf", ".zip"))}
    linked = {p for p in listed if p.endswith((".pdf", ".zip"))}
    if linked != expected:
        raise ValueError("Check print index for " + ", ".join(sorted(linked ^ expected)))
    if not {"CREDITS.html", "docs/permissions.md", "LICENSES/CC-BY-SA-4.0.txt"} <= listed:
        raise ValueError("Restore the print index credits and permissions links")
    credits = read("CREDITS.html")
    if (not set(NOTICES[1:]) <= set(Page(credits).links)
            or any(token not in credits for token in
                   (b"Flask and Lamp contributors", b"CC BY-SA 4.0", b"GNU AGPL version 3 only",
                    b"https://github.com/nissifield/flask-and-lamp"))):
        raise ValueError("Review missing credits, terms or source in the printable notices")


def inventory():
    revision = git("rev-parse", "HEAD").decode().strip()
    # Read only the recorded revision, even when the developer has local drafts.
    def read(name):
        return git("cat-file", "blob", revision + ":" + name)

    paths = git("ls-tree", "-r", "--name-only", revision, "--", "materials").decode().splitlines()
    if {p for p in paths if p.endswith(".zip")} != set(KITS):
        raise ValueError("Check which offline kits belong in the review")
    check_print_index(paths, read)
    pdfs = {p: sha256(read(p)).hexdigest() for p in paths if p.endswith(".pdf")}
    if not pdfs:
        raise ValueError("No published PDFs found")
    # This superseded Letter edition discloses the Week 1 answer on page 3.
    if (pdfs.get("materials/terms/willow-bend-learner-letter.pdf")
            == "0585ff3e34055a5e70188d51c50e5917beba2db208497cf3e6482904e7f4ac9e"):
        raise ValueError("Restore corrected Willow Bend page 3 and run tests/print_editions.py")
    archives = {}
    for name, files in KITS.items():
        payload = read(name)
        archives[name] = dict(sha256=sha256(payload).hexdigest(), members=contents(payload, files, read))
    images = re.findall(r"^ +image: (\S+)$", read("compose.yaml").decode(), re.M)
    if len(images) != 2 or any(not re.fullmatch(r"[^@ ]+@sha256:[0-9a-f]{64}", s) for s in images):
        raise ValueError("Verify the classroom image pins")
    apps = {}
    for folder, role in [("android", "parent"), ("child", "child")]:
        manifest = ElementTree.fromstring(read(folder + "/AndroidManifest.xml"))
        prefix = "{http://schemas.android.com/apk/res/android}"
        if manifest.attrib["package"] != "org.flaskandlamp." + role:
            raise ValueError(f"Unexpected {role} package")
        apps[role] = dict(package=manifest.attrib["package"], version=manifest.attrib[prefix+"versionName"],
                          code=int(manifest.attrib[prefix+"versionCode"]))
    return dict(revision=revision, images=images, apps=apps, pdf_sha256=pdfs, archives=archives)


def test_print_index():
    sample = {"materials/README.md": b"[Print](one.pdf) [Credits](../CREDITS.html) "
              b"[Terms](../LICENSES/CC-BY-SA-4.0.txt) [Use](../docs/permissions.md)",
              "CREDITS.html": b'Flask and Lamp contributors CC BY-SA 4.0 GNU AGPL version 3 only '
              b'https://github.com/nissifield/flask-and-lamp <a href="LICENSE"> '
              b'<a href="LICENSES/CC-BY-SA-4.0.txt">'}
    names = ["materials/one.pdf"]
    check_print_index(names, sample.__getitem__)
    for key, text in (("materials/README.md", b"one.pdf"), ("materials/README.md", b"../CREDITS.html"),
                      ("CREDITS.html", b"Flask and Lamp contributors"), ("CREDITS.html", b"CC BY-SA 4.0"),
                      ("CREDITS.html", b"LICENSES/CC-BY-SA-4.0.txt")):
        broken = {**sample, key: sample[key].replace(text, b"missing")}
        try:
            check_print_index(names, broken.__getitem__)
        except ValueError:
            continue
        raise AssertionError("Accepted a broken print index or notice")


def test_archives():
    pages = {
        "docs/start.html": Page(b'<a href="../sheet%201.pdf"><a href="lesson.html#draw"><a href="https://example.org">'),
        "docs/lesson.html": Page(b'<h1 id="draw">Draw</h1><a href="#draw">'),
    }
    names = {*pages, "sheet 1.pdf"}
    check_links(pages, names)
    for broken in ("missing.pdf", "lesson.html#missing", "../../sheet%201.pdf"):
        pages["docs/start.html"] = Page(f'<a href="{broken}">'.encode())
        try:
            check_links(pages, names)
        except ValueError as error:
            assert broken in str(error)
        else:
            raise AssertionError("Accepted broken kit link")
    for entries in [[], [("sheet", b"stale")], [("sheet", b"correct"), ("private", b"excluded")]]:
        fixture = BytesIO()
        with ZipFile(fixture, "w") as archive:
            for name, value in entries:
                archive.writestr(name, value)
        try:
            contents(fixture.getvalue(), ["sheet"], lambda _: b"correct")
        except ValueError:
            continue
        raise AssertionError("Accepted an invalid fictional archive")


if __name__ == "__main__":
    test_print_index()
    test_archives()
    result = inventory()
    if sys.argv[1:] == ["--json"]:
        print(json.dumps(result, sort_keys=True, indent=2))
    elif sys.argv[1:]:
        raise SystemExit("Use --json or no arguments")
    else:
        print(result["revision"], len(result["pdf_sha256"]), "PDFs, two kits, both apps and image pins checked")
