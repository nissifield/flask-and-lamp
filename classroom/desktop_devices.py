"""Optional device checks. No calls to the phone service, router or live planner."""
from datetime import date
from functools import cache
from ipaddress import IPv4Address
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import unicodedata

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Atk", "1.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Atk, Gdk, GLib, Gtk, Pango

ROOT = Path(__file__).resolve().parents[1]
MAX_DAY = 96 * 1024


@cache
def preview_rules():
    # The parent scripts share sibling modules. Keep the desktop import path intact.
    sys.path.insert(0, str(ROOT / "parent"))
    try:
        from plans import preview
        from router import PRIVATE
        return preview, PRIVATE
    finally:
        sys.path.pop(0)


def open_devices(notify):
    notify("Finish your device checks in the new window.")
    subprocess.run([sys.executable, "-I", "-B", str(ROOT / "classroom/desktop_devices.py")],
                   cwd=ROOT, check=True, stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return "Device checks closed. No phone or router settings changed."


def practice(site, exception, pause):
    """Exercise the planner's rules with no household, managed feeds or hardware."""
    preview, _ = preview_rules()
    tablet = dict(lists=["Family sites"], devices=[], pauses=[])
    if exception:
        tablet["lists"].append("Reading exception")
    if pause:
        tablet["pauses"].append(dict(days="daily", start="10:00", end="10:30"))
    plan = dict(people=[tablet, dict(lists=[], devices=[], pauses=[]), dict(lists=[], devices=[], pauses=[])],
                lists=[dict(name="Family sites", kind="block", sites=["games.example"]),
                       dict(name="Reading exception", kind="allow", sites=["books.games.example"])])
    return "\n".join(name + " · " + preview(plan, index, "Mon", "10:15", site)["result"]
                     for index, name in enumerate(("Tablet", "Sibling", "Guest")))


def pairing_command(address):
    _, private = preview_rules()
    try:
        host = IPv4Address(address.strip())
        if any(net.network_address < host < net.broadcast_address for net in private):
            return f"android/pair.sh {host}"
    except ValueError:
        pass
    raise ValueError("Enter the server’s private home IPv4 address, such as 192.168.1.42.")


def unique(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError
    return fields


def safe_text(value, limit):
    return (isinstance(value, str) and len(value) <= limit
            and not re.search(r"[<>@]|https?://|www\.|\d(?:[ ().-]*\d){7}", value, re.I)
            and all(unicodedata.category(c) not in {"Cc", "Cf", "Cs", "Zl", "Zp"} for c in value))


def day_summary(path):
    """Match My Lamp LearningDay.java. Show counts only, never paths or free text."""
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as source:
        if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
            raise ValueError
        raw = source.read(MAX_DAY + 1)
    if len(raw) > MAX_DAY:
        raise ValueError
    day = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    if not (isinstance(day, dict) and day.keys() == {"schema", "day", "tasks", "assessment", "feedback"}
            and day["schema"] == "my-lamp-day-1" and isinstance(day["day"], str)
            and re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", day["day"])
            and isinstance(day["tasks"], list) and 1 <= len(day["tasks"]) <= 60
            and safe_text(day["assessment"], 400) and safe_text(day["feedback"], 400)):
        raise ValueError
    when = date.fromisoformat(day["day"])
    minutes = 0
    for task in day["tasks"]:
        if not (isinstance(task, dict) and task.keys() == {"title", "minutes"}
                and safe_text(task["title"], 160) and task["title"].strip()
                and type(task["minutes"]) is int and 1 <= task["minutes"] <= 1440):
            raise ValueError
        minutes += task["minutes"]
    return f"Format checked · {when} · Tasks {len(day['tasks'])} · {minutes} min"


class Window(Gtk.Window):
    def __init__(self):
        super().__init__(title="Phones and family controls · Flask and Lamp")
        monitor = self.get_display().get_primary_monitor() or self.get_display().get_monitor(0)
        self.bounds = bounds = monitor.get_workarea()
        self.set_default_size(min(540, bounds.width - 32), min(650, max(180, bounds.height - 90)))
        self.connect("destroy", lambda *_: Gtk.main_quit() if Gtk.main_level() else None)
        self.connect("key-press-event", self.escape)
        self.scroll = Gtk.ScrolledWindow()
        self.scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.add(self.scroll)
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin=16)
        self.scroll.add(self.box)
        self.label("Optional checks · No settings change here.")
        self.topic = Gtk.ComboBoxText()
        self.topic.get_accessible().set_name("Choose a device check")
        for title in ("Try family filters", "Check a My Lamp day", "Plan parent phone setup", "Restore access"):
            self.topic.append_text(title)
        self.box.add(self.topic)
        self.topic.connect("changed", self.change)
        self.topic.set_active(0)

    def escape(self, _, event):
        if event.keyval == Gdk.KEY_Escape:
            self.close()
            return True
        return False

    def label(self, text):
        label = Gtk.Label(label=text, xalign=0)
        label.set_line_wrap(True)
        label.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        label.set_max_width_chars(48)
        self.box.add(label)
        return label

    def field(self, caption, limit):
        entry = Gtk.Entry()
        entry.set_max_length(limit)
        self.label(caption).set_mnemonic_widget(entry)
        entry.get_accessible().set_name(caption)
        self.box.add(entry)
        entry.connect("changed", self.clear)
        return entry

    def button(self, text, callback):
        button = Gtk.Button(label=text)
        self.box.add(button)
        button.connect("clicked", callback)
        return button

    def action(self, text, callback):
        self.run_check = self.button(text, callback)
        self.result = self.label("")
        self.result.get_accessible().set_role(Atk.Role.STATUSBAR)
        self.result.set_selectable(True)

    def clear(self, *_):
        self.result.set_text("")

    def change(self, topic):
        for child in self.box.get_children()[2:]:
            if isinstance(child, Gtk.Entry):
                child.set_text("")
            child.destroy()
        (self.filters, self.learner, self.parent, self.recovery)[topic.get_active()]()
        self.button("Close", lambda *_: self.close())
        self.scroll.get_vadjustment().set_value(0)
        self.show_all()

    def filters(self):
        self.label("Practice only. A fictional tablet blocks games.example and its subdomains. "
                   "Try the reading exception, then a pause. No sites are contacted.")
        self.site = self.field("Website to try", 253)
        self.exception = Gtk.CheckButton(label="Allow books.games.example")
        self.pause = Gtk.CheckButton(label="Pause the tablet for 30 min")
        for option in (self.exception, self.pause):
            self.box.add(option)
            option.connect("toggled", self.clear)
        self.action("Compare devices", self.compare)
        self.site.connect("activate", self.compare)
        self.site.set_text("books.games.example")
        self.compare()
        self.label("Real controls need a separate OpenWrt setup. For a pause, set up the server timer. "
                   "In the private planner check a spare device’s name and address. Use Verify filter "
                   "before applying a block. Check a fresh lookup, the classroom and an adult device. "
                   "If results differ, choose Disable filter. For a manual pause, use Resume now.")
        self.label("Existing streams, mobile data, other networks, VPNs, IPv6 and alternate DNS can bypass rules.")

    def compare(self, *_):
        try:
            text = practice(self.site.get_text(), self.exception.get_active(), self.pause.get_active())
        except ValueError as error:
            text = str(error)
        self.result.set_text(text)

    def recovery(self):
        self.label("Choose the problem. These steps rely on what you see on your device. "
                   "This window cannot confirm a live restriction.")
        steps = {
            "A site is still blocked": "Choose Disable filter in the planner. Check a fresh website lookup "
            "on the target, a sibling’s device and a guest device. Check that local lessons still open.",
            "Internet is paused": "In the planner, check the last router response. Choose Resume now for a "
            "manual pause or Disable schedule for weekly hours. Check a new connection. If the planner is "
            "unavailable, ask the server owner to stop renewals using the offline recovery guide.",
            "A reply is missing": "In My Lamp, Retry checks an existing request. Wait for confirmation. "
            "An expired timer alone cannot confirm internet access. Try Open classroom in the meantime.",
            "An app is paused": "In My Lamp, check Screen time settings. Only managed devices support app "
            "pauses. A saved selection can be pending. Compare Suspended at last sync with the phone. "
            "If offline, Stop sharing requests local release. When connected, clear the selection and apply "
            "it to that device. Reopen the app to confirm. If still blocked, ask the device administrator "
            "for help. Avoid resetting the phone."
        }
        self.problem = Gtk.ComboBoxText()
        self.problem.get_accessible().set_name("What needs attention?")
        for case in steps:
            self.problem.append_text(case)
        self.box.add(self.problem)
        self.result = self.label("")
        self.result.get_accessible().set_role(Atk.Role.STATUSBAR)
        self.problem.connect("changed", lambda c: self.result.set_text(steps[c.get_active_text()]))
        self.problem.set_active(0)
        self.label("For detailed recovery steps, see docs/guides/devices.md in the project folder.")

    def learner(self):
        self.label("In the private planner choose Plan my week, one date and one learner. "
                   "Prepare a day for My Lamp, review the tasks and messages, then Save My Lamp day. "
                   "Choose that JSON file here. A full plan or backup will not work.")
        if self.bounds.width < 720 or self.bounds.height < 510:
            # GTK's standard chooser is too wide on small, magnified desktops.
            self.day_path = self.field("Full path to my-lamp-day.json", 4096)
            self.day_path.set_placeholder_text("~/Downloads/my-lamp-day.json")
            self.action("Check file", self.check_path)
            self.day_path.connect("activate", self.check_path)
        else:
            self.action("Choose a day file", self.choose)
        self.label("This checks the file format locally. Anyone with the file can read it. "
                   "Check the learner and remove private details yourself before sharing.")
        self.label("Transfer only the day file you reviewed to the right phone. "
                   "In the separately installed My Lamp 0.2.3 or later, "
                   "open Today’s learning → Choose my day. This works offline without pairing. "
                   "Record progress separately before leaving the checklist. Delete the copy after use.")

    def check_path(self, *_):
        path = self.day_path.get_text()
        if path.startswith("~/"):
            path = str(Path.home() / path[2:])
        self.day_path.set_text("")
        self.check_file(path if os.path.isabs(path) else None)

    def choose(self, *_):
        self.clear()
        # GtkFileChooserDialog adds accepted paths to the desktop's recent files,
        # even in local-only mode. Keep file selection separate from accepting it.
        dialog = Gtk.Dialog(title="Choose a My Lamp day", transient_for=self, modal=True)
        dialog.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Check file", Gtk.ResponseType.OK)
        picker = Gtk.FileChooserWidget(action=Gtk.FileChooserAction.OPEN, local_only=True)
        dialog.get_content_area().pack_start(picker, True, True, 0)
        downloads = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD)
        picker.set_current_folder(downloads if downloads and os.path.isdir(downloads) else str(Path.home()))
        picker.connect("file-activated", lambda *_: dialog.response(Gtk.ResponseType.OK))
        files = Gtk.FileFilter()
        files.set_name("My Lamp day (.json)")
        files.add_pattern("*.json")
        picker.add_filter(files)
        dialog.set_default_size(min(900, self.bounds.width - 60), min(620, self.bounds.height - 100))
        try:
            dialog.show_all()
            if dialog.run() == Gtk.ResponseType.OK:
                self.check_file(picker.get_filename())
        finally:
            dialog.destroy()

    def check_file(self, path):
        try:
            text = day_summary(path)
        except (OSError, ValueError, TypeError, RecursionError):
            text = "Could not check this file. Save a fresh My Lamp day from the planner and try again."
        self.result.set_text(text)

    def parent(self):
        self.label("Preview only. The phone apps and service need separate setup. "
                   "Use a signed parent app on one trusted adult phone with Android 9+, "
                   "an up-to-date WebView, a screen lock and home Wi-Fi.")
        self.address = self.field("Server’s home IPv4 address", 64)
        self.address.set_placeholder_text("Example 192.168.1.42")
        self.address.connect("activate", self.prepare)
        self.action("Show setup command", self.prepare)
        self.label("Ask the server owner to use a separate source copy of this release. Building "
                   "apps in the installed folder can stop the launcher from opening. Read docs/android.md "
                   "in the source copy. Confirm the address and sign out of the desktop planner.")
        self.label("Run the command only in that source folder on the server, as the planner owner. "
                   "It downloads setup tools, installs the phone service and shows a private "
                   "invitation. Keep port 8843 private.")
        self.label("Choose Scan invitation within five minutes. Check the address before choosing Pair. "
                   "Keep the invitation off shared screens. If the phone is lost, revoke access on the "
                   "server with python3 parent/phone.py revoke. Forget this phone only clears local access.")

    def prepare(self, *_):
        try:
            text = pairing_command(self.address.get_text())
        except ValueError as error:
            text = str(error)
        self.result.set_text(text)


if __name__ == "__main__":
    os.umask(0o077)
    window = Window()
    Gtk.main()
