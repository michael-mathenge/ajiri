# Developer guide

Start here if you are new to Ajiri. It explains how the project fits together, how to
run and test it, what has been built, and what is still open. It was last brought up
to date on 18 December 2026; the [progress ledger](JIRA_ROADMAP_PROGRESS.md) is the
running record after that.

## What Ajiri is

A job-matching and application platform for the Kenyan market (ajiri.co.ke). Seekers
build a profile (or import a CV), browse jobs ranked by skill match, save jobs and
searches, build and approve a CV, and prepare job-specific applications. Most users
are on phones with limited data, so pages are mobile-first, light and accessible.

## How it fits together

| Part | Where | Notes |
| --- | --- | --- |
| API | `ajiri-backend/` | Django 6.1, Django REST Framework, SimpleJWT (access token in JSON, refresh token in an httpOnly cookie). SQLite. |
| Backend apps | `accounts/`, `profiles/`, `jobs/`, `config/` | Accounts and sign-in; profiles, CV builder and CV import; jobs, ingestion, matching, applications and delivery; settings and monitoring. |
| Frontend | `ajiri-frontend/` | React 19 + Vite, JavaScript only. HeroUI v3 components on Tailwind v4 (see `ajiri-backend/docs/CONCEPTS.md#heroui-visual-theme`). Pages are in `src/pages/`, shared pieces in `src/components/`. |
| Served frontend | `ajiri-backend/frontend_build/` | The production build is committed and served by Django. Rebuild it with `ajiri-backend\scripts\build_frontend.ps1`; CI fails if it does not match the source. |
| Scheduled work | `.github/workflows/ingest.yml`, `sweep.yml` | GitHub Actions post to the API to ingest jobs and sweep matches. Celery and Redis are for local development only. |
| Hosting | PythonAnywhere (free tier) | No SSH. Releases follow [the deployment checklist](DEPLOYMENT_CHECKLIST.md) and [the PythonAnywhere guide](../ajiri-backend/docs/DEPLOY_PYTHONANYWHERE.md). |

Ingestion logic lives in `jobs/ingestion.py`; tasks and endpoints only wrap it. Every
non-obvious idea has an entry in [CONCEPTS.md](../ajiri-backend/docs/CONCEPTS.md), and
code comments point to it as `see docs/CONCEPTS.md#slug`.

## Run it locally

Follow [SETUP.md](../SETUP.md): a Python 3.12 venv at `ajiri-backend\.venv`, `npm ci` in
`ajiri-frontend`, then the API and the Vite dev server in two terminals. Secrets
(`SECRET_KEY`, `INGEST_API_KEY`) come only from environment variables or `.env`.
Never replace or delete `db.sqlite3`, `media/`, `.env` or `.venv`.

## Test a change

Run these before every commit (all must pass):

```powershell
# from ajiri-backend
python manage.py check
python manage.py test
# from ajiri-frontend, if the frontend changed
npm run lint
npm run lint:eslint
npm run test -- --run
# then rebuild and commit frontend_build/
..\ajiri-backend\scripts\build_frontend.ps1
```

The browser journey (`python manage.py test browser_tests.journey`) drives real
Chromium through sign-up, onboarding, jobs, CV and applications. It runs axe in
light and dark mode and checks phone overflow and 44 px touch targets; see
[browser acceptance](BROWSER_ACCEPTANCE.md). Script tests run with
`python -m unittest discover -s scripts/tests`.

## What CI checks

`.github/workflows/ci.yml` runs on every pull request:

- **backend** (Python 3.12, 3.13 and 3.14, required): system checks, migration drift and the test suite.
- **frontend** (required): locked `npm ci`, lint, unit tests, build, and a check that `frontend_build/` matches.
- **quality**: Ruff, pre-commit hooks (including Prettier on the files a PR touches), ESLint, the OpenAPI contract, script tests, coverage and the mypy baseline. See [the quality guide](QUALITY_GUIDE.md).
- **browser**: the journey above plus Lighthouse on /login and /register. Budgets: performance ≥ 75, LCP ≤ 4.5 s, TBT ≤ 250 ms, CLS ≤ 0.1 and ≤ 500 KB transferred (`lighthouse-budgets.json`).

Work on a feature branch, open a pull request into `main`, and merge only when the
checks pass. Merging does not deploy.

## What has been built

| When | What |
| --- | --- |
| Oct 2026 | MVP1: accounts, profiles, RSS ingestion, skill matching, CV builder (DOCX), applications, alerts, HTTPS on PythonAnywhere. |
| 11–16 Nov | MVP2: private match explanations, Ajiri-original employer vacancies, mobile filters, saved jobs and follow-ups, candidate suggestions, deferred form validation, bounded alert delivery and a dormant delivery outbox, private certificate evidence with local scanning (all behind switches that stay off). |
| 20 Nov | Private storage portability, a PostgreSQL bootstrap candidate, a combined recovery rehearsal (#162) and security patches; production release 03cc9ff. |
| 2–7 Dec | Dependency updates, flaky-test fixes, `npm ci` in the build script; production release b7e3079 (Django 6.1.4) on 7 December. |
| 16 Dec | A private admin path in production (`/admin/` returns 404 by design). |
| 16–17 Dec | On-server CV text extraction with a shared skill vocabulary (#155), profile-first onboarding with CV import (#157), and a Kenya data-protection draft for legal review (#156). |
| 17–18 Dec | The HeroUI redesign (#158, #160, #161) and gzip-compressed frontend assets (#159). |

Older evidence is in [the archive](archive/) and in
[maintenance/HISTORY.md](../maintenance/HISTORY.md); it records what happened and does
not authorize anything today.

## What is still open

**To release:** production was last released at b7e3079 on 7 December. CV import,
onboarding, the HeroUI redesign and gzip (#155–#161) are merged but not yet deployed.
After the release, confirm that production serves the `.gz` assets.

**Hosting and backups (owner decisions):**
- The free plan is nearly full, and the backup margin shrinks as ingestion grows the
  database. Choose a server snapshot retention rule, a second backup copy, and a way
  to curb growth (search-index compaction and VACUUM, job retention, or more disk).
- The free-plan expiry was recorded as 16 December 2026; confirm it has been extended.
- Hosting for a scanner, storage and worker, and any provider move, needs real
  measurements first ([migration plan](archive/HOSTING_MIGRATION_PLAN_2026-11-16.md)).

**Features built but switched off,** each waiting for real-world acceptance (see
[open decisions](../DECISIONS_PENDING.md) and [next actions](ROADMAP_NEXT_ACTIONS.md)):
- normal email sending (AJ-17/26/43): needs a consented recipient and a genuine vacancy;
- employer posting and public vacancy pages (AJ-53/42): need a real employer and an independent review;
- certificates and malware scanning (AJ-79, AJ-52): need a file policy, a scanner and capacity;
- analytics (AJ-51) and payments (AJ-44/45/46): need privacy and merchant decisions;
- Jira history cleanup (AJ-80): needs owner approval of the mapping.

**Product polish:** the remaining plain label-and-input form fields could move to
HeroUI's TextField; native selects and file inputs stay native on purpose.

## Where to look next

[Docs index](README.md) · [User guide](USER_GUIDE.md) ·
[Deployment checklist](DEPLOYMENT_CHECKLIST.md) · [Backups](BACKUP_AUTOMATION.md) ·
[Data protection (Kenya)](DATA_PROTECTION_KENYA.md) · [Concepts](../ajiri-backend/docs/CONCEPTS.md)
