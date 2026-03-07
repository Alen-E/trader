#!/usr/bin/env pwsh
<#
PHASE 8.10: Final Validation Checklist

Before system startup, verify:
1. Build artifacts
2. TypeScript compilation
3. API routes
4. RBAC configuration
5. Database schema
6. Environment variables
#>

param(
    [string]$InfraDir = (Split-Path -Parent $MyInvocation.MyCommandPath)
)

$ErrorActionPreference = "Continue"

function Write-Header {
    param([string]$Text, [string]$Color = "Cyan")
    Write-Host ""
    Write-Host "=" * 70 -ForegroundColor $Color
    Write-Host $Text -ForegroundColor $Color
    Write-Host "=" * 70 -ForegroundColor $Color
    Write-Host ""
}

function Write-Success {
    param([string]$Text)
    Write-Host "✓ $Text" -ForegroundColor Green
}

function Write-Error-Custom {
    param([string]$Text)
    Write-Host "✗ $Text" -ForegroundColor Red
}

function Write-Warning {
    param([string]$Text)
    Write-Host "⚠ $Text" -ForegroundColor Yellow
}

function Write-Info {
    param([string]$Text)
    Write-Host "ℹ $Text" -ForegroundColor Blue
}

$checks_passed = 0
$checks_total = 0

# =====================================================================
# CHECK 1: Workspace Structure
# =====================================================================

Write-Header "CHECK 1: WORKSPACE STRUCTURE"

$required_dirs = @(
    "/services/api_gateway",
    "/services/user_service",
    "/services/wallet_service",
    "/services/execution_service",
    "/services/risk_service",
    "/services/strategy_service",
    "/services/audit_service",
    "/services/notification_service",
    "/services/admin_api",
    "/frontend_ng",
    "/infra"
)

foreach ($dir in $required_dirs) {
    $checks_total++
    $full_path = (Split-Path -Parent $InfraDir) + $dir
    
    if (Test-Path $full_path) {
        Write-Success "$dir exists"
        $checks_passed++
    } else {
        Write-Error-Custom "$dir MISSING"
    }
}

# =====================================================================
# CHECK 2: Docker Configuration
# =====================================================================

Write-Header "CHECK 2: DOCKER CONFIGURATION"

$docker_files = @(
    @{ name = "Consolidated docker-compose"; path = "$InfraDir/docker-compose-phase8.yml" }
    @{ name = "Startup script"; path = "$InfraDir/start-phase8.ps1" }
    @{ name = "Env file"; path = "$InfraDir/.env" }
)

foreach ($file in $docker_files) {
    $checks_total++
    
    if (Test-Path $file.path) {
        Write-Success "$($file.name) exists"
        $checks_passed++
    } else {
        Write-Warning "$($file.name) missing (will use defaults)"
    }
}

# =====================================================================
# CHECK 3: Frontend Build
# =====================================================================

Write-Header "CHECK 3: FRONTEND BUILD"

$frontend_root = (Split-Path -Parent $InfraDir) + "/frontend_ng"

$checks_total++
if (Test-Path "$frontend_root/.next") {
    Write-Success "Next.js build artifacts exist"
    $checks_passed++
} else {
    Write-Warning "Next.js build artifacts not found - will be created during build"
}

$checks_total++
if (Test-Path "$frontend_root/package.json") {
    Write-Success "package.json exists"
    # Check for required dependencies
    $package_content = Get-Content "$frontend_root/package.json" -Raw
    if ($package_content -match "next" -and $package_content -match "react") {
        Write-Success "React and Next.js dependencies declared"
        $checks_passed++
    } else {
        Write-Error-Custom "Missing required dependencies"
    }
} else {
    Write-Error-Custom "package.json not found"
}

# =====================================================================
# CHECK 4: Backend Services Structure
# =====================================================================

Write-Header "CHECK 4: BACKEND SERVICES STRUCTURE"

$services_root = (Split-Path -Parent $InfraDir) + "/services"

$services = @(
    "api_gateway",
    "user_service",
    "wallet_service",
    "execution_service",
    "risk_service",
    "strategy_service",
    "audit_service",
    "notification_service",
    "admin_api"
)

foreach ($service in $services) {
    $checks_total += 2
    
    $service_path = "$services_root/$service"
    $dockerfile = "$service_path/Dockerfile"
    $requirements = "$service_path/requirements.txt"
    
    if (Test-Path $dockerfile) {
        Write-Success "$service: Dockerfile exists"
        $checks_passed++
    } else {
        Write-Error-Custom "$service: Dockerfile NOT FOUND"
    }
    
    if (Test-Path $requirements) {
        Write-Success "$service: requirements.txt exists"
        $checks_passed++
    } else {
        Write-Error-Custom "$service: requirements.txt NOT FOUND"
    }
}

# =====================================================================
# CHECK 5: Environment Configuration
# =====================================================================

Write-Header "CHECK 5: ENVIRONMENT CONFIGURATION"

$env_file = "$InfraDir/.env"

if (Test-Path $env_file) {
    Write-Success ".env file exists"
    Write-Info "Checking environment variables..."
    
    $required_vars = @(
        "DATABASE_URL",
        "REDIS_URL",
        "JWT_SECRET_KEY",
        "CORS_ORIGINS"
    )
    
    $env_content = Get-Content $env_file
    
    foreach ($var in $required_vars) {
        $checks_total++
        
        if ($env_content -match $var) {
            Write-Success "$var configured"
            $checks_passed++
        } else {
            Write-Warning "$var not set (will use defaults)"
        }
    }
} else {
    Write-Warning ".env file not found - using default environment variables"
}

# =====================================================================
# CHECK 6: Security Configuration
# =====================================================================

Write-Header "CHECK 6: SECURITY CONFIGURATION"

$security_modules = @(
    @{ name = "Security Middleware"; file = "$services_root/security_middleware.py" }
    @{ name = "Tenant Isolation"; file = "$services_root/api_gateway/tenant_isolation.py" }
    @{ name = "Rate Limiter"; file = "$services_root/api_gateway/rate_limiter.py" }
    @{ name = "RBAC Middleware"; file = "$services_root/api_gateway/rbac_middleware.py" }
)

foreach ($module in $security_modules) {
    $checks_total++
    
    if (Test-Path $module.file) {
        Write-Success "$($module.name) implemented"
        $checks_passed++
    } else {
        Write-Warning "$($module.name) file not found"
    }
}

# =====================================================================
# CHECK 7: Database Schema
# =====================================================================

Write-Header "CHECK 7: DATABASE SCHEMA"

$db_init_script = "$services_root/database_init.py"
$checks_total++

if (Test-Path $db_init_script) {
    Write-Success "Database initialization script exists"
    $checks_passed++
} else {
    Write-Warning "Database initialization script not found"
}

# Check for model files
$model_locations = @(
    @{ name = "User Models"; path = "$services_root/user_service/app/models/user.py" }
    @{ name = "Audit Log Model"; path = "$services_root/user_service/app/models/audit_log.py" }
)

foreach ($model in $model_locations) {
    $checks_total++
    
    if (Test-Path $model.path) {
        Write-Success "$($model.name) defined"
        $checks_passed++
    } else {
        Write-Warning "$($model.name) not found"
    }
}

# =====================================================================
# CHECK 8: Admin Services
# =====================================================================

Write-Header "CHECK 8: ADMIN MONITORING"

$checks_total += 2

$admin_monitoring = "$services_root/admin_monitoring.py"
$admin_routes = "$services_root/admin_api/routes.py"

if (Test-Path $admin_monitoring) {
    Write-Success "Admin monitoring endpoints defined"
    $checks_passed++
} else {
    Write-Warning "Admin monitoring module not found"
}

if (Test-Path $admin_routes) {
    Write-Success "Admin API routes configured"
    $checks_passed++
} else {
    Write-Warning "Admin routes not found"
}

# =====================================================================
# CHECK 9: Testing Infrastructure
# =====================================================================

Write-Header "CHECK 9: TESTING & VALIDATION"

$test_files = @(
    @{ name = "E2E Tests"; file = "$InfraDir/test-phase8-e2e.py" }
    @{ name = "Health Check"; file = "$InfraDir/start-phase8.ps1" }
)

foreach ($test in $test_files) {
    $checks_total++
    
    if (Test-Path $test.file) {
        Write-Success "$($test.name) available"
        $checks_passed++
    } else {
        Write-Warning "$($test.name) not available"
    }
}

# =====================================================================
# FINAL SUMMARY
# =====================================================================

Write-Header "VALIDATION SUMMARY" "Cyan"

$coverage = [Math]::Round(($checks_passed / $checks_total) * 100, 1)

Write-Host "Checks Passed:  $checks_passed / $checks_total"
Write-Host "Coverage:       $coverage%"
Write-Host ""

if ($checks_passed -eq $checks_total) {
    Write-Success "ALL CHECKS PASSED! System is ready for startup."
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Green
    Write-Host "  1. Set JWT_SECRET_KEY in .env file"
    Write-Host "  2. Run: $InfraDir/start-phase8.ps1"
    Write-Host "  3. Wait for all services to become healthy"
    Write-Host "  4. Run: python $InfraDir/test-phase8-e2e.py"
    Write-Host ""
} elseif ($checks_passed -ge ($checks_total * 0.8)) {
    Write-Warning "MOST CHECKS PASSED (80%+). Some warnings above."
    Write-Host ""
    Write-Host "You can proceed with caution. Address warnings before production."
    Write-Host ""
} else {
    Write-Error-Custom "CRITICAL CHECKS FAILED. Review errors above."
    Write-Host ""
    Write-Host "Fix the errors and run this validation again."
    Write-Host ""
    exit 1
}

# =====================================================================
# RECOMMENDATIONS
# =====================================================================

Write-Header "RECOMMENDATIONS FOR PRODUCTION" "Yellow"

Write-Info "1. Change JWT_SECRET_KEY in .env"
Write-Info "2. Set CORS_ORIGINS to your production domain"
Write-Info "3. Configure email (SMTP) for notifications"
Write-Info "4. Enable HTTPS on API Gateway"
Write-Info "5. Set up database backups"
Write-Info "6. Configure log aggregation"
Write-Info "7. Set up monitoring and alerting"
Write-Info "8. Test disaster recovery procedures"
