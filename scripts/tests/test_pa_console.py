import importlib.util
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import MagicMock, patch

SCRIPT = Path(__file__).resolve().parents[1] / "pa_console.py"
SPEC = importlib.util.spec_from_file_location("pa_console", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ConsoleHelperTests(unittest.TestCase):
    def test_completion_marker_returns_only_command_output_and_exit_code(self):
        transcript = (
            "old console output\n__PA_START_unique__\nhello\n"
            "__PA_DONE_unique__ exit=7\n"
        )
        self.assertEqual(
            MODULE.parse_completion(transcript, "__PA_START_unique__", "__PA_DONE_unique__"),
            ("hello\n", 7),
        )

    def test_incomplete_or_unmatched_markers_do_not_report_completion(self):
        self.assertIsNone(MODULE.parse_completion("still running", "__START__", "__DONE__"))
        self.assertIsNone(MODULE.parse_completion(
            "__START__\noutput\n__DONE__ exit=no", "__START__", "__DONE__"
        ))

    def test_completion_without_visible_start_marker_reports_truncated_output(self):
        self.assertEqual(
            MODULE.parse_completion("recent output\n__DONE__ exit=4", "__START__", "__DONE__"),
            (None, 4),
        )

    def test_run_reports_completion_when_start_marker_scrolled_out(self):
        token = "test-token"
        start_marker, end_marker, _ = MODULE.build_command_input("true", "unique")
        responses = [
            (200, {"output": ""}),
            (200, {}),
            (200, {"output": f"recent output\n{end_marker} exit=4"}),
        ]
        output = StringIO()
        with (
            patch.object(MODULE, "api_request", side_effect=responses),
            patch.object(MODULE.uuid, "uuid4", return_value=SimpleNamespace(hex="unique")),
            patch.object(MODULE.time, "sleep"),
            redirect_stdout(output),
        ):
            result = MODULE.run_command(token, "user", MODULE.DEFAULT_HOST, "123",
                                        "true", 10, False)

        self.assertEqual(result, 4)
        self.assertEqual(output.getvalue(), "(output truncated)\nexit code: 4\n")

    def test_shell_input_does_not_echo_literal_markers(self):
        start, end, command = MODULE.build_command_input("printf hello", "unique")
        self.assertNotIn(start, command)
        self.assertNotIn(end, command)
        self.assertIn("printf hello;", command)
        self.assertTrue(command.endswith("\n"))

    def test_token_is_redacted_from_error_and_console_text(self):
        token = "sensitive-test-token"
        self.assertEqual(
            MODULE.redact(f"failed with {token}", token),
            "failed with [REDACTED]",
        )

    def test_windows_setting_falls_back_to_hkcu_environment(self):
        key = MagicMock()
        key.__enter__.return_value = key
        winreg = SimpleNamespace(
            HKEY_CURRENT_USER=object(),
            OpenKey=MagicMock(return_value=key),
            QueryValueEx=MagicMock(return_value=("registry-value", 1)),
        )
        with patch.dict(sys.modules, {"winreg": winreg}):
            self.assertEqual(MODULE.read_setting("PA_USERNAME", {}, platform="nt"), "registry-value")

    def test_process_setting_takes_precedence_over_registry(self):
        self.assertEqual(
            MODULE.read_setting("PA_USERNAME", {"PA_USERNAME": "process-value"}, platform="nt"),
            "process-value",
        )

    def test_blank_host_uses_default_and_unknown_hosts_are_rejected(self):
        settings = {"PA_API_TOKEN": "test-token", "PA_USERNAME": "test-user"}
        with patch.object(MODULE, "read_setting", side_effect=settings.__getitem__):
            with patch.dict(os.environ, {"PA_HOST": ""}):
                self.assertEqual(
                    MODULE.load_settings(),
                    ("test-token", "test-user", MODULE.DEFAULT_HOST),
                )
            with patch.dict(os.environ, {"PA_HOST": "example.com"}):
                with self.assertRaises(MODULE.APIError):
                    MODULE.load_settings()

    def test_rolling_console_snapshots_remove_overlapping_output(self):
        self.assertEqual(MODULE.snapshot_delta("old output", "output plus new"), " plus new")

    def test_destructive_command_patterns_require_explicit_approval(self):
        for command in (
            "rm -rf ~/folder",
            "rm -fr ~/folder",
            "rm -r -f ~/folder",
            "rm -f -r ~/folder",
            "echo x > .env",
            "cp backup db.sqlite3",
            "echo x > db.sqlite3",
            "python manage.py flush",
            "git reset --hard",
            "git clean -f",
            "git clean -fd",
            "find ~/folder -delete",
        ):
            self.assertTrue(MODULE.command_is_guarded(command), command)
        self.assertFalse(MODULE.command_is_guarded("git status --short"))

    def test_api_request_rejects_redirects_without_following_them(self):
        opener = MagicMock()
        opener.open.side_effect = urllib.error.HTTPError(
            "https://www.pythonanywhere.com/api/", 302, "Found",
            {"Location": "https://attacker.example/collect"}, None,
        )
        with patch.object(MODULE.urllib.request, "build_opener", return_value=opener) as factory:
            with self.assertRaisesRegex(MODULE.APIError, "HTTP 302"):
                MODULE.api_request("test-token", "test-user", "www.pythonanywhere.com", "consoles/")

        redirect_handler = factory.call_args.args[0]
        self.assertIsInstance(redirect_handler, MODULE.NoRedirectHandler)
        opener.open.assert_called_once()
        redirected_request = urllib.request.Request("https://www.pythonanywhere.com/api/")
        with self.assertRaises(urllib.error.HTTPError):
            redirect_handler.redirect_request(
                redirected_request, None, 302, "Found",
                {"Location": "https://attacker.example/collect"},
                "https://attacker.example/collect",
            )


if __name__ == "__main__":
    unittest.main()
