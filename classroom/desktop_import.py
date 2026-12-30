"""Record the irreversible part of desktop recovery under the family lock."""
import os

import backup
import desktop_family as family


def begin():
    # An empty, private marker is sufficient. No account, key or path is stored.
    marker = family.restore_path()
    with marker.open("xb") as stream:
        os.fchmod(stream.fileno(), 0o600)
        os.fsync(stream.fileno())
    backup.sync_directory(marker.parent)


def complete():
    marker = family.restore_path()
    marker.unlink()
    backup.sync_directory(marker.parent)
