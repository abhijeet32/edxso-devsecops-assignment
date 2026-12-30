$ErrorActionPreference = "Stop"
$assets = @("backend/static/index.html", "backend/static/app.js", "backend/static/styles.css")
foreach ($asset in $assets) {
    if (-not (Test-Path $asset)) { throw "Missing frontend asset: $asset" }
    $content = Get-Content $asset -Raw
    if ($content -match 'https?://(localhost|127\.0\.0\.1)(:\d+)?') {
        throw "Hard-coded localhost API origin found in $asset"
    }
    if ($content -match '(?i)(api[_-]?key|secret|password)\s*[:=]\s*["''][^"'']{8,}') {
        throw "Potential hard-coded credential found in $asset"
    }
}
Write-Host "PASS: no hard-coded localhost origin or obvious credential literal in frontend assets."
