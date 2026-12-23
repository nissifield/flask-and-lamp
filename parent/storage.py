"""Atomic owner-only state shared by the planner and schedule worker."""
import json
import os
from pathlib import Path
import tempfile


DATA = Path.home() / ".local/share/flask-and-lamp/parent"


def save(path, data):
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w") as out:
            json.dump(data, out)
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)
