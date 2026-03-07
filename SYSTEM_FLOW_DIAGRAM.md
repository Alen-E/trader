# AI Trader Platform - Complete System Flow & Architecture

## SYSTEM STARTUP SEQUENCE

```
START
├─ Terminal 1: Docker Services
│  └─ docker compose up -d (8 seconds)
│     ├─ Starts data_service (port 8001)
│     ├─ Starts feature_service (port 8002)
│     ├─ Starts strategy_service (port 8003)
│     ├─ Starts execution_service (port 8004)
│     ├─ Starts backtest_service (port 8005)
│     ├─ Starts redis (port 6379)
│     └─ Wait 30 seconds for health checks
│
├─ Terminal 2: API Gateway
│  └─ python integrated_api_gateway.py (3 seconds)
│     ├─ Listens on http://0.0.0.0:9000
│     ├─ Ready to accept requests
│     └─ MUST STAY RUNNING
│
└─ Terminal 3: Frontend
   └─ npm run dev (15 seconds)
      ├─ Starts Next.js dev server
      ├─ Available at http://localhost:3001
      └─ MUST STAY RUNNING

TOTAL STARTUP TIME: ~30 seconds
```

---

## USER REGISTRATION FLOW

```
┌─────────────────────────────────────────────────────────────┐
│ User visits http://localhost:3001                           │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
           ┌─────────────────┐
           │ Login Page      │
           │ [Sign Up link]  │
           └────────┬────────┘
                    │
                    ▼
┌─────────────────────────────────────────────────────────────┐
│ REGISTRATION FORM (in browser)                              │
│ Email: user@example.com                                     │
│ Password: SecurePass123!                                    │
│ Username: user_trader                                       │
│ [Submit]                                                    │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼ POST /api/auth/register
┌─────────────────────────────────────────────────────────────┐
│ API GATEWAY (9000) - Handle Registration                    │
│                                                             │
│ 1. Receive request                                          │
│    {email, password, username}                              │
│                                                             │
│ 2. Validation                                               │
│    ✓ Email format check                                    │
│    ✓ Password length check (min 6 chars)                   │
│    ✓ Username presence check                               │
│                                                             │
│ 3. Check for duplicates                                    │
│    Query: USERS.get(email)                                 │
│    ✓ If exists → Return 409 Conflict                       │
│    ✓ If new → Continue                                     │
│                                                             │
│ 4. Create User Record                                      │
│    user_id = uuid.uuid4()                                  │
│    password_hash = sha256(password)                         │
│    USERS[email] = {                                        │
│      id: user_id,                                          │
│      username: username,                                   │
│      email: email,                                         │
│      password_hash: password_hash,                         │
│      role: TRADER,                                         │
│      created_at: datetime.now()                            │
│    }                                                        │
│                                                             │
│ 5. Create Wallet                                           │
│    wallet_id = uuid.uuid4()                                │
│    WALLETS[user_id] = {                                    │
│      wallet_id: wallet_id,                                 │
│      user_id: user_id,                                     │
│      balance: 10000.00,                                    │
│      available_balance: 10000.00,                          │
│      locked_balance: 0.00,                                 │
│      currency: USD,                                        │
│      created_at: datetime.now()                            │
│    }                                                        │
│                                                             │
│ 6. Create Initial Deposit                                  │
│    TRANSACTIONS[user_id] = [{                              │
│      transaction_id: uuid.uuid4(),                         │
│      type: initial_deposit,                                │
│      amount: 10000.00,                                     │
│      status: completed,                                    │
│      timestamp: datetime.now()                             │
│    }]                                                       │
│                                                             │
│ 7. Generate JWT Tokens                                     │
│    access_token = JWT.encode({                             │
│      sub: user_id,                                         │
│      email: email,                                         │
│      username: username,                                   │
│      role: TRADER,                                         │
│      exp: now + 15 minutes,                                │
│      iat: now                                              │
│    })                                                       │
│                                                             │
│    refresh_token = JWT.encode({                            │
│      sub: user_id,                                         │
│      type: refresh,                                        │
│      exp: now + 7 days,                                    │
│      iat: now                                              │
│    })                                                       │
│                                                             │
│ 8. Return Response (201 Created)                           │
│    {                                                        │
│      status: "success",                                    │
│      data: {                                               │
│        access_token: "eyJ...",                             │
│        refresh_token: "eyJ...",                            │
│        user: {                                             │
│          user_id: user_id,                                 │
│          email: email,                                     │
│          username: username,                               │
│          role: TRADER                                      │
│        }                                                    │
│      }                                                      │
│    }                                                        │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼ JSON Response (201)
┌─────────────────────────────────────────────────────────────┐
│ FRONTEND - Handle Registration Response                     │
│                                                             │
│ 1. Zustand Store Updates                                   │
│    setToken(access_token)                                  │
│    setUser(user)                                           │
│    setIsAuthenticated(true)                                │
│                                                             │
│ 2. localStorage Persist                                    │
│    localStorage.setItem('auth_token', access_token)        │
│    localStorage.setItem('refresh_token', refresh_token)    │
│    localStorage.setItem('user', JSON.stringify(user))      │
│                                                             │
│ 3. Redirect to Login                                       │
│    router.push('/login')                                   │
│                                                             │
│ 4. Show Success Message                                    │
│    "Account created! Please log in."                       │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
           ┌──────────────────┐
           │ Login Page Ready │
           │ User can now     │
           │ enter credentials│
           └──────────────────┘
```

---

## USER LOGIN FLOW

```
┌──────────────────────────────────────────────┐
│ User on Login Page                           │
│ Email: user@example.com                      │
│ Password: SecurePass123!                     │
│ [Sign In]                                    │
└────────────┬─────────────────────────────────┘
             │
             ▼ POST /api/auth/login
┌──────────────────────────────────────────────┐
│ API GATEWAY - Authentication                 │
│                                              │
│ 1. Parse email & password from request      │
│                                              │
│ 2. Look up user in USERS                    │
│    user = USERS.get(email)                  │
│    ✓ Found → Continue                       │
│    ✗ Not found → 401 Unauthorized           │
│                                              │
│ 3. Verify password                          │
│    password_hash = sha256(password)         │
│    if hash != user.password_hash:           │
│      → 401 Invalid credentials              │
│                                              │
│ 4. Generate new JWT tokens                  │
│    access_token (15 min expiry)             │
│    refresh_token (7 day expiry)             │
│                                              │
│ 5. Return 200 with tokens & user            │
└────────────┬─────────────────────────────────┘
             │
             ▼
┌──────────────────────────────────────────────┐
│ FRONTEND - Store Data & Redirect             │
│                                              │
│ 1. Save tokens to localStorage               │
│ 2. Update Zustand auth store                 │
│ 3. Navigate to /dashboard                    │
└────────────┬─────────────────────────────────┘
             │
             ▼
       ┌──────────────┐
       │ Dashboard    │
       │ Ready        │
       └──────────────┘
```

---

## DASHBOARD - DATA LOADING FLOW

```
┌──────────────────────────────────────────────────────┐
│ User Lands on Dashboard                              │
│ URL: http://localhost:3001/dashboard                │
└────────────┬─────────────────────────────────────────┘
             │
             ▼ Component Mount (useEffect)
┌──────────────────────────────────────────────────────┐
│ Dashboard Component Initialization                   │
│                                                      │
│ useEffect(() => {                                   │
│   fetchWallet()        // Get balance              │
│   fetchTrades()        // Get trade history        │
│   fetchMetrics()       // Get risk metrics         │
│                                                      │
│   // Auto-refresh every 30 seconds                 │
│   interval = setInterval(() => {                   │
│     fetchWallet()                                   │
│     fetchMetrics()                                  │
│   }, 30000)                                         │
│ }, [])                                              │
└────────────┬──────────────────────────────────────┬─┘
             │                                        │
             ▼                                        ▼
┌──────────────────────────┐      ┌──────────────────────────┐
│ Fetch Wallet Balance     │      │ Fetch Trade History      │
│ GET /api/wallet/balance  │      │ GET /api/execution/      │
│                          │      │      trades              │
│ Headers:                 │      │                          │
│ Authorization: Bearer    │      │ Headers:                 │
│ {token}                  │      │ Authorization: Bearer    │
│                          │      │ {token}                  │
└────────┬─────────────────┘      └──────────┬───────────────┘
         │                                   │
         ▼ (takes 200ms)                    ▼ (takes 200ms)
┌──────────────────────────────────────────────────────┐
│ API GATEWAY Processes Requests                       │
│                                                      │
│ 1. Extract token from Authorization header         │
│ 2. Decode JWT (verify signature & expiration)      │
│ 3. If expired → 401, trigger token refresh         │
│ 4. Get user_id from token payload                  │
│ 5. Query WALLETS[user_id]                          │
│ 6. Query TRANSACTIONS[user_id]                      │
│ 7. Return JSON response                            │
└────────┬────────────────────────────────────┬──────┘
         │                                    │
         ▼                                    ▼
    {wallet}                            {trades[]}
    balance: 10000                       [{
    available: 10000                       trade_id: xxx,
    locked: 0                              symbol: BTC,
    currency: USD                          side: BUY,
    ...                                    quantity: 0.5,
                                          price: 45000,
                                          status: pending,
                                          ...
                                        }]
         │                                    │
         ▼                                    ▼
┌──────────────────────────────────────────────────────┐
│ FRONTEND - Update UI Components                      │
│                                                      │
│ 1. BalanceCard Component                            │
│    Shows: $10,000.00                                │
│                                                      │
│ 2. TradesCard Component                             │
│    Shows: 0/3 trades today                          │
│                                                      │
│ 3. TransactionHistory Component                     │
│    Shows: Initial deposit $10,000                   │
│                                                      │
│ 4. RiskMetrics Component                            │
│    Shows: Account health status                     │
└────────────────────────────────────────────────────┘
```

---

## WALLET - DEPOSIT FLOW

```
┌─────────────────────────────────────────┐
│ User on Wallet Page                     │
│ Current Balance: $10,000.00              │
│                                         │
│ [Deposit Tab]                           │
│ Amount: [5000]                          │
│ [Deposit Button]                        │
└──────────┬────────────────────────────┬─┘
           │                            │
           ▼ Form Validation            │
    Amount >= 0?                        │
    Yes → Continue                      │
    No → Show error                     │
           │                            │
           ▼                            │
    POST /api/wallet/deposit            │
    {amount: 5000, currency: USD}       │
           │                            │
           ▼ (takes 100ms)              │
┌─────────────────────────────────────────┐
│ API GATEWAY - Process Deposit           │
│                                         │
│ 1. Get user from token                 │
│ 2. Get wallet: WALLETS[user_id]        │
│ 3. Update balance                      │
│    wallet.balance += 5000               │
│    wallet.available_balance += 5000     │
│                                         │
│ 4. Create transaction record            │
│    TRANSACTIONS[user_id].append({       │
│      type: "deposit",                  │
│      amount: 5000,                     │
│      status: "completed",              │
│      timestamp: now                    │
│    })                                   │
│                                         │
│ 5. Return updated wallet                │
└──────────┬────────────────────────────┘
           │
           ▼
    {wallet}
    balance: 15000 (10000 + 5000)
    available_balance: 15000
           │
           ▼ Update UI
┌─────────────────────────────────────────┐
│ FRONTEND - Update Display                │
│                                         │
│ 1. Show success message                 │
│    "Deposit successful!"                │
│                                         │
│ 2. Update balance display               │
│    Total Balance: $15,000.00            │
│                                         │
│ 3. Update transaction list              │
│    + Deposit: $5,000 (completed)        │
│                                         │
│ 4. Refresh wallet store                 │
│    useWalletStore.wallet = response     │
└─────────────────────────────────────────┘
```

---

## SECURITY FLOW - UNAUTHORIZED ACCESS ATTEMPT

```
┌──────────────────────────────────────┐
│ User opens new Incognito window      │
│ Tries to access:                     │
│ http://localhost:3001/dashboard      │
└─────────┬────────────────────────────┘
          │
          ▼ Route Protection Check
┌──────────────────────────────────────┐
│ Middleware (middleware.ts)            │
│                                      │
│ Check: Is user authenticated?         │
│ Check localStorage for auth_token    │
│ ✗ Token not found                    │
│                                      │
│ → Redirect to /login                 │
└─────────┬────────────────────────────┘
          │
          ▼
┌──────────────────────────────────────┐
│ Login Page                           │
│ User must authenticate               │
│ Cannot bypass authentication         │
└──────────────────────────────────────┘

---

Alternative: API Call without token

GET /api/wallet/balance
(No Authorization header)
             │
             ▼
┌──────────────────────────────────────┐
│ API GATEWAY                          │
│                                      │
│ 1. Check for Authorization header   │
│    Header = None                     │
│ 2. Reject request                    │
│                                      │
│ Response: 401 Unauthorized           │
│ {                                    │
│   "status": "error",                 │
│   "code": "UNAUTHORIZED",            │
│   "message": "Unauthorized"          │
│ }                                    │
└──────────────────────────────────────┘
```

---

## TOKEN REFRESH FLOW (Auto-triggered on 401)

```
┌───────────────────────────────────────────┐
│ Access Token Expires (15 min after login) │
└─────────┬─────────────────────────────────┘
          │
          ▼
    User makes API call
    GET /api/wallet/balance
    Headers: Authorization: Bearer {expired_token}
          │
          ▼
┌───────────────────────────────────────────┐
│ API GATEWAY                               │
│                                           │
│ 1. Decode JWT                             │
│ 2. Check expiration                       │
│    exp: 1234567890                        │
│    current: 1234567920                    │
│    ✗ EXPIRED (20 seconds past expiry)     │
│                                           │
│ 3. Return 401 Unauthorized                │
└─────────┬─────────────────────────────────┘
          │
          ▼ (Axios interceptor catches 401)
┌───────────────────────────────────────────┐
│ FRONTEND - Response Interceptor            │
│ (lib/api.ts)                              │
│                                           │
│ if (error.status === 401) {               │
│   // Try to refresh token                │
│                                           │
│   refreshToken = localStorage.getItem(    │
│     'refresh_token'                       │
│   )                                       │
│                                           │
│   POST /api/auth/refresh                  │
│   {refresh_token: refreshToken}           │
└──────────┬───────────────────────────────┘
           │
           ▼ (takes 100ms)
┌───────────────────────────────────────────┐
│ API GATEWAY - Token Refresh                │
│                                           │
│ 1. Decode refresh token                   │
│ 2. Verify it's valid                      │
│ 3. Create NEW access token                │
│ 4. Return new token                       │
│                                           │
│ Response:                                 │
│ {                                         │
│   access_token: "eyJ...new..."           │
│ }                                         │
└──────────┬───────────────────────────────┘
           │
           ▼
┌───────────────────────────────────────────┐
│ FRONTEND - Store New Token                 │
│                                           │
│ localStorage.setItem(                     │
│   'auth_token',                           │
│   newAccessToken                          │
│ )                                         │
│                                           │
│ // Retry original request                 │
│ GET /api/wallet/balance                   │
│ Headers: Authorization: Bearer            │
│          {newAccessToken}                 │
└──────────┬───────────────────────────────┘
           │
           ▼
        Success! 200 OK
        {wallet data}
```

---

## DATA PERSISTENCE DURING SESSION

```
Session Start (Server running)
    │
    ├─ USERS = {}           (Empty)
    ├─ WALLETS = {}         (Empty)
    ├─ TRANSACTIONS = {}    (Empty)
    │
    ▼

User 1 Registers
    │
    ├─ USERS = {
    │   "user1@example.com": {id, name, ...}
    │ }
    │
    ├─ WALLETS = {
    │   "user_abc123": {balance: 10000, ...}
    │ }
    │
    └─ TRANSACTIONS = {
        "user_abc123": [
          {type: initial, amount: 10000, ...}
        ]
      }

User 1 Deposits $5,000
    │
    ├─ WALLETS["user_abc123"].balance = 15000
    │
    └─ TRANSACTIONS["user_abc123"] = [
        {type: initial, ...},
        {type: deposit, amount: 5000, ...}
      ]

User 2 Registers
    │
    └─ New user isolated in USERS, WALLETS, TRANSACTIONS

Browser Refresh (Page reload)
    │
    └─ Data persists (same server process)

Server Restarts (API Gateway process killed)
    │
    └─ Data LOST (in-memory storage)
        New users must register again
        To persist: Use PostgreSQL database
```

---

## ARCHITECTURE OVERVIEW

```
                    User's Browser
                         │
                http://localhost:3001
                         │
                    ┌────▼────┐
                    │Frontend  │
                    │Next.js   │
                    │React     │
                    └────┬────┘
                         │
        Axios + Interceptors
        JWT Token Management
        Zustand Store
                         │
        ┌────────────────┼────────────────┐
        │                │                │
        │                │                │
    ┌───▼──────────────────────────────┐
    │ API GATEWAY (localhost:9000)      │
    │                                   │
    │ ┌─────────────────────────────┐  │
    │ │ Auth Layer                  │  │
    │ │ • Register                  │  │
    │ │ • Login                     │  │
    │ │ • Refresh Token             │  │
    │ │ • Get Profile               │  │
    │ └─────────────────────────────┘  │
    │                                   │
    │ ┌─────────────────────────────┐  │
    │ │ Wallet Layer                │  │
    │ │ • Get Balance               │  │
    │ │ • Deposit                   │  │
    │ │ • Withdraw                  │  │
    │ │ • Transactions              │  │
    │ └─────────────────────────────┘  │
    │                                   │
    │ ┌─────────────────────────────┐  │
    │ │ Service Proxy               │  │
    │ │ • Data Service (8001)       │  │
    │ │ • Feature Service (8002)    │  │
    │ │ • Strategy Service (8003)   │  │
    │ │ • Execution Service (8004)  │  │
    │ │ • Backtest Service (8005)   │  │
    │ └─────────────────────────────┘  │
    │                                   │
    └─────────────────────────────────┘
                    │
        ┌───────────┼───────────┐
        │           │           │
    ┌───▼──┐   ┌────▼────┐  ┌──▼──┐
    │ DATA │   │ WALLETS │  │ TXN  │
    │ {..} │   │ {...}   │  │{...} │
    │      │   │         │  │      │
    └──────┘   └─────────┘  └──────┘
    In-Memory Dictionaries
    Session-Based Storage
    Lost on Server Restart
```

---

## DEPLOYMENT FOR PRODUCTION

```
Current Setup (Development)
├─ In-memory storage
├─ No HTTPS
├─ Single instance
└─ Localhost only

Production Setup
├─ PostgreSQL Database
│  └─ Persistent storage
│
├─ API Gateway
│  ├─ Running on HTTPS
│  ├─ Auto-scaling
│  ├─ Load balancing
│  └─ Horizontal scaling
│
├─ Frontend CDN
│  ├─ Cloudflare
│  ├─ Static assets cached
│  └─ Global distribution
│
├─ Docker Services
│  ├─ Kubernetes orchestration
│  ├─ Auto-scaling
│  └─ High availability
│
└─ Monitoring
   ├─ Datadog/NewRelic APM
   ├─ Error tracking (Sentry)
   ├─ Log aggregation (ELK)
   └─ Alerts & notifications
```

---

That's the complete system flow! Every request, every response, and every piece of data flow follows these patterns.

