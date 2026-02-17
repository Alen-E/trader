# Simple test script using PowerShell
$BaseUrl = "http://localhost:8015"
$testsPassed = 0
$testsFailed = 0

Write-Host "=" * 80
Write-Host "NOTIFICATION SERVICE INTEGRATION TEST"
Write-Host "=" * 80

# Test 1: Health Check
Write-Host "`n[TEST 1] Health Check"
Write-Host "-" * 40
try {
    $response = Invoke-RestMethod -Uri "$BaseUrl/health" -Method Get
    Write-Host "✓ Status: $($response.status)"
    Write-Host "✓ Service: $($response.service)"
    Write-Host "✓ Version: $($response.version)"
    $testsPassed++
} catch {
    Write-Host "✗ Health check failed: $_"
    $testsFailed++
}

# Test 2: Create Webhook Notification
Write-Host "`n[TEST 2] Create Webhook Notification"
Write-Host "-" * 40
try {
    $payload = @{
        user_id = 'test_user_001'
        trigger_type = 'deposit_confirmed'
        channel = 'webhook'
        recipient = 'https://example.com/webhook'
        body = 'Your deposit has been confirmed'
        idempotency_key = 'test-deposit-001'
    } | ConvertTo-Json
    
    $response = Invoke-RestMethod -Uri "$BaseUrl/api/notifications/create" -Method Post -Body $payload -ContentType 'application/json'
    Write-Host "✓ Notification ID: $($response.id)"
    Write-Host "✓ Trigger Type: $($response.trigger_type)"
    Write-Host "✓ Channel: $($response.channel)"
    Write-Host "✓ Status: $($response.status)"
    $notifId = $response.id
    $testsPassed++
} catch {
    Write-Host "✗ Create notification failed: $_"
    $testsFailed++
}

# Test 3: Get Notification by ID
Write-Host "`n[TEST 3] Get Notification by ID"
Write-Host "-" * 40
try {
    $response = Invoke-RestMethod -Uri "$BaseUrl/api/notifications/$notifId" -Method Get
    Write-Host "✓ ID: $($response.id)"
    Write-Host "✓ Status: $($response.status)"
    Write-Host "✓ Recipient: $($response.recipient)"
    $testsPassed++
} catch {
    Write-Host "✗ Get notification failed: $_"
    $testsFailed++
}

# Test 4: List User Notifications
Write-Host "`n[TEST 4] List User Notifications"
Write-Host "-" * 40
try {
    $response = Invoke-RestMethod -Uri "$BaseUrl/api/notifications/user/test_user_001" -Method Get
    Write-Host "✓ Count: $($response.count)"
    foreach ($notif in $response.notifications) {
        Write-Host "  - $($notif.trigger_type): $($notif.status)"
    }
    $testsPassed++
} catch {
    Write-Host "✗ List notifications failed: $_"
    $testsFailed++
}

# Test 5: Test Idempotency
Write-Host "`n[TEST 5] Test Idempotency"
Write-Host "-" * 40
try {
    $idempotencyKey = "test-idempotent-$(Get-Random)"
    $payload = @{
        user_id = 'test_user_002'
        trigger_type = 'fee_deducted'
        channel = 'webhook'
        recipient = 'https://example.com/webhook'
        body = 'A fee has been deducted'
        idempotency_key = $idempotencyKey
    } | ConvertTo-Json
    
    # First request
    $response1 = Invoke-RestMethod -Uri "$BaseUrl/api/notifications/create" -Method Post -Body $payload -ContentType 'application/json'
    $id1 = $response1.id
    Write-Host "✓ First request ID: $id1"
    
    # Second request with same idempotency key
    $response2 = Invoke-RestMethod -Uri "$BaseUrl/api/notifications/create" -Method Post -Body $payload -ContentType 'application/json'
    $id2 = $response2.id
    Write-Host "✓ Second request ID: $id2"
    
    if ($id1 -eq $id2) {
        Write-Host "✓ Idempotency working: Same ID returned"
        $testsPassed++
    } else {
        Write-Host "✗ Idempotency failed: Different IDs"
        $testsFailed++
    }
} catch {
    Write-Host "✗ Idempotency test failed: $_"
    $testsFailed++
}

# Test 6: Multiple Notification Types
Write-Host "`n[TEST 6] Create Different Notification Types"
Write-Host "-" * 40
try {
    @(
        @{
            "name" = "Withdrawal"
            "payload" = @{
                user_id = 'test_user_003'
                trigger_type = 'withdrawal_executed'
                channel = 'webhook'
                recipient = 'https://example.com/webhook'
                body = 'Your withdrawal has been executed'
            }
        },
        @{
            "name" = "Trade"
            "payload" = @{
                user_id = 'test_user_003'
                trigger_type = 'trade_completed'
                channel = 'webhook'
                recipient = 'https://example.com/webhook'
                body = 'Your trade has been completed'
            }
        },
        @{
            "name" = "Security Alert"
            "payload" = @{
                user_id = 'test_user_003'
                trigger_type = 'security_alert'
                channel = 'webhook'
                recipient = 'https://example.com/webhook'
                body = 'Security alert: unusual activity detected'
            }
        }
    ) | ForEach-Object {
        $response = Invoke-RestMethod -Uri "$BaseUrl/api/notifications/create" -Method Post -Body ($_.payload | ConvertTo-Json) -ContentType 'application/json'
        Write-Host "✓ $($_.name): $($response.id) [$($response.trigger_type)]"
        $testsPassed++
    }
} catch {
    Write-Host "✗ Notification types test failed: $_"
    $testsFailed++
}

# Summary
Write-Host "`n" + "=" * 80
Write-Host "TEST SUMMARY"
Write-Host "=" * 80
Write-Host "Passed: $testsPassed"
Write-Host "Failed: $testsFailed"
Write-Host "Total: $($testsPassed + $testsFailed)"
if ($testsFailed -eq 0) {
    Write-Host "✓ ALL TESTS PASSED"
} else {
    Write-Host "✗ SOME TESTS FAILED"
}
Write-Host "=" * 80
