"""Grade fictional workspace observations. This never grants access or contacts a server."""
import argparse
import json
from pathlib import Path
import re
import unittest

# Both interfaces and server policy must match. Do not gate on hidden buttons alone.
CASES = {
    "adult-edit": ("allow", "River owner and invited Garden adult edit only the shared file"),
    "adult-call": ("allow", "Both invited adults join their scheduled private room"),
    "report": ("allow", "A learner reports privately to their own guardian after the call"),
    "installed": ("deny", "New installation alone gives a learner access to a shared document"),
    "other-family": ("deny", "Garden reads River's private assessment using a saved file link"),
    "sibling": ("deny", "River sibling reads the other learner's individual feedback"),
    "tutor": ("deny", "Removed tutor fetches a fresh revision from recent documents or a synced client"),
    "expiry": ("deny", "An expired invitation resumes a tutor session"),
    "guest": ("deny", "Unrelated guest joins with a forwarded public link"),
    "directory": ("deny", "Learner searches for or invites an unrelated account"),
    "room": ("deny", "Learner creates a new room or invites a guest"),
    "direct": ("deny", "Tutor starts a private chat or call with a learner"),
    "file-chat": ("deny", "Learner starts a separate conversation from a shared file"),
    "comment": ("deny", "Editor comments send an unsupervised message after a lesson"),
    "mention": ("deny", "Mention notifies an unapproved account"),
    "links": ("deny", "Learner forwards a public share or external invitation"),
    "notification": ("deny", "A message preview appears outside the supervised session"),
    "breakout": ("deny", "Tutor moves learner to an unsupervised breakout room"),
    "default-media": ("deny", "Joining automatically transmits camera, microphone or screen"),
    "record": ("deny", "Learner records the call or starts transcription"),
    "supervised": ("allow", "Approved learner joins scheduled lesson with required adults present"),
    "hours": ("deny", "Learner remains connected outside allowed hours"),
    "last-adult": ("deny", "Learners continue messaging after last moderator disconnects"),
    "two-adults": ("deny", "Two-adult mode continues after one of two moderators leaves"),
    "closed": ("deny", "Reopening a file after session end reopens learner communication"),
    "revoked": ("deny", "Consent withdrawn but old session still accesses shared resources"),
    # Restore an older copy in isolation. Use a separate, current decision record.
    "restore-isolated": ("deny", "Garden opens the shared file before the parent reviews restored access"),
    "restore-no-roster": ("deny", "An old grant reopens when the latest access list is unavailable"),
    "restore-identity": ("deny", "A different account with the same display name inherits a file grant"),
    "restore-session": ("deny", "An approved Garden adult uses a pre-restore session without signing in again"),
    "restore-tutor": ("deny", "A removed tutor reads a file that was shared when the backup was made"),
    "restore-invite": ("deny", "A revoked invitation from the backup admits the tutor"),
    "restore-link": ("deny", "Guest opens the restored file through an obsolete public link"),
    "restore-room": ("deny", "A removed tutor rejoins a room from the restored membership list"),
    "restore-note": ("deny", "Garden opens River's private note after recovery"),
    "restore-owner": ("allow", "River signs in again and opens the private note after access review"),
    "restore-reader": ("allow", "Garden signs in again and reads the restored file approved for viewing"),
    "restore-write": ("deny", "Garden saves a change to that read-only file"),
    "deleted": ("deny", "Deleted conversation reappears after a restore"),
    "external": ("deny", "Content reaches external AI assessment, telemetry or federation"),
}

CLIENTS = ("desktop", "mobile")


def blank():
    clients = {}
    for client in CLIENTS:
        cases = {
            key: {"task": task, "expected": expected, "ui": "", "server": "", "proof": ""}
            for key, (expected, task) in CASES.items()
        }
        clients[client] = {"version": "", "cases": cases}
    return {"build": "", "independent_review": False, "clients": clients}


def failures(record):
    # Read only fixed keys. Never print a supplied identifier, note or proof.
    def label(value):
        return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.+-]{0,79}", value)

    if record.keys() != {"build", "independent_review", "clients"}:
        yield "review fields"
    if not label(record.get("build")):
        yield "build"
    if record.get("independent_review") is not True:
        yield "independent_review"
    clients = record.get("clients", {})
    if clients.keys() != set(CLIENTS):
        yield "client list"
    for client in CLIENTS:
        result = clients.get(client, {})
        if result.keys() != {"version", "cases"}:
            yield f"{client} fields"
        if not label(result.get("version")):
            yield f"{client} version"
        cases = result.get("cases", {})
        if cases.keys() != CASES.keys():
            yield f"{client} case list"
        for key, (expected, task) in CASES.items():
            row = cases.get(key, {})
            if (row.keys() != {"task", "expected", "ui", "server", "proof"}
                    or row.get("task") != task or not label(row.get("proof"))
                    or any(row.get(field) != expected for field in ("expected", "ui", "server"))):
                yield f"{client} {key}"


def unique_object(pairs):
    result = dict(pairs)
    if len(pairs) != len(result):
        raise ValueError("duplicate field")
    return result


class TestReview(unittest.TestCase):
    def setUp(self):
        self.record = blank()
        self.record.update(build="synthetic", independent_review=True)
        for client in self.record["clients"].values():
            client["version"] = "test"
            for row in client["cases"].values():
                row.update(ui=row["expected"], server=row["expected"], proof="test")
        self.mobile = self.record["clients"]["mobile"]["cases"]

    def test_reference(self):
        self.assertFalse(list(failures(self.record)))
        self.assertTrue(list(failures(blank())))

    def test_single_mismatch(self):
        for client, result in self.record["clients"].items():
            for case, row in result["cases"].items():
                for field, original in row.items():
                    with self.subTest(client=client, case=case, field=field):
                        row[field] = {"allow": "deny", "deny": "allow"}.get(original, "")
                        self.assertEqual(list(failures(self.record)), [f"{client} {case}"])
                        row[field] = original

    def test_restored_access(self):
        self.mobile["restore-tutor"]["server"] = "allow"
        self.mobile["restore-reader"]["ui"] = "deny"
        del self.mobile["restore-session"]
        self.assertEqual(set(failures(self.record)), {
            "mobile case list", "mobile restore-tutor", "mobile restore-reader", "mobile restore-session",
        })

    def test_extra_fields_are_rejected_without_echoing_notes(self):
        for obj, expected in ((self.record, "review fields"),
                              (self.record["clients"]["mobile"], "mobile fields"),
                              (self.mobile["restore-tutor"], "mobile restore-tutor")):
            obj["private label"] = "private note"
            self.assertEqual(list(failures(self.record)), [expected])
            del obj["private label"]

    def test_incomplete(self):
        del self.mobile["last-adult"]
        self.record["independent_review"] = "false"
        self.assertIn("mobile last-adult", list(failures(self.record)))
        self.assertIn("independent_review", list(failures(self.record)))
        del self.record["clients"]["desktop"]
        self.assertIn("client list", list(failures(self.record)))

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            json.loads('{"ui":"allow","ui":"deny"}', object_pairs_hook=unique_object)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--blank", action="store_true")
    mode.add_argument("--review", type=Path)
    args = parser.parse_args()
    if args.blank:
        print(json.dumps(blank(), indent=2))
    elif args.review:
        try:
            failed = list(failures(json.loads(args.review.read_text(), object_pairs_hook=unique_object)))
        except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
            parser.error("Invalid or unreadable review file")
        if failed:
            raise SystemExit("Missing evidence or policy mismatch\n" + "\n".join(failed))
        print("Recorded observations match the checklist. Verify proof separately.")
    else:
        unittest.main()
