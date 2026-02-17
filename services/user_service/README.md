# User Service Documentation

## Overview

The User Service manages user authentication, authorization, and identity verification for the AI Trader platform.

## Features

- **User Registration**: Create accounts with email/password
- **JWT Authentication**: 15-minute access tokens, 7-day refresh tokens
- **2FA/TOTP**: Time-based one-time passwords for enhanced security
- **Argon2 Password Hashing**: Industry-standard password security
- **KYC Integration**: Know-Your-Customer tracking for compliance
- **Role-Based Access Control**: USER, ADMIN, COMPLIANCE roles

## API Endpoints

### Authentication

#### POST /register
Register a new user account.

**Request:**
```json
{
  "email": "user@example.com",
  "password": "SecurePassword123"
}
```

**Response (201):**
```json
{
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com",
  "role": "USER",
  "status": "PENDING_KYC",
  "kyc_status": "NOT_VERIFIED",
  "created_at": "2024-01-01T00:00:00",
  "last_login_at": null
}
```

#### POST /login
Authenticate user and get tokens.

**Request:**
```json
{
  "email": "user@example.com",
  "password": "SecurePassword123"
}
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

#### POST /verify-2fa
Verify TOTP code for 2FA.

**Request:**
```json
{
  "token": "temporary_access_token",
  "code": "123456"
}
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

#### POST /2fa/setup
Generate TOTP secret for 2FA setup.

**Request:** (Bearer token required)

**Response (200):**
```json
{
  "secret": "JBSWY3DPEBLW64TMMQ======",
  "provisioning_uri": "otpauth://totp/user@example.com?secret=JBSWY3DPEBLW64TMMQ=====&issuer=AITrader"
}
```

#### POST /2fa/confirm
Confirm and enable TOTP 2FA.

**Request:** (Bearer token required)
```json
{
  "code": "123456"
}
```

**Response (200):**
```json
{
  "message": "2FA enabled successfully"
}
```

### User Profile

#### GET /me
Get current user profile.

**Headers:**
```
Authorization: Bearer access_token
```

**Response (200):**
```json
{
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com",
  "role": "USER",
  "status": "ACTIVE",
  "kyc_status": "VERIFIED",
  "created_at": "2024-01-01T00:00:00",
  "last_login_at": "2024-01-01T12:00:00"
}
```

### Admin Operations

#### GET /admin/users
List all users (admin only).

**Query Parameters:**
- `skip`: Offset (default: 0)
- `limit`: Limit results (default: 100)

**Response (200):**
```json
{
  "users": [
    {
      "user_id": "550e8400-e29b-41d4-a716-446655440000",
      "email": "user@example.com",
      "role": "USER",
      "status": "ACTIVE"
    }
  ],
  "total": 1
}
```

#### POST /admin/suspend/{user_id}
Suspend a user account (admin only).

**Response (200):**
```json
{
  "message": "User suspended successfully"
}
```

## Database Schema

### User Model
- `user_id` (UUID, Primary Key)
- `email` (String, Unique)
- `password_hash` (String)
- `role` (Enum: USER, ADMIN, COMPLIANCE)
- `status` (Enum: PENDING_KYC, ACTIVE, SUSPENDED)
- `kyc_status` (Enum: NOT_VERIFIED, VERIFIED, REJECTED)
- `kyc_provider_reference` (String, nullable)
- `kyc_approved_at` (DateTime, nullable)
- `totp_secret` (String, nullable)
- `totp_enabled` (Boolean)
- `created_at` (DateTime)
- `last_login_at` (DateTime, nullable)
- `updated_at` (DateTime)

## Event Types

The User Service emits the following deterministic events:

### UserCreatedEvent
Emitted when user registers.
```json
{
  "event_id": "550e8400-e29b-41d4-a716-446655440001",
  "event_type": "user_created",
  "sequence": 1,
  "event_time": "2024-01-01T00:00:00",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com"
}
```

### UserAuthenticatedEvent
Emitted on successful login.
```json
{
  "event_id": "550e8400-e29b-41d4-a716-446655440002",
  "event_type": "user_authenticated",
  "sequence": 2,
  "event_time": "2024-01-01T00:00:00",
  "user_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

### UserKYCApprovedEvent
Emitted when KYC verification completed.
```json
{
  "event_id": "550e8400-e29b-41d4-a716-446655440003",
  "event_type": "user_kyc_approved",
  "sequence": 3,
  "event_time": "2024-01-01T00:00:00",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "kyc_status": "VERIFIED"
}
```

### UserSuspendedEvent
Emitted when user account is suspended.
```json
{
  "event_id": "550e8400-e29b-41d4-a716-446655440004",
  "event_type": "user_suspended",
  "sequence": 4,
  "event_time": "2024-01-01T00:00:00",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "reason": "Admin suspension"
}
```

## Security

- **Passwords**: Argon2 hashing with configurable time cost
- **JWT**: HS256 signature with rotating secrets
- **2FA**: TOTP with ±1 time window tolerance
- **Tokens**: 15-minute access, 7-day refresh lifetime
- **CORS**: Configured for frontend integration

## Configuration

Set via environment variables in `.env`:

```
DATABASE_URL=postgresql://user:password@localhost:5432/user_db
JWT_SECRET_KEY=your-secret-key-change-in-production
JWT_ALGORITHM=HS256
JWT_EXPIRATION_MINUTES=15
REFRESH_TOKEN_EXPIRATION_DAYS=7
LOG_LEVEL=INFO
```

## Running

```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variables
export DATABASE_URL="postgresql://..."

# Run service
python -m uvicorn app.main:app --host 0.0.0.0 --port 8010
```

## Testing

```bash
# Run tests
pytest conftest.py -v

# Run with coverage
pytest conftest.py --cov=app
```

## Error Codes

| Code | Meaning |
|------|---------|
| 400  | Invalid request (validation failed) |
| 401  | Unauthorized (invalid credentials) |
| 403  | Forbidden (suspended account) |
| 404  | Not found |
| 409  | Conflict (duplicate email) |
| 422  | Unprocessable entity (malformed request) |
| 500  | Internal server error |
