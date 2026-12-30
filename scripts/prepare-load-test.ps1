$ErrorActionPreference = "Stop"
$vars = @{}
Get-Content ".env" | ForEach-Object {
    if ($_ -match '^([^#=]+)=(.*)$') { $vars[$matches[1]] = $matches[2] }
}
$admin = $vars["POSTGRES_USER"]
$db = $vars["POSTGRES_DB"]
if (-not $admin -or -not $db) { throw "Database administrator settings missing from .env." }
Write-Warning "This updates only synthetic demo-user credits. Do not run while other jobs are active."
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U $admin -d $db -c "UPDATE users SET credits_balance = 1000, credits_reserved = 0 WHERE email IN ('demo@example.test', 'demo2@example.test');"
if ($LASTEXITCODE -ne 0) { throw "Could not prepare synthetic test credits." }
Write-Host "Synthetic demo users now have 1000 credits each."
