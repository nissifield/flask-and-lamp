"""Fresh Podman or Docker classroom, offline learner session and coach report after restart."""
import argparse
from contextlib import ExitStack
from ipaddress import IPv4Address
import json
import os
import re
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from trial import ENGINE, rehearsal

ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.9"
BASE = f"http://{HOST}:8080"
QUIZ = "Who is my neighbor?"


def sign_in(page, user, accounts, base=BASE):
    page.goto(base + "/redirectuser/")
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


def submit_quiz(page, score):
    page.locator("a").filter(has_text=QUIZ).first.click()
    answers = ["The Samaritan", "He paid the innkeeper to care for him.",
               "He stepped forward, then back.", "She cleared the chair and waved.", "4", "3"]
    # Supply intentional mistakes only in this disposable classroom.
    alternatives = ["The priest", "He took the man back to the road.", "The bell rang.",
                    "She rang the bell.", "6", "2"]
    correct = {0: 0, 50: 3, 100: 6}[score]
    answers[correct:] = alternatives[correct:]
    for index, answer in enumerate(answers, 1):
        expect(page.locator("body")).to_contain_text(f"Question {index} of 6")
        page.get_by_text(answer, exact=True).last.click()
        expect(page.get_by_role("radio", checked=True)).to_have_count(1)
        if index != len(answers):
            page.get_by_role("button", name="Next", exact=True).click()
    page.get_by_role("button", name="Submit quiz").click()
    expect(page.locator("body")).to_contain_text(f"Score: {score}%")


def browser_test(accounts, coach=False, *, base=BASE, env=None, score=100, revisit=False, books=True):
    origin = urlsplit(base)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(env=env)
        page = browser.new_page(viewport={"width": 1280 if coach else 390, "height": 844},
                                service_workers="block")
        page.set_default_timeout(15000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def local_only(route):
            url = urlsplit(route.request.url)
            if url.hostname == origin.hostname and url.scheme == origin.scheme and url.port in (8080, 8081):
                return route.continue_()
            errors.append("Unexpected external request")
            route.abort()

        page.route("**/*", local_only)
        if coach:
            sign_in(page, "parent", accounts, base)
            expect(page.locator("body")).to_contain_text("Completed by 1 of 1")
            page.locator("a").filter(has_text=QUIZ).first.click()
            row = page.locator("tr").filter(has_text="Sample Learner")
            expect(row).to_contain_text("Completed")
            expect(row).to_contain_text(re.compile(rf"(?<![0-9]){score}%"))
        else:
            sign_in(page, "learner", accounts, base)
            page.get_by_role("button", name="Continue").click()
            home = page.url
            page.locator("a").filter(has_text="Good Samaritan").first.click()
            activity_link = page.locator("a").filter(has_text="The Good Samaritan").last
            if revisit:
                # A restored lesson must already be complete before any interaction.
                expect(activity_link).to_contain_text("Completed")
            elif origin.scheme == "https":
                lesson = page.url
                page.get_by_text("The Good Samaritan", exact=True).last.click()
                activity = page.frame_locator("iframe").frame_locator("iframe")
                activity.get_by_role("button", name="I finished this activity").press("Enter")
                expect(activity.get_by_role("status")).to_contain_text("All done!")
                assert any(urlsplit(frame.url).port == 8081 for frame in page.frames)
                page.wait_for_load_state("networkidle")
                page.goto(lesson)
                expect(activity_link).to_contain_text("Completed")
            if books:
                page.get_by_text("Zenande’s helping hands", exact=True).last.click()
                reader = page.locator("#pdf-container")
                if revisit:
                    # A saved reading position can be beyond the first two pages.
                    # Wait for the virtual reader to resume before returning to the start.
                    expect(reader.locator("canvas:visible").first).to_be_visible(timeout=15000)
                    page.wait_for_load_state("networkidle")
                    reader.evaluate("element => element.scrollTo(0, 0)")
                expect(page.locator("body")).to_contain_text("Sibusiso Khumalo", timeout=15000)
                for number in (1, 2):
                    canvas = reader.locator(f"#pdf-page-{number} canvas")
                    expect(canvas).to_be_visible(timeout=15000)
                    expect(canvas).to_be_in_viewport(timeout=15000)
                if not revisit:
                    # Leave the fictional learner halfway through this 18-page book.
                    # Scale varies with the reader. Wait for layout before scrolling.
                    page.wait_for_load_state("networkidle")
                    reader.evaluate("el => el.scrollTo(0, (el.scrollHeight - el.clientHeight) / 2)")
                    middle = reader.locator("#pdf-page-9 canvas")
                    expect(middle).to_be_visible(timeout=15000)
                    expect(middle).to_be_in_viewport(timeout=15000)
                # The virtual scroller debounces the final page update by 300 ms.
                page.wait_for_timeout(1000)
                page.wait_for_load_state("networkidle")
            page.goto(home)
            if not revisit:
                submit_quiz(page, score)
        if origin.scheme == "https":
            cookies = page.context.cookies()
            assert any(c["name"] == "kolibri" and c["httpOnly"] for c in cookies)
            assert all(c["secure"] for c in cookies)
        sign_out(page)
        assert not errors, errors
        browser.close()


def https_test(work, host, ca, credentials):
    """Exercise only a freshly provisioned, disposable loopback classroom."""
    if not host.is_loopback:
        raise ValueError("Use the dedicated loopback classroom for this test.")
    # Chromium on Linux has used both NSS locations. Never modify the user's trust store.
    for database in (work / ".pki/nssdb", work / ".local/share/pki/nssdb"):
        database.mkdir(mode=0o700, parents=True)
        cmd = ["certutil", "-d", "sql:" + str(database)]
        subprocess.run([*cmd, "-N", "--empty-password"], check=True)
        subprocess.run([*cmd, "-A", "-n", "Disposable classroom", "-t", "C,,", "-i", ca], check=True)
    env = dict(os.environ, HOME=str(work), XDG_DATA_HOME=str(work / ".local/share"),
               XDG_CONFIG_HOME=str(work / ".config"))
    accounts = json.loads(credentials.read_text())
    for coach in (False, True):
        browser_test(accounts, coach=coach, base=f"https://{host}:8080", env=env)
    print("HTTPS learner activity, book, quiz, coach report and sign-out passed")


def review_quiz(score=100):
    """An adult has checked the known fictional attempt in the coach report."""
    from datetime import date

    with sync_playwright() as pw, tempfile.TemporaryDirectory() as home:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.set_default_timeout(8000)
        server = subprocess.Popen([sys.executable, ROOT / "parent/dashboard.py", "--port", "0"],
                                  env=dict(os.environ, HOME=home), stdout=subprocess.PIPE, text=True)
        try:
            server.stdout.readline()
            link = server.stdout.readline().strip()
            assert link.startswith("http://127.0.0.1:")
            page.goto(link)
            page.fill("#person", "Sample Learner")
            page.press("#person", "Enter")
            expect(page.locator("#heading")).to_have_text("Sample Learner")
            page.press("#learning > summary", "Enter")
            page.fill("#task", "Retell the story")
            day = date.today().isoformat()
            page.fill("#target", day)
            page.press("#add-goal button", "Enter")
            expect(page.locator("#portfolio")).to_be_visible()
            page.press("#portfolio > summary", "Enter")
            path = Path(home) / ".local/share/flask-and-lamp/parent/plan.json"
            prior = path.read_bytes()
            for attempt in range(2):
                page.press("#coach-check > summary", "Enter")
                page.fill("#coach-task", QUIZ)
                page.fill("#coach-attempt", "First")
                page.select_option("#coach-source", "Quiz")
                page.select_option("#coach-result", "Submitted")
                page.fill("#coach-date", day)
                page.fill("#coach-score", str(score))
                page.press("#coach-compare", "Enter")
                expect(page.locator("#coach-observation")).to_contain_text(re.compile(rf"(?<![0-9]){score}%"))
                if attempt:
                    expect(page.locator("#coach-new")).to_be_hidden()
                    expect(page.locator("#coach-match")).to_contain_text("matches saved work")
                    break
                page.check("#coach-distinct")
                page.press("#coach-prepare", "Enter")
                expect(page.locator("#work-score")).to_have_value(str(score))
                assert prior == path.read_bytes()
                page.press("#work-save", "Enter")
                expect(page.locator("#work-list article")).to_have_count(1)
            record, = json.loads(path.read_text())["people"][0]["goals"][0]["records"]
            assert record["kind"] == "Kolibri" and record["score"] == score
            page.press("#logout", "Enter")
            expect(page.locator("#locked")).to_be_visible()
            assert QUIZ not in page.content()
        finally:
            server.terminate()
            server.wait()
            browser.close()
    print("Coach observation confirmed once in an isolated planner and duplicate blocked", flush=True)


def restore_classroom(work, source, target):
    """Use the same encrypted path as a family, with temporary test keys only."""
    from backup import CLI, keys, run, use_keyring
    from unittest.mock import patch

    with patch.dict(os.environ):
        try:
            key = keys(work)
            folder = work / "archive"
            digest, name = run(*CLI, "backup", source, folder, key).decode().split()
            use_keyring(work, "custodian")
            run(*CLI, "restore", target, folder / name, digest)
        finally:
            for home in ("sender", "unrelated", "custodian"):
                subprocess.run(["gpgconf", "--homedir", str(work / home), "--kill", "gpg-agent"])


def pilot(work, score=100, *, recover=False):
    project = "lamp-pilot-" + secrets.token_hex(6)
    source_project = project
    imported = None
    # Isolate Compose from household .env files and SELinux relabelling of the source tree.
    for folder in ("portal", "classroom"):
        shutil.copytree(ROOT / folder, work / folder)
    shutil.copyfile(ROOT / "Caddyfile", work / "Caddyfile")
    (work / "compose.yaml").write_text((ROOT / "compose.yaml").read_text().replace(
        "name: flask-and-lamp", "name: " + project, 1))
    env = dict(os.environ, PORTAL_IP=HOST, COMPOSE_DISABLE_ENV_FILE="1", COMPOSE_PROJECT_DIR=str(work),
               COMPOSE_PROJECT_NAME=project, COMPOSE_FILE="compose.yaml", FLASK_LAMP_ENGINE=ENGINE)
    provider = ["podman-compose"] if ENGINE == "podman" else ["docker", "compose"]
    provider.extend(["-p", project])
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
        subprocess.run(cmd, env=env, cwd=work, check=True)

    def compose(*args):
        run(*provider, *args)

    def up():
        if ENGINE == "podman":
            import yaml  # Installed by podman-compose.
            config = yaml.safe_load(subprocess.check_output([*provider, "config"], env=env, cwd=work))
            assert config["volumes"] == {"classroom": None, "classroom_tls": None}
            assert sorted(config["services"]["portal"]["ports"]) == [
                f"{HOST}:8080:8080", f"{HOST}:8081:8081"]
        else:
            config = json.loads(subprocess.check_output(
                [*provider, "config", "--format", "json"], env=env, cwd=work))
            assert config["volumes"]["classroom"]["name"] == project + "_classroom"
            assert all(p["host_ip"] == HOST for p in config["services"]["portal"]["ports"])
        assert config["name"] == project
        compose("up", "-d", "--wait", "--wait-timeout", "180")
        run("sh", ROOT / "tests/smoke.sh")

    try:
        up()
        run(sys.executable, ROOT / "tests/setup_recovery.py", str(work))
        credentials = work / "accounts.json"
        assert credentials.stat().st_mode & 0o777 == 0o600
        accounts = json.loads(credentials.read_text())
        compose("down")
        env["COMPOSE_FILE"] += ":" + str(offline)
        up()
        compose("exec", "-T", "kolibri", "python", "-c",
                "assert all(r.split()[1]!='00000000' for r in open('/proc/net/route').readlines()[1:])")
        run(sys.executable, ROOT / "tests/family.py")
        browser_test(accounts, score=score)
        print(f"Offline learner opened book, scored {score}% and signed out", flush=True)
        if not recover:  # Demonstrate recovery without the optional router or apps.
            # podman-compose ps cannot select a single service. Both providers set these labels.
            portal, = subprocess.check_output(
                [ENGINE, "ps", "-q", "--filter", "label=com.docker.compose.project=" + project,
                 "--filter", "label=com.docker.compose.service=portal"], env=env, text=True).split()
            with ExitStack() as cleanup:
                rehearsal(cleanup, work / "test-owner", classroom=portal)
        compose("down")
        if recover:
            # Switch to a clean Compose project. Keep the original offline until verification ends.
            project = "lamp-restore-" + secrets.token_hex(6)
            env["COMPOSE_PROJECT_NAME"] = project
            provider[-1] = project
            (work / "compose.yaml").write_text((work / "compose.yaml").read_text().replace(
                "name: " + source_project, "name: " + project, 1))
            restore_classroom(work, source_project + "_classroom", project + "_classroom")
            imported = project + "_classroom"
        up()
        browser_test(accounts, coach=True, score=score)
        review_quiz(score)
        print("Coach verified the saved learner report after recreation and signed out", flush=True)
    finally:
        compose("down", "--volumes")
        # Compose can leave a pre-existing imported volume behind.
        if imported and subprocess.run(["podman", "volume", "exists", imported]).returncode == 0:
            run("podman", "volume", "rm", imported)
        if project != source_project:
            run("podman", "volume", "rm", source_project + "_classroom", source_project + "_classroom_tls")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--https-browser", type=IPv4Address, metavar="LOOPBACK_IP",
                        help="Submit a quiz in an existing disposable HTTPS test classroom")
    parser.add_argument("--ca", type=Path, help="Disposable classroom CA certificate")
    parser.add_argument("--accounts", type=Path, help="Disposable starter credentials")
    parser.add_argument("--score", type=int, choices=(0, 50, 100), default=None,
                        help="Target score for the fresh disposable classroom only")
    parser.add_argument("--recover", action="store_true",
                        help="Restore the encrypted classroom into a new Podman project before the coach check")
    args = parser.parse_args()
    if args.recover and (args.https_browser or ENGINE != "podman"):
        parser.error("--recover requires a fresh Podman classroom")
    if args.score is not None and args.https_browser:
        parser.error("--score requires a fresh classroom")
    https = (args.https_browser, args.ca, args.accounts)
    if any(https) and not all(https):
        parser.error("Use --https-browser, --ca and --accounts together")
    with tempfile.TemporaryDirectory() as directory:
        if args.https_browser:
            https_test(Path(directory), args.https_browser, args.ca, args.accounts)
        else:
            pilot(Path(directory), 100 if args.score is None else args.score, recover=args.recover)
