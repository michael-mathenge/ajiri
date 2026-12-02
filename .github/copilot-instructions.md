# Copilot instructions for Ajiri

Ajiri is a job-matching and application platform for the Kenyan market. Users are mostly
on phones with limited data: keep changes mobile-first, lightweight and accessible.
Michael is a solo developer learning DevOps and React. Explain the *why* of each
non-trivial command or edit in one or two sentences, and prefer the smallest change that works.

## Layout

One Git repository (github.com/michael-mathenge/ajiri):

- `ajiri-backend/`: Django 6.1 + DRF + SimpleJWT, SQLite. Python 3.12 venv at
  `ajiri-backend\.venv`. Celery/Redis are local-only.
- `ajiri-frontend/`: React + Vite, JavaScript/JSX only (no TypeScript), Tailwind 4.
  Its production build is committed in `ajiri-backend/frontend_build/`, built by
  `ajiri-backend/scripts/build_frontend.ps1`; CI fails if the two disagree.
- `.github/workflows/`: CI, scheduled ingestion and match sweep (must stay at the root).
- Environment: Windows + PowerShell. Use `python -m pip` and `curl.exe` (plain `curl`
  is a PowerShell alias). `-replace` is case-insensitive; use `-creplace`.

## Production: PythonAnywhere free tier

- There is no SSH, SFTP or remote interpreter on the free tier, so PyCharm cannot deploy
  or run code on the server directly. Do not suggest PyCharm "Deployment" or SSH setups.
- Merging to `main` does not deploy. Releases follow `docs/DEPLOYMENT_CHECKLIST.md`
  exactly: preflight, pause writers, verified backup, stage the exact reviewed commit with
  `git switch --detach FULL_REVIEWED_SHA` (never `git pull`), review migrations, then
  reload and verify. Michael runs these steps himself on PythonAnywhere; Copilot can
  prepare commands and checklists but cannot reach the server.
- GitHub Actions push jobs into production via `POST /api/jobs/ingest/` and
  `/api/jobs/sweep/` with the `X-Ingest-Key` header, because the free tier cannot reach
  most external sites.
- Never run anything against production or an external service without asking first.

## Hard rules

- Never overwrite a file with uncommitted changes; stop and say so, or stash/back it up first.
- Never replace, delete or copy over `db.sqlite3`, `media/`, `.env` or `.venv`.
  A stale database copy silently deletes every user created since.
- Never commit, print or ask for secrets. `SECRET_KEY` and `INGEST_API_KEY` come only from
  environment variables / `.env`. Michael enters credentials himself.
- Work on a feature branch; never commit to `main`. Never push, merge or open a PR without
  asking. Show the diff before committing.
- Do not change without asking: `AUTH_USER_MODEL` and migration history, SimpleJWT
  cookie/rotation logic, the `src/api/client.js` interceptor (extend, don't rewrite),
  CORS settings, ingestion endpoints and `X-Ingest-Key` handling, CI workflows, hosting config.
- Migrations must be additive and data-preserving.

## Before every commit

Confirm the branch with `git branch --show-current`. From `ajiri-backend`:
`python manage.py check`, `python manage.py makemigrations --check --dry-run` and
`python manage.py test` (full commands with safe local settings are in SETUP.md section 3).
If the frontend changed, from `ajiri-frontend`: `npm run lint`, then run
`ajiri-backend\scripts\build_frontend.ps1` and commit the refreshed `frontend_build/`.
Everything must pass. Never claim a check passed without running it.

## Conventions

- New concepts get an entry in `ajiri-backend/docs/CONCEPTS.md`; code comments point to it
  as `# see docs/CONCEPTS.md#slug`. Every referenced slug must exist.
- Keep ingestion logic in `jobs/ingestion.py`; Celery tasks and API endpoints stay thin.
- Comments explain *why*, not *what*. Add to existing imports; never overwrite file tops.
- DRF errors are field-keyed arrays (`{"email": ["..."]}`) or `{detail: "..."}`; the
  frontend must render all of them. Lists are paginated `{count, next, previous, results}`.
- The refresh token stays in the httpOnly cookie, never in a JSON body.

`CLAUDE.md` and `AGENTS.md` hold the same rules for other assistants; if they conflict with
this file, follow `CLAUDE.md` and mention the conflict.
