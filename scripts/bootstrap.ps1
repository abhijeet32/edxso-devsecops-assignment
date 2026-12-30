$ErrorActionPreference = "Stop"
function New-Token {
    $bytes = New-Object byte[] 32
    $rng = New-Object System.Security.Cryptography.RNGCryptoServiceProvider
    $rng.GetBytes($bytes)
    $rng.Dispose()
    return ([BitConverter]::ToString($bytes).Replace("-", "").ToLowerInvariant())
}
$newFile = -not (Test-Path ".env")
if ($newFile) {
    Copy-Item ".env.example" ".env"
    $adminPassword = New-Token
    $runtimePassword = New-Token
    $content = Get-Content ".env" -Raw
    $content = $content.Replace("replace-with-a-long-random-admin-password", $adminPassword)
    $content = $content.Replace("replace-with-a-long-random-runtime-password", $runtimePassword)
    $content = $content.Replace("replace-with-random-demo-user-token", (New-Token))
    $content = $content.Replace("replace-with-random-second-user-token", (New-Token))
    $content = $content.Replace("replace-with-random-metrics-token", (New-Token))
    $content = $content.Replace("replace-with-random-grafana-password", (New-Token))
    Set-Content ".env" $content -Encoding ascii
} else {
    Write-Host "Existing .env preserved. Existing PostgreSQL admin credentials are not rotated."
    $content = Get-Content ".env" -Raw
    $defaults = @{
        APP_DB_USER = "edxso_runtime"
        APP_DB_PASSWORD = (New-Token)
        DEMO_USER_TOKEN = (New-Token)
        SECOND_DEMO_USER_TOKEN = (New-Token)
        METRICS_TOKEN = (New-Token)
        GRAFANA_ADMIN_USER = "admin"
        GRAFANA_ADMIN_PASSWORD = (New-Token)
        RATE_LIMIT_REQUESTS = "60"
        RATE_LIMIT_WINDOW_SECONDS = "60"
        METRICS_ENABLED = "true"
    }
    foreach ($key in $defaults.Keys) {
        if ($content -notmatch "(?m)^$key=") { $content += "`r`n$key=$($defaults[$key])" }
        elseif ($content -match "(?m)^$key=replace-with") {
            $content = [regex]::Replace($content, "(?m)^$key=.*$", "$key=$($defaults[$key])")
        }
    }
    Set-Content ".env" $content -Encoding ascii
    $appPassword = (Get-Content ".env" | Where-Object { $_ -match '^APP_DB_PASSWORD=' } | Select-Object -First 1) -replace '^APP_DB_PASSWORD=', ''
    $dbName = (Get-Content ".env" | Where-Object { $_ -match '^POSTGRES_DB=' } | Select-Object -First 1) -replace '^POSTGRES_DB=', ''
    $appUser = (Get-Content ".env" | Where-Object { $_ -match '^APP_DB_USER=' } | Select-Object -First 1) -replace '^APP_DB_USER=', ''
    $databaseUrl = "postgresql+psycopg://$appUser`:$appPassword@db:5432/$dbName"
    if ($content -match '(?m)^DATABASE_URL=') {
        $content = [regex]::Replace($content, '(?m)^DATABASE_URL=.*$', "DATABASE_URL=$databaseUrl")
    } else { $content += "`r`nDATABASE_URL=$databaseUrl" }
    Set-Content ".env" $content -Encoding ascii
}
$metrics = (Get-Content ".env" | Where-Object { $_ -match '^METRICS_TOKEN=' } | Select-Object -First 1) -replace '^METRICS_TOKEN=', ''
if (-not $metrics -or $metrics -match 'replace-with') { throw "METRICS_TOKEN is not configured." }
Set-Content -Path "monitoring/prometheus/metrics-token" -Value $metrics -NoNewline -Encoding ascii
Write-Host "Local credentials configured. .env and metrics-token are excluded from Git."
