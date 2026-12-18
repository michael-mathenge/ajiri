# Ajiri Backend — Concepts Glossary

Running notes on Django/DRF concepts I had to look up while building this.
Referenced from inline comments in the code as `# see docs/CONCEPTS.md#slug`.

---

## virtual-environment
A sealed, private copy of Python + installed packages for one project only.
Prevents `pip install` for one project from breaking another. Created with
`py -3.12 -m venv .venv`, activated with `.venv\Scripts\activate`.

## migrations
Django's system for keeping the database schema in sync with `models.py`.
`makemigrations` reads your models and writes a *plan* (a Python file) —
it does NOT touch the database. `migrate` actually executes that plan.
Order matters: e.g. `accounts.0001_initial` must apply before `admin.0001_initial`
because admin depends on knowing what the User model looks like.

## custom-user-model
Django's default User uses `username` for login. To use email instead, you
can't just tweak a setting — you replace the whole User model, using
`AbstractBaseUser` (bare-bones, no username) + `PermissionsMixin` (adds
admin/permission support) + a custom `UserManager` (tells Django *how* to
create a user without a username). Must be set up via `AUTH_USER_MODEL` in
settings.py BEFORE any real data exists — changing it later is very painful.

## serializer
Translator between raw JSON and Python model objects. Two jobs:
(1) validation — check incoming data is valid before touching the DB,
(2) conversion — JSON → model instance, and model instance → JSON.
`ModelSerializer` auto-generates fields from a model via `Meta.model`.
`write_only=True` = accept on input, never show on output (e.g. passwords).
`read_only=True` = show on output, ignore on input.

## generic-views (DRF)
Pre-built view classes for common patterns, so you don't hand-write the
same "validate → save → respond" logic every time.
- `CreateAPIView` = POST only (e.g. registration)
- `RetrieveUpdateAPIView` = GET + PUT/PATCH bundled (e.g. profile)

## jwt-access-vs-refresh
Two tokens issued at login, doing different jobs:
- ACCESS token: short-lived (15 min), sent on every request via
  `Authorization: Bearer <token>`, proves "I'm logged in right now."
- REFRESH token: long-lived (7 days), stored in an httpOnly cookie
  (invisible to JavaScript — protects against theft via XSS), ONLY used
  to silently get a new access token when the old one expires.
They're linked by which login event created them, not by value.

## httponly-cookie
A cookie flag that makes it invisible to JavaScript entirely — only the
browser can read/send it. This is why the refresh token lives in a cookie
(safe from malicious JS) while the access token lives in the JSON response
(frontend JS needs to read it to attach to headers, so it can't be httpOnly).

## token-rotation-and-blacklisting
Every time a refresh token is used to get a new access token, the OLD
refresh token is invalidated (blacklisted) and a genuinely NEW refresh
token is issued. Prevents a stolen old token from being reused forever.
GOTCHA: just calling `str(refresh)` again does NOT create a new token —
you must call `refresh.blacklist()` then `set_jti()`/`set_exp()`/`set_iat()`
to actually mutate the token's identity before re-stringifying it.

## django-signal
Code that runs automatically when something happens elsewhere in the app,
without that other code needing to know this file exists. Example:
`post_save` fires every time ANY model instance is saved — our
`profiles/signals.py` listens for User saves specifically and auto-creates
a blank Profile. Must be manually "activated" via `apps.py`'s `ready()`
method importing the signals file — otherwise the decorator never connects.

## many-to-many-relationship
Used when many of A can relate to many of B (e.g. many profiles can each
have many skills, and each skill can belong to many profiles). Django
auto-creates a hidden joining table (e.g. `profiles_profile_skills`) to
store these links — you never touch that table directly, just use
`.set()` (replace all links), `.add()` (add without removing), or query
through the relationship normally.

## get_or_create
`Model.objects.get_or_create(name=x)` — finds an existing row matching
`name=x`, or creates one if it doesn't exist. Returns `(object, created_bool)`.
Used for skills so "Python" only ever exists once in the database, no
matter how many different profiles list it — critical for match-scoring
to work efficiently later.

## related_name
When you define a relationship field (ForeignKey, OneToOneField, ManyToMany),
`related_name` lets you query it BACKWARDS from the other side. E.g.
`Profile.user` with `related_name='profile'` means you can write
`some_user.profile` to get their Profile directly — very convenient.

## double-underscore-lookup
Django's syntax for reaching across a relationship in queries, e.g.
`search_fields = ('user__email',)` in admin means "go through the `user`
link, then search its `email` field." Used constantly in filters/lookups.

## curl-vs-curl.exe-on-windows
PowerShell secretly aliases `curl` to its own `Invoke-WebRequest`, which
uses different syntax than real curl. Use `curl.exe` explicitly to bypass
the alias and get standard curl behavior (needed for `-X`, `-H`, `-d`, etc.)

## git-branching
`main` = always a safe, working checkpoint. `feature/xyz` branches let you
work on something new without risking `main` until it's tested and ready.
`git checkout -b name` creates + switches in one step. Merging brings a
feature branch's commits into `main` — if `main` never changed while you
were working, it's a "fast-forward" (no real merge needed, just moves
the pointer).

## pull-request (PR)
A GitHub feature (not a git concept) for reviewing changes before merging.
Lets a collaborator see a diff, comment on specific lines, and approve
before code touches `main`. More valuable with 2+ people than solo, but
good practice to know for when Ajiri gets contributors.

## application-method-detection
When ingesting a job, we scan its description for an email address using
regex (`jobs/utils.py::detect_application_method`). If found, the job is
flagged `application_method='email'` and `application_email` is stored —
this job supports true auto-apply (we can programmatically send an
application email on the user's behalf). If no email is found, the job
is flagged `application_method='external_link'` — the user must click
through to `source_url` and apply manually.

This distinction exists because true auto-apply is only safe and reliable
when we're just sending an email; auto-filling arbitrary third-party web
forms (Workday, Greenhouse, company career portals, etc.) is fragile,
breaks constantly as those sites change, and risks violating their terms
of service. Even for email-method jobs, the design decision was to never
send silently — every application is drafted, then a human reviews/edits
and hits send. See `application-lifecycle` below.

## application-lifecycle
The `Application` model (`jobs/models.py`) tracks one user applying to one
job, moving through four states:
- `draft` — reserved for a future "save for later" step.
- `ready_for_review` — CV + cover letter generated, nothing sent yet.
- `sent` — user reviewed (optionally edited) the draft and hit send.
- `dismissed` — user declined to apply to this match.

Two things make this different from the CV/cover-letter generators
(`profiles/cv_generator.py`, `jobs/cover_letter_generator.py`), which build
a `.docx` fresh in memory (`BytesIO`) on every request:
1. `Application.generated_cv`/`generated_cover_letter` are saved as real
   files (`media/applications/`), generated ONCE when the user clicks
   Apply — so the document reviewed is exactly the one that gets sent.
2. `application_method`/`application_email` are copied ("snapshotted") from
   the `Job` at that moment, so an in-progress application can't silently
   change if the job listing is edited later.

`unique_together = ('user', 'job')` guards against duplicate drafts, and
`ApplyToJobView` is idempotent: applying twice returns the existing one.
Drafts are created ON DEMAND (the user clicks Apply), not automatically:
generating files costs compute and storage, so it only happens when asked.

## job-alerts
Notifying a user that a new job matches their profile is kept SEPARATE
from Application drafts, and deliberately runs automatically — unlike
drafts, alerts cost effectively nothing:
- Email: free (just your EMAIL_BACKEND).
- In-app: free (just a `Notification` row read by the frontend).
- SMS/WhatsApp (Africa's Talking): NOT free once live — real per-message
  cost, a one-time Sender ID fee and a multi-day approval process.
  Deferred until there is a monetization path to cover it.

`notify_matching_profiles(job)` (jobs/matching.py) runs from two triggers:
1. Immediately at the end of each job's ingestion — a strong match
   (score >= MATCH_ALERT_THRESHOLD, currently 70%) reaches the user at once.
2. A periodic sweep (`sweep_all_active_jobs_for_matches`) — catches matches
   the immediate check misses, e.g. a profile created or edited AFTER the
   job was ingested. Celery Beat runs it locally; in production a scheduled
   GitHub Actions workflow calls POST /api/jobs/sweep/ instead.

`Notification` has `unique_together = ('user', 'job')`, so both triggers can
discover the same match and still only one alert ever fires per pair.

## cors
CORS (Cross-Origin Resource Sharing) is a BROWSER security rule — different
ports count as different "origins" even on the same machine, so JS running
on localhost:5173 (React) is blocked by default from calling
127.0.0.1:8000 (Django), even though nothing is actually wrong with the
request itself. Postman never hits this because Postman isn't a browser
and doesn't enforce it — this is why something can work perfectly in
Postman and fail silently (well, loudly, in the Console) from the actual
frontend.

The browser first sends an invisible "preflight" OPTIONS request asking
"do you allow requests from my origin?" before sending the real
POST/GET/etc. If the server's response doesn't include an
Access-Control-Allow-Origin header matching the requesting origin, the
browser refuses to send the real request at all — you'll see the OPTIONS
request succeed (200) in the Django terminal, but the actual POST never
even shows up there, because the browser blocked it client-side before
it went out.

Fixed via django-cors-headers: add 'corsheaders' to INSTALLED_APPS,
'corsheaders.middleware.CorsMiddleware' near the TOP of MIDDLEWARE (must
run before most other middleware), and a CORS_ALLOWED_ORIGINS list naming
exactly which frontend origins are trusted. Settings.py changes need a
runserver restart — unlike regular code changes, which auto-reload.

## stale-token-on-public-endpoints
Attaching a JWT to EVERY request (even AllowAny ones like login/register)
can break those endpoints if the stored token is expired or invalid.
Permission (`AllowAny`) and authentication are separate DRF steps —
`AllowAny` means "no permission required," but if `JWTAuthentication` is
in `DEFAULT_AUTHENTICATION_CLASSES` project-wide, DRF still tries to
validate any Authorization header present and raises an error if it's
bad, BEFORE the view runs at all — regardless of that view's permission
class. Symptom: login fails with a misleading "invalid credentials"-style
error even though the email/password are correct, because the real
rejection never reaches the actual credential check. Fixed in
`src/api/client.js` by excluding known public/auth endpoints from the
request interceptor's Authorization header entirely.

## cors-credentials
Cross-origin cookies (here: the httpOnly refresh_token cookie, set by
Django, needed by the browser at localhost:5173) are NOT sent/accepted
by default, even with CORS otherwise working. Both sides must opt in
explicitly: the frontend sets `withCredentials: true` on every request
(axios config), and the backend sets `CORS_ALLOW_CREDENTIALS = True`
(django-cors-headers). Without both, Set-Cookie headers from the server
are silently dropped by the browser — no error is shown anywhere, the
cookie just never appears in DevTools, which makes this easy to miss.

## refresh-on-401
An axios response interceptor (src/api/client.js) catches any 401 from a
PROTECTED endpoint, assumes it means "access token expired" (normal after
15 min, not a real error), and silently: calls /accounts/refresh/ using
the httpOnly cookie, stores the new access token, retries the original
failed request once, and returns that retried response to the original
caller — who never sees the failure at all. If the refresh itself fails
(refresh token also expired, 7-day window passed), the user is logged out
and redirected to /login. An `_retry` flag on the request config prevents
infinite refresh loops. The refresh call itself uses plain axios, not
apiClient, to avoid recursively triggering these same interceptors.
## mojibake
Garbled text like 'â€"' appearing where an en-dash (or curly quote, etc.)
should be. Cause: the original text was correctly encoded as UTF-8, but
something decoded those bytes using the WRONG character set — here,
Windows-1252 — before the string was ever saved. feedparser.parse(url)
with no explicit charset override trusts the source server's declared
encoding (or a default guess per RFC 3023 when that's ambiguous); for
the MyJobMag feed specifically, it guessed cp1252 instead of UTF-8.

The fix is reversible with ZERO data loss, because nothing was actually
destroyed — only mis-decoded. Re-encoding the WRONG string back to
cp1252 bytes recovers the ORIGINAL correct UTF-8 bytes, which then
decode properly:
    text.encode('cp1252').decode('utf-8')
This only works, and will usually raise an error, on text that WAS
actually corrupted this specific way — which is why fix_mojibake()
(jobs/utils.py) wraps it in try/except and returns the original text
unchanged on failure, making it safe to call on any string.

Two-part fix: (1) ingestion.py now calls fix_mojibake() on every text
field pulled from the feed, so this can't happen to NEW jobs going
forward; (2) a one-off management command,
`python manage.py fix_mojibake` (add --dry-run to preview first),
repairs jobs already sitting in the database with the bug baked in.

## django-management-commands
A way to add custom `python manage.py <name>` commands beyond Django's
built-ins (migrate, runserver, etc.). Structure: a `management/commands/`
folder inside an app (here, jobs/), with an empty `__init__.py` in both
`management/` and `management/commands/` (marks them as Python packages —
without these, Django won't discover the command at all), and one file
per command named after the command itself (fix_mojibake.py defines
`python manage.py fix_mojibake`). Each file defines a `Command` class
inheriting from `BaseCommand`, with a `handle()` method holding the
actual logic. `add_arguments()` lets a command accept flags like
--dry-run, read back via the `options` dict passed into `handle()`.
Good for one-off data repairs, scheduled maintenance, or anything that
needs to run as a standalone script but still wants full access to
Django's models/settings — same environment as a view, just triggered
from the terminal instead of an HTTP request.

## remote-ingestion
Some hosts block outbound requests (PythonAnywhere's free tier only lets a
server reach whitelisted sites), so the server can't fetch the job feed
itself. Remote ingestion flips the direction: something WITH open
internet (a scheduled GitHub Actions workflow) downloads the feed XML and
POSTs it to `POST /api/jobs/ingest/`, where `IngestFeedView` runs it
through `ingest_feed()` — the same dedupe / mojibake-repair / scam-check /
match-alert pipeline the Celery task uses. `ingestion.py` was split in
two for this: `ingest_feed(feed)` processes an already-parsed feed, and
`ingest_myjobmag_kenya()` is now just "fetch, then call ingest_feed()".

The endpoint is called by a machine, not a user, so it skips JWT entirely
(`authentication_classes = []`) and checks a shared secret in an
`X-Ingest-Key` header instead. Three details matter:
- An UNSET server key must disable the endpoint, never open it — otherwise
  forgetting the environment variable leaves it unprotected.
- `hmac.compare_digest` compares in constant time, so response timing
  can't be used to guess the key a character at a time.
- The body is parsed as raw BYTES, so feedparser reads the encoding from
  the XML itself rather than guessing from HTTP headers (the guess that
  caused the mojibake bug).
Also raised `DATA_UPLOAD_MAX_MEMORY_SIZE` to 10 MB, since Django rejects
request bodies over 2.5 MB by default and a full feed could exceed that.

## environment-variables
Configuration that differs per machine, or must stay secret, is read from the
process environment instead of being written into code:
`os.environ.get('INGEST_API_KEY', '')`. The same code then runs unchanged on
your laptop and on a server; only the values differ.

Setting them by hand (`$env:NAME = "value"` in PowerShell) only lasts for that
one terminal tab, which is easy to forget. So `config/settings.py` also loads a
git-ignored `.env` file next to `manage.py` using python-dotenv
(`load_dotenv(BASE_DIR / '.env')`). Real environment variables win over `.env`.
`.env.example` is the committed template (never put a real secret in it);
copy it to `.env` and fill it in. The same mechanism works on PythonAnywhere.

Fail-safe defaults: `DEBUG` defaults to OFF, and with DEBUG off a missing
`SECRET_KEY` raises `ImproperlyConfigured` instead of starting insecurely —
forgetting to configure a server fails loudly, not silently. Locally, put
`DEBUG=True` in `.env`. The old hard-coded key is in git history, so treat it
as public and never use it for anything real.

## pythonanywhere-console-api
PythonAnywhere's console API can send input to an existing Bash console and read its
recent output; the free plan has no SSH. The local `scripts/pa_console.py` helper reads
its API token without displaying it, and on Windows can use the current user's registry
environment values when an IDE process does not yet have them. Its console listing exposes
only the console ID, executable and name. The API returns only a short rolling output
buffer, so long-running commands are polled slowly and should limit or save their output.

## secure-cookies
A cookie flagged `Secure` is only sent over HTTPS. Local development runs on
plain HTTP, so the refresh cookie used `secure=False`; on a real HTTPS site
that would let the cookie travel unencrypted. `settings.REFRESH_COOKIE_SECURE`
(and SESSION/CSRF_COOKIE_SECURE) are `not DEBUG`: off locally, on in
production. `HttpOnly` (invisible to JavaScript) is a separate flag that stays
on in both.

## whitenoise
Django's dev server serves static files (admin CSS, etc.) for you, but with
`DEBUG=False` it stops — in production something else must. WhiteNoise is
middleware that serves them straight from Django, so no separate web-server
configuration is needed. `collectstatic` copies every app's static files into
`STATIC_ROOT` (`staticfiles/`), and WhiteNoise serves that folder. It also
serves the built React app: `WHITENOISE_ROOT` points at `frontend_build/`, so
`/assets/...` files come from there. It does NOT serve user uploads
(`media/`) — on PythonAnywhere that folder gets its own static-files mapping
on the Web tab.

## precompressed-assets
Browsers download far fewer bytes when a server sends text files gzip-compressed, and phones on mobile data feel that most. WhiteNoise will send `app.js.gz` instead of `app.js` when the browser accepts gzip and the `.gz` file exists, but it never compresses anything itself. So the Vite build writes a `.gz` copy next to each JavaScript, CSS and SVG file. Gzip output is deterministic for the same input and Node version once the header byte naming the operating system is fixed, which keeps CI's `frontend_build` comparison exact. The Lighthouse budgets measure the compressed transfer, the same bytes real visitors download.
## spa-fallback-route
React Router changes the URL in the browser without asking the server, so a
page like `/jobs/5` exists only client-side. If you refresh on it, the
browser asks Django for `/jobs/5`, which Django has never heard of. The fix
is a catch-all route, last in `config/urls.py`, that returns the same
`index.html` for any path that isn't `api/`, `admin/`, `media/` or `static/`;
React then boots and its router renders the right page. `never_cache` on that
view matters: `index.html` names hashed asset files, so the browser must
re-fetch it after every deploy to pick up new ones.

## vite-env-variables
Vite replaces `import.meta.env.VITE_*` values in your code with fixed text AT
BUILD TIME — they are not read when the page runs in the browser, and anything
you put in them ships to every visitor, so never put a secret there. Which file
supplies them depends on the command: `.env.development` for `npm run dev`
(API at `http://127.0.0.1:8000/api`, another port) and `.env.production` for
`npm run build` (API at the relative path `/api`, because Django serves the
app itself, so there is no cross-origin request and no CORS to configure).
Changing a value means rebuilding.

## unguessable-filenames
Generated CVs and letters retain random 32-character prefixes (`uuid.uuid4().hex`) as defence in depth. Random names alone do not enforce ownership: a leaked URL remains usable wherever files are publicly mapped. Checkpoint 2 stores files privately and removes direct media serving; existing relative names need no rewriting. See private-media-storage. Production protection still requires Michael to remove historical host mappings.

## github-actions
GitHub's built-in automation: YAML files in `.github/workflows/` (GitHub only looks
for them at the repository ROOT) that run on
GitHub's servers when something happens. Three are used here:
- `ci.yml` — Continuous Integration: on every push and pull request it installs
  dependencies and runs `manage.py check`, a missing-migrations check and the
  tests (on Python 3.12 and 3.13), so a broken change is caught before merging.
- `ingest.yml` and `sweep.yml` — scheduled jobs (`on: schedule: cron`) that call
  the production API on a timer; see `remote-ingestion`. Scheduled workflows run
  only from the default branch (`main`); `workflow_dispatch` adds a manual Run
  button. GitHub may delay runs queued at minute :00, so the schedules use odd
  minutes. Credentials come from repository Secrets (`${{ secrets.NAME }}`),
  which are masked in logs and never stored in the repo.
Cron syntax: `17 */3 * * *` = minute 17, every 3rd hour, every day.

---

# Frontend (React) Concepts

## node-and-npm
Node.js is a JavaScript runtime — it lets JS run outside a browser. `npm`
(Node Package Manager) ships with it and is JS's equivalent of `pip`. Every JS
project gets its own `node_modules/` folder (created by `npm install`) holding
that project's dependencies — no `.venv`-style "activate" step; you're always
just "in" whichever project folder you're standing in.

## vite
The tool that runs a React app locally (dev server with live reload) and
bundles it into static files for production (`npm run build`). Roughly Django's
`runserver` + `collectstatic` combined, but for a JS frontend.

## spa-single-page-application
Unlike Django, which sends a fresh HTML page per URL, a React app ships ONE
`index.html`, ever. It is nearly empty — a single `<div id="root">` — and React
injects/swaps content into it as the user navigates, with no full page reload.
Routing between "pages" happens entirely in the browser (see `react-router`).

## react-component
The core building block: an ordinary JavaScript function that returns JSX and
is exported so other files can use it. Component names are Capitalized (`App`,
not `app`) — that is how JSX tells a custom component from a plain tag like
`<div>`. Every Ajiri screen is its own component.

## jsx
The HTML-looking syntax inside a component's `return (...)`. Not valid
JavaScript on its own — Vite compiles it into plain JS function calls before
the browser runs it. Inside JSX, single curly braces `{ }` evaluate a real
JavaScript expression — the equivalent of Django's `{{ variable }}`, except it
is actual JavaScript, not a separate template language.

## useState-and-state
`useState` is a React "Hook" that gives a component memory between renders.
`const [count, setCount] = useState(0)` creates a state variable and returns
the current value plus a function to change it. Calling `setCount(...)` tells
React to re-render the component with the new value. You never touch the page
yourself (no `document.getElementById(...)`); you describe what the UI should
look like for the current state and React updates the screen.

## jsx-attribute-quirks
Some HTML attributes are renamed in JSX because they collide with JavaScript:
`class` becomes `className`, and `onclick="..."` (a string) becomes
`onClick={...}` (a real function).

## react-fragment
A component can return only ONE root element. `<> ... </>` is a Fragment: an
invisible wrapper that lets you return several siblings without adding an
extra real `<div>` to the page.

## react-router
A library that lets an SPA fake having multiple pages. `<BrowserRouter>` wraps
the app once (in `main.jsx`) and watches the URL; each `<Route path="..."
element={<Component />} />` maps a URL to a component — like one line of
Django's `urlpatterns`, but matched in the browser with no reload.
`path="/jobs/:id"` is a URL parameter (like `<int:pk>`), read with the
`useParams` hook. `<Link to="...">` replaces `<a href>`: a real `<a>` would do
a full page reload, defeating the point of an SPA.

## controlled-forms
React ties every input's value to state: `value={x}` shows it,
`onChange={(e) => setX(e.target.value)}` updates it on every keystroke, and
`onSubmit` on the form calls `event.preventDefault()` first to stop the
browser's default full-page submit.

## async-await
Plain JavaScript for work that takes time, like a network request, without
freezing the page. `await apiClient.post(...)` pauses that function until the
response arrives (inside a function marked `async`). Pair it with
`try`/`catch` to handle failures — similar to Python's `try`/`except`.

## axios-and-interceptors
axios is a library over the browser's `fetch()`. Interceptors are functions
that run before every request (or after every response). Ajiri's
`src/api/client.js` builds one shared client with `axios.create({ baseURL })`,
a request interceptor that attaches the JWT as an `Authorization` header, and a
response interceptor that handles expired tokens (see `refresh-on-401`).

## localstorage-token-tradeoff
`localStorage` is the browser's simple persistent key-value store. The JWT
access token lives there — simple to build with, but anything in
`localStorage` is readable by any JavaScript on the page, including a
malicious injected script (XSS). An acceptable tradeoff early on, and worth
revisiting (e.g. an httpOnly cookie, as the refresh token already uses) before
real users' credentials are at stake.

## monorepo
One git repository holding several related apps — here the Django backend and the
React frontend, side by side under a single root (`ajiri-backend/`, `ajiri-frontend/`).
Benefits: one clone, one branch and pull request can change API and UI together, CI
can check both (and check that the committed `frontend_build/` matches the frontend
source), and root-level files like CLAUDE.md and SETUP.md are versioned too. Cost:
tools must be told which folder to work in — in workflows that is
`defaults.run.working-directory`, on a server it is `cd ~/ajiri/ajiri-backend`.

How the existing history survived the move: the old repository's `.git` folder was
moved up one level, so every backend file now sits one folder deeper
(`manage.py` became `ajiri-backend/manage.py`). Git detects a moved file with
unchanged content as a RENAME, so `git log --follow <file>` still shows its full
history. A nested `.git` inside `ajiri-frontend/` had to be removed first: a repo
inside a repo is recorded as an opaque pointer, not as files.

## design-tokens
A design token is a named visual choice, such as the page background or main action colour. Ajiri keeps these choices in CSS variables so every component changes together. The data-theme attribute replaces their values for dark mode; the small script in index.html chooses a theme before the first paint. System fonts avoid extra downloads.

## composable-ui
Ajiri owns its small UI components in JSX, following shadcn's composition approach. HeroUI (built on React Aria) supplies difficult accessibility behaviour such as modal focus trapping; see heroui-primitives. Slot lets Button pass its appearance to a Link without creating a button inside an anchor. The cn helper combines conditional classes and resolves conflicting Tailwind utilities.

## heroui-primitives
HeroUI v3 is a component library built on React Aria and Tailwind CSS v4. Pages still import Button, Card, Input and friends from `components/ui.jsx`; those wrappers now render HeroUI components, so one file decides the look and pages keep their props (`variant="outline"`, `disabled`, `asChild`). HeroUI reads CSS variables such as `--accent` and `--field-border`; see heroui-visual-theme for which ones Ajiri sets. HeroUI's styles live in CSS cascade layers, and unlayered rules in index.css win over them: that is why old rules named like HeroUI's classes (`.card`, `.input`, `.toast`) were removed rather than kept.

## heroui-visual-theme
The page look comes from HeroUI's default theme: neutral greys, white surfaces lifted by a soft shadow ring, rounded cards and filled fields. index.css sets only Ajiri's green `--accent` (emerald in light, mint in dark) and three tones HeroUI's defaults miss for accessibility: `--muted` and `--danger` text reach WCAG AA 4.5:1 on the page background, and `--field-border` gives empty fields a 3:1 edge. Ajiri's older token names (`--primary`, `--soft`, `--input-border`) are aliases of the HeroUI ones, so shared classes such as `.row` and `.job-card` follow the theme. The `:root` block is unlayered and beats HeroUI's dark theme, so every tone it sets is set again under `[data-theme='dark']`.

Light-mode `--accent-hover` darkens instead of mixing toward white, because white button text on a lighter green falls below 4.5:1. Pages share one layout: `PageHeader` (eyebrow, the page's only `h1`, lead and actions) and HeroUI `Card` parts for sections. Section titles stay `h2` rather than `Card.Title` (an `h3`), to keep the heading order axe checks. Checkboxes use `CheckField`, a HeroUI Checkbox that keeps a real labelled input; browser tests click its drawn box, as a person does, and then assert the input is checked.

## protected-routes
A protected route redirects a visitor to login when no access token is stored. React context keeps the navigation informed after login or logout; it is not a security boundary. Django validates every request, and the existing axios interceptor refreshes expired access tokens using the httpOnly cookie. The router remembers the internal destination so login can return the user there.

## effect-cleanup
React runs effect cleanup when a dependency changes or a component leaves the screen. An AbortController cancels an old API request during cleanup, so a slow response for an old search cannot overwrite new results. Loading is derived from the requested URL and retry number, rather than resetting state inside an effect.

## url-search-state
Search filters and the current page live in URL query parameters. This makes filtered views bookmarkable and allows browser Back to restore a previous search. Submitting a new search removes the old page parameter because page two of the old results may not exist in the new results.

## route-code-splitting
React lazy loads a screen's JavaScript only when that screen is visited. Suspense shows a loading state while the download finishes. This reduces the first download on a phone, while keeping frequently used components shared between pages. All chunks are included in the committed frontend build.

## notification-delivery-channels
Email and in-app alerts are independent preferences. A Notification also acts as a delivery receipt to prevent repeat sweeps from sending the same alert twice. The in_app flag snapshots whether that receipt belongs in the inbox. Email-only receipts are excluded from listing and mark-read endpoints; existing records keep in_app=True. When both channels are off, no receipt is created, so enabling alerts later allows the next sweep to find matches.

## application-dismissal
Dismissal keeps a draft as history rather than deleting it. The owner can dismiss draft or ready_for_review applications; repeating the request succeeds without changing anything further. Sent applications cannot be dismissed because Ajiri cannot undo an email or an employer-site submission. The API scopes the lookup to the current user, returning 404 for another user's application.

## drf-field-errors
DRF validation responses contain field names with one or more messages. Ajiri normalizes arrays, nested errors and detail strings, then renders every message. Inputs refer to the matching error entry with aria-describedby and aria-invalid so keyboard and screen-reader users can find the problem.

## explicit-application-confirmation
Preparing an application never sends it. Email applications require review approval before the send action. External applications link to the employer and require a separate confirmation that submission happened there; Ajiri records that confirmation rather than sending an email. Sent and dismissed states remove sending controls, while the backend independently enforces allowed states.

## component-flow-tests
Vitest runs component tests in jsdom, a browser-like environment in Node. Testing Library finds controls by visible names and labels, so tests exercise user actions rather than internal React state. HTTP calls are mocked in component tests; separate Django tests and isolated browser checks verify the real API.

## authenticated-document-downloads
A normal browser link cannot attach an access token from localStorage. Ajiri requests a blob through the existing axios client, preserving its refresh flow, then downloads a temporary object URL and releases it. Saved application documents have owner-scoped streaming endpoints and no-store headers, so review downloads use the exact saved snapshot. This does not remove the existing media URLs; restricting all static media is a separate deployment/privacy task.

## profile-edit-and-upload
Profile fields save as JSON, including skill_names as an array. An empty array explicitly clears skills. CV files upload separately using FormData, letting the browser choose its multipart boundary. Client validation gives immediate PDF/DOC/DOCX and 5 MB feedback; Django repeats validation because browser checks can be bypassed. React 19 lets an Input pass its ref through to the native input so a successful upload can clear the file picker.

## subscription-preview
The plans page is a static product preview with the proposed KES prices. It does not store a plan selection, grant entitlements, collect payment data or call a payment service. Availability is stated in text rather than implied by disabled purchase buttons. Billing periods and usage limits remain undecided until payments are scoped.

## application-delivery-failure
An application moves to sent only after its saved attachments are opened and the email backend accepts the send operation. Missing files and email errors return a retryable 502 while keeping the application ready_for_review and sent_at empty. Public error messages avoid exposing local file paths or mail-server details. Backend acceptance is not proof of delivery to the recipient's inbox.

## isolated-auth-tests
Auth tests use synthetic users, a test database and a fast password hasher selected only by a test-class override. Production settings are unchanged. Tests verify the observable contract: passwords are hashed, access is returned in JSON, refresh stays in an httpOnly cookie, rotation invalidates previous cookies, and logout blacklists the refresh token.

## focus-after-mutations
A successful action can remove its own button, leaving keyboard focus on the document body. Ajiri moves focus to the affected application heading or notification row after the UI updates. A requestAnimationFrame waits for React to render the result; tabIndex=-1 permits programmatic focus without adding extra stops to normal Tab navigation. Dialogs still use Radix for focus trapping and Escape.

## private-media-storage
Private documents live outside public static mappings. FileField names remain relative, so changing the storage root needs no row rewrites. Only authenticated owner endpoints stream bytes; a random URL is not access control. The relocation command defaults to read-only inventory, copies with checksum verification on --apply, never overwrites conflicting files, and never deletes originals or changes database rows. See ../../maintenance/HISTORY.md#record-private-media-design for the approved design and manual cutover.

## application-send-claim
A conditional database update claims a reviewable application as sent before SMTP begins. Only one request can change ready_for_review to sent; competing requests receive 400 even if they read stale data. The winner releases its own timestamped claim on delivery failure (502), allowing a retry. A stale dismiss cannot undo the claim. No transaction is held across SMTP, and no schema/status value is added. Sent is visible during delivery; a process crash or ambiguous SMTP acknowledgement needs manual reconciliation, not automatic retry. This prevents simultaneous-request duplication, not exactly-once delivery across an external email provider.

## reproducible-frontend-build
CI compares generated files byte for byte against frontend_build. Vite preserves HTML and public asset line endings, so a Windows CRLF checkout can differ from Linux despite identical rendered content. Repository attributes keep Vite HTML/public inputs and packaged text at LF without changing anyone's Git config. The packaging script also normalizes index.html to UTF-8 without BOM and LF for older Windows checkouts, and installs with `npm ci` so a local npm version can never rewrite package-lock.json and pull in different dependencies than CI. Keep the exact CI comparison enabled; regenerate and commit the build after input or packaging changes.

## password-validation

Registration validates the unhashed password against a candidate user, so identity
similarity checks see email/name. All Django validator messages remain password-field
arrays. Manager creation also validates non-None passwords; admin/CLI password forms
use Django's configured validators. Existing hashes are not revalidated at login.
Direct low-level set_password is a hashing primitive, not a public password endpoint.

## endpoint-throttling

Only login/register/refresh/apply/send use scoped DRF throttles; ingestion and sweep
have no throttle class changes. Public credential endpoints key by client IP,
authenticated application actions by user. Rates are request limits, NOT durable
email daily quotas. 429 includes Retry-After; the UI never retries sending automatically.
DRF defaults to per-process LocMemCache: counters are not shared across workers and
read/modify/write is approximate. Treat this as abuse friction, not a strict quota.
Proxy count defaults to zero (ignore X-Forwarded-For); Michael must verify the trusted
proxy chain before setting DRF_NUM_PROXIES. Do not trust arbitrary leftmost headers.

## cv-content-validation

CV uploads keep the 5 MB ceiling, but extensions/MIME are not trusted as content.
PDF needs its version signature and trailing EOF marker; this is not full PDF parsing.
DOC uses bounded compound-file header/FAT/directory checks and a WordDocument stream
entry. DOCX requires a readable ZIP with content types, root relationships and Word
XML; all members are CRC-read without extraction. Limits: 200 members, 10 MB/member,
20 MB expanded total, 100:1 compression, UTF-8-compatible XML without entities/DTD.
Encrypted/unsupported compressed packages and macro DOCX packages are rejected.
Uploads use random UUID filenames; original names never select a private storage path.
These structural checks do not prove safety: active content and malware require a
separate reviewed scanning/isolation strategy. Existing stored files are not rewritten.

## deployment-security-profile

DEBUG=False defaults to SSL redirect, secure session/CSRF cookies and HSTS max-age
300 seconds. Development defaults leave HTTP usable and HSTS off. Proxy SSL trust
is opt-in only after Michael verifies the host overwrites X-Forwarded-Proto. Configure
that before activating redirects to avoid loops. HSTS includeSubDomains and preload
remain off for this rollout; Django may advise enabling them, intentionally not done.
Header settings and rollback values are env-configurable; JWT/refresh cookie logic
and its secure-flag expression are unchanged. Production verification is manual only.
## shared-throttle-cache

Workers normally have separate memory, so one worker cannot see another worker's
request counter. THROTTLE_CACHE_DIR opts only endpoint throttles into Django's
built-in private file cache. All workers must share the same trusted directory;
without the variable, the previous local cache remains in use. Separate-process
tests prove sequential sharing. Concurrent updates are still approximate, not
atomic email quotas. File-cache data must never share a directory with uploads or
public mappings, because Django deserializes it. See docs/THROTTLING.md in the repo
root for activation, topology checks and rollback. No production change is automatic.

## cookie-csrf

An HttpOnly refresh cookie is sent by the browser automatically. Login, refresh
and logout therefore require a separate Django CSRF cookie plus masked header
and an exact Origin check. GET /api/accounts/csrf/ bootstraps only the CSRF token,
never JWTs. The client keeps it in memory, renews it after login and retries only
one explicitly identified CSRF rejection, before side effects. Parallel 401s
share one refresh. 403/429/network failures do not mean the session expired.
Token lifetime, refresh identity rotation and blacklisting stay unchanged.

## minimal-health-check

A health response reports whether the web app can reach its DB, not whether jobs,
mail or backups are fresh. /api/health/ is public, no-store, loosely throttled,
and returns only a generic status. HEAD returns no body and failures reveal no SQL.

## sanitized-error-logging

Error text can contain tokens or private CV details. Format only an allowlist of
server-controlled fields, never arbitrary log messages or tracebacks. Each worker
rotates its own private file so processes do not race a shared rollover. Old worker
files need manual quota/retention review; console email remains separately sensitive.

## private-backup-snapshots

SQLite's backup API copies a consistent database while ordinary writers run.
It does not freeze media: a combined DB/media snapshot requires the operator to
pause every writer. Verify integrity and hashes before publishing a completion
manifest; keep failed partial snapshots private. Retention is DRAFT/report-only,
not permission to delete. Always restore into a new disposable private directory,
never over the live/development DB. Explicitly close SQLite connections on Windows.

## verification-proof-schema

A nullable verification timestamp plus the exact verified email lives on Profile.
Existing accounts start with no proof; a future service must compare the proof's
address to the current account email. Adding columns does not verify anybody or
change login/send behavior. Profile API fields do not expose writable proof.

## delivery-accounting-schema

Delivery attempts record minimal receipts and uncertain outcomes; daily budgets
hold separate application, alert and account-email counters for an explicit Nairobi
date. Partial unique indexes prevent two unresolved attempts for the same document
or alert. New tables start empty, leaving console delivery untouched. Future sending
code must validate creation ownership and atomically reserve limits before network
I/O; schema alone does not enforce the 10/user or 200/platform policy. SET_NULL
retains a receipt when related data is deleted, so later privacy erasure must also
address pseudonymous metadata. No tokens or message contents belong in these rows.

## isolated-email-transport

Brevo transport is a small standard-library HTTPS adapter, not a registered Django
email backend. It freezes a single-recipient JSON payload before accounting and
rejects redirects so an API key or CV cannot be forwarded to another host. A valid
201 receipt means provider acceptance, not inbox delivery. Timeouts, malformed
acceptance and server errors remain unknown; provider error bodies are not logged.
Payloads/attachments live only in memory; explicit attachment limits are required.

## application-package-schema

ApplicationPackage is a dormant additive snapshot table linking one application
revision to its approved CV source, private UUID document paths, job/letter/email
content, sizes, byte hashes and template version. Revision is positive and unique
per application; document sizes are positive. ApplicationPackageApproval records
one document approval and its policy version, not permission to send email.
No historical application is backfilled and no existing file is regenerated.
P1 adds no routes, writers, serializers, sender or admin access to these tables.
Future services must validate ownership, content/hash integrity, current revision,
bounded reads and immutability before exposing them; SQL foreign keys alone cannot
enforce those rules. Approved-by and source-CV PROTECT relationships can prevent
deletion once referenced, so future erasure requires explicit retention review.
Routine rollback retains populated tables and newer data; reversing their migration
would delete snapshots/approvals. Files are not automatically deleted by cascades.

## atomic-delivery-budgets

The dormant delivery service first writes the global daily budget inside a short
transaction, serializing SQLite writers before reads. It conditionally increments
category/total and user counters and creates a validated unique attempt atomically.
The provider call happens only after commit, outside caller transactions. Database
reservation retries happen before network I/O. After the single provider call,
receipt recording separately retries OperationalError at most three times, with
20/40 ms pauses; it conditionally updates only reserved rows and rereads the receipt.
No provider retries happen automatically. Exhausted receipt retries leave the durable
reservation/result intact and require reconciliation; they never refund capacity.
Definite failures and unknown outcomes keep consumed capacity. A repeated key
returns its old receipt, never another send. Reserved/unknown receipts survive
crashes and block fresh sends until reviewed reconciliation; midnight does not
release that protection. The default service is disabled and no view/task calls it.

## account-recovery-links

Password reset uses Django's standard token with a 30-minute expiry; password/email
changes invalidate it. Verification uses a separate purpose-bound 24-hour signature
and writes proof only after explicit confirmation for the current account address.
Links put credentials in URL fragments, then remove fragments from browser history
and retain them only in component memory until submission. No GET verifies or resets.
All mutations require CSRF and exact trusted Origin; public endpoints ignore stale JWT.
Reset requests return the same response for unknown/inactive/known accounts. Security
emails are generated only with explicit test capture and locmem backend, never sent
to console/SMTP/Brevo; live UI truthfully says delivery is not enabled.

## password-reset-revocation

A password reset writes a nullable Profile reset timestamp and blacklists recorded
refresh tokens atomically with the password change. New refresh tokens carry a keyed
fingerprint of the stored password hash. Legacy refresh tokens without the fingerprint
remain compatible until their account resets; afterwards the reset marker rejects
them, including tokens missing from old outstanding inventories. Rotated tokens are
now recorded too. Existing access tokens retain their normal up-to-15-minute grace.
Rollback must preserve this guard: older refresh code ignores the reset marker.

## account-email-accounting

Reset/verification requests now reach the shared quota service only through a
closed in-memory test transport. Both explicit test capture and the locmem backend
are required; there is no SMTP/Brevo production factory or console fallback. Account
emails share 30 attempts/day within the 200 total, separate from applications/alerts.
The browser sends a request UUID in JSON (no new CORS header), keeps it after a
network failure, and uses a new ID for a new explicit accepted/definite-failure
request. Same ID never repeats delivery. Unknown/reserved outcomes require
reconciliation and cannot be reset by the public API. Public reset masks receipt,
quota and account-existence differences; authenticated verification can report safe
failure/quota/uncertainty details. Only definite failures can retry on an explicit
new request; no automatic provider retry. Receipt digests derive from Django's
signing configuration; key rotation/retention must preserve duplicate protection.
# Owner-only email pilot

## approved-cv-applications

Concurrency tests must load an independent approval/FieldFile per simulated request
and synchronize immediately before competing inserts, after profile/document reads
and file writes. Sharing FieldFile handles can corrupt concurrent reads in a test;
an earlier barrier can strand a worker when another exits before reaching it.

New applications require an explicit owner-approved CV UUID. The job page reads
only version metadata, suggests the current approved version and labels older
choices; it never silently chooses an earlier version for an unapproved draft.
Missing selection returns a stable review-required 409; invalid/other-owner IDs
cannot disclose private documents. The service verifies the approved file hash
and copies its exact bytes into the application's independent private snapshot.
The letter/email use the current Profile and retain separate review before send.

Repeated preparation returns the existing application without changing its files,
status or selected documents. Database uniqueness arbitrates concurrent requests;
the losing request cleans only its own newly written files. Storage/DB failures
use safe guidance to check My applications before a manual retry. No mutation is
automatically retried. A hard crash/cleanup failure can leave private orphan files
for report-only reconciliation; it must never trigger broad deletion. Random,
neutral filenames exclude employer-supplied path text. No provider sending is
introduced and no auth, ingestion, schema or alert behavior changes.
The approval UUID is not persisted as provenance: existing Application file fields
hold the independent snapshot. A future audit link requires a reviewed schema.

## ingestion-readiness

GitHub ingestion first requires the public health endpoint to return HTTP 200 and
the exact JSON status. Three bounded read-only probes can bridge a short host
reload; a persistent host placeholder/404 stops before the credentialled POST.
Configuration must be an HTTPS origin, with no embedded credentials or API path.
Redirects are refused rather than forwarding the ingestion key elsewhere.
Only one feed POST is attempted: an HTTP/network/invalid-response failure can
follow partial processing, so inspect server state before a manual retry. Output
contains fixed diagnostics and allowlisted integer counters, never raw bodies or
network exception text. Failures stay red; notifications are not suppressed.
The .github/scripts helper uses only Python's standard library and tests run before
delivery. This does not fix host downtime, change endpoint authentication, adjust
schedules, or create an exactly-once delivery guarantee. Platform availability
must be checked if host-level responses recur.

## cv-builder-flow

CV dates use separate named-month selection and numeric year input. Partial dates
remain in unsaved state and require completion; clearing removes both parts.
Saved dates remain YYYY-MM. Current work/study clears and disables the end date.

After a CV save, focus moves to the saved preview or the error summary so feedback
is visible above/below the long editor. Nested validation errors retain section,
entry number and field label; unsaved input remains available for correction.

The personal CV builder explicitly seeds an independent draft from Profile/User.
Subsequent profile changes never rewrite it. Saving validates the complete merged
JSON and atomically compares/increments revision, preserving stale-tab edits with
a 409 instead of overwriting. An incomplete draft can be saved; approval requires
the user's name and substantive content. Preview and DOCX share one plain-text
layout; React escapes preview text and python-docx writes literal paragraphs,
never HTML, external templates or fetched links. Unsupported XML controls fail
validation. No qualification or fallback name is inferred.

Approval names the saved revision/hash and requires explicit consent. It creates
an immutable API snapshot and exact private DOCX bytes. A SQLite conditional write
serializes approval against concurrent edits/approvals. Files are unique, bounded
to 2 MiB, hashed, and cleaned on a failed DB transaction; crashes can leave orphans
for report-only reconciliation. Duplicate approval returns its existing version.
Downloads require ownership, verify saved bytes, and never silently regenerate a
missing/corrupt file. Current/legacy downloads require matching revision; explicitly
labelled earlier versions remain downloadable. Responses are private/no-store.

There are no update routes for approval rows. ORM maintenance must preserve that
rule. On row/account deletion, file removal runs only after DB commit; a filesystem
failure leaves an orphan for private review without exposing exception text.
No retention pruning is introduced. SQLite and private-media backup already cover
the new data. Deploy the reviewed additive migration before activating this pair.
Application CV/letter snapshots and sending retain their existing behavior and
must be integrated in a later reviewed package.

## cv-builder-schema

CVWorkspace is an explicit, owner-linked editable JSON draft with a positive
revision. CVApproval holds a separate version snapshot and private document
reference; unique (profile, revision) prevents duplicate approval rows. The new
tables do not backfill drafts or imply approval for existing accounts. Nested
validation allowlists fields and bounds text, dates, section counts and UTF-8 size;
entry UUIDs preserve identity through edits. Drafts may be incomplete, while
approval validation requires a name and substantive content. No facts are guessed.
This schema package has no routes or renderer integration. JSON constraints,
immutable approval behavior, revision comparisons and file integrity must be used
by the later reviewed service; direct ORM writes do not invoke DRF validation.
The schema constraints guarantee uniqueness and positive revisions in the DB.
SQLite revision updates must compare the expected revision in the write itself;
select_for_update alone is insufficient. Concurrent writers can encounter lock
contention and must not silently overwrite each other. New file paths ignore
provided filenames; ownership enforcement remains a service responsibility.
Cascade deletion removes rows, not storage objects automatically. Media cleanup
and version retention require the documented service/runbook work before release.

## ui-feedback

Job cards use the current profile's actual skills list to distinguish an empty
profile from a genuine zero match. An unavailable profile is unknown: jobs stay
usable while scores and empty-profile advice are withheld. One profile read is
shared by all cards on that screen; returning from Profile fetches it again.
Registration keeps every field error in an associated, bordered summary and marks
invalid inputs, using the existing light/dark theme danger colors.
Account forms honor a valid Retry-After deadline (seconds or HTTP date). The
countdown uses elapsed wall-clock time, disables submission during the wait and
never submits automatically on expiry. Missing/malformed headers get generic wait
guidance without a guessed timer. This is a local display aid, not a replacement
for server throttles: reload resets the display; server limits still apply.
Second-by-second updates are not announced by screen readers. No credentials,
email content or deadlines are saved to browser storage.

## owner-email-pilot

Real account delivery is off by default. Explicit pilot configuration must select
one active owner ID, that account's exact recipient, the verified platform sender,
console as the unchanged Django mail backend, HTTPS account-link origin and private
runtime provider configuration. Missing or invalid configuration fails closed;
system check accounts.E001 reports no secret values. Do not set test capture in pilot.
Only verification/reset purposes are allowed, before link generation and budget
reservation. The final transport checks the single-recipient payload again.
Recipients are never rewritten. Applications/alerts remain on existing console paths.
The atomic global budget condition uses min(global limit, pilot limit), so all prior
attempts that Nairobi day count against the five-attempt ceiling. No migration,
cache quota, refunds or automatic resend. Disable and reload for rollback, retaining
receipt rows and password-reset revocation guards. See docs/OWNER_EMAIL_PILOT.md
in the repository root for manual release steps; no activation is performed by tests.

## acceptance-journey

The synthetic acceptance journey uses real Django endpoints, JWT and CSRF checks,
then selects an approved CV and prepares an application for separate review. It
checks exact document bytes and proves preparation consumes no delivery budget and
sends no mail. Vitest covers client transitions with mocked HTTP; this is not one
browser end-to-end test. Captured verification mail is cleared before preparation.

## cv-layout-verification

New CV approvals use template cv-v2 with explicit Calibri sizes and black text;
the inherited Word Title border is removed. Dates are separate paragraphs below
entry headings, with no implicit alignment tabs or tables. Headings keep with the
following paragraph. Existing approval files and hashes are immutable. Structure
tests complement Word rendering; Google Docs and phone pagination need manual QA.

## readable-document-downloads

Download headers use approved contact names for personal CVs and current account
names plus company-last for application documents. All name parts are retained,
Unicode-normalized, unsafe/control characters removed, whitespace joined with
underscores and each component bounded to 60 characters. Empty values become
Applicant/Company. Django encodes Unicode headers; the client honors them. Labels
may change after account/company edits, but storage UUIDs and approved bytes do
not. Uploaded CVs use Uploaded_CV plus their supported original extension.

## readable-form-errors

FormErrors preserves field association IDs while rendering human-readable labels
and one spaced list item per server message. Nested DRF messages remain complete;
errors never discard input. Empty skills offer a profile prompt; unavailable
profile data is unknown and never implies an empty skills list.

## application-package-editor

My applications can save a new, private document-package revision without changing
the original application files or older revisions. The owner explicitly selects
an approved CV. A neutral deterministic letter uses only that approved CV's name,
summary and skills, with the displayed job title/company; it does not infer
qualifications or a suitability score. The user can edit it or copy an older
letter from this application's revision history. Job text is bounded reference
material, rendered as text, never executable instructions. Saving copies the exact
approved CV bytes and renders the edited letter once under UUID private paths.

The server checks owner, editable state, delivery blockers, expected latest revision
and a fingerprint of the displayed job context. A conditional Application write
starts the transaction before reads so SQLite serializes concurrent saves. A loser
gets 409 and cleans only its own staged files. Profile changes do not regenerate
saved packages. Read/list/draft/save never create approval, mail or budget records.
The package list is paginated (20); the existing approved-CV chooser exposes the
latest 20 approved versions, plus a package's previously selected version.

After an uncertain save, reload the saved revisions before explicitly trying
another mutation; there is no automatic mutation retry. Unsaved edits warn on
page unload and same-window link navigation. Browser history navigation remains a
manual-verification limit. Exact saved-package preview/download and approval are
P3, not implied by the working letter editor. Managed application email is disabled
at both page and legacy send endpoint, before state claims, with no runtime bypass.
External website submission confirmation remains a user report, not email delivery.

## application-package-approval

Document review reads the saved CV and letter bytes. Both documents must match
their recorded sizes and SHA-256 hashes, the selected approved-CV provenance and
the package's canonical fingerprint. Existing bounded DOCX checks run before the
paragraph parser. No preview or download regenerates a document, fetches a URL or
uses current Profile content. HTML shows escaped stored paragraph text/order;
downloaded DOCX remains the layout reference. Unexpected tables or oversized
previews fail closed rather than silently omitting content. GET/HEAD and errors
are private/no-store, with owner-scoped lookups and safe download labels.

Explicit document approval binds a saved package UUID, latest revision and exact
fingerprint to the owner, server time and application-documents-v1 wording. A
conditional Application write serializes approvals with package saves on SQLite;
files/provenance are checked again under that claim. Identical current approval
is idempotent. New revisions receive no approval automatically: prior approvals
remain historical. Missing/changed files, stale state/revision/hash or delivery
blockers prevent approval. Later filesystem changes cannot be made atomic with SQL,
so every download and repeated approval checks the actual bytes again.

Working edits reset the client preview/checkbox. An uncertain approval is reconciled
by a fresh GET, never an automatic POST retry. Saved packages remain privately
readable for sent/dismissed applications, without permitting a fresh approval.
This is document approval only: no email/submission permission, provider call,
delivery-ledger write, attachment activation or legacy sender enablement follows.

## application-send-authorization-design

Sending authorization is a separate proposed decision after document approval:
it binds one recipient, exact package/email/attachments, verified Reply-To and
policy version. Creating it must not dispatch mail. The proposed atomic dispatch
handoff defines when withdrawal can no longer guarantee cancellation. This is
design only; see ../../docs/APPLICATION_SEND_AUTHORIZATION_DESIGN.md for pending
schema, attachment, privacy and pilot decisions. P3 still blocks application email.

## application-send-authorization-schema

P4a adds dormant authorization and attempt-link tables. SQL enforces one active
authorization per application, unique reconciliation keys, valid state/closed-time
combinations, expiry after authorization, one attempt per authorization, and no
forked or self-referential retry edge. Existing tables and ledger rules do not change.
No existing rows become authorized and no migration creates plans, files or messages.

These constraints are not the complete permission system. P4b must validate owner,
package proof, exact plan/hash, expiry policy, forward-only lifecycle, linked channel,
retry limits and byte integrity transactionally before any API writer or dispatch.
Ordinary ORM save does not run every model validator; JSON structure and cross-table
ownership cannot be guaranteed by a foreign key. PROTECT retains referenced evidence
and needs review in AJ-25 erasure work. Routine rollback keeps populated tables and
newer writes; reversing their creation drops evidence and is not a routine rollback.
No P4a endpoint, admin registration, background task or real sender uses these rows.

## application-send-authorization

Document approval and permission to email are separate actions. The private send
plan freezes the actual recipient, verified Reply-To, configured From, exact saved
email text and two verified DOCX attachments. Authorizing records permission for
24 hours without spending quota or sending. A changed plan requires fresh review.
New package saves supersede active permission in their existing transaction.

Withdrawal, saving and dispatch use the same SQLite writer ordering. The shared
budget transaction rechecks current identity, job, proof, files and the complete
prepared payload, then atomically reserves capacity, creates the receipt/link and
closes permission as dispatch_started. Network I/O happens once after commit.
After that cutoff cancellation cannot be promised. Replays read the linked receipt
before checking changed files/configuration; they never spend again or resend.
Unknown/reserved/accepted outcomes block new attempts. One explicitly authorized
retry of an initial definite failure is allowed; failures still consume quota.

The account pilot is unchanged. A separate application-only boundary checks an exact
owner/recipient, synthetic subject, two attachments, a reviewed serialized ceiling,
one application/Nairobi day and five shared messages. It has no live factory here.
The public dispatch endpoint is deliberately disconnected even if a setting is
enabled: final release/pilot approval and a reviewed adapter connection are still
needed. There is no console/SMTP fallback, copy, broad sender or automatic retry.

The client opens this plan only after document approval and an explicit review
click. Its permission checkbox starts off; recording permission never dispatches.
A separate send action respects the server's disabled state. Lost replies use
owner-scoped reconciliation keys/receipts via GET, without mutation retries. A
working edit or different revision resets the session; accepted means provider
acceptance, not confirmed inbox delivery. Withdrawal requires a fresh plan review
before another permission action. Browser state is never authoritative consent.

## restore-application-snapshot

A dismissed application can return to review using its original private documents,
email text and job snapshot. No document is regenerated, no email is sent and no
old sending authorization is revived. Missing original files or an unresolved or
accepted provider attempt block restoration. Sent applications cannot be restored.

## privacy-notice-acknowledgement

New public registrations explicitly agree to the displayed draft privacy policy.
The server records its version and server time atomically with account creation.
Profile responses expose only the owner's evidence and cannot overwrite it. Existing
accounts and administrative creation acquire no inferred historical agreement.
This record does not authorize email alerts or individual application sending, and
the draft notice does not represent completed legal review. Old registration tabs
must reload to include the current policy version before submitting.

## isolated-container-staging

The staging image uses synthetic data in its own named volume and loopback port
8001, non-root UID 10001 and a read-only root filesystem. Settings force real mail
off and clear ingestion credentials; production files are excluded from its build.
A packaged /app without Git metadata is its own application tree, not the whole
filesystem. Backups without available source provenance explicitly record
revision unverified; that must never be described as a verified release SHA.

## updated-page-recovery

A tab opened before deployment may request an obsolete lazy-loaded JavaScript
chunk. A render boundary shows a safe explicit Reload action instead of a blank
page. It does not display exception details, clear authentication, retry mutations
or reload automatically; users are warned that unsaved edits can be lost.

## verified-backup-restoration

The independent verifier requires a completed manifest, exact database/archive
hashes and valid SQLite data. It bounds archive expansion/count/bytes, rejects
links, traversal, duplicate paths and inventory mismatch, and restores only into a
new private directory. No existing/live data is overwritten. Completion evidence
is published only after the copied database and restored media verify. Checksums
detect corruption; they are not a signature proving authenticity of a maliciously
replaced manifest. A Git-free source revision remains explicitly unverified.

## release-preflight

The release planner reads a clean checkout and exact reviewed commit identifiers,
checks migration changes against the explicit list, and verifies committed asset
references remain inside frontend_build. It prints the backup/stage/migration/
activation order, performs no external writes and does not replace runtime checks.
## verified-account-export

An operator verifies who requested their account information, inspects a no-write
inventory, then pauses writers before copying consistent records and owned private
documents into a new private folder. A manifest is written only after verified
copies complete. Credentials and other owners' data are excluded. Export is not
erasure, consent to email or permission to disclose data through a public URL.

## explicit-alert-consent

An enabled preference is not proof that someone agreed to email. Store an explicit,
dated choice for the current mailbox and recheck it when reserving delivery budget.
New profiles start with email off. Unsubscribe is an explicit confirmed action;
link previews cannot change preferences. In-app alerts remain independent. Old
decision retries cannot overwrite a newer choice. Console output is not delivery.
## recoverable-account-erasure

Erasure needs a specific verified owner request. A private signed journal is copied
off server before account rows are removed; file cleanup resumes from that journal
if interrupted. Completed minimal journals prevent an old restored backup from
silently recreating deleted accounts. Shared jobs and global quotas remain, while
owned session and JWT rows are explicitly removed. Backups include the configured
journal ledger without copying credentials. Hash checks alone never authorize an
erasure, and routine backup verification never replays deletion requests.
## owner-alert-pilot

An explicit hidden synthetic notification can test email without opening employer
or normal ingestion sending. The allowlisted owner must already have current
verified-address consent. A stable receipt key and shared budget prevent duplicate
handoffs; the final transport boundary checks consent again. Email includes an
explicit-confirmation unsubscribe link. Provider acceptance requires separate
inbox verification, and disabled mode never falls back to console mail.
## browser-acceptance

A real browser talks to a disposable local Django test server using the built React
app. The test proves the client/server journey together, including explicit review
and private document bytes. It cannot prove production email delivery. Temporary
storage and a test database isolate synthetic data; network restrictions and provider
patches prevent real sending. Run the optional suite explicitly as documented in
../../docs/BROWSER_ACCEPTANCE.md. Never replace production data with test fixtures.

## incremental-quality

Correctness linters catch common code defects before application tests run. Local
hooks are opt-in and check explicitly changed files without automatically rewriting
them. Coverage measures executed lines/branches; a type baseline records existing
findings without pretending old code is fully typed. These development tools do
not belong on production. See ../../docs/QUALITY_GUIDE.md for exact commands,
scope and the separate CI-approval requirement.

## delivery-concurrency-fixtures

Concurrent delivery tests must pass the same frozen authorization and message to
the service, without a shared convenience helper lazily changing authorization
state. SQLite can return the documented bounded no-send busy response. Tests accept
only that exact outcome, first prove one durable receipt/quota/provider handoff,
then reconcile the same request key without a second provider call. Arbitrary
errors, missing receipts, duplicate sends and extra quota reservations still fail.

## accessibility-performance-budgets

Automated accessibility scans detect specific failures; incomplete checks still
need human review. Mobile performance budgets compare three-run medians from an
isolated test server against explicit limits. Missing/invalid audits must fail,
and a lab budget pass is not field performance or full accessibility compliance.
Only synthetic/public test pages are measured; no production cookies or documents
are exported. See ../../docs/ACCESSIBILITY_PERFORMANCE.md for scope and measured limits.

A missing navigation trace is unavailable measurement, not a slow or fast page. Bounded diagnostics retain only counts of fixed event names and public browser version; raw trace arguments can contain page data and must stay out of uploaded reports.

## query-data-layer

TanStack Query owns page-read caching, shared requests and cancellation. The cache
is memory-only, fresh for30 seconds and cleared on same-tab login/logout or a
cross-tab session storage change. Query keys contain API paths, never credentials.
Failed reads retry once only for network/server errors; auth, validation and rate
limits do not retry. Writes remain explicit and are never automatically retried.
Successful writes invalidate page reads, including matches/CV choices/application
lists. Form editor state remains local so background refresh cannot erase unsaved
edits. Server revision checks and explicit document/send approvals remain authoritative.

## schema-forms

React Hook Form owns browser-only form values; Zod Mini validates on explicit
submit. The shared resolver groups every issue by its field path and keeps
existing server error IDs. A synchronous guard prevents duplicate submits while
validation or a request is pending. Server validation is still authoritative:
file metadata is not content verification, client agreement is not a substitute
for recorded consent, and incomplete CV drafts remain saveable before approval.
Account links and passwords stay in component memory. No sending or approval is
triggered by validation. Dialog code loads with job/application pages and toast controls load on demand to preserve
the public mobile download budget.
Public login, registration and account recovery download their validation module
on the first explicit submit, while the existing submit guard blocks duplicate
requests. The form reports busy while it waits. A download failure retains inputs,
shows an accessible error and requires another explicit submit; it never bypasses
validation or starts an API mutation. Other forms can still supply an already
loaded schema. If fields change while validation is pending, the mutation stops
and requires another explicit submit; a delayed validator cannot reuse an old
agreement or edited destination. Handlers receive the validated snapshot. This
changes when browser code loads, not consent or server rules.

## api-version-contract

An API version is a stable agreement about URLs, inputs and outputs. Version-one
aliases reuse the legacy views so permissions and explicit sending safeguards
remain identical. Old clients keep working; no deprecation deadline is implied.
OpenAPI is a source contract, generated offline with pinned drf-spectacular and
served as reviewed JSON. It is not permission to bypass CSRF, owner checks or
consent, and it contains no live user records. Operational ingestion paths are
kept separate. Custom response objects marked extensible are not fully typed yet.

## job-full-text-search

SQLite FTS5 is a derived word index over job text, with database triggers keeping
it in sync even for bulk updates. The original jobs remain authoritative. Quoted
literal terms and SQL parameters prevent user search text becoming executable
query syntax. Weighted BM25 ranks keyword relevance; skill-match scores remain
separate. The additive index can be rebuilt or removed without discarding jobs.
Performance and known-title relevance must be measured on actual listings before
claiming production acceptance. No profile/private-document data is indexed.

Job full-text search uses one parameterized FTS join for the result set. Repeating a MATCH subquery for each matching job causes broad searches to rescan the same index; the query-plan regression guards against that without changing relevance weights.

## private-safe-pwa

A web app manifest lets compatible browsers offer standalone installation. A
service worker supplies a generic offline navigation message after an online
visit. Its cache is an explicit allowlist of public fallback assets, never APIs,
credentials, profiles or private documents. Offline actions are not queued.
Worker updates remove only earlier Ajiri public caches; a retirement worker must
be served at the original URL to unregister safely during rollback. Browser tests
check installability, offline privacy and completion of asynchronous retirement.
Phone installation remains a separate manual check, not a Lighthouse PWA badge.

## managed-application-pilot

Account security email being enabled does not authorize sending an application.
A separate disabled-by-default route permits only one verified owner and an exact
inactive synthetic job/recipient. Document approval, per-application permission and
dispatch are separate actions. The existing shared ledger freezes one handoff and
receipt; duplicate requests read it rather than sending twice. The final boundary
rechecks owner/configuration eligibility. Inactive pilot jobs stay out of normal
browsing and matching, while only their allowlisted owner may prepare/review them.
## public-job-contract

Public job publication is an explicit, default-off feature. Anonymous pages contain
only active, non-scam listing facts and never profile, match or application data.
Fixed-origin canonical links prevent request-host poisoning. Missing source facts
omit structured metadata instead of inventing dates, salary, location or expiry.
Sitemaps are stable and paginated; robots instructions do not replace authentication.
See `../../docs/PUBLIC_JOBS.md` for the test integration and rollout conditions.
## job-freshness-evidence

A feed retrieval is not proof a vacancy is still open. Publication evidence keeps
an explicit future closing date or time-limited source confirmation. The same
read-time rule protects browsing, alerts and application preparation, so a delayed
archive task cannot expose expired vacancies. Scheduled ingestion and match sweeps
also archive expired evidence without deleting jobs or historical applications.
Employer email verification is separate from staff review of the organisation and
listing. Staff must record a reason and review the current revision; employers
cannot approve themselves. New schema is additive; old rows gain no inferred proof.
See `../../docs/JOB_TRUST_AND_FRESHNESS.md` for rollout and the approved scope.

## browser-database-isolation

Browser acceptance uses a private temporary SQLite file. This gives threaded HTTP
requests independent connections, rather than sharing one in-memory connection.
The test runner removes the database afterwards; normal unit-test discovery keeps
Django's default setup. Development and production databases are never copied.

## saved-search-windows

A saved query belongs to one account and does not grant email consent. Both
channel frequencies default off. Daily windows close at the next Nairobi midnight;
weekly windows close at midnight seven days later. The matching sweep collects
in-app results only, after the saved choice, up to 50 current vacancies per window.
Missed intervals coalesce; expired, scam or unverified jobs never enter results.
Revision claims serialize edits with collection. Edits reset future windows and
keep old match evidence separate. Removing a search stops its future collection.

Email integration is deliberately memory-only: exact-address consent, verification,
shared daily quotas, idempotency and final transport rechecks are tested without
Brevo/SMTP. The test-capture constant cannot be opened by production environment
configuration. Production email frequency is a preference, not an active transport.
Private preferences/results are included in verified owner exports and cascade
with their account; shared settled delivery accounting survives preference removal.

## synthetic-payment-reconciliation

The offline payment lab accepts only synthetic IDs and a memory gateway. A server
catalogue controls the example price; callbacks and client labels grant nothing.
Only matching authoritative test evidence can commit a receipt and capability.
An unknown initiation is not retried; duplicate decisions reuse its identity.
Receipt reuse, stale evidence, expiry and refunds fail closed while browsing,
applying and existing documents remain free. Memory locks and injected write
failures demonstrate the contract, not durable provider integration. The lab has
no production caller, migrations, credentials or network adapter. See repository
docs/PAYMENTS_TEST_CONTRACT.md for outstanding sandbox/commercial prerequisites.

## queue-reconciliation-contract

A queue carries only an owner and exact application authorization identifier.
Dispatch reloads current permission/documents and reuses the shared delivery key;
redelivery must never invent a retry or repeat uncertain provider IO. A crash can
lose acknowledgement even when the provider accepted a message, so receipt
reconciliation comes before any retry. The inline test executor is default closed,
has no production caller and proves neither broker durability nor worker hosting.
See repository docs/QUEUE_TEST_INTEGRATION.md for activation prerequisites and
the difference between a queue acknowledgement and actual delivery evidence.

## application-progress-evidence

Personal progress is an owner's report, separate from immutable document approval,
sending authorization and provider receipts. A revision-checked update changes
only the private stage/note/time. It cannot submit an application or infer an
employer decision. Legacy sent rows without receipts remain unverified; provider
acceptance is not inbox delivery, and an unknown receipt requires reconciliation.
The shared client cache lets a later server receipt replace a progress response.
See repository docs/APPLICATION_PIPELINE.md for defaults, rollback and release status.


## prepare-before-sending-activation

Preparing an application is separate from enabling its delivery transport. The
owner-only synthetic preparation flag allows selecting an approved CV, reviewing
and approving a saved package, and recording the exact email authorization while
APPLICATION_EMAIL_ENABLED remains False. Dispatch checks the sending flag again
and cannot reserve budget or call the provider merely because preparation is on.
Both switches default off; the existing exact owner and verified mailbox policy
still applies. The owner personally completes approvals; feature approval is not
personal permission. Turning preparation off preserves saved documents and reviews.
See jobs/application_dispatch.py and docs/MANAGED_APPLICATION_PILOT.md at repo root.


## reasoned-job-moderation

A scam signal hides a listing until an authorized staff member reviews one exact
version and records a reason. The decision keeps actor/time and before/after audit
evidence; an old form cannot overwrite a later decision. Clearing a flag does not
change publication or deadline evidence, so expired or archived jobs remain hidden.
SQLite first claims its writer inside the transaction before reading the reviewed
state; contention is an explicit retry/check-history result. Admin flags and audit
records are read-only outside this workflow. See jobs/moderation.py, jobs/admin.py
and the repo-root docs/JOB_MODERATION.md. No personal application is adjudicated.


## analytics-test-contract

A default-off memory fixture tests independent analytics choice and coarse
allowlisted event counts before any live collection is designed. It accepts no
payload attributes or production transport. Synthetic channel/time/policy records
are not durable real consent. Revocation stops subsequent counts. No SDK, endpoint
or production instrumentation is present. See jobs/analytics_test_contract.py and
the repo-root docs/ANALYTICS_TEST_CONTRACT.md for the remaining privacy decisions.


## scanner-test-contract

A memory-only synthetic quarantine tests the order of bounded content validation,
owner isolation and correlated scan results. It accepts only a fake scanner and
never changes real upload/download routes. Old scan results cannot release replaced
or removed bytes; unavailable/unknown results stay blocked. This is not an actual
malware engine, private filesystem, durable audit or production protection. See
profiles/scanning_test_contract.py and repo-root docs/SCANNER_TEST_CONTRACT.md.
# Fixture restoration and storage rehearsal

## fixture-safe-profile-signal

Normal account creation creates its profile on the same database alias. Raw fixture
restoration supplies related rows itself, so the signal must not invent a second
profile or reset saved preferences. See profiles/signals.py and its fixture tests.

## isolated-postgres-data-rehearsal

A disposable synthetic PostgreSQL database can test model data, relationships and
private document portability without changing production. Full datetime precision
matters for approval evidence. Creating current-model tables proves neither historical
migration compatibility nor a hosting cutover; those need separate verified work.

## interrupted-synthetic-storage-copy

The isolated PostgreSQL lab injects an exception inside a fixture import, checks
that every target row rolled back, then retries and compares canonical values.
Its media copy reuses only bytes with matching hashes and stops on changed or
extraneous destination files instead of overwriting them. This tests controlled
interruption/retry with synthetic data, not a host crash or production cutover.
See ../../scripts/storage_rehearsal.py and ../../docs/STORAGE_MIGRATION_REHEARSAL.md.

## isolated-queue-broker-rehearsal

A real broker can redeliver a task after a worker exits before acknowledgement.
The task must keep the original authorization identity and resolve its durable
receipt before another handoff. The isolated ../../scripts/queue_broker_rehearsal.py lab
captures provider IO and tests that boundary; it does not create a hosted worker
or prove broker durability. See ../../docs/QUEUE_BROKER_REHEARSAL.md.
The restarted worker now recovers the expired lease itself; the harness makes no
manual lease-restoration call. This still tests worker-process recovery only,
with the same running disposable broker and durable application receipt.
The optional broker-restart mode pauses at an explicit synthetic marker, allowing
only the separately labelled test broker to be killed/restarted. Its run identity
must change and AOF must use always-fsync before receipt reuse is accepted. This
proves a broker-process restart with retained test storage, not host-loss recovery.
The uncertain-handoff mode exits inside the captured transport, before settlement.
Redelivery must return the original reserved receipt without another handoff; a
reserved receipt is unresolved evidence, never a delivery-success claim.

## isolated-scanner-engine-rehearsal

The real ClamAV binary can test a custom signature for harmless generated bytes
without scanning private uploads or loading vendor malware definitions. An unmatched
fixture is clean only relative to that one test signature; a missing database or
unknown exit is unavailable, never clean. The pinned, offline, bounded container
accepts no file paths and is removed on completion/timeout. This is not production
malware protection. See ../../scripts/scanner_engine_rehearsal.py and
../../docs/SCANNER_ENGINE_REHEARSAL.md.

## application-review-next-step

After approving the latest saved email package, focus moves to its separate email-plan
heading above the long document previews. A return button at the bottom brings keyboard
users back to those controls. Loading reviews never fetches a plan or records permission
automatically; historical revisions have no permission controls. The owner still reviews
the exact plan, checks its unchecked box and records authorization separately from sending.
See ../../ajiri-frontend/src/components/ApplicationPackageReview.jsx.

## public-showcase-journey

Anonymous visitors can learn the CV workflow without accessing private APIs.
Signed-in users keep the jobs landing screen; About provides the same public guide.
A separate employer guide explains human review and expiry without publishing jobs.
Static introductions must disclose pilot limitations rather than imply live sending
or guaranteed vacancies. Public navigation never grants private route/API access.

## general-account-security-email

Account verification and password reset may use the existing Brevo HTTPS adapter
for active account owners through a separate default-off switch. The original
owner pilot remains independent. Both paths reserve the same Nairobi-day account
and global budgets and persist a receipt before provider handoff. Duplicate IDs
reuse receipts; uncertain handoffs are never automatically retried. The general
transport checks current account activity, mailbox, delivery mode and switches
again immediately before sending, and rejects attachments, reply overrides and
extra recipients. Runtime configuration requires HTTPS links and valid provider
configuration; console output is never security-link delivery. Provider acceptance
is not inbox evidence. See ../../docs/BACKEND_ACTIVATION_CHECKLIST.md.

## admin-job-browsing

The Jobs admin singleton controls only authenticated supplemental browsing. It
starts off; the retired environment enable flag is ignored. Force-off overrides
cached values. Optional reads fail closed and expire within sixty seconds. A
superuser change and its actor/old/new audit record commit in one transaction.
Admin permits no add/delete of settings and no audit edits.

`../jobs/feed_display.py` applies the named inclusive fourteen-day posted-date
window, excluding null/future dates. `../jobs/freshness.py` still controls
applications, alerts, saved-search collection and public pages. Skill scores
describe relevance, not availability; supplemental rows create no notifications.
The additive migration preserves jobs, publication data, private files and search
triggers, creating only the settings/audit tables and a disabled singleton.

`../config/admin_site.py` shares hashed login counters across workers using the
existing proxy policy and best-effort DRF throttling; storage failures deny login.
The configurable private admin segment defaults to admin/; choosing another
makes the old route 404. Secure production cookie defaults stay in place. See
the maintenance entry point for backup, quota, activation and rollback procedures.

## unverified-feed-display

Browse visibility is separate from vacancy eligibility. The default-off
Admin browsing control allows labelled feed discovery only in the
authenticated list/detail API. It never supplies jobs to alerts, saved searches,
application preparation, sending, employer publication or public vacancy pages.
A source link is for checking evidence, not proof that applications are open.
No publication records are rewritten. Known closed or scam-flagged rows stay hidden.

## responsive-navigation

The header keeps the brand and theme/menu controls in fixed grid positions.
Below 1100 pixels, the menu opens as a full-width column. Medium desktop widths
give navigation its own row; wide screens use one row with enough room for every
signed-in link and logout. Labels stay whole and controls retain 44-pixel targets.
Real-browser tests check guest/member layouts from 320 to 1843 pixels, including
overflow, overlapping targets and menu visibility. Navigation never changes API
authorization or feature eligibility.

## myjobmag-expiry-evidence

MyJobMag's configured XML feed supplies `expiryDate`; feedparser exposes it as
`expirydate`. Nonempty observed values are RFC timestamps with an explicit GMT
zone. The source's structured JobPosting metadata uses the same expiry calendar
date in three inspected examples, although its end-of-day instant differs. The
preparation helper keeps the exact feed instant; it never invents an end of day.
Only the MyJobMag source name and its own HTTP(S) host can use this additional
contract. Missing, malformed, zone-less, unknown-zone and `-0000` timestamps stay
unverified. Existing explicit ISO deadline fields keep their priority, including
failure on a nonempty invalid canonical field. Description prose is never parsed.

The helper has no production caller. The publisher permits automatic advert
durations, so neither this field nor the same publisher's validThrough alone
establishes an employer's application deadline. Do not wire it into deadline()
or record() without a confirmed closing-deadline source contract. Existing
archive, employer-evidence, closed-state, earlier-deadline, scam, inactivity and
24-hour RSS confirmation rules remain authoritative. A future source expiry is
not accepted closing evidence or a guarantee of authenticity or availability.
See `../jobs/feed_deadlines.py`, `../jobs/test_feed_deadlines.py` and the dated
source survey in `../../docs/JOB_FEED_DISPLAY_OPTIONS.md`.

## dependency-graph-refresh

A dependency PR changes library versions, not only version labels. Two separately
passing PRs can conflict when combined: Celery5.7 requires dateutil2.9.0.post0,
so dateutil3 cannot be forced into that graph. Install the actual pinned files in
an isolated environment, run pip check and the full suites, retain security fixes
when combining lockfiles, and regenerate committed frontend assets last. Report
production-only and development audit findings separately without dismissing either.
Repository dependency pins do not establish the installed production environment.

## explainable-skill-matching

Job detail compares the authenticated owner's saved skill IDs with the role's
listed skill IDs. Matched and missing labels explain the existing rounded overlap
percentage; missing labels mean absent from the profile, not proven lack of skill.
No listed job skills and no saved profile skills have distinct messages. Candidates
can correct skills through the existing profile editor. These are relevance labels,
not qualification assessments, hiring predictions or evidence that a vacancy is open.
The 70% threshold controls match alerts only. Browsing and application preparation
retain the existing independent availability and document-approval gates.

The detail-only explanation adds no writes, inferred preferences, telemetry or
third-party processing. Responses retain private/no-store headers and use only the
requesting owner's profile. Revert source and matching frontend assets together;
this slice has no database migration or new activation switch.

## eslint-glob-security

ESLint uses config-array's glob matcher to decide which files receive correctness
checks. Its current dependency ranges still select vulnerable minimatch 10, so
scoped npm overrides select patched 11.0.5 for ESLint and config-array. Node 24.19 meets
the patched matcher's supported runtime requirement. Real ESLint tests verify that
source extensions, nested paths and dotfiles still receive checks, JSX still parses,
and generated/dependency files stay excluded on Windows and Linux. A passing npm
audit alone would not prove that the linter still checks the intended source.

This affects development tooling, not application permissions or user data. Remove
the temporary override when a reviewed upstream dependency range selects a patched
matcher itself. Revert the manifest and lockfile together on rollback; never force
an incompatible graph with npm audit --force or weaken lint rules to obtain a pass.

## private-recovery-capacity

The next private backup needs room for its completed SQLite/media/erasure snapshot
and its transfer ZIP at the same time. Shared-host filesystem free space is not
the account's quota. `private_recovery_plan` accepts freshly measured account quota
and usage in bytes, then measures database/journal and private-file sizes without
opening SQLite, copying documents, pruning files or changing permissions. It allows
tar/ZIP metadata, compression expansion and a default 16 MiB operating reserve.
The erasure ledger estimate includes all regular files conservatively; it does not
change which entries the real backup is allowed to include.

A successful estimate is not a backup, scheduler run, integrity check or restore.
Recheck quota and changing inputs under the paused-writer release window, then run
the existing complete backup, independent off-server hash check and isolated restore.
The plan excludes a newly created virtualenv archive by default; include a measured
upper allowance for additional snapshot artifacts explicitly. Runtime rollback still
needs its separate verification. Insufficient reserve returns a failure without
deleting anything. Retention remains report-only; resolve capacity before activation.

## ajiri-original-vacancies

Ajiri publishes original employer-submitted vacancies after the existing independent
organisation and listing reviews. Each reviewed role keeps its own stable Ajiri URL;
the employer's official application destination is separate. Publisher identity is
derived from the employer publication record, so an external feed's source label
cannot claim to be an Ajiri original. Current email verification, employer authority,
future closing date, no-applicant-fee checks and withdrawal remain required.

The employer UI retains a UUID submission decision while a request fails or its
outcome is unknown. Repeating that ID with the same owner and normalized details
returns the existing draft (200); a new decision creates a draft (201). Reusing an
ID with different details/ownership returns a generic conflict (409). No automatic
retry, approval, publication, email or new user consent follows from this ID. Legacy
clients may omit it; historical drafts keep null IDs without invented decisions.
Separate posting decisions retain distinct identities, including legitimate roles
sharing an application portal; staff still review content and authority.

The read-only original_source_readiness command reports aggregate eligible roles,
employers and pending queues against the 50-role/10-employer pilot targets. It cannot
claim readiness with freshness enforcement disabled and never creates inventory.
Actual employer participation, independent review and a consented usability pilot
remain live acceptance gates. The former three-external-feed target was superseded
by Michael's13November original-source direction; RSS remains supplemental.

The nullable jobs.0018 field preserves existing drafts, review relationships and job
search triggers. Apply it while writers/web are paused before activating new code.
Production rollback keeps the additive column, decision IDs and new employer records;
reverse-migration tests are disposable rehearsals, not instructions to discard IDs.

## normalized-vacancy-filters

County, work arrangement and minimum required experience are explicit vacancy
facts supplied by the employer and shown to the independent reviewer. We never
guess them from a location string, prose, skills or a candidate's personal traits.
Old jobs and drafts keep null (not stated); experience0 means explicitly no prior
experience required, while null is unknown. County names come from the official
47-county list at https://kdsp.devolution.go.ke/counties. The backend's
jobs/vacancy_metadata.json is the single vocabulary also bundled by the frontend;
it requires no runtime metadata download. Whole-year inputs are bounded0–80 as a
technical validation limit, not an age/eligibility rule or hiring prediction.

An explicitly chosen county/work arrangement excludes unstated facts. A maximum
required-experience filter includes only stated minimum requirements at or below
that number, including zero. Without that filter, unknowns remain browseable.
The70% alert threshold never restricts browsing or preparation. Existing freshness,
scam review and owner controls still determine eligibility independently.

URL filters, mobile forms, saved preferences and due-window matching use the same
query fields. Saving retains zero and all chosen bounds; clearing stores null.
It does not grant email consent, activate transport or infer a candidate outcome.
Optimistic saved-search revisions and employer retry keys retain their existing
owner boundaries. Employer keys compare these explicit facts as part of the same
submission intent. Independent review copies the facts without inferring defaults.

jobs.0019 adds nullable columns to Job, EmployerJobDraft and SavedSearch while
preserving legacy values and all three SQLite search triggers. Production order
remains a consistent private backup/off-server isolated restore, paused writers
and web, additive migration, preservation checks, then code activation. Production
rollback retains the columns and new writes; reverse tests use disposable data.

## owner-recommendation-choices

Suggestions are a private view of currently eligible roles, ordered by the same
listed-skill overlap used by existing scores. There is no minimum score cutoff:
the70% rule remains an alert threshold. Explicit county/work/experience filters
use the existing JobFilter contract. Unknown skill metadata still scores0.

A candidate may dismiss a role from this suggestions view and restore it later.
The choice belongs to the authenticated owner, not an employer. It never changes
the shared job, browsing/preparation eligibility, an existing application, saved
search criteria, notification preferences or sending authority. Restoring an
expired role does not make it eligible. Only owned dismissal history remains
visible after expiry; new choices require a currently eligible role. With freshness
enforcement off, new suggestions/choices fail closed.

Revision checks prevent a stale or repeated request from overwriting a newer
choice. The first explicit choice starts from revision0. SQLite obtains the
writer slot before creation/update; a database lock returns a generic503, not an
unchecked replay. A failed UI request requires an explicit authoritative owner
read before another mutation is enabled. No mutation retries automatically.
The existing scoped owner-preference throttle budget is reused.

jobs.0020 adds only the RecommendationChoice table and unique(owner, job) relation.
No historical choice or consent is inferred. Owner erasure cascades this private
preference; the shared Job remains protected. Verified-owner export includes the
choice and its job context, excluding other owners' choices. Actual erasure still
requires the prepared signed journal and all existing verified-request guards.
Migration order is private recovery, paused writers/web, additive migration, then
activation. Production rollback retains the table/new choices; reverse tests are
disposable rehearsals, not instructions to delete personal preferences.

## private-shortlist-and-follow-up

Saved jobs are private references owned by the authenticated candidate. A new
reference requires a role already visible under the existing browse rules. A
supplemental listing remains unverified; saving never makes it eligible for
preparation, matching, alerts or publication. Owned references may remain after
expiry with an explicit availability warning and a validated source URL. The
shared Job is protected and its eligibility is always evaluated independently.

PUT is an explicit idempotent save: unique(owner, job) and the SQLite writer claim
retain one row and the original saved date across retries. DELETE affects only
the owner's reference; repeating it is harmless. Reads are owner-scoped, paginated
and private/no-store. Mutations use the existing owner-preference throttle budget.
No arbitrary external URL, application creation or sending payload is accepted.

Application progress reuses its existing private notes, personal stage and
optimistic revision. The new optional follow_up_at is a planning date displayed
in My applications, not a scheduled email/device notification or evidence of
submission/employer review. The local picker is converted to an explicit instant;
an explicit null clears it, while omission by an older client preserves it.
Progress changes cannot clear an unknown delivery receipt or alter approved
CV/letter bytes. Sending retains its independent exact-document authorization.

Verified-owner export includes owned saved references and job context; application
dates are exported with existing application fields. Erasure cascades these private
rows while preserving shared jobs/other owners and all prepared-journal guards.
jobs.0021 adds SavedJob and a nullable Application date, preserving legacy values,
document paths/bytes and search triggers. Production order remains verified private
recovery, paused writers/web, reviewed additive migration and preservation, then
activation. Code rollback retains added columns/tables and new personal choices;
reverse tests use only disposable data.

## vacancy-pilot-readiness

The original-source readiness command reports aggregate inventory, current switches
and whether general account-security mail configuration validates. It never sends
mail, creates tokens or changes records. A configured service does not establish
inbox delivery. One eligible employer role meets the first inventory milestone;
it does not meet the larger50-role/10-employer target or prove independent private
pilot evidence. Configuration errors report only a safe state, never their values.
See `jobs/management/commands/original_source_readiness.py` and the root operating
guide `../../docs/EMPLOYER_REVIEW_PLAN.md`.

## general-application-email

General application mail has its own default-off switch in addition to existing
application and general account transport gates. The exact reviewed documents,
recipient, subject, body and reply address remain bound to an immutable personal
authorization. The shared service claims its durable receipt before handoff. The
transport rechecks current verified mailbox, vacancy evidence, policy, approval,
expiry and actual file bytes immediately before one provider call. Existing
receipts reconcile even after switches are off. Unknown outcomes cannot be retried
automatically; an explicit retry remains limited to existing definite-failure rules.

## general-alert-email

Match email uses a separate default-off GENERAL_ALERT_EMAIL_ENABLED switch, the
existing alert switch and the reviewed general account transport configuration.
It requires active users, exact verified addresses, current explicit consent
predating the notification, a score of at least 70 and current vacancy evidence.
In-app choice remains independent. A bounded operator batch shares the existing
global/alert receipt ledger; any existing receipt blocks another provider call.
Consent, freshness, mailbox and switches are checked again at handoff. Unsubscribe
links require confirmation. No automated retry or live scheduler is installed.

## general-saved-search-email

The separately default-off saved-search dispatcher uses existing durable daily or
weekly windows. Saving a search never grants consent. Real HTTPS delivery requires
current explicit consent covering the window, a verified address, current search
revision/frequency and fresh job evidence. Each match is linked to the shared
notification receipt, so overlapping searches and ordinary match alerts cannot
repeat a provider handoff. A crash before recording the match link reconciles the
already durable notification receipt. Quota/unknown outcomes never rewind a window
or automatically retry the provider. No live scheduler is activated.

## deferred-private-query-cache

Public screens do not use the private server-data cache. Load its provider only
for a signed-in session. Each account transition (including another tab's storage
event) mounts a new keyed provider and clears/cancels the old cache on unmount.
This keeps private rows out of the next account and removes unused cache code from
initial login/register downloads. Existing JWT cookies, token interceptors, read
retry limits and explicit mutation behavior are unchanged. A failed lazy download
uses the existing page recovery boundary; it must not retry a user mutation.
Frontend source is `../ajiri-frontend/src/components/PrivateQueryProvider.jsx`
(relative to the backend root).

## bounded-delivery-continuation

Manual email commands examine a bounded page, including rows currently ineligible.
A signed opaque continuation records the last examined ID and initial upper ID;
new inserts wait for the next fresh pass. Saved-search cursors also bind the search
and revision. Cursors do not grant consent or authorize sending. Resume explicitly
with --cursor; restart without it to reconsider earlier rows. Receipt, consent,
freshness and budget checks still run at handoff. No automatic scheduler is added.

## durable-delivery-queue

The disabled-by-default outbox stores target references, not recipients or documents.
Application authorization, notification and saved-search revision/window identities
are deduplicated before publishing. The broker carries only a task UUID. Conditional
three-minute leases allow at most three execution claims; expired exhausted leases
become dead letters. A stale lease token cannot settle a replacement worker's task.
Every worker reuses existing delivery receipts before new external IO. Reserved or
unknown receipts require reconciliation, never an automatic provider retry. Operator
commands inspect aggregate counts and explicitly publish/recover/reconcile bounded
work. No producer, periodic schedule or hosted worker is activated by this code.


## private-certificate-evidence

Optional owner-only supporting PDF evidence lives separately from CV drafts and
immutable approvals. Uploads are disabled by default. A saved certification UUID
and exact workspace revision are required; replacements/removals also need the
current evidence UUID and hash. A conditional workspace write serializes quotas
(five active files, 20 MiB total, 5 MiB per PDF), including quarantine states.
Fresh UUID paths contain no original names. Unscanned evidence cannot download.
Explicit confirmed removal precedes removing a certification entry. Database
rollback retains old bytes; committed replacement/removal cleans only that file.
Exports, verified erasure inventories and private backups include evidence.
Orphan audit is report-only. No qualification verification or employer sharing
is implied. New routes remain inactive pending scanner and capacity acceptance.
The CV builder offers evidence controls only for saved certifications and only
when the owner evidence endpoint is available. The panel binds writes to the
saved CV revision and the displayed evidence identity. It refreshes the list
before any retry after an uncertain outcome. The server still checks the current
scan verdict and file integrity on every private download.

## local-malware-scanning

The optional ClamD adapter transfers bounded bytes only over a Unix socket or
loopback, after checking an explicitly reviewed engine/version and signature age.
A single ten-second deadline bounds both connections; errors, malformed replies,
limits, stale signatures and missing configuration fail closed without retries.
The engine stays disabled until deployment limits, UTC and supported engine
versions have been independently verified. A clean hash is not a qualification
claim. Certificate scan claims settle only the same unchanged row and claim.
Legacy uploaded CVs receive no assumed clean status: enabling scanning checks
those exact bytes before download. Existing generated immutable approvals are
not rewritten or silently rescanned. Real engine/resource acceptance is separate
from synthetic protocol tests. PRIVATE_UPLOADS_SUSPENDED can stop new private
uploads while preserving existing files and recovery copies.


## queue-account-privacy

Account exports include only the owner's durable outbox metadata, excluding
internal deduplication and lease tokens. Cross-owner or missing-owner task
references block privacy operations before files or account records change.
Verified erasure also requires every related task to be explicitly reconciled
to succeeded or dead; pending, uncertain, running and blocked work cannot vanish
through account removal. Terminal task records retain pseudonymous settlement
with existing SET_NULL relations after verified owner erasure. No worker, provider
retry, task state change or account erasure is triggered by these checks.

## postgres-bootstrap-candidate

The PostgreSQL candidate keeps original SQLite history intact. An isolated lab
generates a separate target migration graph from current models, checks state
equivalence and applies that graph normally on a new database. No fake migration
markers or raw model-table creation substitute for actual target migration work.
A native literal-prefix search candidate uses bound terms and a functional GIN
index; SQLite retains its existing FTS5 implementation. Actual data, relationship,
private-byte and search-membership comparisons are required before a production
bootstrap/hosting decision. Local graph generation alone is not target acceptance.

## current-outbox-rehearsal

The current outbox lab publishes actual durable task IDs to isolated Redis and
runs the registered Celery worker in separate processes. Synthetic provider IO is
captured only after the usual eligibility, document and shared reservation checks.
Hard crashes test receipt reuse and explicit lease recovery for applications,
alerts and saved searches. A fresh logical broker database/private SQLite/media
restore is distinguished from host-loss or hosted-service recovery. The lab is
never imported by production and enables no producer, worker or periodic schedule.

## private-storage-boundary

Private document workflows use bounded reads and immutable byte fingerprints,
without requiring a filesystem path or asking storage for a public URL. Local
backends keep traversal/link checks; reviewed pathless backends must bind reads
and cleanup to explicit private namespaces and immutable object versions. Changed
or uncertain outcomes fail closed or retain bytes for reconciliation. Export,
signed erasure journals and resumed private copying preserve those identities.
Local journal format1 remains valid; pathless format2 records captured versions
and permits only their remaining cleanup after an interruption. Switching storage
requires reviewed journal mapping and independent private recovery. The S3/Moto
adapter and its dependencies are isolated synthetic lab code, never a selected
production provider or evidence of hosted-service acceptance.

## development-tool-security

A clean package audit is only one signal: upstream advisories may describe fixes
before a registry audit reports them. Pin reviewed patch versions, preserve the
locked graph and test the application with synthetic data before rebuilding public
assets. Vite is a local development tool; deploy only its static output. Dependency
updates never authorize transport activation, authentication rewrites or public
private-file access. See ../../docs/archive/MAINTENANCE_REVIEW_2026-11-20.md for evidence.

## cv-import-extraction

A seeker can start their profile from an existing CV. The upload is validated and
scanned as before, then its text is read on our own server (pypdf for PDF,
python-docx for DOCX) and mapped onto the CV builder schema by rules: contact
patterns, section headings, date ranges and the shared skill vocabulary. Nothing
is sent to an outside service. The mapping is only a proposal: the seeker reviews
and edits every field before anything is saved, uncertain fields are listed for
review, entries that fail the builder's validators are dropped with a warning
rather than guessed, and the raw extracted text is never stored. Legacy .doc files
and scanned image PDFs have no readable text; the seeker is told so and can build
the profile from scratch. Extraction is bounded by pages, characters and time.

## skill-dictionary

CV import and vacancy ingestion share one skill vocabulary, so "MS Excel" on a CV
and "Excel" in a vacancy become the same Skill and the match score stays honest.
Aliases map to canonical names; unknown skills from a seeker's own list are kept
but bounded. Free-text scanning skips short or common-word aliases ("go", "word")
that would create false matches. Extend the vocabulary in one place, with a test.

## profile-first-onboarding

A seeker builds a minimal profile before browsing jobs, because matching scores
jobs against it and an empty profile only ever sees zero-match lists. Ready means a
name, a location, a headline and at least three skills; the API reports what is
missing so the client can send the seeker to onboarding. The seeker either imports
a CV (see #cv-import-extraction) or starts from scratch, reviews the fields, then
confirms once: the same reviewed content fills the profile and the CV builder draft
so they start in agreement. The first completion time is kept even if the seeker
later removes fields, so it records when onboarding happened rather than whether
the profile is complete today.

## combined-recovery-rehearsal

A recovery checkpoint must cover the database, private object bytes, signed
erasure ledger and broker messages together. The synthetic lab stops source
writers before copying those resources and stops the whole source stack before
creating independent target containers. It interrupts recovery after database
import, during object copying and before worker activation. A restored worker
must reuse existing delivery receipts, retain uncertain outcomes for explicit
reconciliation and consume pending messages without duplicate handoffs or shared
budget reservations. Object versions can change during copying; approved hashes
must remain exact, and unresolved erasure identities require separate review.

The operator uses labelled disposable Docker resources, no host mounts or exposed
ports, invalid synthetic recipients and captured transports. This demonstrates
fresh-container recovery on one engine, not physical host or regional durability.
See `../../scripts/combined_recovery_rehearsal.py` and
`../../scripts/run_combined_recovery.py`. Production gates remain independent.
