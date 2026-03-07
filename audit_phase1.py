#!/usr/bin/env python3
"""
AUTH.MD IMPLEMENTATION - PHASE 1: FULL CODEBASE AUDIT
Scans entire repository for configuration issues
"""

import os
import json
import re
from pathlib import Path

class AuditReport:
    def __init__(self):
        self.issues = []
        self.warnings = []
        self.info = []
        
    def add_issue(self, title, description, severity="CRITICAL"):
        self.issues.append({
            "title": title,
            "description": description,
            "severity": severity
        })
        
    def add_warning(self, title, description):
        self.warnings.append({
            "title": title,
            "description": description
        })
        
    def add_info(self, message):
        self.info.append(message)
        
    def report(self):
        print("\n" + "="*80)
        print("PHASE 1: FULL CODEBASE AUDIT REPORT")
        print("="*80)
        
        if self.issues:
            print(f"\n🔴 CRITICAL ISSUES ({len(self.issues)}):")
            for issue in self.issues:
                print(f"\n   [{issue['severity']}] {issue['title']}")
                print(f"   → {issue['description']}")
        
        if self.warnings:
            print(f"\n🟡 WARNINGS ({len(self.warnings)}):")
            for warning in self.warnings:
                print(f"\n   {warning['title']}")
                print(f"   → {warning['description']}")
        
        if self.info:
            print(f"\n🟢 INFO ({len(self.info)}):")
            for inf in self.info[:10]:  # Show first 10
                print(f"   ✓ {inf}")
        
        print("\n" + "="*80)
        return len(self.issues) == 0

report = AuditReport()

# Check 1: JWT Secret
print("Checking JWT configuration...")
env_file = Path("services/user_service/.env")
if env_file.exists():
    content = env_file.read_text()
    if "your-secret-key-change-in-production" in content:
        report.add_issue(
            "Weak JWT Secret in Production",
            "JWT_SECRET_KEY is a placeholder. Must use a strong, randomly generated key.",
            "CRITICAL"
        )
    else:
        report.add_info("JWT secret is configured")

# Check 2: Database URLs
print("Checking database configuration...")
if "DATABASE_URL" in content:
    if "localhost" in content:
        report.add_warning(
            "Database URL uses localhost",
            "Docker containers cannot reach localhost. Use host.docker.internal or service name."
        )

# Check 3: Service URLs in docker-compose
print("Checking docker-compose for localhost references...")
docker_file = Path("infra/docker-compose.yml")
if docker_file.exists():
    docker_content = docker_file.read_text()
    localhost_refs = re.findall(r'http://localhost:\d+', docker_content)
    if localhost_refs:
        report.add_warning(
            "Localhost references in docker-compose",
            f"Found {len(localhost_refs)} localhost references. Services should use internal DNS."
        )
    else:
        report.add_info("Docker-compose uses proper internal service names")

# Check 4: CORS Configuration
print("Checking CORS configuration...")
main_app = Path("services/user_service/app/main.py")
if main_app.exists():
    if "allow_origins=[\"*\"]" in main_app.read_text():
        report.add_warning(
            "CORS allows all origins",
            "Production should restrict CORS to specific frontend domain"
        )
    else:
        report.add_info("CORS is properly configured")

# Check 5: Auth Routes
print("Checking auth routes...")
auth_routes = Path("services/user_service/app/routes/auth.py")
if auth_routes.exists():
    auth_content = auth_routes.read_text()
    required_endpoints = [
        ("/register", "POST"),
        ("/login", "POST"),
        ("/refresh", "POST"),
        ("/me", "GET"),
    ]
    for endpoint, method in required_endpoints:
        if endpoint in auth_content:
            report.add_info(f"Auth endpoint exists: {method} {endpoint}")
        else:
            report.add_issue(
                f"Missing auth endpoint",
                f"{method} {endpoint} not found in auth routes"
            )

# Check 6: Frontend API configuration
print("Checking frontend API configuration...")
api_file = Path("frontend_ng/lib/api.ts")
if api_file.exists():
    api_content = api_file.read_text()
    if "9000" in api_content:
        report.add_info("Frontend configured to use port 9000 for auth")
    
    if "axios" in api_content and "Authorization" in api_content:
        report.add_info("Frontend has JWT interceptor configured")

# Check 7: User model
print("Checking user model...")
user_model = Path("services/user_service/app/models/user.py")
if user_model.exists():
    user_content = user_model.read_text()
    required_fields = ["email", "password_hash", "role", "created_at", "user_id"]
    for field in required_fields:
        if field in user_content:
            report.add_info(f"User model has field: {field}")

# Check 8: Password hashing
print("Checking password hashing...")
auth_file = Path("services/user_service/app/auth/jwt.py")
if auth_file.exists():
    auth_content = auth_file.read_text()
    if "bcrypt" in auth_content or "argon2" in auth_content:
        report.add_info("Password hashing library imported")
    else:
        report.add_warning(
            "Password hashing library not found",
            "Should use bcrypt or argon2 for password hashing"
        )

# Check 9: Requirements.txt
print("Checking dependencies...")
req_file = Path("services/user_service/requirements.txt")
if req_file.exists():
    req_content = req_file.read_text()
    required_packages = ["sqlalchemy", "fastapi", "pydantic", "PyJWT"]
    for pkg in required_packages:
        if pkg.lower() in req_content.lower():
            report.add_info(f"Dependency installed: {pkg}")

# Check 10: Protected routes
print("Checking protected routes...")
if auth_file.exists():
    if "verify_jwt_token" in auth_content:
        report.add_info("JWT verification function exists")

print("\n" + "="*80)
all_good = report.report()
print("="*80)

if not all_good:
    print("\n⚠️  AUDIT FOUND ISSUES - See details above")
    print("Continue to Phase 2 after fixes are applied.")
else:
    print("\n✅ AUDIT PASSED - System ready for Phase 2")
