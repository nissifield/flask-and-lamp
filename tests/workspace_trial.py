"""Exercise the local trial entry point without Podman, Playwright or a network."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "workspace"))
import try_office as trial


class Check(unittest.TestCase):
    def run_trial(self, args, problems=(), terminal=True):
        output = StringIO()
        with patch.object(sys, "argv", ["try_office", *args]), patch.object(trial, "check", return_value=problems), \
             patch.object(trial.lab, "running") as started, patch.object(sys.stdin, "isatty", return_value=terminal), \
             patch("builtins.input", return_value="") as answer, redirect_stdout(output):
            result = trial.main()
        started.assert_not_called()
        return result, output.getvalue(), answer.called

    def test_read_only_default(self):
        for args in ([], ["--check"]):
            result, text, asked = self.run_trial(args)
            self.assertEqual(result, 0)
            self.assertFalse(asked)
            self.assertIn("Nothing started", text)

    def test_unavailable(self):
        code, text, asked = self.run_trial(["--try", "docx"], ["Missing editor"])
        self.assertEqual(code, 1)
        self.assertFalse(asked)
        self.assertIn("still use the planner", text)
        self.assertIn("Missing editor", text)

    def test_cancel(self):
        for fmt in ("docx", "xlsx", "pptx"):
            for terminal in (False, True):
                code, text, asked = self.run_trial(["--try", fmt], terminal=terminal)
                self.assertEqual(code, 0)
                self.assertIn("Cancelled", text)
                self.assertEqual(asked, terminal)

    def test_loss_warning_precedes_confirmation_for_each_editor(self):
        for fmt in ("docx", "xlsx", "pptx"):
            output = StringIO()

            def cancel(prompt):
                self.assertIn("Type TRY", prompt)
                self.assertIn("If a window disconnects, stop the trial", output.getvalue())
                self.assertIn("“All changes saved” even if edits are missing", output.getvalue())
                self.assertIn("separate copy in your desktop app", output.getvalue())
                return ""

            with patch.object(sys, "argv", ["try_office", "--try", fmt]), \
                 patch.object(trial, "check", return_value=[]), patch.object(trial.lab, "running") as start, \
                 patch.object(sys.stdin, "isatty", return_value=True), redirect_stdout(output), \
                 patch("builtins.input", side_effect=cancel) as prompt:
                self.assertEqual(trial.main(), 0)
            prompt.assert_called_once()
            start.assert_not_called()

    def test_port_conflict_does_not_start_services(self):
        with patch.object(sys, "argv", ["try_office", "--try", "docx"]), patch.object(trial, "check", return_value=[]), \
             patch.object(sys.stdin, "isatty", return_value=True), patch("builtins.input", return_value="TRY"), \
             patch.object(trial.socket, "socket", side_effect=OSError()), patch.object(trial.lab, "running") as start, \
             redirect_stdout(StringIO()) as output:
            self.assertEqual(trial.main(), 1)
        self.assertIn("trial port is unavailable", output.getvalue())
        start.assert_not_called()

    def test_permissions_and_teardown(self):
        for fmt in ("docx", "xlsx", "pptx"):
            for failure in ("none", "shared-before", "wrong-guest", "window", "revoke"):
                with self.subTest(fmt=fmt, failure=failure):
                    session, browser = MagicMock(), MagicMock()
                    session.share.return_value = 38
                    status = [404, 404, 404, 404]
                    if failure in ("shared-before", "wrong-guest", "revoke"):
                        status[{"shared-before": 0, "wrong-guest": 2, "revoke": 3}[failure]] = 200
                    session.dav.side_effect = [(code, b"") for code in status]
                    page1, page2 = MagicMock(), MagicMock()
                    page1.is_closed.return_value = page2.is_closed.return_value = False
                    browser.reader.side_effect = [page1, page2]
                    with patch.dict(sys.modules, {"runtime.browser": browser}), patch.object(trial, "wait_for_finish") as wait:
                        if failure == "window":
                            wait.side_effect = RuntimeError("Screen unavailable")
                        if failure == "none":
                            trial.open_pair(session, object(), fmt)
                        else:
                            with self.assertRaises(RuntimeError):
                                trial.open_pair(session, object(), fmt)
                    name, payload = session.upload.call_args.args
                    self.assertEqual(name, "blank." + fmt)
                    self.assertEqual(payload, trial.DOWNLOADS["/office/" + name][2]())
                    if failure == "shared-before":
                        session.share.assert_not_called()
                        browser.reader.assert_not_called()
                        continue
                    if failure == "wrong-guest":
                        wait.assert_not_called()
                    else:
                        wait.assert_called_once_with([page1, page2])
                    for page in (page1, page2):
                        page.context.close.assert_called_once()
                    session.revoke.assert_called_once_with(38)
                    self.assertEqual(session.dav.call_args.args, ("GET", name, "garden"))


if __name__ == "__main__":
    unittest.main()
