"""Install a Linux desktop shortcut to an existing private planner over SSH."""
import argparse
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile

OWNER = re.compile(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*")
FOLDER = re.compile(r"[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*")
MARKER = "# Flask and Lamp private planner shortcut"


def install(owner, folder):
    if not OWNER.fullmatch(owner) or not FOLDER.fullmatch(folder) or ".." in folder.split("/"):
        raise ValueError("Use user@host and the project folder relative to the server home.")
    local = Path.home() / ".local/share"
    script = local / "flask-and-lamp/launcher.py"
    entry = local / "applications/flask-and-lamp-planner.desktop"
    if entry.exists() and not entry.read_text().startswith(MARKER):
        raise ValueError("An unrelated shortcut already uses this name.")
    if script.exists() and not entry.exists() and script.resolve() != Path(__file__).resolve():
        raise ValueError("An unrelated launcher already uses this name.")
    if not re.fullmatch(r"[/a-zA-Z0-9_. -]+", str(script)):
        raise ValueError("Unsupported characters in the desktop shortcut path.")
    script.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    entry.parent.mkdir(parents=True, exist_ok=True)
    if script.resolve() != Path(__file__).resolve():
        script.write_bytes(Path(__file__).read_bytes())
    entry.write_text(f"""{MARKER}
[Desktop Entry]
Type=Application
Name=Flask and Lamp Planner
Comment=Open the private family planner
Exec=python3 "{script}" {owner} --folder {folder}
Terminal=true
Icon=preferences-system-time
Categories=Education;
""")
    print("Open Flask and Lamp Planner from your applications menu.")


def launch(owner, folder):
    if not OWNER.fullmatch(owner) or not FOLDER.fullmatch(folder) or ".." in folder.split("/"):
        raise ValueError("Check the server address and folder.")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    endpoint = f"127.0.0.1:{port}"
    command = ["ssh", "-tt", "-o", "ExitOnForwardFailure=yes", "-o", "ServerAliveInterval=15",
               "-L", f"{endpoint}:{endpoint}", owner, f"python3 ~/{folder}/parent/dashboard.py --port {port}"]
    proc = subprocess.Popen(command, stdout=subprocess.PIPE, text=True)
    try:
        for line in proc.stdout:
            url = line.strip()
            if not re.fullmatch(re.escape(f"http://{endpoint}/#") + "[A-Za-z0-9_-]{43}", url):
                if "error:" in line:
                    print(line.strip())
                continue
            # Keep the single-use token out of the desktop opener's argument list.
            with tempfile.TemporaryDirectory(dir=os.environ.get("XDG_RUNTIME_DIR")) as temp:
                start = Path(temp) / "open.html"
                start.write_text('<meta name="referrer" content="no-referrer"><script>'
                                 'location.replace(' + json.dumps(url) + ')</script>')
                subprocess.run(["xdg-open", start.as_uri()], check=True)
                print("Keep this window open. Sign out in the planner to close the connection.", flush=True)
                try:
                    proc.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    pass
            return proc.wait()
        raise ValueError("Could not open the planner. Check SSH access and close any old parent session.")
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("server", help="adult@server")
    parser.add_argument("--folder", default="flask-and-lamp", help="Project folder under the server home")
    parser.add_argument("--install", action="store_true", help="Add a shortcut to the local application menu")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        if args.install:
            install(args.server, args.folder)
        else:
            return launch(args.server, args.folder)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        if sys.stdin.isatty():
            input("Press Enter to close.")
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
