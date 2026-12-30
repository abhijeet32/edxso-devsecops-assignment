$ErrorActionPreference = "Stop"
if (-not (Test-Path ".env")) { throw "Run scripts/bootstrap.ps1 first." }
$vars = @{}
Get-Content ".env" | ForEach-Object {
    if ($_ -match '^([^#=]+)=(.*)$') { $vars[$matches[1]] = $matches[2] }
}
$admin = $vars["POSTGRES_USER"]
$db = $vars["POSTGRES_DB"]
$appUser = $vars["APP_DB_USER"]
$appPassword = $vars["APP_DB_PASSWORD"]
if (-not $admin -or -not $db -or -not $appUser -or -not $appPassword) {
    throw "POSTGRES_USER, POSTGRES_DB, APP_DB_USER and APP_DB_PASSWORD must be set in .env."
}
if ($appPassword -match 'replace-with') { throw "APP_DB_PASSWORD is still a placeholder." }

docker compose up -d db
if ($LASTEXITCODE -ne 0) { throw "Could not start PostgreSQL." }
$exists = docker compose exec -T db psql -At -U $admin -d $db -c "SELECT CASE WHEN EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '$appUser') THEN '1' ELSE '0' END;"

if ($LASTEXITCODE -ne 0) {
    throw "Could not inspect PostgreSQL roles."
}

$exists = (@($exists) -join "").Trim()

if ($exists -eq "1") {
    Write-Host "Runtime role already exists. Updating credentials..."
    $sql = "ALTER ROLE $appUser WITH LOGIN PASSWORD '$appPassword';"
} elseif ($exists -eq "0") {
    Write-Host "Runtime role does not exist. Creating it..."
    $sql = "CREATE ROLE $appUser LOGIN PASSWORD '$appPassword';"
} else {
    throw "Unexpected PostgreSQL role inspection result: '$exists'"
}
$sql += " GRANT CONNECT ON DATABASE $db TO $appUser; GRANT USAGE, CREATE ON SCHEMA public TO $appUser; GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO $appUser; GRANT USAGE, SELECT, UPDATE ON ALL SEQUENCES IN SCHEMA public TO $appUser; ALTER DEFAULT PRIVILEGES FOR ROLE $appUser IN SCHEMA public GRANT SELECT, INSERT, UPDATE ON TABLES TO $appUser; ALTER DEFAULT PRIVILEGES FOR ROLE $appUser IN SCHEMA public GRANT USAGE, SELECT, UPDATE ON SEQUENCES TO $appUser;"
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U $admin -d $db -c $sql
if ($LASTEXITCODE -ne 0) { throw "Could not provision the runtime database role." }
$url = "postgresql+psycopg://$appUser`:$appPassword@db:5432/$db"
$content = Get-Content ".env" -Raw
if ($content -match '(?m)^DATABASE_URL=') {
    $content = [regex]::Replace($content, '(?m)^DATABASE_URL=.*$', "DATABASE_URL=$url")
} else {
    $content += "`r`nDATABASE_URL=$url"
}
Set-Content ".env" $content -Encoding ascii
Write-Host "Least-privilege runtime role provisioned. Restart app services with docker compose up --build -d."
