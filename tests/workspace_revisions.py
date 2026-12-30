"""Rehearse a lost connection and a specific earlier file in the disposable adult lab."""
from base64 import b64encode
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from xml.etree import ElementTree

from workspace_office import FILES, make_samples, require

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "workspace"))
sys.path.insert(0, str(ROOT / "parent"))
from office import DOWNLOADS
from runtime import lab
from runtime.browser import browser_for, reader


def metadata(session, name):
    status, body = session.dav("PROPFIND", name, "river", b"""<?xml version="1.0"?>
<d:propfind xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns">
  <d:prop><oc:fileid/><d:getetag/></d:prop>
</d:propfind>""")
    require(status == 207, "Could not identify the owner's copy")
    props = ElementTree.fromstring(body)
    fid = int(props.findtext(".//{http://owncloud.org/ns}fileid"))
    tag = props.findtext(".//{DAV:}getetag")
    require(fid > 0 and tag and tag.startswith('"') and tag.endswith('"'), "Missing file ID or version tag")
    return fid, tag


def older_copy(session, fid, original):
    folder = f"/remote.php/dav/versions/river/versions/{fid}"
    status, result = session.request("PROPFIND", folder, user="river", headers={"Depth": "1"})
    require(status == 207, "Could not list previous versions")
    for link in ElementTree.fromstring(result).findall("./{DAV:}response/{DAV:}href"):
        parts = urlsplit(link.text)
        path = parts.path
        if (parts.scheme or parts.netloc or parts.query or parts.fragment or
                not path.startswith(folder + "/") or not path[len(folder) + 1:].isdecimal()):
            continue
        if session.request("GET", path, user="river") == (200, original):
            return path
    raise RuntimeError("The original file is missing from version history")


def put(page, file, data, etag):
    # Browser uses only Garden's temporary same-origin session. Never print request headers.
    return page.evaluate("""async ({file, data, etag}) => {
        const bytes = Uint8Array.from(atob(data), ch => ch.charCodeAt(0));
        try {
          const reply = await fetch('/remote.php/dav/files/garden/' + encodeURIComponent(file), {
            method:'PUT', body:bytes, cache:'no-store', redirect:'error', credentials:'same-origin',
            headers:{'If-Match':etag, 'requesttoken':document.head.dataset.requesttoken}
          });
          return reply.status;
        } catch { return 0; }
    }""", {"file":file, "data":b64encode(data).decode(), "etag":etag})


def exercise(session, page, path):
    name = path.name
    original = DOWNLOADS["/office/blank" + path.suffix][2]()
    changed = path.read_bytes()
    session.upload(name, original)
    fid, tag = metadata(session, name)
    require(original != changed, "Fixture must be a different edition")
    grant = session.share(name)
    require(session.download(name, "garden") == original, "Original unavailable before interruption")

    # A failed upload must leave the server unchanged. A second copy is saved
    # by the owner while this browser is still offline.
    page.context.set_offline(True)
    try:
        require(put(page, name, changed, tag) == 0, "Offline save unexpectedly returned a response")
        require(session.download(name) == original, "Original changed during the outage")
        code, _ = session.request("PUT", "/remote.php/dav/files/river/" + name, user="river",
                                  data=changed, headers={"If-Match":tag})
        require(code == 204, f"Owner revision was not saved ({code})")
    finally:
        page.context.set_offline(False)
    updated_fid, new_tag = metadata(session, name)
    require(updated_fid == fid and tag != new_tag, "Unexpected file identity after save")
    stale = put(page, name, original, tag)
    require(stale == 412, f"Expected refusal for the stale copy ({stale})")
    require(session.download(name, "garden") == changed, "Conflict replaced the owner's edit")
    version = older_copy(session, fid, original)
    session.revoke(grant)
    require(session.dav("GET", name, "garden")[0] == 404, "Share removal failed")
    # Retain an owner-only copy of the new edition before restoring the old one.
    separate = "kept-" + name
    session.upload(separate, session.download(name))
    require(session.download(separate) == changed, "Cannot restore until the newer copy is verified")
    # Match the NC33 version sidebar's special restore action. It is not a new file.
    code, _ = session.request("MOVE", version, user="river",
                              headers={"Destination": session.files + "/remote.php/dav/versions/river/restore/target"})
    require(code in (201, 204), f"Version restore failed ({code})")
    require(session.download(name) == original and session.download(separate) == changed,
            "Wrong version or lost edit after recovery")
    for user in ("garden", "guest"):
        for file in (name, separate):
            require(session.dav("GET", file, user)[0] == 404, "Restore exposed a file to another account")
    print("Offline attempt, stale save refusal, owner restore and separate edit checked for", name, flush=True)


def main():
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        make_samples(folder)
        with lab.running() as session, browser_for(session) as browser:
            page = reader(browser, session, "garden")
            for name in FILES:
                exercise(session, page, folder / name)


if __name__ == "__main__":
    main()
