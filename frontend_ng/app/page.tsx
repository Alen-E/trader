'use client';

import Link from 'next/link';
import { ArrowRight, Zap, Shield, TrendingUp } from 'lucide-react';
import { useAuth } from '@/lib/auth-context';
import { useRouter } from 'next/navigation';
import { useEffect } from 'react';

export default function Home() {
  const { isAuthenticated, isAdmin } = useAuth();
  const router = useRouter();

  useEffect(() => {
    // Redirect authenticated users to their dashboard
    if (isAuthenticated) {
      router.push(isAdmin ? '/dashboard/admin' : '/dashboard');
    }
  }, [isAuthenticated, isAdmin, router]);

  return (
    <div className="min-h-screen dark:bg-slate-900 dark:text-white">
      {/* Navigation - Only for non-authenticated users */}
      {!isAuthenticated && (
        <nav className="flex items-center justify-between border-b border-border px-6 py-4">
          <div className="text-2xl font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
            AI Trader
          </div>
          <div className="flex gap-4">
            <Link
              href="/login"
              className="px-6 py-2 text-foreground hover:text-accent transition-colors"
            >
              Login
            </Link>
            <Link
              href="/register"
              className="px-6 py-2 bg-accent text-accent-foreground rounded-lg hover:bg-accent/90 transition-colors"
            >
              Get Started
            </Link>
          </div>
        </nav>
      )}

      {/* Hero Section */}
      <section className="px-6 py-24 text-center">
        <h1 className="text-5xl md:text-7xl font-bold mb-6">
          Professional Trading Platform
        </h1>
        <p className="text-xl text-muted-foreground mb-8 max-w-2xl mx-auto">
          Trade with control. Enterprise-grade infrastructure with custodial wallets,
          advanced risk management, and real-time market data.
        </p>
        <div className="flex gap-4 justify-center mb-16">
          <Link
            href="/register"
            className="px-8 py-3 bg-accent text-accent-foreground rounded-lg hover:bg-accent/90 transition-colors flex items-center gap-2"
          >
            Start Trading <ArrowRight className="w-4 h-4" />
          </Link>
          <Link
            href="/login"
            className="px-8 py-3 border border-border rounded-lg hover:bg-muted transition-colors"
          >
            Sign In
          </Link>
        </div>

        {/* Features Grid */}
        <div className="grid md:grid-cols-3 gap-8 max-w-6xl mx-auto mt-20">
          <div className="p-8 rounded-lg border border-border bg-card">
            <Zap className="w-12 h-12 text-accent mx-auto mb-4" />
            <h3 className="text-xl font-semibold mb-2">Lightning Fast</h3>
            <p className="text-muted-foreground">
              Execute trades in milliseconds with our optimized infrastructure
            </p>
          </div>

          <div className="p-8 rounded-lg border border-border bg-card">
            <Shield className="w-12 h-12 text-accent mx-auto mb-4" />
            <h3 className="text-xl font-semibold mb-2">Secure & Custodial</h3>
            <p className="text-muted-foreground">
              Your assets are protected with enterprise-grade security and internal ledger
            </p>
          </div>

          <div className="p-8 rounded-lg border border-border bg-card">
            <TrendingUp className="w-12 h-12 text-accent mx-auto mb-4" />
            <h3 className="text-xl font-semibold mb-2">Advanced Analytics</h3>
            <p className="text-muted-foreground">
              Real-time risk management, performance metrics, and strategy analytics
            </p>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-border px-6 py-8 text-center text-muted-foreground">
        <p>&copy; 2028 AI Trader. All rights reserved. | Enterprise Edition v1.0</p>
      </footer>
    </div>
  );
}
