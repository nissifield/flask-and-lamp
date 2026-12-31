"""Private GTK controls for the installed family classroom."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
from threading import Thread

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Atk", "1.0")
from gi.repository import Atk, GLib, Gtk, Pango

import recovery_ui_actions as actions


TITLES = {"backup": "Back up family work", "restore": "Check or restore family work", "update": "Check an update"}
INTRO = {
    "backup": "Back up briefly stops your classroom. Close family windows. Select two private drives for a "
              "new backup. To verify an earlier one, select both dated folders and choose Verify only.",

    "restore": "Choose both dated folders from the same backup. Verify opens them without importing records. "
               "Use encrypted storage. The private key will ask for its recovery phrase.",
    "update": "Select the extracted Flask-and-Lamp folder from a separately verified candidate kit. "
              "Compare files without running the candidate. This check cannot install an update.",
}
EXCLUSIONS = ("Included in a family backup — classroom, certificate volume and saved planner. "
              "Keep offline evidence, original files, Office attempts, settings and recovery material separately. "
              "The fictional example is separate.")
FAIL = ("Could not finish. Check both drives, available space, the recovery phrase and original app version. "
        "Keep earlier backups and any incomplete records. Do not reopen a partially restored classroom.")


def summary():
    try:
        revision = json.loads((actions.certificate.ROOT / "portable.json").read_text())["revision"]
        if not re.fullmatch("[a-f0-9]{40}", revision):
            raise ValueError
    except (OSError, TypeError, ValueError, KeyError):
        revision = "unconfirmed"
    try:
        path = actions.family.record_path().with_name(actions.LAST)
        stamp = actions.family_status.read_private(path, 40).decode("ascii").strip()
        datetime.strptime(stamp, "%Y-%m-%d %H%M%S UTC")
    except (OSError, ValueError):
        stamp = "none recorded"
    return f"Installed revision {revision[:12]}  ·  Last desktop backup {stamp}"


class FolderField(Gtk.Box):
    """Pick a local directory without publishing it to the desktop Recent list."""

    def __init__(self, parent, name):
        super().__init__(spacing=6)
        self.path = Gtk.Entry()
        self.path.set_placeholder_text("Full folder path")
        self.path.get_accessible().set_name(name)
        self.pack_start(self.path, True, True, 0)
        self.browse = Gtk.Button.new_with_label("Browse…")
        self.browse.get_accessible().set_name("Browse for " + name)
        self.browse.connect("clicked", self.choose, parent, name)
        self.add(self.browse)

    def get_filename(self):
        text = self.path.get_text()
        return text if os.path.isabs(text) else None

    def choose(self, button, parent, name):
        # FileChooserButton and FileChooserDialog register accepted folders in
        # recently-used.xbel. Keep the widget local, without changing GTK settings.
        dialog = Gtk.Dialog(title=name, transient_for=parent, modal=True)
        dialog.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Choose folder", Gtk.ResponseType.OK)
        picker = Gtk.FileChooserWidget(action=Gtk.FileChooserAction.SELECT_FOLDER,
                                       local_only=True, create_folders=False)
        picker.set_current_folder(self.get_filename() or str(Path.home()))
        dialog.get_content_area().pack_start(picker, True, True, 0)
        screen = parent.get_display().get_monitor_at_window(parent.get_window()).get_workarea()
        dialog.set_default_size(min(740, screen.width - 32), min(500, screen.height - 80))
        try:
            dialog.get_child().show_all()
            minimum, _ = dialog.get_child().get_preferred_size()
            if minimum.width > screen.width - 32 or minimum.height > screen.height - 80:
                parent.report("The folder browser needs more space. Paste the full folder path or reduce zoom.")
                self.path.grab_focus()
                return
            dialog.show_all()
            if dialog.run() == Gtk.ResponseType.OK:
                selected = picker.get_filename()
                if selected:
                    self.path.set_text(selected)
        finally:
            dialog.destroy()


class Window(Gtk.Window):
    def __init__(self, mode):
        super().__init__(title=TITLES[mode] + " · Flask and Lamp")
        self.mode, self.busy = mode, False
        monitor = self.get_display().get_primary_monitor() or self.get_display().get_monitor(0)
        bounds = monitor.get_workarea()
        width = min(660, bounds.width - 32)
        self.set_default_size(width, min(640, max(180, bounds.height - 90)))
        self.connect("delete-event", lambda *_: self.busy)
        self.connect("destroy", lambda *_: Gtk.main_quit() if Gtk.main_level() else None)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.add(scroll)
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, border_width=20)
        scroll.add(self.box)
        title = self.label("")
        title.set_markup("<b>FLASK AND LAMP     /     FAMILY RECOVERY</b>")
        title.set_selectable(True)
        title.get_accessible().set_role(Atk.Role.HEADING)
        self.label(INTRO[mode])
        self.details = self.label(summary())
        self.label(EXCLUSIONS)
        self.form = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.box.pack_start(self.form, False, False, 0)
        self.first = self.choose({"backup": "Drive for encrypted copies", "restore": "Family backup folder",
                                  "update": "Extracted candidate folder"}[mode])
        if mode != "update":
            self.second = self.choose("Drive for recovery key and receipt" if mode == "backup" else "Recovery key folder")
            self.earlier = Gtk.CheckButton.new_with_label("Use an earlier desktop backup")
            self.earlier.get_child().set_line_wrap(True)
            self.form.add(self.earlier)
            help_text = ("For RC9.1 and RC9.1.1 on Ubuntu, or RC9.2, RC10 and RC10.1 on Ubuntu or Fedora. "
                         "Select before verifying and again before restoring. Keep the original backup, key and installer.")
            self.earlier.get_accessible().set_description(help_text)
            self.form.add(Gtk.Label(label=help_text, xalign=0, wrap=True, max_width_chars=58))
            self.size = Gtk.SpinButton.new_with_range(1, 65536, 1)
            self.size.set_value(8)
            self.field("Space to require in GiB. Allow for both uncompressed volumes and planner.", self.size)
        if mode == "backup":
            self.phrase, self.again = Gtk.Entry(), Gtk.Entry()
            for field in (self.phrase, self.again):
                field.set_visibility(False)
                field.set_input_purpose(Gtk.InputPurpose.PASSWORD)
            self.field("New recovery phrase, at least 16 characters. Store it privately.", self.phrase)
            self.field("Repeat the phrase. There is no reset if you lose it.", self.again)
        elif mode == "restore":
            self.label("Restore creates a new classroom and readable planner on this machine. "
                       "Use an isolated replacement computer with the original server off. "
                       "Keep it offline until accounts and sessions have been checked.")
        else:
            self.label("Before changing versions, make and verify a fresh backup. Check compatibility, "
                       "free space and time to return. Keep the matching installer and data for each version. "
                       "Do not run older software on newer records.")
        if mode == "restore":
            self.warning = self.label(actions.family.RESTORE_WARNING)
            self.warning.set_no_show_all(True)
            self.warning.set_selectable(True)
            self.warning.get_accessible().set_role(Atk.Role.ALERT)
        self.status = self.label("Choose the folders above to begin.")
        self.status.set_selectable(True)
        self.status.get_accessible().set_role(Atk.Role.STATUSBAR)
        self.status.connect("size-allocate", self.reveal_status)
        self.buttons = Gtk.ButtonBox(spacing=6)
        if width < 580:
            self.buttons.set_orientation(Gtk.Orientation.VERTICAL)
        self.buttons.set_layout(Gtk.ButtonBoxStyle.END)
        self.box.pack_start(self.buttons, False, False, 0)
        if mode in ("backup", "restore"):
            self.button("Verify only", "verify")
        names = {"backup": "Back up", "restore": "Restore on new computer", "update": "Compare versions"}
        self.primary = self.button(names[mode], mode)
        self.guard_restore()
        close = Gtk.Button.new_with_label("Close")
        close.connect("clicked", lambda *_: self.close())
        self.buttons.add(close)

    def label(self, text):
        label = Gtk.Label(label=text, xalign=0, wrap=True, max_width_chars=58)
        label.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        self.box.pack_start(label, False, False, 0)
        return label

    def field(self, name, widget):
        self.form.pack_start(Gtk.Label(label=name, wrap=True, max_width_chars=58, xalign=0), False, False, 0)
        widget.get_accessible().set_name(name)
        self.form.pack_start(widget, False, False, 0)

    def choose(self, name):
        picker = FolderField(self, name)
        self.field(name, picker)
        return picker

    def button(self, name, mode):
        button = Gtk.Button.new_with_label(name)
        button.connect("clicked", lambda *_: self.run(mode))
        self.buttons.add(button)
        return button

    def guard_restore(self):
        if self.mode != "restore":
            return False
        pending = actions.family.restore_pending()
        self.primary.set_sensitive(not pending)
        self.warning.set_visible(pending)
        return pending

    def reveal_status(self, widget, allocation):
        # Progress and failure text can expand after focus scrolls into view.
        if widget.is_focus():
            scroll = self.get_child()
            position = widget.translate_coordinates(scroll, 0, 0)
            if position:
                adjustment = scroll.get_vadjustment()
                top = adjustment.get_value() + position[1]
                adjustment.clamp_page(top, top + allocation.height)

    def report(self, message):
        self.status.set_text(message)
        self.status.get_accessible().set_name(message)
        self.status.grab_focus()

    def confirm(self, mode):
        warning = ("Stop the family classroom briefly and write a fresh backup to both drives?"
                   if mode == "backup" else
                   "Restore on this isolated computer? Confirm the old server is off and the hard drive "
                   "is encrypted. The classroom stays stopped until you reopen it.")
        if mode == "restore" and self.earlier.get_active():
            warning += " You have allowed an earlier desktop backup. Keep the original installer and both drives."
        dialog = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION,
                                   buttons=Gtk.ButtonsType.CANCEL, text=warning)
        dialog.add_button("Back up" if mode == "backup" else "Restore", Gtk.ResponseType.OK)
        dialog.set_default_response(Gtk.ResponseType.CANCEL)
        answer = dialog.run()
        dialog.destroy()
        return answer == Gtk.ResponseType.OK

    def run(self, mode):
        if self.busy or (mode == "restore" and self.guard_restore()):
            return
        first = self.first.get_filename()
        second = self.second.get_filename() if mode != "update" else None
        if not first or (mode != "update" and not second):
            return self.report("Choose each required folder or enter its full path.")
        phrase = self.phrase.get_text() if mode == "backup" else ""
        if mode == "backup" and (len(phrase.strip()) < 16 or phrase != self.again.get_text()):
            return self.report("Enter the same phrase twice. Use at least 16 characters.")
        if mode in ("backup", "restore") and not self.confirm(mode):
            if mode == "backup":
                self.phrase.set_text("")
                self.again.set_text("")
            self.earlier.set_active(False)
            return self.report("Cancelled. Nothing changed.")
        if self.mode == "backup":
            self.phrase.set_text("")
            self.again.set_text("")
        budget = self.size.get_value_as_int() if mode != "update" else None
        allow_earlier = mode in ("verify", "restore") and self.earlier.get_active()
        if mode != "update":
            self.earlier.set_active(False)
        self.busy = True
        self.form.set_sensitive(False)
        self.buttons.set_sensitive(False)
        self.report("Checking this installation. Keep this window open.")

        def job():
            try:
                outcome = actions.perform(mode, Path(first), Path(second) if second else None, budget, phrase,
                                          lambda message: GLib.idle_add(self.report, message),
                                          allow_earlier=allow_earlier)
            except actions.Notice as exc:
                outcome = str(exc)
            except Exception:
                outcome = ("Cannot compare these versions. Check both complete verified kit folders. Nothing changed."
                           if mode == "update" else FAIL)
            GLib.idle_add(self.finished, outcome)

        Thread(target=job).start()

    def finished(self, message):
        self.busy = False
        self.form.set_sensitive(True)
        self.buttons.set_sensitive(True)
        self.guard_restore()
        self.details.set_text(summary())
        self.report(message)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=list(TITLES), nargs="?", default="backup")
    window = Window(parser.parse_args().action)
    window.show_all()
    Gtk.main()
