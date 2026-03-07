'use client';

import { Trade } from '@/lib/types';

interface TradesCardProps {
  trades: Trade[];
}

export default function TradesCard({ trades }: TradesCardProps) {
  return (
    <div className="trading-card">
      <h3 className="text-lg font-semibold mb-4">Open Positions</h3>
      {trades.length === 0 ? (
        <p className="text-muted-foreground text-center py-8">No open positions</p>
      ) : (
        <div className="space-y-3">
          {trades.slice(0, 5).map((trade) => (
            <div key={trade.trade_id} className="flex items-center justify-between p-3 bg-muted rounded-lg">
              <div>
                <p className="font-medium">{trade.symbol}</p>
                <p className="text-sm text-muted-foreground">
                  {trade.side} · {trade.quantity} @ ${trade.entry_price.toFixed(2)}
                </p>
              </div>
              <div className={`text-right ${trade.pnl >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                <p className="font-semibold">${trade.pnl.toFixed(2)}</p>
                <p className="text-sm">{trade.pnl_percent >= 0 ? '+' : ''}{trade.pnl_percent.toFixed(2)}%</p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
