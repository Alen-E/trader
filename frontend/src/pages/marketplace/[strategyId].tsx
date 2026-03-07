/**
 * Strategy Detail Page
 *
 * Detailed view of a single strategy including:
 * - Full metadata and description
 * - Historical performance (equity curve chart)
 * - Performance metrics table
 * - Fee structure
 * - Version history
 * - Deprecation info (if applicable)
 * - Subscription controls
 */

import { useState } from 'react';
import { useRouter } from 'next/router';
import { ErrorBoundary } from '@/components/error-boundary';
import { ProtectedRoute } from '@/components/protected-route';
import { useAuth } from '@/lib/auth-store';
import { useQuery } from '@tanstack/react-query';

interface StrategyDetail {
  strategy_id: string;
  name: string;
  version: string;
  description: string;
  supported_symbols: string[];
  timeframe: string;
  author: string;
  ai_score?: number;
  risk_profile: string;
  category: string;
  total_pnl: number;
  sharpe_ratio?: number;
  max_drawdown?: number;
  win_rate?: number;
  volatility?: number;
  is_deprecated: boolean;
  deprecation_reason?: string;
  replacement_strategy_id?: string;
  new_subscriptions_allowed: boolean;
  total_users: number;
  total_aum: number;
}

interface PerformanceSnapshot {
  snapshot_id: string;
  snapshot_date: string;
  total_pnl: number;
  total_return_pct: number;
  sharpe_ratio?: number;
  max_drawdown?: number;
  win_rate?: number;
  total_trades: number;
}

const api = {
  async getStrategyDetail(strategyId: string): Promise<StrategyDetail> {
    const response = await fetch(
      `${process.env.NEXT_PUBLIC_API_URL}/marketplace/strategies/${strategyId}`
    );
    if (!response.ok) throw new Error('Failed to fetch strategy');
    return response.json();
  },

  async getPerformanceHistory(strategyId: string, days = 90): Promise<PerformanceSnapshot[]> {
    const response = await fetch(
      `${process.env.NEXT_PUBLIC_API_URL}/marketplace/strategies/${strategyId}/performance?days=${days}`
    );
    if (!response.ok) throw new Error('Failed to fetch performance');
    return response.json();
  },

  async subscribe(
    userId: string,
    strategyId: string,
    allocationAmount: number
  ): Promise<{ subscription_id: string }> {
    const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/marketplace/subscribe`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        user_id: userId,
        strategy_id: strategyId,
        allocation_amount: allocationAmount,
      }),
    });
    if (!response.ok) throw new Error('Failed to subscribe');
    return response.json();
  },
};

function StrategyDetailContent({ strategyId }: { strategyId: string }) {
  const router = useRouter();
  const { user } = useAuth();
  const [allocationAmount, setAllocationAmount] = useState<number>(0);
  const [isSubscribing, setIsSubscribing] = useState(false);

  // Fetch strategy details
  const { data: strategy, isLoading: detailLoading, error: detailError } = useQuery({
    queryKey: ['strategy', strategyId],
    queryFn: () => api.getStrategyDetail(strategyId),
    enabled: !!strategyId,
  });

  // Fetch performance history
  const { data: performance = [] } = useQuery({
    queryKey: ['performance', strategyId],
    queryFn: () => api.getPerformanceHistory(strategyId),
    enabled: !!strategyId,
  });

  const handleSubscribe = async () => {
    if (!user || allocationAmount <= 0) return;

    setIsSubscribing(true);
    try {
      const result = await api.subscribe(user.id, strategyId, allocationAmount);
      alert(`Subscribed! Subscription ID: ${result.subscription_id}`);
      setAllocationAmount(0);
    } catch (err) {
      alert(`Failed to subscribe: ${err instanceof Error ? err.message : 'Unknown error'}`);
    } finally {
      setIsSubscribing(false);
    }
  };

  if (detailError) {
    return (
      <div className="bg-red-900/20 border border-red-600 text-red-400 p-4 rounded">
        Error loading strategy: {String(detailError)}
      </div>
    );
  }

  if (detailLoading || !strategy) {
    return (
      <div className="min-h-screen bg-slate-900 p-8 flex items-center justify-center">
        <div className="text-slate-400">Loading strategy...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-900 p-8">
      <div className="max-w-6xl mx-auto">
        {/* Back Button */}
        <button
          onClick={() => router.back()}
          className="mb-6 text-emerald-400 hover:text-emerald-300 flex items-center gap-2"
        >
          ← Back
        </button>

        {/* Header */}
        <div className="bg-slate-800 rounded-lg p-8 mb-8 border border-slate-700">
          <div className="flex items-start justify-between mb-4">
            <div>
              <h1 className="text-4xl font-bold text-white mb-2">{strategy.name}</h1>
              <p className="text-slate-400">{strategy.description}</p>
            </div>
            <div className="flex items-center gap-4">
              {strategy.ai_score && (
                <div className="bg-emerald-600/20 border border-emerald-600 rounded-lg p-6 text-center">
                  <div className="text-sm text-slate-400 mb-2">AI Score</div>
                  <div className="text-4xl font-bold text-emerald-400">
                    {strategy.ai_score.toFixed(0)}
                  </div>
                  <div className="text-xs text-slate-500 mt-2">/100</div>
                </div>
              )}
            </div>
          </div>

          {/* Deprecation Notice */}
          {strategy.is_deprecated && (
            <div className="bg-yellow-900/20 border border-yellow-600 rounded p-4 mb-4">
              <div className="font-semibold text-yellow-400 mb-1">Strategy Deprecated</div>
              <p className="text-yellow-200 text-sm">
                {strategy.deprecation_reason || 'This strategy is no longer accepting new subscriptions.'}
              </p>
              {strategy.replacement_strategy_id && (
                <button
                  onClick={() =>
                    router.push(`/marketplace/${strategy.replacement_strategy_id}`)
                  }
                  className="mt-2 text-emerald-400 hover:underline text-sm"
                >
                  View replacement strategy →
                </button>
              )}
            </div>
          )}

          {/* Key Metrics */}
          <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mt-6">
            {[
              { label: 'Version', value: strategy.version },
              { label: 'Risk Profile', value: strategy.risk_profile },
              { label: 'Author', value: strategy.author },
              { label: 'Subscribers', value: strategy.total_users },
              { label: 'Category', value: strategy.category },
            ].map((item) => (
              <div key={item.label} className="bg-slate-700/50 rounded p-3">
                <div className="text-xs text-slate-400 mb-1">{item.label}</div>
                <div className="text-sm font-semibold text-white break-words">
                  {item.value}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Performance Metrics */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          {[
            {
              label: 'Total PnL',
              value: `$${strategy.total_pnl.toFixed(2)}`,
              color: strategy.total_pnl >= 0 ? 'emerald' : 'red',
            },
            {
              label: 'Sharpe Ratio',
              value: strategy.sharpe_ratio ? strategy.sharpe_ratio.toFixed(2) : 'N/A',
            },
            {
              label: 'Max Drawdown',
              value: strategy.max_drawdown
                ? `${strategy.max_drawdown.toFixed(2)}%`
                : 'N/A',
              color: (strategy.max_drawdown ?? 0) > 20 ? 'red' : 'emerald',
            },
            {
              label: 'Win Rate',
              value: strategy.win_rate ? `${strategy.win_rate.toFixed(1)}%` : 'N/A',
            },
          ].map((metric) => (
            <div
              key={metric.label}
              className="bg-slate-800 rounded-lg p-6 border border-slate-700"
            >
              <div className="text-slate-400 text-sm mb-2">{metric.label}</div>
              <div
                className={`text-2xl font-bold ${
                  metric.color === 'emerald'
                    ? 'text-emerald-400'
                    : metric.color === 'red'
                    ? 'text-red-400'
                    : 'text-white'
                }`}
              >
                {metric.value}
              </div>
            </div>
          ))}
        </div>

        {/* Performance History Chart Placeholder */}
        <div className="bg-slate-800 rounded-lg p-6 mb-8 border border-slate-700">
          <h2 className="text-xl font-bold text-white mb-4">Performance History</h2>
          <div className="h-64 bg-slate-900 rounded flex items-center justify-center text-slate-500">
            Chart rendering would go here (consider using recharts or react-chartjs-2)
          </div>
        </div>

        {/* Performance Table */}
        <div className="bg-slate-800 rounded-lg mb-8 border border-slate-700 overflow-hidden">
          <div className="p-6 border-b border-slate-700">
            <h2 className="text-xl font-bold text-white">Performance Snapshots</h2>
          </div>
          <table className="w-full">
            <thead className="bg-slate-700 border-b border-slate-600">
              <tr>
                <th className="px-6 py-3 text-left text-slate-300 font-semibold">Date</th>
                <th className="px-6 py-3 text-left text-slate-300 font-semibold">Total PnL</th>
                <th className="px-6 py-3 text-left text-slate-300 font-semibold">Return %</th>
                <th className="px-6 py-3 text-left text-slate-300 font-semibold">Sharpe</th>
                <th className="px-6 py-3 text-left text-slate-300 font-semibold">Max DD</th>
                <th className="px-6 py-3 text-left text-slate-300 font-semibold">Win Rate</th>
                <th className="px-6 py-3 text-left text-slate-300 font-semibold">Trades</th>
              </tr>
            </thead>
            <tbody>
              {performance.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-6 py-8 text-center text-slate-400">
                    No performance data available
                  </td>
                </tr>
              ) : (
                performance.slice(0, 10).map((snap) => (
                  <tr key={snap.snapshot_id} className="border-b border-slate-700">
                    <td className="px-6 py-4 text-slate-300">
                      {new Date(snap.snapshot_date).toLocaleDateString()}
                    </td>
                    <td
                      className={
                        snap.total_pnl >= 0
                          ? 'px-6 py-4 text-emerald-400'
                          : 'px-6 py-4 text-red-400'
                      }
                    >
                      ${snap.total_pnl.toFixed(2)}
                    </td>
                    <td className="px-6 py-4 text-slate-300">
                      {snap.total_return_pct.toFixed(2)}%
                    </td>
                    <td className="px-6 py-4 text-slate-300">
                      {snap.sharpe_ratio?.toFixed(2) ?? 'N/A'}
                    </td>
                    <td className="px-6 py-4 text-slate-300">
                      {snap.max_drawdown?.toFixed(2) ?? 'N/A'}%
                    </td>
                    <td className="px-6 py-4 text-emerald-400">
                      {snap.win_rate?.toFixed(1) ?? 'N/A'}%
                    </td>
                    <td className="px-6 py-4 text-slate-300">{snap.total_trades}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Subscription Card */}
        {!strategy.is_deprecated && strategy.new_subscriptions_allowed && (
          <div className="bg-slate-800 rounded-lg p-8 border border-emerald-600/30">
            <h2 className="text-2xl font-bold text-white mb-6">Subscribe to this Strategy</h2>
            <div className="space-y-4">
              <div>
                <label className="block text-slate-300 font-medium mb-2">
                  Allocation Amount
                </label>
                <div className="flex gap-4">
                  <input
                    type="number"
                    min="0"
                    step="100"
                    value={allocationAmount}
                    onChange={(e) => setAllocationAmount(Number(e.target.value))}
                    placeholder="Enter amount to allocate"
                    className="flex-1 bg-slate-700 border border-slate-600 rounded px-4 py-3 text-white placeholder-slate-500"
                    disabled={isSubscribing}
                  />
                  <button
                    onClick={handleSubscribe}
                    disabled={isSubscribing || allocationAmount <= 0}
                    className="px-8 py-3 bg-emerald-600 text-white font-semibold rounded hover:bg-emerald-700 disabled:bg-gray-600 disabled:cursor-not-allowed transition-colors"
                  >
                    {isSubscribing ? 'Subscribing...' : 'Subscribe'}
                  </button>
                </div>
              </div>
              <p className="text-slate-400 text-sm">
                Minimum allocation: $100 | Maximum allocation: Variable based on your account
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// Page component with guards
export default function StrategyDetailPage() {
  const router = useRouter();
  const { strategy_id } = router.query;

  if (!strategy_id) return null;

  return (
    <ErrorBoundary>
      <ProtectedRoute requiredRoles={['TRADER', 'ADMIN']}>
        <StrategyDetailContent
          strategyId={Array.isArray(strategy_id) ? strategy_id[0] : strategy_id}
        />
      </ProtectedRoute>
    </ErrorBoundary>
  );
}
// Prevent static generation for this page (uses client-side routing)
export async function getServerSideProps() {
  return {
    props: {},
  };
}