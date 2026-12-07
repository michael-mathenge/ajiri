# Builds the React app and copies the result into ajiri-backend/frontend_build/,
# which Django serves (see config/urls.py and docs/CONCEPTS.md#spa-fallback-route).
#
# Run from anywhere:  .\scripts\build_frontend.ps1
# Assumes the folder layout  <project>\ajiri-backend  and  <project>\ajiri-frontend.
# Commit the refreshed frontend_build/ afterwards so the server gets it on `git pull`.
$ErrorActionPreference = 'Stop'

$backend  = Resolve-Path (Join-Path $PSScriptRoot '..')
$frontend = Join-Path $backend '..\ajiri-frontend'

if (-not (Test-Path $frontend)) {
    throw "Frontend folder not found at $frontend"
}

Push-Location $frontend
try {
    # npm ci installs exactly what package-lock.json records and never rewrites it;
    # npm install under a different local npm could, making the build differ from CI.
    # see docs/CONCEPTS.md#reproducible-frontend-build
    npm ci
    if ($LASTEXITCODE -ne 0) { throw 'npm ci failed' }
    # Uses .env.production, so the app calls the API at the relative path /api.
    npm run build
    if ($LASTEXITCODE -ne 0) { throw 'npm run build failed' }
} finally {
    Pop-Location
}

$target = Join-Path $backend 'frontend_build'
if (Test-Path $target) { Remove-Item -Recurse -Force $target }
Copy-Item -Recurse (Join-Path $frontend 'dist') $target
# Vite can retain CRLF from an existing Windows checkout in index.html. Mixed
# endings can make Git store it as binary, defeating automatic normalization.
# see docs/CONCEPTS.md#reproducible-frontend-build
$htmlPath = Join-Path $target 'index.html'
$html = [System.IO.File]::ReadAllText($htmlPath)
$html = $html.Replace("`r`n", "`n").Replace("`r", "`n")
[System.IO.File]::WriteAllText($htmlPath, $html, [System.Text.UTF8Encoding]::new($false))
Write-Host "Frontend copied to $target"
