"""The installed, local family desktop. Use one isolated browser session at a time."""
import os
from pathlib import Path
import subprocess
import sys
from threading import Thread

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Atk", "1.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Atk, Gdk, GLib, Gtk, Pango

import desktop_browser as browser
import desktop_family as family
import desktop_devices
import desktop_office
import live_demo as demo


EXAMPLE = Path.home() / ".local/share/flask-and-lamp-example"
GUIDANCE = ("Your work stays on this computer. Each session uses a temporary Firefox window. "
            "Stop if Firefox shows a certificate warning.")
EXAMPLE_HELP = ("Fictional example · Pause sharing before showing a password. In Firefox choose Open classroom. "
                "Try the first lesson and quiz as learner. Sign out, then use parent to see the score.")


def perform(action, notify):
    if action in ("new", "retry", "open", "backup", "repair", "planner", "tools", "office", "devices", "resources"):
        demo.require(not family.restore_pending(), family.RESTORE_WARNING)
    if action in ("tools", "office", "devices", "resources"):
        manifest = family.verified_kit()
        if action == "resources":
            notify("Choose free resources in the separate window. You can leave the classroom blank.")
            subprocess.run([sys.executable, "-E", "-s", "-B", str(family.ROOT / "classroom/desktop_resources.py")],
                           cwd=family.ROOT, check=True, stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return "Resource window closed. Find imported packs in Parent planner under Provider library."
        if action == "office":
            return desktop_office.open_office(notify)
        if action == "devices":
            return desktop_devices.open_devices(notify)
        browser.learning_tools(notify, manifest)
        return "Learning tools closed. Keep downloaded evidence and original files with your separate backups."
    if action in ("backup", "restore", "update"):
        family.verified_kit()
        subprocess.run([sys.executable, "-E", "-s", "-B", str(family.ROOT / "classroom/recovery_ui.py"), action],
                       cwd=family.ROOT, check=True, stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return "Back in Flask and Lamp. " + GUIDANCE
    if action == "example":
        browser.example(EXAMPLE, notify)
        return "Example closed. The fictional score and saved plan stay separate. Stop the example to free resources."
    if action == "stop-example":
        demo.stop(EXAMPLE)
        return "Example stopped. You can reopen the same fictional work later."
    if action == "stop":
        family.stop()
        return "Family classroom stopped. Reopen here to continue with your saved work."
    if action == "planner":
        with family.exclusive():
            family.state()
            browser.family_planner(notify)
        return "Private planner closed. Classroom scores must be entered in the planner by hand."
    if action in ("open", "new", "retry"):
        with family.exclusive():
            if action == "retry":
                demo.require(os.path.lexists(family.pending_path()), "Setup changed. Check the classroom again.")
            if action == "new":
                demo.require(not family.has_records(), "A classroom has appeared. Reopen it instead.")
            stage = family.start(notify, existing=action == "open", locked=True)
            blank = stage == "empty"
            try:
                browser.family(notify, blank=blank)
            finally:
                # Do not leave a first-run administrator invitation open unattended.
                if blank:
                    family.stop(locked=True)
        if blank:
            return "First setup window closed. Classroom stopped for privacy. Reopen to continue with your account."
        return "Family session closed. Choose Stop classroom to stop the local services."
    if action == "repair":
        status = family.state()
        if status == "missing":
            return "No installed family records found. You can set up a blank classroom or restore a backup."
        if status == "interrupted":
            return "First setup was interrupted. Choose Retry setup to resume the original blank classroom."
        if family.start(notify, existing=True) == "empty":
            family.stop()
            return "Classroom checked and stopped. Reopen privately to finish the first administrator account."
        return "Your original classroom is running. HTTPS and account checks passed. Choose Reopen."
    raise ValueError("Unknown desktop action.")


def label(text, *, title=False):
    widget = Gtk.Label(xalign=0)
    widget.set_line_wrap(True)
    widget.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
    widget.set_max_width_chars(62)
    if title:
        widget.set_markup("<b>" + GLib.markup_escape_text(text) + "</b>")
        widget.get_accessible().set_role(Atk.Role.HEADING)
    else:
        widget.set_text(text)
    return widget


class Window(Gtk.Window):
    def __init__(self):
        super().__init__(title="Flask and Lamp")
        monitor = self.get_display().get_primary_monitor() or self.get_display().get_monitor(0)
        bounds = monitor.get_workarea()
        self.set_default_size(min(586, bounds.width - 32), min(650, max(240, bounds.height - 90)))
        self.connect("delete-event", self.on_close)
        self.connect("key-press-event", self.on_key)
        self.busy = False
        self.actions = {}
        self.users = {}
        self.hide_timer = None
        view = Gtk.ScrolledWindow()
        view.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.add(view)
        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9, margin=20)
        view.add(panel)
        panel.add(label("FLASK AND LAMP     /     RC10.2", title=True))
        self.status = label(GUIDANCE)
        self.status.get_accessible().set_role(Atk.Role.STATUSBAR)
        self.status.set_can_focus(True)
        panel.add(self.status)
        self.spinner = Gtk.Spinner()
        panel.add(self.spinner)
        panel.add(label("Family classroom", title=True))
        panel.add(label("Use a private desktop account. The classroom and planner are stored separately. "
                        "Close the parent planner before a learner uses this computer."))
        family_row = Gtk.Box(spacing=8)
        panel.add(family_row)
        for name, text in (("new", "Start a blank classroom"), ("open", "Reopen classroom"),
                           ("retry", "Retry setup"), ("stop", "Stop classroom")):
            self.button(family_row, name, text, primary=name != "stop")
        planner_row = Gtk.Box(spacing=8)
        panel.add(planner_row)
        self.button(planner_row, "planner", "Parent planner")
        self.button(planner_row, "restore", "Restore my classroom")
        panel.add(Gtk.Separator())
        panel.add(label("Teaching and records", title=True))
        tools = Gtk.Box(spacing=8)
        panel.add(tools)
        self.button(tools, "tools", "Learning tools")
        self.button(tools, "office", "Office files")
        panel.add(label("Find printables, prepare a review or check a saved copy. "
                        "Save downloads separately before closing. Live editing is optional."))
        resources = Gtk.Box()
        panel.add(resources)
        self.button(resources, "resources", "Include free resources")
        panel.add(label("Prepare a USB folder or bring approved packs into your parent planner."))
        panel.add(Gtk.Separator())
        panel.add(label("Fictional example", title=True))
        panel.add(label("Try an existing lesson and a marked quiz. These sample accounts, scores and plans "
                        "stay apart from your family. The family backup excludes the example."))
        example_row = Gtk.Box(spacing=8)
        panel.add(example_row)
        self.button(example_row, "example", "Try a fictional example")
        self.button(example_row, "stop-example", "Stop example")
        self.details = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.details.add(label("Private example sign-in · Share only the Firefox window.", title=True))
        credentials = Gtk.Box(spacing=9)
        self.role = Gtk.ComboBoxText()
        self.role.get_accessible().set_name("Example username")
        for role in demo.ROLES:
            self.role.append_text(role)
        self.role.set_active(0)
        self.role.connect("changed", self.mask)
        self.reveal = Gtk.Button.new_with_label("Show for 30 seconds")
        self.reveal.connect("clicked", self.toggle)
        self.password = label("••••••••••••••••")
        self.password.get_accessible().set_role(Atk.Role.STATUSBAR)
        for item in (self.role, self.reveal, self.password):
            credentials.add(item)
        self.details.add(credentials)
        panel.add(self.details)
        panel.add(Gtk.Separator())
        panel.add(label("Optional setup", title=True))
        devices = Gtk.Box(spacing=8)
        panel.add(devices)
        self.button(devices, "devices", "Phones and family controls")
        panel.add(label("Review phone setup and practise controls. No device or router is required for lessons."))
        panel.add(Gtk.Separator())
        panel.add(label("Manage this installation", title=True))
        manage = Gtk.Box(spacing=8)
        panel.add(manage)
        self.button(manage, "backup", "Back up")
        self.button(manage, "update", "Updates")
        self.button(manage, "repair", "Check and repair")
        panel.add(label("Repair checks and starts the original services only. Close Firefox before stopping. "
                        "Closing this launcher leaves running classrooms available on this computer."))
        # Hide unavailable choices before sizing the window on a zoomed desktop.
        view.show_all()
        self.idle()
        self.show()

    def button(self, row, action, text, primary=False):
        item = Gtk.Button.new_with_label(text)
        item.connect("clicked", self.run, action)
        if primary:
            item.get_style_context().add_class("suggested-action")
        self.actions[action] = item
        row.add(item)

    def idle(self):
        self.mask()
        self.details.hide()
        self.users = {}
        self.busy = False
        self.spinner.stop()
        self.spinner.hide()
        known = family.has_records()
        pending = os.path.lexists(family.pending_path())
        saved = os.path.lexists(family.record_path())
        for item in self.actions.values():
            item.set_sensitive(True)
        self.actions["new"].set_visible(not known)
        self.actions["open"].set_visible(known and not pending)
        self.actions["retry"].set_visible(pending)
        for action in ("stop", "planner", "backup"):
            self.actions[action].set_sensitive(saved)
        self.actions["restore"].set_sensitive(not known)
        interrupted = family.restore_pending()
        self.actions["restore"].set_label("Check backup" if interrupted else "Restore my classroom")
        if interrupted:
            self.status.set_text(family.RESTORE_WARNING)
            self.actions["restore"].set_sensitive(True)
            for action in ("new", "retry", "open", "backup", "repair", "planner", "tools", "office", "devices", "resources"):
                self.actions[action].set_sensitive(False)
            self.actions["open"].hide()
            self.actions["retry"].hide()
        example = os.path.lexists(EXAMPLE / "session.json")
        self.actions["example"].set_label("Reopen fictional example" if example else "Try a fictional example")
        self.actions["stop-example"].set_sensitive(example or os.path.lexists(EXAMPLE / "pending.json"))

    def mask(self, *_):
        if self.hide_timer is not None:
            GLib.source_remove(self.hide_timer)
            self.hide_timer = None
        self.password.set_text("••••••••••••••••")
        self.reveal.set_label("Show for 30 seconds")
        return False

    def toggle(self, *_):
        if self.hide_timer is not None:
            return self.mask()
        if self.users:
            self.password.set_text(self.users[self.role.get_active_text()])
            self.reveal.set_label("Hide now")
            self.hide_timer = GLib.timeout_add_seconds(30, self.mask)

    def on_key(self, _, event):
        if event.keyval == Gdk.KEY_Escape:
            self.mask()
        return False

    def on_close(self, *_):
        if self.busy:
            self.mask()
            self.status.set_text("Wait for setup to finish and close the separate tools or Firefox window first.")
        return self.busy

    def update(self, message):
        if message is None:
            self.idle()
            self.status.grab_focus()
        elif isinstance(message, dict):
            self.users = message
            self.status.set_text(EXAMPLE_HELP)
            self.role.set_active(0)
            self.details.show_all()
            self.role.grab_focus()
        else:
            self.status.set_text(message)
        return False

    def confirm(self, action):
        options = {
            "new": ("Create a blank family classroom?",
                    "Finish setup privately now. The first person to finish becomes administrator. Choose Group "
                    "learning and create your own password. No example users or lessons are added."),
            "example": ("Prepare a separate fictional classroom?",
                        "This installs demonstration lessons on this computer. Quiz submissions persist after restart. "
                        "Use fictional information only. Your family classroom stays separate."),
        }
        if action not in options or (action == "example" and os.path.lexists(EXAMPLE / "session.json")):
            return True
        title, detail = options[action]
        prompt = Gtk.MessageDialog(transient_for=self, modal=True, text=title)
        prompt.format_secondary_text(detail)
        prompt.add_button("Cancel", Gtk.ResponseType.CANCEL)
        prompt.add_button("Continue", Gtk.ResponseType.OK)
        prompt.set_default_response(Gtk.ResponseType.CANCEL)
        accepted = prompt.run() == Gtk.ResponseType.OK
        prompt.destroy()
        return accepted

    def run(self, _, action):
        if self.busy or not self.confirm(action):
            return
        self.busy = True
        for item in self.actions.values():
            item.set_sensitive(False)
        self.spinner.show()
        self.spinner.start()
        self.status.set_text("Checking this installation. Keep this window open…")
        self.status.grab_focus()

        def notify(message):
            GLib.idle_add(self.update, message)

        def work():
            try:
                notify(perform(action, notify))
            except ValueError as error:
                notify(str(error) if type(error) is ValueError else family.CHANGED)
            except Exception:
                notify("This step could not finish. Close the other session and try again. Keep all records. "
                       "If the problem continues, check the installed version and local storage with the owner.")
            finally:
                notify(None)
        Thread(target=work, daemon=True).start()


def main():
    os.umask(0o077)
    window = Window()
    window.connect("destroy", Gtk.main_quit)
    Gtk.main()


if __name__ == "__main__":
    main()
