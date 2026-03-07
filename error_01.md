You are acting as a Senior Backend Security Engineer.

We are facing CORS errors:

Frontend:
http://localhost:3000

Backend:
http://localhost:9000

Error:
Access-Control-Allow-Origin cannot be "*" when credentials are included.

MISSION:
Fix CORS properly for a production-grade trading application.

========================================
PHASE 1 — AUDIT
========================================

1. Find where CORS is configured:
   - Express app?
   - Fastify?
   - NestJS?
   - API Gateway?

2. Remove any:
   origin: "*"
   OR manual wildcard header setting.

========================================
PHASE 2 — IMPLEMENT PROPER CORS
========================================

Use environment-based origin whitelist:

Allowed origins:
- http://localhost:3000
- (future production domain placeholder)

Implement CORS like:

If Express:

--------------------------------
const cors = require("cors");

app.use(cors({
  origin: ["http://localhost:3000"],
  credentials: true,
  methods: ["GET","POST","PUT","DELETE","OPTIONS"],
  allowedHeaders: ["Content-Type","Authorization"]
}));
--------------------------------

Ensure preflight OPTIONS handled properly.

========================================
PHASE 3 — VERIFY HEADERS
========================================

Ensure responses include:

Access-Control-Allow-Origin: http://localhost:3000
Access-Control-Allow-Credentials: true

NOT "*"

========================================
PHASE 4 — FRONTEND VALIDATION
========================================

Verify frontend axios config:

axios.create({
  baseURL: "http://localhost:9000",
  withCredentials: true
})

If JWT is in Authorization header instead of cookies:
Consider removing withCredentials: true.

========================================
PHASE 5 — CLEAN MOCK FALLBACK
========================================

Remove this logic:
"Backend unavailable, using mock authentication"

This is not a demo system.
If backend fails, show real error.

========================================
PHASE 6 — TEST
========================================

1. Restart backend
2. Restart frontend
3. Clear browser cache
4. Test:
   - Login
   - Dashboard
   - Wallet balance
   - Trades
   - Risk metrics

Fix any remaining CORS or auth errors.

Do not stop until:
- No CORS error in browser
- No net::ERR_FAILED
- All protected routes working