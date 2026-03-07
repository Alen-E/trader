# Frontend Quick Start Guide

## Prerequisites

- Node.js 18+ (verify with `node --version`)
- npm 9+ or yarn (verify with `npm --version`)
- Backend API Gateway running on http://localhost:9000

## Installation

### 1. Navigate to frontend directory
```bash
cd frontend_ng
```

### 2. Install dependencies
```bash
npm install
# or
yarn install
```

## Running the Development Server

### Start frontend
```bash
npm run dev
# or
yarn dev
```

The application will be available at: **http://localhost:3000**

## Environment Configuration

### Create `.env.local` (if not exists)
```env
NEXT_PUBLIC_API_URL=http://localhost:9000
```

### For Docker deployment
```env
NEXT_PUBLIC_API_URL=http://api-gateway:9000
```

## Building for Production

### Build the application
```bash
npm run build
```

### Start production server
```bash
npm run start
```

## Testing

### Run unit tests
```bash
npm run test
```

### Run E2E tests with Playwright
```bash
npm run test:e2e
```

### Type checking
```bash
npm run type-check
```

### Format code with Prettier
```bash
npm run format
```

## Project Structure

```
frontend_ng/
├── app/
│   ├── dashboard/           # Dashboard pages
│   │   ├── wallet/
│   │   ├── trading/
│   │   ├── history/
│   │   ├── risk/
│   │   ├── subscription/
│   │   ├── settings/
│   │   └── admin/
│   ├── login/               # Auth pages
│   ├── register/
│   ├── layout.tsx           # Root layout
│   ├── globals.css          # Global styles
│   └── middleware.ts        # Auth middleware
├── components/
│   └── dashboard/           # Reusable components
├── lib/
│   ├── api.ts              # API client (Axios)
│   ├── store.ts            # State management (Zustand)
│   └── types.ts            # TypeScript types
├── public/                  # Static assets
└── package.json
```

## Key Features

### Pages (8 total)
1. **Dashboard** (`/dashboard`) - Overview and metrics
2. **Wallet** (`/dashboard/wallet`) - Deposits/withdrawals
3. **Trading** (`/dashboard/trading`) - Trade execution
4. **History** (`/dashboard/history`) - Trade history
5. **Risk** (`/dashboard/risk`) - Risk management
6. **Subscription** (`/dashboard/subscription`) - Plan management
7. **Settings** (`/dashboard/settings`) - User preferences
8. **Admin Panel** (`/dashboard/admin`) - Admin only

### Features
- ✅ JWT authentication with token refresh
- ✅ Role-based access control (USER, PREMIUM, ADMIN)
- ✅ Form validation and error handling
- ✅ Loading states and skeletons
- ✅ Dark professional theme
- ✅ Responsive design
- ✅ Real-time state management
- ✅ API error handling with retry logic

## Troubleshooting

### Port 3000 already in use
```bash
# Kill process on port 3000
npx kill-port 3000

# Or use different port
PORT=3001 npm run dev
```

### API not connecting
1. Verify API Gateway is running: `curl http://localhost:9000/health`
2. Check `NEXT_PUBLIC_API_URL` in `.env.local`
3. Ensure CORS is enabled in API Gateway

### Build failing
```bash
# Clear cache and reinstall
rm -rf .next node_modules
npm install
npm run build
```

### Type errors
```bash
# Run type check to see all errors
npm run type-check

# Fix all fixable issues
npx eslint --fix .
```

## Common Commands

```bash
# Development
npm run dev              # Start dev server on :3000

# Production
npm run build           # Build for production
npm run start           # Start production server

# Code Quality
npm run type-check      # Check TypeScript
npm run lint            # Run ESLint
npm run format          # Format with Prettier
npm run test            # Run unit tests
npm run test:e2e        # Run E2E tests
```

## API Integration

### All API calls use the centralized client in `lib/api.ts`

Example:
```typescript
import { apiService } from '@/lib/api';

// Login
const response = await apiService.login(email, password);

// Get wallet
const wallet = await apiService.getWallet();

// Execute trade
const trade = await apiService.executeTrade({
  symbol: 'AAPL',
  side: 'BUY',
  quantity: 10,
  price: 150,
  order_type: 'MARKET'
});
```

## State Management

Using Zustand for global state:

```typescript
import { useStore } from '@/lib/store';

export default function MyComponent() {
  const { user, setUser, logout } = useStore();
  
  return (
    <div>
      <p>Hello {user?.email}</p>
      <button onClick={logout}>Logout</button>
    </div>
  );
}
```

## Browser Support

- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## Performance Tips

1. **Code Splitting**: Each page is automatically code-split
2. **Image Optimization**: Use Next.js `Image` component
3. **Static Generation**: Use `generateStaticParams()` for dynamic routes
4. **Caching**: API responses cached with React Query (optional)

## Security Best Practices

- ✅ HTTPS in production (configured)
- ✅ CSRF protection (Next.js handles)
- ✅ XSS prevention (React escapes by default)
- ✅ No sensitive data in localStorage (JWT in httpOnly cookie)
- ✅ Content Security Policy headers (configured)

## Deployment Options

### Docker
```bash
docker build -t ai-trader-frontend .
docker run -p 3000:3000 ai-trader-frontend
```

### Vercel (Recommended)
```bash
npx vercel login
npx vercel
```

### Traditional Server
```bash
npm run build
pm2 start npm --name "ai-trader-frontend" -- start
```

## Getting Help

### Documentation
- [Next.js Docs](https://nextjs.org/docs)
- [TypeScript Docs](https://www.typescriptlang.org)
- [Tailwind CSS](https://tailwindcss.com)
- [Zustand](https://github.com/pmndrs/zustand)

### Common Issues
- Check build logs: `npm run build`
- Check API connectivity: `curl http://localhost:9000/health`
- Check browser console for JS errors

---

**Ready to run**: `npm install && npm run dev`

Next: Open http://localhost:3000 and login!
