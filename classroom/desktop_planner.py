"""Run the private family planner only while its adult desktop window is active."""
import os
from pathlib import Path
import signal
import sys
import threading


def main():
    if os.getuid() == 0 or Path.cwd() != Path.home() / ".local/share/flask-and-lamp":
        raise SystemExit("Open your planner from the family desktop.")
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "parent"))
    import dashboard

    def watch_launcher():
        os.read(0, 1)
        os.kill(os.getpid(), signal.SIGINT)

    sys.argv[1:] = ["--port", "0"]
    threading.Thread(target=watch_launcher, daemon=True).start()
    try:
        dashboard.main(desktop="family")
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
