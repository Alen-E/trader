import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';
import { ToastProvider } from '@/providers/ToastProvider';
import { AuthProvider } from '@/lib/auth-context';

const inter = Inter({ subsets: ['latin'] });

export const metadata: Metadata = {
  title: 'AI Trader - Professional Trading Platform',
  description: 'Enterprise-grade algorithmic trading platform with custodial wallets',
  keywords: ['trading', 'platform', 'algorithmic', 'crypto', 'risk management'],
  authors: [{ name: 'AI Trader Team' }],
  creator: 'AI Trader',
  openGraph: {
    type: 'website',
    locale: 'en_US',
    url: 'https://aitrader.example.com',
    siteName: 'AI Trader',
  },
  twitter: {
    card: 'summary_large_image',
    title: 'AI Trader',
    description: 'Professional Trading Platform',
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
      </head>
      <body className={inter.className}>
        <AuthProvider>
          <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100 dark:from-slate-950 dark:to-slate-900">
            <ToastProvider />
            {children}
          </div>
        </AuthProvider>
      </body>
    </html>
  );
}
