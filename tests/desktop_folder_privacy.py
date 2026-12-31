"""Exercise the real folder picker with isolated GTK history and invented names."""
from pathlib import Path
import os
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classroom"))


def check(home):
    os.environ.update(HOME=str(home), XDG_DATA_HOME=str(home / "data"),
                      XDG_CACHE_HOME=str(home / "cache"), XDG_CONFIG_HOME=str(home / "config"),
                      GSETTINGS_BACKEND="memory")
    from recovery_ui import GLib, Gtk, Window
    GLib.set_application_name("Folder test")

    def settle():
        loop = GLib.MainLoop()
        GLib.timeout_add(500, loop.quit)
        loop.run()

    manager = Gtk.RecentManager.get_default()
    existing = home / "preserve.txt"
    existing.touch()
    assert manager.add_item(existing.as_uri())
    settle()
    history = home / "data/recently-used.xbel"
    before = history.read_bytes()
    assert existing.as_uri().encode() in before
    test_folder = home / "Private recovery folder"
    test_folder.mkdir()
    window = Window("restore")
    window.show_all()
    settle()
    field = window.first
    field.path.set_text("relative")
    assert field.get_filename() is None
    field.path.set_text("")
    outcomes = []

    def pick():
        dialog, = [d for d in Gtk.Window.list_toplevels() if isinstance(d, Gtk.Dialog) and d.is_visible()]
        widget, = [w for w in dialog.get_content_area().get_children() if isinstance(w, Gtk.FileChooserWidget)]
        outcomes.append(widget.set_current_folder(str(test_folder)))
        GLib.timeout_add(350, lambda: dialog.response(Gtk.ResponseType.OK))

    # Bound the nested dialog loop if the chooser fails to load.
    def cancel():
        for d in Gtk.Window.list_toplevels():
            if isinstance(d, Gtk.Dialog):
                d.response(Gtk.ResponseType.CANCEL)

    timer = GLib.timeout_add_seconds(5, cancel)
    GLib.timeout_add(150, pick)
    field.browse.clicked()
    if outcomes:
        GLib.source_remove(timer)
    assert outcomes == [True] and field.get_filename() == str(test_folder)
    GLib.timeout_add(150, cancel)
    field.browse.clicked()
    assert field.get_filename() == str(test_folder)
    window.destroy()
    settle()
    assert history.read_bytes() == before
    print("PASS folder selection, cancellation and preservation of desktop history")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        check(Path(folder))
