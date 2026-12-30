"""Private browser profiles for the local two-adult rehearsal."""
from contextlib import contextmanager
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from xml.etree import ElementTree

from playwright.sync_api import Error, sync_playwright

from . import lab


@contextmanager
def browser_for(session, headless=True):
    with TemporaryDirectory(prefix="browser-", dir=session.ca.parent) as path, sync_playwright() as pw:
        home = Path(path)
        for folder in (home / ".pki/nssdb", home / ".local/share/pki/nssdb"):
            folder.mkdir(parents=True)
            command = ["certutil", "-d", "sql:" + str(folder)]
            lab.command(*command, "-N", "--empty-password")
            lab.command(*command, "-A", "-n", "Office rehearsal", "-t", "C,,", "-i", session.ca)
        resolver = f"MAP files.test {lab.HOST}, MAP office.test {lab.HOST}, MAP * ~NOTFOUND"
        env = {key: os.environ[key] for key in ("PATH", "DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY",
                                               "XDG_RUNTIME_DIR") if key in os.environ}
        env.update(HOME=path, XDG_DATA_HOME=str(home / ".local/share"), XDG_CONFIG_HOME=str(home / ".config"))
        client = pw.chromium.launch(
            headless=headless, env=env, chromium_sandbox=True,
            args=["--host-resolver-rules=" + resolver, "--no-proxy-server", "--disable-background-networking",
                  "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"],
        )
        try:
            yield client
        finally:
            client.close()


def reader(browser, session, name):
    if name not in session.users:
        raise ValueError("Unknown test account")
    context = browser.new_context(service_workers="block", accept_downloads=False,
                                  locale="en-US", viewport={"width": 1360, "height": 920})
    origins = {session.files, session.office}

    def local(route):
        url = urlsplit(route.request.url)
        if f"{url.scheme}://{url.netloc}" in origins:
            route.continue_()
        else:
            route.abort()

    def local_socket(route):
        if route.url.startswith(session.office.replace("https:", "wss:") + "/"):
            route.connect_to_server()
        else:
            route.close()

    context.route("**/*", local)
    context.route_web_socket("**/*", local_socket)
    page = context.new_page()
    page.set_default_timeout(30000)
    page.goto(session.files + "/index.php/login")
    page.locator('input[name="user"]').fill(name)
    try:
        page.locator('input[name="password"]').fill(session.users[name])
    except Error:
        # Playwright error strings can include the value supplied to fill().
        raise RuntimeError("Cannot sign in to the temporary workspace") from None
    page.locator('input[name="password"]').press("Enter")
    page.wait_for_url(lambda url: "/apps/" in url)
    return page


def editor(session, page, user, file):
    status, body = session.dav("PROPFIND", file, user, b"""<?xml version="1.0"?>
<d:propfind xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns"><d:prop><oc:fileid/></d:prop></d:propfind>""")
    if status != 207:
        raise RuntimeError(f"File ID check failed ({status})")
    fid = ElementTree.fromstring(body).findtext(".//{http://owncloud.org/ns}fileid")
    page.goto(session.files + "/index.php/apps/eurooffice/" + str(int(fid)), wait_until="domcontentloaded")
