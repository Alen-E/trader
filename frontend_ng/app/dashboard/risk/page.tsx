'use client';

import { useEffect, useState } from 'react';
import { Header } from '@/components/dashboard/Header';
import { Sidebar } from '@/components/dashboard/Sidebar';
import { AlertCircle, TrendingDown, TrendingUp, Activity } from 'lucide-react';

interface RiskMetrics {
  portfolio_value: number;
  total_pnl: number;
  pnl_percent: number;
  max_drawdown: number;
  sharpe_ratio: number;
  win_rate: number;
  open_positions: number;
  largest_loss: number;
}

interface Position {
  symbol: string;
  quantity: number;
  entry_price: number;
  current_price: number;
  pnl: number;
  pnl_percent: number;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH';
  unrealized_pnl: number;
}

export default function RiskPage() {
  const [metrics, setMetrics] = useState<RiskMetrics | null>(null);
  const [positions, setPositions] = useState<Position[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'overview' | 'positions' | 'limits'>('overview');

  useEffect(() => {
    fetchRiskMetrics();
  }, []);

  const fetchRiskMetrics = async () => {
    try {
      setIsLoading(true);
      setError(null);
      // Fetch risk metrics
      // const response = await apiService.getRiskMetrics();
      // For now, mock data
      setMetrics({
        portfolio_value: 50000,
        total_pnl: 2500,
        pnl_percent: 5.0,
        max_drawdown: -8.5,
        sharpe_ratio: 1.45,
        win_rate: 62.5,
        open_positions: 3,
        largest_loss: -450,
      });

      setPositions([
        {
          symbol: 'AAPL',
          quantity: 10,
          entry_price: 150,
          current_price: 155,
          pnl: 50,
          pnl_percent: 3.33,
          risk_level: 'LOW',
          unrealized_pnl: 50,
        },
        {
          symbol: 'MSFT',
          quantity: 5,
          entry_price: 300,
          current_price: 305,
          pnl: 25,
          pnl_percent: 1.67,
          risk_level: 'MEDIUM',
          unrealized_pnl: 25,
        },
        {
          symbol: 'TSLA',
          quantity: 2,
          entry_price: 250,
          current_price: 240,
          pnl: -20,
          pnl_percent: -4.0,
          risk_level: 'HIGH',
          unrealized_pnl: -20,
        },
      ]);
    } catch (err: any) {
      setError(err.message || 'Failed to load risk metrics');
    } finally {
      setIsLoading(false);
    }
  };

  const getRiskColor = (level: 'LOW' | 'MEDIUM' | 'HIGH') => {
    switch (level) {
      case 'LOW':
        return 'bg-emerald-900/30 text-emerald-300 border-emerald-700';
      case 'MEDIUM':
        return 'bg-yellow-900/30 text-yellow-300 border-yellow-700';
      case 'HIGH':
        return 'bg-red-900/30 text-red-300 border-red-700';
    }
  };

  return (
    <div className="flex h-screen bg-slate-900">
      <Sidebar />
      <main className="flex-1 overflow-auto">
        <Header />
        <div className="p-8 space-y-6">
          {/* Page Title */}
          <div>
            <h1 className="text-4xl font-bold text-slate-50">Risk Management</h1>
            <p className="text-slate-400 mt-2">Monitor your portfolio risk and exposure</p>
          </div>

          {/* Error Alert */}
          {error && (
            <div className="bg-red-900/30 border border-red-700 rounded-lg p-4 text-red-300">
              <p className="font-semibold">Error</p>
              <p className="text-sm">{error}</p>
            </div>
          )}

          {/* Tabs */}
          <div className="flex space-x-4 border-b border-slate-700">
            {['overview', 'positions', 'limits'].map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab as any)}
                className={`px-4 py-3 font-medium transition-colors ${
                  activeTab === tab
                    ? 'text-emerald-400 border-b-2 border-emerald-400'
                    : 'text-slate-400 hover:text-slate-300'
                }`}
              >
                {tab.charAt(0).toUpperCase() + tab.slice(1)}
              </button>
            ))}
          </div>

          {/* Content */}
          <div className="space-y-6">
            {/* Overview Tab */}
            {activeTab === 'overview' && (
              <>
                {/* Key Metrics Grid */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                  {/* Portfolio Value */}
                  <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
                    <p className="text-slate-400 text-sm font-medium">Portfolio Value</p>
                    {isLoading ? (
                      <div className="h-10 bg-slate-700 rounded mt-2 animate-pulse" />
                    ) : (
                      <>
                        <p className="text-4xl font-bold text-slate-50 mt-2">
                          ${metrics?.portfolio_value.toLocaleString() || '0'}
                        </p>
                        <p className="text-slate-400 text-xs mt-2">Total account value</p>
                      </>
                    )}
                  </div>

                  {/* Total P&L */}
                  <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
                    <p className="text-slate-400 text-sm font-medium">Total P&L</p>
                    {isLoading ? (
                      <div className="h-10 bg-slate-700 rounded mt-2 animate-pulse" />
                    ) : (
                      <>
                        <p className={`text-4xl font-bold mt-2 ${(metrics?.total_pnl || 0) >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                          ${metrics?.total_pnl.toFixed(2) || '0'}
                        </p>
                        <p className={`text-sm mt-2 ${(metrics?.pnl_percent || 0) >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                          {(metrics?.pnl_percent || 0) >= 0 ? '+' : ''}{metrics?.pnl_percent.toFixed(2)}%
                        </p>
                      </>
                    )}
                  </div>

                  {/* Max Drawdown */}
                  <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
                    <p className="text-slate-400 text-sm font-medium">Max Drawdown</p>
                    {isLoading ? (
                      <div className="h-10 bg-slate-700 rounded mt-2 animate-pulse" />
                    ) : (
                      <>
                        <p className="text-4xl font-bold text-red-400 mt-2">
                          {metrics?.max_drawdown.toFixed(2)}%
                        </p>
                        <p className="text-slate-400 text-xs mt-2">Worst peak-to-trough decline</p>
                      </>
                    )}
                  </div>

                  {/* Sharpe Ratio */}
                  <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
                    <p className="text-slate-400 text-sm font-medium">Sharpe Ratio</p>
                    {isLoading ? (
                      <div className="h-10 bg-slate-700 rounded mt-2 animate-pulse" />
                    ) : (
                      <>
                        <p className="text-4xl font-bold text-blue-400 mt-2">
                          {metrics?.sharpe_ratio.toFixed(2) || '0'}
                        </p>
                        <p className="text-slate-400 text-xs mt-2">Risk-adjusted returns</p>
                      </>
                    )}
                  </div>
                </div>

                {/* Secondary Metrics */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  {/* Win Rate */}
                  <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-slate-400 text-sm font-medium">Win Rate</p>
                        <p className="text-3xl font-bold text-emerald-400 mt-2">
                          {metrics?.win_rate.toFixed(1)}%
                        </p>
                      </div>
                      <TrendingUp className="w-12 h-12 text-emerald-400/20" />
                    </div>
                  </div>

                  {/* Open Positions */}
                  <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-slate-400 text-sm font-medium">Open Positions</p>
                        <p className="text-3xl font-bold text-blue-400 mt-2">
                          {metrics?.open_positions || '0'}
                        </p>
                      </div>
                      <Activity className="w-12 h-12 text-blue-400/20" />
                    </div>
                  </div>

                  {/* Largest Loss */}
                  <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-slate-400 text-sm font-medium">Largest Loss</p>
                        <p className="text-3xl font-bold text-red-400 mt-2">
                          ${Math.abs(metrics?.largest_loss || 0).toFixed(2)}
                        </p>
                      </div>
                      <TrendingDown className="w-12 h-12 text-red-400/20" />
                    </div>
                  </div>
                </div>
              </>
            )}

            {/* Positions Tab */}
            {activeTab === 'positions' && (
              <div className="bg-slate-800 border border-slate-700 rounded-lg overflow-hidden">
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-slate-700 bg-slate-900/50">
                        <th className="px-6 py-4 text-left font-semibold text-slate-300">Symbol</th>
                        <th className="px-6 py-4 text-right font-semibold text-slate-300">Quantity</th>
                        <th className="px-6 py-4 text-right font-semibold text-slate-300">Entry Price</th>
                        <th className="px-6 py-4 text-right font-semibold text-slate-300">Current Price</th>
                        <th className="px-6 py-4 text-right font-semibold text-slate-300">Unrealized P&L</th>
                        <th className="px-6 py-4 text-left font-semibold text-slate-300">Risk Level</th>
                      </tr>
                    </thead>
                    <tbody>
                      {isLoading ? (
                        <tr>
                          <td colSpan={6} className="px-6 py-8 text-center text-slate-400">
                            <div className="flex justify-center">
                              <div className="w-8 h-8 border-4 border-slate-700 border-t-emerald-400 rounded-full animate-spin" />
                            </div>
                          </td>
                        </tr>
                      ) : positions.length === 0 ? (
                        <tr>
                          <td colSpan={6} className="px-6 py-8 text-center text-slate-400">
                            No open positions
                          </td>
                        </tr>
                      ) : (
                        positions.map((position) => (
                          <tr key={position.symbol} className="border-b border-slate-700 hover:bg-slate-700/50">
                            <td className="px-6 py-4 font-semibold text-slate-50">{position.symbol}</td>
                            <td className="px-6 py-4 text-right text-slate-300">{position.quantity}</td>
                            <td className="px-6 py-4 text-right text-slate-300">${position.entry_price}</td>
                            <td className="px-6 py-4 text-right text-slate-300">${position.current_price}</td>
                            <td className="px-6 py-4 text-right">
                              <span className={position.unrealized_pnl >= 0 ? 'text-emerald-400' : 'text-red-400'}>
                                ${position.unrealized_pnl.toFixed(2)} ({position.pnl_percent.toFixed(2)}%)
                              </span>
                            </td>
                            <td className="px-6 py-4">
                              <span className={`inline-block px-3 py-1 rounded-full text-xs font-medium border ${getRiskColor(position.risk_level)}`}>
                                {position.risk_level}
                              </span>
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* Limits Tab */}
            {activeTab === 'limits' && (
              <div className="space-y-6">
                <div className="bg-blue-900/30 border border-blue-700 rounded-lg p-6 flex items-start gap-4">
                  <AlertCircle className="w-6 h-6 text-blue-300 flex-shrink-0 mt-0.5" />
                  <div>
                    <p className="font-semibold text-blue-300 mb-2">Risk Limits</p>
                    <p className="text-sm text-blue-200">
                      These limits help protect your account from excessive losses. They're based on your subscription tier and account history.
                    </p>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  {/* Max Position Size */}
                  <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
                    <p className="text-slate-400 text-sm font-medium">Max Position Size</p>
                    <div className="mt-4 space-y-4">
                      <div>
                        <div className="flex justify-between items-center mb-2">
                          <span className="text-slate-300">$25,000</span>
                          <span className="text-emerald-400">$5,000</span>
                        </div>
                        <div className="w-full bg-slate-700 rounded-full h-2">
                          <div className="bg-emerald-500 h-2 rounded-full" style={{ width: '20%' }} />
                        </div>
                      </div>
                      <p className="text-xs text-slate-400">Current usage: 20%</p>
                    </div>
                  </div>

                  {/* Daily Loss Limit */}
                  <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
                    <p className="text-slate-400 text-sm font-medium">Daily Loss Limit</p>
                    <div className="mt-4 space-y-4">
                      <div>
                        <div className="flex justify-between items-center mb-2">
                          <span className="text-slate-300">-$2,500</span>
                          <span className="text-blue-400">-$500</span>
                        </div>
                        <div className="w-full bg-slate-700 rounded-full h-2">
                          <div className="bg-blue-500 h-2 rounded-full" style={{ width: '20%' }} />
                        </div>
                      </div>
                      <p className="text-xs text-slate-400">Uses: 20%</p>
                    </div>
                  </div>

                  {/* Max Leverage */}
                  <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
                    <p className="text-slate-400 text-sm font-medium">Max Leverage</p>
                    <p className="text-3xl font-bold text-slate-50 mt-2">1:1</p>
                    <p className="text-xs text-slate-400 mt-2">No margin allowed</p>
                  </div>

                  {/* Max Concentration */}
                  <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
                    <p className="text-slate-400 text-sm font-medium">Max Concentration</p>
                    <p className="text-3xl font-bold text-slate-50 mt-2">30%</p>
                    <p className="text-xs text-slate-400 mt-2">Per single position</p>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
