/**
 * Dashboard Overview Page
 */

import { useDashboardOverview, useRiskMetrics } from '@/hooks/useApi';
import { OverviewCard, SkeletonCard } from '@/components/cards';
import { ProtectedRoute } from '@/components/protected-route';
import { ErrorBoundary } from '@/components/error-boundary';
import { format } from 'date-fns';

function DashboardContent() {
  const { data: overview, isLoading: overviewLoading, error: overviewError } = useDashboardOverview();
  const { data: risk } = useRiskMetrics();

  if (overviewError) {
    return (
      <div className="min-h-screen bg-slate-900 p-8">
        <div className="bg-red-900/30 border border-red-700 rounded-lg p-6 text-red-300">
          <h2 className="font-bold mb-2">Failed to load dashboard</h2>
          <p>{(overviewError as any)?.message || 'An error occurred'}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 min-h-screen bg-slate-900 p-8">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold text-slate-50">Dashboard</h1>
        {overview && (
          <p className="text-sm text-slate-400">
            Last updated: {format(new Date(overview.last_updated), 'MMM dd, HH:mm:ss')}
          </p>
        )}
      </div>

      {/* Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {overviewLoading ? (
          <>
            <SkeletonCard />
            <SkeletonCard />
            <SkeletonCard />
            <SkeletonCard />
          </>
        ) : overview ? (
          <>
            <OverviewCard
              title="Total Balance"
              value={`$${overview.total_balance.toLocaleString('en-US', {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
              })}`}
              subtitle="Available balance"
              subvalue={`$${overview.available_balance.toLocaleString('en-US', {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
              })}`}
              variant="primary"
            />

            <OverviewCard
              title="Unrealized PnL"
              value={`$${overview.unrealized_pnl.toLocaleString('en-US', {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
              })}`}
              subtitle="Open positions"
              variant={overview.unrealized_pnl >= 0 ? 'success' : 'danger'}
              percentage={((overview.unrealized_pnl / overview.total_balance) * 100).toFixed(2)}
            />

            <OverviewCard
              title="Realized PnL"
              value={`$${overview.realized_pnl.toLocaleString('en-US', {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
              })}`}
              subtitle="Closed trades"
              variant={overview.realized_pnl >= 0 ? 'success' : 'danger'}
              percentage={((overview.realized_pnl / overview.total_balance) * 100).toFixed(2)}
            />

            <OverviewCard
              title="High Water Mark"
              value={`$${overview.high_water_mark.toLocaleString('en-US', {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
              })}`}
              subtitle="For performance fee"
              variant="secondary"
            />
          </>
        ) : (
          <div className="col-span-full text-red-600">Error loading overview</div>
        )}
      </div>

      {/* Risk Summary */}
      {risk && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-bold mb-4">Risk Overview</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <p className="text-gray-600 text-sm mb-2">Daily Loss</p>
              <div className="space-y-1">
                <p className="text-2xl font-bold">
                  ${risk.daily_loss_used.toFixed(2)} / ${risk.daily_loss_limit.toFixed(2)}
                </p>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div
                    className={`h-2 rounded-full  ${
                      risk.daily_loss_percentage > 80
                        ? 'bg-red-500'
                        : risk.daily_loss_percentage > 50
                        ? 'bg-yellow-500'
                        : 'bg-green-500'
                    }`}
                    style={{ width: `${Math.min(risk.daily_loss_percentage, 100)}%` }}
                  ></div>
                </div>
                <p className="text-xs text-gray-500">{risk.daily_loss_percentage.toFixed(1)}% used</p>
              </div>
            </div>

            <div>
              <p className="text-gray-600 text-sm mb-2">Margin Usage</p>
              <div className="space-y-1">
                <p className="text-2xl font-bold">{risk.margin_usage_percent.toFixed(1)}%</p>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div
                    className={`h-2 rounded-full ${
                      risk.margin_usage_percent > 80
                        ? 'bg-red-500'
                        : risk.margin_usage_percent > 60
                        ? 'bg-yellow-500'
                        : 'bg-green-500'
                    }`}
                    style={{ width: `${Math.min(risk.margin_usage_percent, 100)}%` }}
                  ></div>
                </div>
              </div>
            </div>

            <div>
              <p className="text-gray-600 text-sm mb-2">Liquidation Buffer</p>
              <div className="space-y-1">
                <p className="text-2xl font-bold">
                  ${risk.liquidation_buffer.toLocaleString('en-US', {
                    minimumFractionDigits: 0,
                    maximumFractionDigits: 0,
                  })}
                </p>
                <p className="text-sm text-gray-600">
                  Liquidation price: ${risk.liquidation_price.toLocaleString('en-US', {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2,
                  })}
                </p>
              </div>
            </div>
          </div>

          {/* Risk Alerts */}
          {risk.alerts && risk.alerts.length > 0 && (
            <div className="mt-4 space-y-2">
              <p className="text-sm font-medium text-slate-300">Alerts:</p>
              {risk.alerts.map((alert, idx) => (
                <div
                  key={idx}
                  className={`p-3 rounded text-sm ${
                    alert.severity === 'CRITICAL'
                      ? 'bg-red-900/30 text-red-300 border border-red-700'
                      : alert.severity === 'WARNING'
                      ? 'bg-yellow-900/30 text-yellow-300 border border-yellow-700'
                      : 'bg-blue-900/30 text-blue-300 border border-blue-700'
                  }`}
                >
                  {alert.message}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default function DashboardPage() {
  return (
    <ErrorBoundary>
      <ProtectedRoute>
        <DashboardContent />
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