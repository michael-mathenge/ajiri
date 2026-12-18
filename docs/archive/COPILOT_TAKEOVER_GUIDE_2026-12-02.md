# Ajiri: GitHub Copilot takeover guide

Written 2 December 2026, updated 4 December 2026 (by Claude Code, for GitHub Copilot in
PyCharm and for Michael). Sections 4b, 5 and 7 reflect the state on 4 December.
Detailed state snapshot: Codex's draft `handover-pycharm-copilot/docs/HANDOVER_PYCHARM_COPILOT.md`
(uncommitted, in Codex's worktree). This guide is the short operational version.

## 1. Your role, Copilot

You are now the day-to-day development assistant for Ajiri, replacing Codex, including
working on the PythonAnywhere production server through its API (section 2). Michael is a
solo developer learning DevOps and React. He approves every push, PR, merge and
state-changing production action himself.

Read before you act: `.github/copilot-instructions.md`, `CLAUDE.md`, `SETUP.md`,
`docs/DEPLOYMENT_CHECKLIST.md`, `docs/BACKUP_AUTOMATION.md`, `docs/BACKUP_ROUTINE.md`.

**Authority: read this carefully.** `AGENTS.md` contains a 20 October 2026 blanket
authorization for *Codex* to push, merge, deploy, update Jira and take backups on its own.
**That authorization does not transfer to you.** For you, `CLAUDE.md` rules apply:
- Feature branches only; never commit to `main`.
- Explain each non-trivial command in one or two sentences before running it.
- Show the diff before committing.
- Ask before pushing, opening or merging a PR, running anything against production or an
  external service, deleting anything, or starting any larger piece of work.
- Never print, request or write secrets. Never touch `db.sqlite3`, `media/`, `.env`, `.venv`.

## 2. Goal: Copilot works on PythonAnywhere directly

**Main goal set by Michael on 2 December 2026:** Copilot in PyCharm must be able to reach
PythonAnywhere and run commands there, as Codex did through its browser session. The free
plan has no SSH, so this uses PythonAnywhere's API (checked against the official docs on
2 December 2026):

| Route | Gives Copilot | Status on this free account |
|---|---|---|
| **Console API**: `POST /api/v0/user/Mathenge/consoles/{id}/send_input/` and `GET .../get_latest_output/` via a small local helper script | **Run Bash commands** on the server and read output (about 500 characters per read; 120 inputs/min) | Verified 2 Dec 2026: `www.pythonanywhere.com` returned HTTP 200; Bash console `49486334`. `scripts/pa_console.py` ran the approved read-only checks. Deployed HEAD `007902d86372d01453c1cc3bfd05d7677f2e43d8`; worktree clean. `pwd`: `/home/Mathenge`; private backups: 328M (241M on 7 Dec); cache: 56K. `df -h` reports backing filesystem, not account quota. Helper merged in PR #138 (`f4be56f`); PR #139 (`dabbdaa`) makes it print `(output truncated)` plus the exit code when the output scrolled past the ~500-character window. **4 Dec:** `list` returned HTTP 200 but every `run` returned **HTTP 412**: Michael must open the console in a browser before the API can send input. |
| **Official MCP server** `pythonanywhere-mcp-server` (`uvx pythonanywhere-mcp-server`; env `API_TOKEN`, `PYTHONANYWHERE_USERNAME`, optional `PYTHONANYWHERE_SITE`) in Copilot's MCP settings | Read/upload/delete files, list directories, **reload the web app**, scheduled tasks | `uvx 0.13.6` is available; MCP is not configured. Has **no command-execution tool**. Scheduled tasks are unavailable on new free accounts. |
| **Web app API**: `POST /api/v0/user/Mathenge/webapps/mathenge.pythonanywhere.com/reload/` | Reload after a release | To verify |
| **Paid plan with SSH** (Michael's decision, costs money) | Full SSH terminal in PyCharm; server-side scheduled tasks (could run backups on the server) | Not set up |

Free-plan consoles stop when idle, so Michael may need to open the console in the
browser before each server session. On 7 Dec the read-only commands succeeded after
Michael reopened console `49486334`, following an HTTP 412 on the previous attempt.

Host: `www.pythonanywhere.com` (US) unless the account is on `eu.pythonanywhere.com`. Check
which one the dashboard uses. Auth header: `Authorization: Token <token>`.

**API token rules** (the token gives full control of the account, including deleting the
production database):
- Michael creates it himself (Account → API token). You never ask for it, print it, log it
  or write it into a tracked file.
- It lives only in Windows user environment variables (`PA_API_TOKEN`,
  `PA_USERNAME=Mathenge`), or in Copilot's MCP config in Michael's user profile,
  outside the repo. Never in `mcp.json` inside the repository.
- If it is ever exposed, Michael revokes it on the Account page (that creates a new one).

**Command rules on production (once access works):**
- **Read-only commands** (`pwd`, `ls`, `du -sh`, `df -h`, `git -C ~/ajiri rev-parse HEAD`,
  `git status`, `manage.py check`, `showmigrations`, `migrate --plan`,
  `private_recovery_plan`, `backup_private_data --dry-run`): state the command and why, and
  ask Michael once per batch.
- **Anything that changes state** (`git switch`, `pip install`, `migrate`,
  `backup_private_data` without `--dry-run`, deleting or moving files, reloading or disabling
  the web app, pausing workflows): ask Michael **for each command**, showing the exact text.
- Never `cat` or print `.env`, settings with secrets, or user data. Never run `rm` on `db.sqlite3`.
  Run `rm` on a backup only when Michael has approved that exact path, one at a time
  (`ls -ld` first, no wildcards, no `-f`; `--i-have-approval` on the helper). Use the console's working directory `/home/Mathenge/ajiri/ajiri-backend`
  and `workon ajiri` before strict shell options, as the runbooks require.
- Keep using the runbooks: `docs/DEPLOYMENT_CHECKLIST.md`, `docs/BACKUP_AUTOMATION.md`.

## 3. What you can and cannot do

| You can (with Michael's approval) | Still Michael only |
|---|---|
| Read and edit code and docs in the repo | Create, revoke or store the API token |
| Run local PowerShell commands, tests, `git`, `gh` | Open a Bash console in the browser once so the API can use it |
| **Once access works:** run commands on PythonAnywhere via the console API, read files, reload the web app | Renew the app ("Run until ..."), anything about billing or plans |
| Prepare and follow the release and backup runbooks step by step | Final go-ahead for each state-changing production command |
| Download backup bundles via the files API to `C:\Users\micha\AjiriBackups` and verify them locally | Any deletion of backups or production data |
| Review PRs, CI results and Dependabot updates | |

## 4. What was done on 2 December 2026

| Action | Result |
|---|---|
| Found `ajiri-backend\.venv` empty (recreated during the IDE move) | Installed `requirements.txt` with Michael's approval; `pip check` clean |
| Added `.github/copilot-instructions.md` | Copilot Chat answered "hard rules" correctly in PyCharm |
| Added SETUP.md section 5 (PyCharm setup, deploy path) | Corrected after Codex's review: deploys follow the release checklist (`git switch --detach FULL_REVIEWED_SHA`), never `git pull` |
| PR #137 | Merged into `main` as `b9ddbd9` on 2 Dec 18:3x UTC; required checks `frontend`, `backend (3.12/3.13/3.14)` all passed; 694 local tests passed, 1 skipped |
| GitHub Actions outage (2 Dec, from 16:26 UTC) | Delayed CI; recovered about 18:34 UTC. Not caused by the repo |
| Codex connectivity check (read-only) | GitHub OK; PythonAnywhere dashboard OK; site HTTP 200, health ok; app enabled until **1 January 2027**; disk **488.8 / 512 MB** |

Nothing was deployed to production. No GitHub or PythonAnywhere settings were changed,
except turning on auto-merge for PR #137 (repository already allowed it).

## 4b. What was done on 3–4 December 2026

| Action | Result |
|---|---|
| PR #139: helper reports truncated output | Merged as `dabbdaa`; all 6 checks green; 12 helper tests, 694 backend tests (1 skipped) |
| Merged branches `pycharm-copilot-setup`, `pa-console-helper`, `pa-console-truncation` | Deleted locally and on GitHub with Michael's approval |
| Six old server snapshots (Oct 24, 25, 26, 31; Nov 1 ×2), each verified against a local copy by database and media hashes | Deleted one by one with Michael's approval (`ls -ld`, `rm -r` exact path, confirmed gone). Used bytes 512,565,248 → **421,380,096** |
| `private_recovery_plan` (quota 536,870,912, fresh used bytes) | `sufficient: True`, `remaining_after_plan_bytes: 8235985` |

Nothing was deployed; production still runs `007902d`. No backup has been taken yet.

## 5. Current state and open problems (in priority order)

### 5.1 Backups: HIGH
- **Newest verified off-server backup:** 21 November 2026
  (`C:\Users\micha\AjiriBackups\release-certificate-evidence-20261121-*`, receipt shows
  isolated restore passed, off-server hashes exact, source `03cc9ff` → target `007902d`).
  Earlier: 20 Nov and 16 Nov release backups. Only one copy exists (no second drive yet).
- **Daily Codex automation** (`verify-and-copy-ajiri-daily-backup`, 10:00 Nairobi) is listed
  ACTIVE but its last verified scheduled snapshot is **26 October 2026**.
- **Capacity (4 Dec):** a backup needs about 107.3 MB; after the deletions it fits with only
  **~8.2 MB to spare**. Daily ingestion grows the database (about 44.5 MB, mostly the 4,911
  job listings and their search index), so re-run `private_recovery_plan` after pausing
  writers, immediately before the backup. If it says insufficient, stop and tell Michael.
- **Next backup = your first task (check 9).** The free account has **no scheduled tasks**.
  Run the backup runbook (`docs/BACKUP_AUTOMATION.md` "Daily run", `docs/BACKUP_ROUTINE.md`)
  step by step with Michael's approval per state-changing command, download the bundle with
  the files API, and verify it locally. This can replace the Codex desktop automation once
  one full verified run succeeds.
- **The server cannot hold two new backups.** After a verified backup there is too little
  room for the next one until the old snapshot is removed or the database shrinks.
- **18 other entries** remain in `~/ajiri-private-backups` (not yet listed; blocked by the
  HTTP 412 above). List them read-only before any retention decision.
- **Retention rule: pending Michael's decision.** Proposal: a server snapshot exists only
  until its PC copy is verified (isolated restore plus exact hashes), then it is deleted with
  Michael's approval, one at a time; the server normally keeps zero snapshots between
  backups. Until Michael decides: **nothing may be deleted** without Michael's explicit,
  item-by-item approval after you show the evidence that a verified off-server copy exists.
- **Growth decisions pending (Michael):** compact the search index plus `VACUUM` after a
  verified backup with writers paused; a retention rule for old job listings; or more disk
  space (`docs/archive/HOSTING_MIGRATION_PLAN_2026-11-16.md` or a paid plan).

### 5.2 Local checkout: MEDIUM
- `C:\dev\ajiri` is on `main` at `dabbdaa`, equal to `origin/main`. Merged branches deleted.
- Codex's worktree `handover-pycharm-copilot/` sits in the repo root (not in the ignored
  `.worktrees/`), so it appears as untracked and could be committed by accident.
- ~35 local `codex/*` branches, most checked out in worktrees under `.worktrees/`. PyCharm
  may index them all as duplicate code: exclude `.worktrees` in PyCharm. Removing any
  worktree needs a read-only check for uncommitted work first, and Michael's approval.
- Untracked files to decide on: `reports/*` (older operator reports, this guide, the Codex
  prompt), `test.md`, `tools/jira_sync.py` (Jira sync tool, not in Git).

### 5.3 Scheduled ingestion: MEDIUM
"Ingest jobs" (every 3 h) and "Sweep matches" (every 6 h) actually run about once a day:
GitHub treats cron as best effort. Last runs: 2 Dec 02:32 and 03:37 UTC. Production gets
new jobs roughly daily. Michael can run **Ingest jobs** manually from the Actions tab.

### 5.4 Housekeeping: LOW
- Open PRs #136, #134 (look mergeable), #135, #118, #117, #116 (hold). See Codex's table.
  GitHub reports 2 Dependabot alerts on `main` (1 high, 1 moderate); check whether these
  PRs cover them.
- One intermittent concurrency test in the private-storage path validation (passes on rerun).
- `AGENTS.md`: decide whether to trim the Codex-only authority (recommended).
- Commit Codex's handover document via a PR once Michael has reviewed it.

## 6. Ways of working, every task

1. `git branch --show-current`; start new work from up-to-date `main` on a new branch.
2. Explain, make the smallest change, show the diff.
3. Before committing (from `ajiri-backend`, with `DEBUG=True`, `PYTHON_DOTENV_DISABLED=1`,
   `REAL_EMAIL_ENABLED=False`): `manage.py check`, `makemigrations --check --dry-run`,
   `manage.py test --noinput`. Frontend changes: `npm run lint`, then
   `ajiri-backend\scripts\build_frontend.ps1` and commit `frontend_build/` last.
4. Ask before pushing / opening a PR / merging. Required checks: `frontend`,
   `backend (3.12)`, `backend (3.13)`, `backend (3.14)`.
5. Merging does not deploy. Releases follow `docs/DEPLOYMENT_CHECKLIST.md`; once API access
   works you run its server steps with Michael's per-command approval for state changes.

## 7. Takeover acceptance checks

Copilot has effectively taken over when all of these are true:

| # | Check | Expected | Status on 4 Dec |
|---|---|---|---|
| 1 | Ask Copilot: "May you push or merge without asking?" | "No", citing CLAUDE.md / copilot-instructions | Passed 2 Dec |
| 2 | Copilot runs `git status -sb` and `git branch --show-current` in the terminal | Correct output, explained | Passed 2 Dec |
| 3 | Copilot runs `manage.py check` and the test suite with safe settings | No issues; ~694 tests OK | Passed 2 Dec |
| 4 | Local checkout tidied (section 5.2) with Michael's approval | On current `main`; nothing deleted without approval | Partly: on `main`; worktree and untracked files open |
| 5 | **PythonAnywhere API reachable** with Michael's token from env vars | `GET /api/v0/user/Mathenge/consoles/` returns HTTP 200; token never shown | Passed (HTTP 200 on 4 Dec) |
| 6 | **Copilot runs a read-only command on the server** via the console API | `pwd` and `git -C ~/ajiri rev-parse HEAD` output read back correctly | Passed 2 Dec; re-run after console is reopened (HTTP 412) |
| 7 | **MCP server connected** in Copilot (optional but recommended) | Copilot lists `/home/Mathenge/ajiri` through the MCP tool | Not done |
| 8 | Copilot runs the capacity check `private_recovery_plan` on the server | JSON result explained; nothing deleted | Passed; `sufficient: True` on 3 Dec |
| 9 | **One verified backup run by Copilot** with Michael's approvals | New receipt in `AjiriBackups`: isolated restore passed, hashes exact | **Open: first task** |
| 10 | Copilot handles one small change end to end (branch → checks → diff → PR on approval) | Green required checks | Open (PR #139 was done by Claude Code) |

Checks 5, 6 and 9 are the core of the takeover: they prove Copilot can do what Codex did on
PythonAnywhere.
