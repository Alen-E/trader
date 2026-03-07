'use client';

import { RiskMetrics } from '@/lib/types';

interface RiskCardProps {
  metrics: RiskMetrics | null;
}

export default function RiskCard({ metrics }: RiskCardProps) {
  return (
    <div className="trading-card">
      <h3 className="text-lg font-semibold mb-4">Risk Metrics</h3>
      {metrics ? (
        <div className="space-y-3">
          <div>
            <p className="text-sm text-muted-foreground">Win Rate</p>
            <p className="text-xl font-semibold">{(metrics.win_rate * 100).toFixed(1)}%</p>
          </div>
          <div>
            <p className="text-sm text-muted-foreground">Largest Loss</p>
            <p className="text-xl font-semibold text-red-600">${Math.abs(metrics.largest_loss).toFixed(2)}</p>
          </div>
          <div>
            <p className="text-sm text-muted-foreground">Sharpe Ratio</p>
            <p className="text-xl font-semibold">{metrics.sharpe_ratio.toFixed(2)}</p>
          </div>
        </div>
      ) : (
        <p className="text-muted-foreground text-center py-8">No data available</p>
      )}
    </div>
  );
}
