"""Run approved commands through PythonAnywhere's console API; the free plan has no SSH."""
# see docs/CONCEPTS.md#pythonanywhere-console-api

import argparse
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid


API_HOSTS = {"www.pythonanywhere.com", "eu.pythonanywhere.com"}
DEFAULT_HOST = "www.pythonanywhere.com"
READ_INTERVAL = 1.6
MAX_OUTPUT_CHARS = 500
REQUEST_TIMEOUT = 20
DESTRUCTIVE_PATTERNS = (
    re.compile(r"\brm\s+-(?:[^\s]*r[^\s]*f|[^\s]*f[^\s]*r)\b", re.IGNORECASE),
    re.compile(r"\brm\s+-r\s+-f\b|\brm\s+-f\s+-r\b", re.IGNORECASE),
    re.compile(r"\bmanage\.py\s+flush\b", re.IGNORECASE),
    re.compile(r"\bgit\s+reset\b[^;\n]*\s--hard(?:\s|$)", re.IGNORECASE),
    re.compile(r"\bgit\s+clean\b[^;\n]*\s-[^\s]*f[^\s]*(?:\s|$)", re.IGNORECASE),
    re.compile(r"\bfind\b[^;\n]*\s-delete(?:\s|$)", re.IGNORECASE),
    re.compile(r"(?:\b(?:cp|install|mv|rm|sqlite3|truncate)\b[^;\n]*\bdb\.sqlite3\b"
               r"|\bdb\.sqlite3\b[^;\n]*(?:>{1,2}|\btee\b)"
               r"|>{1,2}\s*[^;\n]*\bdb\.sqlite3\b)", re.IGNORECASE),
    re.compile(r">{1,2}\s*\.env\b", re.IGNORECASE),
)


class APIError(RuntimeError):
    """A safe, user-facing PythonAnywhere API error."""


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(
            req.full_url, code, "HTTP redirects are disabled", headers, fp
        )


def redact(text, token):
    """Remove the API token if it appears in text from an error or console."""
    return text.replace(token, "[REDACTED]") if token else text


def read_setting(name, environ=None, platform=None):
    """Read process settings first, then Windows user settings without displaying them."""
    environ = os.environ if environ is None else environ
    value = environ.get(name)
    if value and value.strip():
        return value.strip()
    if (platform or os.name) != "nt":
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            value, _ = winreg.QueryValueEx(key, name)
    except (ImportError, OSError):
        return None
    return value.strip() if isinstance(value, str) and value.strip() else None


def load_settings():
    token = read_setting("PA_API_TOKEN")
    username = read_setting("PA_USERNAME")
    if not token:
        raise APIError("Required setting missing: PA_API_TOKEN")
    if not username:
        raise APIError("Required setting missing: PA_USERNAME")
    host = os.environ.get("PA_HOST", "").strip().lower() or DEFAULT_HOST
    host = host.removeprefix("https://").rstrip("/")
    if host not in API_HOSTS:
        raise APIError("PA_HOST must be www.pythonanywhere.com or eu.pythonanywhere.com")
    return token, username, host


def api_request(token, username, host, endpoint, method="GET", body=None):
    user_path = urllib.parse.quote(username, safe="")
    url = f"https://{host}/api/v0/user/{user_path}/{endpoint.lstrip('/')}"
    headers = {"Authorization": f"Token {token}", "Accept": "application/json"}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        opener = urllib.request.build_opener(NoRedirectHandler())
        with opener.open(request, timeout=REQUEST_TIMEOUT) as response:
            status = response.status
            raw = response.read()
    except urllib.error.HTTPError as error:
        raise APIError(f"PythonAnywhere API returned HTTP {error.code}") from None
    except (urllib.error.URLError, OSError) as error:
        raise APIError(redact(str(error), token)) from None
    if not 200 <= status < 300:
        raise APIError(f"PythonAnywhere API returned HTTP {status}")
    try:
        payload = json.loads(raw.decode("utf-8")) if raw else None
    except (UnicodeDecodeError, ValueError):
        raise APIError("PythonAnywhere API returned invalid JSON") from None
    return status, payload


def console_rows(payload):
    if isinstance(payload, dict):
        payload = payload.get("consoles", payload.get("results"))
    if not isinstance(payload, list):
        raise APIError("PythonAnywhere returned an unexpected console list")
    return [row for row in payload if isinstance(row, dict)]


def output_text(payload):
    if isinstance(payload, dict):
        payload = payload.get("output")
    if not isinstance(payload, str):
        raise APIError("PythonAnywhere returned an unexpected console output")
    return payload[-MAX_OUTPUT_CHARS:]


def snapshot_delta(previous, current):
    """Return newly visible text, accounting for overlap in rolling output snapshots."""
    if current.startswith(previous):
        return current[len(previous):]
    for overlap in range(min(len(previous), len(current)), 0, -1):
        if previous.endswith(current[:overlap]):
            return current[overlap:]
    return current


def parse_completion(transcript, start_marker, end_marker):
    """Return command output and exit status once the unique completion marker is visible."""
    start = transcript.find(start_marker)
    match = re.search(re.escape(end_marker) + r"[ \t]+exit=(-?\d+)", transcript)
    if match is None:
        return None
    if start < 0:
        return None, int(match.group(1))
    if match.start() < start:
        return None
    output = transcript[start + len(start_marker):match.start()].lstrip("\r\n")
    return output, int(match.group(1))


def partial_command_output(transcript, start_marker):
    start = transcript.find(start_marker)
    return transcript[start + len(start_marker):] if start >= 0 else ""


def shell_printf_format(value):
    """Encode marker characters so an echoed shell command cannot mimic its output."""
    return "".join(f"\\{ord(character):03o}" for character in value)


def build_command_input(command, marker_id):
    start_marker = f"__PA_START_{marker_id}__"
    end_marker = f"__PA_DONE_{marker_id}__"
    wrapped = (
        f"printf '\\n{shell_printf_format(start_marker)}\\n'; {command}; "
        f"__pa_console_status=$?; "
        f"printf '\\n{shell_printf_format(end_marker)} exit=%s\\n' \"$__pa_console_status\""
    ) + "\n"
    return start_marker, end_marker, wrapped


def command_is_guarded(command):
    return any(pattern.search(command) for pattern in DESTRUCTIVE_PATTERNS)


def console_output_endpoint(console_id):
    if not console_id.isdigit():
        raise APIError("Console ID must contain only digits")
    return f"consoles/{console_id}/get_latest_output/"


def list_consoles(token, username, host):
    status, payload = api_request(token, username, host, "consoles/")
    print(f"HTTP status: {status}")
    for console in console_rows(payload):
        row = {key: console.get(key) for key in ("id", "executable", "name")}
        row = {
            key: redact(value, token) if isinstance(value, str) else value
            for key, value in row.items()
        }
        print(redact(json.dumps(row, ensure_ascii=True), token))
    return 0


def show_output(token, username, host, console_id):
    endpoint = console_output_endpoint(console_id)
    _, payload = api_request(token, username, host, endpoint)
    print(redact(output_text(payload), token), end="")
    return 0


def run_command(token, username, host, console_id, command, timeout, approval):
    if command_is_guarded(command) and not approval:
        raise APIError("Command matches a destructive-pattern guard; pass --i-have-approval only after review")
    endpoint = console_output_endpoint(console_id)
    _, baseline_payload = api_request(token, username, host, endpoint)
    baseline = output_text(baseline_payload)

    start_marker, end_marker, wrapped = build_command_input(command, uuid.uuid4().hex)
    api_request(
        token, username, host, f"consoles/{console_id}/send_input/",
        method="POST", body={"input": wrapped},
    )

    transcript = baseline
    previous = baseline
    deadline = time.monotonic() + timeout
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        time.sleep(min(READ_INTERVAL, remaining))
        _, payload = api_request(token, username, host, endpoint)
        current = output_text(payload)
        transcript += snapshot_delta(previous, current)
        previous = current
        completed = parse_completion(transcript, start_marker, end_marker)
        if completed is not None:
            command_output, exit_code = completed
            if command_output is None:
                print("(output truncated)")
            else:
                print(redact(command_output, token), end="")
                if command_output and not command_output.endswith("\n"):
                    print()
            print(f"exit code: {exit_code}")
            return exit_code

    partial = redact(partial_command_output(transcript, start_marker), token)
    print(partial, end="")
    if partial and not partial.endswith("\n"):
        print()
    print("exit code: unavailable (timed out)")
    return 1


def build_parser():
    parser = argparse.ArgumentParser(description="Use PythonAnywhere's console API")
    subparsers = parser.add_subparsers(dest="action", required=True)
    subparsers.add_parser("list", help="list consoles (id, executable, and name)")

    run_parser = subparsers.add_parser("run", help="run a command in an existing console")
    run_parser.add_argument("--console", required=True)
    run_parser.add_argument("--timeout", type=float, default=120, help="seconds to wait (default: 120)")
    run_parser.add_argument("--i-have-approval", action="store_true",
                            help="allow a command matching a destructive-pattern guard")
    run_parser.add_argument(
        "command",
        help="shell command; console output is limited to its latest ~500 characters per read",
    )

    output_parser = subparsers.add_parser("output", help="read the latest console output")
    output_parser.add_argument("--console", required=True)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    token = read_setting("PA_API_TOKEN") or ""
    try:
        token, username, host = load_settings()
        if args.action == "list":
            return list_consoles(token, username, host)
        if args.action == "output":
            return show_output(token, username, host, args.console)
        if not args.console.isdigit():
            raise APIError("Console ID must contain only digits")
        if not math.isfinite(args.timeout) or args.timeout <= 0:
            raise APIError("Timeout must be greater than zero")
        return run_command(
            token, username, host, args.console, args.command,
            args.timeout, args.i_have_approval,
        )
    except Exception as error:
        message = redact(str(error), token) or type(error).__name__
        print(f"pa_console: {message}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
