#!/usr/bin/env python3
"""Generate secure JWT secret"""
import secrets
import base64

# Generate 256-bit random key (32 bytes)
secret = base64.b64encode(secrets.token_bytes(32)).decode('utf-8')
print(f"Generated JWT Secret:\n{secret}\n")
print("Update your .env file with:")
print(f"JWT_SECRET_KEY={secret}")
