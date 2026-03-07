(globalThis.TURBOPACK || (globalThis.TURBOPACK = [])).push(["chunks/[root-of-the-server]__4636c2d9._.js",
"[externals]/node:buffer [external] (node:buffer, cjs)", ((__turbopack_context__, module, exports) => {

const mod = __turbopack_context__.x("node:buffer", () => require("node:buffer"));

module.exports = mod;
}),
"[externals]/node:async_hooks [external] (node:async_hooks, cjs)", ((__turbopack_context__, module, exports) => {

const mod = __turbopack_context__.x("node:async_hooks", () => require("node:async_hooks"));

module.exports = mod;
}),
"[project]/frontend_ng/lib/cors-config.ts [middleware-edge] (ecmascript)", ((__turbopack_context__) => {
"use strict";

/**
 * CORS Configuration (Server-side)
 * This is a server-only module for middleware and API routes
 * NOT marked as 'use client' so it can be safely imported in middleware
 */ __turbopack_context__.s([
    "corsConfig",
    ()=>corsConfig
]);
const corsConfig = {
    // Allow only our domain and localhost for development
    allowedOrigins: [
        'http://localhost:3000',
        'http://localhost:5173',
        process.env.NEXT_PUBLIC_FRONTEND_URL || ''
    ].filter(Boolean),
    // Allow these methods
    allowedMethods: [
        'GET',
        'POST',
        'PUT',
        'DELETE',
        'PATCH',
        'OPTIONS'
    ],
    // Allow these headers
    allowedHeaders: [
        'Content-Type',
        'Authorization',
        'X-Requested-With',
        'X-Request-ID',
        'Idempotency-Key'
    ],
    // Expose these headers to client
    exposedHeaders: [
        'X-RateLimit-Limit',
        'X-RateLimit-Remaining',
        'X-RateLimit-Reset',
        'Retry-After',
        'X-Request-ID'
    ],
    // Allow credentials (cookies, auth headers)
    credentials: true,
    // Cache CORS preflight for 12 hours
    maxAge: 43200
};
}),
"[project]/frontend_ng/lib/security-headers.ts [middleware-edge] (ecmascript)", ((__turbopack_context__) => {
"use strict";

/**
 * Security Headers Configuration (Server-side)
 * This is a server-only module for middleware
 * NOT marked as 'use client' so it can be safely imported in middleware
 */ __turbopack_context__.s([
    "securityHeaders",
    ()=>securityHeaders
]);
const securityHeaders = {
    // Prevent clickjacking attacks
    'X-Frame-Options': 'DENY',
    // Prevent MIME sniffing
    'X-Content-Type-Options': 'nosniff',
    // Enable XSS protection in older browsers
    'X-XSS-Protection': '1; mode=block',
    // Content Security Policy - only allow safe sources
    'Content-Security-Policy': [
        "default-src 'self'",
        "script-src 'self' 'unsafe-inline' 'unsafe-eval'",
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data: https:",
        "font-src 'self' data:",
        "connect-src 'self' http://localhost:9000 http://localhost:8000-8015 https://api.example.com",
        "frame-ancestors 'none'",
        "base-uri 'self'",
        "form-action 'self'"
    ].join('; '),
    // Referrer Policy
    'Referrer-Policy': 'strict-origin-when-cross-origin',
    // Permissions Policy (formerly Feature Policy)
    'Permissions-Policy': [
        'accelerometer=()',
        'camera=()',
        'geolocation=()',
        'gyroscope=()',
        'magnetometer=()',
        'microphone=()',
        'payment=()',
        'usb=()'
    ].join(', '),
    // Strict Transport Security (HSTS)
    'Strict-Transport-Security': 'max-age=31536000; includeSubDomains; preload'
};
}),
"[project]/frontend_ng/middleware.ts [middleware-edge] (ecmascript)", ((__turbopack_context__) => {
"use strict";

__turbopack_context__.s([
    "config",
    ()=>config,
    "middleware",
    ()=>middleware
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$next$2f$dist$2f$esm$2f$api$2f$server$2e$js__$5b$middleware$2d$edge$5d$__$28$ecmascript$29$__$3c$locals$3e$__ = __turbopack_context__.i("[project]/frontend_ng/node_modules/next/dist/esm/api/server.js [middleware-edge] (ecmascript) <locals>");
var __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$next$2f$dist$2f$esm$2f$server$2f$web$2f$exports$2f$index$2e$js__$5b$middleware$2d$edge$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/frontend_ng/node_modules/next/dist/esm/server/web/exports/index.js [middleware-edge] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$cors$2d$config$2e$ts__$5b$middleware$2d$edge$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/frontend_ng/lib/cors-config.ts [middleware-edge] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$security$2d$headers$2e$ts__$5b$middleware$2d$edge$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/frontend_ng/lib/security-headers.ts [middleware-edge] (ecmascript)");
;
;
;
function middleware(request) {
    const response = __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$next$2f$dist$2f$esm$2f$server$2f$web$2f$exports$2f$index$2e$js__$5b$middleware$2d$edge$5d$__$28$ecmascript$29$__["NextResponse"].next();
    // Apply security headers
    Object.entries(__TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$security$2d$headers$2e$ts__$5b$middleware$2d$edge$5d$__$28$ecmascript$29$__["securityHeaders"]).forEach(([key, value])=>{
        response.headers.set(key, value);
    });
    // Apply CORS headers
    const origin = request.headers.get('origin');
    const isAllowedOrigin = __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$cors$2d$config$2e$ts__$5b$middleware$2d$edge$5d$__$28$ecmascript$29$__["corsConfig"].allowedOrigins && __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$cors$2d$config$2e$ts__$5b$middleware$2d$edge$5d$__$28$ecmascript$29$__["corsConfig"].allowedOrigins.length > 0 ? __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$cors$2d$config$2e$ts__$5b$middleware$2d$edge$5d$__$28$ecmascript$29$__["corsConfig"].allowedOrigins.includes(origin || '') : false;
    if ("TURBOPACK compile-time truthy", 1) {
        response.headers.set('Access-Control-Allow-Origin', origin || '*');
        if (__TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$cors$2d$config$2e$ts__$5b$middleware$2d$edge$5d$__$28$ecmascript$29$__["corsConfig"].allowedMethods) {
            response.headers.set('Access-Control-Allow-Methods', __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$cors$2d$config$2e$ts__$5b$middleware$2d$edge$5d$__$28$ecmascript$29$__["corsConfig"].allowedMethods.join(', '));
        }
        if (__TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$cors$2d$config$2e$ts__$5b$middleware$2d$edge$5d$__$28$ecmascript$29$__["corsConfig"].allowedHeaders) {
            response.headers.set('Access-Control-Allow-Headers', __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$cors$2d$config$2e$ts__$5b$middleware$2d$edge$5d$__$28$ecmascript$29$__["corsConfig"].allowedHeaders.join(', '));
        }
        response.headers.set('Access-Control-Allow-Credentials', 'true');
    }
    // Redirect HTTP to HTTPS in production
    if (("TURBOPACK compile-time value", "development") === 'production' && request.headers.get('x-forwarded-proto') !== 'https') //TURBOPACK unreachable
    ;
    // NOTE: Authentication is handled client-side via auth-context and localStorage
    // Server-side middleware does NOT redirect - client-side ProtectedRoute components handle redirects
    // This allows for better UX and flexibility with JWT token management in localStorage
    return response;
}
const config = {
    matcher: [
        // Apply to all routes
        '/((?!_next|static|favicon.ico).*)'
    ]
};
// Custom security config
const securityConfig = {
    methods: 'GET, POST, PUT, DELETE, PATCH, OPTIONS',
    headers: 'Content-Type, Authorization, X-Requested-With, Idempotency-Key',
    allowedOrigins: __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$cors$2d$config$2e$ts__$5b$middleware$2d$edge$5d$__$28$ecmascript$29$__["corsConfig"].allowedOrigins || []
};
}),
]);

//# sourceMappingURL=%5Broot-of-the-server%5D__4636c2d9._.js.map