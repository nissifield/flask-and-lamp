"""Check the freshly installed demo restored into the disposable CI project."""
from pathlib import Path
import secrets
import sys

# Read the disposable database without starting Kolibri management commands.
# Return only a per-run comparison value, never the stored identifiers.
IDENTITY = """
from hashlib import sha256
from pathlib import Path
import sqlite3, sys
with sqlite3.connect('file:/kolibri/db.sqlite3?mode=ro', uri=True) as db:
    rows = db.execute('SELECT id, current FROM morango_instanceidmodel').fetchall()
assert len(rows) == 1 and rows[0][1] == 1, 'Expected one current instance in a fresh classroom'
node = Path('/kolibri/.node_id').read_bytes()
print(sha256(sys.argv[1].encode() + node + rows[0][0].encode()).hexdigest())
"""

CHECKS = """
from kolibri.core.auth.models import FacilityUser
from kolibri.core.content.models import ContentNode
from kolibri.core.exams.models import Exam
from kolibri.core.lessons.models import Lesson
assert FacilityUser.objects.count() == 3
assert ContentNode.objects.filter(available=True).exclude(kind="topic").count() == 7
assert Exam.objects.get(active=True).question_count == 6
assert Lesson.objects.filter(is_active=True).count() == 4
print("Restored demo checks passed")
"""


def check():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "classroom"))
    from install import MANAGE, compose

    project = ("-p", "lamp-rehearsal", "exec", "-T", "kolibri")
    probe = (*project, "python", "-IB", "-c", IDENTITY, secrets.token_hex(16))
    before = compose(*probe)
    assert len(before) == 64
    result = compose(*project, *MANAGE, "shell", stdin=CHECKS)
    assert "Restored demo checks passed" in result.splitlines()
    assert compose(*probe) == before, "The content check changed the classroom identity"
    print("Restored accounts, content, quiz, lessons and classroom identity checked")


if __name__ == "__main__":
    check()
