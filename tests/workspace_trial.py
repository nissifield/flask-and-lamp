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
                self.assertIn("Wait for the terminal to confirm both writers before typing", output.getvalue())
                self.assertIn("connection loss ends both test windows", output.getvalue())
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

    def test_both_editor_connections_required(self):
        pages = [MagicMock(), MagicMock()]
        watches = [trial.EditorConnection(page, trial.lab.Session.office) for page in pages]
        other = MagicMock(url="wss://office.test:194430/private")
        for page in pages:
            event, handler = page.on.call_args.args
            self.assertEqual(event, "websocket")
            handler(other)
        other.on.assert_not_called()
        watches[0].observe(MagicMock(url="wss://office.test:19443/session"))
        with redirect_stdout(StringIO()) as output:
            self.assertFalse(trial.wait_for_finish(pages, watches))
        self.assertNotIn("are connected", output.getvalue())

    def test_loss_from_either_writer_ends_trial_even_after_reconnect(self):
        for writer in (0, 1):
            for signal in ("close", "socketerror"):
                with self.subTest(writer=writer, signal=signal):
                    pages = [MagicMock(), MagicMock()]
                    watches = [trial.EditorConnection(page, trial.lab.Session.office) for page in pages]
                    for page in pages:
                        page.is_closed.return_value = False
                        channel = MagicMock(url="wss://office.test:19443/private-marker")
                        page.on.call_args.args[1](channel)
                        if page is pages[writer]:
                            handlers = dict(call.args for call in channel.on.call_args_list)
                    self.assertEqual(set(handlers), {"close", "socketerror"})

                    def disconnect(_):
                        handlers[signal]("private-marker")
                        watches[writer].observe(MagicMock(url="wss://office.test:19443/reconnected"))

                    pages[0].wait_for_timeout.side_effect = disconnect
                    with patch.object(trial.select, "select", side_effect=[([], [], [])]), \
                         redirect_stdout(StringIO()) as output:
                        self.assertFalse(trial.wait_for_finish(pages, watches))
                    self.assertTrue(watches[writer].lost)
                    self.assertFalse(watches[1 - writer].lost)
                    self.assertNotIn("private-marker", output.getvalue())

    def test_loss_ends_with_warning_after_lab_cleanup(self):
        browser = MagicMock()
        with patch.dict(sys.modules, {"runtime.browser": browser}), \
             patch.object(sys, "argv", ["try_office", "--try", "docx"]), \
             patch.object(trial, "check", return_value=[]), patch.object(trial, "ports_available", return_value=True), \
             patch.object(trial, "open_pair", return_value=False), patch.object(trial.signal, "signal"), \
             patch.object(trial.lab, "running") as lab, patch.object(sys.stdin, "isatty", return_value=True), \
             patch("builtins.input", return_value="TRY"), redirect_stdout(StringIO()) as output:
            self.assertEqual(trial.main(), 1)
        lab.return_value.__exit__.assert_called_once()
        self.assertIn("Trial stopped", output.getvalue())
        self.assertIn("Edits may be incomplete", output.getvalue())
        self.assertNotIn("Trial ended.", output.getvalue())

    def test_loss_while_waiting_for_writers_stops_before_inviting_them_to_type(self):
        for writer in (0, 1):
            with self.subTest(writer=writer):
                session, browser = MagicMock(), MagicMock()
                session.office = trial.lab.Session.office
                session.dav.return_value = (404, b"")
                pages = [MagicMock(), MagicMock()]
                browser.reader.side_effect = pages
                sockets = []

                def open_editor(_session, page, _adult, _name):
                    channel = MagicMock(url="wss://office.test:19443/session")
                    page.on.call_args.args[1](channel)
                    sockets.append(dict(call.args for call in channel.on.call_args_list))

                browser.editor.side_effect = open_editor
                for page in pages:
                    page.is_closed.return_value = False
                    users = page.frame_locator().locator().filter().first
                    users.is_visible.return_value = False
                    users.wait_for.side_effect = AssertionError("Blocking wait masks an interruption")
                pages[0].wait_for_timeout.side_effect = lambda _: sockets[writer]["close"]()
                with patch.dict(sys.modules, {"runtime.browser": browser}), \
                     patch.object(trial, "wait_for_finish") as wait, redirect_stdout(StringIO()) as output:
                    self.assertFalse(trial.open_pair(session, object(), "docx"))
                wait.assert_not_called()
                self.assertNotIn("are connected", output.getvalue())
                pages[0].wait_for_timeout.assert_called_once()
                for page in pages:
                    page.context.close.assert_called_once()
                session.revoke.assert_called_once_with(session.share.return_value)

    def test_both_writers_must_be_visible_together_before_timeout(self):
        pages = [MagicMock(), MagicMock()]
        watches = [MagicMock(opened=True, lost=False) for _ in pages]
        for page in pages:
            page.is_closed.return_value = False
        pages[0].frame_locator().locator().filter().first.is_visible.side_effect = [True, False]
        pages[1].frame_locator().locator().filter().first.is_visible.side_effect = [False, True]
        with patch.object(trial.time, "monotonic", side_effect=[0, 1, 2, 60]):
            self.assertFalse(trial.writers_ready(pages, watches))
        self.assertEqual(pages[0].wait_for_timeout.call_count, 2)

    def test_normal_end_and_loss_at_time_limit(self):
        for reason in ("enter", "window", "time", "loss", "loss-and-close", "closed-before-start"):
            with self.subTest(reason=reason):
                pages = [MagicMock(), MagicMock()]
                watches = [MagicMock(opened=True, lost=False) for page in pages]
                pages[0].is_closed.return_value = False
                pages[1].is_closed.return_value = reason == "closed-before-start"

                def on_events(_):
                    watches[1].lost = reason.startswith("loss")
                    pages[1].is_closed.return_value = reason in ("window", "loss-and-close")

                pages[0].wait_for_timeout.side_effect = on_events
                with patch.object(trial, "time") as clock, patch.object(trial, "select") as terminal, \
                     patch.object(sys, "stdin", StringIO("\n")), redirect_stdout(StringIO()):
                    clock.monotonic.side_effect = (1, 2, 901)
                    terminal.select.return_value = ([1] if reason == "enter" else [], [], [])
                    self.assertIs(trial.wait_for_finish(pages, watches), reason in ("enter", "window", "time"))

    def test_permissions_and_teardown(self):
        for fmt in ("docx", "xlsx", "pptx"):
            for failure in ("none", "shared-before", "wrong-guest", "window", "revoke", "disconnected", "cleanup"):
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
                        if failure == "cleanup":
                            page2.context.close.side_effect = RuntimeError("Browser unavailable")
                        if failure in ("none", "disconnected"):
                            wait.return_value = failure == "none"
                            self.assertIs(trial.open_pair(session, object(), fmt), failure == "none")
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
                        wait.assert_called_once()
                        self.assertEqual(wait.call_args.args[0], [page1, page2])
                        self.assertEqual(len(wait.call_args.args[1]), 2)
                    for page in (page1, page2):
                        page.context.close.assert_called_once()
                    session.revoke.assert_called_once_with(38)
                    self.assertEqual(session.dav.call_args.args, ("GET", name, "garden"))


if __name__ == "__main__":
    unittest.main()
