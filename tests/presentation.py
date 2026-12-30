"""Validate an extracted, trusted local kit with disposable records and real Podman."""
import argparse
from datetime import date
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

from playwright.sync_api import expect


def test_kit(kit):
    sys.path.insert(0, str(kit / "classroom"))
    import live_demo as demo
    from present import planner, profile
    from pilot import browser_test, sync_playwright, sign_in, sign_out

    assert demo.ROOT == kit and (kit / "portable.json").is_file()
    with tempfile.TemporaryDirectory(prefix="lamp-presentation-") as t:
        home = Path(t)
        folder = home / "test"
        # Interrupt a real import before it can expose a sign-in page.
        with patch.object(demo.install, "import_local", side_effect=InterruptedError):
            try:
                demo.start(folder=folder)
            except InterruptedError:
                pass
            else:
                raise AssertionError("Import was not interrupted")
        draft = demo.private(folder / "pending.json")
        name = draft["name"]
        draft["class"] = demo.find_service(name + "-class")
        assert not demo.find_service(name + "-web")
        data = demo.start(folder=folder)
        try:
            assert name != data["name"] and demo.inspect_pair(draft, only_class=True) == ["exited"]
            assert (folder / ("unfinished-" + name) / "pending.json").is_file()
            demo.pod("rm", draft["class"])
            demo.pod("volume", "rm", name + "-records", name + "-tls")
            demo.pod("network", "rm", name)
            print("Interrupted import retained, stopped and retried.")
            ca = folder / "classroom.crt"
            original = ca.read_bytes()
            for db in (home / ".pki/nssdb", home / ".local/share/pki/nssdb"):
                db.mkdir(mode=0o700, parents=True)
                cmd = ["certutil", "-d", "sql:" + str(db)]
                subprocess.run([*cmd, "-N", "--empty-password"], check=True)
                subprocess.run([*cmd, "-A", "-n", "Presentation test", "-t", "C,,", "-i", ca], check=True)
            env = dict(os.environ, HOME=t, XDG_DATA_HOME=str(home / ".local/share"), XDG_CONFIG_HOME=str(home / ".config"))
            users = demo.private(folder / "accounts.json")
            # Losing the controller must leave the next presenter free to sign in.
            plan_home = folder / "planner"
            plan_home.mkdir(mode=0o700)
            with subprocess.Popen([sys.executable, "-I", "-B", str(kit / "classroom/presentation_planner.py")],
                                  cwd=plan_home, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
                assert child.stdout.readline() and child.stdout.readline()
                child.stdin.close()
                assert child.wait(timeout=5) == 0
            for returning in (False, True):
                with sync_playwright() as pw, planner(folder) as link:
                    browser = pw.chromium.launch()
                    page = browser.new_page()
                    with page.expect_response(lambda r: r.url.endswith("/open") and r.status == 200):
                        page.goto(link)
                    assert page.evaluate("location.hash === ''")
                    assert page.evaluate('async()=> (await fetch("/trial/start",{method:"POST"})).status') == 403
                    expect(page.locator("#heading")).to_have_text("Alex")
                    page.press("#learning > summary", "Enter")
                    task = "Review the first attempt"
                    if not returning:
                        page.fill("#task", task)
                        page.fill("#target", date.today().isoformat())
                        with page.expect_response(lambda r: r.url.endswith("/save") and r.status == 200):
                            page.press("#add-goal button", "Enter")
                    expect(page.locator("#learning")).to_contain_text(task)
                    page.locator("#people button").filter(has_text="Sam").click()
                    expect(page.locator("#heading")).to_have_text("Sam")
                    expect(page.locator("#learning")).not_to_contain_text(task)
                    browser.close()
                    browser = pw.chromium.launch(env=env)
                    page = browser.new_page()
                    sign_in(page, "admin", users, demo.BASE)
                    page.get_by_role("button", name="Open site navigation").click()
                    expect(page.get_by_text("Device", exact=True).filter(visible=True).first).to_be_visible()
                    page.keyboard.press("Escape")
                    sign_out(page)
                    browser.close()
                for coach in (False, True):
                    browser_test(users, coach, base=demo.BASE, env=env, score=50, revisit=returning, books=False)
                print("Planner, activity, quiz and coach checks passed", "after restart" if returning else "on first use")
                if not returning:
                    demo.stop(folder)
                    assert all(s in ("exited", "stopped") for s in demo.inspect_pair(data))
                    # Simulate losing the launcher between creating the web service
                    # and recording its ID. Only this disposable pair is eligible.
                    (folder / "session.json").unlink()
                    demo.save(folder / "pending.json", {k: v for k, v in data.items() if k != "web"})
                    assert demo.start(folder=folder) == data and ca.read_bytes() == original
                    demo.stop(folder)
                    assert demo.start(folder=folder) == data and ca.read_bytes() == original
            # Conflicting files and a changed trust root must block launch.
            pending = folder / "pending.json"
            demo.save(pending, data)
            try:
                demo.start(folder=folder)
            except ValueError as error:
                assert "Conflicting" in str(error)
            else:
                raise AssertionError("Accepted conflicting classroom records")
            pending.unlink()
            ca.write_text("damaged")
            try:
                demo.start(folder=folder)
            except ValueError:
                assert ca.read_text() == "damaged"
            else:
                raise AssertionError("Replaced the saved certificate")
            finally:
                ca.write_bytes(original)
            print("Conflicting setup and damaged certificate refused.")
            with profile(folder) as command:
                subprocess.run([*command, "--headless", "--screenshot", str(home / "firefox.png"), demo.BASE + "/"],
                               check=True, timeout=60, capture_output=True)
            assert (home / "firefox.png").stat().st_size > 10000
            assert not list(folder.glob("browser-*"))
            print("Firefox profile opened and removed.")
        finally:
            # Only this randomly named project, created in our empty temporary folder.
            demo.inspect_pair(data)
            demo.stop(folder)
            demo.pod("rm", data["web"], data["class"])
            demo.pod("volume", "rm", data["name"] + "-records", data["name"] + "-tls")
            demo.pod("network", "rm", data["name"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test-kit", required=True, type=Path)
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    test_kit(parser.parse_args().test_kit.resolve())
