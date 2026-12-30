"""Run the real planner against a separate, fictional presentation folder."""
from datetime import date, timedelta
import fcntl
import json
import os
from pathlib import Path
import sys
import signal
import threading


def main():
    os.umask(0o077)
    root = Path(__file__).resolve().parents[1]
    home = Path.cwd()
    if os.getuid() == 0 or home.name != "planner" or not (home.parent / "session.json").is_file():
        raise SystemExit("Start the planner through Open Live Classroom.")
    os.environ.clear()
    os.environ.update(HOME=str(home), PATH="/usr/bin:/bin", LANG="C.UTF-8")
    sys.path.insert(0, str(root / "parent"))
    import dashboard
    from storage import DATA, save
    if DATA != home / ".local/share/flask-and-lamp/parent":
        raise SystemExit("Unexpected planner location.")
    DATA.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (DATA / "presentation.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if not (DATA / "plan.json").exists():
            monday = date.today() - timedelta(days=date.today().weekday())
            goal = dict(task="Compare the strength of two paper bridges", stage="Practising",
                        target=str(monday + timedelta(days=4)), records=[])
            people = [dict(name=name, devices=[], pauses=[], lists=[], goals=[goal.copy()])
                      for name in ("Alex", "Sam")]
            task = dict(name="Alex", task="Try the paper bridge", day=1, minutes=20, mode="Together",
                        material="Paper", optional=False, done=False)
            plan = dict(people=people, lists=[], week=dict(start=str(monday), days=[1, 2, 3, 4],
                        review=4, tasks=[task]), providers=[json.loads((root / "portal/sample-provider.json").read_text())])
            save(DATA / "plan.json", dashboard.validate(plan))

        class Presentation(dashboard.Handler):
            def do_POST(self):
                if self.path not in {"/open", "/save", "/preview", "/logout", "/pairings", "/bundle"}:
                    return self.reply(403)
                super().do_POST()

        dashboard.Handler = Presentation
        # Only the launcher holds the writing end. If it crashes or the desktop
        # session ends, close this listener and release the planner file lock.
        def watch_launcher():
            os.read(0, 1)
            os.kill(os.getpid(), signal.SIGINT)

        try:
            threading.Thread(target=watch_launcher, daemon=True).start()
            dashboard.serve(0, desktop="example")
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
