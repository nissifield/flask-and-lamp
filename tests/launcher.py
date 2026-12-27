"""Exercise desktop installation and private sign-in with local stand-ins for SSH and xdg-open."""
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]

with tempfile.TemporaryDirectory() as folder:
    home = Path(folder)
    env = dict(os.environ, HOME=folder, XDG_RUNTIME_DIR=folder, PATH=folder + ":" + os.environ["PATH"])
    launcher = ROOT / "parent/launcher.py"
    command = [sys.executable, str(launcher), "adult@server", "--folder", "work/flask-and-lamp", "--install"]
    subprocess.run(command, env=env, check=True)
    entry = home / ".local/share/applications/flask-and-lamp-planner.desktop"
    if shutil.which("desktop-file-validate"):
        subprocess.run(["desktop-file-validate", str(entry)], check=True)
    cmd = shlex.split(next(s[5:] for s in entry.read_text().splitlines() if s.startswith("Exec=")))
    assert subprocess.run([*cmd, "--folder", "../bad;command"], stdin=subprocess.DEVNULL,
                          env=env, capture_output=True).returncode != 0
    (home / "ssh").write_text(f"""#!{sys.executable}
import os,sys
assert sys.argv[-2]=='adult@server' and 'ExitOnForwardFailure=yes' in sys.argv
port=sys.argv[-1].split()[-1]
assert sys.argv[-1]=='python3 ~/work/flask-and-lamp/parent/dashboard.py --port '+port
assert '127.0.0.1:'+port+':127.0.0.1:'+port in sys.argv
os.execv(sys.executable,[sys.executable,{str(ROOT / "parent/dashboard.py")!r},'--port',port])
""")
    (home / "xdg-open").write_text("""#!/bin/sh
set -eu
case "$1" in file://*/open.html) echo "$1" > "$HOME/uri";; *) exit 1;; esac
""")
    for binary in ("ssh", "xdg-open"):
        (home / binary).chmod(0o700)
    proc = subprocess.Popen(cmd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
    try:
        for _ in range(100):
            if (home / "uri").exists():
                break
            time.sleep(.05)
        with sync_playwright() as pw:
            browser = pw[os.getenv("LAMP_BROWSER", "chromium")].launch()
            page = browser.new_page()
            page.goto((home / "uri").read_text().strip(), wait_until="commit")
            expect(page.locator("#workspace")).to_be_visible()
            assert "#" not in page.url
            page.get_by_role("button", name="Sign out").click()
            expect(page.locator("#locked")).to_be_visible()
            browser.close()
        assert proc.wait(timeout=6) == 0
        assert b"/#" not in proc.stdout.read() and not list(home.glob("*/open.html"))
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait()
    print("Desktop launch, private sign-in and sign-out passed")
