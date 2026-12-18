# Developer quick start

Use Python 3.12 and Node 24.19. These commands are for a fresh local clone,
not production. Keep the project outside OneDrive or other synced directories.
Preserve an existing .venv, .env, database and private media; back up existing data
before migration. Never copy production data into a development image.

## 1. API (PowerShell)

```powershell
cd C:\dev
git clone https://github.com/michael-mathenge/ajiri.git
cd ajiri\ajiri-backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

The example enables local DEBUG. Keep real sending disabled. Explicitly using the
virtualenv executable works without activation. Docker has a separate Linux Python
environment; it does not use this Windows .venv.

## 2. Frontend (another PowerShell terminal)

```powershell
cd C:\dev\ajiri\ajiri-frontend
node --version # v24.19.x
npm ci
$env:VITE_API_BASE_URL = 'http://localhost:8000/api'
npm run dev
```

Open the printed Vite URL, normally http://localhost:5173. Use localhost for both
services for consistent cookies and CSRF origins. Register a synthetic account.
A fresh database has no jobs; use synthetic fixtures/admin, never the production
ingestion key. Registration alone does not prove a verification email was sent.

## 3. Verify a change

```powershell
cd C:\dev\ajiri\ajiri-backend
$env:DEBUG = 'True'
$env:PYTHON_DOTENV_DISABLED = '1'
$env:REAL_EMAIL_ENABLED = 'False'
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test --noinput
cd ..\ajiri-frontend
npm ci
npm run lint
npm run test -- --run
npm run build
```

Stop Vite before npm ci if Windows locks a native dependency. Test counts change;
read actual output instead of relying on old checkpoint counts. Use curl.exe in
PowerShell. Never publish console account-security links.

Optional developer tooling: [quality checks](docs/QUALITY_GUIDE.md). Hooks are opt-in;
installing development dependencies does not change your Git hooks or configuration.

Dependency refreshes must use the complete pinned graph: a green PR for one package
does not prove it composes with another update. The November dependency review pins
Django6.1.3/Celery5.7.0 and retains python-dateutil2.9.0.post0 because Celery requires
it. Install the requirements files, run `python -m pip check`, and test the actual
versions together. See [the review](docs/archive/DEPENDABOT_REVIEW_2026-11-11.md) for
original PR heads, security/audit limits and rollback. Repository pins do not prove
the production virtualenv has been updated.

## 4. Release

Clear development VITE_API_BASE_URL overrides and run
`ajiri-backend/scripts/build_frontend.ps1` from the root. Commit its generated build
last; CI compares it with a clean build. Follow the deployment checklist: verified
backup, reviewed source/dependencies, expected migrations with writers paused,
activation, verification. Roll back code/configuration while preserving newer data
and additive schema; never routinely overwrite writes with an old database.

See [concepts](ajiri-backend/docs/CONCEPTS.md) for explanations and the Jira backlog
for scope. No secrets belong in Git or public VITE variables.

## 5. Working in PyCharm with GitHub Copilot

Open `C:\dev\ajiri` (the repository root, not `ajiri-backend`) as the project.
`.idea/` is gitignored, so these settings are per machine:

- **Interpreter:** Settings -> Python Interpreter -> Add -> Existing ->
  `C:\dev\ajiri\ajiri-backend\.venv\Scripts\python.exe`. Mark `ajiri-backend` as a
  Sources Root so imports resolve.
- **Django support:** Settings -> Languages & Frameworks -> Django: root
  `ajiri-backend`, settings `config/settings.py`, manage script `ajiri-backend/manage.py`.
- **Tests:** use the Django tests run configuration, or the PyCharm terminal
  (PowerShell) with the section 3 commands.
- **Copilot:** install the GitHub Copilot plugin and sign in. Copilot Chat reads
  [.github/copilot-instructions.md](.github/copilot-instructions.md) automatically;
  keep it in step with `CLAUDE.md` when rules change.

PyCharm cannot deploy straight to PythonAnywhere: the free tier has no SSH, SFTP or
remote interpreter, so do not configure PyCharm Deployment. Releases go through GitHub
and the PythonAnywhere website, and the [release checklist](docs/DEPLOYMENT_CHECKLIST.md)
is the only deployment procedure. In outline:

1. **[PyCharm]** Commit on a feature branch, push, open a PR and merge it into `main`
   once all required checks pass. Merging does not deploy anything.
2. **[PythonAnywhere]** Follow the checklist in order: preflight, pause writers, take
   and verify a backup, stage the exact reviewed commit with
   `git switch --detach FULL_REVIEWED_SHA` (not `git pull`, which can deploy a commit
   nobody reviewed), review migrations, then reload and verify.
3. Record the evidence the checklist asks for.
