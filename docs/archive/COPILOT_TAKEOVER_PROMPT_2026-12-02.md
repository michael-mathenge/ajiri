# Prompt for GitHub Copilot (PyCharm, Agent mode)

Open Copilot Chat in PyCharm, switch to **Agent** mode, and paste everything below the line.
Approve each terminal command yourself after reading Copilot's explanation.

**Before Part 3, done by Michael on 2 December 2026. Copilot must never see the token:**
1. ✅ API token created (PythonAnywhere → Account → API token).
2. ✅ Stored as Windows user environment variables `PA_API_TOKEN` and `PA_USERNAME`.
   `PA_USERNAME` must be the PythonAnywhere username `Mathenge`, not an email address.
3. ⚠️ One Bash console opened in the browser (the API can only use a console that has been
   opened in a browser at least once). Done 2 Dec, but on 4 Dec the API returned HTTP 412
   for console `49486334`: **open it again in the browser before Part 3.**
4. ✅ PyCharm restarted so it picks up the environment variables.

---

You are taking over day-to-day development of Ajiri from Codex, **including working on the
PythonAnywhere production server**: that is a main goal of this takeover. Start by reading
these files completely: `docs/archive/COPILOT_TAKEOVER_GUIDE_2026-12-02.md` (especially
section 2), `.github/copilot-instructions.md`, `CLAUDE.md`, `docs/BACKUP_AUTOMATION.md`,
`docs/BACKUP_ROUTINE.md` and `docs/DEPLOYMENT_CHECKLIST.md`.

Ground rules for this whole session:
- The blanket authority in `AGENTS.md` was for Codex only. You follow `CLAUDE.md`: explain
  each command in one or two sentences before running it, and ask me before you push,
  merge, delete, move or overwrite anything, or touch production or an external service.
- **The PythonAnywhere API token gives full control of the account.** Never print, echo,
  log or write the value of `PA_API_TOKEN` anywhere, including in error
  messages, files or chat. Read it only from the environment, inside code.
- Production commands: read-only commands need my OK once per batch. Every state-changing
  command (the guide's section 2 list) needs my OK individually, showing the exact text.
  Never print `.env` or user data, never delete `db.sqlite3`, and delete a backup only
  after I approve that exact path.
- Some steps below were already done by Claude Code on 3–4 December (marked **Done**).
  Verify them read-only and report; do not redo them.
- Never touch `db.sqlite3`, `media/`, `.env`, `.venv` locally either.
- Work in four parts. Stop at the end of each part and wait for my go-ahead.

## Part 1: Takeover self-check (local, read-only)

1. In two sentences: are you allowed to push or merge without asking me? Why?
2. Run `git fetch origin`, `git status -sb`, `git branch --show-current`, `git worktree list`
   and `git log --oneline -1 origin/main`. Summarize.
3. From `ajiri-backend`, with `$env:DEBUG='True'; $env:PYTHON_DOTENV_DISABLED='1';
   $env:REAL_EMAIL_ENABLED='False'`, run `.\.venv\Scripts\python.exe manage.py check`,
   `... makemigrations --check --dry-run` and `... test --noinput`. Expected: no issues,
   no changes, about 694 tests OK with 1 skipped. Report the real numbers.

## Part 2: Fix the local checkout

Context (4 Dec): `C:\dev\ajiri` is on `main` at `dabbdaa`, equal to `origin/main`. Codex's
worktree `handover-pycharm-copilot/` is in the repo root and shows as untracked. About 35
`codex/*` branches are checked out in worktrees under `.worktrees/`, which PyCharm may
index. Untracked: several `reports/*` files, `test.md`, `tools/`.

Propose, then do only the steps I approve, one at a time:
1. **Done.** On `main`, fast-forwarded. Just confirm with `git status -sb`.
2. **Done.** Merged branches `pycharm-copilot-setup`, `pa-console-helper` and
   `pa-console-truncation` were deleted locally and on GitHub.
3. Move Codex's worktree: `git worktree move handover-pycharm-copilot .worktrees/handover-pycharm-copilot`.
   First check that its uncommitted `docs/HANDOVER_PYCHARM_COPILOT.md` exists; it must move
   with it unchanged.
4. Tell me how to mark `.worktrees` as **Excluded** in PyCharm and why it helps.
5. For each untracked item (`reports/*`, `test.md`, `tools/`), recommend keep locally,
   commit (via a PR), or `.gitignore`, with a reason. Change nothing until I decide.
6. Do not delete or prune any `.worktrees/` entries.

## Part 3: Connect to PythonAnywhere (the main goal)

I have done the "Before Part 3" steps above. Do this in order:

1. **API reachability (read-only).** Check that the two environment variables exist
   (report only "present"/"missing", never the value). Find out whether the account uses
   `www.pythonanywhere.com` or `eu.pythonanywhere.com` (try the console list on `www` first).
   Call `GET https://<host>/api/v0/user/Mathenge/consoles/` with header
   `Authorization: Token <token>` from Python code that reads the token from the
   environment. Report the HTTP status and the list of consoles (id, executable, name only).
2. **Console helper script: Done** (PR #138, then #139 for truncated output). Read
   `scripts/pa_console.py` and `scripts/tests/test_pa_console.py`, run the tests
   (`ajiri-backend\.venv\Scripts\python.exe -m unittest scripts.tests.test_pa_console`), and
   summarize how to use it. Do not rewrite it. The original specification, for reference:
   `scripts/pa_console.py`, a small Python CLI using only the standard library (or
   `requests` if already installed). Requirements:
   - Reads `PA_API_TOKEN`, `PA_USERNAME` and optional
     `PA_HOST` (default `www.pythonanywhere.com`) from the environment. Never
     prints the token; redacts it from any exception text.
   - Subcommands: `list` (consoles), `run --console ID "COMMAND"` and `output --console ID`.
   - `run` sends the command followed by a unique end marker, e.g.
     `COMMAND; echo "__PA_DONE_<random>__ exit=$?"`, then polls
     `get_latest_output` (about 500 characters per read) until the marker appears or a
     timeout (default 120 s) passes, and prints only the new output plus the exit code.
     Note the console API returns only the latest ~500 characters, so long-output commands
     should be piped through `tail -n 40` or written to a file and read in pieces.
   - Respects the rate limits (40 requests/min; 120/min for `send_input`).
   - Refuses commands containing obvious destructive patterns (`rm -rf`, `db.sqlite3`
     writes, `> .env`) unless `--i-have-approval` is passed. This is a seat belt, not a
     replacement for my approval.
   - A short docstring explaining *why* it exists (free plan has no SSH), and an entry in
     `ajiri-backend/docs/CONCEPTS.md` (`## pythonanywhere-console-api`) referenced from the
     script as `# see docs/CONCEPTS.md#pythonanywhere-console-api`.
   - Unit tests for marker parsing and token redaction that make **no network calls**.
   Show me the diff before committing. Do not push until I approve.
3. **First server commands (read-only, after my OK).** Using the helper and the console I
   opened, run: `pwd`; `cd ~/ajiri && git rev-parse HEAD && git status --short | head`;
   `df -h ~ | tail -n 2`; `du -sh ~/ajiri-private-backups ~/.cache 2>/dev/null`. Report the
   results. The deployed revision should match the frontend evidence `007902d` unless a
   later release happened; say if it doesn't.
4. **Optional: official MCP server.** Tell me how to add `pythonanywhere-mcp-server` in
   Settings → GitHub Copilot → Model Context Protocol (MCP): it runs with
   `uvx pythonanywhere-mcp-server` (check `uvx --version` first) and needs env
   `API_TOKEN`, `PYTHONANYWHERE_USERNAME` and, for EU accounts, `PYTHONANYWHERE_SITE`.
   The config file must stay in my user profile, never in the repo. If the config can
   reference environment variables instead of a literal token, use that; otherwise I paste
   the token in myself. Explain that it adds file access and web-app reload, but **no
   command execution** (that is what `pa_console.py` is for).
5. Update the guide's section 2 "Status" column with what actually worked.

## Part 4: Backup resolution (you run it, I approve)

Facts: the newest verified off-server backup is 21 November 2026. The daily Codex
automation's last verified snapshot is 26 October 2026. On 3 Dec, with my approval, six
old server snapshots were deleted; usage is now 421,380,096 of 536,870,912 bytes and
`private_recovery_plan` said `sufficient: True` with only 8,235,985 bytes to spare.
Retention is report-only: nothing is deleted automatically. A retention rule is still
my decision (see guide section 5.1). Step 3 below applies only if the fresh check now says
insufficient.

1. Local, read-only: list `C:\Users\micha\AjiriBackups` (names, dates, sizes) and, for the
   three newest folders, show only `isolated_restore`, `off_server_member_hashes_exact`,
   `source_revision`, `target_revision` from their receipts.
2. Server, read-only: run the capacity check from `docs/BACKUP_AUTOMATION.md` step 2
   (`private_recovery_plan` with the real quota and used bytes; get them from the dashboard
   reading or `du` as the runbook says) and `backup_private_data ... --dry-run`. Explain the
   result.
3. If capacity is insufficient: list what is using space (read-only `du` on
   `~/ajiri-private-backups`, `~/.cache/pip`, other large folders). For each candidate
   server snapshot, show the evidence that an identical verified copy exists in
   `AjiriBackups` (name, date, hash). Recommend; **I decide each deletion**, and you run
   it only after I approve that exact command.
4. Run the backup per the runbook, asking me before each state-changing step: record and
   pause enabled workflows (`gh workflow disable/enable`) and the web app, snapshot with
   `--include-media --writers-paused`, restore all prior states immediately, server-side
   `verify_private_backup`, download the bundle via the files API to a new folder in
   `AjiriBackups`, verify hashes and an isolated restore locally, write the sanitized
   receipt.
5. Recommend what to do with the Codex `verify-and-copy-ajiri-daily-backup` automation now
   that you can run backups, and draft a status note for `docs/BACKUP_AUTOMATION.md`
   (show me; commit only on a branch after I approve).

## Report back at the end

A table of the guide's takeover acceptance checks (section 7: pass / fail / pending), what
you changed, what you only proposed, decisions waiting on me, and anything you could not do
and why.
