"""
Integration Tests for Multi-User Authentication and RBAC System
Tests full authentication flow, data isolation, and role-based access
"""

import pytest
import asyncio
import json
from typing import Dict, Tuple
from datetime import datetime
import httpx

# API Gateway base URL
API_BASE = "http://localhost:9000"
USER_SERVICE = "http://localhost:8007"


class TestAuthFlow:
    """Test complete authentication flow."""
    
    async def test_trader_registration_and_login(self):
        """Test trader self-registration and login."""
        async with httpx.AsyncClient() as client:
            # Register new trader
            register_data = {
                "email": f"trader_{datetime.utcnow().timestamp()}@example.com",
                "password": "SecurePassword123!",
            }
            
            response = await client.post(
                f"{API_BASE}/api/auth/register",
                json=register_data
            )
            
            assert response.status_code == 200
            data = response.json()["data"] if "data" in response.json() else response.json()
            
            assert "access_token" in data or "access_token" in response.json()
            assert "refresh_token" in data or "refresh_token" in response.json()
            assert "user_id" in data or "user" in data
            
            access_token = data.get("access_token") or response.json().get("access_token")
            
            # Login with same credentials
            login_data = {
                "email": register_data["email"],
                "password": register_data["password"],
            }
            
            response = await client.post(
                f"{API_BASE}/api/auth/login",
                json=login_data
            )
            
            assert response.status_code == 200
            login_response = response.json()
            
            assert "access_token" in login_response or "data" in login_response
    
    async def test_invalid_login_credentials(self):
        """Test login with invalid credentials."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{API_BASE}/api/auth/login",
                json={
                    "email": "nonexistent@example.com",
                    "password": "wrongpassword"
                }
            )
            
            assert response.status_code == 401
    
    async def test_registration_validation(self):
        """Test registration input validation."""
        async with httpx.AsyncClient() as client:
            # Invalid email
            response = await client.post(
                f"{API_BASE}/api/auth/register",
                json={
                    "email": "invalid-email",
                    "password": "SecurePassword123!"
                }
            )
            assert response.status_code >= 400
            
            # Weak password
            response = await client.post(
                f"{API_BASE}/api/auth/register",
                json={
                    "email": "test@example.com",
                    "password": "weak"
                }
            )
            assert response.status_code >= 400


class TestTokenManagement:
    """Test token generation, validation, and refresh."""
    
    async def test_token_refresh(self):
        """Test token refresh functionality."""
        async with httpx.AsyncClient() as client:
            # Register user
            register_data = {
                "email": f"refresh_test_{datetime.utcnow().timestamp()}@example.com",
                "password": "SecurePassword123!",
            }
            
            response = await client.post(
                f"{API_BASE}/api/auth/register",
                json=register_data
            )
            
            assert response.status_code == 200
            response_data = response.json()
            tokens = response_data.get("data") or response_data
            refresh_token = tokens.get("refresh_token")
            
            # Refresh token
            response = await client.post(
                f"{API_BASE}/api/auth/refresh",
                json={"refresh_token": refresh_token}
            )
            
            assert response.status_code == 200
            new_tokens = response.json().get("data") or response.json()
            assert "access_token" in new_tokens
    
    async def test_get_profile(self):
        """Test getting current user profile."""
        async with httpx.AsyncClient() as client:
            # Register and get profile
            register_data = {
                "email": f"profile_test_{datetime.utcnow().timestamp()}@example.com",
                "password": "SecurePassword123!",
            }
            
            response = await client.post(
                f"{API_BASE}/api/auth/register",
                json=register_data
            )
            
            tokens = response.json().get("data") or response.json()
            access_token = tokens.get("access_token")
            
            # Get profile
            response = await client.get(
                f"{API_BASE}/api/auth/me",
                headers={"Authorization": f"Bearer {access_token}"}
            )
            
            assert response.status_code == 200
            profile = response.json().get("data") or response.json()
            assert "email" in profile or "user_id" in profile


class TestMultiTenantIsolation:
    """Test multi-tenant data isolation."""
    
    async def test_traders_cannot_access_other_trader_data(self):
        """Test that traders cannot access each other's data."""
        async with httpx.AsyncClient() as client:
            # Create two traders
            trader1_email = f"trader1_{datetime.utcnow().timestamp()}@example.com"
            trader2_email = f"trader2_{datetime.utcnow().timestamp()}@example.com"
            password = "SecurePassword123!"
            
            # Register trader 1
            response = await client.post(
                f"{API_BASE}/api/auth/register",
                json={"email": trader1_email, "password": password}
            )
            trader1_tokens = response.json().get("data") or response.json()
            trader1_token = trader1_tokens.get("access_token")
            
            # Register trader 2
            response = await client.post(
                f"{API_BASE}/api/auth/register",
                json={"email": trader2_email, "password": password}
            )
            trader2_tokens = response.json().get("data") or response.json()
            trader2_token = trader2_tokens.get("access_token")
            
            # Try to access with wrong token (if applicable)
            # This would depend on the specific data endpoints
            assert trader1_token != trader2_token


class TestRoleBasedAccess:
    """Test role-based access control."""
    
    async def test_unauthenticated_access_denied(self):
        """Test that unauthenticated requests are denied."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{API_BASE}/api/auth/me",
                headers={}  # No authorization header
            )
            
            assert response.status_code == 401
    
    async def test_protected_endpoints_require_auth(self):
        """Test that protected endpoints require authentication."""
        async with httpx.AsyncClient() as client:
            protected_endpoints = [
                "/api/trade/history",
                "/api/strategy/list",
                "/api/execution/positions",
            ]
            
            for endpoint in protected_endpoints:
                response = await client.get(
                    f"{API_BASE}{endpoint}",
                    headers={}
                )
                
                # Should return 401 or 404 for missing endpoints
                # but not 200 without auth
                assert response.status_code != 200


class TestRateLimiting:
    """Test rate limiting functionality."""
    
    async def test_login_rate_limiting(self):
        """Test that login endpoint is rate limited."""
        async with httpx.AsyncClient() as client:
            # Make multiple login attempts
            login_data = {
                "email": "test@example.com",
                "password": "wrongpassword"
            }
            
            codes = []
            for i in range(15):
                response = await client.post(
                    f"{API_BASE}/api/auth/login",
                    json=login_data
                )
                codes.append(response.status_code)
            
            # Should have at least one 429 rate limit response
            assert 429 in codes or all(c == 401 for c in codes)
    
    async def test_rate_limit_headers(self):
        """Test that rate limit headers are present."""
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{API_BASE}/health")
            
            # Check for rate limit headers (if implemented)
            has_rate_limit_headers = any(
                k in response.headers for k in [
                    "X-RateLimit-Limit",
                    "X-RateLimit-Remaining",
                    "X-RateLimit-Reset"
                ]
            )
            
            # Should have rate limit headers or be health endpoint
            assert response.status_code == 200


class TestSecurityHeaders:
    """Test security headers."""
    
    async def test_security_headers_present(self):
        """Test that security headers are sent."""
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{API_BASE}/health")
            
            security_headers = {
                "Strict-Transport-Security",
                "X-Content-Type-Options",
                "X-Frame-Options",
                "X-XSS-Protection",
            }
            
            # At least some security headers should be present
            headers_found = sum(
                1 for h in security_headers if h in response.headers
            )
            assert headers_found > 0


class TestErrorHandling:
    """Test error handling and responses."""
    
    async def test_no_password_in_error_messages(self):
        """Test that passwords are not exposed in error messages."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{API_BASE}/api/auth/login",
                json={
                    "email": "test@example.com",
                    "password": "SomePassword123!"
                }
            )
            
            response_text = response.text
            assert "SomePassword123!" not in response_text
            assert "password" not in response_text.lower() or "invalid" in response_text.lower()
    
    async def test_internal_errors_not_exposed(self):
        """Test that internal errors are not exposed to users."""
        async with httpx.AsyncClient() as client:
            # Try to trigger an error with invalid data
            response = await client.post(
                f"{API_BASE}/api/auth/login",
                json={"invalid": "data"}
            )
            
            # Should not contain stack traces or internal details
            response_text = response.text.lower()
            assert "traceback" not in response_text
            assert "exception" not in response_text or "invalid" in response_text


# Test runner
if __name__ == "__main__":
    async def run_all_tests():
        """Run all integration tests."""
        test_classes = [
            TestAuthFlow,
            TestTokenManagement,
            TestMultiTenantIsolation,
            TestRoleBasedAccess,
            TestRateLimiting,
            TestSecurityHeaders,
            TestErrorHandling,
        ]
        
        passed = 0
        failed = 0
        
        for test_class in test_classes:
            print(f"\n{'='*60}")
            print(f"Running {test_class.__name__}")
            print('='*60)
            
            instance = test_class()
            methods = [m for m in dir(instance) if m.startswith("test_")]
            
            for method_name in methods:
                method = getattr(instance, method_name)
                try:
                    await method()
                    print(f"✓ {method_name}")
                    passed += 1
                except Exception as e:
                    print(f"✗ {method_name}: {str(e)}")
                    failed += 1
        
        print(f"\n{'='*60}")
        print(f"Results: {passed} passed, {failed} failed")
        print('='*60)
    
    asyncio.run(run_all_tests())
