/**
 * Strategies Page
 */

import { useStrategies, useToggleStrategy, useUpdateAllocation } from '@/hooks/useApi';
import { ProtectedRoute } from '@/components/protected-route';
import { ErrorBoundary } from '@/components/error-boundary';
import { canControlStrategy } from '@/utils';
import { useAuth } from '@/lib/auth-store';
import { Zap } from 'lucide-react';
import { useState } from 'react';

function StrategiesContent() {
  const { user } = useAuth();
  const { data, isLoading, error } = useStrategies();
  const toggleStrategy = useToggleStrategy();
  const updateAllocation = useUpdateAllocation();
  const [editingStrategy, setEditingStrategy] = useState<string | null>(null);
  const [newAllocation, setNewAllocation] = useState<number>(0);

  const canControl = user ? canControlStrategy(user.roles) : false;

  if (error) {
    return (
      <div className="min-h-screen bg-slate-900 p-8">
        <div className="bg-red-900/30 border border-red-700 rounded-lg p-6 text-red-300">
          <h2 className="font-bold mb-2">Failed to load strategies</h2>
          <p>{(error as any)?.message || 'An error occurred'}</p>
        </div>
      </div>
    );
  }

  const handleToggle = (strategyId: string, enabled: boolean) => {
    if (!canControl) {
      alert('You do not have permission to control strategies');
      return;
    }
    toggleStrategy.mutate({ strategyId, enabled: !enabled });
  };

  const handleAllocationSave = (strategyId: string) => {
    if (!canControl) {
      alert('You do not have permission to update allocations');
      return;
    }
    updateAllocation.mutate({ strategyId, allocationPercent: newAllocation });
    setEditingStrategy(null);
  };

  return (
    <div className="space-y-6 min-h-screen bg-slate-900 p-8">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold text-slate-50">Strategies</h1>
        {data && (
          <div className="text-sm text-slate-400">
            {data.enabled_strategies} of {data.total_strategies} active
          </div>
        )}
      </div>

      {/* Summary */}
      {data && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-slate-800 border border-slate-700 rounded-lg p-6 shadow-lg">
            <p className="text-slate-300 text-sm">Total Strategies</p>
            <p className="text-3xl font-bold mt-2 text-slate-50">{data.total_strategies}</p>
          </div>
          <div className="bg-slate-800 border border-slate-700 rounded-lg p-6 shadow-lg">
            <p className="text-slate-300 text-sm">Enabled</p>
            <p className="text-3xl font-bold mt-2 text-slate-50">{data.enabled_strategies}</p>
          </div>
          <div className={`rounded-lg p-6 shadow-lg border ${data.total_pnl >= 0 ? 'bg-emerald-900/30 border-emerald-700' : 'bg-red-900/30 border-red-700'}`}>
            <p className={`text-sm ${data.total_pnl >= 0 ? 'text-emerald-300' : 'text-red-300'}`}>Total PnL</p>
            <p className={`text-3xl font-bold mt-2 ${data.total_pnl >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
              ${data.total_pnl.toFixed(2)}
            </p>
          </div>
          <div className="bg-slate-800 border border-slate-700 rounded-lg p-6 shadow-lg">
            <p className="text-slate-300 text-sm">Avg Win Rate</p>
            <p className="text-3xl font-bold mt-2 text-slate-50">{data.avg_win_rate.toFixed(1)}%</p>
          </div>
        </div>
      )}

      {/* Strategies Grid */}
      {!isLoading && data ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {data.strategies.map((strategy) => (
            <div key={strategy.strategy_id} className="bg-slate-800 border border-slate-700 rounded-lg shadow-lg overflow-hidden">
              <div className={`p-6 border-l-4 ${strategy.enabled ? 'border-emerald-500' : 'border-slate-600'}`}>
                {/* Header */}
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <h3 className="text-xl font-bold text-slate-50">{strategy.name}</h3>
                    <p className="text-sm text-slate-400">{strategy.strategy_id}</p>
                  </div>
                  <button
                    onClick={() => handleToggle(strategy.strategy_id, strategy.enabled)}
                    disabled={!canControl}
                    className={`px-3 py-1 rounded text-sm font-medium transition disabled:opacity-50 ${
                      strategy.enabled
                        ? 'bg-emerald-900/50 text-emerald-300 hover:bg-emerald-900/70 border border-emerald-700'
                        : 'bg-slate-700 text-slate-300 hover:bg-slate-600 border border-slate-600'
                    }`}
                  >
                    {strategy.enabled ? 'Enabled' : 'Disabled'}
                  </button>
                </div>

                {/* Stats */}
                <div className="grid grid-cols-2 gap-4 mb-4 pb-4 border-b border-slate-700">
                  <div>
                    <p className="text-slate-400 text-xs">Allocation</p>
                    <p className="text-lg font-bold text-slate-50">{strategy.allocation_percent}%</p>
                  </div>
                  <div>
                    <p className="text-slate-400 text-xs">Trades</p>
                    <p className="text-lg font-bold text-slate-50">{strategy.total_trades}</p>
                  </div>
                  <div>
                    <p className="text-slate-400 text-xs">Total PnL</p>
                    <p className={`text-lg font-bold ${strategy.total_pnl >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                      ${strategy.total_pnl.toFixed(2)}
                    </p>
                  </div>
                  <div>
                    <p className="text-slate-400 text-xs">Win Rate</p>
                    <p className="text-lg font-bold text-slate-50">{strategy.win_rate.toFixed(1)}%</p>
                  </div>
                </div>

                {/* Metrics */}
                <div className="space-y-2 mb-4 pb-4 border-b border-slate-700">
                  <div className="flex justify-between text-sm">
                    <span className="text-slate-400">Sharpe Ratio</span>
                    <span className="font-semibold text-slate-300">{strategy.sharpe_ratio.toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-slate-400">Max Drawdown</span>
                    <span className={`font-semibold ${strategy.max_drawdown >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                      {strategy.max_drawdown.toFixed(2)}%
                    </span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-slate-400">AI Enabled</span>
                    <span className="flex items-center gap-1">
                      {strategy.ai_enabled && <Zap className="text-amber-400" size={16} />}
                      <span className="font-semibold text-slate-300">{strategy.ai_enabled ? 'Yes' : 'No'}</span>
                    </span>
                  </div>
                </div>

                {/* Actions */}
                <div className="space-y-2">
                  {editingStrategy === strategy.strategy_id ? (
                    <div className="flex gap-2">
                      <input
                        type="number"
                        min="0"
                        max="100"
                        value={newAllocation}
                        onChange={(e) => setNewAllocation(parseFloat(e.target.value))}
                        className="flex-1 px-2 py-1 bg-slate-700 border border-slate-600 rounded text-sm text-slate-50 focus:border-emerald-500 outline-none"
                      />
                      <button
                        onClick={() => handleAllocationSave(strategy.strategy_id)}
                        className="px-3 py-1 bg-emerald-600 hover:bg-emerald-700 text-white rounded text-sm font-medium transition"
                      >
                        Save
                      </button>
                      <button
                        onClick={() => setEditingStrategy(null)}
                        className="px-3 py-1 bg-slate-700 hover:bg-slate-600 text-slate-300 rounded text-sm font-medium transition"
                      >
                        Cancel
                      </button>
                    </div>
                  ) : (
                    <button
                      onClick={() => {
                        setEditingStrategy(strategy.strategy_id);
                        setNewAllocation(strategy.allocation_percent);
                      }}
                      disabled={!canControl}
                      className="w-full px-3 py-2 bg-emerald-600/30 hover:bg-emerald-600/50 disabled:opacity-50 text-emerald-300 rounded text-sm font-medium transition border border-emerald-700"
                    >
                      Edit Allocation
                    </button>
                  )}
                  <button
                    disabled={!canControl}
                    className="w-full px-3 py-2 bg-purple-600/30 hover:bg-purple-600/50 disabled:opacity-50 text-purple-300 rounded text-sm font-medium transition border border-purple-700"
                  >
                    Adjust Risk Profile
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="bg-slate-800 border border-slate-700 rounded-lg shadow p-6">
              <div className="space-y-3">
                <div className="h-6 bg-slate-700 rounded animate-pulse"></div>
                <div className="h-4 bg-slate-700 rounded animate-pulse w-24"></div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function StrategiesPage() {
  return (
    <ErrorBoundary>
      <ProtectedRoute requiredRoles={['TRADER', 'ADMIN']}>
        <StrategiesContent />
      </ProtectedRoute>
    </ErrorBoundary>
  );
}
// Prevent static generation (page uses client-side features)
export async function getServerSideProps() {
  return {
    props: {},
  };
}