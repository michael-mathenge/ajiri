# Runs the browser suites CI's "browser" job runs, against the committed frontend_build/.
# Run before pushing changes to browser_tests/ or the frontend:  .\scripts\run_browser_tests.ps1
# see docs/CONCEPTS.md#browser-acceptance
$ErrorActionPreference = 'Stop'

$backend = Resolve-Path (Join-Path $PSScriptRoot '..')
$python  = Join-Path $backend '.venv\Scripts\python.exe'

Push-Location $backend
try {
    # A Playwright release expects one exact Chromium build. Re-syncing both on every run
    # stops a stale local copy failing to launch, which once left journey changes
    # tested only in CI. Both steps are no-ops when already current.
    & $python -m pip install -q -r requirements-browser.txt
    if ($LASTEXITCODE -ne 0) { throw 'Installing requirements-browser.txt failed' }
    & $python -m playwright install chromium
    if ($LASTEXITCODE -ne 0) { throw 'Installing Playwright Chromium failed' }

    $env:DEBUG = 'True'
    $env:PYTHON_DOTENV_DISABLED = '1'
    $env:REAL_EMAIL_ENABLED = 'False'

    # Lighthouse budgets are calibrated on Node 24.19 (as in CI); other versions fail
    # by design, so that suite only runs when 24.19 is available.
    # see docs/CONCEPTS.md#accessibility-performance-budgets
    $labels = @('browser_tests.journey')
    $node = if ($env:NODE_BINARY) { $env:NODE_BINARY } else { (Get-Command node -ErrorAction SilentlyContinue).Source }
    if ($node -and ((& $node --version) -like 'v24.19.*')) {
        $labels += 'browser_tests.performance'
    } else {
        Write-Warning 'Node 24.19 not found (set NODE_BINARY to use one); skipping browser_tests.performance. CI still runs it.'
    }

    & $python manage.py test @labels --noinput
    if ($LASTEXITCODE -ne 0) { throw 'Browser tests failed' }
} finally {
    Pop-Location
}
