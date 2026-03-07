/**
 * Strategy Marketplace
 *
 * Browse, filter, subscribe to, and manage strategy subscriptions.
 * Features:
 * - Ranked strategies by AI score
 * - Advanced filtering (AI score, Sharpe ratio, drawdown, etc)
 * - Real-time performance data
 * - One-click subscribe/allocate controls
 */

import React, { useState } from 'react';
import { useRouter } from 'next/router';
import { ErrorBoundary } from '@/components/error-boundary';
import { ProtectedRoute } from '@/components/protected-route';
import { useAuth } from '@/lib/auth-store';
import { useQuery } from '@tanstack/react-query';

// Types
interface Strategy {
  strategy_id: string;
  name: string;
  version: string;
  description: string;
  ai_score?: number;
  risk_profile: string;
  category: string;
  is_deprecated: boolean;
  sharpe_ratio?: number;
  max_drawdown?: number;
  win_rate?: number;
  total_users: number;
  total_aum: number;
}

interface StrategyFilter {
  min_ai_score?: number;
  max_ai_score?: number;
  min_sharpe_ratio?: number;
  max_drawdown?: number;
  min_win_rate?: number;
  category?: string;
  risk_profile?: string;
  only_active?: boolean;
}

// API Client
const marketplaceClient = {
  async listStrategies(filters?: StrategyFilter, skip = 0, limit = 20): Promise<Strategy[]> {
    const params = new URLSearchParams();
    if (filters?.min_ai_score) params.append('min_ai_score', String(filters.min_ai_score));
    if (filters?.max_ai_score) params.append('max_ai_score', String(filters.max_ai_score));
    if (filters?.min_sharpe_ratio)
      params.append('min_sharpe_ratio', String(filters.min_sharpe_ratio));
    if (filters?.max_drawdown) params.append('max_drawdown', String(filters.max_drawdown));
    if (filters?.min_win_rate) params.append('min_win_rate', String(filters.min_win_rate));
    if (filters?.category) params.append('category', filters.category);
    if (filters?.risk_profile) params.append('risk_profile', filters.risk_profile);
    params.append('skip', String(skip));
    params.append('limit', String(limit));

    const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/marketplace/strategies?${params}`);
    if (!response.ok) throw new Error('Failed to fetch strategies');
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

// Main Component
function MarketplaceContent() {
  const router = useRouter();
  const { user, token } = useAuth();
  const [filters, setFilters] = useState<StrategyFilter>({
    only_active: true,
  });
  const [sortBy, setSortBy] = useState<'ai_score' | 'sharpe_ratio' | 'win_rate'>('ai_score');
  const [subscriptionAmount, setSubscriptionAmount] = useState<Record<string, number>>({});
  const [subscribingTo, setSubscribingTo] = useState<string | null>(null);

  // Fetch strategies
  const { data: strategies = [], isLoading, error } = useQuery({
    queryKey: ['strategies', filters, sortBy],
    queryFn: () => marketplaceClient.listStrategies(filters, 0, 50),
    enabled: !!token,
  });

  // Sort strategies
  const sortedStrategies = React.useMemo(() => {
    const sorted = [...strategies];
    if (sortBy === 'ai_score') {
      sorted.sort((a, b) => (b.ai_score ?? 0) - (a.ai_score ?? 0));
    } else if (sortBy === 'sharpe_ratio') {
      sorted.sort((a, b) => (b.sharpe_ratio ?? 0) - (a.sharpe_ratio ?? 0));
    } else if (sortBy === 'win_rate') {
      sorted.sort((a, b) => (b.win_rate ?? 0) - (a.win_rate ?? 0));
    }
    return sorted;
  }, [strategies, sortBy]);

  const handleSubscribe = async (strategy: Strategy) => {
    if (!user || !subscriptionAmount[strategy.strategy_id]) {return;}

    setSubscribingTo(strategy.strategy_id);
    try {
      const result = await marketplaceClient.subscribe(
        user.id,
        strategy.strategy_id,
        subscriptionAmount[strategy.strategy_id]
      );
      // Show success toast
      alert(`Subscribed! Subscription ID: ${result.subscription_id}`);
      setSubscriptionAmount({ ...subscriptionAmount, [strategy.strategy_id]: 0 });
    } catch (err) {
      alert(`Failed to subscribe: ${err instanceof Error ? err.message : 'Unknown error'}`);
    } finally {
      setSubscribingTo(null);
    }
  };

  if (error) {
    return <div className="text-red-400 p-4">Error loading strategies: {String(error)}</div>;
  }

  return (
    <div className="min-h-screen bg-slate-900 p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold text-emerald-400 mb-2">Strategy Marketplace</h1>
          <p className="text-slate-400">
            Discover and subscribe to AI-powered trading strategies ranked by performance
          </p>
        </div>

        {/* Controls Section */}
        <div className="bg-slate-800 rounded-lg p-6 mb-8 border border-slate-700">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
            {/* AI Score Filter */}
            <div>
              <label className="block text-slate-300 text-sm font-medium mb-2">
                Minimum AI Score
              </label>
              <input
                type="range"
                min="0"
                max="100"
                value={filters.min_ai_score ?? 0}
                onChange={(e) =>
                  setFilters({ ...filters, min_ai_score: Number(e.target.value) })
                }
                className="w-full"
              />
              <span className="text-emerge-400 text-sm">{filters.min_ai_score ?? 0}</span>
            </div>

            {/* Max Drawdown Filter */}
            <div>
              <label className="block text-slate-300 text-sm font-medium mb-2">
                Maximum Drawdown %
              </label>
              <input
                type="range"
                min="0"
                max="50"
                step="0.5"
                value={filters.max_drawdown ?? 50}
                onChange={(e) =>
                  setFilters({ ...filters, max_drawdown: Number(e.target.value) })
                }
                className="w-full"
              />
              <span className="text-emerald-400 text-sm">
                {filters.max_drawdown?.toFixed(1) ?? '50'} %
              </span>
            </div>

            {/* Risk Profile Filter */}
            <div>
              <label className="block text-slate-300 text-sm font-medium mb-2">
                Risk Profile
              </label>
              <select
                value={filters.risk_profile ?? ''}
                onChange={(e) => setFilters({ ...filters, risk_profile: e.target.value || undefined })}
                className="w-full bg-slate-700 border border-slate-600 rounded px-3 py-2 text-white"
              >
                <option value="">All Profiles</option>
                <option value="LOW">Low Risk</option>
                <option value="MEDIUM">Medium Risk</option>
                <option value="HIGH">High Risk</option>
              </select>
            </div>
          </div>

          {/* Sort Controls */}
          <div className="flex gap-4 items-center">
            <span className="text-slate-400">Sort by:</span>
            {(['ai_score', 'sharpe_ratio', 'win_rate'] as const).map((sort) => (
              <button
                key={sort}
                onClick={() => setSortBy(sort)}
                className={`px-4 py-2 rounded transition-colors ${
                  sortBy === sort
                    ? 'bg-emerald-600 text-white'
                    : 'bg-slate-700 text-slate-300 hover:bg-slate-600'
                }`}
              >
                {sort === 'ai_score' && 'AI Score'}
                {sort === 'sharpe_ratio' && 'Sharpe Ratio'}
                {sort === 'win_rate' && 'Win Rate'}
              </button>
            ))}
          </div>
        </div>

        {/* Strategies Table */}
        <div className="bg-slate-800 rounded-lg overflow-hidden border border-slate-700">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-slate-700 border-b border-slate-600">
                <tr>
                  <th className="px-6 py-4 text-left text-slate-300 font-semibold">Strategy</th>
                  <th className="px-6 py-4 text-left text-slate-300 font-semibold">AI Score</th>
                  <th className="px-6 py-4 text-left text-slate-300 font-semibold">Sharpe Ratio</th>
                  <th className="px-6 py-4 text-left text-slate-300 font-semibold">Max Drawdown</th>
                  <th className="px-6 py-4 text-left text-slate-300 font-semibold">Win Rate</th>
                  <th className="px-6 py-4 text-left text-slate-300 font-semibold">Users</th>
                  <th className="px-6 py-4 text-left text-slate-300 font-semibold">Action</th>
                </tr>
              </thead>
              <tbody>
                {isLoading ? (
                  <tr>
                    <td colSpan={7} className="px-6 py-8 text-center text-slate-400">
                      Loading strategies...
                    </td>
                  </tr>
                ) : sortedStrategies.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="px-6 py-8 text-center text-slate-400">
                      No strategies found
                    </td>
                  </tr>
                ) : (
                  sortedStrategies.map((strategy) => (
                    <tr
                      key={strategy.strategy_id}
                      className="border-b border-slate-700 hover:bg-slate-700/50 transition-colors"
                    >
                      <td className="px-6 py-4">
                        <button
                          onClick={() =>
                            router.push(`/marketplace/${strategy.strategy_id}`)
                          }
                          className="text-emerald-400 hover:text-emerald-300 font-medium"
                        >
                          {strategy.name}
                        </button>
                        <div className="text-slate-500 text-sm">{strategy.version}</div>
                      </td>
                      <td className="px-6 py-4">
                        <div className="flex items-center gap-2">
                          <div className="w-12 h-12 bg-emerald-600/20 rounded-full flex items-center justify-center">
                            <span className="text-emerald-400 font-bold">
                              {strategy.ai_score?.toFixed(0) ?? 'N/A'}
                            </span>
                          </div>
                        </div>
                      </td>
                      <td className="px-6 py-4 text-slate-300">
                        {strategy.sharpe_ratio?.toFixed(2) ?? 'N/A'}
                      </td>
                      <td className="px-6 py-4">
                        <span
                          className={
                            (strategy.max_drawdown ?? 0) > 20
                              ? 'text-red-400'
                              : 'text-emerald-400'
                          }
                        >
                          {strategy.max_drawdown?.toFixed(2) ?? 'N/A'} %
                        </span>
                      </td>
                      <td className="px-6 py-4">
                        <span className="text-emerald-400">
                          {strategy.win_rate?.toFixed(1) ?? 'N/A'} %
                        </span>
                      </td>
                      <td className="px-6 py-4 text-slate-300">{strategy.total_users}</td>
                      <td className="px-6 py-4">
                        <div className="flex items-center gap-2">
                          <input
                            type="number"
                            placeholder="Amount"
                            value={subscriptionAmount[strategy.strategy_id] || ''}
                            onChange={(e) =>
                              setSubscriptionAmount({
                                ...subscriptionAmount,
                                [strategy.strategy_id]: Number(e.target.value),
                              })
                            }
                            className="w-20 bg-slate-700 border border-slate-600 rounded px-2 py-1 text-white text-sm"
                            disabled={subscribingTo === strategy.strategy_id}
                          />
                          <button
                            onClick={() => handleSubscribe(strategy)}
                            disabled={
                              !subscriptionAmount[strategy.strategy_id] ||
                              subscribingTo === strategy.strategy_id ||
                              strategy.is_deprecated
                            }
                            className="px-3 py-1 bg-emerald-600 text-white rounded text-sm hover:bg-emerald-700 disabled:bg-gray-600 disabled:cursor-not-allowed transition-colors"
                          >
                            {subscribingTo === strategy.strategy_id ? 'Subscribing...' : 'Subscribe'}
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}

// Export with guards
export default function MarketplacePage() {
  return (
    <ErrorBoundary>
      <ProtectedRoute requiredRoles={['TRADER', 'ADMIN']}>
        <MarketplaceContent />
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