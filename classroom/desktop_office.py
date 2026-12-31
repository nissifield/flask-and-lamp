"""Local blank files and a separate, opt-in two-adult trial on a prepared test PC."""
import os
from pathlib import Path
import secrets
import subprocess
import sys
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "parent"))
try:
    from office import DOWNLOADS
finally:
    sys.path.pop(0)

TYPES = {
    "docx": ("Document", "Check that restricted fields still limit what you can type."),
    "xlsx": ("Spreadsheet", "Compare each chart with its data. Bars can disappear."),
    "pptx": ("Presentation", "Check each slide title for missing words."),
}
FOLDER = "Flask and Lamp Office"
GUIDE = "docs/workspace-runtime.md"
MISSING = ("Live editing needs a separate test setup. You can still save blank files. "
           "Ask your helper to follow " + GUIDE + ".")
FAILED = ("The trial stopped or could not start. Edits may be incomplete. "
          "Ask your helper to check the setup and cleanup steps in " + GUIDE + ".")
READY = "River and Garden are connected. Use fictional text only. Try typing in each window."


def open_office(notify):
    notify("Use the Office files window to save a blank file or check the current trial status.")
    subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve())], cwd=ROOT,
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   check=True)
    return "Office files closed. Keep a separate backup of any files you save."


def save_blank(suffix):
    """Save in a private local folder, even on displays too small for GTK's file picker."""
    if suffix not in TYPES:
        raise ValueError()
    data = DOWNLOADS["/office/blank." + suffix][2]()
    folder = Path.home() / FOLDER
    try:
        folder.mkdir(mode=0o700, exist_ok=True)
    except FileExistsError:
        raise OSError("Office folder unavailable") from None
    directory = os.open(folder, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
    try:
        info = os.fstat(directory)
        if info.st_uid != os.geteuid() or info.st_mode & 0o077:
            raise PermissionError()
        # Complete the write before exposing a numbered file. Never replace an existing copy.
        pending = ".blank-" + secrets.token_hex(12)
        fd = os.open(pending, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory)
        try:
            with os.fdopen(fd, "wb") as output:
                output.write(data)
                output.flush()
                os.fsync(output.fileno())
            for number in range(1, 1001):
                name = f"{TYPES[suffix][0]} {number}.{suffix}"
                try:
                    os.link(pending, name, src_dir_fd=directory, dst_dir_fd=directory)
                except FileExistsError:
                    continue
                return name
            raise FileExistsError()
        finally:
            os.unlink(pending, dir_fd=directory)
    finally:
        os.close(directory)


def prepared_python():
    """Use only the documented private test environment, based on this system Python."""
    cache = Path.home() / ".cache"
    lab = cache / "flask-RC5-operator"
    venv = lab / "venv"
    python = venv / "bin/python"
    try:
        for location in (cache, lab, venv, venv / "bin", venv / "pyvenv.cfg"):
            info = location.stat()
            if location.is_symlink() or info.st_uid != os.geteuid() or info.st_mode & 0o022:
                return None
        if venv.stat().st_mode & 0o077 or not python.samefile(sys.executable):
            return None
    except OSError:
        return None
    return python


def trial_worker():
    """Private child under the operator environment. Check again on every start."""
    sys.path.insert(0, str(ROOT / "workspace"))
    import try_office
    request = sys.stdin.readline().strip()
    if request != "CHECK" and request not in {"TRY " + suffix for suffix in TYPES}:
        return 1
    errors = try_office.check()
    if errors:
        print("Missing: " + errors[0])
        return 1
    if request == "CHECK":
        return 0
    return try_office.run_confirmed(request.split()[1], lambda: print("CONNECTED", flush=True))


def trial_request(suffix, notify):
    """None checks only. Keep stdin open while the two temporary editors are in use."""
    if suffix is not None and suffix not in TYPES:
        raise ValueError()
    python = prepared_python()
    if not python:
        return False, MISSING
    command = [str(python), "-I", "-B", str(Path(__file__).resolve()), "--trial-worker"]
    try:
        if suffix is None:
            result = subprocess.run(command, cwd=ROOT, input="CHECK\n", text=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=120)
            if result.returncode:
                first = next((line.removeprefix("Missing: ") for line in result.stdout.splitlines()
                              if line.startswith("Missing: ")), "")
                return False, (first + " " + MISSING).strip()
            capacity = next((line for line in result.stdout.splitlines()
                             if line.startswith("Host total memory ")), "")
            return True, ("Local tools found. Nothing started. " + capacity).strip()
        with subprocess.Popen(command, cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, text=True) as child:
            child.stdin.write("TRY " + suffix + "\n")
            child.stdin.flush()
            for line in child.stdout:
                if line.strip() == "CONNECTED":
                    notify(READY + " Close either window to discard all edits.")
            if child.wait() == 0:
                return False, "Trial ended. The temporary workspace was removed."
    except (OSError, subprocess.TimeoutExpired, UnicodeError):
        pass
    return False, FAILED if suffix else MISSING


def window():
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Atk", "1.0")
    from gi.repository import Gtk, Atk, GLib, Pango

    win = Gtk.Window(title="Office files · Flask and Lamp")
    display = win.get_display()
    bounds = (display.get_primary_monitor() or display.get_monitor(0)).get_workarea()
    win.set_default_size(min(510, bounds.width - 32), min(610, max(180, bounds.height - 90)))
    scroll = Gtk.ScrolledWindow()
    scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    win.add(scroll)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, border_width=16)
    scroll.add(box)

    def add(item, target=box):
        target.pack_start(item, False, False, 0)
        return item

    def label(text, target=box):
        row = Gtk.Label(label=text, xalign=0, wrap=True, max_width_chars=46)
        row.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        return add(row, target)

    def message(target):
        row = label("", target)
        row.set_selectable(True)
        row.get_accessible().set_role(Atk.Role.STATUSBAR)

        def reveal(widget, allocation):
            if widget.is_focus():
                point = widget.translate_coordinates(scroll, 0, 0)
                if point:
                    bar = scroll.get_vadjustment()
                    top = bar.get_value() + point[1]
                    bar.clamp_page(top, top + allocation.height)

        row.connect("size-allocate", reveal)

        def report(text):
            row.set_text(text)
            row.get_accessible().set_name(text)
            if text:
                row.grab_focus()

        return report

    label("Edit a blank file in your usual office app. Use fictional work for this preview. "
          "No internet or classroom needed.")
    formats = add(Gtk.ComboBoxText())
    formats.get_accessible().set_name("File type")
    for suffix, (title, _) in TYPES.items():
        formats.append(suffix, title + " (." + suffix + ")")
    advice = label("")
    formats.connect("changed", lambda item: advice.set_text(
        "Reopen your edited copy to check it. " + TYPES[item.get_active_id()][1]))
    formats.set_active(0)
    label("Each new file gets its own number in Home → " + FOLDER + ".")
    save = add(Gtk.Button(label="Save a blank file"))
    status = message(box)

    def save_file(_):
        try:
            name = save_blank(formats.get_active_id())
            status(f"Saved {name} in Home → {FOLDER}. Rename it in Files and back it up separately.")
        except FileExistsError:
            status("No free file name. Check the folder and move earlier copies somewhere safe.")
        except OSError:
            status("Could not save. Check free space and ask a helper to check your private folder.")

    save.connect("clicked", save_file)
    label("To record your finished work, open the parent planner and find Record work. "
          "Choose your saved copy there. The planner keeps a fingerprint and file type only.")
    add(Gtk.Separator())
    enable = add(Gtk.CheckButton(label="Show optional two-adult trial"))
    panel = add(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10))
    label("Use a separate test computer with made-up details only. This needs a helper to prepare "
          "Linux x86-64, rootless Podman and a browser. No chat or calls.", panel)
    label("Images took about 4.6 GB in testing. The editor and Files have limits of 2400 and "
          "1200 MiB. Allow extra disk and memory for the system and browser. Minimum hardware "
          "is still unknown.", panel)
    check = add(Gtk.Button(label="Check local setup"), panel)
    start = add(Gtk.Button(label="Try editing together…"), panel)
    start.set_sensitive(False)
    progress = message(panel)

    def toggle(button):
        panel.set_visible(button.get_active())
        progress("")
        start.set_sensitive(False)

    def finish(ready, message):
        for control in (formats, save, enable, check):
            control.set_sensitive(True)
        start.set_sensitive(ready)
        progress(message)

    def run(button):
        suffix = None
        if button == start:
            suffix = formats.get_active_id()
            dialog = Gtk.MessageDialog(transient_for=win, modal=True, message_type=Gtk.MessageType.WARNING,
                                       text="Start a temporary " + suffix.upper() + " trial?")
            dialog.format_secondary_text(
                "Use an isolated test computer. Two fictional adults share a new blank file on this "
                "computer for up to 15 minutes. All edits are discarded. Never enter personal details.\n\n"
                "Local HTTPS ports 18443 and 19443 will be used. Wait for both writers to connect. "
                "If disconnected, close either browser even if it says “All changes saved”.")
            dialog.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Start trial", Gtk.ResponseType.OK)
            dialog.set_default_response(Gtk.ResponseType.CANCEL)
            answer = dialog.run()
            dialog.destroy()
            if answer != Gtk.ResponseType.OK:
                return
        for control in (formats, save, enable, check, start):
            control.set_sensitive(False)
        progress("Checking local setup…" if not suffix else
                 "Starting both windows. Wait for confirmation here before typing.")

        def work():
            try:
                result = trial_request(suffix, lambda message: GLib.idle_add(progress, message))
            except Exception:
                result = False, FAILED
            GLib.idle_add(finish, *result)

        Thread(target=work).start()

    enable.connect("toggled", toggle)
    check.connect("clicked", run)
    start.connect("clicked", run)
    win.connect("delete-event", lambda *_: not enable.get_sensitive())
    win.show_all()
    panel.hide()
    return win


if __name__ == "__main__":
    if sys.argv[1:] == ["--trial-worker"]:
        try:
            sys.exit(trial_worker())
        except (KeyboardInterrupt, Exception):
            # Never show a traceback with account, browser or directory details.
            sys.exit(1)
    main = window()
    from gi.repository import Gtk
    main.connect("destroy", Gtk.main_quit)
    Gtk.main()
