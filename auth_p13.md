You are acting as a Security Systems Engineer.

MISSION:
Implement advanced multi-device login control.

========================================
PHASE 0 — AUDIT
========================================

Check current session tracking.
If not device-aware, refactor.

========================================
PHASE 1 — DEVICE FINGERPRINTING
========================================

Generate deviceId using:

- User agent
- Platform
- Random UUID
- Stored in secure cookie

Store per session.

========================================
PHASE 2 — SESSION LIMIT POLICY
========================================

Implement configurable:

MAX_ACTIVE_SESSIONS=3

If exceeded:

Policy options:
1. Reject new login
2. Invalidate oldest session
3. Ask user to choose session to remove

Default:
Invalidate oldest.

========================================
PHASE 3 — SESSION MANAGEMENT PANEL
========================================

Create endpoint:

GET /auth/sessions

Returns:

- Device
- Location (IP-based)
- Last activity
- Current session flag

Add:

DELETE /auth/sessions/:id

User can remotely logout device.

========================================
PHASE 4 — SUSPICIOUS LOGIN DETECTION
========================================

Detect:

- Login from new country
- Multiple rapid login attempts
- Different device fingerprint

Trigger:

- Email alert
- Optional forced re-authentication

========================================
PHASE 5 — FORCE REAUTH FOR CRITICAL ACTIONS
========================================

Before:

- Withdraw
- Change password
- Change API key

Require:

- Re-enter password
OR
- OTP verification (future phase)

========================================
PHASE 6 — VALIDATION
========================================

Test:

- Login from 4 devices
- Confirm oldest invalidated
- Logout specific session
- Password change invalidates all sessions
- Suspicious login triggers alert