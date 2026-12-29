"""Inspect the unsigned, route-free parent pilot before it goes to a signer."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PLANNER = ROOT / "parent"
ANDROID = ROOT / "android"
OUTPUT = ANDROID / "build"
GENERIC = OUTPUT / "Flask-and-Lamp-unsigned.apk"


def expected_assets():
    items = {name: (PLANNER / name).read_bytes()
             for name in ("app.css", "app.js", "learning.js", "providers.js")}
    index = (PLANNER / "index.html").read_bytes()
    script = b'<script src="/app.js"'
    if index.count(script) != 1:
        raise ValueError("Check the planner script entry.")
    items["index.html"] = index.replace(script, b'<script src="/bridge.js" defer></script>' + script)
    items["NOTICE"] = (ANDROID / "NOTICE").read_bytes()
    items["bridge.js"] = (ANDROID / "bridge.js").read_bytes()
    for name in ("lamp.svg", "theme.css", "theme.js"):
        items[name] = (ROOT / "portal" / name).read_bytes()
    return {"assets/" + name: data for name, data in items.items()}


def check(data):
    expected = expected_assets()
    compiled = {"classes.dex", "resources.arsc", "AndroidManifest.xml", "res/drawable/lamp.xml"}
    with ZipFile(BytesIO(data)) as package:
        names = package.namelist()
        if len(set(names)) != len(names) or set(names) != compiled.union(expected):
            raise ValueError("Unexpected package contents. Keep household builds private.")
        for name, source in expected.items():
            if package.read(name) != source:
                raise ValueError("Package asset differs from the reviewed checkout.")
        if package.testzip() is not None:
            raise ValueError("Package is damaged.")
    return sha256(data).hexdigest()


def rejected(data):
    try:
        check(data)
    except ValueError:
        return
    raise AssertionError("Unexpected package accepted")


def changed(data, field, content):
    out = BytesIO()
    with ZipFile(BytesIO(data)) as source, ZipFile(out, "w") as target:
        for name in source.namelist():
            if name != field:
                target.writestr(name, source.read(name))
        if content is not None:
            target.writestr(field, content)
    return out.getvalue()


if __name__ == "__main__":
    data = GENERIC.read_bytes()
    digest = check(data)
    with ZipFile(GENERIC) as parent:
        assert parent.getinfo("classes.dex").date_time == (1980, 1, 1, 0, 0, 2)
    rejected(changed(data, "assets/NOTICE", None))
    rejected(changed(data, "assets/learning.js", b"stale"))
    rejected(changed(data, "assets/server-routes.txt", b"fixture"))
    if "--child" in sys.argv:
        with ZipFile(ROOT / "child/build/My-Lamp-unsigned.apk") as child:
            assert child.getinfo("classes.dex").date_time == (1980, 1, 1, 0, 0, 2)
    if "--household" in sys.argv:
        rejected((OUTPUT / "household" / GENERIC.name).read_bytes())
    print("Unsigned parent package layout, source assets and attribution match")
    print(digest, GENERIC.name)
