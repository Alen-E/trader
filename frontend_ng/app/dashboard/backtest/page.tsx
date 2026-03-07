'use client';

import React, { useState } from 'react';
import { Header } from '@/components/dashboard/Header';
import { Sidebar } from '@/components/dashboard/Sidebar';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Upload,
  Play,
  Loader,
  TrendingUp,
  BarChart3,
  DollarSign,
  Percent,
  Activity,
} from 'lucide-react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import { toast } from 'sonner';

interface BacktestResult {
  startBalance: number;
  endBalance: number;
  totalReturn: number;
  sharpeRatio: number;
  maxDrawdown: number;
  winRate: number;
  totalTrades: number;
  avgWin: number;
  avgLoss: number;
  profitFactor: number;
  equityCurve: Array<{ date: string; equity: number; benchmark: number }>;
}

const mockEquityCurve: BacktestResult['equityCurve'] = [
  { date: '2024-01-01', equity: 10000, benchmark: 10000 },
  { date: '2024-01-08', equity: 10250, benchmark: 10050 },
  { date: '2024-01-15', equity: 10500, benchmark: 10150 },
  { date: '2024-01-22', equity: 11200, benchmark: 10300 },
  { date: '2024-02-01', equity: 11800, benchmark: 10500 },
  { date: '2024-02-08', equity: 11500, benchmark: 10550 },
  { date: '2024-02-15', equity: 12200, benchmark: 10800 },
  { date: '2024-03-01', equity: 13100, benchmark: 11200 },
  { date: '2024-03-08', equity: 12800, benchmark: 11400 },
  { date: '2024-03-15', equity: 13900, benchmark: 11700 },
  { date: '2024-04-01', equity: 14500, benchmark: 11950 },
  { date: '2024-04-08', equity: 15200, benchmark: 12100 },
];

export default function BacktestPage() {
  const [isLoading, setIsLoading] = useState(false);
  const [hasRun, setHasRun] = useState(false);
  const [fileName, setFileName] = useState<string | null>(null);
  const [strategy, setStrategy] = useState('trend_following');
  const [period, setPeriod] = useState('3m');
  const [results, setResults] = useState<BacktestResult | null>(null);

  const handleFileUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      if (file.type !== 'text/csv' && file.type !== 'application/json') {
        toast.error('Please upload a CSV or JSON file');
        return;
      }

      if (file.size > 10 * 1024 * 1024) {
        toast.error('File size must be less than 10MB');
        return;
      }

      setFileName(file.name);
      toast.success(`File "${file.name}" ready for backtest`);
    }
  };

  const runBacktest = async () => {
    if (!fileName) {
      toast.error('Please upload a dataset first');
      return;
    }

    setIsLoading(true);
    try {
      // Simulate backtest execution
      await new Promise((resolve) => setTimeout(resolve, 3000));

      const backtest: BacktestResult = {
        startBalance: 10000,
        endBalance: 15200,
        totalReturn: 0.52,
        sharpeRatio: 1.85,
        maxDrawdown: 0.12,
        winRate: 0.58,
        totalTrades: 87,
        avgWin: 150,
        avgLoss: -95,
        profitFactor: 2.15,
        equityCurve: mockEquityCurve,
      };

      setResults(backtest);
      setHasRun(true);
      toast.success('Backtest completed successfully!');
    } catch (error) {
      toast.error('Backtest failed. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  const exportResults = () => {
    if (!results) {
      toast.error('No results to export');
      return;
    }

    const jsonString = JSON.stringify(results, null, 2);
    const blob = new Blob([jsonString], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `backtest_results_${new Date().toISOString().split('T')[0]}.json`;
    link.click();
    URL.revokeObjectURL(url);

    toast.success('Results exported successfully');
  };

  return (
    <div className="flex h-screen bg-slate-950">
      <Sidebar />
      <main className="flex-1 overflow-auto">
        <Header />

        <div className="p-8 max-w-7xl mx-auto space-y-6">
          {/* Page Title */}
          <div>
            <h1 className="text-3xl font-bold text-slate-50 mb-2">
              Strategy Backtest
            </h1>
            <p className="text-slate-400">
              Test your trading strategies on historical data
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Configuration Panel */}
            <div className="col-span-1">
              <Card className="bg-gradient-to-br from-slate-900 to-slate-800 border-slate-700 sticky top-8">
                <CardHeader>
                  <CardTitle>Configuration</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  {/* Upload Dataset */}
                  <div>
                    <label className="text-sm font-semibold text-slate-200 mb-2 block">
                      Upload Dataset
                    </label>
                    <div className="border-2 border-dashed border-slate-600 rounded-lg p-6 text-center hover:border-emerald-500 transition cursor-pointer">
                      <input
                        type="file"
                        accept=".csv,.json"
                        onChange={handleFileUpload}
                        className="hidden"
                        id="file-upload"
                      />
                      <label htmlFor="file-upload" className="cursor-pointer block">
                        <Upload className="w-8 h-8 mx-auto mb-2 text-slate-400" />
                        <p className="text-sm text-slate-300">
                          {fileName ? fileName : 'Click to upload or drag and drop'}
                        </p>
                        <p className="text-xs text-slate-500 mt-1">
                          CSV or JSON file (max 10MB)
                        </p>
                      </label>
                    </div>
                  </div>

                  {/* Strategy Selection */}
                  <div>
                    <label className="text-sm font-semibold text-slate-200 mb-2 block">
                      Strategy
                    </label>
                    <select
                      value={strategy}
                      onChange={(e) => setStrategy(e.target.value)}
                      className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded text-slate-200 focus:border-emerald-500 focus:outline-none">
                      <option value="trend_following">Trend Following</option>
                      <option value="mean_reversion">Mean Reversion</option>
                      <option value="ml_adaptive">ML Adaptive</option>
                      <option value="grid_trading">Grid Trading</option>
                    </select>
                  </div>

                  {/* Time Period */}
                  <div>
                    <label className="text-sm font-semibold text-slate-200 mb-2 block">
                      Test Period
                    </label>
                    <select
                      value={period}
                      onChange={(e) => setPeriod(e.target.value)}
                      className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded text-slate-200 focus:border-emerald-500 focus:outline-none">
                      <option value="1m">1 Month</option>
                      <option value="3m">3 Months</option>
                      <option value="6m">6 Months</option>
                      <option value="1y">1 Year</option>
                      <option value="all">All Available</option>
                    </select>
                  </div>

                  {/* Initial Balance */}
                  <div>
                    <label className="text-sm font-semibold text-slate-200 mb-2 block">
                      Initial Balance
                    </label>
                    <div className="flex items-center gap-2">
                      <span className="text-slate-400">$</span>
                      <input
                        type="number"
                        defaultValue="10000"
                        className="flex-1 px-3 py-2 bg-slate-700 border border-slate-600 rounded text-slate-200 focus:border-emerald-500 focus:outline-none"
                      />
                    </div>
                  </div>

                  {/* Run Button */}
                  <button
                    onClick={runBacktest}
                    disabled={isLoading || !fileName}
                    className="w-full py-3 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 disabled:cursor-not-allowed rounded-lg font-semibold text-white transition flex items-center justify-center gap-2">
                    {isLoading ? (
                      <>
                        <Loader className="w-4 h-4 animate-spin" />
                        Running Backtest...
                      </>
                    ) : (
                      <>
                        <Play className="w-4 h-4" />
                        Run Backtest
                      </>
                    )}
                  </button>

                  {/* Export Button */}
                  {hasRun && results && (
                    <button
                      onClick={exportResults}
                      className="w-full py-2 bg-slate-700 hover:bg-slate-600 rounded-lg font-semibold text-slate-200 transition">
                      Export Results
                    </button>
                  )}
                </CardContent>
              </Card>
            </div>

            {/* Results Panel */}
            <div className="col-span-2 space-y-6">
              {!hasRun ? (
                <Card className="bg-gradient-to-br from-slate-900 to-slate-800 border-slate-700 h-96 flex items-center justify-center">
                  <div className="text-center">
                    <Activity className="w-16 h-16 mx-auto mb-4 text-slate-600" />
                    <p className="text-slate-400">
                      Upload a dataset and configure options to run a backtest
                    </p>
                  </div>
                </Card>
              ) : results ? (
                <>
                  {/* Equity Curve Chart */}
                  <Card className="bg-gradient-to-br from-slate-900 to-slate-800 border-slate-700">
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2">
                        <BarChart3 className="w-5 h-5" />
                        Equity Curve
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      <ResponsiveContainer width="100%" height={300}>
                        <LineChart data={results.equityCurve}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#475569" />
                          <XAxis
                            dataKey="date"
                            stroke="#94a3b8"
                            style={{ fontSize: '12px' }}
                          />
                          <YAxis stroke="#94a3b8" style={{ fontSize: '12px' }} />
                          <Tooltip
                            contentStyle={{
                              backgroundColor: '#1e293b',
                              border: '1px solid #334155',
                            }}
                          />
                          <Legend />
                          <Line
                            type="monotone"
                            dataKey="equity"
                            stroke="#10b981"
                            dot={false}
                            strokeWidth={2}
                            name="Strategy Equity"
                          />
                          <Line
                            type="monotone"
                            dataKey="benchmark"
                            stroke="#6b7280"
                            dot={false}
                            strokeWidth={2}
                            name="Market Benchmark"
                          />
                        </LineChart>
                      </ResponsiveContainer>
                    </CardContent>
                  </Card>

                  {/* Performance Metrics */}
                  <Card className="bg-gradient-to-br from-slate-900 to-slate-800 border-slate-700">
                    <CardHeader>
                      <CardTitle>Performance Metrics</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="grid grid-cols-2 gap-4">
                        {/* Total Return */}
                        <div className="bg-slate-700/30 rounded-lg p-4 border border-slate-700">
                          <div className="flex items-center justify-between mb-2">
                            <p className="text-sm text-slate-400">Total Return</p>
                            <TrendingUp className="w-4 h-4 text-emerald-500" />
                          </div>
                          <p className="text-2xl font-bold text-emerald-400">
                            +{(results.totalReturn * 100).toFixed(1)}%
                          </p>
                          <p className="text-xs text-slate-400 mt-1">
                            ${results.startBalance.toLocaleString()} → $
                            {results.endBalance.toLocaleString()}
                          </p>
                        </div>

                        {/* Sharpe Ratio */}
                        <div className="bg-slate-700/30 rounded-lg p-4 border border-slate-700">
                          <div className="flex items-center justify-between mb-2">
                            <p className="text-sm text-slate-400">Sharpe Ratio</p>
                            <Activity className="w-4 h-4 text-blue-500" />
                          </div>
                          <p className="text-2xl font-bold text-blue-400">
                            {results.sharpeRatio.toFixed(2)}
                          </p>
                          <p className="text-xs text-slate-400 mt-1">
                            Risk-adjusted returns
                          </p>
                        </div>

                        {/* Max Drawdown */}
                        <div className="bg-slate-700/30 rounded-lg p-4 border border-slate-700">
                          <div className="flex items-center justify-between mb-2">
                            <p className="text-sm text-slate-400">Max Drawdown</p>
                            <Percent className="w-4 h-4 text-yellow-500" />
                          </div>
                          <p className="text-2xl font-bold text-yellow-400">
                            -{(results.maxDrawdown * 100).toFixed(1)}%
                          </p>
                          <p className="text-xs text-slate-400 mt-1">
                            Peak portfolio decline
                          </p>
                        </div>

                        {/* Win Rate */}
                        <div className="bg-slate-700/30 rounded-lg p-4 border border-slate-700">
                          <div className="flex items-center justify-between mb-2">
                            <p className="text-sm text-slate-400">Win Rate</p>
                            <DollarSign className="w-4 h-4 text-emerald-500" />
                          </div>
                          <p className="text-2xl font-bold text-emerald-400">
                            {(results.winRate * 100).toFixed(1)}%
                          </p>
                          <p className="text-xs text-slate-400 mt-1">
                            Profitable trades
                          </p>
                        </div>
                      </div>
                    </CardContent>
                  </Card>

                  {/* Trade Statistics */}
                  <Card className="bg-gradient-to-br from-slate-900 to-slate-800 border-slate-700">
                    <CardHeader>
                      <CardTitle>Trade Statistics</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <p className="text-sm text-slate-400 mb-1">Total Trades</p>
                          <p className="text-xl font-semibold text-slate-50">
                            {results.totalTrades}
                          </p>
                        </div>
                        <div>
                          <p className="text-sm text-slate-400 mb-1">Profit Factor</p>
                          <p className="text-xl font-semibold text-emerald-400">
                            {results.profitFactor.toFixed(2)}x
                          </p>
                        </div>
                        <div>
                          <p className="text-sm text-slate-400 mb-1">Avg Win</p>
                          <p className="text-xl font-semibold text-emerald-400">
                            +${results.avgWin}
                          </p>
                        </div>
                        <div>
                          <p className="text-sm text-slate-400 mb-1">Avg Loss</p>
                          <p className="text-xl font-semibold text-red-400">
                            ${results.avgLoss}
                          </p>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                </>
              ) : null}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
