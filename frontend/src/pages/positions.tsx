/**
 * Positions Page
 */

import { useState } from 'react';
import { usePositions } from '@/hooks/useApi';
import { SkeletonCard } from '@/components/cards';
import { ProtectedRoute } from '@/components/protected-route';
import { ErrorBoundary } from '@/components/error-boundary';
import { TrendingUp, TrendingDown } from 'lucide-react';

function PositionsContent() {
  const [selectedStrategy, setSelectedStrategy] = useState<string>();
  const { data, isLoading, error } = usePositions(selectedStrategy);

  if (error) {
    return (
      <div className="min-h-screen bg-slate-900 p-8">
        <div className="bg-red-900/30 border border-red-700 rounded-lg p-6 text-red-300">
          <h2 className="font-bold mb-2">Failed to load positions</h2>
          <p>{(error as any)?.message || 'An error occurred'}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 min-h-screen bg-slate-900 p-8">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold text-slate-50">Open Positions</h1>
        <div className="flex gap-2">
          <select
            value={selectedStrategy || ''}
            onChange={(e) => setSelectedStrategy(e.target.value || undefined)}
            className="px-4 py-2 bg-slate-700 border border-slate-600 text-slate-50 rounded-lg focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 outline-none"
          >
            <option value="">All Strategies</option>
            <option value="strategy_001">Mean Reversion Bot</option>
            <option value="strategy_002">Momentum Tracker</option>
            <option value="strategy_003">Volatility Harvester</option>
          </select>
        </div>
      </div>

      {/* Summary Cards */}
      {data && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-slate-800 border border-slate-700 rounded-lg p-6 shadow-lg">
            <p className="text-slate-300 text-sm">Total Positions</p>
            <p className="text-3xl font-bold mt-2 text-slate-50">{data.total_positions}</p>
          </div>
          <div className={`rounded-lg p-6 shadow-lg border ${data.total_unrealized_pnl >= 0 ? 'bg-emerald-900/30 border-emerald-700' : 'bg-red-900/30 border-red-700'}`}>
            <p className={`text-sm ${data.total_unrealized_pnl >= 0 ? 'text-emerald-300' : 'text-red-300'}`}>
              Total Unrealized PnL
            </p>
            <p className={`text-3xl font-bold mt-2 ${data.total_unrealized_pnl >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
              ${data.total_unrealized_pnl.toFixed(2)}
            </p>
          </div>
          <div className="bg-slate-800 border border-slate-700 rounded-lg p-6 shadow-lg">
            <p className="text-slate-300 text-sm">Return %</p>
            <p className="text-3xl font-bold mt-2 text-slate-50">
              {((data.total_unrealized_pnl / 100000) * 100).toFixed(2)}%
            </p>
          </div>
        </div>
      )}

      {/* Positions Table */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg shadow-lg overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-slate-700/50 border-b border-slate-600">
              <tr>
                <th className="px-6 py-4 text-left text-sm font-semibold text-slate-300">Symbol</th>
                <th className="px-6 py-4 text-left text-sm font-semibold text-slate-300">Side</th>
                <th className="px-6 py-4 text-right text-sm font-semibold text-slate-300">Size</th>
                <th className="px-6 py-4 text-right text-sm font-semibold text-slate-300">Entry Price</th>
                <th className="px-6 py-4 text-right text-sm font-semibold text-slate-300">Current Price</th>
                <th className="px-6 py-4 text-right text-sm font-semibold text-slate-300">Unrealized PnL</th>
                <th className="px-6 py-4 text-center text-sm font-semibold text-slate-300">Risk Level</th>
                <th className="px-6 py-4 text-left text-sm font-semibold text-slate-300">Strategy</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-700">
              {isLoading ? (
                <tr>
                  <td colSpan={8} className="px-6 py-8 text-center">
                    <div className="space-y-3">
                      <SkeletonCard />
                    </div>
                  </td>
                </tr>
              ) : data && data.positions.length > 0 ? (
                data.positions.map((position) => (
                  <tr key={`${position.symbol}-${position.strategy_id}`} className="hover:bg-slate-700/30 transition">
                    <td className="px-6 py-4 font-semibold text-slate-50">{position.symbol}</td>
                    <td className="px-6 py-4">
                      <span
                        className={`px-3 py-1 rounded-full text-sm font-medium ${
                          position.side === 'LONG'
                            ? 'bg-emerald-900/50 text-emerald-300 border border-emerald-700'
                            : 'bg-red-900/50 text-red-300 border border-red-700'
                        }`}
                      >
                        {position.side}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-right font-mono text-slate-300">{position.size}</td>
                    <td className="px-6 py-4 text-right font-mono text-slate-300">
                      ${position.entry_price.toFixed(2)}
                    </td>
                    <td className="px-6 py-4 text-right font-mono text-slate-300">
                      ${position.current_price.toFixed(2)}
                    </td>
                    <td className={`px-6 py-4 text-right font-semibold`}>
                      <div
                        className={`flex items-center justify-end gap-1 ${
                          position.unrealized_pnl >= 0 ? 'text-emerald-400' : 'text-red-400'
                        }`}
                      >
                        {position.unrealized_pnl >= 0 ? <TrendingUp size={16} /> : <TrendingDown size={16} />}
                        ${position.unrealized_pnl.toFixed(2)}
                        <span className="ml-2 text-xs">({position.unrealized_pnl_pct.toFixed(2)}%)</span>
                      </div>
                    </td>
                    <td className="px-6 py-4 text-center">
                      <span
                        className={`px-2 py-1 rounded text-xs font-medium ${
                          position.risk_level === 'LOW'
                            ? 'bg-emerald-900/50 text-emerald-300 border border-emerald-700'
                            : position.risk_level === 'MEDIUM'
                            ? 'bg-yellow-900/50 text-yellow-300 border border-yellow-700'
                            : 'bg-red-900/50 text-red-300 border border-red-700'
                        }`}
                      >
                        {position.risk_level}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-sm text-slate-300">{position.strategy_id}</td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={8} className="px-6 py-8 text-center text-slate-400">
                    No open positions
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

export default function PositionsPage() {
  return (
    <ErrorBoundary>
      <ProtectedRoute>
        <PositionsContent />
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