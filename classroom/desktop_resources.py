"""Opt-in, local resource preparation and import for the adult desktop."""
import hashlib
import os
from pathlib import Path
import sys
from threading import Thread

from desktop import Atk, GLib, Gtk, label
import desktop_family as family
import free_sources
import provider
from recovery_ui import FolderField

sys.path.insert(0, str(family.ROOT / "parent"))
import bundle_import


def planner():
    if family.state() not in ("running", "stopped"):
        raise ValueError("Finish setting up your family classroom before importing.")
    path = family.record_path().parent / "parent/plan.json"
    family.private_folder(path.parent)
    return path


def inspect(folder, importing):
    if not importing:
        return free_sources.inspect_source(folder), None
    preview = free_sources.inspect_bundle(folder)
    if not os.path.lexists(family.record_path()):
        return preview, None
    with family.exclusive():
        return preview, bundle_import.read(planner()).get("providers", [])


def units(item):
    pack = provider.load_public(item["text"])
    return pack.get("units", [pack])


def import_checked(folder, preview, library, selected):
    with family.exclusive():
        path = planner()
        checked = free_sources.inspect_bundle(folder)
        if checked != preview:
            raise ValueError("The bundle changed. Check the folder and review it again.")
        chosen = [unit for item in checked["items"] for unit in units(item)
                  if (item["id"], unit["id"]) in selected]
        if len(chosen) != len(selected):
            raise ValueError("Check your selection again.")
        bundle_import.import_units(path, chosen, library)
    return ("Saved in Parent planner under Provider library. Keep the bundle and its notices. "
            "You can remove the drive safely after ejecting it.")


def prepare(folder, preview, selected, destination):
    target = destination.resolve(strict=True)
    if (target != destination or not target.is_dir() or target.is_relative_to(folder.resolve())
            or target.is_relative_to(family.record_path().parent.resolve())
            or target.is_relative_to(family.ROOT.resolve())):
        raise ValueError("Choose a destination outside the source, classroom and family folders.")
    name = hashlib.sha256(",".join(sorted(selected)).encode()).hexdigest()[:8]
    output = target / f"Resources-{preview['catalogue_sha256'][:12]}-{name}"
    receipt = free_sources.build(folder, selected, output, expected=preview)
    saved = "\n".join(f"{item['title']} v{item['version']} · {item['licence']} · {item['notice']}"
                      for item in receipt["items"])
    skipped = ", ".join(receipt["excluded"]) or "None"
    return (f"Created {output.name}. Keep the whole folder together, including receipt.json.\n"
            f"Included · {saved}\nLeft out · {skipped}")


def describe(unit):
    meta = unit.get("publication", {})
    lines = [unit["rights"]]
    if meta:
        lines.append("Printing allowed" if meta["print"] else "Screen only")
        if meta["prerequisites"]:
            lines.append("Suggested first · " + ", ".join(meta["prerequisites"]))
        lines.extend(f"v{c['version']} · {c['note']}" for c in meta["changes"])
    for lesson in unit["lessons"]:
        lines.extend(("", lesson["title"], lesson["objective"], lesson["instructions"],
                      *lesson["materials"], *lesson["assessment"]))
    lines.extend(unit["tutoring"])
    return "\n".join(lines)


def choice(title):
    button = Gtk.CheckButton()
    button.add(label(title))
    button.get_accessible().set_name(title)
    return button


class Window(Gtk.Window):
    def __init__(self):
        super().__init__(title="Include free resources · Flask and Lamp")
        monitor = self.get_display().get_primary_monitor() or self.get_display().get_monitor(0)
        bounds = monitor.get_workarea()
        self.set_default_size(min(620, bounds.width - 32), min(650, max(180, bounds.height - 90)))
        self.busy = False
        self.connect("delete-event", lambda *_: self.busy)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.add(scroll)
        self.panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, border_width=16)
        scroll.add(self.panel)
        self.panel.add(label("Include free resources", title=True))
        self.panel.add(label("Optional. Close this window to skip. Use approved folders only. "
                             "Paid or mixed collections cannot be included."))
        self.mode = Gtk.ComboBoxText()
        self.mode.get_accessible().set_name("Resource task")
        self.mode.append_text("Prepare a USB folder")
        self.mode.append_text("Import into my planner")
        self.mode.set_active(0)
        self.panel.add(self.mode)
        self.instructions = label("")
        self.panel.add(self.instructions)
        self.source = FolderField(self, "Resource folder")
        self.panel.add(self.source)
        self.output = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.output.add(label("Destination · Choose a folder beside the installers or on a separate drive."))
        self.destination = FolderField(self, "Destination folder")
        self.output.add(self.destination)
        self.panel.add(self.output)
        self.check = Gtk.Button.new_with_label("Check and preview")
        self.check.connect("clicked", self.review)
        self.panel.add(self.check)
        self.status = label("")
        self.status.get_accessible().set_role(Atk.Role.STATUSBAR)
        self.status.set_can_focus(True)
        self.panel.add(self.status)
        self.contents = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9)
        self.panel.add(self.contents)
        self.summary = label("")
        self.panel.add(self.summary)
        self.agree = choice("I checked the editions and permissions.")
        self.agree.connect("toggled", self.refresh)
        self.panel.add(self.agree)
        self.confirm = Gtk.Button()
        self.confirm.connect("clicked", self.submit)
        self.panel.add(self.confirm)
        close = Gtk.Button.new_with_label("Close")
        close.connect("clicked", lambda _: self.close())
        self.panel.add(close)
        self.mode.connect("changed", self.switch)
        for field in (self.source, self.destination):
            field.path.connect("changed", self.clear)
        self.show_all()
        self.switch()

    def switch(self, *_):
        self.importing = self.mode.get_active() == 1
        self.output.set_visible(not self.importing)
        self.instructions.set_text(
            "Choose a Resources folder from a prepared kit. Close the parent planner before importing."
            if self.importing else "Choose one approved publisher repository. All files are checked offline.")
        self.confirm.set_label("Save to my planner" if self.importing else "Create resource folder")
        self.source.path.set_text("")
        self.clear()

    def clear(self, *_):
        self.preview = self.library = None
        self.choices = []
        for widget in self.contents.get_children():
            widget.destroy()
        self.status.set_text("")
        self.agree.set_active(False)
        self.agree.hide()
        self.confirm.hide()
        self.summary.hide()

    def report(self, message):
        self.status.set_text(message)
        self.status.grab_focus()

    def run_task(self, task, complete):
        if self.busy:
            return
        self.busy = True
        self.panel.set_sensitive(False)
        self.status.set_text("Checking local files. Please wait…")

        def done(result, error):
            self.busy = False
            self.panel.set_sensitive(True)
            self.clear()
            if error:
                self.report(error)
            else:
                complete(result)
            return False

        def worker():
            try:
                result = task()
            except Exception as exc:
                message = str(exc) if type(exc) is ValueError else ""
                GLib.idle_add(done, None, message or "Check the drive, free space and folder permissions, then retry.")
            else:
                GLib.idle_add(done, result, None)

        Thread(target=worker, daemon=True).start()

    def review(self, *_):
        self.clear()
        name = self.source.get_filename()
        if not name or (not self.importing and not self.destination.get_filename()):
            self.report("Choose the required folders or paste their full paths.")
            return
        importing = self.importing
        self.run_task(lambda: inspect(Path(name), importing), self.show_preview)

    def option(self, key, title, reason=""):
        button = choice(title)
        if reason:
            button.set_sensitive(False)
        else:
            self.choices.append((key, title, button))
            button.connect("toggled", self.changed)
        self.contents.add(button)
        if reason:
            self.contents.add(label(reason))

    def show_preview(self, result):
        self.preview, self.library = result
        info = self.preview
        self.report(f"{info['publisher']} · {info['repository']} · {info['revision']}\n"
                    f"Approval expires {info['expires']}. Review the terms before choosing editions.")
        if self.importing and self.library is None:
            self.contents.add(label("Preview only. Set up a family classroom before saving these packs."))
        for item in info["items"]:
            self.contents.add(Gtk.Separator())
            title = f"{item['title']} · v{item['version']}"
            if self.importing:
                self.contents.add(label(title, title=True))
            else:
                self.option(item["id"], title)
            self.contents.add(label(f"{item['publisher']} · {item['bytes']:,} bytes · {item['licence']}\n"
                                    f"{item['permissions']}\n{item['notice']}"))
            members = units(item)
            for unit in members:
                name = f"{unit['title']} · v{unit['version']}"
                if self.importing and self.library is not None:
                    try:
                        saved = bundle_import.same_edition(unit, self.library)
                    except ValueError as exc:
                        self.option(None, name, str(exc))
                    else:
                        previous = next((p for p in self.library if p["id"] == unit["id"]), None)
                        if previous and not saved:
                            name += f" · Replaces v{previous['version']} and its worksheets"
                        self.option((item["id"], unit["id"]), name, "Already saved" if saved else "")
                elif len(members) > 1:
                    self.contents.add(label(name))
                details = Gtk.Expander(label="Review lessons and rights")
                details.add(label(f"{name}\n{describe(unit)}"))
                self.contents.add(details)
        if info["excluded"]:
            self.contents.add(label("Left out of this kit · " + ", ".join(info["excluded"])))
        self.contents.show_all()
        for widget in (self.agree, self.confirm, self.summary):
            widget.set_visible(bool(self.choices))
        self.changed()

    def selected(self):
        return [key for key, _, button in self.choices if button.get_active()]

    def changed(self, *_):
        self.agree.set_active(False)
        self.refresh()

    def refresh(self, *_):
        chosen = [name for _, name, button in self.choices if button.get_active()]
        self.summary.set_text("Selected · " + ", ".join(chosen) if chosen else "Nothing selected.")
        self.agree.set_sensitive(bool(chosen))
        self.confirm.set_sensitive(bool(chosen) and self.agree.get_active())

    def submit(self, *_):
        selected = self.selected()
        if not self.preview or not selected or not self.agree.get_active():
            return
        folder = Path(self.source.get_filename())
        if self.importing:
            self.run_task(lambda: import_checked(folder, self.preview, self.library, selected), self.report)
        else:
            destination = Path(self.destination.get_filename())
            self.run_task(lambda: prepare(folder, self.preview, selected, destination), self.report)


if __name__ == "__main__":
    os.umask(0o077)
    window = Window()
    window.connect("destroy", Gtk.main_quit)
    Gtk.main()
