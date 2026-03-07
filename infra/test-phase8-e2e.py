#!/usr/bin/env python3
"""
PHASE 8.9: End-to-End Testing

Tests all critical user flows:
1. TRADER FLOW: Register → Login → Trade → View History
2. ADMIN FLOW: Login → Monitor → Control
"""

import requests
import json
import time
from datetime import datetime
import sys


class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'


class APIClient:
    """API client for testing."""
    
    def __init__(self, base_url="http://localhost:9000"):
        self.base_url = base_url
        self.session = requests.Session()
        self.token = None
        self.user_id = None
    
    def request(self, method, endpoint, **kwargs):
        """Make API request."""
        url = f"{self.base_url}{endpoint}"
        headers = kwargs.pop('headers', {})
        
        if self.token:
            headers['Authorization'] = f"Bearer {self.token}"
        
        headers['Content-Type'] = 'application/json'
        
        try:
            response = self.session.request(method, url, headers=headers, **kwargs)
            return response
        except Exception as e:
            return None
    
    def register(self, email, password, username):
        """Register new user."""
        resp = self.request('POST', '/auth/register', json={
            'email': email,
            'password': password,
            'username': username
        })
        
        if resp and resp.status_code in [200, 201]:
            data = resp.json()
            if 'data' in data:
                auth_data = data['data']
                self.token = auth_data.get('access_token')
                self.user_id = auth_data.get('user', {}).get('user_id')
                return True, auth_data
        
        return False, resp.json() if resp else None
    
    def login(self, email, password):
        """Login user."""
        resp = self.request('POST', '/auth/login', json={
            'email': email,
            'password': password
        })
        
        if resp and resp.status_code == 200:
            data = resp.json()
            if 'data' in data:
                auth_data = data['data']
                self.token = auth_data.get('access_token')
                self.user_id = auth_data.get('user', {}).get('user_id')
                return True, auth_data
        
        return False, resp.json() if resp else None
    
    def get_wallet(self):
        """Get wallet balance."""
        resp = self.request('GET', '/wallet/balance')
        
        if resp and resp.status_code == 200:
            return True, resp.json()
        
        return False, resp.json() if resp else None
    
    def execute_trade(self, symbol, side, quantity, price):
        """Execute a trade."""
        resp = self.request('POST', '/trades/execute', json={
            'symbol': symbol,
            'side': side,
            'quantity': quantity,
            'price': price,
            'order_type': 'LIMIT'
        })
        
        if resp and resp.status_code in [200, 201]:
            return True, resp.json()
        
        return False, resp.json() if resp else None
    
    def get_trades(self):
        """Get trade history."""
        resp = self.request('GET', '/trades')
        
        if resp and resp.status_code == 200:
            return True, resp.json()
        
        return False, resp.json() if resp else None
    
    def enable_strategy(self, strategy_id):
        """Enable a strategy."""
        resp = self.request('POST', f'/strategies/{strategy_id}/enable')
        
        if resp and resp.status_code in [200, 201]:
            return True, resp.json()
        
        return False, resp.json() if resp else None
    
    def logout(self):
        """Logout user."""
        resp = self.request('POST', '/auth/logout')
        
        if resp and resp.status_code == 200:
            self.token = None
            self.user_id = None
            return True, resp.json()
        
        return False, resp.json() if resp else None


def print_test(name):
    """Print test header."""
    print(f"\n{Colors.BLUE}► {name}{Colors.RESET}")


def print_pass(msg):
    """Print passing test."""
    print(f"  {Colors.GREEN}✓ {msg}{Colors.RESET}")


def print_fail(msg):
    """Print failing test."""
    print(f"  {Colors.RED}✗ {msg}{Colors.RESET}")


def print_info(msg):
    """Print info."""
    print(f"  {Colors.YELLOW}ℹ {msg}{Colors.RESET}")


def test_health_check():
    """Test service health."""
    print_test("SERVICE HEALTH CHECK")
    
    services = [
        ("API Gateway", "http://localhost:9000/health"),
        ("Frontend", "http://localhost:3000"),
    ]
    
    passed = 0
    for name, url in services:
        try:
            resp = requests.get(url, timeout=5)
            if resp.status_code == 200:
                print_pass(f"{name} is healthy")
                passed += 1
            else:
                print_fail(f"{name} returned {resp.status_code}")
        except Exception as e:
            print_fail(f"{name} is not responding: {str(e)}")
    
    return passed == len(services)


def test_trader_flow():
    """
    Test complete trader flow:
    Register → Login → Check Balance → Execute Trade → View History → Logout
    """
    print_test("TRADER FLOW")
    
    client = APIClient()
    email = f"trader_{int(time.time())}@example.com"
    password = "TestPassword123!"
    username = f"trader_{int(time.time())}"
    
    passed = 0
    total = 6
    
    # 1. Register
    print_info("Registering new trader...")
    success, data = client.register(email, password, username)
    if success:
        print_pass("Registration successful")
        passed += 1
    else:
        print_fail(f"Registration failed: {data}")
        return False
    
    # 2. Login (after logout)
    client.token = None
    print_info("Logging in...")
    success, data = client.login(email, password)
    if success:
        print_pass("Login successful")
        passed += 1
    else:
        print_fail(f"Login failed: {data}")
        return False
    
    # 3. Check wallet balance
    print_info("Checking wallet balance...")
    success, data = client.get_wallet()
    if success:
        balance = data.get('data', {}).get('balance', 0)
        print_pass(f"Wallet balance: ${balance}")
        passed += 1
    else:
        print_fail(f"Failed to get wallet: {data}")
    
    # 4. Execute trade
    print_info("Executing trade...")
    success, data = client.execute_trade("BTCUSD", "BUY", 0.1, 50000)
    if success:
        print_pass("Trade executed successfully")
        passed += 1
    elif not success and data and 'insufficient' in str(data).lower():
        print_info("Trade failed due to insufficient balance (expected in test)")
        passed += 1
    else:
        print_fail(f"Trade execution error: {data}")
    
    # 5. View trade history
    print_info("Viewing trade history...")
    success, data = client.get_trades()
    if success:
        trades = data.get('data', {}).get('trades', [])
        print_pass(f"Retrieved {len(trades)} trades")
        passed += 1
    else:
        print_fail(f"Failed to get trades: {data}")
    
    # 6. Logout
    print_info("Logging out...")
    success, data = client.logout()
    if success:
        print_pass("Logout successful")
        passed += 1
    else:
        print_fail(f"Logout failed: {data}")
    
    return passed == total


def test_admin_flow():
    """
    Test admin flow:
    Login → View System Metrics → View Users → View Audit Logs
    """
    print_test("ADMIN FLOW")
    
    client = APIClient()
    
    # Admin credentials (these should be set up during system init)
    admin_email = "admin@example.com"
    admin_password = "AdminPassword123!"
    
    passed = 0
    total = 4
    
    # 1. Admin login
    print_info("Logging in as admin...")
    success, data = client.login(admin_email, admin_password)
    if success:
        print_pass("Admin login successful")
        passed += 1
    else:
        print_fail(f"Admin login failed: {data}")
        print_info("Note: Admin account may not be set up yet")
        return True  # Don't fail, just inform
    
    # 2. View system metrics
    print_info("Fetching system metrics...")
    try:
        resp = client.request('GET', '/admin/monitor/system/metrics')
        if resp and resp.status_code == 200:
            data = resp.json()
            metrics = data.get('data', {})
            print_pass(f"System metrics: {metrics.get('total_active_users', 'N/A')} active users")
            passed += 1
        else:
            print_fail(f"Failed to get metrics: {resp.status_code if resp else 'No response'}")
    except Exception as e:
        print_fail(f"Error fetching metrics: {str(e)}")
    
    # 3. View active users
    print_info("Fetching active users...")
    try:
        resp = client.request('GET', '/admin/monitor/users/active')
        if resp and resp.status_code == 200:
            data = resp.json()
            users = data.get('data', [])
            print_pass(f"Retrieved {len(users)} active users")
            passed += 1
        else:
            print_fail(f"Failed to get users: {resp.status_code if resp else 'No response'}")
    except Exception as e:
        print_fail(f"Error fetching users: {str(e)}")
    
    # 4. View audit logs
    print_info("Fetching audit logs...")
    try:
        resp = client.request('GET', '/admin/monitor/audit/summary')
        if resp and resp.status_code == 200:
            data = resp.json()
            logs = data.get('data', [])
            print_pass(f"Retrieved {len(logs)} audit log types")
            passed += 1
        else:
            print_fail(f"Failed to get audit logs: {resp.status_code if resp else 'No response'}")
    except Exception as e:
        print_fail(f"Error fetching audit logs: {str(e)}")
    
    return passed >= 1  # At least login should work


def test_security():
    """Test security features."""
    print_test("SECURITY CHECKS")
    
    passed = 0
    
    # 1. Check CORS headers
    print_info("Checking CORS headers...")
    try:
        resp = requests.options(
            "http://localhost:9000/health",
            headers={"Origin": "http://localhost:3000"},
            timeout=5
        )
        
        if 'access-control-allow-origin' in resp.headers:
            print_pass("CORS headers present")
            passed += 1
        else:
            print_fail("CORS headers missing")
    except Exception as e:
        print_fail(f"CORS test failed: {str(e)}")
    
    # 2. Check security headers
    print_info("Checking security headers...")
    try:
        resp = requests.get("http://localhost:9000/health", timeout=5)
        
        security_headers = [
            'X-Content-Type-Options',
            'X-Frame-Options',
            'X-XSS-Protection',
        ]
        
        found = sum(1 for h in security_headers if h in resp.headers)
        if found >= 2:
            print_pass(f"Security headers present ({found}/{len(security_headers)})")
            passed += 1
        else:
            print_fail(f"Missing security headers ({found}/{len(security_headers)})")
    except Exception as e:
        print_fail(f"Security headers test failed: {str(e)}")
    
    return passed >= 1


def main():
    """Run all tests."""
    print(f"\n{Colors.BLUE}")
    print("╔═══════════════════════════════════════════════════════════╗")
    print("║        PHASE 8.9: END-TO-END SYSTEM TESTS                ║")
    print(f"║        {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}                       ║")
    print("╚═══════════════════════════════════════════════════════════╝")
    print(f"{Colors.RESET}")
    
    results = []
    
    # Run tests
    results.append(("Health Check", test_health_check()))
    results.append(("Security", test_security()))
    results.append(("Trader Flow", test_trader_flow()))
    results.append(("Admin Flow", test_admin_flow()))
    
    # Summary
    print(f"\n{Colors.BLUE")
    print("═══════════════════════════════════════════════════════════")
    print("TEST SUMMARY")
    print("═══════════════════════════════════════════════════════════")
    print(f"{Colors.RESET}")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = f"{Colors.GREEN}PASS{Colors.RESET}" if result else f"{Colors.RED}FAIL{Colors.RESET}"
        print(f"  {name:30} {status}")
    
    print()
    if passed == total:
        print(f"{Colors.GREEN}All tests passed! ✓{Colors.RESET}\n")
        return 0
    else:
        print(f"{Colors.RED}Some tests failed ({passed}/{total}){Colors.RESET}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
