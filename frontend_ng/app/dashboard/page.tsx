'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/lib/auth-context';
import { useWalletStore, useTradingStore, useRiskStore } from '@/lib/store';
import BalanceCard from '@/components/dashboard/BalanceCard';
import TradesCard from '@/components/dashboard/TradesCard';
import RiskCard from '@/components/dashboard/RiskCard';
import ActivityCard from '@/components/dashboard/ActivityCard';
import SystemStatus from '@/components/dashboard/SystemStatus';

export default function DashboardPage() {
  const router = useRouter();
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  
  // Redirect to login if not authenticated
  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      router.push('/login?reason=not_authenticated');
    }
  }, [isAuthenticated, authLoading, router]);
  const { wallet, fetchWallet } = useWalletStore();
  const { trades, tradesUsedToday, maxTradesPerDay, fetchTrades } = useTradingStore();
  const { metrics, fetchMetrics } = useRiskStore();

  useEffect(() => {
    // Only fetch data if authenticated
    if (isAuthenticated && !authLoading) {
      fetchWallet();
      fetchTrades();
      fetchMetrics();

      // Refresh every 30 seconds
      const interval = setInterval(() => {
        fetchWallet();
        fetchMetrics();
      }, 30000);

      return () => clearInterval(interval);
    }
  }, [isAuthenticated, authLoading, fetchWallet, fetchMetrics, fetchTrades]);

  // Show loading while checking authentication
  if (authLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Loading...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Page Title */}
      <div>
        <h1 className="text-3xl font-bold">Dashboard</h1>
        <p className="text-muted-foreground">Welcome back! Here's your trading overview.</p>
      </div>

      {/* Top Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <BalanceCard wallet={wallet} />

        <div className="trading-card">
          <div className="text-sm text-muted-foreground mb-2">Daily Trades</div>
          <div className="text-3xl font-bold mb-2">
            {tradesUsedToday}/{maxTradesPerDay}
          </div>
          <p className="text-sm text-muted-foreground">
            {maxTradesPerDay - tradesUsedToday} remaining today
          </p>
        </div>

        {metrics && (
          <>
            <div className="trading-card">
              <div className="text-sm text-muted-foreground mb-2">Portfolio P&L</div>
              <div className={`text-3xl font-bold mb-2 ${(metrics.total_pnl || 0) >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                {(metrics.total_pnl || 0) >= 0 ? '+' : ''} ${(metrics.total_pnl || 0).toFixed(2)}
              </div>
              <p className={`text-sm ${(metrics.pnl_percent || 0) >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                {(metrics.pnl_percent || 0) >= 0 ? '+' : ''} {(metrics.pnl_percent || 0).toFixed(2)}%
              </p>
            </div>

            <div className="trading-card">
              <div className="text-sm text-muted-foreground mb-2">Max Drawdown</div>
              <div className="text-3xl font-bold mb-2 text-orange-600">
                -{(metrics.max_drawdown * 100).toFixed(2)}%
              </div>
              <p className="text-sm text-muted-foreground">Historical decline</p>
            </div>
          </>
        )}
      </div>

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <TradesCard trades={trades} />
          <ActivityCard />
        </div>

        <div className="space-y-6">
          <RiskCard metrics={metrics} />
          <SystemStatus />
        </div>
      </div>
    </div>
  );
}
