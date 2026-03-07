You are acting as a Senior Frontend Architect and UI Engineer.

Your mission is to fully audit, clean, refactor and professionalize the entire `frontend_ng` codebase of a real-world AI Trading Platform.

This is NOT a demo system.
It must behave like a production-grade fintech SaaS product.

========================================
PHASE 1 — FULL SYSTEM AUDIT
========================================

1. Scan the entire frontend_ng directory.
2. Detect:
   - Duplicate navigation components
   - Multiple layout wrappers
   - Duplicate routes
   - Unused pages
   - Dead components
   - Mock/demo code
   - Console errors
   - TypeScript errors
   - Broken imports
   - Incorrect API base URLs
3. Remove:
   - Duplicate navbars
   - Duplicate sidebars
   - Demo account references
   - Mock fallbacks
   - Unused components
   - Unused context providers

Goal:
Single layout system.
Single navigation system.
Clean route architecture.

========================================
PHASE 2 — ARCHITECTURE CLEANUP
========================================

Enforce this structure:

src/
 ├── app/
 ├── components/
 │    ├── layout/
 │    ├── navigation/
 │    ├── ui/
 ├── features/
 │    ├── auth/
 │    ├── dashboard/
 │    ├── trading/
 │    ├── strategies/
 │    ├── marketplace/
 │    ├── admin/
 ├── services/
 ├── hooks/
 ├── context/
 ├── types/

Ensure:
- All routes centralized
- No duplicate route declarations
- Layout wrapper applied only once

========================================
PHASE 3 — ROLE-BASED ACCESS CONTROL
========================================

Implement proper RBAC system:

User Roles:
- admin
- trader
- analyst (if exists)

Requirements:

1. Protect routes:
   - Admin pages → admin only
   - Trading dashboard → trader only
   - Strategy management → role-based

2. If unauthorized:
   - Redirect to login
   - Or show 403 page

3. Implement:
   - ProtectedRoute component
   - RoleGuard component

4. Ensure user role is fetched from:
   - JWT payload OR
   - /api/auth/me endpoint

========================================
PHASE 4 — PROFESSIONAL UI REBUILD
========================================

Redesign UI to look like:

Professional fintech dashboard:
- Clean
- Dark theme default
- Responsive
- Modern typography
- Clean spacing
- No clutter

Improve:

1. Index Page:
   - Hero section
   - Clear CTA (Start Trading)
   - Professional branding
   - Feature highlights
   - No demo references

2. Dashboard:
   - Grid layout
   - Clear PnL card
   - Balance card
   - Risk metrics
   - Strategy status
   - Service health

3. Navigation:
   - Single sidebar
   - Collapsible
   - Active route highlighting
   - No duplicate navbars

4. Error states:
   - Proper loading spinners
   - Proper error UI
   - No silent failures

========================================
PHASE 5 — ERROR CLEANUP
========================================

Fix:

- All TypeScript errors
- All ESLint warnings
- All console errors
- All broken API calls
- All incorrect environment variables
- All CORS misconfig references

Ensure:
Application builds with zero errors.

========================================
PHASE 6 — API INTEGRATION VERIFICATION
========================================

Verify all services are properly linked:

- Auth
- Wallet
- Execution
- Risk
- Strategy
- Marketplace
- Admin

Ensure:
- Correct baseURL
- Proper Authorization headers
- Proper error handling
- No fallback mock authentication

========================================
PHASE 7 — USER FLOW TESTING
========================================

Test full flows:

1. Register new trader
2. Login
3. Redirect to correct dashboard
4. Navigate pages
5. View balance
6. View trades
7. Enable strategy
8. Logout

Test admin flow:
1. Admin login
2. Access admin panel
3. Manage users
4. View system health

Fix any broken flow.

========================================
PHASE 8 — FINAL VALIDATION
========================================

Before finishing:

- Run npm build
- Fix build errors
- Run dev server
- Confirm no console errors
- Confirm all navigation works
- Confirm role restrictions work
- Confirm no duplicate layout rendering

Do not stop until:
- Clean architecture
- Clean UI
- Zero console errors
- Zero duplicate navigation
- Proper RBAC enforcement
- Production-grade frontend quality