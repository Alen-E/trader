"""Comprehensive integration test suite for all services."""

import requests
import json
import time
import sys
from typing import Optional, Dict, List

class ServiceTester:
    """Test runner for all services."""
    
    def __init__(self, notification_url: str = "http://localhost:8015"):
        self.notification_url = notification_url
        self.test_results = []
        self.passed = 0
        self.failed = 0
    
    def log_test(self, name: str, passed: bool, message: str = ""):
        """Log test result."""
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status}: {name}")
        if message:
            print(f"  └─ {message}")
        
        if passed:
            self.passed += 1
        else:
            self.failed += 1
        
        self.test_results.append({
            "name": name,
            "passed": passed,
            "message": message
        })
    
    def test_notification_health(self):
        """Test notification service health."""
        print("\n" + "=" * 80)
        print("NOTIFICATION SERVICE HEALTH CHECK")
        print("=" * 80)
        
        try:
            r = requests.get(f"{self.notification_url}/health", timeout=5)
            if r.status_code == 200:
                data = r.json()
                self.log_test(
                    "Notification Service Health",
                    True,
                    f"Status: {data.get('status')}"
                )
                return True
            else:
                self.log_test(
                    "Notification Service Health",
                    False,
                    f"Status code: {r.status_code}"
                )
                return False
        except Exception as e:
            self.log_test(
                "Notification Service Health",
                False,
                f"Connection error: {str(e)}"
            )
            return False
    
    def test_create_notification(self):
        """Test creating notifications."""
        print("\n" + "=" * 80)
        print("NOTIFICATION CREATION TESTS")
        print("=" * 80)
        
        test_cases = [
            {
                "name": "Deposit Notification",
                "payload": {
                    "user_id": "user_deposit_001",
                    "trigger_type": "deposit_confirmed",
                    "channel": "webhook",
                    "recipient": "https://webhook.example.com/deposit",
                    "body": "Your deposit of $1000 USD has been confirmed",
                    "idempotency_key": "test-deposit-001"
                }
            },
            {
                "name": "Withdrawal Notification",
                "payload": {
                    "user_id": "user_withdraw_001",
                    "trigger_type": "withdrawal_executed",
                    "channel": "webhook",
                    "recipient": "https://webhook.example.com/withdrawal",
                    "body": "Your withdrawal of $500 USD has been executed",
                    "idempotency_key": "test-withdrawal-001"
                }
            },
            {
                "name": "Trade Notification",
                "payload": {
                    "user_id": "user_trade_001",
                    "trigger_type": "trade_completed",
                    "channel": "webhook",
                    "recipient": "https://webhook.example.com/trade",
                    "body": "Your BUY order for 1 BTC at $45000 has completed",
                    "idempotency_key": "test-trade-001"
                }
            },
            {
                "name": "Fee Notification",
                "payload": {
                    "user_id": "user_fee_001",
                    "trigger_type": "fee_deducted",
                    "channel": "webhook",
                    "recipient": "https://webhook.example.com/fee",
                    "body": "A platform fee of $25 USD has been deducted",
                    "idempotency_key": "test-fee-001"
                }
            },
            {
                "name": "Security Alert",
                "payload": {
                    "user_id": "user_security_001",
                    "trigger_type": "security_alert",
                    "channel": "webhook",
                    "recipient": "https://webhook.example.com/alert",
                    "body": "Unusual login attempt detected from IP 192.168.1.1",
                    "idempotency_key": "test-alert-001"
                }
            }
        ]
        
        for test_case in test_cases:
            try:
                r = requests.post(
                    f"{self.notification_url}/api/notifications/create",
                    json=test_case["payload"],
                    timeout=5
                )
                if r.status_code == 200:
                    result = r.json()
                    self.log_test(
                        f"Create: {test_case['name']}",
                        True,
                        f"ID: {result.get('id')}, Status: {result.get('status')}"
                    )
                else:
                    self.log_test(
                        f"Create: {test_case['name']}",
                        False,
                        f"Status code: {r.status_code}"
                    )
            except Exception as e:
                self.log_test(
                    f"Create: {test_case['name']}",
                    False,
                    f"Error: {str(e)}"
                )
    
    def test_retrieve_notifications(self):
        """Test retrieving notifications."""
        print("\n" + "=" * 80)
        print("NOTIFICATION RETRIEVAL TESTS")
        print("=" * 80)
        
        # First create a notification
        try:
            payload = {
                "user_id": "user_retrieve_001",
                "trigger_type": "deposit_confirmed",
                "channel": "webhook",
                "recipient": "https://webhook.example.com/test",
                "body": "Test notification",
                "idempotency_key": f"test-retrieve-{time.time()}"
            }
            r = requests.post(
                f"{self.notification_url}/api/notifications/create",
                json=payload,
                timeout=5
            )
            if r.status_code != 200:
                self.log_test(
                    "Create test notification for retrieval",
                    False,
                    "Failed to create"
                )
                return
            
            notif_id = r.json().get('id')
            
            # Test retrieve by ID
            r = requests.get(
                f"{self.notification_url}/api/notifications/{notif_id}",
                timeout=5
            )
            if r.status_code == 200:
                self.log_test(
                    "Retrieve notification by ID",
                    True,
                    f"ID: {notif_id}"
                )
            else:
                self.log_test(
                    "Retrieve notification by ID",
                    False,
                    f"Status code: {r.status_code}"
                )
            
            # Test list user notifications
            r = requests.get(
                f"{self.notification_url}/api/notifications/user/user_retrieve_001",
                timeout=5
            )
            if r.status_code == 200:
                result = r.json()
                count = result.get('count', 0)
                self.log_test(
                    "List user notifications",
                    True,
                    f"Count: {count}"
                )
            else:
                self.log_test(
                    "List user notifications",
                    False,
                    f"Status code: {r.status_code}"
                )
        
        except Exception as e:
            self.log_test(
                "Notification retrieval",
                False,
                f"Error: {str(e)}"
            )
    
    def test_idempotency(self):
        """Test idempotent notification creation."""
        print("\n" + "=" * 80)
        print("IDEMPOTENCY TESTS")
        print("=" * 80)
        
        idempotency_key = f"test-idempotent-{time.time()}"
        
        payload = {
            "user_id": "user_idempotent_001",
            "trigger_type": "fee_deducted",
            "channel": "webhook",
            "recipient": "https://webhook.example.com/fee",
            "body": "Test idempotency",
            "idempotency_key": idempotency_key
        }
        
        try:
            # First request
            r1 = requests.post(
                f"{self.notification_url}/api/notifications/create",
                json=payload,
                timeout=5
            )
            if r1.status_code != 200:
                self.log_test("Idempotency: First request", False, "Failed")
                return
            
            id1 = r1.json().get('id')
            
            # Second request with same idempotency key
            r2 = requests.post(
                f"{self.notification_url}/api/notifications/create",
                json=payload,
                timeout=5
            )
            if r2.status_code != 200:
                self.log_test("Idempotency: Second request", False, "Failed")
                return
            
            id2 = r2.json().get('id')
            
            if id1 == id2:
                self.log_test(
                    "Idempotency: Same request returns same ID",
                    True,
                    f"ID: {id1}"
                )
            else:
                self.log_test(
                    "Idempotency: Same request returns same ID",
                    False,
                    f"ID1: {id1}, ID2: {id2}"
                )
        
        except Exception as e:
            self.log_test(
                "Idempotency test",
                False,
                f"Error: {str(e)}"
            )
    
    def print_summary(self):
        """Print test summary."""
        print("\n" + "=" * 80)
        print("TEST SUMMARY")
        print("=" * 80)
        print(f"Total: {self.passed + self.failed}")
        print(f"Passed: {self.passed}")
        print(f"Failed: {self.failed}")
        print(f"Success Rate: {(self.passed / (self.passed + self.failed) * 100):.1f}%")
        print("=" * 80)
    
    def run_all_tests(self):
        """Run all tests."""
        print("\n" + "=" * 80)
        print("AI TRADER PLATFORM - INTEGRATION TESTS")
        print("=" * 80)
        print(f"Testing Notification Service at: {self.notification_url}")
        print("=" * 80)
        
        # Run tests
        if not self.test_notification_health():
            print("\n✗ Notification Service is not running!")
            print(f"  Please start the service on port 8015")
            return False
        
        self.test_create_notification()
        self.test_retrieve_notifications()
        self.test_idempotency()
        
        self.print_summary()
        
        return self.failed == 0


if __name__ == "__main__":
    tester = ServiceTester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)
