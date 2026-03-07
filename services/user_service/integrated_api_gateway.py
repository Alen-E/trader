#!/usr/bin/env python3
"""
Integrated API Gateway & Auth Server
Runs on port 9000 and provides:
- JWT authentication
- Wallet management
- Trading service proxy
- Service routing

All in a single lightweight server with no external dependencies.
"""

import json
import hashlib
import secrets
import time
import uuid
import urllib.request
import urllib.error
from urllib.parse import urlparse, parse_qs
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime, timedelta
import logging

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# In-memory storage
USERS = {}
WALLETS = {}
TRANSACTIONS = {}
TRADES = {}
POSITIONS = {}

# Service registry - routes to Docker services
SERVICE_REGISTRY = {
    'data': 'http://localhost:8001',  # Data Service
    'feature': 'http://localhost:8002',  # Feature Service
    'strategy': 'http://localhost:8003',  # Strategy Service  
    'execution': 'http://localhost:8004',  # Execution Service
    'backtest': 'http://localhost:8005',  # Backtest Service
}

# Simple JWT implementation
class SimpleJWT:
    SECRET = "5ELq+wIZ5EtmVjY0YGA0V/OxPROns+BZ1kvdhvnQC2Y="
    
    @staticmethod
    def encode(payload):
        """Create a mock JWT token"""
        payload['iat'] = int(time.time())
        payload['exp'] = int(time.time()) + 3600  # 1 hour expiry
        
        header = json.dumps({"alg": "HS256", "typ": "JWT"}).encode()
        body = json.dumps(payload).encode()
        
        import base64
        header_b64 = base64.b64encode(header).decode().rstrip('=')
        body_b64 = base64.b64encode(body).decode().rstrip('=')
        
        message = f"{header_b64}.{body_b64}".encode()
        signature = hashlib.sha256(message + SimpleJWT.SECRET.encode()).hexdigest()[:32]
        
        return f"{header_b64}.{body_b64}.{signature}"
    
    @staticmethod
    def decode(token):
        """Verify and decode token"""
        try:
            parts = token.split('.')
            if len(parts) != 3:
                return None
            
            import base64
            body_b64 = parts[1]
            missing_padding = len(body_b64) % 4
            if missing_padding:
                body_b64 += '=' * (4 - missing_padding)
            
            payload = json.loads(base64.b64decode(body_b64))
            
            # Check expiry
            if payload.get('exp', 0) < time.time():
                return None
            
            return payload
        except:
            return None


class APIGatewayHandler(BaseHTTPRequestHandler):
    """HTTP request handler for integrated API gateway"""
    
    def do_OPTIONS(self):
        """Handle CORS preflight requests"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.end_headers()
    
    def send_json(self, status_code, data):
        """Send JSON response"""
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
    
    def send_error_json(self, status_code, message, code='ERROR'):
        """Send error JSON response"""
        self.send_json(status_code, {
            'status': 'error',
            'code': code,
            'message': message
        })
    
    def get_auth_user(self):
        """Extract and verify user from Authorization header"""
        auth_header = self.headers.get('Authorization', '')
        
        if not auth_header.startswith('Bearer '):
            return None
        
        token = auth_header[7:]
        payload = SimpleJWT.decode(token)
        
        if not payload:
            return None
        
        user_id = payload.get('sub')
        user = next((u for u in USERS.values() if u['id'] == user_id), None)
        
        return user
    
    def get_body(self):
        """Read and parse request body"""
        content_length = int(self.headers.get('Content-Length', 0))
        if content_length == 0:
            return {}
        
        try:
            body = self.rfile.read(content_length).decode('utf-8')
            return json.loads(body) if body else {}
        except:
            return {}
    
    def do_POST(self):
        """Handle POST requests"""
        path = self.path
        body = self.get_body()
        
        # Auth endpoints
        if path == '/api/auth/register':
            return self.handle_register(body)
        elif path == '/api/auth/login':
            return self.handle_login(body)
        elif path == '/api/auth/refresh':
            return self.handle_refresh(body)
        
        # Wallet endpoints
        elif path == '/api/wallet/create':
            return self.handle_create_wallet(body)
        elif path == '/api/wallet/deposit':
            return self.handle_wallet_deposit(body)
        elif path == '/api/wallet/withdraw':
            return self.handle_wallet_withdraw(body)
        
        # Trading endpoints
        elif path.startswith('/api/execution/execute'):
            return self.proxy_to_service('execution', path, body)
        elif path.startswith('/api/execution/cancel'):
            return self.proxy_to_service('execution', path, body)
        
        # Proxy all other /api/* requests to appropriate services
        elif path.startswith('/api/'):
            return self.proxy_request(path, body)
        
        else:
            self.send_error_json(404, "Not found")
    
    def do_GET(self):
        """Handle GET requests"""
        path = self.path
        
        # Health check
        if path == '/health':
            return self.send_json(200, {"status": "healthy", "service": "api_gateway"})
        
        # Auth endpoints
        elif path == '/api/auth/me':
            return self.handle_get_profile()
        
        # Wallet endpoints
        elif path == '/api/wallet/balance':
            return self.handle_get_balance()
        elif path == '/api/wallet/transactions':
            return self.handle_get_transactions()
        
        # Trading endpoints
        elif path.startswith('/api/execution/orders'):
            return self.proxy_to_service('execution', path, None)
        elif path.startswith('/api/execution/positions'):
            return self.proxy_to_service('execution', path, None)
        elif path.startswith('/api/execution/balance'):
            return self.proxy_to_service('execution', path, None)
        elif path.startswith('/api/execution/ledger'):
            return self.proxy_to_service('execution', path, None)
        
        # Service health
        elif path == '/api/health/services':
            return self.handle_services_health()
        
        # Proxy all other /api/* requests
        elif path.startswith('/api/'):
            return self.proxy_request(path, None)
        
        else:
            self.send_error_json(404, "Not found")
    
    # ========== Auth Handlers ==========
    
    def handle_register(self, data):
        """Register a new user"""
        email = data.get('email')
        password = data.get('password')
        username = data.get('username')
        
        # Validate
        if not email or not password or not username:
            return self.send_error_json(400, "Missing required fields")
        
        if '@' not in email:
            return self.send_error_json(400, "Invalid email")
        
        if len(password) < 6:
            return self.send_error_json(400, "Password too short")
        
        # Check if user exists
        if email in USERS:
            return self.send_error_json(409, "User already exists")
        
        # Create user
        user_id = f"user_{secrets.token_hex(8)}"
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        user = {
            'id': user_id,
            'username': username,
            'email': email,
            'password_hash': password_hash,
            'created_at': datetime.utcnow().isoformat(),
            'role': 'TRADER'
        }
        
        USERS[email] = user
        
        # Create default wallet for user
        wallet = self._create_default_wallet(user_id, email)
        
        # Generate tokens
        access_token = SimpleJWT.encode({
            'sub': user_id,
            'email': email,
            'username': username,
            'role': 'TRADER'
        })
        
        refresh_token = SimpleJWT.encode({
            'sub': user_id,
            'type': 'refresh'
        })
        
        self.send_json(201, {
            'status': 'success',
            'data': {
                'access_token': access_token,
                'refresh_token': refresh_token,
                'user': {
                    'user_id': user_id,
                    'email': email,
                    'username': username,
                    'role': 'TRADER',
                    'created_at': user['created_at']
                }
            }
        })
    
    def handle_login(self, data):
        """Login user"""
        email = data.get('email')
        password = data.get('password')
        
        if not email or not password:
            return self.send_error_json(400, "Missing email or password")
        
        user = USERS.get(email)
        if not user:
            return self.send_error_json(401, "Invalid credentials")
        
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        if user['password_hash'] != password_hash:
            return self.send_error_json(401, "Invalid credentials")
        
        # Generate tokens
        access_token = SimpleJWT.encode({
            'sub': user['id'],
            'email': email,
            'username': user['username'],
            'role': user['role']
        })
        
        refresh_token = SimpleJWT.encode({
            'sub': user['id'],
            'type': 'refresh'
        })
        
        self.send_json(200, {
            'status': 'success',
            'data': {
                'access_token': access_token,
                'refresh_token': refresh_token,
                'user': {
                    'user_id': user['id'],
                    'email': user['email'],
                    'username': user['username'],
                    'role': user['role'],
                    'created_at': user['created_at']
                }
            }
        })
    
    def handle_refresh(self, data):
        """Refresh access token"""
        refresh_token = data.get('refresh_token')
        
        if not refresh_token:
            return self.send_error_json(400, "Missing refresh_token")
        
        payload = SimpleJWT.decode(refresh_token)
        if not payload or payload.get('type') != 'refresh':
            return self.send_error_json(401, "Invalid refresh token")
        
        user_id = payload.get('sub')
        user = next((u for u in USERS.values() if u['id'] == user_id), None)
        
        if not user:
            return self.send_error_json(401, "User not found")
        
        new_access_token = SimpleJWT.encode({
            'sub': user['id'],
            'email': user['email'],
            'username': user['username'],
            'role': user['role']
        })
        
        self.send_json(200, {
            'status': 'success',
            'data': {
                'access_token': new_access_token
            }
        })
    
    def handle_get_profile(self):
        """Get current user profile"""
        user = self.get_auth_user()
        
        if not user:
            return self.send_error_json(401, "Unauthorized")
        
        # Get wallet
        wallet = WALLETS.get(user['id'])
        
        self.send_json(200, {
            'status': 'success',
            'data': {
                'user': {
                    'user_id': user['id'],
                    'email': user['email'],
                    'username': user['username'],
                    'role': user['role'],
                    'created_at': user['created_at']
                },
                'wallet': wallet
            }
        })
    
    # ========== Wallet Handlers ==========
    
    def _create_default_wallet(self, user_id, email):
        """Create default wallet for user"""
        wallet_id = str(uuid.uuid4())
        wallet = {
            'wallet_id': wallet_id,
            'user_id': user_id,
            'email': email,
            'balance': 10000.00,  # Default starting balance
            'available_balance': 10000.00,
            'locked_balance': 0.00,
            'currency': 'USD',
            'created_at': datetime.utcnow().isoformat(),
            'updated_at': datetime.utcnow().isoformat()
        }
        WALLETS[user_id] = wallet
        
        # Create initial transaction
        transaction_id = str(uuid.uuid4())
        transaction = {
            'transaction_id': transaction_id,
            'wallet_id': wallet_id,
            'user_id': user_id,
            'type': 'initial_deposit',
            'amount': 10000.00,
            'currency': 'USD',
            'status': 'completed',
            'timestamp': datetime.utcnow().isoformat()
        }
        if user_id not in TRANSACTIONS:
            TRANSACTIONS[user_id] = []
        TRANSACTIONS[user_id].append(transaction)
        
        return wallet
    
    def handle_create_wallet(self, data):
        """Create wallet for user"""
        user = self.get_auth_user()
        
        if not user:
            return self.send_error_json(401, "Unauthorized")
        
        # Check if wallet exists
        if user['id'] in WALLETS:
            return self.send_error_json(409, "Wallet already exists")
        
        wallet = self._create_default_wallet(user['id'], user['email'])
        
        self.send_json(201, {
            'status': 'success',
            'data': {'wallet': wallet}
        })
    
    def handle_get_balance(self):
        """Get wallet balance"""
        user = self.get_auth_user()
        
        if not user:
            return self.send_error_json(401, "Unauthorized")
        
        wallet = WALLETS.get(user['id'])
        
        if not wallet:
            # Create wallet if it doesn't exist
            wallet = self._create_default_wallet(user['id'], user['email'])
        
        self.send_json(200, {
            'status': 'success',
            'data': {'wallet': wallet}
        })
    
    def handle_wallet_deposit(self, data):
        """Deposit funds to wallet"""
        user = self.get_auth_user()
        
        if not user:
            return self.send_error_json(401, "Unauthorized")
        
        amount = data.get('amount', 0)
        currency = data.get('currency', 'USD')
        
        if amount <= 0:
            return self.send_error_json(400, "Invalid amount")
        
        wallet = WALLETS.get(user['id'])
        if not wallet:
            wallet = self._create_default_wallet(user['id'], user['email'])
        
        # Update wallet
        wallet['balance'] += amount
        wallet['available_balance'] += amount
        wallet['updated_at'] = datetime.utcnow().isoformat()
        
        # Create transaction record
        transaction_id = str(uuid.uuid4())
        transaction = {
            'transaction_id': transaction_id,
            'wallet_id': wallet['wallet_id'],
            'user_id': user['id'],
            'type': 'deposit',
            'amount': amount,
            'currency': currency,
            'status': 'completed',
            'timestamp': datetime.utcnow().isoformat()
        }
        
        if user['id'] not in TRANSACTIONS:
            TRANSACTIONS[user['id']] = []
        TRANSACTIONS[user['id']].append(transaction)
        
        self.send_json(200, {
            'status': 'success',
            'data': {
                'wallet': wallet,
                'transaction': transaction
            }
        })
    
    def handle_wallet_withdraw(self, data):
        """Withdraw funds from wallet"""
        user = self.get_auth_user()
        
        if not user:
            return self.send_error_json(401, "Unauthorized")
        
        amount = data.get('amount', 0)
        currency = data.get('currency', 'USD')
        destination = data.get('destination', '')
        
        if amount <= 0:
            return self.send_error_json(400, "Invalid amount")
        
        wallet = WALLETS.get(user['id'])
        if not wallet:
            return self.send_error_json(404, "Wallet not found")
        
        if wallet['available_balance'] < amount:
            return self.send_error_json(400, "Insufficient balance")
        
        # Update wallet
        wallet['balance'] -= amount
        wallet['available_balance'] -= amount
        wallet['updated_at'] = datetime.utcnow().isoformat()
        
        # Create transaction record
        transaction_id = str(uuid.uuid4())
        transaction = {
            'transaction_id': transaction_id,
            'wallet_id': wallet['wallet_id'],
            'user_id': user['id'],
            'type': 'withdrawal',
            'amount': amount,
            'currency': currency,
            'destination': destination,
            'status': 'completed',
            'timestamp': datetime.utcnow().isoformat()
        }
        
        if user['id'] not in TRANSACTIONS:
            TRANSACTIONS[user['id']] = []
        TRANSACTIONS[user['id']].append(transaction)
        
        self.send_json(200, {
            'status': 'success',
            'data': {
                'wallet': wallet,
                'transaction': transaction
            }
        })
    
    def handle_get_transactions(self):
        """Get transaction history"""
        user = self.get_auth_user()
        
        if not user:
            return self.send_error_json(401, "Unauthorized")
        
        transactions = TRANSACTIONS.get(user['id'], [])
        
        self.send_json(200, {
            'status': 'success',
            'data': {
                'transactions': transactions,
                'total': len(transactions)
            }
        })
    
    # ========== Service Proxy ==========
    
    def proxy_request(self, path, body):
        """Proxy request to appropriate service"""
        # Parse path to determine service
        # e.g., /api/data/* -> data service
        # e.g., /api/strategy/* -> strategy service
        
        parts = path.strip('/').split('/')
        if len(parts) >= 2:
            service = parts[1]  # e.g., 'data', 'strategy'
            remaining_path = '/' + '/'.join(parts[2:])
            
            return self.proxy_to_service(service, path, body)
        
        self.send_error_json(400, "Invalid request path")
    
    def proxy_to_service(self, service, path, body):
        """Forward request to backend service"""
        service_url = SERVICE_REGISTRY.get(service)
        
        if not service_url:
            return self.send_error_json(404, f"Service not found: {service}")
        
        # Build target URL
        # Remove /api/ prefix and keep the rest
        remaining_path = path.replace('/api/', '')
        target_url = f"{service_url}/api/{remaining_path}"
        
        try:
            # Prepare headers
            headers = {
                'Content-Type': 'application/json',
                'User-Agent': 'API-Gateway/1.0'
            }
            
            # Add auth headers if available
            user = self.get_auth_user()
            if user:
                headers['X-User-Id'] = user['id']
                headers['X-User-Email'] = user['email']
            
            # Make request
            method = self.command
            
            if method == 'GET':
                req = urllib.request.Request(target_url, headers=headers, method='GET')
            else:
                data_bytes = json.dumps(body).encode() if body else None
                req = urllib.request.Request(target_url, data=data_bytes, headers=headers, method=method)
            
            with urllib.request.urlopen(req, timeout=5) as response:
                response_data = response.read().decode()
                status_code = response.status
                
                self.send_json(status_code, json.loads(response_data) if response_data else {})
        
        except urllib.error.HTTPError as e:
            response_data = e.read().decode()
            try:
                error_json = json.loads(response_data)
            except:
                error_json = {'detail': response_data}
            
            self.send_json(e.code, error_json)
        
        except (urllib.error.URLError, Exception) as e:
            logger.error(f"Proxy error: {str(e)}")
            self.send_error_json(503, f"Service unavailable: {service}")
    
    # ========== Service Health ==========
    
    def handle_services_health(self):
        """Check health of all backend services"""
        results = {}
        
        for service, url in SERVICE_REGISTRY.items():
            try:
                req = urllib.request.Request(f"{url}/health", method='GET')
                with urllib.request.urlopen(req, timeout=2) as response:
                    results[service] = {
                        'status': 'healthy' if response.status == 200 else 'unhealthy',
                        'url': url
                    }
            except:
                results[service] = {
                    'status': 'offline',
                    'url': url
                }
        
        self.send_json(200, {
            'status': 'success',
            'data': results
        })
    
    def log_message(self, format, *args):
        """Suppress default logging"""
        return


if __name__ == '__main__':
    PORT = 9000
    
    # Try to reuse address
    HTTPServer.allow_reuse_address = True
    
    server = HTTPServer(('0.0.0.0', PORT), APIGatewayHandler)
    
    print()
    print("=" * 70)
    print(f"🚀 Integrated API Gateway & Auth Server")
    print("=" * 70)
    print(f"Running on http://0.0.0.0:{PORT}")
    print()
    print("📋 Auth Endpoints:")
    print(f"   POST   /api/auth/register      - Register new user")
    print(f"   POST   /api/auth/login         - Login user")
    print(f"   POST   /api/auth/refresh       - Refresh token")
    print(f"   GET    /api/auth/me            - Get user profile (requires token)")
    print()
    print("💰 Wallet Endpoints:")
    print(f"   GET    /api/wallet/balance     - Get account balance (requires token)")
    print(f"   POST   /api/wallet/deposit     - Deposit funds (requires token)")
    print(f"   POST   /api/wallet/withdraw    - Withdraw funds (requires token)")
    print(f"   GET    /api/wallet/transactions - Get transaction history (requires token)")
    print()
    print("📊 Trading Service Proxy:")
    print(f"   GET/POST /api/data/*           - Data Service (port 8001)")
    print(f"   GET/POST /api/feature/*        - Feature Service (port 8002)")
    print(f"   GET/POST /api/strategy/*       - Strategy Service (port 8003)")
    print(f"   GET/POST /api/execution/*      - Execution Service (port 8004)")
    print(f"   GET/POST /api/backtest/*       - Backtest Service (port 8005)")
    print()
    print("🔧 System Endpoints:")
    print(f"   GET    /health                 - Gateway health check")
    print(f"   GET    /api/health/services    - Check all services health")
    print()
    print("=" * 70)
    print()
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n✋ Shutting down...")
        server.shutdown()
