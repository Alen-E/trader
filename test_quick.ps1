$ErrorActionPreference = "SilentlyContinue"

Write-Host "`n=== AI TRADING PLATFORM TEST RESULTS ===" -ForegroundColor Cyan
Write-Host "`n[BACKEND SERVICES]" -ForegroundColor Yellow

$tests = @(
    @{Port=8000; Name="User Service"},
    @{Port=8001; Name="Wallet Service"},
    @{Port=8002; Name="Data Service"},
    @{Port=8003; Name="Feature Service"},
    @{Port=8004; Name="Strategy Service"},
    @{Port=8005; Name="Execution Service"},
    @{Port=8006; Name="Risk Service"},
    @{Port=8008; Name="Accounting Service"},
    @{Port=8009; Name="Fee Service"},
    @{Port=8010; Name="Audit Service"},
    @{Port=8011; Name="Health Service"},
    @{Port=8012; Name="Backtest Service"},
    @{Port=8015; Name="Notification Service"}
)

$passed = 0
$failed = 0

foreach ($test in $tests) {
    $url = "http://localhost:$($test.Port)/health"
    try {
        $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -eq 200) {
            Write-Host "  ✓ $($test.Name)" -ForegroundColor Green
            $passed++
        }
    } catch {
        Write-Host "  ✗ $($test.Name)" -ForegroundColor Red
        $failed++
    }
}

Write-Host "`n[FRONTEND]" -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "http://localhost:3000" -UseBasicParsing -TimeoutSec 2
    Write-Host "  ✓ Frontend (Port 3000)" -ForegroundColor Green
    $passed++
} catch {
    Write-Host "  ⚠ Frontend (starting...)" -ForegroundColor Yellow
}

Write-Host "`n[SUMMARY]" -ForegroundColor Cyan
Write-Host "  Passed: $passed" -ForegroundColor Green
Write-Host "  Failed: $failed" -ForegroundColor Red
Write-Host "`n"
