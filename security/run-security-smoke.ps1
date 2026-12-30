$ErrorActionPreference = "Stop"
function Get-HttpStatusCode {
    param(
        [Parameter(Mandatory)]
        [string]$Uri,

        [hashtable]$Headers
    )

    $request = @{
        Uri = $Uri
        Method = "Get"
        UseBasicParsing = $true
        ErrorAction = "Stop"
    }

    if ($Headers) {
        $request.Headers = $Headers
    }

    try {
        $response = Invoke-WebRequest @request
        return [int]$response.StatusCode
    }
    catch {
        if ($null -ne $_.Exception.Response) {
            return [int]$_.Exception.Response.StatusCode
        }

        throw
    }
}
$base = if ($env:BASE_URL) { $env:BASE_URL } else { "http://localhost:8000" }
if (-not $env:DEMO_USER_TOKEN -or -not $env:SECOND_DEMO_USER_TOKEN) { throw "Set both synthetic demo tokens in the environment." }

Write-Host "1. Unauthenticated access must be rejected"
$status = Get-HttpStatusCode -Uri "$base/api/jobs/00000000-0000-0000-0000-000000000000"

if ($status -ne 401) {
    throw "Expected 401, got $status"
}
Write-Host "2. User A creates a job; User B must not read it"
$headersA = @{ Authorization = "Bearer $env:DEMO_USER_TOKEN"; "Idempotency-Key" = [guid]::NewGuid().ToString() }
$job = Invoke-RestMethod -Method Post -Uri "$base/api/generate" -Headers $headersA -ContentType "application/json" -Body '{"prompt":"Synthetic security test content"}'
$headersB = @{ Authorization = "Bearer $env:SECOND_DEMO_USER_TOKEN" }
$status = Get-HttpStatusCode -Uri "$base/api/jobs/$($job.job_id)" -Headers $headersB

if ($status -ne 404) {
    throw "Cross-user access was not denied: HTTP $status"
}

Write-Host "3. Metrics must require a bearer token"
$status = Get-HttpStatusCode -Uri "$base/metrics"

if ($status -ne 401) {
    throw "Expected metrics endpoint to reject unauthenticated access. Got HTTP $status"
}
Write-Host "PASS: authentication, object-level authorization and metrics access checks passed."

Write-Host "4. Repeated authenticated reads must be rate limited"
$rateStatuses = @()
for ($i = 0; $i -lt 65; $i++) {
    $status = Get-HttpStatusCode -Uri "$base/api/jobs/00000000-0000-0000-0000-000000000000" -Headers $headersB
    $rateStatuses += $status
}
if ($rateStatuses -notcontains 429) { throw "Expected at least one 429 response from the per-user rate limiter." }

Write-Host "5. Check frontend assets for hard-coded localhost origins and obvious credential literals"
.\security\check-frontend-bundle.ps1
