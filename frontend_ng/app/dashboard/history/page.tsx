'use client';

import { useEffect, useState } from 'react';
import { apiService } from '@/lib/api';
import { Header } from '@/components/dashboard/Header';
import { Sidebar } from '@/components/dashboard/Sidebar';

interface Trade {
  trade_id: string;
  symbol: string;
  side: 'BUY' | 'SELL';
  quantity: number;
  entry_price: number;
  current_price?: number;
  pnl?: number;
  pnl_percent?: number;
  status: string;
  created_at: string;
  closed_at?: string;
}

export default function TradeHistoryPage() {
  const [trades, setTrades] = useState<Trade[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filterStatus, setFilterStatus] = useState<string>('all');
  const [filterSide, setFilterSide] = useState<string>('all');
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 20;

  useEffect(() => {
    fetchTrades();
  }, [filterStatus, filterSide, currentPage]);

  const fetchTrades = async () => {
    try {
      setIsLoading(true);
      setError(null);
      let statusParam = filterStatus !== 'all' ? filterStatus : undefined;
      const response = await apiService.getTrades(statusParam);
      if (response.data.data?.trades) {
        let filtered = response.data.data.trades;
        if (filterSide !== 'all') {
          filtered = filtered.filter((t: Trade) => t.side === filterSide);
        }
        setTrades(filtered);
      }
    } catch (err: any) {
      setError(err.response?.data?.message || 'Failed to load trades');
    } finally {
      setIsLoading(false);
    }
  };

  const paginatedTrades = trades.slice(
    (currentPage - 1) * itemsPerPage,
    currentPage * itemsPerPage
  );

  const totalPages = Math.ceil(trades.length / itemsPerPage);

  const getStatusBadgeColor = (status: string) => {
    switch (status.toUpperCase()) {
      case 'FILLED':
      case 'COMPLETED':
        return 'bg-emerald-900/30 text-emerald-300 border-emerald-700';
      case 'OPEN':
      case 'PARTIALLY_FILLED':
        return 'bg-blue-900/30 text-blue-300 border-blue-700';
      case 'CANCELLED':
        return 'bg-gray-900/30 text-gray-300 border-gray-700';
      case 'REJECTED':
      case 'FAILED':
        return 'bg-red-900/30 text-red-300 border-red-700';
      default:
        return 'bg-slate-900/30 text-slate-300 border-slate-700';
    }
  };

  const getSideBadgeColor = (side: string) => {
    return side === 'BUY' ? 'text-emerald-400' : 'text-red-400';
  };

  return (
    <div className="flex h-screen bg-slate-900">
      <Sidebar />
      <main className="flex-1 overflow-auto">
        <Header />
        <div className="p-8 space-y-6">
          {/* Page Title */}
          <div>
            <h1 className="text-4xl font-bold text-slate-50">Trade History</h1>
            <p className="text-slate-400 mt-2">View all your past and current trades</p>
          </div>

          {/* Filters */}
          <div className="flex flex-col sm:flex-row gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">Status</label>
              <select
                value={filterStatus}
                onChange={(e) => {
                  setFilterStatus(e.target.value);
                  setCurrentPage(1);
                }}
                className="bg-slate-800 border border-slate-700 rounded-lg px-4 py-2 text-slate-50 focus:outline-none focus:border-emerald-400"
              >
                <option value="all">All Statuses</option>
                <option value="OPEN">Open</option>
                <option value="FILLED">Filled</option>
                <option value="PARTIALLY_FILLED">Partially Filled</option>
                <option value="CANCELLED">Cancelled</option>
                <option value="REJECTED">Rejected</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">Side</label>
              <select
                value={filterSide}
                onChange={(e) => {
                  setFilterSide(e.target.value);
                  setCurrentPage(1);
                }}
                className="bg-slate-800 border border-slate-700 rounded-lg px-4 py-2 text-slate-50 focus:outline-none focus:border-emerald-400"
              >
                <option value="all">All Sides</option>
                <option value="BUY">Buy</option>
                <option value="SELL">Sell</option>
              </select>
            </div>

            <div className="flex items-end">
              <button
                onClick={() => window.location.reload()}
                className="bg-emerald-600 hover:bg-emerald-700 text-white px-6 py-2 rounded-lg font-medium transition-colors"
              >
                Refresh
              </button>
            </div>
          </div>

          {/* Error Alert */}
          {error && (
            <div className="bg-red-900/30 border border-red-700 rounded-lg p-4 text-red-300">
              <p className="font-semibold">Error</p>
              <p className="text-sm">{error}</p>
            </div>
          )}

          {/* Trades Table */}
          <div className="bg-slate-800 border border-slate-700 rounded-lg overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-700 bg-slate-900/50">
                    <th className="px-6 py-4 text-left font-semibold text-slate-300">Symbol</th>
                    <th className="px-6 py-4 text-left font-semibold text-slate-300">Side</th>
                    <th className="px-6 py-4 text-right font-semibold text-slate-300">Quantity</th>
                    <th className="px-6 py-4 text-right font-semibold text-slate-300">Entry Price</th>
                    <th className="px-6 py-4 text-right font-semibold text-slate-300">Current Price</th>
                    <th className="px-6 py-4 text-right font-semibold text-slate-300">P&L</th>
                    <th className="px-6 py-4 text-left font-semibold text-slate-300">Status</th>
                    <th className="px-6 py-4 text-left font-semibold text-slate-300">Created At</th>
                  </tr>
                </thead>
                <tbody>
                  {isLoading ? (
                    <tr>
                      <td colSpan={8} className="px-6 py-8 text-center text-slate-400">
                        <div className="flex justify-center">
                          <div className="w-8 h-8 border-4 border-slate-700 border-t-emerald-400 rounded-full animate-spin" />
                        </div>
                      </td>
                    </tr>
                  ) : paginatedTrades.length === 0 ? (
                    <tr>
                      <td colSpan={8} className="px-6 py-8 text-center text-slate-400">
                        No trades found
                      </td>
                    </tr>
                  ) : (
                    paginatedTrades.map((trade) => (
                      <tr key={trade.trade_id} className="border-b border-slate-700 hover:bg-slate-700/50 transition-colors">
                        <td className="px-6 py-4 font-semibold text-slate-50">{trade.symbol}</td>
                        <td className="px-6 py-4">
                          <span className={`font-semibold ${getSideBadgeColor(trade.side)}`}>
                            {trade.side}
                          </span>
                        </td>
                        <td className="px-6 py-4 text-right text-slate-300">{trade.quantity}</td>
                        <td className="px-6 py-4 text-right text-slate-300">${trade.entry_price.toFixed(2)}</td>
                        <td className="px-6 py-4 text-right text-slate-300">
                          {trade.current_price ? `$${trade.current_price.toFixed(2)}` : '-'}
                        </td>
                        <td className="px-6 py-4 text-right">
                          {trade.pnl !== undefined ? (
                            <span className={trade.pnl >= 0 ? 'text-emerald-400' : 'text-red-400'}>
                              ${trade.pnl.toFixed(2)} ({trade.pnl_percent?.toFixed(2) || '0'}%)
                            </span>
                          ) : (
                            '-'
                          )}
                        </td>
                        <td className="px-6 py-4">
                          <span className={`inline-block px-3 py-1 rounded-full text-xs font-medium border ${getStatusBadgeColor(trade.status)}`}>
                            {trade.status}
                          </span>
                        </td>
                        <td className="px-6 py-4 text-slate-400">
                          {new Date(trade.created_at).toLocaleString()}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="flex items-center justify-between">
              <p className="text-slate-400 text-sm">
                Showing {(currentPage - 1) * itemsPerPage + 1} to {Math.min(currentPage * itemsPerPage, trades.length)} of {trades.length} trades
              </p>
              <div className="flex gap-2">
                <button
                  onClick={() => setCurrentPage(Math.max(1, currentPage - 1))}
                  disabled={currentPage === 1}
                  className="bg-slate-800 border border-slate-700 rounded-lg px-4 py-2 text-slate-50 disabled:opacity-50 disabled:cursor-not-allowed hover:bg-slate-700"
                >
                  Previous
                </button>
                {Array.from({ length: totalPages }, (_, i) => i + 1).map((page) => (
                  <button
                    key={page}
                    onClick={() => setCurrentPage(page)}
                    className={`rounded-lg px-3 py-2 font-medium transition-colors ${
                      currentPage === page
                        ? 'bg-emerald-600 text-white'
                        : 'bg-slate-800 border border-slate-700 text-slate-50 hover:bg-slate-700'
                    }`}
                  >
                    {page}
                  </button>
                ))}
                <button
                  onClick={() => setCurrentPage(Math.min(totalPages, currentPage + 1))}
                  disabled={currentPage === totalPages}
                  className="bg-slate-800 border border-slate-700 rounded-lg px-4 py-2 text-slate-50 disabled:opacity-50 disabled:cursor-not-allowed hover:bg-slate-700"
                >
                  Next
                </button>
              </div>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
