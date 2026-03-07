'use client';

import React, { useState } from 'react';
import { Header } from '@/components/dashboard/Header';
import { Sidebar } from '@/components/dashboard/Sidebar';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Play,
  Pause,
  Settings,
  Zap,
  TrendingUp,
  Brain,
  AlertCircle,
  CheckCircle,
  Clock,
} from 'lucide-react';
import { toast } from 'sonner';

interface Strategy {
  id: string;
  name: string;
  description: string;
  type: 'trend_following' | 'mean_reversion' | 'ml_based' | 'grid_trading';
  status: 'active' | 'inactive';
  winRate: number;
  avgReturn: number;
  lastRun: string;
}

interface BotStatus {
  isRunning: boolean;
  currentStrategy: string;
  uptime: string;
  tradesExecuted: number;
  totalReturn: number;
  aiLearningEnabled: boolean;
  leverage: number;
  lastUpdate: string;
}

const mockStrategies: Strategy[] = [
  {
    id: '1',
    name: 'Trend Following',
    description: 'Follows market trends using multiple moving averages',
    type: 'trend_following',
    status: 'active',
    winRate: 0.62,
    avgReturn: 0.08,
    lastRun: '2 hours ago',
  },
  {
    id: '2',
    name: 'Mean Reversion',
    description: 'Buys oversold, sells overbought assets',
    type: 'mean_reversion',
    status: 'inactive',
    winRate: 0.58,
    avgReturn: 0.05,
    lastRun: '1 day ago',
  },
  {
    id: '3',
    name: 'ML Adaptive',
    description: 'AI-powered strategy that learns from market conditions',
    type: 'ml_based',
    status: 'inactive',
    winRate: 0.71,
    avgReturn: 0.12,
    lastRun: '5 hours ago',
  },
  {
    id: '4',
    name: 'Grid Trading',
    description: 'Systematically trades in a grid pattern',
    type: 'grid_trading',
    status: 'inactive',
    winRate: 0.55,
    avgReturn: 0.03,
    lastRun: '3 days ago',
  },
];

const mockBotStatus: BotStatus = {
  isRunning: true,
  currentStrategy: 'Trend Following',
  uptime: '12h 34m',
  tradesExecuted: 87,
  totalReturn: 0.145,
  aiLearningEnabled: true,
  leverage: 2.0,
  lastUpdate: '2 minutes ago',
};

export default function StrategyControlPage() {
  const [botStatus, setBotStatus] = useState<BotStatus>(mockBotStatus);
  const [selectedStrategy, setSelectedStrategy] = useState<Strategy>(mockStrategies[0]);
  const [leverage, setLeverage] = useState(botStatus.leverage);
  const [aiLearning, setAiLearning] = useState(botStatus.aiLearningEnabled);
  const [isLoading, setIsLoading] = useState(false);

  const toggleBot = async () => {
    setIsLoading(true);
    try {
      // Simulate API call
      await new Promise((resolve) => setTimeout(resolve, 1000));

      setBotStatus({
        ...botStatus,
        isRunning: !botStatus.isRunning,
        lastUpdate: 'now',
      });

      toast.success(
        botStatus.isRunning ? 'Strategy stopped' : 'Strategy started'
      );
    } catch (error) {
      toast.error('Failed to toggle bot');
    } finally {
      setIsLoading(false);
    }
  };

  const switchStrategy = async (strategy: Strategy) => {
    setIsLoading(true);
    try {
      // Simulate API call
      await new Promise((resolve) => setTimeout(resolve, 1000));

      setSelectedStrategy(strategy);
      setBotStatus({
        ...botStatus,
        currentStrategy: strategy.name,
        lastUpdate: 'now',
      });

      toast.success(`Switched to ${strategy.name}`);
    } catch (error) {
      toast.error('Failed to switch strategy');
    } finally {
      setIsLoading(false);
    }
  };

  const updateLeverage = async (newLeverage: number) => {
    if (newLeverage < 1 || newLeverage > 10) {
      toast.error('Leverage must be between 1 and 10');
      return;
    }

    setIsLoading(true);
    try {
      // Simulate API call
      await new Promise((resolve) => setTimeout(resolve, 500));

      setLeverage(newLeverage);
      setBotStatus({
        ...botStatus,
        leverage: newLeverage,
        lastUpdate: 'now',
      });

      toast.success(`Leverage updated to ${newLeverage}x`);
    } catch (error) {
      toast.error('Failed to update leverage');
    } finally {
      setIsLoading(false);
    }
  };

  const toggleAiLearning = async () => {
    setIsLoading(true);
    try {
      // Simulate API call
      await new Promise((resolve) => setTimeout(resolve, 500));

      setAiLearning(!aiLearning);
      setBotStatus({
        ...botStatus,
        aiLearningEnabled: !aiLearning,
        lastUpdate: 'now',
      });

      toast.success(
        !aiLearning ? 'AI learning enabled' : 'AI learning disabled'
      );
    } catch (error) {
      toast.error('Failed to update AI learning');
    } finally {
      setIsLoading(false);
    }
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
              Strategy Control Panel
            </h1>
            <p className="text-slate-400">
              Manage your trading strategies and AI bot configuration
            </p>
          </div>

          {/* Bot Status Overview */}
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
            {/* Status Card */}
            <Card className="bg-gradient-to-br from-slate-900 to-slate-800 border-slate-700">
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">Bot Status</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-center justify-between">
                  <div>
                    <p
                      className={`text-2xl font-bold ${
                        botStatus.isRunning
                          ? 'text-emerald-400'
                          : 'text-slate-400'
                      }`}>
                      {botStatus.isRunning ? 'Running' : 'Stopped'}
                    </p>
                    <p className="text-xs text-slate-400 mt-1">
                      Updated {botStatus.lastUpdate}
                    </p>
                  </div>
                  {botStatus.isRunning ? (
                    <Zap className="w-8 h-8 text-emerald-400" />
                  ) : (
                    <Pause className="w-8 h-8 text-slate-600" />
                  )}
                </div>
              </CardContent>
            </Card>

            {/* Uptime Card */}
            <Card className="bg-gradient-to-br from-slate-900 to-slate-800 border-slate-700">
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">Uptime</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-2xl font-bold text-slate-50">
                  {botStatus.uptime}
                </p>
                <p className="text-xs text-slate-400 mt-1">
                  {botStatus.tradesExecuted} trades executed
                </p>
              </CardContent>
            </Card>

            {/* Trades Executed Card */}
            <Card className="bg-gradient-to-br from-slate-900 to-slate-800 border-slate-700">
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">Total Return</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-2xl font-bold text-emerald-400">
                  +{(botStatus.totalReturn * 100).toFixed(1)}%
                </p>
                <p className="text-xs text-slate-400 mt-1">
                  Current strategy: {botStatus.currentStrategy}
                </p>
              </CardContent>
            </Card>

            {/* AI Status Card */}
            <Card className="bg-gradient-to-br from-slate-900 to-slate-800 border-slate-700">
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">AI Learning</CardTitle>
              </CardHeader>
              <CardContent>
                <p
                  className={`text-2xl font-bold ${
                    botStatus.aiLearningEnabled
                      ? 'text-blue-400'
                      : 'text-slate-400'
                  }`}>
                  {botStatus.aiLearningEnabled ? 'Enabled' : 'Disabled'}
                </p>
                <p className="text-xs text-slate-400 mt-1">
                  Leverage: {botStatus.leverage}x
                </p>
              </CardContent>
            </Card>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Controls Section */}
            <div className="col-span-1">
              <Card className="bg-gradient-to-br from-slate-900 to-slate-800 border-slate-700 sticky top-8">
                <CardHeader>
                  <CardTitle>Bot Controls</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  {/* Start/Stop Button */}
                  <button
                    onClick={toggleBot}
                    disabled={isLoading}
                    className={`w-full py-3 rounded-lg font-semibold transition flex items-center justify-center gap-2 ${
                      botStatus.isRunning
                        ? 'bg-red-900/50 hover:bg-red-900 disabled:opacity-50 text-red-300'
                        : 'bg-emerald-900/50 hover:bg-emerald-900 disabled:opacity-50 text-emerald-300'
                    }`}>
                    {botStatus.isRunning ? (
                      <>
                        <Pause className="w-4 h-4" />
                        Stop Bot
                      </>
                    ) : (
                      <>
                        <Play className="w-4 h-4" />
                        Start Bot
                      </>
                    )}
                  </button>

                  {/* Leverage Control */}
                  <div className="bg-slate-700/30 rounded-lg p-4 border border-slate-700">
                    <label className="text-sm font-semibold text-slate-200 mb-3 block">
                      Leverage ({leverage}x)
                    </label>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => updateLeverage(leverage - 0.5)}
                        disabled={isLoading || leverage <= 1}
                        className="px-3 py-1 bg-slate-800 hover:bg-slate-700 disabled:opacity-50 rounded">
                        −
                      </button>
                      <input
                        type="range"
                        min="1"
                        max="10"
                        step="0.5"
                        value={leverage}
                        onChange={(e) => updateLeverage(parseFloat(e.target.value))}
                        disabled={isLoading}
                        className="flex-1"
                      />
                      <button
                        onClick={() => updateLeverage(leverage + 0.5)}
                        disabled={isLoading || leverage >= 10}
                        className="px-3 py-1 bg-slate-800 hover:bg-slate-700 disabled:opacity-50 rounded">
                        +
                      </button>
                    </div>
                    <p className="text-xs text-slate-400 mt-2">
                      Risk: {leverage > 3 ? 'HIGH' : leverage > 2 ? 'MEDIUM' : 'LOW'}
                    </p>
                  </div>

                  {/* AI Learning Toggle */}
                  <div className="bg-slate-700/30 rounded-lg p-4 border border-slate-700">
                    <label className="text-sm font-semibold text-slate-200 mb-3 flex items-center gap-2">
                      <Brain className="w-4 h-4" />
                      AI Learning Mode
                    </label>
                    <button
                      onClick={toggleAiLearning}
                      disabled={isLoading}
                      className={`w-full py-2 rounded transition ${
                        aiLearning
                          ? 'bg-blue-600 hover:bg-blue-700 text-white'
                          : 'bg-slate-700 hover:bg-slate-600 text-slate-300'
                      }`}>
                      {aiLearning ? 'Enabled' : 'Disabled'}
                    </button>
                    <p className="text-xs text-slate-400 mt-2">
                      {aiLearning
                        ? 'AI model is learning from market patterns'
                        : 'AI model is in static mode'}
                    </p>
                  </div>

                  {/* Warning */}
                  {botStatus.leverage > 3 && (
                    <div className="bg-yellow-900/30 border border-yellow-700 rounded-lg p-3 flex items-start gap-2">
                      <AlertCircle className="w-4 h-4 text-yellow-500 mt-0.5 flex-shrink-0" />
                      <div>
                        <p className="text-sm font-semibold text-yellow-200">
                          High Leverage Warning
                        </p>
                        <p className="text-xs text-yellow-300 mt-1">
                          Leverage above 3x increases liquidation risk
                        </p>
                      </div>
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>

            {/* Strategies Section */}
            <div className="col-span-2">
              <Card className="bg-gradient-to-br from-slate-900 to-slate-800 border-slate-700">
                <CardHeader>
                  <CardTitle>Available Strategies</CardTitle>
                  <CardDescription>Click to switch to a strategy</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-1 gap-3">
                    {mockStrategies.map((strategy) => (
                      <button
                        key={strategy.id}
                        onClick={() => switchStrategy(strategy)}
                        disabled={isLoading}
                        className={`p-4 rounded-lg border-2 transition text-left ${
                          selectedStrategy.id === strategy.id
                            ? 'border-emerald-500 bg-emerald-900/20'
                            : 'border-slate-700 bg-slate-800/50 hover:border-slate-600'
                        }`}>
                        <div className="flex items-start justify-between mb-2">
                          <div>
                            <p className="font-semibold text-slate-50">
                              {strategy.name}
                            </p>
                            <p className="text-sm text-slate-400 mt-1">
                              {strategy.description}
                            </p>
                          </div>
                          {selectedStrategy.id === strategy.id && (
                            <CheckCircle className="w-5 h-5 text-emerald-400 flex-shrink-0" />
                          )}
                        </div>

                        <div className="grid grid-cols-3 gap-2 mt-3 text-sm">
                          <div>
                            <p className="text-slate-400">Win Rate</p>
                            <p className="font-semibold text-emerald-400">
                              {(strategy.winRate * 100).toFixed(1)}%
                            </p>
                          </div>
                          <div>
                            <p className="text-slate-400">Avg Return</p>
                            <p className="font-semibold text-emerald-400">
                              +{(strategy.avgReturn * 100).toFixed(1)}%
                            </p>
                          </div>
                          <div>
                            <p className="text-slate-400">Last Run</p>
                            <p className="font-semibold text-slate-300">
                              {strategy.lastRun}
                            </p>
                          </div>
                        </div>
                      </button>
                    ))}
                  </div>
                </CardContent>
              </Card>

              {/* Strategy Details */}
              {selectedStrategy && (
                <Card className="bg-gradient-to-br from-slate-900 to-slate-800 border-slate-700 mt-6">
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Settings className="w-5 h-5" />
                      {selectedStrategy.name} Details
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <p className="text-sm text-slate-400">Type</p>
                        <p className="font-semibold text-slate-50 capitalize">
                          {selectedStrategy.type.replace('_', ' ')}
                        </p>
                      </div>
                      <div>
                        <p className="text-sm text-slate-400">Status</p>
                        <p
                          className={`font-semibold capitalize ${
                            selectedStrategy.status === 'active'
                              ? 'text-emerald-400'
                              : 'text-slate-400'
                          }`}>
                          {selectedStrategy.status}
                        </p>
                      </div>
                    </div>

                    <div className="bg-slate-700/30 rounded-lg p-4 border border-slate-700">
                      <p className="text-sm text-slate-400 mb-2">Description</p>
                      <p className="text-slate-200">{selectedStrategy.description}</p>
                    </div>

                    <div className="grid grid-cols-2 gap-4 p-4 bg-slate-700/30 rounded-lg border border-slate-700">
                      <div>
                        <p className="text-sm text-slate-400 mb-1">Historical Win Rate</p>
                        <div className="w-full bg-slate-700 rounded-full h-2">
                          <div
                            className="bg-emerald-500 h-2 rounded-full"
                            style={{ width: `${selectedStrategy.winRate * 100}%` }}
                          />
                        </div>
                        <p className="text-sm font-semibold text-slate-200 mt-2">
                          {(selectedStrategy.winRate * 100).toFixed(1)}%
                        </p>
                      </div>
                      <div>
                        <p className="text-sm text-slate-400 mb-1">Avg Monthly Return</p>
                        <div className="w-full bg-slate-700 rounded-full h-2">
                          <div
                            className="bg-blue-500 h-2 rounded-full"
                            style={{ width: `${selectedStrategy.avgReturn * 100}%` }}
                          />
                        </div>
                        <p className="text-sm font-semibold text-slate-200 mt-2">
                          {(selectedStrategy.avgReturn * 100).toFixed(1)}%
                        </p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              )}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
