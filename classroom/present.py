"""Desktop controls for the RC9 offline presentation kit. Use invented records only."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
from queue import Empty, Queue
import re
import subprocess
import sys
import tempfile
from threading import Thread
import tkinter as tk
from tkinter import messagebox, ttk

import live_demo as demo
import wizard


@contextmanager
def profile(folder, *, home_dir=None, trust=True):
    """Trust only the verified classroom CA in a fresh, separate Firefox profile."""
    with tempfile.TemporaryDirectory(prefix="browser-", dir=home_dir or folder) as home:
        db = ["certutil", "-d", "sql:" + home]
        for args in (["-N", "--empty-password"], ["-A", "-n", "Flask and Lamp",
                     "-t", "C,,", "-i", str(folder / "classroom.crt")]):
            if not trust and args[0] == "-A":
                continue
            subprocess.run([*db, *args], check=True, capture_output=True, timeout=20)
        settings = {
            "browser.shell.checkDefaultBrowser": False,
            "browser.startup.homepage_override.mstone": "ignore",
            "browser.aboutwelcome.enabled": False,
            "browser.tabs.warnOnClose": False,
            "signon.rememberSignons": False,
            "browser.sessionstore.resume_from_crash": False,
            "browser.startup.page": 0,
            "datareporting.policy.dataSubmissionEnabled": False,
            "network.proxy.type": 0,
        }
        (Path(home) / "user.js").write_text("".join(
            f'user_pref("{k}", {json.dumps(v)});\n' for k, v in settings.items()))
        yield ["firefox", "--no-remote", "--profile", home]


@contextmanager
def planner(folder, *, redirect_home=None, family=False):
    home = folder if family else folder / "planner"
    home.mkdir(mode=0o700, exist_ok=True)
    demo.require(not home.is_symlink(), "Check the planner folder.")
    script = "desktop_planner.py" if family else "presentation_planner.py"
    cmd = [sys.executable, "-I", "-B", str(demo.ROOT / "classroom" / script)]
    with subprocess.Popen(cmd, cwd=home, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, text=True) as proc:
        try:
            proc.stdout.readline()
            url = proc.stdout.readline().strip()
            demo.require(re.fullmatch(r"http://127\.0\.0\.1:[0-9]+/#[a-zA-Z0-9_-]{43}", url),
                         "The planner is busy or could not start. Close the earlier planner first.")
            # Keep the one-time link out of process arguments, downloads and terminal output.
            with tempfile.NamedTemporaryFile("w", dir=redirect_home or home, suffix=".html") as redirect:
                redirect.write(f'<meta name="referrer" content="no-referrer">'
                               f'<meta http-equiv="refresh" content="0;url={url}">')
                redirect.flush()
                yield Path(redirect.name).as_uri()
        finally:
            proc.stdin.close()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.terminate()


def present(folder, notify):
    demo.start(notify, folder)
    users = demo.accounts(folder)
    with demo.exclusive(folder), profile(folder) as command, planner(folder) as plan:
        # No account data, sign-in links or tokens on the command line.
        pages = [demo.BASE + "/", plan, (demo.ROOT / "docs/educator-demo.html").as_uri(),
                 (demo.ROOT / "docs/mixed-age.html").as_uri(), demo.BASE + "/coop.html",
                 (demo.ROOT / "docs/evidence-review.html").as_uri()]
        with subprocess.Popen([*command, *pages], stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL) as browser:
            notify(users)
            if browser.wait():
                raise ValueError("Firefox closed unexpectedly. Reopen the demo in its own browser.")


class Panel:
    def __init__(self, root, folder=demo.DATA):
        self.root, self.folder = root, folder
        self.events = Queue()
        root.title("Flask and Lamp · RC9 live classroom")
        root.configure(bg="#f3f5e9")
        self.busy = False
        self.users = {}
        self.hide_after = None
        root.minsize(560, 530)
        frame = tk.Frame(root, bg="#f3f5e9", padx=28, pady=22)
        frame.pack(fill="both", expand=True)

        def label(text, size=12, bold=False):
            item = tk.Label(frame, text=text, bg="#f3f5e9", fg="#163e34", justify="left",
                            anchor="w", wraplength=555, font=("Sans", size, "bold" if bold else "normal"))
            item.pack(fill="x", pady=5)
            return item

        label("FLASK AND LAMP     /     RC9 DEVELOPMENT", 10, True)
        label("Live classroom", 22, True)
        label("For adult presentations with fictional records. Lessons, the quiz, coach reports and a separate planner run here. Work survives a restart.")
        label("Open uses a separate Firefox window with its own temporary certificate trust. Your usual browser stays unchanged.", 11)
        bar = tk.Frame(frame, bg="#f3f5e9")
        bar.pack(anchor="w", pady=10)
        self.launch = ttk.Button(bar, text="Open live classroom", command=lambda: self.run(False))
        self.launch.pack(side="left", padx=(0, 10), ipady=6)
        self.stop = ttk.Button(bar, text="Stop classroom", command=lambda: self.run(True))
        self.stop.pack(side="left", ipady=6)
        self.shortcut = ttk.Button(bar, text="Add to applications", command=self.add_shortcut)
        self.shortcut.pack(side="left", padx=(10, 0), ipady=6)
        self.status = label("First setup may take a few minutes. Keep this window open.", 11, True)
        label("Private sign-in details", 13, True)
        label("Pause screen sharing first. Type the selected username and its password. Sign out before switching roles.", 11)
        row = tk.Frame(frame, bg="#f3f5e9")
        row.pack(anchor="w", pady=5)
        self.role = ttk.Combobox(row, values=demo.ROLES, width=10, state="readonly")
        self.role.current(0)
        self.role.bind("<<ComboboxSelected>>", self.hide)
        self.role.pack(side="left")
        self.reveal = ttk.Button(row, text="Show for 30 seconds", command=self.toggle, state="disabled")
        self.reveal.pack(side="left", padx=8)
        self.password = tk.Label(row, fg="#163e34", bg="#f3f5e9", font=("Monospace", 12),
                                 text="••••••••••••••••", width=18)
        self.password.pack(side="left")
        label("Choose Open classroom → learner → The Good Samaritan. Finish the activity, then take the quiz. Sign in as parent to see the result. Close the demo browser before stopping.", 11)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<Escape>", self.hide)
        self.idle()
        self.launch.focus_set()
        root.after(120, self.poll)

    def add_shortcut(self):
        self.hide()
        try:
            wizard.install_shortcut(presentation=True)
        except (OSError, ValueError):
            messagebox.showinfo("Live classroom", "Could not add this shortcut. Keep using the original launcher. "
                               "An existing shortcut will stay unchanged.")
        else:
            messagebox.showinfo("Live classroom", "Look for Flask and Lamp RC9 Live in your applications. "
                               "Keep the extracted folder in place.")

    def idle(self):
        self.hide()
        self.users = {}
        self.busy = False
        self.launch.configure(state="normal")
        self.reveal.configure(state="disabled")
        ready = (self.folder / "session.json").exists()
        pending = (self.folder / "pending.json").exists()
        self.stop.configure(state="normal" if ready or pending else "disabled")
        self.shortcut.configure(state="normal" if ready else "disabled")

    def hide(self, event=None):
        if self.hide_after:
            self.root.after_cancel(self.hide_after)
            self.hide_after = None
        self.password.configure(text="••••••••••••••••")
        self.reveal.configure(text="Show for 30 seconds")

    def toggle(self):
        if self.hide_after:
            return self.hide()
        self.password.configure(text=self.users[self.role.get()])
        self.reveal.configure(text="Hide now")
        self.hide_after = self.root.after(30000, self.hide)

    def close(self):
        if self.busy:
            messagebox.showinfo("Live classroom", "Wait for setup to finish and close the demo Firefox window first.")
        else:
            self.root.destroy()

    def run(self, stop):
        if self.busy:
            return
        self.busy = True
        self.launch.configure(state="disabled")
        self.stop.configure(state="disabled")
        self.shortcut.configure(state="disabled")
        self.status.configure(text="Stopping the two presentation services…" if stop else "Checking the kit…")

        def work():
            try:
                if stop:
                    demo.stop(self.folder)
                    self.events.put("Stopped. Reopen to continue with the same records.")
                else:
                    present(self.folder, self.events.put)
                    self.events.put("Browser closed. Reopen it or stop the classroom to free resources.")
            except ValueError as e:
                self.events.put(str(e))
            except Exception:
                self.events.put("Could not open or stop the classroom. Keep its files. Check docs/live-demo.md before retrying.")
            finally:
                self.events.put(None)
        Thread(target=work, daemon=True).start()

    def poll(self):
        try:
            while True:
                msg = self.events.get_nowait()
                if msg is None:
                    self.idle()
                elif isinstance(msg, dict):
                    self.users = msg
                    self.reveal.configure(state="normal")
                    self.shortcut.configure(state="normal")
                    self.status.configure(text="Ready. Share just the Firefox window. Press Escape here to hide the password.")
                else:
                    self.status.configure(text=msg)
        except Empty:
            pass
        self.root.after(120, self.poll)


if __name__ == "__main__":
    os.umask(0o077)
    ui = tk.Tk()
    Panel(ui)
    ui.mainloop()
