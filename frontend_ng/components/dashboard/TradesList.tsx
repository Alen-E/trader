
import { RefreshCw } from 'lucide-react';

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
}

interface TradesListProps {
  trades: Trade[];
  isLoading: boolean;
  onRefresh: () => void;
}

export default function TradesList({ trades, isLoading, onRefresh }: TradesListProps) {
  const getStatusColor = (status: string) => {
    switch (status.toUpperCase()) {
      case 'OPEN':
      case 'PARTIALLY_FILLED':
        return 'bg-blue-900/30 text-blue-300 border-blue-700';
      case 'FILLED':
      case 'COMPLETED':
        return 'bg-emerald-900/30 text-emerald-300 border-emerald-700';
      case 'CANCELLED':
        return 'bg-gray-900/30 text-gray-300 border-gray-700';
      case 'REJECTED':
      case 'FAILED':
        return 'bg-red-900/30 text-red-300 border-red-700';
      default:
        return 'bg-slate-900/30 text-slate-300 border-slate-700';
    }
  };

  const openTrades = trades.filter((t) =>
    ['OPEN', 'PARTIALLY_FILLED'].includes(t.status.toUpperCase())
  );

  if (isLoading) {
    return (
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-8">
        <div className="flex justify-between items-center mb-6">
          <h3 className="text-xl font-bold text-slate-50">Active Trades</h3>
          <button
            onClick={onRefresh}
            disabled
            className="p-2 rounded-lg bg-slate-700 text-slate-400"
          >
            <RefreshCw className="w-4 h-4 animate-spin" />
          </button>
        </div>
        <div className="space-y-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-20 bg-slate-700 rounded-lg animate-pulse" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-lg p-8">
      <div className="flex justify-between items-center mb-6">
        <h3 className="text-xl font-bold text-slate-50">
          Active Trades {openTrades.length > 0 && `(${openTrades.length})`}
        </h3>
        <button
          onClick={onRefresh}
          className="p-2 rounded-lg bg-slate-700 hover:bg-slate-600 text-slate-300 transition-colors"
          title="Refresh trades"
        >
          <RefreshCw className="w-4 h-4" />
        </button>
      </div>

      {openTrades.length === 0 ? (
        <div className="text-center py-12">
          <p className="text-slate-400">No active trades</p>
        </div>
      ) : (
        <div className="space-y-4">
          {openTrades.map((trade) => (
            <div
              key={trade.trade_id}
              className="border border-slate-700 rounded-lg p-4 hover:border-slate-600 transition-colors"
            >
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-center gap-4 flex-1">
                  {/* Symbol Badge */}
                  <div className="w-12 h-12 rounded-lg bg-slate-700 flex items-center justify-center">
                    <span className="font-bold text-slate-50">{trade.symbol.substring(0, 1)}</span>
                  </div>

                  {/* Trade Info */}
                  <div>
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-lg font-bold text-slate-50">{trade.symbol}</span>
                      <span
                        className={`text-sm font-semibold ${
                          trade.side === 'BUY' ? 'text-emerald-400' : 'text-red-400'
                        }`}
                      >
                        {trade.side}
                      </span>
                    </div>
                    <p className="text-sm text-slate-400">
                      {trade.quantity} @ ${trade.entry_price.toFixed(2)}
                    </p>
                  </div>
                </div>

                {/* Status Badge */}
                <span
                  className={`inline-block px-3 py-1 rounded text-xs font-medium border ${getStatusColor(
                    trade.status
                  )}`}
                >
                  {trade.status}
                </span>
              </div>

              {/* Trade Details */}
              <div className="grid grid-cols-3 gap-4 pt-4 border-t border-slate-700">
                <div>
                  <p className="text-xs text-slate-400">Entry Price</p>
                  <p className="font-semibold text-slate-50">${trade.entry_price.toFixed(2)}</p>
                </div>
                {trade.current_price && (
                  <div>
                    <p className="text-xs text-slate-400">Current Price</p>
                    <p className="font-semibold text-slate-50">${trade.current_price.toFixed(2)}</p>
                  </div>
                )}
                {trade.pnl !== undefined && (
                  <div>
                    <p className="text-xs text-slate-400">P&L</p>
                    <p
                      className={`font-semibold ${
                        trade.pnl >= 0 ? 'text-emerald-400' : 'text-red-400'
                      }`}
                    >
                      ${trade.pnl.toFixed(2)} ({trade.pnl_percent?.toFixed(2)}%)
                    </p>
                  </div>
                )}
              </div>

              {/* Time */}
              <div className="mt-3 pt-3 border-t border-slate-700">
                <p className="text-xs text-slate-500">
                  {new Date(trade.created_at).toLocaleString()}
                </p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
