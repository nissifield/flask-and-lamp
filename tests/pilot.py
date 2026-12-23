"""Fresh Docker classroom, offline learner session and coach report after restart."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from trial import rehearsal

ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.9"
BASE = f"http://{HOST}:8080"
QUIZ = "Who is my neighbor?"


def sign_in(page, user, accounts):
    page.goto(BASE + "/redirectuser/")
    field = page.locator('input[type=text]')
    field.fill(user)
    field.press("Enter")
    password = page.locator('input[type=password]')
    password.fill(accounts[user])
    password.press("Enter")


def sign_out(page):
    page.get_by_role('button', name='Open site navigation').press('Enter')
    page.get_by_text("Sign out", exact=True).filter(visible=True).click()
    expect(page.locator("input[type=text]")).to_be_visible()


def browser_test(accounts, coach=False):
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1280 if coach else 390, "height": 844},
                                service_workers="block")
        page.set_default_timeout(15000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def local_only(route):
            url = urlsplit(route.request.url)
            if url.hostname == HOST and url.port in (8080, 8081):
                return route.continue_()
            errors.append("Unexpected external request")
            route.abort()

        page.route("**/*", local_only)
        if coach:
            sign_in(page, "parent", accounts)
            expect(page.locator("body")).to_contain_text("Completed by 1 of 1")
            page.locator("a").filter(has_text=QUIZ).first.click()
            row = page.locator("tr").filter(has_text="Sample Learner")
            expect(row).to_contain_text("Completed")
            expect(row).to_contain_text("100%")
        else:
            sign_in(page, "learner", accounts)
            page.get_by_role("button", name="Continue").click()
            home = page.url
            page.locator("a").filter(has_text="Good Samaritan").first.click()
            page.get_by_text("Zenande’s helping hands", exact=True).last.click()
            expect(page.locator("body")).to_contain_text("Sibusiso Khumalo", timeout=15000)
            # Wait for the PDF viewer to render the next page before leaving the book.
            page.mouse.move(190, 320)
            page.mouse.wheel(0, 550)
            page.wait_for_function("document.querySelectorAll('canvas').length >= 2")
            page.wait_for_load_state("networkidle")
            page.goto(home)
            page.locator("a").filter(has_text=QUIZ).first.click()
            answers = ["The Samaritan", "He paid the innkeeper to care for him.",
                       "He stepped forward, then back.", "She cleared the chair and waved.", "4", "3"]
            for index, answer in enumerate(answers, 1):
                expect(page.locator("body")).to_contain_text(f"Question {index} of 6")
                page.get_by_text(answer, exact=True).last.click()
                expect(page.get_by_role("radio", checked=True)).to_have_count(1)
                if index != len(answers):
                    page.get_by_role("button", name="Next", exact=True).click()
            page.get_by_role("button", name="Submit quiz").click()
            expect(page.locator("body")).to_contain_text("Score: 100%")
        sign_out(page)
        assert not errors, errors
        browser.close()


def pilot(work):
    project = "lamp-pilot-" + secrets.token_hex(6)
    env = dict(os.environ, PORTAL_IP=HOST, COMPOSE_DISABLE_ENV_FILE="1",
               COMPOSE_PROJECT_NAME=project, COMPOSE_FILE="compose.yaml", FLASK_LAMP_ENGINE="docker")
    offline = work / "offline.yaml"
    # The browser needs a published loopback port. Only the static proxy has a second network.
    offline.write_text("""services:
  portal:
    networks: [default, edge]
networks:
  default: {internal: true}
  edge: {}
""")

    def run(*cmd):
        subprocess.run(cmd, env=env, cwd=ROOT, check=True)

    def compose(*args):
        run("docker", "compose", *args)

    def up():
        config = json.loads(subprocess.check_output(
            ["docker", "compose", "config", "--format", "json"], env=env, cwd=ROOT))
        assert config["name"] == project
        assert config["volumes"]["classroom"]["name"] == project + "_classroom"
        assert all(p["host_ip"] == HOST for p in config["services"]["portal"]["ports"])
        compose("up", "-d", "--wait", "--wait-timeout", "180")
        run("sh", "tests/smoke.sh")

    try:
        up()
        run(sys.executable, "-c", "import sys,pathlib; sys.path.insert(0,'classroom'); "
            "import install; install.install(pathlib.Path(sys.argv[1]))", str(work))
        credentials = work / "accounts.json"
        assert credentials.stat().st_mode & 0o777 == 0o600
        accounts = json.loads(credentials.read_text())
        compose("down")
        env["COMPOSE_FILE"] += ":" + str(offline)
        up()
        compose("exec", "-T", "kolibri", "python", "-c",
                "assert all(r.split()[1]!='00000000' for r in open('/proc/net/route').readlines()[1:])")
        run(sys.executable, "tests/family.py")
        browser_test(accounts)
        print("Offline learner opened book, scored 100% and signed out", flush=True)
        portal = subprocess.check_output(["docker", "compose", "ps", "-q", "portal"],
                                         env=env, cwd=ROOT, text=True).strip()
        with ExitStack() as cleanup:
            rehearsal(cleanup, work / "test-owner", classroom=portal)
        compose("down")
        up()
        browser_test(accounts, coach=True)
        print("Coach verified the saved learner report after recreation and signed out", flush=True)
    finally:
        compose("down", "--volumes")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        pilot(Path(directory))
