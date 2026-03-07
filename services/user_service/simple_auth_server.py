#!/usr/bin/env python3
"""
Lightweight Auth Service Server for Development
Runs on port 9000 and provides JWT-based authentication
"""

import json
import sqlite3
import hashlib
import secrets
import time
from urllib.parse import urlparse
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime, timedelta

# In-memory user storage (for demo)
USERS = {}

# Simple JWT implementation (no external library needed)
class SimpleJWT:
    SECRET = "5ELq+wIZ5EtmVjY0YGA0V/OxPROns+BZ1kvdhvnQC2Y="
    
    @staticmethod
    def encode(payload):
        """Create a mock JWT token"""
        # Add timestamps
        payload['iat'] = int(time.time())
        payload['exp'] = int(time.time()) + 3600  # 1 hour expiry
        
        # Encode as JSON and create token
        header = json.dumps({"alg": "HS256", "typ": "JWT"}).encode()
        body = json.dumps(payload).encode()
        
        # Token format: base64(header).base64(body).signature
        import base64
        header_b64 = base64.b64encode(header).decode().rstrip('=')
        body_b64 = base64.b64encode(body).decode().rstrip('=')
        
        # Create simple signature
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
            # Add padding if needed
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


class AuthHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        """Handle POST requests"""
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8')
        
        try:
            data = json.loads(body) if body else {}
        except:
            data = {}
        
        # Route handlers
        path = self.path
        
        if path == '/api/auth/register':
            self.handle_register(data)
        elif path == '/api/auth/login':
            self.handle_login(data)
        elif path == '/api/auth/refresh':
            self.handle_refresh(data)
        elif path == '/api/auth/me':
            self.handle_get_profile()
        else:
            self.send_error(404, "Not found")
    
    def do_GET(self):
        """Handle GET requests"""
        if self.path == '/health':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "healthy"}).encode())
        elif self.path == '/api/auth/me':
            self.handle_get_profile()
        else:
            self.send_error(404, "Not found")
    
    def handle_register(self, data):
        """Register a new user"""
        email = data.get('email')
        password = data.get('password')
        username = data.get('username')
        
        # Validate
        if not email or not password or not username:
            self.send_error(400, "Missing required fields")
            return
        
        if not email or '@' not in email:
            self.send_error(400, "Invalid email")
            return
        
        if len(password) < 6:
            self.send_error(400, "Password too short")
            return
        
        # Check if user exists
        if email in USERS:
            self.send_error(409, "User already exists")
            return
        
        # Create user
        user_id = f"user_{secrets.token_hex(8)}"
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        USERS[email] = {
            'id': user_id,
            'username': username,
            'email': email,
            'password_hash': password_hash,
            'created_at': datetime.utcnow().isoformat(),
            'role': 'TRADER'
        }
        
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
        
        # Send response
        self.send_response(201)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        
        response = {
            'data': {
                'access_token': access_token,
                'refresh_token': refresh_token,
                'user': {
                    'user_id': user_id,
                    'email': email,
                    'username': username,
                    'role': 'TRADER',
                    'created_at': USERS[email]['created_at']
                }
            }
        }
        self.wfile.write(json.dumps(response).encode())
    
    def handle_login(self, data):
        """Login user"""
        email = data.get('email')
        password = data.get('password')
        
        if not email or not password:
            self.send_error(400, "Missing email or password")
            return
        
        user = USERS.get(email)
        if not user:
            self.send_error(401, "Invalid credentials")
            return
        
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        if user['password_hash'] != password_hash:
            self.send_error(401, "Invalid credentials")
            return
        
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
        
        # Send response
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        
        response = {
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
        }
        self.wfile.write(json.dumps(response).encode())
    
    def handle_refresh(self, data):
        """Refresh access token"""
        refresh_token = data.get('refresh_token')
        
        if not refresh_token:
            self.send_error(400, "Missing refresh_token")
            return
        
        # Verify token
        payload = SimpleJWT.decode(refresh_token)
        if not payload or payload.get('type') != 'refresh':
            self.send_error(401, "Invalid refresh token")
            return
        
        # Generate new access token
        user_id = payload.get('sub')
        user = next((u for u in USERS.values() if u['id'] == user_id), None)
        
        if not user:
            self.send_error(401, "User not found")
            return
        
        new_access_token = SimpleJWT.encode({
            'sub': user['id'],
            'email': user['email'],
            'username': user['username'],
            'role': user['role']
        })
        
        # Send response
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        
        response = {
            'data': {
                'access_token': new_access_token
            }
        }
        self.wfile.write(json.dumps(response).encode())
    
    def handle_get_profile(self):
        """Get current user profile"""
        # Get token from Authorization header
        auth_header = self.headers.get('Authorization', '')
        
        if not auth_header.startswith('Bearer '):
            self.send_error(401, "Missing or invalid authorization header")
            return
        
        token = auth_header[7:]  # Remove "Bearer " prefix
        
        # Verify token
        payload = SimpleJWT.decode(token)
        if not payload:
            self.send_error(401, "Invalid token")
            return
        
        user_id = payload.get('sub')
        user = next((u for u in USERS.values() if u['id'] == user_id), None)
        
        if not user:
            self.send_error(404, "User not found")
            return
        
        # Send response
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        
        response = {
            'data': {
                'user': {
                    'user_id': user['id'],
                    'email': user['email'],
                    'username': user['username'],
                    'role': user['role'],
                    'created_at': user['created_at']
                }
            }
        }
        self.wfile.write(json.dumps(response).encode())
    
    def log_message(self, format, *args):
        """Suppress default logging"""
        return


if __name__ == '__main__':
    PORT = 9000
    server = HTTPServer(('localhost', PORT), AuthHandler)
    print(f"🔐 Auth Service running on http://localhost:{PORT}")
    print(f"   - POST /api/auth/register  - Register new user")
    print(f"   - POST /api/auth/login     - Login user")
    print(f"   - POST /api/auth/refresh   - Refresh token")
    print(f"   - GET  /api/auth/me        - Get current user (requires Authorization header)")
    print(f"   - GET  /health             - Health check")
    print()
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n✋ Shutting down...")
        server.shutdown()
