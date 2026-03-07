import { NextRequest, NextResponse } from 'next/server';
import { corsConfig } from '@/lib/cors-config';
import { securityHeaders } from '@/lib/security-headers';

/**
 * Next.js Middleware
 * Applies security headers and CORS to all requests
 */

export function middleware(request: NextRequest) {
  const response = NextResponse.next();

  // Apply security headers
  Object.entries(securityHeaders).forEach(([key, value]) => {
    response.headers.set(key, value);
  });

  // Apply CORS headers
  const origin = request.headers.get('origin');
  const isAllowedOrigin = corsConfig.allowedOrigins && corsConfig.allowedOrigins.length > 0 
    ? corsConfig.allowedOrigins.includes(origin || '')
    : false;

  if (isAllowedOrigin || process.env.NODE_ENV === 'development') {
    response.headers.set('Access-Control-Allow-Origin', origin || '*');
    if (corsConfig.allowedMethods) {
      response.headers.set('Access-Control-Allow-Methods', corsConfig.allowedMethods.join(', '));
    }
    if (corsConfig.allowedHeaders) {
      response.headers.set(
        'Access-Control-Allow-Headers',
        corsConfig.allowedHeaders.join(', ')
      );
    }
    response.headers.set('Access-Control-Allow-Credentials', 'true');
  }

  // Redirect HTTP to HTTPS in production
  if (
    process.env.NODE_ENV === 'production' &&
    request.headers.get('x-forwarded-proto') !== 'https'
  ) {
    const url = request.nextUrl.clone();
    url.protocol = 'https:';
    return NextResponse.redirect(url);
  }

  // NOTE: Authentication is handled client-side via auth-context and localStorage
  // Server-side middleware does NOT redirect - client-side ProtectedRoute components handle redirects
  // This allows for better UX and flexibility with JWT token management in localStorage

  return response;
}

// Configure which routes the middleware applies to
export const config = {
  matcher: [
    // Apply to all routes
    '/((?!_next|static|favicon.ico).*)',
  ],
};

// Custom security config
const securityConfig = {
  methods: 'GET, POST, PUT, DELETE, PATCH, OPTIONS',
  headers: 'Content-Type, Authorization, X-Requested-With, Idempotency-Key',
  allowedOrigins: corsConfig.allowedOrigins || [],
};
